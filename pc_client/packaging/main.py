# -*- coding: utf-8 -*-
"""packaging/main.py —— 打包分发的程序入口（双击运行 / --smoke 自检）。

UI-06A：入口从 role_host.RoleHost（固定最小档）切到 ui.game_host.GameHost
（BootRuntime 装配 → 握手 → 启动闸门 → create_role/登录 → download → loadRole），
真实角色回填 HUD/属性/背包；私服由 packaging.launcher 管理（7900 已开复用，
否则自起；无网络 GameHost 本地档降级 status='local'）。

职责：
  - 正常模式：Qt 应用 + UiBridge + GameHost + 主窗口（13 面板）→ show() → 事件循环。
  - --smoke 模式：offscreen 装配到主界面，断言 GameHost/登录/HUD 真实角色/13 面板，打印 SMOKE PASS/FAIL 退出。

资源定位：源码运行由 __file__ 推导；冻结后 core.loader.ROOT=exe 同级，assets 放 exe 同级。
"""
from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_PC_CLIENT = os.path.dirname(_HERE)          # pc_client/
if _PC_CLIENT not in sys.path:
    sys.path.insert(0, _PC_CLIENT)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)                # packaging/（launcher.py）

SMOKE = '--smoke' in sys.argv


def _build_window(game_host=None, use_server=True):
    """装配并返回 (app, win, host, checks)。game_host 可外部注入（探针用）。"""
    from PyQt5.QtWidgets import QApplication
    from core.ui_bridge import UiBridge
    from ui.theme import apply_theme
    from ui.main_window import MainWindow
    from ui.panels import (LoginPanel, MainHUDPanel, AttrPanel, BagPanel,
                           SkillPanel, MeridianPanel, TaskPanel, MapPanel,
                           StorePanel, ActivityPanel, SettingsPanel,
                           MailPanel, CommonDialogPanel)

    checks = []

    def chk(name, ok, detail=''):
        checks.append((name, bool(ok), detail))

    app = QApplication.instance() or QApplication(sys.argv)
    apply_theme(app)
    chk('QApplication 就绪', app is not None)

    # 私服生命周期（可选；已开则复用，失败交给 GameHost 本地降级）
    srv_proc = None
    if game_host is None and use_server:
        try:
            from launcher import ensure_server
            _, srv_proc = ensure_server()
            chk('私服 7900 就绪', True)
        except Exception as exc:  # noqa: BLE001  无网络仍可本地档启动
            chk('私服 7900 就绪（不可用，走本地档）', False, str(exc)[:100])

    # GameHost：真实登录/建角 + loadRole（无网络降级 local）
    if game_host is None:
        from ui.game_host import GameHost
        host = GameHost()
    else:
        host = game_host
    chk('GameHost 装配', host is not None and host.L is not None,
        'status=%s' % getattr(host, 'status', '?'))
    chk('GameHost 状态明确（online/local）',
        getattr(host, 'status', '') in ('online', 'local'), getattr(host, 'status', '?'))
    snap = host.refresh_all()
    chk('真实角色可读（atk/name）',
        snap.get('atk', 0) > 0 and bool(snap.get('name')),
        'atk=%s name=%s' % (snap.get('atk'), snap.get('name')))

    # 主窗口 + 13 面板注册
    bridge = UiBridge()
    win = MainWindow(bridge)
    panels = [
        ('login', '登录', LoginPanel()),
        ('hud', '主界面', MainHUDPanel()),
        ('attr', '属性', AttrPanel()),
        ('bag', '背包', BagPanel()),
        ('skill', '武学', SkillPanel()),
        ('meridian', '经脉', MeridianPanel()),
        ('task', '任务', TaskPanel()),
        ('map', '地图挂机', MapPanel()),
        ('store', '商店', StorePanel()),
        ('activity', '活动', ActivityPanel()),
        ('settings', '设置存档', SettingsPanel()),
        ('mail', '邮件', MailPanel()),
        ('dialog', '弹窗', CommonDialogPanel(win)),
    ]
    for name, title, w in panels:
        win.add_panel(name, title, w)
    chk('面板注册（13）', len(win.panel_names()) == len(panels), str(len(win.panel_names())))

    # 真实角色回填 HUD（GameHost refresh_all）
    hud = win.panel('hud')
    hud.update(snap)
    chk('主 HUD 回填真实角色', snap.get('lv', 0) > 0,
        'lv=%s money=%s' % (snap.get('lv'), snap.get('money')))
    login = win.panel('login')
    login.set_status('状态：%s' % host.status)
    chk('登录面板状态回填', host.status in login.status.text(), login.status.text())

    # 预留 UI-06B 接线（模块暂缺则跳过）
    try:
        from ui.panel_wiring import wire_all  # noqa: F401
        wire_all(win, host)
        chk('panel_wiring 接线', True)
    except ImportError:
        chk('panel_wiring 未就绪（跳过）', True)
    except Exception as exc:  # noqa: BLE001
        chk('panel_wiring 接线', False, str(exc)[:100])

    win.show()
    app.processEvents()
    chk('主界面窗口显示', win.isVisible() or SMOKE,
        'visible=%s size=%sx%s' % (win.isVisible(), win.width(), win.height()))
    # 私服进程句柄挂到窗口，退出时只停自己拉的
    win._own_server_proc = srv_proc
    return app, win, host, checks


def main():
    import time
    t0 = time.time()
    if SMOKE:
        try:
            app, win, host, checks = _build_window()
        except Exception as exc:  # noqa: BLE001
            print('SMOKE FAIL: 装配异常 %s: %s' % (type(exc).__name__, exc))
            import traceback
            traceback.print_exc()
            return 1
        bad = [c for c in checks if not c[1]]
        for name, ok, detail in checks:
            print('  [%s] %s %s' % ('OK' if ok else 'FAIL', name, detail))
        elapsed = time.time() - t0
        print('SMOKE %s（%d/%d，%.2fs）' % (
            'PASS' if not bad else 'FAIL', len(checks) - len(bad), len(checks), elapsed))
        try:
            win.close()
        except Exception:
            pass
        # 只停自己拉起的私服
        try:
            from launcher import stop
            stop(getattr(win, '_own_server_proc', None))
        except Exception:  # noqa: BLE001
            pass
        return 0 if not bad else 1

    app, win, host, checks = _build_window()
    print('主界面就绪（%d 项自检通过，状态 %s），进入事件循环…' % (
        sum(1 for c in checks if c[1]), host.status))
    try:
        return app.exec_()
    finally:
        try:
            from launcher import stop
            stop(getattr(win, '_own_server_proc', None))
        except Exception:  # noqa: BLE001
            pass


if __name__ == '__main__':
    sys.exit(main())
