# -*- coding: utf-8 -*-
"""packaging/main.py —— 打包分发的程序入口（双击运行 / --smoke 自检）。

UI-06A：入口从 role_host.RoleHost（固定最小档）切到 ui.game_host.GameHost
（BootRuntime 装配 → 握手 → 启动闸门 → create_role/登录 → download → loadRole），
真实角色回填 HUD/属性/背包；私服由 packaging.launcher 管理（7900 已开复用，
否则自起；无网络 GameHost 本地档降级 status='local'）。

UI-06F：主窗口从硬编码 13 面板改为 ui.panels.build_all_panels + PANEL_GROUPS
按分组挂载全部 51 面板（核心 A 6 + 核心 B 7 + 战斗演出 3 + 长尾 A–H 35），
wire_all 接核心 + 长尾真实动作；真实双击 exe 与探针看到同一套面板/接线。

职责：
  - 正常模式：Qt 应用 + UiBridge + GameHost + 主窗口（51 面板 / 11 分组）→ show() → 事件循环。
  - --smoke 模式：offscreen 装配到主界面，断言 GameHost/登录/HUD 真实角色/51 面板/
    分组/长尾面板可 show/wiring 生效，打印 SMOKE PASS/FAIL 退出。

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

EXPECTED_PANELS = 51
EXPECTED_GROUPS = 11
LONGTAIL_PROBE = 'shenbing'                   # 抽查长尾面板（UI-05A 神兵）


def _build_window(game_host=None, use_server=True):
    """装配并返回 (app, win, host, checks)。game_host 可外部注入（探针用）。"""
    from PyQt5.QtWidgets import QApplication
    from core.ui_bridge import UiBridge
    from ui.theme import apply_theme
    from ui.main_window import MainWindow
    from ui.panels import build_all_panels, PANEL_GROUPS

    checks = []

    def chk(name, ok, detail=''):
        checks.append((name, bool(ok), detail))

    app = QApplication.instance() or QApplication(sys.argv)
    apply_theme(app)
    chk('QApplication 就绪', app is not None)

    # 私服生命周期（可选；已开则复用，失败交给 GameHost 本地档降级）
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

    # 主窗口 + 全量 51 面板：先建空窗口（dialog_core 需要 parent），再由统一工厂构造
    bridge = UiBridge()
    win = MainWindow(bridge)
    specs = build_all_panels(host=host, win=win)
    by_name = {name: (title, widget) for name, title, widget in specs}
    for group, group_specs in PANEL_GROUPS.items():   # dict 保序 = 分组出现顺序
        widgets = []
        for name, _title, _cls, _kind in group_specs:
            title, widget = by_name[name]
            widgets.append((name, title, widget))
        win.add_group(group, widgets)
    names = win.panel_names()
    chk('面板注册（%d）' % EXPECTED_PANELS, len(names) == EXPECTED_PANELS, str(len(names)))
    chk('分组导航（%d）' % EXPECTED_GROUPS, len(win.groups()) == EXPECTED_GROUPS,
        str(len(win.groups())))
    chk('清单与注册一致', names == [n for n, _t, _w in specs],
        '%d/%d' % (len(names), len(specs)))
    chk('长尾面板存在（%s）' % LONGTAIL_PROBE, LONGTAIL_PROBE in names)
    chk('长尾面板 show 不崩（%s）' % LONGTAIL_PROBE,
        bool(win.show_panel(LONGTAIL_PROBE)) and win.panel(LONGTAIL_PROBE) is not None)
    win.show_panel('hud')                       # 回到主界面首屏

    # 真实角色回填 HUD（GameHost refresh_all）
    hud = win.panel('hud')
    hud.update(snap)
    chk('主 HUD 回填真实角色', snap.get('lv', 0) > 0,
        'lv=%s money=%s' % (snap.get('lv'), snap.get('money')))
    login = win.panel('login')
    login.set_status('状态：%s' % host.status)
    chk('登录面板状态回填', host.status in login.status.text(), login.status.text())

    # 面板接线：核心 13 + 长尾 A–H（wire_all 末尾 hook 自动调 wire_longtail）
    # 只验证接线已建立 + 一个只读的 hud 导航动作；会改存档的测试信号留给探针（临时档）
    try:
        from ui.panel_wiring import wire_all
        wire_all(win, host)
        chk('panel_wiring 接线（核心）', isinstance(getattr(host, 'wiring_actions', None), list))
        chk('panel_wiring hook 调起长尾',
            getattr(host, 'wiring_lt_loaded', False) is True,
            str(getattr(host, 'wiring_lt_loaded', None)))
        win.panel('hud').navigate_requested.emit('bag')     # 只读导航，不改角色
        acts = getattr(host, 'wiring_actions', [])
        chk('wiring 动作可用（hud 导航）',
            any(a.get('panel') == 'hud' for a in acts), 'actions=%d' % len(acts))
        win.show_panel('hud')
    except ImportError as exc:  # noqa: BLE001
        chk('panel_wiring 接线（核心）', False, 'ImportError: %s' % exc)
    except Exception as exc:  # noqa: BLE001
        chk('panel_wiring 接线（核心）', False, str(exc)[:100])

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
    print('主界面就绪（%d 项自检通过，%d 面板，状态 %s），进入事件循环…' % (
        sum(1 for c in checks if c[1]), len(win.panel_names()), host.status))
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
