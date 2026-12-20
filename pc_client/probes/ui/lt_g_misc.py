# -*- coding: utf-8 -*-
"""lt_g_misc.py —— UI-05G 社交与系统 自检（offscreen，4 屏）

遵循 QA(1200) 硬要求：复用 _common.chk；每屏 ≥3 项**真实模型断言**（具体值/状态变化，
禁止 `~= nil` / `>= 0` 恒真当主断言）；TemporaryDirectory 隔离 saves；grep 仅 [辅助]。
QA① 排行/社区不走私服端点（避开并发端口争用），用角色声望/亲密度真实写回读回；
QA② 称号/外观写回读回验证（RoleExtraTitleSystem / HouseSkin 真实 setter/getter）。

4 屏：
  1. ranking_panel    排行：榜单 3 类 + 角色声望 setAttr→getAttr 写回读回 + 刷新信号
  2. community_panel  社区：频道 3 类 + 角色亲密度 setAttr→getAttr 写回读回 + ChatModel + 发送信号
  3. guide_panel      引导：引导配置 9 组 + GuideSystem 真实实例 + 进度合法空态 + 查看信号
  4. title_skin_panel 称号/外观：称号表 312 项 + addTitle→containsTitle 写回读回
                        + HouseSkin setSkinId→getSkinId 写回读回 + 装备/切换信号

运行时：QT_QPA_PLATFORM=offscreen + BootRuntime（静默层由 boot 提供）。
用法：D:/software/python/python pc_client/probes/ui/lt_g_misc.py
"""
from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client
ROOT = os.path.dirname(CLIENT)                             # fzjh_re
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.dirname(HERE))                  # probes/（_common.py）

from PyQt5.QtWidgets import QApplication                    # noqa: E402
from _common import chk, sec, FAILS, OKS, read_contract    # noqa: E402  QA① 复用公共 chk


def boot():
    """BootRuntime 全全局装配 + 装角色（TemporaryDirectory 隔离）。"""
    from core.boot import BootRuntime
    td = tempfile.TemporaryDirectory(prefix='fz_lt_g_')
    b = BootRuntime(saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    return b, b.L, b.g, td


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.ranking_panel import RankingPanel
    from ui.panels.community_panel import CommunityPanel
    from ui.panels.guide_panel import GuidePanel
    from ui.panels.title_skin_panel import TitleSkinPanel

    print('== UI-05G 社交与系统 4 屏自检（offscreen）==')
    b, L, g, td = boot()
    role = b.role

    # ============================================================
    sec('1. ranking_panel 排行（声望真实写回读回）')
    p = RankingPanel(role_handle=role)
    chk('排行面板可打开（offscreen）', (p.show() is None) and p.isVisible())
    chk('榜单 3 类（prestige/intimacy/group）', p.list.count() == 3, p.list.count())
    # 核心真实行为：角色声望 setAttr→getAttr 写回读回（QA① 非恒真）
    old = float(role['getAttr'](role, 'prestige') or 0)
    role['setAttr'](role, 'prestige', old + 77)
    new = float(role['getAttr'](role, 'prestige'))
    p.set_ranking([{'name': '我的声望', 'value': new}], new)
    chk('角色声望写回读回（%s→%s）' % (old, new), new == old + 77, (old, new))
    chk('面板回填我的声望', str(int(new)) in p.prestige_lbl.text(), p.prestige_lbl.text())
    got = []
    p.rank_requested.connect(lambda k: got.append(k))
    p._on_select(p.list.item(0))
    p._on_refresh()
    chk('刷新排行按钮发信号（prestige）', len(got) == 1 and got[0] == 'prestige', got)
    soc = read_contract('social_family')
    chk('[辅助] 私服 social_family 排行端点契约', 'get_group_rank' in soc)
    p.close()

    # ============================================================
    sec('2. community_panel 社区（亲密度真实写回读回）')
    p2 = CommunityPanel(role_handle=role)
    chk('社区面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())
    chk('频道 3 类（world/family/private）', p2.list.count() == 3, p2.list.count())
    old2 = float(role['getAttr'](role, 'intimacy') or 0)
    role['setAttr'](role, 'intimacy', old2 + 33)
    new2 = float(role['getAttr'](role, 'intimacy'))
    p2.set_chat([{'speaker': '系统', 'text': '欢迎'}], new2)
    chk('角色亲密度写回读回（%s→%s）' % (old2, new2), new2 == old2 + 33, (old2, new2))
    chk('面板回填亲密度', str(int(new2)) in p2.intimacy_lbl.text(), p2.intimacy_lbl.text())
    got2 = []
    p2.send_requested.connect(lambda ch, t: got2.append((ch, t)))
    p2._on_select(p2.list.item(0))
    p2.input.setText('你好')
    p2._on_send()
    chk('发送消息按钮发信号（world,你好）',
        len(got2) == 1 and got2[0] == ('world', '你好'), got2)
    chk('[辅助] ChatModel 可 require',
        L.execute('return require("app.models.HomelandModel.ChatModel") ~= nil') is True)
    p2.close()

    # ============================================================
    sec('3. guide_panel 引导（配置表 + GuideSystem 真实实例）')
    p3 = GuidePanel(role_handle=role)
    chk('引导面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())
    cfg = L.execute('local t=require("script.fenjiyindao.fenjiyindaozu").Sheet1; local n=0; for _ in pairs(t) do n=n+1 end; return n')
    groups = [str(x) for x in (L.execute('''
local t=require("script.fenjiyindao.fenjiyindaozu").Sheet1
local out={}; for k in pairs(t) do table.insert(out,tostring(k)) end
table.sort(out); return table.concat(out,";")
''') or '').split(';') if x]
    p3.set_groups(groups)
    chk('读引导配置表（9 组）注入面板', int(cfg) == 9 and p3.list.count() == 9, (cfg, p3.list.count()))
    # 真实 GuideSystem 实例 + 进度读回（合法空态）
    L.execute('''
local GG=require("app.models.GuideSystem.GuideSystem")
__guide=GG:create(); __guide:setRole(User:getRole()); __guide:init()
''')
    all_n = int(L.execute('return table.length(__guide:getAllList())'))
    fin_n = int(L.execute('return table.length(__guide:getFinishList())'))
    cur_n = int(L.execute('return table.length(__guide:getCurrList())'))
    p3.set_progress(all_n, fin_n, cur_n)
    chk('GuideSystem 真实实例进度读回（合法空态）',
        all_n == 0 and fin_n == 0 and cur_n == 0 and p3.progress()['all'] == 0,
        (all_n, fin_n, cur_n))
    got3 = []
    p3.guide_requested.connect(lambda grp: got3.append(grp))
    p3._on_select(p3.list.item(0))
    p3._on_view()
    chk('查看引导按钮发信号（首组）', len(got3) == 1 and got3[0] == groups[0], got3)
    chk('[辅助] 引导配置组键格式（groupN）', groups[0].startswith('group'), groups[:3])
    p3.close()

    # ============================================================
    sec('4. title_skin_panel 称号/外观（QA② 写回读回）')
    p4 = TitleSkinPanel(role_handle=role)
    chk('称号/外观面板可打开（offscreen）', (p4.show() is None) and p4.isVisible())
    title_n = int(L.execute('local R=require("app.models.role.titleSystem.RoleTitleResManager"); local t=R:getNormalTitle(); local n=0; for _ in pairs(t) do n=n+1 end; return n'))
    p4.set_titles([str(i) for i in range(1, 6)])
    chk('读称号资源表（312 项）注入面板', title_n == 312 and p4.list.count() == 5, title_n)
    # QA② 称号写回读回：RoleExtraTitleSystem addTitle→containsTitle
    title_res = L.execute('''
local T=require("app.models.role.titleSystem.RoleExtraTitleSystem")
local t=T:create(User:getRole())
local before=t:containsTitle(1, 90001)
t:addTitle(1, 90001)
local after=t:containsTitle(1, 90001)
return tostring(before).."|"..tostring(after)
''')
    chk('称号 addTitle→containsTitle 写回读回（false|true）',
        title_res == 'false|true', title_res)
    p4.set_title_state([90001], 90001)
    chk('面板回填已装备称号', '90001' in p4.title_lbl.text(), p4.title_lbl.text())
    # QA② 外观写回读回：HouseSkin setSkinId→getSkinId
    skin_res = L.execute('''
local H=require("app.models.ChangeHouseSkin.HouseSkin")
H:setSkinId("skin_g_test")
return H:getSkinId()
''')
    p4.set_skin(str(skin_res))
    chk('外观 setSkinId→getSkinId 写回读回（skin_g_test）',
        skin_res == 'skin_g_test' and p4.skin() == 'skin_g_test', skin_res)
    got4 = []
    p4.skin_requested.connect(lambda s: got4.append(s))
    p4._on_skin()
    chk('切换皮肤按钮发信号', len(got4) == 1 and got4[0] == 'skin_g_test', got4)
    chk('[辅助] 皮肤配置表 7 项',
        int(L.execute('local t=require("script.skin.UISkinlistConfig").Sheet1; local n=0; for _ in pairs(t) do n=n+1 end; return n')) == 7)
    p4.close()

    # ---- 收尾（TemporaryDirectory 隔离）----
    td.cleanup()
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
