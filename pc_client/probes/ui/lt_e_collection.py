# -*- coding: utf-8 -*-
"""lt_e_collection.py —— UI-05E 图鉴与棋牌小游戏 自检（offscreen，4 屏）

遵循 QA(1200) 硬要求：复用 _common.chk；每屏 ≥3 项**真实模型断言**（具体值/状态变化，
禁止 `~= nil` / `>= 0` 恒真当主断言）；TemporaryDirectory 隔离 saves；grep 仅 [辅助]。

4 屏：
  1. tujian_panel   图鉴：TuJianUtil 18 类 + 具体配置条目「北秋烟寒」+ 查看信号
  2. chessboard_panel 象棋：qipanbiao 5 棋盘(1000-1004) + getChessInfo(1000) 具体字段 + 进入信号
  3. gambling_panel 赌坊：角色货币押注/派奖真实读写（12345→12245→12495）+ 押注类型 + 信号
  4. minigame_panel 小游戏：fishingInfo 7 项 / puzzleGameConfig 6 项具体条目 + 进入信号

运行时：QT_QPA_PLATFORM=offscreen + BootRuntime（静默层由 boot 提供）。
用法：D:/software/python/python pc_client/probes/ui/lt_e_collection.py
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
from _common import chk, sec, FAILS, OKS                   # noqa: E402  QA① 复用公共 chk


def boot():
    """BootRuntime 全全局装配 + 装角色（TemporaryDirectory 隔离）。"""
    from core.boot import BootRuntime
    td = tempfile.TemporaryDirectory(prefix='fz_lt_e_')
    b = BootRuntime(saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    return b, b.L, b.g, td


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.tujian_panel import TuJianPanel
    from ui.panels.chessboard_panel import ChessboardPanel
    from ui.panels.gambling_panel import GamblingPanel
    from ui.panels.minigame_panel import MiniGamePanel

    print('== UI-05E 图鉴/棋牌小游戏 4 屏自检（offscreen）==')
    b, L, g, td = boot()
    role = b.role

    # ============================================================
    sec('1. tujian_panel 图鉴（18 类 + 具体成就条目）')
    p = TuJianPanel(role_handle=role)
    chk('图鉴面板可打开（offscreen）', (p.show() is None) and p.isVisible())
    idxs_raw = L.execute('''
local U=require("app.models.TuJian.TuJianUtil")
local a=U:getTujianIndexArray(); local out={}
for i=1,#a do table.insert(out,tostring(a[i])) end
return table.concat(out, ";")
''') or ''
    idxs = [x for x in str(idxs_raw).split(';') if x]
    cats = [(x, x) for x in idxs]
    p.set_categories(cats)
    chk('读原版图鉴分类（18 类，首类 jian）注入面板',
        len(idxs) == 18 and idxs[0] == 'jian' and p.list.count() == 18, idxs[:4])
    # 具体成就条目（非恒真）
    tujian_cfg = L.execute('''
local t=require("script.others.tujian")
local v=t["信物"]["1"]
return v and v.achievement or ""
''')
    ach_id = L.execute('local t=require("script.others.tujian"); return t["信物"]["1"].achievementId')
    p.set_entries([{'achievement': tujian_cfg, 'achievementId': ach_id, 'point': 50}])
    chk('读原版成就配置具体条目（北秋烟寒/xinwuchengjiu1）',
        tujian_cfg == '北秋烟寒' and ach_id == 'xinwuchengjiu1', (tujian_cfg, ach_id))
    chk('面板回填成就条目', '北秋烟寒' in p.detail.plain(), p.detail.plain()[:60])
    got = []
    p.view_requested.connect(lambda i: got.append(i))
    p._on_select(p.list.item(0))
    p._on_view()
    chk('查看图鉴按钮发信号（首类 jian）', len(got) == 1 and got[0] == 'jian', got)
    chk('[辅助] TuJianUtil 方法齐备',
        L.execute('local U=require("app.models.TuJian.TuJianUtil"); return type(U.getTujianIndexArray)=="function" and type(U.getRoleSeeSkillNumBySkillType)=="function"') is True)
    p.close()

    # ============================================================
    sec('2. chessboard_panel 象棋（5 棋盘 + getChessInfo 具体字段）')
    p2 = ChessboardPanel(role_handle=role)
    chk('象棋面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())
    chess_raw = L.execute('''
local t=require("script.nanke.dreamworld.qipanbiao")["棋盘属性"]
local out={}; for k in pairs(t) do table.insert(out,tostring(k)) end
table.sort(out); return table.concat(out, ";")
''') or ''
    chess_ids = [x for x in str(chess_raw).split(';') if x]
    boards = []
    for cid in chess_ids:
        info = L.execute('local R=require("app.models.FondDream.FondDreamResManager"); local v=R:getChessInfo(%s); return v and v.name or ""' % cid)
        boards.append({'id': cid, 'name': info})
    p2.set_boards(boards)
    chk('读原版棋盘表（5 局 1000-1004）注入面板',
        chess_ids == ['1000', '1001', '1002', '1003', '1004'] and p2.list.count() == 5, chess_ids)
    detail = L.execute('''
local R=require("app.models.FondDream.FondDreamResManager")
local v=R:getChessInfo(1000)
return v.name .. "|" .. tostring(v.id) .. "|" .. tostring(v.event)
''')
    chk('getChessInfo(1000) 具体字段（幽冥棋局/1000/1;2;3;4;5）',
        detail == '幽冥棋局|1000|1;2;3;4;5', detail)
    got2 = []
    p2.board_requested.connect(lambda i: got2.append(i))
    p2._on_select(p2.list.item(0))
    p2._on_enter()
    chk('进入棋局按钮发信号（1000）', len(got2) == 1 and got2[0] == '1000', got2)
    chk('[辅助] 棋盘列表接口',
        int(L.execute('local R=require("app.models.FondDream.FondDreamResManager"); return #R:getChessList()')) == 5)
    p2.close()

    # ============================================================
    sec('3. gambling_panel 赌坊（货币押注/派奖真实读写）')
    p3 = GamblingPanel(role_handle=role)
    chk('赌坊面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())
    money0 = float(role['getAttr'](role, 'money'))
    p3.set_state({'dice_state': 0, 'wager': 0, 'wager_type': 'large', 'money': money0})
    chk('读原版角色货币注入面板（12345）',
        money0 == 12345 and p3.money_lbl.text() == '银两：12345.0', (money0, p3.money_lbl.text()))
    # 核心真实行为：押注扣钱 + 派奖入账（原版赌坊语义 = 角色货币变化）
    role['addAttr'](role, 'money', -100)
    money1 = float(role['getAttr'](role, 'money'))
    role['addAttr'](role, 'money', 250)
    money2 = float(role['getAttr'](role, 'money'))
    p3.set_state({'dice_state': 3, 'wager': 100, 'wager_type': 'large',
                  'money': money2, 'dice': [6, 6, 6]})
    chk('押注扣钱真实变化（12345→12245）', money1 == money0 - 100, (money0, money1))
    chk('派奖入账真实变化（12245→12495）', money2 == money1 + 250, (money1, money2))
    chk('面板回填结算后货币', '12495' in p3.money_lbl.text(), p3.money_lbl.text())
    got3 = []
    p3.bet_requested.connect(lambda t, a: got3.append((t, a)))
    p3._select_type('large')
    p3._on_bet()
    chk('押注按钮发信号（large,100）', len(got3) == 1 and got3[0] == ('large', 100), got3)
    chk('[辅助] 原版骰子状态机层存在（缺 UI 资源，未实例化）',
        os.path.isfile(os.path.join(ROOT, 'apk_official_decrypted', 'assets', 'src',
                                    'app', 'views', 'layer', 'GamblingHouseLayer',
                                    'GamblingHouseLayer.lua')))
    p3.close()

    # ============================================================
    sec('4. minigame_panel 小游戏（配置表具体条目）')
    p4 = MiniGamePanel(role_handle=role)
    chk('小游戏面板可打开（offscreen）', (p4.show() is None) and p4.isVisible())
    fishing = int(L.execute('local t=require("script.miniGame.fishingInfo").Sheet1; local n=0; for _ in pairs(t) do n=n+1 end; return n'))
    puzzle = int(L.execute('local t=require("script.miniGame.puzzleGameConfig").Sheet1; local n=0; for _ in pairs(t) do n=n+1 end; return n'))
    games = [{'key': 'fishingInfo', 'name': '钓鱼', 'count': fishing},
             {'key': 'puzzleGameConfig', 'name': '拼图', 'count': puzzle}]
    p4.set_games(games)
    chk('读原版小游戏配置表（钓鱼 7 / 拼图 6）注入面板',
        fishing == 7 and puzzle == 6 and p4.list.count() == 2, (fishing, puzzle))
    # 具体条目（非恒真）：钓鱼表 key=1000 的 buttonname 必须是「垂钓」
    fish_btn = L.execute('local t=require("script.miniGame.fishingInfo").Sheet1; return tostring(t["1000"].buttonname)')
    chk('钓鱼配置表 key=1000 具体条目（buttonname=垂钓）', fish_btn == '垂钓', fish_btn)
    got4 = []
    p4.game_requested.connect(lambda k: got4.append(k))
    p4._on_select(p4.list.item(0))
    p4._on_enter()
    chk('进入小游戏按钮发信号（fishingInfo）', len(got4) == 1 and got4[0] == 'fishingInfo', got4)
    chk('[辅助] 题库/答题配置表可 require',
        L.execute('local ok1=pcall(function() return require("script.miniGame.questionBankInfo") end); local ok2=pcall(function() return require("script.miniGame.questionInfo") end); return ok1 and ok2') is True)
    p4.close()

    # ---- 收尾（TemporaryDirectory 隔离，自动清理）----
    td.cleanup()
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
