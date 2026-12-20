# -*- coding: utf-8 -*-
"""core/e2e_gui.py —— UI-06C GUI 点击流端到端（offscreen，真实私服 7900）

与 core/e2e.py（INT-01，直接调 Python API）不同：本脚本用 **Qt 面板信号**
驱动真实 GUI 动作链（不是绕过界面调 API）：
  起私服 7900 → GameHost 登录建角 → MainWindow 显示 + HUD 真实角色
  → 任务面板接/交 → 地图移动/挂机计时 → 商店购买 → 战斗入口（FightPanel 演出）
  → 存档上传 upload_user_file_3 → 重启重建 GameHost（download 存档）
  → 核对 money/items/skills 一致。

单一运行时：GameHost 自装配（handshake → create_role/download → loadRole），
GUI 动作与存档操作共用 host.L/host.b，避免双运行时角色状态不一致。
复用 core/e2e.py 的私服启停/状态快照/网络工具（单一实现 R16）；
socket 守卫仅 127.0.0.1:7900；jhserver 运行期状态快照 + finally 还原。

用法：D:/software/python/python pc_client/core/e2e_gui.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PC_CLIENT = os.path.dirname(HERE)
ROOT = os.path.dirname(PC_CLIENT)
if PC_CLIENT not in sys.path:
    sys.path.insert(0, PC_CLIENT)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import core.e2e as E                                  # noqa: E402
from role_host import RoleHandle                      # noqa: E402

chk, sec = E.chk, E.sec
FAILS, OKS = E.FAILS, E.OKS


def _serve():
    """起私服（复用 e2e.LocalServer，带重试），返回 server 上下文。"""
    for attempt in range(1, 5):
        E.refetch_free(E.PORT)
        srv = E.LocalServer(E.PORT)
        try:
            srv.__enter__()
            return srv
        except Exception:  # noqa: BLE001
            try:
                srv.__exit__(None, None, None)
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.6)
    raise RuntimeError('私服启动重试 4 次失败')


def _build_gui(host):
    """用 GameHost 装配 MainWindow + 51 面板 + wire_all（GUI 点击流载体）。"""
    from PyQt5.QtWidgets import QApplication
    from core.ui_bridge import UiBridge
    from core.loop import MainLoop
    from ui.main_window import MainWindow
    from ui.panels import build_all_panels
    from ui.panel_wiring import wire_all

    app = QApplication.instance() or QApplication([])
    if getattr(host, 'loop', None) is None:
        host.loop = MainLoop(host.L)
    win = MainWindow(UiBridge())
    for name, title, w in build_all_panels(host=host, win=win):
        win.add_panel(name, title, w, group='')
    wire_all(win, host)
    win.show()
    app.processEvents()
    return app, win


def _gui_clicks(win, app, host):
    """GUI 信号驱动的真实动作链（面板 emit → wire_all handler → 原版模型）。"""
    from PyQt5.QtWidgets import QApplication

    win.panel('login').enter_requested.emit('wanjia')
    QApplication.processEvents()
    snap = host.refresh_all()
    hud = win.panel('hud')
    chk('GUI 登录进入 → HUD 显示真实角色',
        str(snap.get('name')) in hud.name_lbl.text() and int(snap.get('lv', 0)) > 0,
        hud.name_lbl.text())

    win.panel('task').accept_requested.emit('task16')
    win.panel('task').submit_requested.emit('task16')
    QApplication.processEvents()
    acts = host.wiring_actions
    acc = [a for a in acts if a['panel'] == 'task' and a['action'] == 'accept']
    sub = [a for a in acts if a['panel'] == 'task' and a['action'] == 'submit']
    chk('GUI 任务接/交（state 6→5）',
        bool(acc) and 'state=6' in acc[-1]['detail']
        and bool(sub) and 'state 6→5' in sub[-1]['detail'],
        (acc[-1]['detail'] if acc else None, sub[-1]['detail'] if sub else None))

    win.panel('map').move_requested.emit('fb01_01c')
    win.panel('map').hangup_requested.emit(60)
    QApplication.processEvents()
    mv = [a for a in acts if a['panel'] == 'map' and a['action'] == 'move']
    hg = [a for a in acts if a['panel'] == 'map' and a['action'] == 'hangup']
    chk('GUI 地图移动（getStep=1/inroom）',
        bool(mv) and 'step=1' in mv[-1]['detail'] and 'inroom=True' in mv[-1]['detail'],
        mv[-1]['detail'] if mv else None)
    chk('GUI 挂机 60s 原版产出 pot/exp>0',
        bool(hg) and 'pot=' in hg[-1]['detail'] and 'exp=' in hg[-1]['detail'],
        hg[-1]['detail'] if hg else None)

    win.panel('store').buy_requested.emit('s1')
    QApplication.processEvents()
    import re as _re
    buy = [a for a in acts if a['panel'] == 'store' and a['action'] == 'buyGoods']
    bd = buy[-1]['detail'] if buy else ''
    m = _re.search(r'bag (\d+)→(\d+)', bd)
    bag_ok = bool(m) and int(m.group(2)) == int(m.group(1)) + 1
    chk('GUI 商店购买（银票 5000→4990 + 入包 +1）',
        bool(buy) and 'silver 5000→4990' in bd and bag_ok, bd)

    # 战斗入口：FightPanel 逐帧快照演出 + 结算弹窗（真实 Qt 控件）
    from ui.fight_panel import FightPanel
    fp = FightPanel()
    fp.on_snapshot({'frame': 1, 'qi': 800, 'qiMax': 1000, 'neili': 500, 'neiliMax': 600,
                    'eventCount': 1})
    QApplication.processEvents()
    fp.show_result({'result': 'WIN', 'frame': 1, 'playersStatus': []})
    QApplication.processEvents()
    chk('GUI 战斗入口演出（FightPanel 快照+结算弹窗）',
        bool(fp.result_text()) and '战斗结算' in fp.result_text(), fp.result_text())

    chk('GUI 背包/属性面板回填真实角色',
        win.panel('bag').cell_count() > 0 and win.panel('attr').field_text('atk') != '',
        (win.panel('bag').cell_count(), win.panel('attr').field_text('atk')))

    return win


def main():
    from ui.game_host import GameHost

    print('=== UI-06C GUI 点击流端到端（offscreen + 真实私服 7900）===')
    sec('0. refetch 确认 7900 空闲 + state 快照')
    free = E.refetch_free(E.PORT)
    chk('7900 空闲（无残留 LISTENING）', free)
    # 字节级快照/还原（e2e.py 的文本模式会改行尾 → 只读区指纹变化）；
    # 只还原快照时存在的文件，运行期新建的 active_role/新 role 留待各 agent 自管。
    state_paths = E._state_paths()
    snap = {p: (open(p, 'rb').read() if os.path.isfile(p) else None)
            for p in state_paths}
    td = tempfile.TemporaryDirectory(prefix='fz_e2e_gui_')

    try:
        # -------- 第一轮：起私服 → GameHost 建角 → GUI 点击流 → 上传 --------
        sec('1. 首轮：GameHost 登录建角 → 主窗口 → GUI 点击流 → 存档上传')
        srv = _serve()
        try:
            host = GameHost(saves_dir=td.name)
            chk('GameHost 装配（online/local）',
                host.status in ('online', 'local') and host.L is not None, host.status)
            chk('真实角色可读（name/lv/atk）',
                host.refresh_all().get('atk', 0) > 0 and bool(host.refresh_all().get('name')),
                host.refresh_all())
            L, b = host.L, host.b
            # 先造背包物品，GUI 装配时 wire_all 从真实模型回填（验证背包面板真实数据）
            L.execute('''
Item:initOneItem("dabuwan")
local role = User:getRole()
role:addAttr("money", 1234)
role:addItemCount("dabuwan", 5)
''')
            app, win = _build_gui(host)
            _gui_clicks(win, app, host)

            snap0 = E.role_snapshot(L)
            print('  首轮角色: money=%s items=%d skills=%d' % (
                snap0.get('money'), len(snap0.get('items') or {}),
                len(snap0.get('skills') or {})))
            try:
                win.close()
            except Exception:  # noqa: BLE001
                pass
            # 上传：GameHost 已建 active role（online）或需显式建（local 降级）
            from core.loop import MainLoop
            loop = MainLoop(L)
            if host.status != 'online':
                uid = E.login_create(b, L, loop, dict(E.MINIMAL_ROLE_DATA))
                chk('local 降级：create_role 建 active role（上传前置）', bool(uid), uid)
            ok, ec, plain = E.upload_save(b, L, loop)
            chk('upload_user_file_3 存档落盘（saveStored=true）',
                ok and ec == 0 and 'saveStored":true' in str(plain), str(plain)[:160])
        finally:
            srv.__exit__(None, None, None)

        # -------- 第二轮：重启私服 → 重建 GameHost（download）→ 核对 --------
        sec('2. 重启：重建 GameHost 下载存档 → 核对 money/items/skills 一致')
        srv2 = _serve()
        try:
            host2 = GameHost(saves_dir=td.name)
            chk('重启后 GameHost 装配（download 角色）',
                host2.status in ('online', 'local') and host2.L is not None, host2.status)
            snap1 = E.role_snapshot(host2.L)
            for k in ('money', 'items', 'skills'):
                chk('重启后 %s 一致' % k, snap1.get(k) == snap0.get(k),
                    '%s vs %s' % (str(snap0.get(k))[:50], str(snap1.get(k))[:50]))
            app2, win2 = _build_gui(host2)
            chk('GUI 重启复核：HUD 显示下载角色',
                str(int(float(snap1.get('money') or 0))) in win2.panel('hud').currency.text(),
                win2.panel('hud').currency.text())
            try:
                win2.close()
            except Exception:  # noqa: BLE001
                pass
        finally:
            srv2.__exit__(None, None, None)
    finally:
        for p, data in snap.items():
            if data is None:
                continue
            try:
                with open(p, 'wb') as f:
                    f.write(data)
            except OSError:
                pass
        E.refetch_free(E.PORT)
        td.cleanup()

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
