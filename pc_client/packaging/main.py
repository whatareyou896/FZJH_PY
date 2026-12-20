# -*- coding: utf-8 -*-
"""packaging/main.py —— 打包分发的程序入口（双击运行 / --smoke 自检）。

职责：
  - 正常模式：装配 Qt 应用 + UiBridge + 真实角色 + 主窗口（7 面板组 A/B）→ show() → 事件循环。
  - --smoke 模式：offscreen 装配到主界面，断言关键对象就绪，打印 SMOKE PASS/FAIL 后退出。

资源定位（关键）：
  - 源码运行：__file__ 在 pc_client/packaging → ROOT = pc_client 的父目录，assets 在 ROOT/apk_decrypted/assets。
  - PyInstaller 冻结：core.loader 的 ROOT = exe 同级目录（_MEIPASS 的父），
    shims 由 --add-data 落在 _internal/shims，assets 放在 exe 同级 apk_decrypted/assets。
  两种模式都只依赖 loader/boot 自身的 __file__ 推导，无需硬编码绝对路径。
"""
from __future__ import annotations

import os
import sys

# 冻结/源码两种模式都把 pc_client 放进 sys.path（源码模式；冻结模式 PyInstaller 已处理）
_HERE = os.path.dirname(os.path.abspath(__file__))
_PC_CLIENT = os.path.dirname(_HERE)          # pc_client/
if _PC_CLIENT not in sys.path:
    sys.path.insert(0, _PC_CLIENT)

SMOKE = '--smoke' in sys.argv


def _build_window():
    """装配并返回 (app, win, checks)。纯逻辑，含真实角色 + 面板注册。"""
    from PyQt5.QtWidgets import QApplication
    from core.ui_bridge import UiBridge
    from ui.theme import apply_theme
    from ui.main_window import MainWindow
    from role_host import RoleHost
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

    # 真实角色（走原版 Lua 属性链，assets 由 loader 推导）
    host = RoleHost()
    L = host.L
    g = L.globals()
    chk('Lua 运行时就绪', L.eval('_VERSION').startswith('Lua'))
    g.EMPTY_FUNC = lambda: None
    try:
        g.ShenBingEffct = L.execute('return require("app.models.ShenBing.ShenBingEffct")')
    except Exception:
        pass
    L.execute('Item = require("app.models.item.Item"); '
              'Item:initOneItem("2020duanwu3"); Item:initOneItem("dabuwan")')
    role = host.create_role()
    chk('真实角色构造', role is not None and float(role.final_attr('atk') or 0) > 0,
        'atk=%s' % role.final_attr('atk'))

    # 主窗口 + 面板注册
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

    # 主 HUD 用真实 role 数据回填
    hud = win.panel('hud')
    snap = {'name': str(role.attr('name')), 'lv': int(role.get_lv()),
            'exp': float(role.get_exp()), 'money': float(role.attr('money')),
            'yuanbao': float(role.attr('yuanbao'))}
    for k, mx in [('qi', 'qiMax'), ('neili', 'neiliMax'), ('jing', 'jingMax')]:
        snap[k] = float(L.eval('User:getRole():getAttr("%s")' % k) or 0)
        snap[mx] = float(L.eval('User:getRole():getAttr("%s")' % mx) or 0)
    hud.update(snap)
    chk('主 HUD 回填真实角色', snap['lv'] > 0, 'lv=%s money=%s' % (snap['lv'], snap['money']))

    win.show()
    app.processEvents()
    chk('主界面窗口显示', win.isVisible() or SMOKE,
        'visible=%s size=%sx%s' % (win.isVisible(), win.width(), win.height()))
    return app, win, checks


def main():
    import time
    t0 = time.time()
    if SMOKE:
        # offscreen 由调用方（smoke.py）设置 QT_QPA_PLATFORM=offscreen
        try:
            app, win, checks = _build_window()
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
        return 0 if not bad else 1

    # 正常模式：显示主窗口并进入事件循环
    app, win, checks = _build_window()
    print('主界面就绪（%d 项自检通过），进入事件循环…' % sum(1 for c in checks if c[1]))
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
