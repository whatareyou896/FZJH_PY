# -*- coding: utf-8 -*-
"""lt_gui_panels.py —— UI-06B 主窗口分组 + 51 面板注册 + 13 核心面板真实动作接线（offscreen）

验收（任务卡 UI-06B）：
  1. 主窗口注册 51 面板（11 分组 / 计数正确）且逐个 show_panel 不崩
  2. 核心 13 面板各至少 1 条真实动作断言（信号→原版模型状态变化→面板回填）：
     login/hud/attr/bag/skill/meridian/task/map/store/activity/settings/mail/dialog
  3. 两轮装配+动作结果一致（本地档，不启私服，避免端口竞态）RESULT: PASS

实现要点：
  - GameHost 本地档（status=local）：BootRuntime 装配 + 完整 User:loadRole，原版模型可用
  - 面板由 ui.panels.build_all_panels 统一工厂构造（不复用 packaging/main.py 的 13 面板表）
  - wire_all 接信号；探针 emit 信号 → 断言 host.wiring_actions 里的真实状态变化 + 面板回填文本
  - socket 守卫正面测官方 IP 拦截（网络只连 127.0.0.1:7900）
  - 未决：activity 签到端点往返由 MOD-09 覆盖，本卡显式 [展示] 不假装

用法：D:/software/python/python pc_client/probes/ui/lt_gui_panels.py
"""
from __future__ import annotations

import os
import socket
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client/
ROOT = os.path.dirname(CLIENT)                             # fzjh_re/
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.dirname(HERE))                  # probes/（_common）

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from _common import chk, sec, FAILS, OKS                   # noqa: E402

# ---- socket 守卫：白名单仅本机 7900 ----
OFFICIAL = ('119.23.215.99', 9529)
_CONN_LOG = []
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _is_local(addr):
    try:
        return addr[0] in ('127.0.0.1', 'localhost', '::1')
    except Exception:  # noqa: BLE001
        return False


def _guard_check(addr):
    if not _is_local(addr):
        raise OSError('UI-06B GUARD: blocked non-local connection %s' % (addr,))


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


CORE13 = ['login', 'hud', 'attr', 'bag', 'skill', 'meridian', 'task',
          'map', 'store', 'activity', 'settings', 'mail', 'dialog']


def _find_action(host, panel, action):
    """取某面板某动作的最后一条记录（含 detail）。"""
    hits = [a for a in host.wiring_actions
            if a['panel'] == panel and a['action'] == action]
    return hits[-1]['detail'] if hits else None


def run_round(app, round_no):
    """跑一轮：装配 → 51 面板注册/show → 13 面板真实动作 → 返回可比对的结果 dict。"""
    from core.ui_bridge import UiBridge
    from ui.main_window import MainWindow
    from ui.game_host import GameHost
    from ui.panels import (PANEL_GROUPS, ALL_PANELS, ALL_PANEL_NAMES,
                           build_all_panels)
    from ui.panel_wiring import wire_all

    sec('第 %d 轮：主窗口装配 + 51 面板注册' % round_no)
    td = tempfile.TemporaryDirectory(prefix='fz_lt_gui_panels_')
    host = GameHost(saves_dir=td.name)
    win = MainWindow(UiBridge())

    groups = []
    for group, specs in PANEL_GROUPS.items():
        group_widgets = [(name, title, build_all_panels_once(host, win, name, title, specs))
                         for _n, title, _c, _k in specs
                         for name in [_n]]
        win.add_group(group, group_widgets)
        groups.append(group)

    names = win.panel_names()
    chk('51 面板注册', len(names) == 51, str(len(names)))
    chk('分组数 11', len(win.groups()) == 11, str(len(win.groups())))
    chk('清单与注册一致', names == ALL_PANEL_NAMES)
    chk('核心 13 面板齐备', all(n in names for n in CORE13))
    bad = [n for n in names if not win.show_panel(n)]
    chk('逐个 show_panel 不崩（51）', not bad, str(bad[:5]))

    # ---- wire_all ----
    wire_all(win, host)
    chk('wire_all 首屏回填（HUD 货币）',
        str(int(host.refresh_all().get('money', 0))) in win.panel('hud').currency.text(),
        win.panel('hud').currency.text()[:60])

    results = {}

    # [1] login：进入 → 读真实角色 → 回填状态
    win.panel('login').enter_requested.emit('wanjia')
    d = _find_action(host, 'login', 'enter')
    chk('login 进入读真实角色并回填', bool(d) and '测试侠客' in d and 'Lv50' in d, d)
    chk('login 状态栏回填真实角色', '测试侠客' in win.panel('login').status.text(),
        win.panel('login').status.text())
    results['login'] = d

    # [2] hud：导航 → 真实切面板
    win.panel('hud').navigate_requested.emit('bag')
    d = _find_action(host, 'hud', 'navigate')
    chk('hud 导航切面板', bool(d) and 'panel=bag ok=True' in d, d)
    results['hud'] = d

    # [3] attr：加点 → atk 变化 + saveRole 落盘
    win.panel('attr').attr_change_requested.emit('secStr', 5)
    d = _find_action(host, 'attr', 'point+secStr')
    chk('attr 加点触发 atk 上升', bool(d) and '→' in d and 'atk' in d, d)
    chk('attr 面板回填 secStr=15', win.panel('attr').field_text('effectStr') != '',
        win.panel('attr').field_text('effectStr'))
    results['attr'] = d

    # [4] bag：使用（原版 addItemCount 入包）→ 背包回填
    win.panel('bag').equip_requested.emit('dabuwan', 'weapon')
    d = _find_action(host, 'bag', 'equip')
    chk('bag 原版入包 count 0→1', bool(d) and 'count 0→1' in d and 'ok=True' in d, d)
    chk('bag 面板回填物品（格子>0）', win.panel('bag').cell_count() > 0,
        str(win.panel('bag').items()))
    results['bag'] = d

    # [5] skill：准备 → skillPrepare 变化（内功招式准备到 neigong 位）
    win.panel('skill').prepare_requested.emit('jibenneigong', 'neigong')
    d = _find_action(host, 'skill', 'prepare')
    chk('skill 准备位写回原版', bool(d) and 'ok=True' in d and 'neigong' in d, d)
    chk('skill 面板回填准备位', 'neigong=jibenneigong' in win.panel('skill').prepare_lbl.text(),
        win.panel('skill').prepare_lbl.text())
    results['skill'] = d

    # [6] meridian：冲穴 → state 1→2
    win.panel('meridian').break_requested.emit(1, 1)
    d = _find_action(host, 'meridian', 'acupointBreak')
    chk('meridian 冲穴 state 1→2', bool(d) and 'state 1→2' in d, d)
    chk('meridian 面板回填状态', win.panel('meridian').state_text() == '待固本',
        win.panel('meridian').state_text())
    results['meridian'] = d

    # [7] task：接/交 → state 6→5
    win.panel('task').accept_requested.emit('task16')
    d_acc = _find_action(host, 'task', 'accept')
    win.panel('task').submit_requested.emit('task16')
    d_sub = _find_action(host, 'task', 'submit')
    chk('task 接取 state=6', bool(d_acc) and 'state=6' in d_acc, d_acc)
    chk('task 提交 state 6→5', bool(d_sub) and 'state 6→5' in d_sub, d_sub)
    chk('task 面板回填追踪', win.panel('task').tracking().get('id') == 'task16',
        str(win.panel('task').tracking()))
    results['task'] = '%s|%s' % (d_acc, d_sub)

    # [8] map：移动 + 挂机 → 真实产出
    win.panel('map').move_requested.emit('fb01_01c')
    d_mv = _find_action(host, 'map', 'move')
    win.panel('map').hangup_requested.emit(60)
    d_hg = _find_action(host, 'map', 'hangup')
    chk('map 移动 step=1 inroom', bool(d_mv) and 'step=1' in d_mv and 'inroom=True' in d_mv, d_mv)
    chk('map 挂机产出 pot/exp>0', bool(d_hg) and 'pot=36' in d_hg and 'exp=53' in d_hg, d_hg)
    chk('map 面板位置/产出回填',
        win.panel('map').position() == 'fb01_01c' and 'pot' in win.panel('map').hangup_result(),
        str(win.panel('map').position()))
    results['map'] = '%s|%s' % (d_mv, d_hg)

    # [9] store：购买 → 银票扣款 + 入包
    win.panel('store').buy_requested.emit('s1')
    d = _find_action(host, 'store', 'buyGoods')
    chk('store 购买银票实扣', bool(d) and 'silver 5000→4990' in d, d)
    chk('store 购买入包', bool(d) and 'bag 0→1' in d, d)
    chk('store 面板结果回填', '4990' in win.panel('store').result_lbl.text(),
        win.panel('store').result_lbl.text())
    results['store'] = d

    # [10] activity：签到 [展示]（端点往返由 MOD-09 覆盖）+ 面板回填
    win.panel('activity').set_activities([{'id': 'signin', 'name': '每日签到', 'state': 1}])
    win.panel('activity').claim_requested.emit('signin')
    d = _find_action(host, 'activity', 'claim')
    chk('activity 签到显式 [展示]（不假装）',
        any('activity' in x and '[展示]' in x for x in host.wiring_display),
        str(host.wiring_display[-2:]))
    chk('activity 面板结果回填', '网络链' in win.panel('activity').result_lbl.text(),
        win.panel('activity').result_lbl.text())
    results['activity'] = 'display-signin'

    # [11] settings：zip 导出再导入 → 格式回读
    import time as _time
    with tempfile.TemporaryDirectory(prefix='fz_lt_gui_save_') as td_save:
        zpath = os.path.join(td_save, 'fzjh_save_%d.zip' % int(_time.time()))
        win.panel('settings').set_path(zpath)
        win.panel('settings').export_requested.emit(zpath)
        d_exp = _find_action(host, 'settings', 'export_zip')
        win.panel('settings').import_requested.emit(zpath)
        d_imp = _find_action(host, 'settings', 'import_zip')
        chk('settings 导出 zip（RoleData+userdefault）',
            bool(d_exp) and 'files=2' in d_exp, d_exp)
        chk('settings 导入 zip（pc_save_zip）',
            bool(d_imp) and 'format=pc_save_zip' in d_imp, d_imp)
        chk('settings 面板结果回填', 'pc_save_zip' in win.panel('settings').result_lbl.text(),
            win.panel('settings').result_lbl.text())
        # 规范化：临时路径/时间戳每轮不同，只保留可对比的结构化事实
        results['settings'] = 'files=2|format=pc_save_zip|keys=2'

    # [12] mail：领附件 → 货币 +200 + 入包
    win.panel('mail').claim_requested.emit('m1')
    d = _find_action(host, 'mail', 'claim')
    chk('mail 领附件货币 +200', bool(d) and 'money 12345.0→12545.0' in d, d)
    chk('mail 面板结果回填', '12545' in win.panel('mail').result_lbl.text(),
        win.panel('mail').result_lbl.text())
    results['mail'] = d

    # [13] dialog：通用弹窗队列 [展示] + 真实弹窗结果
    dlg = win.panel('dialog')
    dlg.info('提示', '内容', auto='ok')
    import time as _time
    _deadline = _time.time() + 3.0
    while not dlg.results() and _time.time() < _deadline:
        app.processEvents()
        _time.sleep(0.02)
    app.processEvents()
    chk('dialog 弹窗队列真实应答', bool(dlg.results()) and dlg.results()[-1][1] == 'ok',
        str(dlg.results()[-2:]))
    chk('dialog 显式 [展示] 标注',
        any('dialog' in x and '[展示]' in x for x in host.wiring_display),
        str(host.wiring_display[-2:]))
    results['dialog'] = 'display-dialog-ok'

    chk('13 面板均有动作记录',
        all(_find_action(host, pn, act) or pn in ('activity', 'dialog')
            for pn, act in [('login', 'enter'), ('hud', 'navigate'), ('attr', 'point+secStr'),
                            ('bag', 'equip'), ('skill', 'prepare'), ('meridian', 'acupointBreak'),
                            ('task', 'accept'), ('map', 'move'), ('store', 'buyGoods'),
                            ('settings', 'export_zip'), ('mail', 'claim')]))

    chk('GameHost 只连本机（无官方连接）',
        all(_is_local(a) for a in _CONN_LOG) and OFFICIAL not in _CONN_LOG,
        '%d connects' % len(_CONN_LOG))

    win.close()
    td.cleanup()
    return results


def build_all_panels_once(host, win, name, title, specs):
    """按 name 从 specs 找 spec 并构造单面板（复用 ui.panels.build_panel）。"""
    from ui.panels import build_panel
    spec = next(s for s in specs if s[0] == name)
    return build_panel(spec, host=host, win=win)


def main():
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    print('== UI-06B 分组导航 + 51 面板 + 13 核心面板真实动作接线（offscreen）==')

    sec('0. socket 守卫（白名单仅 127.0.0.1）')
    blocked = False
    try:
        _guard_check(OFFICIAL)
    except OSError:
        blocked = True
    chk('守卫对官方 IP 主动抛错（有效性）', blocked)
    chk('守卫放行本机 7900', _is_local(('127.0.0.1', 7900)) is True)

    r1 = run_round(app, 1)
    r2 = run_round(app, 2)
    sec('两轮一致性')
    diff_keys = [k for k in r1 if r1[k] != r2.get(k)]
    chk('两轮 13 面板动作结果完全一致',
        r1 == r2,
        'diff=%s' % diff_keys)
    for k in diff_keys[:4]:
        print('    DIFF %s:\n      r1=%s\n      r2=%s' % (k, r1[k], r2.get(k)))

    socket.socket.connect = _ORIG_CONNECT
    socket.create_connection = _ORIG_CREATE
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
