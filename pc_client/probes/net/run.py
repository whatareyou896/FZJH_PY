# -*- coding: utf-8 -*-
"""pc_client/probes/net/run.py —— CORE-05 自检：网络传输 / 加解密 / 签名 / 握手 / 并发回调

验收项（退出码 0 = 全过）：
  1. 装配与常量
       DOMAIN = http://127.0.0.1:7900/api/v5/（PC_NET_ROOT=http://127.0.0.1:7900/）
       cc.XMLHttpRequest 真实化（new/open/setRequestHeader/send/getAllResponseHeaders/
       registerScriptHandler/abort/release + readyState/status/response/responseText）
       JMForLua / 真实 json（原版 third.json.json）/ _PC_NET 桥 / Net 辅助表
  2. JMForLua 容器（复用 jhserver/fz_crypto.py 的 JHHU02 + FZJH03 会话钥）
       JHHU02 / FZJH02 / FZJH03 往返、魔数前缀、空串、明文透传
  3. 握手 exchange_publickey（cc.XMLHttpRequest 异步路径）
       解开 JHHU02 响应 → 登记密钥表（FZJH03 会话钥与 jhserver/session_key.txt 一致）
  4. 四个接口（127.0.0.1:7900，私服没起时本脚本自动拉起 `--no-relay`）
       get_time     GET  → FZJH03 解密 → json.decode → errcode==0，data.time 为数字
       get_token    GET  → 取 T_TOKEN（供签名校验；真实启动链同款）
       getWebConfig GET  → errcode==0，data.PackageChecklist 存在；签名豁免
       create_account POST header userid=-1 → errcode==0，data.userid 数字；
                        响应头 time/nonce/signature 用 T_TOKEN 校验通过；错误 token 不通过
  5. 并发 10 个 XHR：回调不串（每个 tag 拿回自己的请求）、在后台线程执行、主线程回调
  6. 原版 third.http.Request 经 cc.XMLHttpRequest 跑通 get_time（集成）
  7. 无 _PC_NET 桥时不挂死（下一帧 status=0 失败回调）；pump 空闲自动摘除调度任务

用法：
  D:/software/python/python pc_client/probes/net/run.py
"""
from __future__ import annotations

import binascii
import os
import random
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT_DIR)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from core.loader import create_runtime  # noqa: E402
from core.loop import MainLoop  # noqa: E402
from core.net import NetRuntime  # noqa: E402

PORT = 7900
FAILS = []
OKS = [0]


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


def lua_to_py(v, depth=0):
    """lupa Lua table -> Python dict/list。"""
    if depth > 24:
        return '<max-depth>'
    if hasattr(v, 'items') and hasattr(v, 'keys') and not isinstance(v, (dict, list, tuple, str, bytes)):
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [lua_to_py(v[k], depth + 1) for k in range(1, len(keys) + 1)]
        return {str(k): lua_to_py(val, depth + 1) for k, val in v.items()}
    if isinstance(v, (list, tuple)):
        return [lua_to_py(x, depth + 1) for x in v]
    return v


def _port_open(port=PORT, timeout=0.25):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect(('127.0.0.1', int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


class LocalServer:
    """127.0.0.1:PORT 私服：已开着就复用；没开就临时拉起并跑完关闭。"""

    def __init__(self, port=PORT):
        self.port = port
        self.proc = None
        self.log = None

    def __enter__(self):
        if _port_open(self.port):
            print('  [server] reuse 127.0.0.1:%d (already running)' % self.port)
            return self
        jh = os.path.join(ROOT, 'jhserver')
        script = os.path.join(jh, 'fz_boot_server.py')
        if not os.path.isfile(script):
            raise RuntimeError('找不到私服脚本: %s' % script)
        self.log = tempfile.TemporaryFile(mode='w+', encoding='utf-8', errors='replace')
        cmd = [sys.executable, 'fz_boot_server.py', '--port', str(self.port), '--no-relay']
        self.proc = subprocess.Popen(cmd, cwd=jh, stdout=self.log, stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 30:
            if _port_open(self.port):
                print('  [server] started jhserver 127.0.0.1:%d（%.1fs）' % (self.port, time.time() - t0))
                return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        out = ''
        try:
            self.log.seek(0)
            out = self.log.read()[-2000:]
        except Exception:  # noqa: BLE001
            pass
        self.__exit__(None, None, None)
        raise RuntimeError('私服启动失败（127.0.0.1:%d）:\n%s' % (self.port, out))

    def __exit__(self, *exc):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    self.proc.kill()
                    self.proc.wait(timeout=3)
                except Exception:  # noqa: BLE001
                    pass
            self.proc = None
        if self.log is not None:
            try:
                self.log.close()
            except Exception:  # noqa: BLE001
                pass
            self.log = None
        return False


def pump_until(loop, pred, timeout=15.0, dt=1.0 / 60, sleep=0.004):
    """在主线程按帧推进循环，直到 pred() 为真 / 超时（等后台线程完成 + pump 派发回调）。"""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred():
            return True
        loop.tick(dt)
        time.sleep(sleep)
    return bool(pred())


# ---------------------------------------------------------------------------
def test_wiring(L, net, loop):
    sec('1. 装配与常量')
    g = L.globals()
    ev = L.eval
    chk('DOMAIN == http://127.0.0.1:7900/api/v5/', ev('DOMAIN') == 'http://127.0.0.1:7900/api/v5/', ev('DOMAIN'))
    chk('PC_NET_ROOT == http://127.0.0.1:7900/', ev('PC_NET_ROOT') == 'http://127.0.0.1:7900/', ev('PC_NET_ROOT'))
    chk('cc.XMLHttpRequest 已真实化（new 存在）',
        ev('type(cc.XMLHttpRequest) == "table" and type(cc.XMLHttpRequest.new) == "function"'))
    chk('响应类型常量 0..4 齐备',
        ev('cc.XMLHTTPREQUEST_RESPONSE_STRING == 0 and cc.XMLHTTPREQUEST_RESPONSE_ARRAY_BUFFER == 1 '
           'and cc.XMLHTTPREQUEST_RESPONSE_BLOB == 2 and cc.XMLHTTPREQUEST_RESPONSE_DOCUMENT == 3 '
           'and cc.XMLHTTPREQUEST_RESPONSE_JSON == 4'))
    b = g['_PC_NET']
    need = ('submit', 'pop', 'cancel', 'jm_encrypt', 'jm_decrypt', 'register_keys',
            'verify_signature', 'stats', 'reset')
    miss = [k for k in need if b is None or b[k] is None]
    chk('_PC_NET 桥齐备（%d 项）' % len(need), not miss, miss)
    chk('JMForLua:encrypt/decrypt 存在',
        ev('type(JMForLua) == "table" and type(JMForLua.encrypt) == "function" and type(JMForLua.decrypt) == "function"'))
    chk('全局 json 为原版真实现（third.json.json）',
        ev('type(json) == "table" and json._version ~= nil and json.decode([[{"a":1,"b":"x"}]]).a == 1 '
           'and json.decode([[{"a":1,"b":"x"}]]).b == "x" and json.encode({}) ~= nil'))
    chk('Net 辅助表（parse_headers/verify_signature/handshake/request）',
        ev('type(Net) == "table" and type(Net.parse_headers) == "function" '
           'and type(Net.verify_signature) == "function" and type(Net.handshake) == "function" '
           'and type(Net.request) == "function"'))
    xok = ev('''(function()
        local x = cc.XMLHttpRequest:new()
        x.responseType = cc.XMLHTTPREQUEST_RESPONSE_STRING
        local ok = type(x.open) == "function" and type(x.send) == "function"
            and type(x.setRequestHeader) == "function" and type(x.getAllResponseHeaders) == "function"
            and type(x.registerScriptHandler) == "function" and type(x.abort) == "function"
            and type(x.release) == "function"
            and x.readyState == 0 and x.status == 0 and x.responseText == "" and x.response == ""
            and x.timeout == 10
        return ok
    end)()''')
    chk('XHR 实例字段与方法齐备（readyState/status/response/responseText/timeout…）', bool(xok))


def test_jm_crypto(L, net):
    sec('2. JMForLua 容器（JHHU02 固定钥 / FZJH02 / FZJH03 会话钥）')
    r = L.eval('''(function()
        local e  = JMForLua:encrypt("save-test")
        local d  = JMForLua:decrypt(e)
        local e2 = JMForLua:encrypt("x", "FZJH02")
        local d2 = JMForLua:decrypt(e2)
        local e3 = JMForLua:encrypt("hello-会话", "FZJH03")
        local d3 = JMForLua:decrypt(e3)
        return e, d, e2, d2, e3, d3,
               JMForLua:encrypt("") == "",
               JMForLua:decrypt("not-a-container") == "not-a-container",
               JMForLua:decrypt(nil) == nil,
               JMForLua:encrypt(nil) == nil
    end)()''')
    e, d, e2, d2, e3, d3, empty_ok, plain_ok, nil_d, nil_e = r
    p_jhhu = binascii.hexlify(b'JHHU02').decode()
    p_fzjh02 = binascii.hexlify(b'FZJH02').decode()
    p_fzjh03 = binascii.hexlify(b'FZJH03').decode()
    chk('默认 encrypt → JHHU02 容器（魔数前缀 %s）' % p_jhhu, str(e).startswith(p_jhhu), str(e)[:20])
    chk('JHHU02 往返 "save-test"', d == 'save-test', d)
    chk('FZJH02 魔数前缀 %s 且往返' % p_fzjh02, str(e2).startswith(p_fzjh02) and d2 == 'x', (str(e2)[:20], d2))
    chk('FZJH03 魔数前缀 %s 且 UTF-8 往返' % p_fzjh03, str(e3).startswith(p_fzjh03) and d3 == 'hello-会话', (str(e3)[:20], d3))
    chk('空串 encrypt→""、明文 decrypt 原样、nil 透传', bool(empty_ok) and bool(plain_ok) and bool(nil_d) and bool(nil_e))
    # 刚建连时 FZJH03 用的是 fz_crypto 内置固定钥（不是服务器会话钥）
    chk('密钥表初始含 JHHU02/FZJH02/FZJH03/FXXF03',
        all(k in net.keys for k in (b'JHHU02', b'FZJH02', b'FZJH03', b'FXXF03')),
        sorted(k.decode('ascii', 'replace') for k in net.keys))


def test_handshake(L, net, loop):
    sec('3. exchange_publickey 握手（异步 cc.XMLHttpRequest）')
    L.execute('''
        PROBE_HS = { done = false }
        Net.handshake(function(ok, info)
            PROBE_HS = {
                done = true, ok = ok,
                keys = info and info.keys or -1,
                errcode = info and info.errcode or -99,
                reason = info and info.reason or nil,
            }
        end)
    ''')
    ok = pump_until(loop, lambda: bool(L.eval('PROBE_HS.done')))
    hs = lua_to_py(L.eval('PROBE_HS'))
    chk('握手回调已到达（XHR 异步 + 主线程 pump）', ok and hs.get('done') is True, hs)
    chk('握手 ok=true / errcode=0 / 登记 3 把密钥',
        hs.get('ok') is True and hs.get('errcode') == 0 and hs.get('keys') == 3, hs)

    key = net.session_key_hex()
    kf = os.path.join(ROOT, 'jhserver', 'session_key.txt')
    try:
        expect = open(kf, encoding='ascii').read().strip()
    except OSError:
        expect = ''
    chk('FZJH03 会话钥 = 私服 session_key.txt（32 位 ASCII）',
        len(key) == 32 and bool(expect) and key == expect,
        'got=%r expect=%r' % (key[:10], expect[:10]))
    rt = L.eval('JMForLua:decrypt(JMForLua:encrypt("after-hs", "FZJH03"))')
    chk('握手后 FZJH03 会话钥加解密往返', rt == 'after-hs', rt)
    # Python 同步握手辅助也应得到同一会话钥
    res = net.handshake()
    chk('net.handshake() 同步辅助：errcode=0 / 3 把 key / 同会话钥',
        res.get('errcode') == 0 and res.get('keys_registered') == 3 and res.get('session_key') == key, res)
    return key


def _request_once(L, loop, lua_code, marker='PROBE_R.done'):
    L.execute(lua_code)
    ok = pump_until(loop, lambda: bool(L.eval(marker)))
    return ok, lua_to_py(L.eval(marker.rsplit('.', 1)[0]))


def test_endpoints(L, net, loop):
    sec('4. 四个接口（127.0.0.1:7900）')

    # 4.1 get_time
    ok, r = _request_once(L, loop, '''
        PROBE_R = { done = false }
        Net.request("get", DOMAIN .. "get_time", nil, "", 10, function(status, body, xhr)
            local plain = JMForLua:decrypt(body)
            local okj, doc = pcall(json.decode, plain)
            PROBE_R = {
                done = true, status = status, ok = okj and type(doc) == "table",
                errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                time = (okj and type(doc) == "table" and doc.data) and doc.data.time or nil,
                plain = plain, headers = xhr:getAllResponseHeaders(), body = body,
            }
        end)
    ''')
    chk('get_time 回调到达', ok and r.get('done') is True)
    chk('get_time HTTP 200 + errcode==0 + data.time 为数字',
        r.get('status') == 200 and r.get('errcode') == 0 and isinstance(r.get('time'), (int, float)) and r['time'] > 0, r)
    print('  get_time     -> status=%s errcode=%s data.time=%s | plain=%s'
          % (r.get('status'), r.get('errcode'), r.get('time'), str(r.get('plain'))[:110]))
    chk('get_time 响应头为明文头（Content-Type）且签名豁免',
        'content-type' in str(r.get('headers')).lower() and bool(L.eval('Net.is_signature_exempt(DOMAIN .. "get_time")')))

    # 4.2 get_token（额外：拿 T_TOKEN 给 create_account 的响应签名校验用）
    ok, r = _request_once(L, loop, '''
        PROBE_R = { done = false }
        Net.request("get", DOMAIN .. "get_token", nil, "", 10, function(status, body, xhr)
            local plain = JMForLua:decrypt(body)
            local okj, doc = pcall(json.decode, plain)
            local tok = (okj and type(doc) == "table" and doc.data) and doc.data.token or nil
            if tok ~= nil then T_TOKEN = tok end
            PROBE_R = {
                done = true, status = status, errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                token = tok, plain = plain,
            }
        end)
    ''')
    tok = r.get('token')
    chk('get_token HTTP 200 + errcode==0 + 返回 32 位 token',
        ok and r.get('status') == 200 and r.get('errcode') == 0 and isinstance(tok, str) and len(tok) == 32, r)
    chk('T_TOKEN 已回填到全局', L.eval('T_TOKEN') == tok)
    print('  get_token    -> status=%s errcode=%s token=%s…' % (r.get('status'), r.get('errcode'), str(tok)[:8]))

    # 4.3 getWebConfig
    ok, r = _request_once(L, loop, '''
        PROBE_R = { done = false }
        Net.request("get", DOMAIN .. "getWebConfig", nil, "", 10, function(status, body, xhr)
            local plain = JMForLua:decrypt(body)
            local okj, doc = pcall(json.decode, plain)
            local has_pc = okj and type(doc) == "table" and type(doc.data) == "table"
                and doc.data.PackageChecklist ~= nil
            PROBE_R = {
                done = true, status = status, ok = okj and type(doc) == "table",
                errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                has_package_checklist = has_pc and true or false,
                plain = plain, headers = xhr:getAllResponseHeaders(), body = body,
            }
        end)
    ''')
    chk('getWebConfig 回调到达', ok and r.get('done') is True)
    chk('getWebConfig HTTP 200 + errcode==0 + data.PackageChecklist 存在',
        r.get('status') == 200 and r.get('errcode') == 0 and r.get('has_package_checklist') is True,
        {k: r.get(k) for k in ('status', 'errcode', 'has_package_checklist')})
    hdr_map = lua_to_py(L.eval('Net.parse_headers(PROBE_R.headers)'))
    chk('getWebConfig 属签名豁免（无 time/nonce/signature 头）',
        'signature' not in hdr_map and bool(L.eval('Net.is_signature_exempt(DOMAIN .. "getWebConfig")')))
    print('  getWebConfig -> status=%s errcode=%s packageChecklist=%s | plain=%s'
          % (r.get('status'), r.get('errcode'), r.get('has_package_checklist'), str(r.get('plain'))[:110]))

    # 4.4 create_account（POST + header userid=-1 + 空 body；响应头带签名）
    ok, r = _request_once(L, loop, '''
        PROBE_R = { done = false }
        Net.request("post", DOMAIN .. "create_account", { userid = "-1" }, "", 10, function(status, body, xhr)
            local plain = JMForLua:decrypt(body)
            local hdrs = xhr:getAllResponseHeaders()
            local okj, doc = pcall(json.decode, plain)
            local sig_ok, sig_map, sig_exp = Net.verify_signature(hdrs, body, T_TOKEN)
            local sig_bad = Net.verify_signature(hdrs, body, "wrong-token-0000")
            PROBE_R = {
                done = true, status = status, ok = okj and type(doc) == "table",
                errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                userid = (okj and type(doc) == "table" and type(doc.data) == "table") and doc.data.userid or nil,
                plain = plain, headers = hdrs, body = body,
                sig_ok = sig_ok, sig_exp = sig_exp,
                sig_time = sig_map and sig_map["time"] or nil,
                sig_nonce = sig_map and sig_map["nonce"] or nil,
                sig_value = sig_map and sig_map["signature"] or nil,
                sig_bad_ok = sig_bad and true or false,
            }
        end)
    ''')
    chk('create_account 回调到达', ok and r.get('done') is True)
    chk('create_account HTTP 200 + errcode==0 + data.userid 为正数',
        r.get('status') == 200 and r.get('errcode') == 0 and isinstance(r.get('userid'), (int, float)) and r['userid'] > 0,
        {k: r.get(k) for k in ('status', 'errcode', 'userid')})
    chk('create_account 响应带 time/nonce/signature 头',
        bool(r.get('sig_time')) and bool(r.get('sig_nonce')) and bool(r.get('sig_value')),
        {k: r.get(k) for k in ('sig_time', 'sig_nonce', 'sig_value')})
    chk('Lua Net.verify_signature(headers, body, T_TOKEN) == true',
        r.get('sig_ok') is True and isinstance(r.get('sig_exp'), str) and len(r['sig_exp']) == 32)
    chk('错误 token 时 Net.verify_signature == false', r.get('sig_bad_ok') is False)
    py_sig = net.verify_signature(r.get('headers'), r.get('body'), tok)
    chk('Python verify_signature 交叉校验 OK', py_sig.get('ok') is True, py_sig)
    chk('create_account 不属签名豁免', bool(L.eval('Net.is_signature_exempt(DOMAIN .. "create_account") == false')))
    print('  create_account -> status=%s errcode=%s data.userid=%s | plain=%s'
          % (r.get('status'), r.get('errcode'), r.get('userid'), str(r.get('plain'))[:110]))
    print('  signature    -> time=%s nonce=%s sig=%s… verify=%s'
          % (r.get('sig_time'), r.get('sig_nonce'), str(r.get('sig_value'))[:12], r.get('sig_ok')))

    # 4.4b create_account(userid=-3) + FZJH03 加密 body（验证请求体加密链路）
    ok, rb = _request_once(L, loop, '''
        PROBE_R = { done = false }
        local enc = JMForLua:encrypt(json.encode({ roleData = { lv = 1 } }), "FZJH03")
        Net.request("post", DOMAIN .. "create_account", { userid = "-3" }, enc, 10, function(status, body, xhr)
            local plain = JMForLua:decrypt(body)
            local okj, doc = pcall(json.decode, plain)
            local sig_ok = Net.verify_signature(xhr:getAllResponseHeaders(), body, T_TOKEN)
            PROBE_R = {
                done = true, status = status,
                errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                userid = (okj and type(doc) == "table" and type(doc.data) == "table") and doc.data.userid or nil,
                body_len = #enc, same_len = (#enc == 384),
                sig_ok = sig_ok and true or false,
            }
        end)
    ''')
    chk('create_account(userid=-3, FZJH03 加密请求体) HTTP 200 + errcode==0 + 签名校验通过',
        ok and rb.get('errcode') == 0 and rb.get('status') == 200 and isinstance(rb.get('userid'), (int, float)) and rb.get('sig_ok') is True,
        rb)
    blen = rb.get('body_len')
    chk('JMForLua:encrypt(JSON, "FZJH03") 输出为 JHHU 容器 hex（6+16n 字节 → hex 长 12+32n）',
        isinstance(blen, int) and blen >= 44 and (blen - 12) % 32 == 0 and
        bool(L.eval('JMForLua:decrypt(JMForLua:encrypt("x", "FZJH03")) == "x"')), blen)


def test_concurrency(L, net, loop):
    sec('5. 并发 10 个 XHR：回调不串 / 后台线程 / 主线程回调')
    L.execute('''
        PROBE_CONC = { done = 0, results = {} }
        for i = 1, 10 do
            local tag = i
            Net.request("get", DOMAIN .. "get_time?probe=" .. i, nil, "", 10, function(status, body, xhr)
                local plain = JMForLua:decrypt(body)
                local okj, doc = pcall(json.decode, plain)
                PROBE_CONC.results[tag] = {
                    tag = tag,
                    url = xhr._url,
                    status = status,
                    ok = (okj and type(doc) == "table" and doc.errcode == 0) and true or false,
                    errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                    time = (okj and type(doc) == "table" and doc.data) and doc.data.time or nil,
                    worker = xhr._worker_thread,
                }
                PROBE_CONC.done = PROBE_CONC.done + 1
            end)
        end
    ''')
    ok = pump_until(loop, lambda: int(L.eval('PROBE_CONC.done') or 0) >= 10, timeout=20.0)
    res = lua_to_py(L.eval('PROBE_CONC.results'))
    if isinstance(res, list):
        res_map = {i + 1: e for i, e in enumerate(res)}
    else:
        res_map = {i: res.get(str(i)) for i in range(1, 11)}
    cnt = int(L.eval('PROBE_CONC.done') or 0)
    chk('10 个并发请求全部回调（done==10）', ok and cnt == 10, cnt)
    good = 0
    matched = 0
    workers = set()
    for i in range(1, 11):
        e = res_map.get(i)
        if not isinstance(e, dict):
            continue
        if e.get('status') == 200 and e.get('ok') is True and isinstance(e.get('time'), (int, float)):
            good += 1
        if str(e.get('url', '')).endswith('?probe=%d' % i) and e.get('tag') == i:
            matched += 1
        w = str(e.get('worker') or '')
        if w:
            workers.add(w)
    chk('10/10 响应均为 HTTP 200 + errcode==0 + data.time 数字', good == 10, good)
    chk('10/10 回调与自己的请求一一对应（tag 与 URL ?probe=i 匹配）', matched == 10, matched)
    main_name = threading.current_thread().name
    chk('网络执行在后台线程池（线程名 pc-http-*，非主线程 %s）' % main_name,
        bool(workers) and all(w.startswith('pc-http') and w != main_name for w in workers),
        sorted(workers))
    st = net.stats()
    chk('完成后无在途/待取结果（inflight=0, pending=0）',
        st.get('inflight') == 0 and st.get('pending') == 0, st)


def test_request_lua(L, loop):
    sec('6. 原版 third.http.Request 经 cc.XMLHttpRequest 跑通')
    ok = True
    detail = ''
    try:
        L.execute('''
            PROBE_REQ = { done = false }
            local Request = require("third.http.Request")
            local req = Request:create()
            req:setMethod("get")
               :setUrl(DOMAIN .. "get_time")
               :setResponseCallback(function(status, response, request)
                    local plain = JMForLua:decrypt(response)
                    local okj, doc = pcall(json.decode, plain)
                    PROBE_REQ = {
                        done = true, status = status,
                        errcode = (okj and type(doc) == "table") and doc.errcode or -1,
                        time = (okj and type(doc) == "table" and doc.data) and doc.data.time or nil,
                        has_headers = type(request:getAllResponseHeaders()) == "string",
                    }
                end)
               :send()
        ''')
        ok = pump_until(loop, lambda: bool(L.eval('PROBE_REQ.done')), timeout=10.0)
        detail = lua_to_py(L.eval('PROBE_REQ'))
    except Exception as e:  # noqa: BLE001
        ok = False
        detail = '%s: %s' % (type(e).__name__, e)
    chk('third.http.Request:create() → setMethod/setUrl/setResponseCallback/send 经 XHR 完成',
        ok and isinstance(detail, dict) and detail.get('status') == 200 and detail.get('errcode') == 0
        and isinstance(detail.get('time'), (int, float)), detail)


def test_fallback_and_no_residual(L, net, loop):
    sec('7. 无桥降级与调度器无残留')
    # 7.1 另一个裸运行时（没挂 NetRuntime）：XHR 下一帧失败回调，不挂死
    L2 = create_runtime()
    loop2 = MainLoop(L2)
    L2.execute('''
        PROBE_NOBRIDGE = { done = false }
        local x = cc.XMLHttpRequest:new()
        x:open("get", "http://127.0.0.1:7900/api/v5/get_time", true)
        x:registerScriptHandler(function()
            PROBE_NOBRIDGE = { done = true, status = x.status, err = x._error, rs = x.readyState }
        end)
        x:send()
    ''')
    ok2 = pump_until(loop2, lambda: bool(L2.eval('PROBE_NOBRIDGE.done')), timeout=3.0)
    nb = lua_to_py(L2.eval('PROBE_NOBRIDGE'))
    chk('无 _PC_NET 时下一帧以 status=0 失败回调（不挂死）',
        ok2 and nb.get('done') is True and nb.get('status') == 0 and 'no _PC_NET bridge' in str(nb.get('err')), nb)
    chk('裸运行时无残留 pump 调度', L2.eval('_PC_CC.pending()') == 0, L2.eval('_PC_CC.pending()'))
    # 7.2 主运行时：所有请求完成后 pump 自动摘除，_PC_CC.pending()==0
    for _ in range(3):
        loop.tick(1.0 / 60)
    loop.cc.silent(True)
    chk('主运行时 _PC_CC.pending()==0（pump 空闲自动摘除）', L.eval('_PC_CC.pending()') == 0,
        L.eval('_PC_CC.pending()'))
    chk('MainLoop 无错误记录', len(loop.errors()) == 0, loop.errors())


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    print('CORE-05 网络传输 + 加解密 + 签名 + 握手 自检')
    random.seed(5)
    with LocalServer(PORT):
        L = create_runtime()
        net = None
        try:
            net = NetRuntime(L)
            loop = MainLoop(L)
            test_wiring(L, net, loop)
            test_jm_crypto(L, net)
            test_handshake(L, net, loop)
            test_endpoints(L, net, loop)
            test_concurrency(L, net, loop)
            test_request_lua(L, loop)
            test_fallback_and_no_residual(L, net, loop)
        finally:
            if net is not None:
                try:
                    net.close()
                except Exception:  # noqa: BLE001
                    pass
    print('\n== CORE-05 自检汇总 ==')
    print('通过 %d 项，失败 %d 项' % (OKS[0], len(FAILS)))
    if FAILS:
        print('失败项:', '; '.join(FAILS))
    print('RESULT:', 'PASS' if not FAILS else 'FAIL')
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
