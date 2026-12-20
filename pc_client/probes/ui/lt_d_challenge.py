# -*- coding: utf-8 -*-
"""lt_d_challenge.py —— UI-05D 长尾界面·挑战/梦境/传承/师门/科举 自检（offscreen，5 屏）

5 屏（每屏 ≥3 断言：打开 / 读原版数据 / 真实模型可观测变化）：
  1. challenge_map_panel：ChallengeMapBuilder("hdfb0505") 建图 86 房 + getRoom 入口
  2. dream_panel：DreamSystem:createMap(1) 7 房 + MAX_FLOOR + 楼层经验表
  3. inherit_panel：Inherit:createSeniorRole + nextRole setAttr 写回读回
  4. teacher_build_panel：TeacherBuildSystem:create + familyId=youxia + setGbpoint 写回
  5. exam_panel：Exam 配置表 + getExamStyle 读表（模型有限，按真实读表断言）

运行时：QT_QPA_PLATFORM=offscreen + BootRuntime（静默层由 boot 提供）。
所有真实模型调用由宿主执行（面板只发信号），grep/方法存在仅标 [辅助] 不计失败。
用法：D:/software/python/python pc_client/probes/ui/lt_d_challenge.py
"""
from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client
ROOT = os.path.dirname(CLIENT)                             # fzjh_re
sys.path.insert(0, CLIENT)

from PyQt5.QtWidgets import QApplication                    # noqa: E402

FAILS = []
OKS = [0]


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


def boot():
    """BootRuntime 全全局装配 + 装角色（TemporaryDirectory 隔离，不污染 saves）。"""
    from core.boot import BootRuntime
    td = tempfile.TemporaryDirectory(prefix='fz_lt_d_')
    b = BootRuntime(saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    return b, b.L, b.g, td


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.challenge_map_panel import ChallengeMapPanel
    from ui.panels.dream_panel import DreamPanel
    from ui.panels.inherit_panel import InheritPanel
    from ui.panels.teacher_build_panel import TeacherBuildPanel
    from ui.panels.exam_panel import ExamPanel

    print('== UI-05D 挑战/梦境/传承/师门/科举 5 屏自检（offscreen）==')
    b, L, g, td = boot()
    role = b.role

    # ============================================================
    sec('1. challenge_map_panel 挑战图（建图 86 房 + getRoom）')
    p = ChallengeMapPanel(role_handle=role)
    chk('挑战图面板可打开（offscreen）', (p.show() is None) and p.isVisible())
    L.execute('''
local B = require("app.models.ChallengeMap.ChallengeMapBuilder")
__cmb = B:create("hdfb0505")
__cmb:buildMap()
__cm = __cmb:getMap()
''')
    room_n = int(L.execute('return table.length(__cm.room)'))
    room_ids = [str(x) for x in (L.execute('''
local t={}; for k in pairs(__cm.room) do table.insert(t, tostring(k)) end
table.sort(t); return t
''') or [])]
    p.set_map(L.eval('__cm.id'), room_n, str(L.eval('__cm.entryRoom1')), room_ids[:40])
    chk('读原版挑战图数据（86 房）注入面板',
        room_n == 86 and L.eval('__cm.id') == 'hdfb0505' and p.list.count() == 40,
        'rooms=%d id=%s' % (room_n, L.eval('__cm.id')))
    # 核心按钮：面板发 room_requested → 宿主调原版 getRoom
    got = []
    p.room_requested.connect(lambda rid: got.append(rid))
    p._on_select(p.list.item(0))
    p._on_room()
    chk('查房间按钮发信号（room_id）', len(got) == 1 and got[0] == p.selected_room(), got)
    # QA P2②：getRoom 不只用 ok and r ~= nil，校验返回房间 id/name 与入口一致（非恒真）
    room_info = L.execute('''
local ok, r = pcall(function() return __cm:getRoom(__cm.entryRoom1) end)
if not ok or type(r) ~= "table" then return "" end
return tostring(r.id) .. "|" .. tostring(r.name)
''')
    room_ok = (isinstance(room_info, str) and '|' in room_info
               and room_info.split('|', 1)[0] == str(L.eval('__cm.entryRoom1'))
               and len(room_info.split('|', 1)[1]) > 0)
    p.set_result('getRoom=%s' % room_info)
    chk('原版 getRoom 返回房间 id/name 与入口一致（真实行为）', room_ok, room_info)
    chk('[辅助] entryRoom1 为具体房间 id',
        str(L.eval('__cm.entryRoom1')).startswith('hdroom'), L.eval('__cm.entryRoom1'))
    p.close()

    # ============================================================
    sec('2. dream_panel 梦境（createMap(1) 7 房 + MAX_FLOOR）')
    p2 = DreamPanel(role_handle=role)
    chk('梦境面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())
    L.execute('''
local D = require("app.models.DreamWorldModel.DreamSystem")
__dream = D:create(User:getRole())
__dm = __dream:createMap(1)
''')
    dream_rooms = int(L.execute('local n=0; for _ in pairs(__dm.room or {}) do n=n+1 end; return n'))
    room_keys = [str(x) for x in (L.execute('''
local t={}; for k in pairs(__dm.room or {}) do table.insert(t, tostring(k)) end
table.sort(t); return t
''') or [])]
    max_floor = int(L.eval('require("app.models.DreamWorldModel.DreamConst").MAX_FLOOR or 0'))
    p2.set_floor(1, dream_rooms, room_keys, max_floor)
    chk('读原版梦境层数据（7 房）注入面板',
        dream_rooms == 7 and p2.list.count() == 7, 'rooms=%d' % dream_rooms)
    chk('DreamConst.MAX_FLOOR 可读', max_floor > 0, max_floor)
    # 核心按钮：面板发 floor_requested → 宿主调原版 createMap(2)
    floors = []
    p2.floor_requested.connect(lambda f: floors.append(f))
    p2._on_next()
    chk('下一层按钮发信号', len(floors) == 1 and floors[0] >= 2, floors)
    L.execute('__dm2 = __dream:createMap(2)')
    rooms2 = int(L.execute('local n=0; for _ in pairs(__dm2.room or {}) do n=n+1 end; return n'))
    p2.set_result('第2层房间=%d' % rooms2)
    chk('原版 createMap(2) 第二层可建（真实行为）', rooms2 > 0, rooms2)
    exp_sheets = int(L.execute('local t=require("script.dreamworld.dreamfloorexp"); local n=0; for _ in pairs(t) do n=n+1 end; return n'))
    chk('楼层经验表可读（3 sheet）', exp_sheets == 3, exp_sheets)
    p2.close()

    # ============================================================
    sec('3. inherit_panel 传承（createSeniorRole + nextRole 写回）')
    p3 = InheritPanel(role_handle=role)
    chk('传承面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())
    imethods = L.execute('''
local I = require("app.models.inherit.Inherit")
return type(I.createSeniorRole)=="function" and type(I.doInherit)=="function" and type(I.testInherit)=="function"
''') is True
    p3.set_inherit({'inherit_count': 0, 'heir': '无', 'next_role': None})
    chk('读原版 Inherit 方法（合法态）', imethods and p3.inherit_info().get('heir') == '无')
    got3 = []
    p3.create_senior_requested.connect(lambda: got3.append(1))
    p3.btn_create.click()
    chk('创建传承角色按钮发信号', len(got3) == 1)
    # 核心真实行为：createSeniorRole 可调用 + nextRole setAttr 写回读回
    create_ok = L.execute('''
local ok = pcall(function()
    local I = require("app.models.inherit.Inherit")
    return I:createSeniorRole(User:getRole())
end)
return ok
''') is True
    chk('原版 Inherit:createSeniorRole 可调用', create_ok)
    nr = L.execute('''
local role = User:getRole()
role:setAttr("nextRole", {roleData={name="UI05D传人", lv=1}, at=1700000000})
local v = role:getAttr("nextRole")
return v ~= nil and v.roleData ~= nil and v.roleData.name == "UI05D传人"
''') is True
    p3.set_inherit({'inherit_count': 1, 'heir': 'UI05D传人',
                    'next_role': {'name': 'UI05D传人', 'lv': 1}})
    chk('nextRole 字段写回可读（真实行为）', nr)
    chk('面板回填 nextRole', 'UI05D传人' in p3.next_lbl.text(), p3.next_lbl.text())
    p3.close()

    # ============================================================
    sec('4. teacher_build_panel 师门（create + familyId + gbpoint 写回）')
    p4 = TeacherBuildPanel(role_handle=role)
    chk('师门面板可打开（offscreen）', (p4.show() is None) and p4.isVisible())
    L.execute('''
local T = require("app.models.TeacherBuildSystem.TeacherBuildSystem")
__tb = T:create(User:getRole())
''')
    fam = L.eval('__tb:getFamilyId()')
    info = {'familyId': fam, 'gbpoint': int(L.eval('__tb:getGbpoint()')),
            'reputation': int(L.eval('__tb:getReputation()')),
            'taskNumDay': int(L.eval('__tb:getTaskNumDay()'))}
    p4.set_build(info)
    chk('读原版师门数据（familyId=youxia）注入面板',
        fam == 'youxia' and p4.build_info()['familyId'] == 'youxia', info)
    # 核心按钮：面板发 build_requested → 宿主调原版 setGbpoint
    got4 = []
    p4.build_requested.connect(lambda: got4.append(1))
    p4.btn_build.click()
    chk('建设按钮发信号', len(got4) == 1)
    gb = L.execute('__tb:setGbpoint(42); return __tb:getGbpoint()') 
    p4.set_build(dict(info, gbpoint=int(gb)))
    chk('原版 setGbpoint 写回可读（真实行为）', int(gb) == 42, gb)
    chk('面板回填建设点', '42' in p4.detail.plain(), p4.detail.plain()[:80])
    p4.close()

    # ============================================================
    sec('5. exam_panel 科举（Exam 配置表 + getExamStyle 读表）')
    p5 = ExamPanel(role_handle=role)
    chk('科举面板可打开（offscreen）', (p5.show() is None) and p5.isVisible())
    exam_cfg = int(L.execute('local t=require("script.exam.exam"); local n=0; for _ in pairs(t) do n=n+1 end; return n'))
    p5.set_exam({'config_sheets': exam_cfg, 'status': '可报考'})
    chk('读原版科举配置表（5 sheet）注入面板', exam_cfg == 5 and not p5.is_empty(), exam_cfg)
    style_ok = L.execute('local E=require("app.models.Exam.Exam"); local s=E:getExamStyle(1); return type(s)=="table"') is True
    chk('原版 Exam:getExamStyle 读表（真实行为）', style_ok)
    got5 = []
    p5.start_requested.connect(lambda: got5.append(1))
    p5.btn_start.click()
    chk('开始答题按钮发信号', len(got5) == 1)
    chk('[辅助] 科举模型方法齐备',
        L.execute('local E=require("app.models.Exam.Exam"); return type(E.getProvinceExamQuestion)=="function" and type(E.getPalaceExamReward)=="function"') is True)
    p5.close()

    # ---- 收尾 ----
    td.cleanup()
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
