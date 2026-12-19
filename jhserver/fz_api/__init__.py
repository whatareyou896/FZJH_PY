# -*- coding: utf-8 -*-
"""按**功能**分模块的接口实现框架。

为什么要拆：
  1:1 还原放置江湖有 **500+ 个接口**，全塞在 `fz_boot_server.py` 一个文件里没法并行推进。
  拆成 `work/fz_api/<功能>.py` 之后，每个功能一个文件，可以同时开工、互不打架。

每个模块长这样（照抄这个模板）：

    NAME = 'meridian'                 # 模块名（日志用）
    TITLE = '经脉/静修室'              # 中文功能名（文档用）
    ENDPOINTS = [                     # 本模块负责的接口名（URL 最后一段，不带参数）
        'get_hidden_meridian_info',
        'start_thoroughfare_vessel',
    ]

    def handle(ctx):
        ep = ctx.endpoint
        if ep == 'get_hidden_meridian_info':
            ...
            return ctx.ok({'ygpill': 0, ...}, '★ 隐脉信息')
        if ep == 'start_thoroughfare_vessel':
            ...
            return ctx.ok({'version': 1}, '★ 开始冲穴')
        return None                   # 不是我的接口

约定：
  * `ctx.endpoint` 已经去掉 `/api/v5/` 前缀和后面的路径参数；
    `ctx.args` 是后面那几段（例：`get_zhenpinge_lottery_list/zhenpinge` → args=['zhenpinge']）。
  * `ctx.ok(data, note)` / `ctx.fail(errmsg, note)` 返回 `(已加密应答, 说明)`。
  * `ctx.body_obj` 是上行正文解出来的 JSON（解不出就是 {}）；`ctx.body_text` 是原文。
  * `ctx.headers` 是请求头（`userid` / `uuid` 等）。
  * 数据一律**从她自己的资源表里取**（`work/fz_luatable.py` 能解析 `res/script/**`），
    不要在代码里另造一套假数据 —— 我们要的是 1:1 还原。
"""
import importlib
import os
import pkgutil
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))

_MODULES = None
_ROUTES = {}
_LOADED_MTIME = 0.0

# 启动/登录关键接口：**任何功能模块都不许抢**（抢了会登不进去）
RESERVED = {
    'exchange_publickey', 'create_account', 'download_user_file_2',
    'get_game_user_info_2', 'get_token', 'get_partition_list2',
    'get_time', 'getWebConfig', 'getMd5List', 'checkUpdate',
}


class Ctx(object):
    """一次请求的上下文 + 应答工具。"""

    def __init__(self, path, headers, body, deps):
        self.path = path
        self.headers = headers or {}
        self.body = body or b''
        self.deps = deps                      # 宿主服务端注入的工具（enc_session/log/...）
        self.raw = path.split('/api/v5/', 1)[-1].split('?')[0]
        parts = [p for p in self.raw.split('/') if p]
        self.endpoint = parts[0] if parts else ''
        self.args = parts[1:]
        self.body_text = self._decode()
        self.body_obj = self._as_json()

    # ---------- 上行正文 ----------
    def _decode(self):
        """优先按"客户端密文"解；解不出来就当**明文**用。

        ★ 后者是为了自检探针（`/__probe/` 发的是明文 JSON）和排障方便；
          真客户端的正文一定能解开，所以不会走这条分支。
        """
        d = ''
        try:
            d = self.deps['decode_body'](self.body) or ''
        except Exception:                     # noqa: BLE001
            d = ''
        if not d and self.body and str(os.environ.get('FZ_DEV_TOOLS') or '') == '1':
            # ★ 明文回退只为开发探针（/__probe）保留；发布包默认关闭，
            #   避免同机应用绕过加密直接 POST 明文 JSON。
            try:
                d = self.body.decode('utf-8', 'replace')
            except Exception:                 # noqa: BLE001
                d = ''
        return d

    def _as_json(self):
        import json
        try:
            v = json.loads(self.body_text)
            return v if isinstance(v, dict) else {'_value': v}
        except Exception:                     # noqa: BLE001
            return {}

    def param(self, name, default=None):
        """从 JSON 正文或 key=value 文本里取一个参数。"""
        if name in self.body_obj:
            return self.body_obj[name]
        import re
        m = re.search(r'%s["\']?\s*[:=]\s*["\']?([^"&,\'}\]]*)' % re.escape(name), self.body_text)
        return m.group(1) if m else default

    def int_param(self, name, default=0):
        v = self.param(name)
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return default

    # ---------- 应答 ----------
    def enc(self, payload):
        return self.deps['enc_session'](payload)

    def ok(self, data, note=''):
        import time
        # ★ 只有 dict 才自动补 `dataVer`；**数组/其它类型原样回**
        #   （`'dataVer' not in 非空列表` 为真、`dict(列表)` 直接 ValueError —— 有模块踩过）。
        if isinstance(data, dict) and 'dataVer' not in data:
            data = dict(data)
            data['dataVer'] = self.deps['next_dataver']()
        return self.enc({'errcode': 0, 'data': data, 'rand_t': time.time()}), note

    def fail(self, errmsg, note='', errcode=1, data=None):
        import time
        payload = {'errcode': errcode, 'errmsg': errmsg, 'rand_t': time.time()}
        # Keep failure diagnostics machine-readable without changing callers
        # that only know the original three arguments.
        if isinstance(data, dict):
            payload['data'] = data
        return self.enc(payload), note

    # ---------- 常用 ----------
    def log(self, msg):
        self.deps['log'](msg)

    def data_file(self, name):
        # ★ 2026-10-27：按 identity/scopes 解析（role / account / world）。
        #   未迁移时 scopes.path() 仍返回旧根目录，行为与改造前一致。
        import fz_api.scopes as _S
        return _S.path(self, name)

    def load_json(self, name, default=None):
        import fz_api.scopes as _S
        return _S.load(self, name, default)

    def save_json(self, name, obj):
        import fz_api.scopes as _S
        return _S.save(self, name, obj)


def _newest_mtime():
    """fz_api/ 下所有 .py 的最新修改时间 —— 用来决定要不要热加载。"""
    newest = 0.0
    try:
        for n in os.listdir(HERE):
            if n.endswith('.py'):
                newest = max(newest, os.path.getmtime(os.path.join(HERE, n)))
    except OSError:
        pass
    return newest


def load_modules(force=False):
    """把 fz_api/ 下所有 .py 都 import 进来，建 endpoint → [module] 路由。

    ★ 带**热加载**：开发期新写的模块不用重启服务端（文件一变就重新 import）。
    """
    global _MODULES, _ROUTES, _LOADED_MTIME
    mt = _newest_mtime()
    if _MODULES is not None and not force and mt <= _LOADED_MTIME:
        return _MODULES
    if _MODULES:                              # 重新加载已改动的模块
        for m in _MODULES:
            try:
                importlib.reload(m)
            except Exception:                 # noqa: BLE001
                pass
    mods = []
    routes = {}
    seen = set()
    for info in sorted(pkgutil.iter_modules([HERE]), key=lambda i: i.name):
        if info.name.startswith('_'):
            continue
        try:
            if info.name in seen and _MODULES:
                m = next(x for x in _MODULES if x.__name__.endswith('.' + info.name))
            else:
                m = importlib.import_module('fz_api.' + info.name)
        except Exception as e:                # noqa: BLE001
            print('[api] 模块 %s 载入失败：%s' % (info.name, e))
            traceback.print_exc()
            continue
        seen.add(info.name)
        if not hasattr(m, 'handle') or not hasattr(m, 'ENDPOINTS'):
            continue
        mods.append(m)
        for ep in m.ENDPOINTS:
            routes.setdefault(ep, []).append(m)
    _MODULES, _ROUTES, _LOADED_MTIME = mods, routes, mt
    # ★ 撞车检测：同一接口被多个模块声明时，只有**模块名排序最前**的会生效（其余是死代码）。
    #   并行开发时很容易撞，所以这里主动报出来，别让它悄悄发生。
    dups = {ep: [getattr(m, 'NAME', '?') for m in ms] for ep, ms in routes.items() if len(ms) > 1}
    if dups:
        print('[api] ⚠ 有 %d 个接口被多个模块声明（前者生效）：' % len(dups))
        for ep in sorted(dups):
            print('      %-32s %s' % (ep, ' > '.join(dups[ep])))
    return mods


def stats():
    mods = load_modules()
    eps = set()
    for m in mods:
        eps.update(m.ENDPOINTS)
    return len(mods), len(eps)


def coverage():
    """[{模块名, 中文名, 接口数, 文件}]，给文档/自检用。"""
    out = []
    for m in load_modules():
        out.append({
            'name': getattr(m, 'NAME', m.__name__),
            'title': getattr(m, 'TITLE', ''),
            'count': len(m.ENDPOINTS),
            'file': os.path.basename(getattr(m, '__file__', '')),
        })
    return sorted(out, key=lambda d: d['name'])


def dispatch(ctx):
    """尝试用某个功能模块处理。命中返回 (应答, 说明)，没命中返回 None。"""
    load_modules()
    if ctx.endpoint in RESERVED:
        return None
    for m in _ROUTES.get(ctx.endpoint, ()):
        try:
            r = m.handle(ctx)
        except Exception as e:                # noqa: BLE001
            ctx.log('[api] %s.%s 抛异常：%s' % (getattr(m, 'NAME', '?'), ctx.endpoint, e))
            traceback.print_exc()
            return ctx.fail('服务器内部错误：%s' % e,
                            '★ %s 处理 %s 时异常' % (getattr(m, 'NAME', '?'), ctx.endpoint))
        if r is not None:
            return r
    return None
