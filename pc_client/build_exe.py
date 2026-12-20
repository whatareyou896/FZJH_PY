# -*- coding: utf-8 -*-
"""build_exe.py —— 把 pc_client 打包为 Windows 可双击运行分发（PyInstaller onedir）。

用法（所有命令先 cd 到 fzjh_re）：
    D:/software/python/python pc_client/build_exe.py             # 构建
    D:/software/python/python pc_client/build_exe.py --clean     # 先清产物再构建
    D:/software/python/python pc_client/build_exe.py --check     # 只检查前置条件，不构建

产物结构（均在 pc_client/packaging/ 内，已被 packaging/.gitignore 忽略、不入库）：
    packaging/dist/FZJHClient/
        FZJHClient.exe              ← 双击入口
        _internal/                  ← Python + lupa(lua52.pyd) + PyQt5 + Qt 插件 + shims
        apk_decrypted/assets/       ← 原版 Lua 源码树（只读复制，启动主界面所需）

设计要点：
  - PyInstaller onedir：冻结后 core.loader.ROOT = exe 同级目录，故 assets 放 exe 同级。
  - shims/*.lua 与 bootstrap/constants/role_bootstrap.lua 用 --add-data 收进 _internal。
  - assets 直接复制 apk_decrypted/assets（只读，不写回 APK），保证启动链所有 require 命中。
  - PyInstaller 未装时给出 pip 安装提示。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))            # pc_client/
ROOT = os.path.dirname(HERE)                                   # fzjh_re/
PACKAGING = os.path.join(HERE, 'packaging')
DIST = os.path.join(PACKAGING, 'dist')
BUILD = os.path.join(PACKAGING, 'build')
APPDIR = os.path.join(DIST, 'FZJHClient')
EXE = os.path.join(APPDIR, 'FZJHClient.exe')
ASSETS_SRC = os.path.join(ROOT, 'apk_decrypted', 'assets')
ASSETS_DST = os.path.join(APPDIR, 'apk_decrypted', 'assets')
PYTHON = sys.executable


def _p(*parts):
    return os.path.join(*parts)


def source_commit():
    """当前源码 commit hash（R26 对冲：dist 与源码版本一致性标记）。"""
    try:
        r = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                           capture_output=True, text=True, timeout=10)
        return (r.stdout or '').strip() if r.returncode == 0 else 'unknown'
    except Exception:  # noqa: BLE001
        return 'unknown'


def check_prereq():
    """返回 (ok, 说明)。"""
    problems = []
    try:
        import PyInstaller  # noqa: F401
        pyi_ver = getattr(PyInstaller, '__version__', '?')
    except ImportError:
        problems.append('PyInstaller 未安装：请先 D:/software/python/python -m pip install pyinstaller')
        pyi_ver = 'N/A'
    if not os.path.isfile(_p(HERE, 'packaging', 'main.py')):
        problems.append('缺少 packaging/main.py 入口')
    if not os.path.isdir(ASSETS_SRC):
        problems.append('缺少 apk_decrypted/assets（原版 Lua 源码树）')
    for fn in ('bootstrap.lua', 'constants.lua', 'role_bootstrap.lua'):
        if not os.path.isfile(_p(HERE, fn)):
            problems.append('缺少 %s' % fn)
    return not problems, ('PyInstaller=%s' % pyi_ver, problems)


def clean():
    for d in (DIST, BUILD, _p(PACKAGING, 'FZJHClient.spec')):
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        elif os.path.isfile(d):
            try:
                os.remove(d)
            except OSError:
                pass
    print('[clean] 已清理 dist/build/spec')


def build():
    ok, (pyi, problems) = check_prereq()
    print('[check] %s' % pyi)
    if problems:
        for p in problems:
            print('  [ERROR] %s' % p)
        return 1

    # 1) PyInstaller onedir 冻结
    #    UI-05Z：输出到全新 stage 目录再覆盖式合入 APPDIR —— PyInstaller 的 COLLECT
    #    对已存在的 dist/FZJHClient 会整目录删除（4737 文件），触发 bulk-delete 守卫。
    #    stage 目录带时间戳保证每次全新（无删除），合入用 copytree(dirs_exist_ok)。
    import time as _time
    stamp = _time.strftime('%Y%m%d_%H%M%S')
    stage = _p(DIST, '_stage_%s' % stamp)
    build_wp = _p(BUILD, 'wp_%s' % stamp)
    cmd = [
        PYTHON, '-m', 'PyInstaller',
        '--noconfirm', '--onedir',
        '--distpath', stage, '--workpath', build_wp,
        '--specpath', PACKAGING,
        '--name', 'FZJHClient',
        '--paths', HERE,
        '--add-data', '%s;shims' % _p(HERE, 'shims'),
        '--add-data', '%s;.' % _p(HERE, 'bootstrap.lua'),
        '--add-data', '%s;.' % _p(HERE, 'constants.lua'),
        '--add-data', '%s;.' % _p(HERE, 'role_bootstrap.lua'),
        '--hidden-import', 'lupa.lua52',
        '--hidden-import', 'PyQt5.QtCore',
        '--hidden-import', 'PyQt5.QtGui',
        '--hidden-import', 'PyQt5.QtWidgets',
        _p(PACKAGING, 'main.py'),
    ]
    print('[build] 运行 PyInstaller（onedir）→ stage %s…' % stage)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        print('[build] PyInstaller 失败 rc=%d' % r.returncode)
        return r.returncode
    staged_app = _p(stage, 'FZJHClient')
    staged_exe = _p(staged_app, 'FZJHClient.exe')
    if not os.path.isfile(staged_exe):
        print('[build] 未生成 %s' % staged_exe)
        return 1
    # 覆盖式合入目标目录（不删除旧文件；同名文件被新版覆盖）
    print('[build] 覆盖式合入 %s（不整目录删除）…' % APPDIR)
    os.makedirs(APPDIR, exist_ok=True)
    shutil.copytree(staged_app, APPDIR, dirs_exist_ok=True)
    if not os.path.isfile(EXE):
        print('[build] 合入后未生成 %s' % EXE)
        return 1

    # 2) 复制原版 Lua 源码树到 exe 同级（只读；loader.ROOT=exe 同级 → 命中）
    #    UI-05Z：改为覆盖式（dirs_exist_ok），不做整目录 rmtree —— 避免 bulk-delete 守卫
    #    误伤（INT-04H 同类修复）。assets 源稳定、文件名不变，覆盖同名即可。
    os.makedirs(os.path.dirname(ASSETS_DST), exist_ok=True)
    print('[build] 复制 apk_decrypted/assets → exe 同级（约 150M，稍候）…')
    shutil.copytree(ASSETS_SRC, ASSETS_DST, dirs_exist_ok=True)

    # 3) 复制 packaged assets（INT-04 产物，可选；UI 图标降级用）
    packed_assets = _p(HERE, 'assets')
    if os.path.isdir(packed_assets):
        shutil.copytree(packed_assets, _p(APPDIR, 'assets'),
                        dirs_exist_ok=True, ignore=shutil.ignore_patterns('.tmp_build'))

    # 3.5) UI-06A：复制最小 jhserver 运行集到 exe 同级（供 launcher 定位起私服）
    #      排除 client_fz/client_ink 大目录与 data/saves/backups 运行期目录。
    srv_src = _p(ROOT, 'jhserver')
    srv_dst = _p(APPDIR, 'jhserver')
    if os.path.isdir(srv_src):
        print('[build] 复制 jhserver 最小运行集（排除 client_fz/client_ink/data）…')
        _srv_ignore = shutil.ignore_patterns('client_fz', 'client_ink', 'data',
                                             'saves', 'backups', '__pycache__', '*.pyc')
        shutil.copytree(srv_src, srv_dst, dirs_exist_ok=True, ignore=_srv_ignore)

    # 4) 源码版本标记（R26：dist 与源码 commit 一致性）
    commit = source_commit()
    with open(_p(APPDIR, 'BUILD_INFO.txt'), 'w', encoding='utf-8') as f:
        f.write('source_commit=%s\n' % commit)
        f.write('built_at=%s\n' % subprocess.run(
            ['git', 'log', '-1', '--format=%ci'], cwd=ROOT,
            capture_output=True, text=True).stdout.strip())
        f.write('note=fzjh PC client onedir build; assets copied from apk_decrypted\n')

    size_mb = sum(os.path.getsize(_p(dp, f)) / 1024 / 1024
                  for dp, _, fs in os.walk(APPDIR) for f in fs)
    print('[build] 完成：%s（%.1f MB）' % (EXE, size_mb))
    print('[build] source_commit=%s（见 BUILD_INFO.txt）' % commit)
    print('[build] 双击 %s 启动；自检：设 QT_QPA_PLATFORM=offscreen 后加 --smoke 参数。' % EXE)
    return 0


def main():
    args = sys.argv[1:]
    if '--check' in args:
        ok, (pyi, problems) = check_prereq()
        print('[check] %s → %s' % (pyi, 'OK' if ok else 'FAIL'))
        for p in problems:
            print('  [ERROR] %s' % p)
        return 0 if ok else 1
    if '--clean' in args:
        clean()
    return build()


if __name__ == '__main__':
    sys.exit(main())
