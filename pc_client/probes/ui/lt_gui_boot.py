# -*- coding: utf-8 -*-
"""lt_gui_boot.py —— UI-06A GameHost 启动链 + 私服启停自检（offscreen）

验收：
  - socket 守卫：白名单仅 127.0.0.1:7900，正面测官方 IP 拦截
  - launcher.ensure_server() 起/复用 7900 → GameHost 登录建角（真实 online）
  - 断言真实角色 atk/name 回填主窗口 HUD、13 面板挂载、GameHost 状态明确
  - 退出只停自己拉的私服（释放 7900）；jhserver 状态快照 + finally 还原
  - TemporaryDirectory 隔离 saves；两轮一致 RESULT: PASS

用法：D:/software/python/python pc_client/probes/ui/lt_gui_boot.py
"""
from __future__ import annotations

import glob
import os
import socket
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client/
ROOT = os.path.dirname(CLIENT)                             # fzjh_re/
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.dirname(HERE))                  # probes/（_common）
sys.path.insert(0, os.path.join(CLIENT, 'packaging'))      # launcher.py

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from _common import chk, sec, FAILS, OKS                   # noqa: E402

# ---- socket 守卫：白名单仅本机 7900（正面测官方 IP 拦截）----
OFFICIAL = ('119.23.215.99', 9529)
_CONN_LOG = []
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _is_local(addr):
    try:
        host = addr[0]
        return host in ('127.0.0.1', 'localhost', '::1')
    except Exception:  # noqa: BLE001
        return False


def _guard_check(addr):
    """地址检查（供正面测试调用，不触发真实 connect）。"""
    if not _is_local(addr):
        raise OSError('UI-06A GUARD: blocked non-local connection %s' % (addr,))


def _guarded_connect(self, address):
    _CONN_LOG.append(address)
    _guard_check(address)
    return _ORIG_CONNECT(self, address)


def _guarded_create(address, *args, **kwargs):
    _CONN_LOG.append(address)
    _guard_check(address)
    return _ORIG_CREATE(address, *args, **kwargs)


socket.socket.connect = _guarded_connect
socket.create_connection = _guarded_create


# ---- 状态快照/还原（jhserver 运行期 json）----
def _state_paths():
    pats = ('*state*.json', 'wallet.json', 'identity.json', 'account_archive_state.json')
    out = set()
    for pat in pats:
        out.update(glob.glob(os.path.join(ROOT, 'jhserver', pat)))
        out.update(glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', pat)))
        out.update(glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'roles', '*', 'state', pat)))
    return sorted(out)


def snapshot_states():
    return {p: (open(p, encoding='utf-8').read() if os.path.isfile(p) else None)
            for p in _state_paths()}


def restore_states(snap):
    for p, text in snap.items():
        if text is None:
            continue
        try:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        except OSError:
            pass


def main():
    from PyQt5.QtWidgets import QApplication
    import launcher
    from ui.game_host import GameHost
    # packaging 与 pip 包同名 → 按文件路径加载 main.py
    import importlib.util
    _spec = importlib.util.spec_from_file_location(
        'fz_pkg_main', os.path.join(CLIENT, 'packaging', 'main.py'))
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    _build_window = _mod._build_window

    app = QApplication.instance() or QApplication([])
    print('== UI-06A GameHost 启动链 + 私服启停自检（offscreen）==')

    # 1) socket 守卫正面测试
    sec('1. socket 守卫（白名单仅 127.0.0.1）')
    blocked = False
    try:
        _guard_check(OFFICIAL)
    except OSError:
        blocked = True
    chk('守卫对官方 IP 主动抛错（有效性）', blocked)
    chk('守卫放行本机 7900', _is_local(('127.0.0.1', 7900)) is True)

    snap = snapshot_states()
    td = tempfile.TemporaryDirectory(prefix='fz_lt_gui_boot_')
    proc = None
    try:
        # 2) launcher 起/复用私服
        sec('2. launcher 私服生命周期')
        reused, proc = launcher.ensure_server()
        chk('私服 7900 就绪', launcher.port_open(7900), 'reused=%s' % reused)
        if not reused:
            chk('launcher 拉起自有进程', proc is not None and proc.poll() is None)

        # 3) GameHost 真实登录建角 + 窗口装配
        sec('3. GameHost 登录建角 + 真实角色回填')
        host = GameHost(saves_dir=td.name)
        chk('GameHost 状态 online（真实私服）', host.status == 'online',
            '%s %s' % (host.status, host.detail[:80]))
        summary = host.refresh_all()
        chk('真实角色可读（atk/name/lv）',
            summary.get('atk', 0) > 0 and bool(summary.get('name')) and summary.get('lv', 0) > 0,
            'atk=%.2f name=%s lv=%s' % (summary.get('atk'), summary.get('name'), summary.get('lv')))
        chk('GameHost 只连本机（无官方连接）',
            all(_is_local(a) for a in _CONN_LOG) and OFFICIAL not in _CONN_LOG,
            '%d connects' % len(_CONN_LOG))

        # 4) 主窗口 + 13 面板 + HUD 回填（注入 host，避免重复起私服）
        sec('4. 主窗口 13 面板 + HUD 回填')
        _app, win, host2, checks = _build_window(game_host=host, use_server=False)
        chk('主窗口装配自检全过', all(c[1] for c in checks),
            '%d/%d' % (sum(1 for c in checks if c[1]), len(checks)))
        chk('13 面板挂载', len(win.panel_names()) == 13, str(len(win.panel_names())))
        hud = win.panel('hud')
        hud_text = hud.currency.text() if hasattr(hud, 'currency') else ''
        chk('HUD 显示真实角色货币', str(int(summary.get('money', 0))) in hud_text,
            hud_text[:60])
        chk('登录面板状态回填', host.status in win.panel('login').status.text(),
            win.panel('login').status.text())
        win.close()
    finally:
        # 5) 只停自己拉的私服 + 状态还原
        if proc is not None:
            launcher.stop(proc)
            chk('退出释放 7900（只停自己进程）', not launcher.port_open(7900))
        else:
            chk('复用私服不杀（保持运行）', launcher.port_open(7900))
        restore_states(snap)
        td.cleanup()
        # 恢复 socket
        socket.socket.connect = _ORIG_CONNECT
        socket.create_connection = _ORIG_CREATE

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
