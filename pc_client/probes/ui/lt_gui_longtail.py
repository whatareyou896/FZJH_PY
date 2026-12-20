# -*- coding: utf-8 -*-
"""lt_gui_longtail.py —— UI-06D 长尾 35 面板核心动作接线（offscreen，本地档，两轮一致）

验收（任务卡 UI-06D）：
  1. GameHost 本地档（status=local，不启私服）装配主窗口，复用 ui.panels.build_panel 注册 51 面板；
     35 个长尾面板（UI-05A–H）逐个 show_panel 不崩。
  2. wire_all 末尾 try hook 调起 ui.panel_wiring_lt.wire_longtail；A–H 每组 ≥2 个真实动作断言
     （原版模型状态变化 / 面板回填 / 本地等价动作），逐屏列 wired/display 清单。
  3. 端口纪律：探针全程不启私服、不连 7900（C/F 的真实往返由 lt_c_pvp / lt_f_economy 覆盖，
     本探针显式 [展示-网络]）；socket 守卫白名单仅 127.0.0.1，绝不拨官方 IP。
  4. 两轮装配 + 动作结果一致 RESULT: PASS。

用法：D:/software/python/python pc_client/probes/ui/lt_gui_longtail.py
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

# ---- socket 守卫：白名单仅本机（绝不拨官方 IP）----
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
        raise OSError('UI-06D GUARD: blocked non-local connection %s' % (addr,))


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

# 35 长尾面板（A4 + B3 + C3 + D5 + E4 + F4 + G4 + H8）
LT_A = ['shenbing', 'self_created', 'fistfoot', 'practice']
LT_B = ['homeland', 'house_skin', 'homeland_life']
LT_C = ['biwu', 'lunjian', 'pvp_match']
LT_D = ['challenge_map', 'dream', 'inherit', 'teacher_build', 'exam']
LT_E = ['tujian', 'chessboard', 'gambling', 'minigame']
LT_F = ['black_store', 'pay', 'exchange', 'goods_info']
LT_G = ['ranking', 'community', 'guide', 'title_skin']
LT_H = ['binding_mail', 'binding_shiming', 'archive', 'update',
        'agreement', 'retrieve_archive', 'set_name', 'switch_server']
LONGTAIL = LT_A + LT_B + LT_C + LT_D + LT_E + LT_F + LT_G + LT_H


def _find_action(host, panel, action):
    hits = [a for a in host.wiring_actions
            if a['panel'] == panel and a['action'] == action]
    return hits[-1]['detail'] if hits else None


def _mk_host():
    """强制本地档：不触网络（auto_login=False + 直接 _fallback_local + 手动包 RoleHandle）。"""
    from ui.game_host import GameHost
    from role_host import RoleHandle
    td = tempfile.TemporaryDirectory(prefix='fz_lt_gui_lt_')
    host = GameHost(auto_login=False)
    host._fallback_local()
    if host.role is not None and host.role_handle is None:
        host.role_handle = RoleHandle(host.b, host.role)
    return host, td


def _build_window(host):
    from core.ui_bridge import UiBridge
    from ui.main_window import MainWindow
    from ui.panels import PANEL_GROUPS, ALL_PANEL_NAMES, build_panel
    win = MainWindow(UiBridge())
    for group, specs in PANEL_GROUPS.items():
        widgets = [(name, title, build_panel((name, title, cls, kind), host=host, win=win))
                   for name, title, cls, kind in specs]
        win.add_group(group, widgets)
    return win, ALL_PANEL_NAMES


def run_round(app, round_no):
    sec('第 %d 轮：GameHost 本地档装配 + 51 面板注册 + 35 长尾面板接线' % round_no)
    from ui.panel_wiring import wire_all

    host, td = _mk_host()
    chk('GameHost 本地档 status=local', host.status == 'local', host.status)
    win, names = _build_window(host)

    chk('51 面板注册', len(names) == 51, str(len(names)))
    chk('35 长尾面板齐备', all(n in names for n in LONGTAIL),
        str([n for n in LONGTAIL if n not in names]))
    bad = [n for n in LONGTAIL if not win.show_panel(n)]
    chk('35 长尾面板逐个 show_panel 不崩', not bad, str(bad[:5]))

    # wire_all 末尾 hook → wire_longtail（真实集成路径）
    wire_all(win, host)
    chk('wire_all hook 调起 wire_longtail（未被 ImportError 吞掉）',
        getattr(host, 'wiring_lt_loaded', False) is True,
        str(getattr(host, 'wiring_lt_loaded', None)))

    results = {}

    # ================================================================ A 武学养成
    sec('A 武学养成（神兵/自创/拳脚/练功）')
    win.panel('shenbing').equip_requested.emit('sb_lt')
    d = _find_action(host, 'shenbing', 'equip')
    chk('A 神兵装备→final_attr(atk) 变化', bool(d) and 'atk' in d and '→' in d, d)
    chk('A 神兵面板回填已装备', '长尾神兵' in win.panel('shenbing').equipped_lbl.text(),
        win.panel('shenbing').equipped_lbl.text())
    results['A_shenbing'] = d

    win.panel('self_created').create_zhao_requested.emit(1)
    d = _find_action(host, 'self_created', 'create_zhao')
    chk('A 自创招式 ZhaoCreator setters→读回', bool(d) and 'UI06D招式' in d, d)
    chk('A 自创面板回填招式名', 'UI06D招式' in win.panel('self_created').detail.plain(),
        win.panel('self_created').detail.plain()[:60])
    results['A_zhao'] = d

    win.panel('fistfoot').add_point_requested.emit('accpoint')
    d = _find_action(host, 'fistfoot', 'add_point')
    chk('A 拳脚 setAccpoint→getAccpoint 变化', bool(d) and 'accpoint 10→99' in d, d)
    chk('A 拳脚面板回填加点数值', '99' in win.panel('fistfoot').detail.plain(),
        win.panel('fistfoot').detail.plain()[:80])
    results['A_fistfoot'] = d

    win.panel('practice').start_practice_requested.emit('liangong')
    d = _find_action(host, 'practice', 'start_practice')
    chk('A 练功 LianGong/XiuLian 状态变化', bool(d) and 'select_lv=42' in d and 'xiu_lian_lv=33' in d, d)
    chk('A 练功面板回填状态', '修行中' in win.panel('practice').state_lbl.text(),
        win.panel('practice').state_lbl.text())
    results['A_practice'] = d

    # ================================================================ B 家园生活
    sec('B 家园生活（买地/装修/产出）')
    win.panel('homeland').land_claim_requested.emit('changan129')
    d = _find_action(host, 'homeland', 'land_claim')
    chk('B 家园买地→DiQiModel:getDiQi 入包', bool(d) and 'dq_changan129 0→1' in d, d)
    chk('B 家园面板回填领取结果', 'dq_changan129' in win.panel('homeland').result_text(),
        win.panel('homeland').result_text())
    results['B_land'] = d

    win.panel('house_skin').use_requested.emit('uijiemian1')
    d = _find_action(host, 'house_skin', 'use_skin')
    chk('B 装修皮肤→HouseSkin 写回读回', bool(d) and 'default→uijiemian1' in d, d)
    chk('B 装修面板回填当前皮肤', win.panel('house_skin').current_skin() == 'uijiemian1',
        win.panel('house_skin').current_skin())
    results['B_skin'] = d

    win.panel('homeland_life').dinner_requested.emit()
    d = _find_action(host, 'homeland_life', 'dinner')
    chk('B 食盒产出→FurnitureModel:dinner jing 变化', bool(d) and 'jing' in d and '→' in d and 'times 2→1' in d, d)
    chk('B 生活面板回填产出结果', '精力增加' in win.panel('homeland_life').result_text(),
        win.panel('homeland_life').result_text())
    results['B_dinner'] = d

    # ================================================================ C 比武 PVP
    sec('C 比武 PVP（本地等价 + [展示-网络]，真实往返由 lt_c_pvp 覆盖）')
    win.panel('biwu').join_requested.emit()
    d = _find_action(host, 'biwu', 'join')
    chk('C 比武上台→本地模型等价 fid 写回', bool(d) and 'biwu_fid 0→1001' in d and '[展示-网络]' in d, d)
    chk('C 比武面板回填台上状态', win.panel('biwu').status().get('on_stage') is True,
        str(win.panel('biwu').status()))
    results['C_join'] = d

    win.panel('lunjian').refresh_requested.emit('2')
    d = _find_action(host, 'lunjian', 'refresh')
    chk('C 论剑榜→本地模型等价声望写回', bool(d) and 'prestige' in d and '→' in d and '[展示-网络]' in d, d)
    chk('C 论剑面板回填榜单结果', '声望' in win.panel('lunjian').result_text(),
        win.panel('lunjian').result_text())
    results['C_lunjian'] = d

    win.panel('pvp_match').verify_requested.emit()
    d = _find_action(host, 'pvp_match', 'verify')
    chk('C PVP 校验→本地模型等价写回', bool(d) and 'pvp_verify 0→1' in d and '[展示-网络]' in d, d)
    results['C_verify'] = d

    # ================================================================ D 挑战梦境
    sec('D 挑战梦境（建图/梦境/传承/师门/科举）')
    win.panel('challenge_map').map_requested.emit('hdfb0505')
    d = _find_action(host, 'challenge_map', 'build_map')
    chk('D 挑战图建图→原版 86 房', bool(d) and 'rooms=86' in d, d)
    chk('D 挑战图面板回填房间数', win.panel('challenge_map').list.count() == 1,
        win.panel('challenge_map').list.count())
    results['D_map'] = d

    win.panel('dream').floor_requested.emit(1)
    d = _find_action(host, 'dream', 'create_map')
    chk('D 梦境 createMap→原版 7 房', bool(d) and 'rooms=7' in d, d)
    chk('D 梦境面板回填楼层', '第 1 层' in win.panel('dream').result_lbl.text(),
        win.panel('dream').result_lbl.text())
    results['D_dream'] = d

    win.panel('inherit').create_senior_requested.emit()
    d = _find_action(host, 'inherit', 'create_senior')
    chk('D 传承 nextRole 写回读回', bool(d) and 'UI06D传人' in d, d)
    chk('D 传承面板回填继承人', 'UI06D传人' in win.panel('inherit').next_lbl.text(),
        win.panel('inherit').next_lbl.text())
    results['D_inherit'] = d

    win.panel('teacher_build').build_requested.emit()
    d = _find_action(host, 'teacher_build', 'build')
    chk('D 师门 setGbpoint 写回读回', bool(d) and 'gbpoint→42' in d, d)
    chk('D 师门面板回填建设点', '42' in win.panel('teacher_build').detail.plain(),
        win.panel('teacher_build').detail.plain()[:80])
    results['D_build'] = d

    win.panel('exam').start_requested.emit()
    d = _find_action(host, 'exam', 'start')
    chk('D 科举 getExamStyle 读表', bool(d) and 'config=5' in d and 'style_ok=True' in d, d)
    results['D_exam'] = d

    # ================================================================ E 图鉴棋牌
    sec('E 图鉴棋牌小游戏')
    win.panel('tujian').view_requested.emit('jian')
    d = _find_action(host, 'tujian', 'view')
    chk('E 图鉴 TuJianUtil 18 类+成就', bool(d) and 'cats=18' in d and '北秋烟寒' in d, d)
    chk('E 图鉴面板回填成就', '北秋烟寒' in win.panel('tujian').detail.plain(),
        win.panel('tujian').detail.plain()[:60])
    results['E_tujian'] = d

    win.panel('chessboard').board_requested.emit('1000')
    d = _find_action(host, 'chessboard', 'enter')
    chk('E 棋盘 getChessInfo(1000) 读表', bool(d) and '幽冥棋局' in d, d)
    results['E_chess'] = d

    win.panel('gambling').bet_requested.emit('large', 100)
    d = _find_action(host, 'gambling', 'bet')
    chk('E 赌坊押注→角色货币真实变化', bool(d) and 'money 12345→12245' in d, d)
    chk('E 赌坊面板回填货币', '12245' in win.panel('gambling').money_lbl.text(),
        win.panel('gambling').money_lbl.text())
    results['E_bet'] = d

    win.panel('minigame').game_requested.emit('fishingInfo')
    d = _find_action(host, 'minigame', 'enter_game')
    chk('E 小游戏配置表读回（钓鱼7/拼图6）', bool(d) and 'fishing=7' in d and 'puzzle=6' in d, d)
    results['E_minigame'] = d

    # ================================================================ F 经济长尾
    sec('F 经济长尾（本地等价 + [展示-网络]，真实往返由 lt_f_economy 覆盖）')
    win.panel('black_store').buy_requested.emit('bl1')
    d = _find_action(host, 'black_store', 'buy')
    chk('F 黑市购买→本地等价实扣+入包', bool(d) and 'money' in d and '→' in d and '[展示-网络]' in d, d)
    chk('F 黑市面板回填余额', '银票' in win.panel('black_store').result_text(),
        win.panel('black_store').result_text())
    results['F_buy'] = d

    win.panel('pay').recharge_requested.emit('com.mkjump')
    d = _find_action(host, 'pay', 'recharge')
    chk('F 充值→本地等价元宝写回', bool(d) and 'yuanbao 100→300' in d and '[展示-网络]' in d, d)
    chk('F 充值面板回填钱包', '300' in win.panel('pay').wallet_text(),
        win.panel('pay').wallet_text())
    results['F_pay'] = d

    win.panel('goods_info').detail_requested.emit('300161')
    d = _find_action(host, 'goods_info', 'detail')
    chk('F 物品详情→原版 GoodsHelper 读表', bool(d) and '300161' in d and '[展示-网络]' in d, d)
    results['F_detail'] = d

    win.panel('exchange').claim_requested.emit('login1')
    d = _find_action(host, 'exchange', 'claim')
    chk('F 兑换领取→本地模型等价状态写回', bool(d) and 'state' in d and '→' in d and '[展示-网络]' in d, d)
    results['F_exchange'] = d

    # ================================================================ G 社交系统
    sec('G 社交系统（声望/亲密/称号/皮肤写回）')
    win.panel('ranking').rank_requested.emit('prestige')
    d = _find_action(host, 'ranking', 'refresh_rank')
    chk('G 声望 setAttr→getAttr 写回读回', bool(d) and 'prestige' in d and '→' in d, d)
    chk('G 排行面板回填我的声望', str(154) in win.panel('ranking').prestige_lbl.text(),
        win.panel('ranking').prestige_lbl.text())
    results['G_rank'] = d

    win.panel('community').send_requested.emit('world', '你好')
    d = _find_action(host, 'community', 'send')
    chk('G 亲密度 setAttr→getAttr 写回读回', bool(d) and 'intimacy 0→33' in d, d)
    chk('G 社区面板回填亲密度', '33' in win.panel('community').intimacy_lbl.text(),
        win.panel('community').intimacy_lbl.text())
    results['G_community'] = d

    win.panel('title_skin').title_requested.emit('90001')
    d = _find_action(host, 'title_skin', 'equip_title')
    chk('G 称号 addTitle→containsTitle 写回读回', bool(d) and 'false|true' in d, d)
    chk('G 称号面板回填已装备', '90001' in win.panel('title_skin').title_lbl.text(),
        win.panel('title_skin').title_lbl.text())
    results['G_title'] = d

    win.panel('title_skin').skin_requested.emit('skin_ui06d')
    d = _find_action(host, 'title_skin', 'switch_skin')
    chk('G 外观 setSkinId→getSkinId 写回读回', bool(d) and '→skin_ui06d' in d, d)
    chk('G 外观面板回填皮肤', win.panel('title_skin').skin() == 'skin_ui06d',
        win.panel('title_skin').skin())
    results['G_skin'] = d

    win.panel('guide').guide_requested.emit('group1')
    d = _find_action(host, 'guide', 'view')
    chk('G 引导配置表读回（9 组）', bool(d) and 'config=9' in d, d)
    results['G_guide'] = d

    # ================================================================ H 次要弹窗
    sec('H 次要弹窗（确定/取消）')
    d1 = win.panel('binding_mail')
    d1.btn_ok.click()
    d = _find_action(host, 'binding_mail', 'ok')
    chk('H 弹窗确定→action_requested + 角色属性写回', bool(d) and 'answer=ok' in d and '→' in d, d)
    chk('H 弹窗 answer=ok 回填', d1.answer() == 'ok', d1.answer())
    results['H_ok'] = d

    d2 = win.panel('set_name')
    d2.btn_cancel.click()
    d = _find_action(host, 'set_name', 'cancel')
    chk('H 弹窗取消→action_requested（无写回）', bool(d) and 'answer=cancel' in d, d)
    chk('H 弹窗 answer=cancel 回填', d2.answer() == 'cancel', d2.answer())
    results['H_cancel'] = d

    # 其余 H 屏逐个确定（保证 8 屏均有动作记录）
    for sid in LT_H:
        if sid in ('binding_mail', 'set_name'):
            continue
        win.panel(sid).btn_ok.click()
    h_ok = [a for a in host.wiring_actions if a['panel'] in LT_H and a['action'] == 'ok']
    chk('H 8 屏全部有确定动作记录', len(h_ok) == 7, len(h_ok))

    # ================================================================ 清单 / 汇总
    sec('逐屏 wired / display 清单')
    wired = sorted(set(a['panel'] for a in host.wiring_actions if a['panel'] in LONGTAIL))
    display_panels = sorted(set(
        tok for x in host.wiring_display for tok in LONGTAIL if tok in x))
    # 显式 display 覆盖：网络链面板（C/F/B 部分）+ 可能未触发动作的面板
    for tok in ['biwu', 'lunjian', 'pvp_match', 'black_store', 'pay', 'exchange',
                'goods_info', 'house_skin', 'homeland_life']:
        if any(tok in x and '[展示' in x for x in host.wiring_display):
            display_panels = sorted(set(display_panels + [tok]))
    coverage = sorted(set(wired) | set(display_panels))
    print('  wired(%d): %s' % (len(wired), ','.join(wired)))
    print('  display(%d): %s' % (len(display_panels), ','.join(display_panels)))
    chk('35 长尾面板全部 wired 或有 [展示] 标注', coverage == sorted(LONGTAIL),
        'missing=%s' % sorted(set(LONGTAIL) - set(coverage)))
    chk('每组 ≥2 真实动作断言（A–H 共 8 组）',
        all(sum(1 for a in host.wiring_actions if a['panel'] in grp) >= 2
            for grp in (LT_A, LT_B, LT_C, LT_D, LT_E, LT_F, LT_G, LT_H)),
        str([(g[0], sum(1 for a in host.wiring_actions if a['panel'] in g))
             for g in (LT_A, LT_B, LT_C, LT_D, LT_E, LT_F, LT_G, LT_H)]))

    chk('GameHost 本地档未连 7900/官方（全程无 socket 连接）', not _CONN_LOG,
        '%d connects' % len(_CONN_LOG))
    win.close()
    td.cleanup()
    return results


def main():
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    print('== UI-06D 长尾 35 面板核心动作接线（offscreen，本地档，两轮一致）==')

    sec('0. socket 守卫（白名单仅 127.0.0.1）')
    blocked = False
    try:
        _guard_check(OFFICIAL)
    except OSError:
        blocked = True
    chk('守卫对官方 IP 主动抛错（有效性）', blocked)
    chk('守卫放行本机 7900', _is_local(('127.0.0.1', 7900)) is True)
    chk('35 长尾面板清单去重且计数正确', len(LONGTAIL) == 35 and len(set(LONGTAIL)) == 35,
        len(LONGTAIL))

    r1 = run_round(app, 1)
    r2 = run_round(app, 2)
    sec('两轮一致性')
    diff = [k for k in r1 if r1[k] != r2.get(k)]
    chk('两轮长尾动作结果完全一致', r1 == r2, 'diff=%s' % diff[:6])
    for k in diff[:4]:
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
