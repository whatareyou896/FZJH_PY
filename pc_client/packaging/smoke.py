# -*- coding: utf-8 -*-
"""packaging/smoke.py —— INT-03 打包验收自检（verify，可复跑，rc=0）。

校验内容：
  1. 打包产物存在：dist/FZJHClient/FZJHClient.exe + _internal/ + apk_decrypted/assets/
  2. 关键模块/依赖随包：lupa lua52 pyd、PyQt5 QtWidgets、shims、assets 源码树
  3. offscreen 启动到主界面：以 QT_QPA_PLATFORM=offscreen 运行冻结 exe --smoke，断言全过
     （UI-06F 起含 51 面板 / 11 分组 / 长尾面板 / wiring，冻结 exe 输出须含「面板注册（51）」）
  4. 启动耗时 <5s

设计：产物缺失时自动调用 build_exe.py 构建（仅首次慢，后续 verify 只跑冒烟）；
     也可先手动 `python pc_client/build_exe.py` 构建。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))            # pc_client/packaging
PC_CLIENT = os.path.dirname(HERE)                             # pc_client/
ROOT = os.path.dirname(PC_CLIENT)                             # fzjh_re/
APPDIR = os.path.join(HERE, 'dist', 'FZJHClient')
EXE = os.path.join(APPDIR, 'FZJHClient.exe')
INTERNAL = os.path.join(APPDIR, '_internal')
ASSETS = os.path.join(APPDIR, 'apk_decrypted', 'assets')
PYTHON = sys.executable

OKS = [0]
FAILS = []


def chk(name, ok, detail=''):
    mark = 'OK' if ok else 'FAIL'
    print('  [%s] %s %s' % (mark, name, detail))
    if ok:
        OKS[0] += 1
    else:
        FAILS.append('%s %s' % (name, detail))


def build_if_needed():
    if os.path.isfile(EXE) and os.path.isdir(ASSETS):
        return True
    print('[smoke] 产物缺失，自动构建（首次稍慢）…')
    r = subprocess.run([PYTHON, os.path.join(PC_CLIENT, 'build_exe.py')], cwd=ROOT)
    return r.returncode == 0 and os.path.isfile(EXE)


def main():
    print('== INT-03 打包验收 smoke ==')

    # 0) 前置：PyInstaller 可导入（构建必需）
    try:
        import PyInstaller  # noqa: F401
        chk('PyInstaller 可导入', True, getattr(PyInstaller, '__version__', '?'))
    except ImportError:
        chk('PyInstaller 可导入', False, '未安装，请 pip install pyinstaller')

    # 1) 产物存在（缺失则自动构建）
    if not build_if_needed():
        chk('打包产物存在', False, '构建失败或 exe 未生成')
        print('\nRESULT: FAIL（%d/%d）' % (OKS[0], OKS[0] + len(FAILS)))
        print('FAILED:', FAILS)
        return 1
    chk('打包产物存在（FZJHClient.exe）', os.path.isfile(EXE),
        '%.1f MB' % (os.path.getsize(EXE) / 1024 / 1024))
    chk('_internal 运行时目录', os.path.isdir(INTERNAL))

    # 2) 关键依赖随包
    shims = os.path.join(INTERNAL, 'shims')
    lua_files = [f for f in os.listdir(shims) if f.endswith('.lua')] if os.path.isdir(shims) else []
    chk('shims 随包（≥7 个 .lua）', len(lua_files) >= 7, '%d 个' % len(lua_files))
    # lupa lua52 pyd
    lua52_pyds = []
    for dp, _, fs in os.walk(INTERNAL):
        lua52_pyds += [f for f in fs if f.lower().startswith('lua52') and f.lower().endswith('.pyd')]
    chk('lupa lua52.pyd 随包', bool(lua52_pyds), str(lua52_pyds[:2]))
    # PyQt5 QtWidgets 模块
    pyqt_ok = any(f.startswith('QtWidgets') for _, _, fs in os.walk(INTERNAL) for f in fs)
    chk('PyQt5 QtWidgets 随包', pyqt_ok)
    # assets 源码树
    chk('原版 Lua 源码树随包（apk_decrypted/assets）',
        os.path.isfile(os.path.join(ASSETS, 'src', 'app', 'models', 'role', 'Role.lua')))
    # 顶层 index.json（INT-04 产物，可选）
    idx = os.path.join(APPDIR, 'assets', 'index.json')
    chk('assets/index.json 随包（可选）', os.path.isfile(idx))

    # 3) offscreen 启动冻结 exe 到主界面
    env = os.environ.copy()
    env['QT_QPA_PLATFORM'] = 'offscreen'
    t0 = time.time()
    try:
        r = subprocess.run([EXE, '--smoke'], cwd=APPDIR, env=env,
                           capture_output=True, timeout=60)
        elapsed = time.time() - t0
        out = ((r.stdout or b'') + (r.stderr or b'')).decode('utf-8', errors='replace')
        smoke_pass = 'SMOKE PASS' in out and r.returncode == 0
        chk('冻结 exe offscreen 启动到主界面（--smoke）', smoke_pass,
            'rc=%d %.2fs' % (r.returncode, elapsed))
        chk('冻结 exe 挂载 51 面板（UI-06F）',
            '面板注册（51）' in out and 'SMOKE PASS' in out,
            '51=%s' % ('面板注册（51）' in out))
        chk('启动耗时 <5s', elapsed < 5.0, '%.2fs' % elapsed)
        if not smoke_pass:
            print('  --- exe 输出尾部 ---')
            print('\n'.join(out.splitlines()[-12:]))
    except Exception as exc:  # noqa: BLE001
        chk('冻结 exe offscreen 启动到主界面（--smoke）', False, repr(exc))
        chk('启动耗时 <5s', False, '-')

    total = OKS[0] + len(FAILS)
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not FAILS else 'FAIL', OKS[0], total))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
