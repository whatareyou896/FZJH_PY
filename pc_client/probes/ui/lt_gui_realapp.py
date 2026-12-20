# -*- coding: utf-8 -*-
"""lt_gui_realapp.py —— UI-06F 真实入口自检（offscreen，不借探针自建窗口）

直接调用打包入口 packaging.main._build_window（双击 exe 走的同一函数），
注入 GameHost(saves_dir=临时目录) 避免启私服（避免与其它探针 7900 竞态）。
断言：
  - 51 面板 / 11 分组 / 清单与注册一致 / 含核心 13 + 长尾面板
  - 抽查长尾面板 shenbing show 不崩，切回 hud
  - wire_all 生效：host.wiring_actions 同时含核心与长尾动作（长尾 wired 数 > 0）
  - 两轮装配结果一致 RESULT: PASS

用法：D:/software/python/python pc_client/probes/ui/lt_gui_realapp.py
"""
from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client/
PACKAGING = os.path.join(CLIENT, 'packaging')
ROOT = os.path.dirname(CLIENT)                             # fzjh_re/
sys.path.insert(0, CLIENT)
sys.path.insert(0, PACKAGING)
sys.path.insert(0, os.path.dirname(HERE))                  # probes/（_common）

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from _common import chk, sec, FAILS, OKS                   # noqa: E402

CORE13 = ['login', 'hud', 'attr', 'bag', 'skill', 'meridian', 'task',
          'map', 'store', 'activity', 'settings', 'mail', 'dialog']
EXPECTED_PANELS = 51
EXPECTED_GROUPS = 11


def run_round(round_no):
    """跑一轮真实入口装配，返回可比对的结果 dict。"""
    from PyQt5.QtWidgets import QApplication
    from ui.game_host import GameHost
    from ui.panels import PANEL_GROUPS, ALL_PANEL_NAMES
    from main import _build_window                          # 真实打包入口

    sec('第 %d 轮：packaging.main._build_window（真实入口）' % round_no)
    app = QApplication.instance() or QApplication([])
    td = tempfile.TemporaryDirectory(prefix='fz_lt_gui_realapp_')
    host = GameHost(saves_dir=td.name)                       # 本地档，不启私服
    try:
        app, win, host, checks = _build_window(game_host=host, use_server=False)
        failed = [c for c in checks if not c[1]]
        chk('真实入口自检全过（%d/%d）' % (len(checks) - len(failed), len(checks)),
            not failed, str(failed[:4]))

        names = win.panel_names()
        chk('51 面板注册', len(names) == EXPECTED_PANELS, str(len(names)))
        chk('11 分组导航', len(win.groups()) == EXPECTED_GROUPS, str(len(win.groups())))
        chk('清单与注册一致', names == ALL_PANEL_NAMES,
            '%d/%d' % (len(names), len(ALL_PANEL_NAMES)))
        chk('核心 13 齐备', all(n in names for n in CORE13))

        # 长尾面板 show 不崩（真实入口，非探针自建窗口）
        lt = [n for n in names if n not in CORE13]
        bad = [n for n in lt if not win.show_panel(n)]
        chk('长尾面板逐个 show 不崩（%d）' % len(lt), not bad, str(bad[:5]))
        chk('切回主界面 hud', bool(win.show_panel('hud')))

        # wiring：真实入口已接好线，emit 核心 + 长尾各一个信号验证动作生效
        # （临时档 saves_dir，改动不落真实存档）
        chk('wire_all 建立 actions 列表',
            isinstance(getattr(host, 'wiring_actions', None), list))
        chk('wire_all hook 调起长尾',
            getattr(host, 'wiring_lt_loaded', False) is True,
            str(getattr(host, 'wiring_lt_loaded', None)))
        win.panel('hud').navigate_requested.emit('bag')     # 核心：只读导航
        win.panel('shenbing').equip_requested.emit('sb_lt')  # 长尾：神兵装备（临时档）
        acts = getattr(host, 'wiring_actions', [])
        core_hits = sorted(set(a['panel'] for a in acts if a['panel'] in CORE13))
        lt_hits = sorted(set(a['panel'] for a in acts if a['panel'] not in CORE13))
        chk('wire_all 含核心动作', len(core_hits) > 0, str(core_hits))
        chk('wire_all 含长尾动作（wired>0）', len(lt_hits) > 0, str(lt_hits))

        # 每个分组至少挂上 1 个面板（分组导航真实可用）
        empty_groups = [g for g in win.groups() if not win.group_panels(g)]
        chk('11 分组均有面板', not empty_groups, str(empty_groups))

        res = {
            'panels': len(names), 'groups': len(win.groups()),
            'names': names, 'core': core_hits, 'longtail': lt_hits,
            'checks': len(checks) - len(failed), 'total_checks': len(checks),
            'status': host.status,
        }
        win.close()
        return res
    finally:
        td.cleanup()


def main():
    print('== UI-06F 真实入口 main.py 挂载 51 面板（offscreen）==')
    r1 = run_round(1)
    r2 = run_round(2)
    sec('两轮一致性')
    same = (r1['panels'] == r2['panels'] == EXPECTED_PANELS and
            r1['groups'] == r2['groups'] == EXPECTED_GROUPS and
            r1['names'] == r2['names'] and
            r1['core'] == r2['core'] and r1['longtail'] == r2['longtail'])
    chk('两轮装配结果一致', same,
        'r1=%d/%d/%d r2=%d/%d/%d' % (
            r1['panels'], r1['groups'], len(r1['longtail']),
            r2['panels'], r2['groups'], len(r2['longtail'])))
    print('\nRESULT: %s（%d/%d）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], OKS[0] + len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
