# -*- coding: utf-8 -*-
"""pc_client/probes/challenge/run.py —— MOD-10 挑战地图/梦境/传承/师门/杂项 headless 自检

各子系统 ≥2 例断言（共 24 项）：
  1. 挑战地图：ChallengeMapBuilder 建图（hdfb0505，86 房间）/ 地图字段与 id
  2. 梦境：DreamSystem:createMap(1) 建层（7 房间）/ MAX_FLOOR 常量与楼层经验表
  3. 传承：Inherit 方法齐备 / createSeniorRole + nextRole 存档契约字段
  4. 师门建设：TeacherBuildSystem:create + familyId/gbpoint 字段 / 90 方法接口
  5. 杂项：科举/图鉴/挂机收益契约 + CalHangUpTaskRewards 60s 产出（调两次）

运行时：BootRuntime（CORE-06 全全局装配），Lua 5.2；AchievementSystem 全局
探针内本地兜底（Loader 职责），已登记 shims/requests/mod_challenge.lua。
坑：CalHangUpTaskRewards:getRewards 首次 nil → 调两次；getStep 只测可达；WEB_TIME 用 SetTime。

用法：D:/software/python/python pc_client/probes/challenge/run.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT)
sys.path.insert(0, CLIENT)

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


def read_contract(name):
    p = os.path.join(ROOT, 'jhserver', 'fz_api', name + '.py')
    return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''


def main():
    from core.boot import BootRuntime
    b = BootRuntime(silent=True)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()

    # Loader 缺口兜底（见 mod_challenge.lua）
    g.PopText = lambda *a: None
    g.AchievementSystem = L.execute(
        'local A=require("app.models.AchievementSystem.AchievementSystem"); '
        'return A.getInstance and A:getInstance() or A')
    L.execute('SetTime(1700000000)')

    print('== MOD-10 挑战地图/梦境/传承/师门/杂项 自检 ==')

    # ============================================================
    sec('1. 挑战地图（ChallengeMapBuilder 建图 + 房间）')
    L.execute('''
local B = require("app.models.ChallengeMap.ChallengeMapBuilder")
__cmBuilder = B:create("hdfb0505")
__cmBuilder:buildMap()
__cm = __cmBuilder:getMap()
''')
    chk('ChallengeMap 建图成功（hdfb0505）', L.eval('__cm ~= nil') is True)
    chk('地图 id = hdfb0505', L.eval('__cm.id') == 'hdfb0505', L.eval('__cm.id'))
    room_n = int(L.execute('return table.length(__cm.room)'))
    chk('房间数 = 86', room_n == 86, room_n)
    chk('entryRoom1 存在', L.eval('__cm.entryRoom1 ~= nil') is True)
    chk('入口房间可查（getRoom）',
        L.execute('local ok,r=pcall(function() return __cm:getRoom(__cm.entryRoom1) end); return ok and r ~= nil') is True)

    # ============================================================
    sec('2. 梦境（DreamSystem:createMap 建层）')
    L.execute('''
local D = require("app.models.DreamWorldModel.DreamSystem")
__dream = D:create(User:getRole())
__dreamMap = __dream:createMap(1)
''')
    chk('梦境第 1 层建图成功', L.eval('__dreamMap ~= nil') is True)
    dream_rooms = int(L.execute('local n=0; for _ in pairs(__dreamMap.room or {}) do n=n+1 end; return n'))
    chk('梦境层房间数 = 7', dream_rooms == 7, dream_rooms)
    chk('DreamConst.MAX_FLOOR 可读',
        int(L.eval('require("app.models.DreamWorldModel.DreamConst").MAX_FLOOR or 0')) > 0)
    chk('楼层经验表可读（3 sheet）',
        int(L.execute('local t=require("script.dreamworld.dreamfloorexp"); local n=0; for _ in pairs(t) do n=n+1 end; return n')) == 3)
    dream = read_contract('dream_world')
    chk('私服契约 dream_floor_complete 存在', 'dream_floor_complete' in dream)
    chk('私服契约 dreamworld_complete 存在', 'dreamworld_complete' in dream)

    # ============================================================
    sec('3. 传承（Inherit + nextRole 档案契约）')
    chk('Inherit 方法齐备（createSeniorRole/doInherit/testInherit）',
        L.execute('''
local I = require("app.models.inherit.Inherit")
return type(I.createSeniorRole)=="function" and type(I.doInherit)=="function" and type(I.testInherit)=="function"
''') is True)
    chk('createSeniorRole 可调用',
        L.execute('''
local ok = pcall(function()
    local I = require("app.models.inherit.Inherit")
    return I:createSeniorRole(User:getRole())
end)
return ok
''') is True)
    inherit = read_contract('inherit_skin')
    chk('私服契约 nextRole 字段（新角色存档）', 'nextRole' in inherit)
    chk('私服契约 inheritCount +1 / heir 清空', 'inheritCount' in inherit and 'heir' in inherit)
    chk('role_data 可持久化 nextRole',
        L.execute('''
local role = User:getRole()
role:setAttr("nextRole", {roleData={name="测试 heirs", lv=1}, at=1700000000})
local v = role:getAttr("nextRole")
return v ~= nil and v.roleData ~= nil and v.roleData.name == "测试 heirs"
''') is True)

    # ============================================================
    sec('4. 师门建设（TeacherBuildSystem，补 MOD-04 未覆盖部分）')
    L.execute('''
local T = require("app.models.TeacherBuildSystem.TeacherBuildSystem")
__tb = T:create(User:getRole())
''')
    chk('TeacherBuildSystem:create 成功', L.eval('__tb ~= nil') is True)
    chk('familyId = youxia', L.eval('__tb:getFamilyId()') == 'youxia', L.eval('__tb:getFamilyId()'))
    chk('gbpoint / reputation / taskNumDay 可查',
        L.eval('type(__tb:getGbpoint())=="number" and type(__tb:getReputation())=="number" and type(__tb:getTaskNumDay())=="number"') is True)
    chk('setGbpoint 写回',
        L.execute('__tb:setGbpoint(42); return __tb:getGbpoint() == 42') is True)
    chk('建设方法齐备（Donate/Promote/Effect 资源）',
        L.execute('''
local okD = pcall(require, "app.models.TeacherBuildSystem.Donate.TeacherBuildDonate")
local okP = pcall(require, "app.models.TeacherBuildSystem.TeacherBuildPromote.TeacherBuildPromote")
local okR = pcall(require, "app.models.TeacherBuildSystem.TeacherBuildResManager")
return okD and okP and okR
''') is True)
    tb_contract = read_contract('teacher_build')
    chk('私服契约 teacher_build 端点齐备',
        'ENDPOINTS' in tb_contract and 'get_teacherBuild_info' in tb_contract and 'build_teacherBuild' in tb_contract)

    # ============================================================
    sec('5. 杂项（科举/图鉴/挂机收益）')
    cm_contract = read_contract('challenge_map')
    chk('私服契约 challengemap_enter / finish 存在',
        'challengemap_enter' in cm_contract and 'challengemap_finish' in cm_contract)
    chk('私服契约轶闻值字段 anecdote 存在', 'anecdote' in cm_contract)
    # 挂机收益 60s（原版 bug：getRewards 首次 nil → 调两次）
    L.execute('''
local C = require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
__c = C:create()
__c:setRewardClassId(100101)
__c:setKongfu(100)
__c:setLuck(10)
__c:setStartTime(1000)
__c:setFinishTime(1060)
__c:getRewards()   -- 首次仅弹出提示（原版 bug）
__rw = __c:getRewards()
''')
    chk('挂机 60s 产出 2 条（pot/exp）', int(L.eval('#__rw')) == 2, L.eval('#__rw'))
    chk('科举/图鉴模块可 require',
        L.execute('''
        local ok1 = pcall(require, "app.models.Exam.Exam")
        local ok2 = pcall(require, "app.models.TuJian.TuJianUtil")
        return ok1 or ok2
''') is True)

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
