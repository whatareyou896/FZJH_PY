# -*- coding: utf-8 -*-
"""pc_client/core/net.py —— 网络层（owner: core，CORE-05）

对应原版：
  third/http/Request.lua        cc.XMLHttpRequest 的 Lua 封装
  app/extends/Http/BaseHttp.lua 请求加解密 / 响应头 time-nonce-signature 校验
  app/extends/Http/Http.lua     在协程里等待网络回调（由 MainCoroutinePool/CoroutineStack + 帧 pump 驱动）

本模块只做两件事：
  1. 传输：`shims/50_net.lua` 的 cc.XMLHttpRequest 把请求交给这里，后台线程池（requests）
     执行；主线程每帧经 Lua pump（`_PC_CC` 调度器）调用 `pop()` 取回结果并回调 Lua
     —— Lua 回调只会在主线程发生（lupa 运行时非线程安全）。
  2. 加解密：`JMForLua:encrypt/decrypt` 复用 jhserver/fz_crypto.py 的容器格式
     （ASCII hex -> magic6 + AES-256-CBC(明文 + '0' 填充)）：
       - `JHHU02`：固定钥（存档 / 握手请求）
       - `FZJH03`：每会话一把，由 `exchange_publickey` 响应 `data` 里下发的密钥表登记
     以及响应头签名校验：
       signature == md5(time & "&" & nonce & "&" & response & "&" & T_TOKEN)

注入的 Lua 桥 `_PC_NET`（`NetRuntime(L)` 自动 attach）：
  submit(id, method, url, headers, body, timeout)   入队（后台线程执行）
  pop() -> table|nil                                取一条已完成结果（主线程 pump 调用）
  cancel(id)                                        丢弃在途/已完成结果
  jm_encrypt(text, version) -> string               version=nil/1 → JHHU02；可传 "FZJH03"/"FZJH02"…
  jm_decrypt(text) -> string                        按魔数自动选 key（含会话 FZJH03）
  register_keys(data) -> count                      握手响应 data（JSON 字符串/表）登记密钥
  verify_signature(headers_text, body, token) -> table{ok,time,nonce,signature,expected,reason}
  stats() / reset()

用法：
  from core.loader import create_runtime
  from core.net import NetRuntime
  L = create_runtime()
  net = NetRuntime(L)          # 注入 _PC_NET，并把 50_net.lua 的 JMForLua/json 重新绑上
  ...按帧驱动（MainLoop(L).tick / _PC_BUS.step）执行 Lua 回调...
  net.close()

自检：`D:/software/python/python pc_client/probes/net/run.py`
"""
from __future__ import annotations

import binascii
import hashlib
import json as _json
import os
import queue
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(CLIENT_DIR)
JH_DIR = os.path.join(ROOT, 'jhserver')
for _p in (HERE, CLIENT_DIR, JH_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import fz_crypto  # type: ignore  # jhserver/fz_crypto.py（只读复用）
except Exception as _e:  # pragma: no cover
    fz_crypto = None
    _FZ_ERR = str(_e)

try:
    import requests
except Exception as _e:  # pragma: no cover
    requests = None
    _REQ_ERR = str(_e)

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402

DEFAULT_BASE_URL = 'http://127.0.0.1:7900/'
DEFAULT_IV = b'PcIQIZifRalhZ88n'
DEFAULT_MAGIC = b'JHHU02'
STANDARD_MAGICS = (b'JHHU02', b'FZJH02', b'FZJH03', b'FXXF03')
SIGN_EXEMPT = ('get_time', 'get_token', 'report_cheat', 'getWebConfig')

_thread_local = threading.local()


# ------------------------------------------------------------------ utilities
def _session():
    """每线程一个 requests.Session（不走系统代理，127.0.0.1 直连）。"""
    s = getattr(_thread_local, 'sess', None)
    if s is None:
        s = requests.Session()
        s.trust_env = False
        _thread_local.sess = s
    return s


def _aes_encrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    c = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return c.update(data) + c.finalize()


def _aes_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    c = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return c.update(data) + c.finalize()


def _initial_keys() -> dict:
    keys = {}
    if fz_crypto is not None:
        for mg, spec in fz_crypto.KNOWN.items():
            keys[bytes(mg)] = {'key': bytes(spec['key']), 'iv': bytes(spec['iv'])}
    if DEFAULT_MAGIC not in keys:
        keys[DEFAULT_MAGIC] = {'key': b'cbIhHHuYQIJ1JkwlLupIvNIvdQDfNxSF', 'iv': DEFAULT_IV}
    return keys


def parse_headers(raw) -> dict:
    """把响应头原文（`Key: Value\\n`…）或 dict 解析为小写 key 的 dict。"""
    out = {}
    if raw is None:
        return out
    if hasattr(raw, 'items') and not isinstance(raw, (str, bytes)):
        for k, v in raw.items():
            out[str(k).strip().lower()] = '' if v is None else str(v).strip()
        return out
    for line in str(raw).replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        if ':' not in line:
            continue
        k, v = line.split(':', 1)
        out[k.strip().lower()] = v.strip()
    return out


def resolve_magic(version, default: bytes = DEFAULT_MAGIC) -> bytes:
    """版本/魔数 → magic bytes。

    原版 `JMForLua:encrypt(str, version)` 的 version 可能是：
      nil（默认 GameChannelContext:getEncryptVersion() = "FZJH02"，PC 侧存档沿用 CORE-01 的 JHHU02）
      "FZJH03"/"FZJH02"/"FXXF03"/"JHHU02"（Online/Outer 策略字符串）
      1 / 2 / 3（旧渠道策略的数字版本 -> 旧容器，归到默认 JHHU02）
    """
    if version is None or version == '' or version is False:
        return default
    if isinstance(version, (int, float)):
        return default
    s = version.decode('ascii', 'ignore') if isinstance(version, (bytes, bytearray)) else str(version)
    up = s.strip().upper()
    if not up:
        return default
    if up in ('JHHU02', 'FZJH02', 'FZJH03', 'FXXF03'):
        return up.encode('ascii')
    return default


def _lua_headers(h) -> dict:
    out = {}
    if h is None:
        return out
    try:
        for k, v in h.items():
            if k is None:
                continue
            out[str(k)] = '' if v is None else str(v)
    except Exception:  # noqa: BLE001
        pass
    return out


# ------------------------------------------------------------------ runtime
class NetRuntime:
    """HTTP 线程池 + JMForLua 容器 + 初始化握手；控制面注入 Lua 全局 `_PC_NET`。"""

    def __init__(self, L=None, base_url: str = DEFAULT_BASE_URL, workers: int = 8):
        if L is None:
            from core.loader import create_runtime
            L = create_runtime()
        self.L = L
        self.base_url = base_url if base_url.endswith('/') else base_url + '/'
        self.workers = max(1, int(workers))
        self.keys = _initial_keys()
        self._key_lock = threading.Lock()
        self._lock = threading.Lock()
        self._seq = 0
        self._inflight = set()
        self._cancelled = set()
        self._done: 'queue.Queue[dict]' = queue.Queue()
        self._stats = {'submitted': 0, 'done': 0, 'failed': 0, 'cancelled': 0,
                       'handshakes': 0, 'keys_registered': 0, 'errors': 0}
        self._executor = ThreadPoolExecutor(max_workers=self.workers, thread_name_prefix='pc-http')
        self._closed = False
        self.attach(L)

    # ------------------------------------------------------------- Lua bridge
    def attach(self, L):
        """把 `_PC_NET` 注入 Lua；并让 50_net.lua 重新安装 JMForLua/json（防 40_storage 重载覆盖）。"""
        self.L = L
        t = L.table()
        t['submit'] = self._lua_submit
        t['pop'] = self._lua_pop
        t['cancel'] = self._lua_cancel
        t['jm_encrypt'] = self._lua_jm_encrypt
        t['jm_decrypt'] = self._lua_jm_decrypt
        t['register_keys'] = self._lua_register_keys
        t['verify_signature'] = self._lua_verify_signature
        t['stats'] = self._lua_stats
        t['reset'] = self._lua_reset
        t['base_url'] = self.base_url
        L.globals()['_PC_NET'] = t
        self._bridge = t
        # 40_storage.lua 可能在 create_runtime 之后被 Storage.attach 重载（覆盖 JMForLua/json）
        try:
            L.execute('if rawget(_G, "_PC_NET_SHIM") ~= nil and _PC_NET_SHIM.reinstall ~= nil '
                      'then _PC_NET_SHIM.reinstall() end')
        except Exception:  # noqa: BLE001
            pass
        return self

    # --------------------------------------------------------------- crypto
    def register_keys(self, payload) -> int:
        """登记服务器下发的密钥表（exchange_publickey 的 data 字段）。

        data 形态：JSON 字符串/列表，元素 `{"k": "<32位>", "h": "FZJH03", "i": "<iv>"}`。
        注意 k 是 **32 个 ASCII 字符直接作 AES key 字节**（与 jhserver ensure_session_key 一致），
        不是 hex 解码后的 16 字节。
        """
        obj = payload
        if isinstance(obj, (bytes, bytearray)):
            obj = obj.decode('utf-8', 'replace')
        if isinstance(obj, str):
            s = obj.strip()
            if not s:
                return 0
            try:
                obj = _json.loads(s)
            except Exception:  # noqa: BLE001
                return 0
        if isinstance(obj, dict):
            if 'h' in obj or ('k' in obj and 'h' not in obj):
                entries = [obj]
            elif 'data' in obj:
                return self.register_keys(obj['data'])
            else:
                entries = []
        elif isinstance(obj, (list, tuple)):
            entries = list(obj)
        else:
            return 0
        n = 0
        with self._key_lock:
            for ent in entries:
                if not isinstance(ent, dict):
                    continue
                h = ent.get('h') or ent.get('magic')
                k = ent.get('k') or ent.get('key')
                i = ent.get('i') or ent.get('iv') or DEFAULT_IV
                if not h or not k:
                    continue
                hb = h.encode('ascii', 'ignore') if isinstance(h, str) else bytes(h)
                kb = k.encode('ascii', 'ignore') if isinstance(k, str) else bytes(k)
                ib = i.encode('ascii', 'ignore') if isinstance(i, str) else bytes(i)
                if len(kb) not in (16, 24, 32):
                    continue
                if len(ib) != 16:
                    ib = DEFAULT_IV
                self.keys[hb] = {'key': kb, 'iv': ib}
                n += 1
        if n:
            with self._lock:
                self._stats['handshakes'] += 1
                self._stats['keys_registered'] += n
        return n

    def encrypt(self, text, version=None, magic=None) -> str:
        """JMForLua:encrypt：明文 -> ASCII hex（magic + AES-256-CBC + '0' 填充）。"""
        if text is None:
            return ''
        if isinstance(text, (bytes, bytearray)):
            text = text.decode('utf-8', 'replace')
        s = str(text)
        if s == '':
            return ''
        mg = magic if isinstance(magic, (bytes, bytearray)) else resolve_magic(version)
        mg = bytes(mg)
        with self._key_lock:
            spec = self.keys.get(mg) or self.keys.get(DEFAULT_MAGIC)
        if spec is None:
            return s
        plain = s.encode('utf-8')
        pad = (-len(plain)) % 16
        if pad == 0:
            pad = 16
        ct = _aes_encrypt(spec['key'], spec['iv'], plain + b'0' * pad)
        return binascii.hexlify(mg + ct).decode('ascii')

    def decrypt(self, text) -> str:
        """JMForLua:decrypt：自动识别容器魔数（含会话 FZJH03）；非容器/解不开原样返回。"""
        if text is None:
            return ''
        if isinstance(text, (bytes, bytearray)):
            raw_text = bytes(text).decode('utf-8', 'replace')
        else:
            raw_text = str(text)
        s = ''.join(raw_text.split())
        if len(s) < 12:
            return raw_text
        try:
            raw = binascii.unhexlify(s)
        except (binascii.Error, ValueError):
            return raw_text
        if len(raw) < 22 or (len(raw) - 6) % 16 != 0:
            return raw_text
        mg, ct = raw[:6], raw[6:]
        with self._key_lock:
            spec = self.keys.get(mg)
        if spec is None:
            return raw_text
        try:
            pt = _aes_decrypt(spec['key'], spec['iv'], ct).rstrip(b'0')
        except Exception:  # noqa: BLE001
            return raw_text
        return pt.decode('utf-8', 'replace')

    def session_key_hex(self):
        spec = self.keys.get(b'FZJH03')
        return spec['key'].decode('ascii', 'replace') if spec else ''

    # -------------------------------------------------------------- signature
    def verify_signature(self, headers, body, token='') -> dict:
        """校验服务器响应头签名（原版 BaseHttp:getDecyptResponseWithCheckCheat）。"""
        h = parse_headers(headers)
        t, n, sig = h.get('time'), h.get('nonce'), h.get('signature')
        raw = body if isinstance(body, (bytes, bytearray)) else str(body or '').encode('utf-8')
        tok = '' if token is None else str(token)
        res = {'ok': False, 'time': t, 'nonce': n, 'signature': sig,
               'expected': '', 'reason': ''}
        if not t or not n or not sig:
            res['reason'] = 'missing time/nonce/signature'
            return res
        exp = hashlib.md5(t.encode() + b'&' + n.encode() + b'&' + bytes(raw)
                          + b'&' + tok.encode()).hexdigest()
        res['expected'] = exp
        if sig.lower() == exp:
            res['ok'] = True
            res['reason'] = 'ok'
        else:
            res['reason'] = 'signature mismatch'
        return res

    # ---------------------------------------------------------- sync helpers
    def request_sync(self, method, url, headers=None, body=None, timeout=10):
        """同步请求：返回 (status, body_text, headers_text, error)。（给握手/冒烟用）"""
        err = None
        status = 0
        text = ''
        hdr_text = ''
        try:
            if requests is None:
                raise RuntimeError('requests 未安装: %s' % _REQ_ERR)
            m = str(method or 'GET').upper()
            hdrs = {str(k): ('' if v is None else str(v)) for k, v in (headers or {}).items()}
            data = None
            if body is not None:
                b = body if isinstance(body, (bytes, bytearray)) else str(body).encode('utf-8')
                if m in ('POST', 'PUT', 'PATCH') or len(b) > 0:
                    data = bytes(b)
            r = _session().request(m, str(url), headers=hdrs, data=data, timeout=float(timeout or 10))
            status = int(r.status_code)
            try:
                text = r.content.decode('utf-8')
            except UnicodeDecodeError:
                text = r.content.decode('utf-8', 'replace')
            hdr_text = ''.join('%s: %s\n' % (k, v) for k, v in r.headers.items())
        except Exception as e:  # noqa: BLE001
            err = '%s: %s' % (type(e).__name__, e)
        return status, text, hdr_text, err

    def handshake(self, url=None, timeout=10) -> dict:
        """同步 `exchange_publickey`：用 JHHU02 解开密钥表并登记会话 FZJH03 钥。"""
        u = url or (self.base_url.rstrip('/') + '/api/service/exchange_publickey')
        status, text, _hdr, err = self.request_sync('POST', u, body=b'', timeout=timeout)
        if err:
            raise RuntimeError('exchange_publickey 请求失败: %s' % err)
        if status != 200:
            raise RuntimeError('exchange_publickey HTTP %s' % status)
        pt = self.decrypt(text)
        doc = _json.loads(pt)
        if int(doc.get('errcode') or 0) != 0:
            raise RuntimeError('exchange_publickey errcode=%r' % doc.get('errcode'))
        n = self.register_keys(doc.get('data'))
        return {'status': status, 'errcode': 0, 'keys_registered': n,
                'session_key': self.session_key_hex(), 'plain': pt}

    # ---------------------------------------------------------------- workers
    def _do_request(self, rid, method, url, headers, body, timeout):
        status = 0
        text = ''
        hdr_text = ''
        err = None
        tname = threading.current_thread().name
        try:
            if requests is None:
                raise RuntimeError('requests 未安装: %s' % _REQ_ERR)
            m = str(method or 'GET').upper()
            hdrs = {str(k): str(v) for k, v in (headers or {}).items()}
            data = None
            if body is not None:
                b = body if isinstance(body, (bytes, bytearray)) else str(body).encode('utf-8')
                if m in ('POST', 'PUT', 'PATCH') or len(b) > 0:
                    data = bytes(b)
            r = _session().request(m, str(url), headers=hdrs, data=data, timeout=float(timeout or 10))
            status = int(r.status_code)
            try:
                text = r.content.decode('utf-8')
            except UnicodeDecodeError:
                text = r.content.decode('utf-8', 'replace')
            hdr_text = ''.join('%s: %s\n' % (k, v) for k, v in r.headers.items())
        except Exception as e:  # noqa: BLE001
            err = '%s: %s' % (type(e).__name__, e)
        res = {'id': rid, 'status': status, 'body': text, 'headers': hdr_text,
               'error': err, 'thread': tname}
        with self._lock:
            self._inflight.discard(rid)
            if rid in self._cancelled:
                self._cancelled.discard(rid)
                self._stats['cancelled'] += 1
                return
            self._stats['done'] += 1
            if status == 0:
                self._stats['failed'] += 1
        self._done.put(res)

    # ---------------------------------------------------------- Lua wrappers
    def _lua_submit(self, rid, method, url, headers, body, timeout):
        try:
            rid = int(rid)
            hdrs = _lua_headers(headers)
            meth = 'GET' if method is None else str(method)
            url = str(url or '')
            if body is None:
                b = ''
            elif isinstance(body, (str, bytes)):
                b = body if isinstance(body, bytes) else body
            else:
                b = str(body)
            to = float(timeout or 10)
            with self._lock:
                self._stats['submitted'] += 1
                self._inflight.add(rid)
            if self._closed:
                raise RuntimeError('runtime closed')
            self._executor.submit(self._do_request, rid, meth, url, hdrs, b, to)
            return True
        except Exception as e:  # noqa: BLE001
            with self._lock:
                self._stats['errors'] += 1
                self._inflight.discard(rid)
            return False

    def _lua_pop(self):
        try:
            r = self._done.get_nowait()
        except queue.Empty:
            return None
        t = self.L.table()
        t['id'] = int(r['id'])
        t['status'] = int(r['status'])
        t['body'] = r['body']
        t['headers'] = r['headers']
        t['thread'] = r['thread']
        if r.get('error') is not None:
            t['error'] = r['error']
        return t

    def _lua_cancel(self, rid):
        try:
            rid = int(rid)
        except Exception:  # noqa: BLE001
            return False
        with self._lock:
            self._cancelled.add(rid)
            self._inflight.discard(rid)
        return True

    def _lua_jm_encrypt(self, text, version=None):
        return self.encrypt(text, version)

    def _lua_jm_decrypt(self, text):
        return self.decrypt(text)

    def _lua_register_keys(self, payload):
        return self.register_keys(payload)

    def _lua_verify_signature(self, headers_text, body, token):
        res = self.verify_signature(headers_text, body, token)
        t = self.L.table()
        for k in ('ok', 'time', 'nonce', 'signature', 'expected', 'reason'):
            v = res.get(k)
            if v is not None:
                t[k] = v
        return t

    def _stats_snapshot(self) -> dict:
        with self._lock:
            s = dict(self._stats)
            s['inflight'] = len(self._inflight)
            s['pending'] = self._done.qsize()
        return s

    def _lua_stats(self):
        t = self.L.table()
        for k, v in self._stats_snapshot().items():
            t[k] = v
        return t

    def _lua_reset(self):
        with self._lock:
            self._cancelled.update(self._inflight)
            self._inflight.clear()
            self._stats = {k: 0 for k in self._stats}
        while True:
            try:
                self._done.get_nowait()
            except queue.Empty:
                break
        return True

    # ----------------------------------------------------------- Python API
    def stats(self) -> dict:
        return self._stats_snapshot()

    def reset(self):
        self._lua_reset()

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self._executor.shutdown(wait=True, cancel_futures=True)
        except TypeError:  # Python < 3.9
            self._executor.shutdown(wait=False)
        with self._lock:
            self._cancelled.update(self._inflight)
            self._inflight.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def attach(L=None, **kw) -> NetRuntime:
    """语法糖：建（或复用）运行时并挂上 `_PC_NET`。"""
    return NetRuntime(L, **kw)


if __name__ == '__main__':
    # 冒烟：连本机私服（没开则提示）；只做握手 + get_time
    net = NetRuntime()
    print('keys before:', sorted(k.decode() for k in net.keys))
    try:
        res = net.handshake()
        print('handshake ok:', res['errcode'], 'keys=', res['keys_registered'],
              'session_key=', res['session_key'][:8] + '…')
        status, text, hdrs, err = net.request_sync('GET', net.base_url + 'api/v5/get_time')
        print('get_time:', status, net.decrypt(text)[:120] if status == 200 else err)
        ok = status == 200 and err is None
    except Exception as e:  # noqa: BLE001
        print('FAIL:', e)
        ok = False
    finally:
        net.close()
    print('RESULT:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)
