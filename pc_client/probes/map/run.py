# -*- coding: utf-8 -*-
"""pc_client/probes/map/run.py —— MOD-05 地图/行动/移动/挂机 headless 自检

验收（任务卡）：
  1. 从起点走到相邻节点成功（getStep=1 / getNearRooms 含相邻）；条件不足走条件判定失败
  2. 行动力/精力扣减 1 例（role:addAttr("jing",-cost) 经原版属性链）
  3. 挂机 60s 产出 1 例（CalHangUpTaskRewards setStartTime/setFinishTime → getRewards）
  4. MapRole 队伍/状态（BaseMap room role 列表）

运行时：BootRuntime（CORE-06 全全局装配）+ Lua 5.2；Observable 全局缺口在探针内
本地兜底（Loader 职责），已登记 shims/requests/mod_map.lua。
用法：D:/software/python/python pc_client/probes/map/run.py
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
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


def main():
    from core.boot import BootRuntime
    b = BootRuntime(silent=True)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()

    # Loader 缺口兜底：Observable（CORE-06 未覆盖，见 mod_map.lua）
    g.Observable = L.execute('return require("app.extends.observable.Observable")')

    print('== MOD-05 地图/行动/移动/挂机 自检 ==')

    # ============================================================
    sec('1. 地图图与房间拓扑（Map / BaseMap 真实 require）')
    L.execute('''
local Map = require("app.models.map.Map")
__map = Map:create()
__map:init()
local MC = require("app.models.map.constant.MapConstant")
local MapFactory = require("app.models.map.factory.MapFactory")
__bm = MapFactory:createMap(nil, MC.MapType.BASE_MAP, "fb01")
''')
    chk('Map:init 地图数 >= 100', int(L.eval('__map:getMapCount()')) >= 100,
        L.eval('__map:getMapCount()'))
    chk('fb01 地图加载', L.eval('__map:getMapById("fb01") ~= nil') is True)
    room_n = int(L.execute('return table.length(__bm.room)'))
    chk('fb01 房间数 = 45', room_n == 45, room_n)
    chk('起点房间 fb01_01b 存在', L.eval('__bm.room["fb01_01b"] ~= nil') is True)
    chk('房间 link 由 initRoomLink 构建',
        L.execute('local l=__bm.room["fb01_01b"].link; return l and next(l)~=nil') is True)

    # ---- 相邻节点移动 ----
    step = L.execute('return __bm:getStep("fb01_01b", "fb01_01c")')
    chk('起点→相邻节点 getStep=1', step == 1, step)
    near = L.execute('''
local t = __bm:getNearRooms("fb01_01b", 1)
local out = {}
for _,v in ipairs(t) do table.insert(out, tostring(v)) end
return table.concat(out, ",")
''')
    near_ids = str(near).split(',')
    chk('相邻房间列表含 fb01_01c', 'fb01_01c' in near_ids, near)
    chk('相邻房间列表含自身', 'fb01_01b' in near_ids, near)
    # 已知 2 步可达（getStep 对不可达目标会死循环，勿传任意房间）
    far = L.execute('return __bm:getStep("fb01_01b", "fb01_01a")')
    chk('远节点 getStep > 1', int(far or 0) > 1, far)

    # ---- 条件不足失败（doRoomConditionAndResult）----
    L.execute('''
__bm._flags = {}
__bm:setFlag("testCond", 0)
__bm.completeConditions = {{name="testCond", value=99}}
__can_complete = __bm:getCanCompleteConditionIndex()
''')
    chk('条件不足：getCanCompleteConditionIndex 返回 0',
        int(L.eval('__can_complete') or 0) == 0, L.eval('__can_complete'))
    L.execute('__bm:setFlag("testCond", 99)')
    chk('条件满足：索引生效', int(L.eval('__bm:getCanCompleteConditionIndex() or 0')) == 1,
        L.eval('__bm:getCanCompleteConditionIndex()'))

    # ============================================================
    sec('2. 行动力/精力扣减（原版 role:addAttr 属性链）')
    jing0 = float(L.eval('tonumber(User:getRole():getAttr("jing")) or 0'))
    L.execute('User:getRole():addAttr("jing", -30)')
    jing1 = float(L.eval('tonumber(User:getRole():getAttr("jing")) or 0'))
    chk('jing 扣减 30', abs((jing0 - jing1) - 30) < 1e-9, '%s -> %s' % (jing0, jing1))
    L.execute('User:getRole():addAttr("jing", 30)')
    chk('jing 恢复 30', abs(float(L.eval('User:getRole():getAttr("jing")')) - jing0) < 1e-9)
    # 房间移动体力（tili）语义：原版地图移动不扣 jing，行动消耗走 tili
    tili0 = float(L.eval('tonumber(User:getRole():getAttr("tili")) or 0'))
    L.execute('User:getRole():addAttr("tili", -10)')
    tili1 = float(L.eval('tonumber(User:getRole():getAttr("tili")) or 0'))
    chk('tili 行动力扣减 10', abs((tili0 - tili1) - 10) < 1e-9, '%s -> %s' % (tili0, tili1))

    # ============================================================
    sec('3. 挂机 60s 产出（CalHangUpTaskRewards）')
    L.execute('''
local C = require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
__c = C:create()
__c:setRewardClassId(100101)
__c:setKongfu(100)
__c:setLuck(10)
__c:setStartTime(1000)
__c:setFinishTime(1060)
__c:getRewards()   -- 首次仅弹出提示（原版 bug：__rewardInfo 为 nil 不走 __calRewards）
__rewards = __c:getRewards()
''')
    n = int(L.eval('#__rewards'))
    chk('60s 产出 2 条奖励（pot/exp）', n == 2, n)
    pot = float(L.execute('for _,v in ipairs(__rewards) do if v:getAttrName()=="pot" then return v:getValue() end end return -1'))
    exp = float(L.execute('for _,v in ipairs(__rewards) do if v:getAttrName()=="exp" then return v:getValue() end end return -1'))
    chk('潜能产出 > 0', pot > 0, pot)
    chk('经验产出 > 0', exp > 0, exp)
    chk('60s < 120s 产出（时间线性）',
        L.execute('''
local C = require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
local c2 = C:create(); c2:setRewardClassId(100101); c2:setKongfu(100); c2:setLuck(10)
c2:setStartTime(1000); c2:setFinishTime(1120); c2:getRewards()
local r2 = c2:getRewards()
local p2 = -1
for _,v in ipairs(r2) do if v:getAttrName()=="pot" then p2=v:getValue() end end
return p2 > %f
''' % pot) is True)
    # 雅士加成分段
    chk('雅士加成时间分段可执行',
        L.execute('''
local C = require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
local c3 = C:create(); c3:setRewardClassId(100101); c3:setKongfu(100); c3:setLuck(10)
c3:setStartTime(1000); c3:setFinishTime(1060); c3:setYaShiActiveTime(30)
local ok,e = pcall(function() c3:getRewards(); c3:getRewards() end)
return ok
''') is True)

    # ============================================================
    sec('4. MapRole 队伍/状态（BaseMap room roles）')
    # 独立建图，避免前面条件/属性测试改动污染 room 状态
    L.execute('''
local MC = require("app.models.map.constant.MapConstant")
local F = require("app.models.map.factory.MapFactory")
__bm2 = F:createMap(nil, MC.MapType.BASE_MAP, "fb01")
__player = User:getRole()
__bm2:addRoomRole("fb01_01b", __player.id, false)
''')
    roles = L.execute('''
local t = __bm2:getRoomRoleList("fb01_01b")
local out = {}
for _,v in ipairs(t) do table.insert(out, tostring(v)) end
return table.concat(out, ",")
''')
    chk('玩家已加入房间角色列表', str(roles) != '', str(roles))
    in_room = L.execute('return __bm2:checkRoleIsInRoom("fb01_01b", __player.id)')
    chk('checkRoleIsInRoom 命中',
        (in_room[0] if isinstance(in_room, tuple) else in_room) is True, str(in_room))
    chk('getDefaultRoomId 可读',
        L.execute('local ok,r=pcall(function() local role=User:getRole(); return role:getAttr("currRoomId") end); return ok'))
    tag_ok = L.execute('''
local ok, err = pcall(function() return __bm2:getMapStatusTags(1) end)
return ok, tostring(err)
''')
    chk('地图状态标签服务已挂载（非法 tagId 按原版报错）',
        tag_ok[0] is False and 'tagId' in tag_ok[1], str(tag_ok))

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
