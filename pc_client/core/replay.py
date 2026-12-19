# -*- coding: utf-8 -*-
"""pc_client/core/replay.py —— 接口录制/回放 + 未定义全局告警 + LogSystem 落文件（owner: core-replay，CORE-07）

解决三个测试基建问题：

1. **接口录制 / 回放（fixture）**
   - `FixtureStore`：fixture 目录 `pc_client/fixtures/`，文件命名 `<seq>_<endpoint>.json`
     （`seq` 两位编号，按首次录到的顺序递增）。
   - `RecordingNet(NetRuntime)`：与 CORE-05 的 `_PC_NET` 桥完全兼容，区别是每次
     `submit → pop` 的一对请求/响应会被落盘为 fixture；可选用 `seed_role` 在服务端
     无存档时合成一份“下载存档”响应（用握手登记到的 FZJH03 会话钥加密，与真服务端
     `download_user_file_2` 的线格式完全一致，并重算响应头签名）。
   - `ReplayNet(NetRuntime)`：离线回放桥，**不发任何网络请求**——`cc.XMLHttpRequest`
     的 `submit/pop` 直接从 `FixtureStore` 取录好的响应；`request_sync/handshake`
     等同步直连 API 一律抛错（防误用）。加解密/密钥登记沿用 `NetRuntime` 本体。
   - `StartupChainRunner`：用 **cc.XMLHttpRequest（经原版 `Net.handshake` / `Net.request`）**
     驱动启动链：握手 `exchange_publickey` → 闸门 `get_token/get_time/getWebConfig/
     get_partition_list2` → `download_user_file_2` → `DataBase:setRoleData` →
     `User:loadRole` → 拿到 Role 摘要（name/lv/exp/atk）。录制与回放跑的是**同一段 Lua**。

2. **统一未定义全局告警 + 汇总**
   - `UndefinedGlobalGuard.install(L)`：给 `_G` 挂 `__index` 元方法，读未定义全局时
     记一次（key → 次数 + 首次 traceback），首次打印 `[undef-global] <name>`；
     `snapshot()/summary_dict()/format_report()` 汇总，可 `write_log()` 落盘。

3. **LogSystem / MainLogSystem 落文件**
   - `ReplayLogger` + `install_lua_log_bridge(L, logger)`：包一层原版 `LogSystem.log`
     （`MainLogSystem` 与 `LogSystem` 同一张表），无论 `enabled` 与否都把日志追加到
     `pc_client/logs/logsystem.log`；replay 自身的阶段日志写 `pc_client/logs/replay.log`。

用法：
    from core.replay import FixtureStore, RecordingNet, ReplayNet, StartupChainRunner
    boot = BootRuntime(saves_dir=tmp); boot.assemble()
    store = FixtureStore()
    net = RecordingNet(boot.L, store, base_url=boot.net_root, seed_role=role)
    net.attach(boot.L)
    res = StartupChainRunner(boot, net).run()      # 录制
    ...
    net2 = ReplayNet(boot2.L, store, base_url=boot2.net_root)
    net2.attach(boot2.L)
    res2 = StartupChainRunner(boot2, net2).run()   # 离线回放（同 Lua 路径）

自检：D:/software/python/python pc_client/probes/replay/run.py
"""
from __future__ import annotations

import hashlib
import json as _json
import os
import queue
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(CLIENT_DIR)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

from core.boot import BootRuntime, MINIMAL_ROLE_DATA  # noqa: E402
from core.net import NetRuntime, _lua_headers  # noqa: E402

DEFAULT_FIXTURES_DIR = os.path.join(CLIENT_DIR, 'fixtures')
DEFAULT_LOGS_DIR = os.path.join(CLIENT_DIR, 'logs')

# 启动链必需的接口（fixture 数量应 >= 这个列表长度 = 6）
STARTUP_ENDPOINTS = [
    'exchange_publickey',
    'get_token',
    'get_time',
    'getWebConfig',
    'get_partition_list2',
    'download_user_file_2',
]


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def endpoint_of(url: str) -> str:
    """URL → 接口名（去掉 query / 结尾斜线，取最后一段路径）。"""
    s = str(url or '').split('?', 1)[0].rstrip('/')
    if not s:
        return 'root'
    seg = s.rsplit('/', 1)[-1]
    if seg in ('', 'api', 'v5', 'service'):
        return seg or 'root'
    return seg


def _now_iso() -> str:
    return time.strftime('%Y-%m-%d %H:%M:%S')


# ---------------------------------------------------------------------------
# 1. Fixture 存储
# ---------------------------------------------------------------------------
class FixtureStore:
    """`pc_client/fixtures/<seq>_<endpoint>.json` 的读写与回放游标。"""

    def __init__(self, dir_path: str = None):
        self.dir = dir_path or DEFAULT_FIXTURES_DIR
        self._cursor = {}      # endpoint -> 已消费的 fixture 下标
        self._loaded = None

    # ---- 录制侧 ----
    def clear(self):
        """删除目录里已有的 *.json（只清 fixture，不动其他文件）。"""
        if os.path.isdir(self.dir):
            for n in os.listdir(self.dir):
                if n.endswith('.json'):
                    try:
                        os.remove(os.path.join(self.dir, n))
                    except OSError:
                        pass
        self._loaded = None
        self._cursor = {}

    def save(self, entry: dict) -> str:
        """写一个 fixture；文件名 `<seq:02d>_<endpoint>.json`。"""
        os.makedirs(self.dir, exist_ok=True)
        seq = int(entry.get('seq') or 0)
        ep = str(entry.get('endpoint') or 'unknown')
        fn = '%02d_%s.json' % (seq, ep)
        path = os.path.join(self.dir, fn)
        entry = dict(entry)
        entry['file'] = fn
        with open(path, 'w', encoding='utf-8') as f:
            _json.dump(entry, f, ensure_ascii=False, indent=2)
        self._loaded = None
        return path

    # ---- 回放侧 ----
    def all(self) -> list:
        """按 seq 读回全部 fixture。"""
        out = []
        if os.path.isdir(self.dir):
            for n in sorted(os.listdir(self.dir)):
                if not n.endswith('.json'):
                    continue
                try:
                    with open(os.path.join(self.dir, n), encoding='utf-8') as f:
                        doc = _json.load(f)
                except Exception:  # noqa: BLE001
                    continue
                if isinstance(doc, dict):
                    doc.setdefault('file', n)
                    out.append(doc)
        out.sort(key=lambda d: (int(d.get('seq') or 0), str(d.get('file') or '')))
        self._loaded = out
        return out

    def reset(self):
        """重置回放游标（从头按序消费）。"""
        self._cursor = {}
        self._loaded = None

    def take(self, endpoint: str, method: str = None):
        """按 endpoint 取下一个未消费的 fixture（没有则回 None）。"""
        if self._loaded is None:
            self.all()
        idx = self._cursor.get(endpoint, 0)
        pool = [d for d in (self._loaded or []) if d.get('endpoint') == endpoint]
        if method:
            m_filtered = [d for d in pool if not d.get('method') or str(d.get('method')).upper() == str(method).upper()]
            if m_filtered:
                pool = m_filtered
        if idx >= len(pool):
            return None
        self._cursor[endpoint] = idx + 1
        return pool[idx]

    def stats(self) -> dict:
        items = self.all()
        return {
            'dir': self.dir,
            'count': len(items),
            'endpoints': [d.get('endpoint') for d in items],
            'seq': [d.get('seq') for d in items],
        }


# ---------------------------------------------------------------------------
# 2. 录制 / 回放网桥（与 50_net.lua 的 `_PC_NET` 同一契约）
# ---------------------------------------------------------------------------
def _result_to_lua(L, r: dict):
    t = L.table()
    t['id'] = int(r['id'])
    t['status'] = int(r.get('status') or 0)
    t['body'] = r.get('body') or ''
    t['headers'] = r.get('headers') or ''
    t['thread'] = r.get('thread') or ''
    if r.get('error') is not None:
        t['error'] = r['error']
    return t


def _synth_download_body(net, role_data: dict, token: str = '') -> str:
    """按服务端 `download_user_file_2` 线格式合成一份含角色的响应体。

    外层：JMForLua:encrypt(JSON, 'FZJH03')；内层 data：JMForLua:encrypt(JSON[role], 'FZJH03')。
    用握手登记到的 FZJH03 会话钥（`RecordingNet` 已 register_keys）。
    """
    inner = net.encrypt(_json.dumps([role_data], ensure_ascii=False), version='FZJH03')
    payload = _json.dumps({'errcode': 0, 'data': inner, 'rand_t': time.time()},
                          ensure_ascii=False)
    return net.encrypt(payload, version='FZJH03')


def _resign_headers(raw_headers: str, body: str, token: str) -> str:
    """按原版签名式 `md5(time & nonce & body & token)` 重算响应头 signature 行。"""
    if not raw_headers or not token:
        return raw_headers
    lines = str(raw_headers).splitlines()
    hdr = {}
    for ln in lines:
        if ':' in ln:
            k, v = ln.split(':', 1)
            hdr[k.strip().lower()] = v.strip()
    t, n = hdr.get('time'), hdr.get('nonce')
    if not t or not n:
        return raw_headers
    exp = hashlib.md5(('%s&%s&%s&%s' % (t, n, body, token)).encode('utf-8')).hexdigest()
    out = []
    for ln in lines:
        if ':' in ln and ln.split(':', 1)[0].strip().lower() == 'signature':
            out.append('signature: ' + exp)
        else:
            out.append(ln)
    return '\n'.join(out)


class RecordingNet(NetRuntime):
    """真实网络 + 把每次 HTTP 请求/响应落成 fixture。

    `seed_role`：当 `download_user_file_2` 真实响应 errcode!=0（本地私服无存档）时，
    用录到的会话 FZJH03 钥合成一份含 `seed_role` 的 errcode=0 响应返回并入库
    （fixture 标 `seeded: true`），使录制链也能走到 `User:loadRole`。
    """

    def __init__(self, L=None, store: FixtureStore = None, base_url: str = None,
                 seed_role: dict = None, logger=None):
        self.store = store or FixtureStore()
        self.seed_role = seed_role
        self.logger = logger
        self.recorded = []
        self._rec_reqs = {}
        self._rec_seq = 0
        self._token = ''
        super().__init__(L, base_url=base_url or 'http://127.0.0.1:7900/')

    def _lua_submit(self, rid, method, url, headers, body, timeout):
        ok = super()._lua_submit(rid, method, url, headers, body, timeout)
        try:
            self._rec_reqs[int(rid)] = {
                'method': str(method or 'GET').upper(),
                'url': str(url or ''),
                'headers': _lua_headers(headers),
                'body': '' if body is None else (body if isinstance(body, str) else str(body)),
            }
        except Exception:  # noqa: BLE001
            pass
        return ok

    def _lua_pop(self):
        try:
            r = self._done.get_nowait()
        except queue.Empty:
            return None
        rid = int(r.get('id') or 0)
        req = self._rec_reqs.pop(rid, {})
        url = req.get('url', '')
        ep = endpoint_of(url)
        status = int(r.get('status') or 0)
        body = r.get('body') or ''
        headers = r.get('headers') or ''
        seeded = False
        note = ''
        # 录到 get_token 时记下 token（后面重算 signature 用）
        if ep == 'get_token' and status == 200:
            try:
                doc = _json.loads(self.decrypt(body))
                tk = ((doc or {}).get('data') or {}).get('token')
                if tk:
                    self._token = str(tk)
            except Exception:  # noqa: BLE001
                pass
        # 私服无存档 → 合成下载响应（保持线格式一致）
        if ep == 'download_user_file_2' and status == 200 and self.seed_role is not None:
            err = None
            try:
                doc = _json.loads(self.decrypt(body))
                err = doc.get('errcode')
            except Exception:  # noqa: BLE001
                err = None
            if err != 0:
                body = _synth_download_body(self, self.seed_role, self._token)
                headers = _resign_headers(headers, body, self._token)
                r = dict(r)
                r['body'] = body
                r['headers'] = headers
                seeded = True
                note = 'server returned errcode=%r; seeded valid role response (FZJH03 session key)' % (err,)
        self._rec_seq += 1
        seq = self._rec_seq
        entry = {
            'seq': seq,
            'endpoint': ep,
            'method': req.get('method', 'GET'),
            'url': url,
            'status': status,
            'headers': headers,
            'body': body,
            'request_headers': req.get('headers', {}),
            'request_body': req.get('body', ''),
            'recorded_at': _now_iso(),
            'seeded': seeded,
        }
        if note:
            entry['note'] = note
        # 重建带替换后 body 的结果供 Lua 消费
        r2 = dict(r)
        r2['body'] = body
        r2['headers'] = headers
        try:
            path = self.store.save(entry)
            self.recorded.append({'seq': seq, 'endpoint': ep, 'status': status,
                                  'seeded': seeded, 'file': os.path.basename(path)})
            if self.logger is not None:
                self.logger.log('record #%02d %s -> %s (status=%s%s)' % (
                    seq, ep, os.path.basename(path), status, ', seeded' if seeded else ''))
        except Exception as e:  # noqa: BLE001
            if self.logger is not None:
                self.logger.log('record %s save failed: %s' % (ep, e))
        return _result_to_lua(self.L, r2)


class ReplayNet(NetRuntime):
    """离线回放桥：`submit` 不碰网络，结果直接来自 fixture 队列。"""

    def __init__(self, L=None, store: FixtureStore = None, base_url: str = None, logger=None):
        self.store = store or FixtureStore()
        self.logger = logger
        self.served = []       # 已回放的 endpoint 列表
        self.misses = []       # 未命中 fixture 的 endpoint
        self.network_calls = 0  # 任何试图走网络的计数（应为 0）
        super().__init__(L, base_url=base_url or 'http://127.0.0.1:7900/')

    def _lua_submit(self, rid, method, url, headers, body, timeout):
        ep = endpoint_of(url)
        fx = self.store.take(ep, method)
        if fx is None:
            self.misses.append(ep)
            res = {'id': rid, 'status': 0, 'body': '', 'headers': '',
                   'error': 'fixture miss: %s' % ep, 'thread': 'replay'}
            if self.logger is not None:
                self.logger.log('replay MISS %s (%s)' % (ep, url))
        else:
            res = {'id': rid, 'status': int(fx.get('status') or 200),
                   'body': fx.get('body') or '', 'headers': fx.get('headers') or '',
                   'error': None, 'thread': 'replay:%s' % ep}
            self.served.append(ep)
            if self.logger is not None:
                self.logger.log('replay %s <- %s (seq=%s, status=%s)' % (
                    ep, fx.get('file'), fx.get('seq'), fx.get('status')))
        self._done.put(res)
        return True

    # 离线保证：同步直连 API 一律拒绝
    def request_sync(self, *a, **kw):
        self.network_calls += 1
        raise RuntimeError('ReplayNet: network disabled in replay mode')

    def handshake(self, *a, **kw):
        self.network_calls += 1
        raise RuntimeError('ReplayNet: network disabled in replay mode')

    def _do_request(self, *a, **kw):
        self.network_calls += 1
        raise RuntimeError('ReplayNet: network disabled in replay mode')


# ---------------------------------------------------------------------------
# 3. 未定义全局告警 + 汇总
# ---------------------------------------------------------------------------
_GUARD_LUA = r'''
if rawget(_G, '__PC_UNDEF_GUARD') == nil then
    local rawget_, type_, pcall_, debug_ = rawget, type, pcall, debug
    local G = _G
    local st = { unknown = {}, order = {}, total = 0 }
    rawset(G, '__PC_UNDEF_GUARD', st)
    if rawget(G, '__PC_UNDEF_VERBOSE') == nil then rawset(G, '__PC_UNDEF_VERBOSE', true) end
    local mt = getmetatable(G) or {}
    local prev = mt.__index
    mt.__index = function(t, k)
        if type_(k) == 'string' and rawget_(G, k) == nil then
            local ent = st.unknown[k]
            if ent == nil then
                local tr = ''
                pcall_(function() tr = debug_.traceback('', 2) end)
                ent = { count = 0, trace = tr }
                st.unknown[k] = ent
                st.order[#st.order + 1] = k
                st.total = st.total + 1
                if rawget_(G, '__PC_UNDEF_VERBOSE') then
                    print('[undef-global] ' .. k)
                end
            end
            ent.count = ent.count + 1
        end
        if prev == nil then return nil end
        if type_(prev) == 'function' then return prev(t, k) end
        if type_(prev) == 'table' then return prev[k] end
        return nil
    end
    setmetatable(G, mt)
end
'''


class UndefinedGlobalGuard:
    """统一未定义全局告警：安装 `_G.__index` 钩子，记录 + 打印 + 汇总。"""

    def __init__(self):
        self.L = None
        self.logger = None
        self.warnings_emitted = []

    def install(self, L, verbose: bool = True, logger=None):
        self.L = L
        self.logger = logger
        if not verbose:
            L.globals()['__PC_UNDEF_VERBOSE'] = False
        L.execute(_GUARD_LUA)
        return self

    def snapshot(self) -> list:
        """返回 [{key, count, trace}]，按首次出现顺序。"""
        if self.L is None:
            return []
        L = self.L
        L.execute('''
            __PC_UNDEF_OUT = {}
            local st = rawget(_G, '__PC_UNDEF_GUARD')
            if st ~= nil then
                for i = 1, #st.order do
                    local k = st.order[i]
                    local e = st.unknown[k]
                    __PC_UNDEF_OUT[i] = { key = k, count = e.count, trace = e.trace or '' }
                end
            end
        ''')
        n = int(L.eval('#__PC_UNDEF_OUT'))
        out = []
        for i in range(1, n + 1):
            out.append({
                'key': str(L.eval('__PC_UNDEF_OUT[%d].key' % i)),
                'count': int(L.eval('__PC_UNDEF_OUT[%d].count' % i)),
                'trace': str(L.eval('__PC_UNDEF_OUT[%d].trace' % i)),
            })
        return out

    def summary_dict(self) -> dict:
        return {e['key']: e['count'] for e in self.snapshot()}

    def format_report(self, title: str = '未定义全局汇总') -> str:
        snap = self.snapshot()
        lines = ['== %s（%d 个符号）==' % (title, len(snap))]
        for e in snap:
            first = (e['trace'].strip().splitlines() or [''])[0]
            lines.append('  %-32s x%-5d %s' % (e['key'], e['count'], first[:110]))
        if not snap:
            lines.append('  （无）')
        return '\n'.join(lines)

    def write_log(self, path: str = None, logger=None):
        """把汇总写入 `pc_client/logs/undefined_globals.log`（并可选 logger）。"""
        text = self.format_report()
        path = path or os.path.join(DEFAULT_LOGS_DIR, 'undefined_globals.log')
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'a', encoding='utf-8') as f:
                f.write('[%s] %s\n' % (_now_iso(), text) + '\n')
        except OSError:
            pass
        if logger is not None:
            logger.log(text)
        return text


# ---------------------------------------------------------------------------
# 4. LogSystem / MainLogSystem 落文件
# ---------------------------------------------------------------------------
class ReplayLogger:
    """replay 阶段日志 + LogSystem 输出，落在 `pc_client/logs/`。"""

    def __init__(self, log_dir: str = None):
        self.dir = log_dir or DEFAULT_LOGS_DIR
        self.log_path = os.path.join(self.dir, 'replay.log')
        self.logsystem_path = os.path.join(self.dir, 'logsystem.log')
        self.lines = []
        self.logsystem_lines = []

    def _append(self, path, line):
        try:
            os.makedirs(self.dir, exist_ok=True)
            with open(path, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except OSError:
            pass

    def log(self, msg):
        line = '[%s] %s' % (time.strftime('%H:%M:%S'), msg)
        self.lines.append(line)
        self._append(self.log_path, line)
        return line

    def logsystem(self, msg):
        line = '[%s] %s' % (time.strftime('%H:%M:%S'), msg)
        self.logsystem_lines.append(line)
        self._append(self.logsystem_path, line)
        return line


_LOG_BRIDGE_LUA = r'''
-- 包一层原版 LogSystem.log（MainLogSystem 与 LogSystem 同一张表），把输出追加到 pc_client/logs/
local G = _G
local rawget_, type_, pcall_, tostring_ = rawget, type, pcall, tostring
local LS = rawget_(G, 'LogSystem')
if LS == nil then LS = rawget_(G, 'MainLogSystem') end
if LS ~= nil and rawget_(LS, '__pc_file_wrapped') == nil then
    rawset(LS, '__pc_file_wrapped', true)
    local orig_log = LS.log
    LS.log = function(self, ...)
        local n = select('#', ...)
        local parts = {}
        for i = 1, n do
            local v = select(i, ...)
            if type_(v) == 'table' then
                local ok, s = pcall_(function()
                    if rawget_(G, 'table') ~= nil and table.tostring ~= nil then
                        return table.tostring(v)
                    end
                    return tostring_(v)
                end)
                v = ok and s or tostring_(v)
            end
            parts[i] = tostring_(v)
        end
        local msg = table.concat(parts, ' ')
        local br = rawget_(G, '_PC_REPLAY')
        if br ~= nil and br.logsystem ~= nil then
            pcall_(br.logsystem, msg)
        end
        if orig_log ~= nil then
            return orig_log(self, ...)
        end
    end
    -- 同时把同一份输出挂到 MainLogSystem（若它是另一个表引用）
    local MLS = rawget_(G, 'MainLogSystem')
    if MLS ~= nil and MLS ~= LS and rawget_(MLS, '__pc_file_wrapped') == nil then
        rawset(MLS, '__pc_file_wrapped', true)
        MLS.log = LS.log
    end
end
'''


def install_lua_log_bridge(L, logger: ReplayLogger = None):
    """把 Lua 侧 `LogSystem` / `MainLogSystem` 输出接到 `pc_client/logs/logsystem.log`。"""
    logger = logger or ReplayLogger()
    g = L.globals()
    br = g['_PC_REPLAY'] or L.table()
    br['log'] = lambda msg: logger.log(str(msg))
    br['logsystem'] = lambda msg: logger.logsystem(str(msg))
    g['_PC_REPLAY'] = br
    # 若 boot 只挂了 MainLogSystem，同步一个 LogSystem 别名，两者输出同源
    if g['LogSystem'] is None and g['MainLogSystem'] is not None:
        g['LogSystem'] = g['MainLogSystem']
    L.execute(_LOG_BRIDGE_LUA)
    return logger


# ---------------------------------------------------------------------------
# 5. 启动链（Lua，经 cc.XMLHttpRequest / 原版 Net.*）—— 录制/回放共用同一段代码
# ---------------------------------------------------------------------------
_CHAIN_LUA = r'''
__CHAIN = { done = false, error = nil, steps = {}, summary = nil }

local function _step(name, ok, info)
    local n = #__CHAIN.steps + 1
    __CHAIN.steps[n] = { name = name, ok = (ok == true), info = tostring(info or "") }
end

local function _finish(err)
    if err ~= nil then __CHAIN.error = tostring(err) end
    __CHAIN.done = true
end

local _queue = {}

local function _next()
    local f = table.remove(_queue, 1)
    if f == nil then
        _finish(nil)
        return
    end
    local ok, err = pcall(f)
    if not ok then
        _finish("step error: " .. tostring(err))
    end
end

local function _get_doc(url, name, cb)
    Net.request("get", url, nil, "", 10, function(status, body)
        if status ~= 200 then
            _step(name, false, "HTTP " .. tostring(status))
            _finish("HTTP " .. tostring(status) .. " @" .. name)
            return
        end
        local plain = JMForLua:decrypt(body)
        local ok, doc = pcall(json.decode, plain)
        if not ok or type(doc) ~= "table" then
            _step(name, false, "bad json")
            _finish("bad json @" .. name)
            return
        end
        local okc = (tonumber(doc.errcode) == 0)
        _step(name, okc, "errcode=" .. tostring(doc.errcode))
        if not okc then
            _finish("errcode=" .. tostring(doc.errcode) .. " @" .. name)
            return
        end
        cb(doc)
    end)
end

local function _step_download()
    Net.request("get", DOMAIN .. "download_user_file_2", nil, "", 10, function(status, body)
        local name = "download_user_file_2"
        if status ~= 200 then
            _step(name, false, "HTTP " .. tostring(status))
            _finish("HTTP " .. tostring(status) .. " @ download_user_file_2")
            return
        end
        local plain = JMForLua:decrypt(body)
        local ok, doc = pcall(json.decode, plain)
        if not ok or type(doc) ~= "table" then
            _step(name, false, "bad json")
            _finish("bad json @ download_user_file_2")
            return
        end
        if tonumber(doc.errcode) ~= 0 then
            _step(name, false, "errcode=" .. tostring(doc.errcode))
            _finish("download errcode=" .. tostring(doc.errcode))
            return
        end
        if type(doc.data) ~= "string" then
            _step(name, false, "data not string")
            _finish("download data invalid")
            return
        end
        local inner = JMForLua:decrypt(doc.data)
        local ok2, arr = pcall(json.decode, inner)
        if not ok2 or type(arr) ~= "table" or type(arr[1]) ~= "table" then
            _step(name, false, "role data invalid")
            _finish("download role data invalid")
            return
        end
        local roleData = arr[1]
        local ok3, err3 = pcall(function()
            DataBase:setRoleData(roleData)
            User:loadRole()
        end)
        if not ok3 then
            _step(name, false, "loadRole error: " .. tostring(err3))
            _finish("loadRole error: " .. tostring(err3))
            return
        end
        local role = User:getRole()
        __CHAIN.summary = {
            name = role.name,
            lv = role:getLv(),
            exp = role:getExp(),
            atk = role:getFinalAttr("atk"),
            userid = role.userid,
        }
        _step(name, true, "userid=" .. tostring(role.userid) .. " lv=" .. tostring(role:getLv()))
        _next()
    end)
end

function __PC_REPLAY_START_CHAIN()
    __CHAIN = { done = false, error = nil, steps = {}, summary = nil }
    _queue = {
        function()
            Net.handshake(function(ok, info)
                _step("exchange_publickey", ok,
                    ok and ("keys=" .. tostring(info and info.keys)) or tostring(info and info.reason))
                if not ok then
                    _finish("handshake failed")
                    return
                end
                _next()
            end)
        end,
        function()
            _get_doc(DOMAIN .. "get_token", "get_token", function(doc)
                if type(doc.data) == "table" and doc.data.token ~= nil then
                    T_TOKEN = tostring(doc.data.token)
                end
                _next()
            end)
        end,
        function() _get_doc(DOMAIN .. "get_time", "get_time", function(doc) _next() end) end,
        function() _get_doc(DOMAIN .. "getWebConfig", "getWebConfig", function(doc) _next() end) end,
        function() _get_doc(DOMAIN .. "get_partition_list2", "get_partition_list2", function(doc) _next() end) end,
        _step_download,
    }
    _next()
end
'''


class StartupChainRunner:
    """驱动启动链（Lua 侧 cc.XMLHttpRequest）：握手 → 闸门 → 下载存档 → User:loadRole。"""

    def __init__(self, boot: BootRuntime, net, logger: ReplayLogger = None):
        self.boot = boot
        self.net = net
        self.logger = logger
        self.L = boot.L
        self.loop = None

    def run(self, max_frames: int = 600, timeout: float = 20.0) -> dict:
        from core.loop import MainLoop
        L = self.L
        self.loop = MainLoop(L)
        L.execute(_CHAIN_LUA)
        L.execute('__PC_REPLAY_START_CHAIN()')

        t0 = time.time()
        frames = 0
        while frames < max_frames and time.time() - t0 < timeout:
            if L.eval('__CHAIN.done') is True:
                break
            self.loop.tick(1.0 / 60)
            frames += 1
            time.sleep(0.004)  # 给后台 HTTP 线程 / 泵留真实墙钟（同 probes/net pump_until）

        done = bool(L.eval('__CHAIN.done'))
        error = L.eval('__CHAIN.error')
        n_steps = int(L.eval('#__CHAIN.steps'))
        steps = []
        for i in range(1, n_steps + 1):
            steps.append({
                'name': str(L.eval('__CHAIN.steps[%d].name' % i)),
                'ok': bool(L.eval('__CHAIN.steps[%d].ok' % i)),
                'info': str(L.eval('__CHAIN.steps[%d].info' % i)),
            })
        summary = None
        if L.eval('__CHAIN.summary') is not None:
            summary = {
                'name': str(L.eval('__CHAIN.summary.name')),
                'lv': L.eval('__CHAIN.summary.lv'),
                'exp': L.eval('__CHAIN.summary.exp'),
                'atk': L.eval('__CHAIN.summary.atk'),
                'userid': L.eval('__CHAIN.summary.userid'),
            }
        res = {
            'done': done,
            'ok': bool(done and error is None and summary is not None),
            'error': None if error is None else str(error),
            'steps': steps,
            'summary': summary,
            'frames': frames,
        }
        if self.logger is not None:
            self.logger.log('chain done=%s ok=%s frames=%d error=%r steps=%s' % (
                done, res['ok'], frames, res['error'],
                ', '.join('%s:%s' % (s['name'], 'OK' if s['ok'] else 'FAIL') for s in steps)))
        return res
