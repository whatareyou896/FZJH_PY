# -*- coding: utf-8 -*-
"""pc_client/core/loader.py —— shim 注册表 + Lua 运行时装配（owner: core）

职责（只做这一件事）：
  1. 定义 shim 加载顺序 SHIM_ORDER（唯一权威）
  2. 建立 Lua 运行时（lupa），注入目录全局、package.path
  3. 按序 dofile 每个 shim（pc_client/shims/*.lua）

运行时版本（CORE-04 定稿）：默认 **Lua 5.2**（lupa.lua52）。
  原因：原版协程底座（CoroutineStack / AsyncFunction）在 xpcall 包裹的函数体里 yield，
  真机 LuaJIT 支持而标准 Lua 5.1 报 "attempt to yield across metamethod/C-call boundary"；
  Lua 5.2 原生支持 yield 跨 pcall/xpcall/metamethod 且保持 double 数字模型。
  00_env.lua 第 0 节补齐 5.1 专有 API（unpack/loadstring/setfenv/math.mod/table.maxn…）。
  需要对比 5.1 时可设环境变量 `PC_LUA_RUNTIME=51`。

所有需要“带 shim 的原版 Lua 环境”的入口（lua_host.py / 后续 boot.py / probes）都应
调用 `create_runtime()`，不要各自 dofile bootstrap.lua。

用法：
  from core.loader import create_runtime, SHIM_ORDER
  L = create_runtime()                       # 默认用 apk_decrypted/assets
  L = create_runtime(assets='.../apk_official_decrypted/assets')
  L = create_runtime(extra_path=['E:/PythonProject/fzjh_re/pc_client/probes/?.lua'])

自检：
  D:/software/python/python pc_client/core/loader.py
"""
from __future__ import annotations

import os
import sys

from lupa import lua51, lua52

HERE = os.path.dirname(os.path.abspath(__file__))      # pc_client/core
CLIENT_DIR = os.path.dirname(HERE)                     # pc_client
ROOT = os.path.dirname(CLIENT_DIR)                     # fzjh_re
SHIMS_DIR = os.path.join(CLIENT_DIR, 'shims')
DEFAULT_ASSETS = os.path.join(ROOT, 'apk_decrypted', 'assets')
BOOTSTRAP = os.path.join(CLIENT_DIR, 'bootstrap.lua')  # 兼容入口（转发到 shims）

# 运行时选择：'52'（默认，支持 yield 跨 xpcall）| '51'（旧基线，仅供对照）
_LUA_MODULES = {'51': lua51, '52': lua52}
LUA_RUNTIME = os.environ.get('PC_LUA_RUNTIME', '52')


def _runtime_module():
    return _LUA_MODULES.get(LUA_RUNTIME, lua52)

# 唯一权威的 shim 加载顺序（与 shims/README.md 保持一致；bootstrap.lua 同步此列表）
SHIM_ORDER = (
    '00_env.lua',      # 目录/常量/基础全局/时间/printTable/extends/cocos functions
    '10_cc.lua',       # cc / device / cc.exports / cc.UserDefault
    '20_third.lua',    # inherit / assertIsInstance / NewClass / requireWithEncrypt
    '30_helper.lua',   # 全局 Helper 工具表
    '40_storage.lua',  # DataBase / User / 加密表 stub / json
    '50_net.lua',      # HttpManager / cc.XMLHttpRequest
    '60_bus.lua',      # MainCoroutinePool / 事件总线
)

# shim -> 负责的后续任务（写进 shims/README.md；此处供 --list 输出）
SHIM_OWNERS = {
    '00_env.lua': 'core（CORE-00 定稿；缺口一律由 core 改）',
    '10_cc.lua': 'core（CORE-02 扩展）',
    '20_third.lua': 'core（CORE-03 扩展）',
    '30_helper.lua': 'core（CORE-04 补齐）',
    '40_storage.lua': 'core（CORE-01 真实化）',
    '50_net.lua': 'core（CORE-05 真实化）',
    '60_bus.lua': 'core（CORE-04 真实化）',
}


def _posix(p: str) -> str:
    return p.replace('\\', '/')


def build_pkg_path(assets: str = None, extra=None) -> str:
    """构造 package.path：extra 优先，其次原版 assets（src/ 与 res/），最后 pc_client/ 自身。"""
    a = _posix(assets or DEFAULT_ASSETS)
    c = _posix(CLIENT_DIR)
    parts = []
    for e in (extra or []):
        parts.append(_posix(e))
    parts += [
        a + '/src/?.lua',
        a + '/src/?/init.lua',
        a + '/?.lua',
        a + '/res/?.lua',
        a + '/res/?/init.lua',
        c + '/?.lua',
        c + '/?/init.lua',
    ]
    return ';'.join(parts)


def load_shims(L, shims_dir: str = None, names=None) -> list:
    """按序 dofile shim 文件；返回已加载文件名列表。"""
    d = _posix(shims_dir or SHIMS_DIR)
    dofile = L.globals().dofile
    loaded = []
    for n in (names or SHIM_ORDER):
        dofile(d + '/' + n)
        loaded.append(n)
    return loaded


def create_runtime(assets: str = None, extra_path=None):
    """建 Lua 运行时（默认 5.2）→ 注入全局/package.path → 加载全部 shim。"""
    L = _runtime_module().LuaRuntime(unpack_returned_tuples=True)
    g = L.globals()
    a = _posix(assets or DEFAULT_ASSETS)
    g.PC_ROOT = _posix(ROOT)
    g.PC_CLIENT_DIR = _posix(CLIENT_DIR)
    g.PC_SHIMS_DIR = _posix(SHIMS_DIR)
    g.PC_ASSETS = a
    L.execute('package.path = [[%s]]' % build_pkg_path(assets, extra_path))
    load_shims(L)
    return L


# --------------------------------------------------------------------- CLI
def _main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--list' in argv:
        print('SHIM_ORDER（pc_client/shims/）:')
        for i, n in enumerate(SHIM_ORDER, 1):
            p = os.path.join(SHIMS_DIR, n)
            size = os.path.getsize(p) if os.path.exists(p) else -1
            print('  %d. %-16s %6d B  owner: %s' % (i, n, size, SHIM_OWNERS.get(n, '?')))
        return 0
    # 默认自检：装配运行时并抽查关键全局是否存在
    L = create_runtime()
    g = L.globals()
    # 注：全局 Skill 是 lua_host.GameLua 加载 Skill 模块后挂回的，不属于 shim 层，故不在此列
    need = ['MapIsEmpty', 'clone', 'switch', 'GetTime', 'Helper', 'cc', 'User',
            'DataBase', 'MainCoroutinePool', 'HttpManager', 'PRINT_MODE',
            'class', 'iskindof', 'requireWithEncrypt']
    miss = [k for k in need if g[k] is None]
    print('shims loaded : %d/%d' % (len(SHIM_ORDER), len(SHIM_ORDER)))
    print('lua runtime  : %s (%s)' % (L.eval('_VERSION'), LUA_RUNTIME))
    print('PC_CLIENT_DIR: %s' % g.PC_CLIENT_DIR)
    print('PC_ASSETS    : %s' % g.PC_ASSETS)
    print('globals check: %d/%d %s' % (len(need) - len(miss), len(need),
                                       ('缺: ' + ', '.join(miss)) if miss else 'OK'))
    # 常量是否来自 constants.lua
    print('SKILL_METHOD_TYPE_QUANJIAO = %s' % g.SKILL_METHOD_TYPE_QUANJIAO)
    ok = not miss and g.SKILL_METHOD_TYPE_QUANJIAO is not None
    print('RESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(_main())
