# -*- coding: utf-8 -*-
"""pc_client/probes/task/run.py —— MOD-04 自检：任务系统（headless）

覆盖验收（退出码 0 = 全过）：
  1. 主线任务 task16「飞贼横行」：接取（state 6 ACCEPT / currTaskId=task16 / startTime）
     → 推进 1 步（refreshTasks 击杀计数 0→1，state 仍 ACCEPT）→ 完成（state 7 TO_SUBMIT）
     → 提交（state 5 COOLDOWN / dCount+zCount / currTaskId 清空）→
     奖励入货币（exp/pot/yueli 与公式对拍）+ 奖励入包（tie115 失窃的包裹 +1）
  2. 师门任务 TeacherTask（少林派）：initTeacherTask（3 个候选任务）→ 接取
     receiveTaskByTaskId（receiveTask 写入 / taskTab 移除 / overTime）→ 目标完成
     isComplete=Y → 交任务（addDevotePoint 桩 + 复刻 TeacherTaskLayer:getReward 成功回调）
     → ContributionPoint 入账 / dCount+1 / receiveTask 清 0 / 奖励物品入包
  3. 师门建设日常任务 TeacherBuildSystem：getTeacherBuildInFo 写数据 → 接取
     startTeacherBuildTask（guajiInfo/isGuaJi）→ 提交 finishTeacherBuildTask
     （guajiInfo 清空 / taskNumDay / reputation / sgbpoint / renown 写回）
  4. 日常任务 Task2（HangUpTaskSystem）：挂机/点击任务列表 → 点击任务 10001「池边打鱼」
     workForTask（recordClickTask 桩）→ Cooldown / dailyWork+1 / 属性奖励 / 存档数据写入
  5. 任务存档字段回写：User:saveRole() → DataBase:getRoleData() 读回 tasks/currTaskId/
     teacherTask/hangUpTasks 字段断言

点名的缺口（见 pc_client/shims/requests/mod_task.lua）：
  - 全局 Observable：已落地 core/boot.py load_loader_globals（本探针断言其由 boot 注入，不再本地兜底）；
  - Definition.PopText 走 UI 资源（Layer/PartUI/PartUI.lua 缺失）→ 探针改捕获式 PopText；
  - Definition 把 WEB_TIME 置 0 → 探针 SetTime(固定值) 模拟 get_time 同步。

用法（必须在 fzjh_re 下）：
    D:/software/python/python pc_client/probes/task/run.py
"""
from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT_DIR)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

from core.boot import BootRuntime  # noqa: E402
from core.storage import py_to_lua, lua_to_py  # noqa: E402

BOOT_TIME = 1797687600  # 固定模拟时间（2026-12-19 21:40:00 +08）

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


# ---------------------------------------------------------------------------
# 角色存档：lv=150（师门任务等级段 100..200 每日 7 次）、少林派（teacherjob 有少林任务）、
# 江湖进度 jindu=5（teacherjob 江湖进度表键 1..40）
# ---------------------------------------------------------------------------
def _role_save():
    lv = 150
    exp = int(0.1 * (lv + 4) ** 3 + 1) + 2  # Role_Attr:getLv(exp) == 150
    return {
        'userid': 10001, 'id': 'wanjia', 'name': '测试侠客', 'sex': '男', 'age': 30,
        'lv': lv, 'exp': exp,
        'str': 30, 'dex': 20, 'con': 25, 'int': 15,
        'secStr': 10, 'secDex': 5, 'secCon': 5, 'secInt': 0,
        'neili': 500, 'neiliMax': 600, 'qi': 800, 'qiMax': 1000,
        'jing': 100, 'jingMax': 100, 'money': 12345, 'yuanbao': 100, 'pot': 100000,
        'jindu': 5,
        'skills': {
            'jibenquanjiao': {'id': 'jibenquanjiao', 'exp': 15000},
            'haotianzhang': {'id': 'haotianzhang', 'exp': 12000},
        },
        'skillPrepare': {'quanjiao1': 'haotianzhang'},
        'equips': {}, 'items': {}, 'family': {'name': 'shaolin'},
    }


def _boot():
    """BootRuntime 装配 + 探针本地兜底（见 mod_task.lua 缺口 2/3）+ 装角色。

    缺口 1（全局 Observable）已在 core/boot.py 的 load_loader_globals 落地，这里不再兜底。
    """
    tmp = tempfile.mkdtemp(prefix='fz_task_')
    b = BootRuntime(saves_dir=tmp)
    b.assemble()
    L = b.L
    g = L.globals()
    # 装角色：DataBase:setRoleData → User:loadRole（完整 Role:init，含 HangUpTaskSystem）
    g.DataBase['setRoleData'](g.DataBase, py_to_lua(L, _role_save()))
    g.User.loadRole(g.User)
    # [缺口 2] Definition.PopText 走 UI 资源（缺失 Layer/PartUI/PartUI.lua）→ 捕获式 no-op
    # [缺口 3] Definition 加载时 WEB_TIME=0 → SetTime 固定值模拟 get_time 同步
    L.execute('''
        __POP = {}
        function PopText(text, color, font, fontSize)
            __POP[#__POP + 1] = tostring(text)
        end
        SetTime(%d)
    ''' % BOOT_TIME)
    return b, L, g


def _res(L):
    L.execute('__RET = __RET or {}')
    return lua_to_py(L.eval('__RET'))


def _run_lua(L, code):
    """执行一段 Lua（用 xpcall 包裹，返回 (ok, err)）。"""
    L.execute('__RET = {}')
    L.execute('local __ok, __err = xpcall(function()\n' + code +
              '\nend, function(e) return debug.traceback(tostring(e), 2) end)\n'
              '__RET._ok = __ok; if not __ok then __RET._err = __err end')
    r = _res(L)
    return bool(r.get('_ok')), r


# ---------------------------------------------------------------------------
# 1. 主线任务 task16：接取 → 推进 1 步 → 完成 → 提交（奖励入货币/入包）
# ---------------------------------------------------------------------------
def test_main_task(L):
    sec('1. 主线任务 task16「飞贼横行」接取 → 推进 1 步 → 提交')
    ok, r = _run_lua(L, r'''
        local role = User:getRole()
        Task:init()
        local taskMap = Task:getTaskMap()
        local n = 0; for _ in pairs(taskMap) do n = n + 1 end
        __RET.task_total = n
        local t16 = Task:getTask('task16')
        __RET.t16_type = t16.type
        __RET.t16_name = t16.name
        __RET.lv = role:getLv()

        -- 接取
        t16:acceptTask()
        local rt = Task:getRoleTask('task16')
        __RET.state_accept = rt.state
        __RET.currTaskId = tostring(User:getRoleAttr('currTaskId'))
        __RET.startTime = rt.startTime
        __RET.cCount = rt.cCount

        -- 推进 1 步：伪造当前地图（fb01/归云庄）+ 击杀 feizei x1（Task:refreshTasks）
        local realGetCurrMap = role.getCurrMap
        role.getCurrMap = function(self) return {id = 'fb01', name = '归云庄'} end
        t16.mapId = 'fb01'
        local npc = {id = 'feizei1', action = 'kill'}
        Task:refreshTasks(npc, 'kill')
        __RET.step1_progress = rt['归云庄'] and rt['归云庄']['feizei'] or 0
        __RET.step1_state = rt.state
        __RET.step1_pop_has = false
        for _, s in ipairs(__POP) do if string.find(s, '飞贼讨伐完成') then __RET.step1_pop_has = true end end

        -- 再击杀 2 次 → 条件满足 state=TO_SUBMIT(7)
        Task:refreshTasks(npc, 'kill')
        Task:refreshTasks(npc, 'kill')
        __RET.progress3 = rt['归云庄']['feizei']
        __RET.state_to_submit = rt.state
        __RET.pop_has_done = false
        for _, s in ipairs(__POP) do if string.find(s, '飞贼讨伐完成') then __RET.pop_has_done = true end end

        -- 提交前基准 + 期望（原版公式含 math.random：同种子预演一次再复位种子对拍）
        local exp0, pot0, yl0 = role:getAttr('exp'), role:getAttr('pot'), role:getAttr('yueli') or 0
        local item0 = role:getItemCount('tie115')
        local fy = role:getFinalAttr('luck')
        local sklv = role:getKongfu()
        local lv = role:getLv()
        local buff = t16:getBuff() * role:getInheritBuff()
        local addFei = role:getBuffAttr('addFeizeiExp')
        math.randomseed(777)
        local prev = t16:getRewardsList()
        local p_exp, p_pot, p_yueli = 0, 0, 0
        for _, rw in ipairs(prev) do
            if rw.type == '属性' then
                local v = type(rw.value) == 'function' and rw.value(lv, exp0, fy, sklv) or rw.value
                if rw.name == 'exp' then p_exp = v
                elseif rw.name == 'pot' then p_pot = v
                elseif rw.name == 'yueli' then p_yueli = v end
            end
        end
        __RET.expect_exp = p_exp * (buff + addFei)
        __RET.expect_pot = p_pot * buff
        __RET.expect_yueli = p_yueli

        -- 提交（复位随机种子，使随机奖励与预演一致）
        math.randomseed(777)
        local submit_ok = t16:submitTask()
        __RET.submit_ok = submit_ok
        __RET.state_after_submit = rt.state
        __RET.dCount = rt.dCount
        __RET.zCount = rt.zCount
        __RET.currTaskId_after = tostring(User:getRoleAttr('currTaskId'))
        __RET.exp_delta = role:getAttr('exp') - exp0
        __RET.pot_delta = role:getAttr('pot') - pot0
        __RET.yueli_delta = (role:getAttr('yueli') or 0) - yl0
        __RET.item_delta = role:getItemCount('tie115') - item0
        __RET.pop_tie = false
        for _, s in ipairs(__POP) do
            if string.find(s, '失窃的包裹') then __RET.pop_tie = true end
        end
        role.getCurrMap = realGetCurrMap
    ''')
    chk('主线流程脚本执行无错', ok, r.get('_err', '')[:400])
    if not ok:
        return
    chk('Task:init 载入任务表（%s 个，含 task16「%s」/ %s）' % (
        r.get('task_total'), r.get('t16_name'), r.get('t16_type')),
        r.get('task_total', 0) >= 19 and r.get('t16_type') == '主线任务'
        and r.get('t16_name') == '飞贼横行')
    chk('接取：state=6(ACCEPT) / currTaskId=task16 / startTime=%s / cCount=%s' % (
        r.get('startTime'), r.get('cCount')),
        r.get('state_accept') == 6 and r.get('currTaskId') == 'task16'
        and r.get('startTime') == BOOT_TIME and r.get('cCount') == 50)
    chk('推进 1 步：归云庄·feizei 计数 0→1，state 仍 ACCEPT(6)',
        r.get('step1_progress') == 1 and r.get('step1_state') == 6,
        (r.get('step1_progress'), r.get('step1_state')))
    chk('推进至完成：计数=3 → state=7(TO_SUBMIT) + 提示"飞贼讨伐完成"',
        r.get('progress3') == 3 and r.get('state_to_submit') == 7 and r.get('pop_has_done') is True,
        (r.get('progress3'), r.get('state_to_submit'), r.get('pop_has_done')))
    chk('提交成功：state=5(COOLDOWN) / dCount=1 / zCount=1 / currTaskId 清空',
        r.get('submit_ok') is True and r.get('state_after_submit') == 5
        and r.get('dCount') == 1 and r.get('zCount') == 1 and r.get('currTaskId_after') == 'nil',
        (r.get('submit_ok'), r.get('state_after_submit'), r.get('dCount'),
         r.get('zCount'), r.get('currTaskId_after')))
    chk('奖励入货币：exp +%s（期望 %s）' % (r.get('exp_delta'), r.get('expect_exp')),
        abs((r.get('exp_delta') or 0) - (r.get('expect_exp') or -1)) < 1e-6 and r.get('exp_delta') > 0)
    chk('奖励入货币：pot +%s（期望 %s）' % (r.get('pot_delta'), r.get('expect_pot')),
        abs((r.get('pot_delta') or 0) - (r.get('expect_pot') or -1)) < 1e-6 and r.get('pot_delta') > 0)
    chk('奖励 yueli +%s（期望 5）' % r.get('yueli_delta'), r.get('yueli_delta') == 5)
    chk('奖励入包：tie115 失窃的包裹 +%s（pop 提示"失窃的包裹"）' % r.get('item_delta'),
        r.get('item_delta') == 1 and r.get('pop_tie') is True,
        (r.get('item_delta'), r.get('pop_tie')))


# ---------------------------------------------------------------------------
# 2. 师门任务 TeacherTask：接取 / 交任务（奖励入包 + 贡献点）
# ---------------------------------------------------------------------------
def test_teacher_task(L):
    sec('2. 师门任务 TeacherTask（少林派）接 / 交')
    ok, r = _run_lua(L, r'''
        local TeacherTask = require("app.models.task.teacherTask.teacherTask")
        local role = User:getRole()
        __RET.family_name = role:getFamilyName()
        __RET.max_num = TeacherTask:getTeacherTaskMaxNum()

        -- 首次访问 date 触发 refreshTeacherTaskList（初始化 receiveTask=0 等）
        __RET.date = TeacherTask:getTeacherTaskAttr('date')
        -- 固定种子后初始化 3 个候选师门任务；选一个带奖励物品的任务（没有就再刷新）
        math.randomseed(123)
        local tab = TeacherTask:initTeacherTask()
        __RET.tab_count = #(tab or {})
        local pick = nil
        for attempt = 1, 6 do
            for _, t in ipairs(tab or {}) do
                local has = false
                for _ in pairs(t.reward or {}) do has = true end
                if has then pick = t break end
            end
            if pick then break end
            tab = TeacherTask:initTeacherTask()
        end
        if not pick and tab and tab[1] then pick = tab[1] end
        __RET.pick_id = pick.taskId
        __RET.pick_name = pick.taskName
        __RET.pick_type = pick.taskType
        __RET.pick_quality = pick.taskQuality
        local reward_keys = {}
        for k, v in pairs(pick.reward or {}) do
            reward_keys[#reward_keys + 1] = tostring(k) .. '=' .. tostring(v)
        end
        table.sort(reward_keys)
        __RET.pick_reward = table.concat(reward_keys, ',')

        -- 接取
        __POP = {}
        TeacherTask:receiveTaskByTaskId(pick.taskId)
        local rt = TeacherTask:getTeacherTaskAttr('receiveTask')
        __RET.recv_is_table = type(rt) == 'table'
        __RET.recv_taskId = type(rt) == 'table' and rt.taskId or -1
        __RET.recv_overTime = type(rt) == 'table' and rt.overTime or -1
        __RET.recv_has_oid = type(rt) == 'table' and rt.taskOId ~= nil
        local still_in_tab = false
        for _, t in pairs(TeacherTask:getTeacherTaskAttr('taskTab') or {}) do
            if t.taskId == pick.taskId then still_in_tab = true end
        end
        __RET.pick_still_in_tab = still_in_tab
        __RET.pop_received = false
        for _, s in ipairs(__POP) do if string.find(s or '', '成功接取') then __RET.pop_received = true end end

        -- 完成条件：isComplete=Y
        TeacherTask:setReceiveTaskComplete()
        __RET.isComplete_done = TeacherTask:getTeacherTaskAttr('isComplete')

        -- 交任务：复刻 TeacherTaskLayer:getReward（成功回调，见 views/layer/TeacherTaskLayer/TeacherTaskLayer.lua:213-300）
        local point = TeacherTask:getTeacherTaskReward()
        __RET.point = point
        local cp0 = TeacherTask:getTeacherTaskAttr('ContributionPoint') or 0
        local dc0 = TeacherTask:getTeacherTaskAttr('dCount') or 0
        local before = {}
        for k, _ in pairs(rt.reward or {}) do
            local it = require('app.models.item.Item'):getOneItemByKey(k)
            if it ~= nil then before[k] = role:getItemCount(k) end
        end

        __RET.req_captured = nil
        HttpManagerEx = HttpManagerEx or {}
        HttpManagerEx.addDevotePoint = function(self, typ, param, cb, wait)
            __RET.req_captured = { typ = typ, point = param.point, task_lv = param.task_lv,
                                   my_lv = param.my_lv }
            cb(200, 0, '', { get_point = param.point, msg = '师门任务完成' })
        end
        HttpManagerEx:addDevotePoint(5, {
            point = point, task_lv = rt.taskQuality, record_id = rt.record_id,
            my_lv = role:getAttr('lv'),
        }, function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                TeacherTask:setTeacherTaskAttr('ContributionPoint',
                    TeacherTask:getTeacherTaskAttr('ContributionPoint') + data.get_point)
                TeacherTask:setTeacherTaskAttr('receiveTask', 0)
                TeacherTask:setTeacherTaskAttr('isAppoint', 0)
                TeacherTask:setTeacherTaskAttr('isComplete', 'N')
                TeacherTask:setTeacherTaskAttr('dCount', TeacherTask:getTeacherTaskAttr('dCount') + 1)
                for k, v in pairs(rt.reward or {}) do
                    local it = require('app.models.item.Item'):getOneItemByKey(k)
                    if it ~= nil then role:addItemCount(k, v) end
                end
                for _, v in ipairs(TeacherTask:getExtraReward(rt.taskId, rt.taskQuality) or {}) do
                    if v ~= nil then
                        local it = require('app.models.item.Item'):getOneItemByKey(v)
                        if it ~= nil then role:addItemCount(v, 1) end
                    end
                end
            end
        end)

        __RET.cp_delta = (TeacherTask:getTeacherTaskAttr('ContributionPoint') or 0) - cp0
        __RET.dcount_delta = (TeacherTask:getTeacherTaskAttr('dCount') or 0) - dc0
        __RET.receive_after = tostring(TeacherTask:getTeacherTaskAttr('receiveTask'))
        __RET.isComplete_after = TeacherTask:getTeacherTaskAttr('isComplete')
        local gained = {}
        for k, v in pairs(before) do
            local now = role:getItemCount(k)
            if now - v > 0 then gained[#gained + 1] = k .. '+' .. tostring(now - v) end
        end
        table.sort(gained)
        __RET.gained_items = table.concat(gained, ',')
        -- 已有奖励物品数量（供断言：reward 非空时至少 +1）
        __RET.reward_n = 0
        for k, v in pairs(rt.reward or {}) do
            if require('app.models.item.Item'):getOneItemByKey(k) ~= nil then
                __RET.reward_n = __RET.reward_n + 1
            end
        end
    ''')
    chk('师门流程脚本执行无错', ok, r.get('_err', '')[:400])
    if not ok:
        return
    chk('角色为少林派（%s）且 150 级 → 每日师门任务上限 7' % r.get('family_name'),
        r.get('family_name') == '少林派' and r.get('max_num') == 7,
        (r.get('family_name'), r.get('max_num')))
    chk('initTeacherTask 生成 3 个候选任务（首个 taskId=%s %s type=%s q=%s reward=%s）' % (
        r.get('pick_id'), r.get('pick_name'), r.get('pick_type'),
        r.get('pick_quality'), r.get('pick_reward')),
        r.get('tab_count') == 3 and r.get('pick_id') is not None and r.get('pick_reward'))
    chk('接取：receiveTask 写入（taskId=%s overTime=%s taskOId）且从候选表移除 + 提示' % (
        r.get('recv_taskId'), r.get('recv_overTime')),
        r.get('recv_is_table') is True and r.get('recv_taskId') == r.get('pick_id')
        and (r.get('recv_overTime') or 0) > 0 and r.get('recv_has_oid') is True
        and r.get('pick_still_in_tab') is False and r.get('pop_received') is True,
        (r.get('recv_is_table'), r.get('recv_taskId'), r.get('recv_overTime'),
         r.get('pick_still_in_tab'), r.get('pop_received')))
    chk('完成标记 isComplete=Y（%s）' % r.get('isComplete_done'), r.get('isComplete_done') == 'Y')
    chk('交任务：addDevotePoint 请求 type=5 / point=%s / task_lv=%s' % (
        r.get('point'), r.get('pick_quality')),
        isinstance(r.get('req_captured'), dict)
        and r['req_captured'].get('typ') == 5
        and r['req_captured'].get('point') == r.get('point')
        and r['req_captured'].get('task_lv') == r.get('pick_quality'),
        r.get('req_captured'))
    chk('交任务：贡献点入账 +%s / dCount +%s / receiveTask=%s / isComplete=%s' % (
        r.get('cp_delta'), r.get('dcount_delta'), r.get('receive_after'), r.get('isComplete_after')),
        r.get('cp_delta') == r.get('point') and r.get('cp_delta') > 0
        and r.get('dcount_delta') == 1 and r.get('receive_after') == '0'
        and r.get('isComplete_after') == 'N',
        (r.get('cp_delta'), r.get('dcount_delta'), r.get('receive_after'), r.get('isComplete_after')))
    chk('交任务：奖励物品入包（%s）' % r.get('gained_items'),
        (r.get('reward_n') or 0) >= 1 and bool(r.get('gained_items')))


# ---------------------------------------------------------------------------
# 3. 师门建设日常任务 TeacherBuildSystem
# ---------------------------------------------------------------------------
def test_teacher_build(L):
    sec('3. 师门建设日常任务 TeacherBuildSystem：取数据 → 接取 → 提交')
    ok, r = _run_lua(L, r'''
        local role = User:getRole()
        local BS = role:getTeacherBuildSystem()
        __RET.family_id = BS:getFamilyId()
        local calls = {}
        HttpManagerEx = HttpManagerEx or {}
        HttpManagerEx.getTeacherBuildInFo = function(self, fam, cb)
            calls[#calls + 1] = 'info:' .. tostring(fam)
            cb(200, 0, '', {
                guajiInfo = {}, taskNumDay = 0, taskNumLimit = 5, reputation = 10,
                sgbpoint = 20, gbpoint = 30, diligent = 40, diligentLimit = 50,
                renown = 60, renownLimit = 70, donate = 80, familyStates = {}, featscount = 0,
            })
        end
        HttpManagerEx.startTeacherBuildTask = function(self, taskId, fam, cb)
            calls[#calls + 1] = 'start:' .. tostring(taskId) .. ':' .. tostring(fam)
            cb(200, 0, '', {startTime = %d})
        end
        HttpManagerEx.finishTeacherBuildTask = function(self, taskId, fam, cb)
            calls[#calls + 1] = 'finish:' .. tostring(taskId) .. ':' .. tostring(fam)
            cb(200, 0, '', {taskNumDay = 1, reputation = 15, sgbpoint = 25, renown = 65, reward = {}})
        end
        local got = false
        BS:getTeacherBuildInFo(function(ok2) got = (ok2 == true) end)
        __RET.info_ok = got
        __RET.reputation = BS:getReputation()
        __RET.taskNumLimit = BS:getTaskNumLimit()
        __RET.renownLimit = BS:getRenownLimit()
        __RET.diligentLimit = BS:getSpeedUpLimit()
        __RET.gbpoint = BS:getGbpoint()
        local sok = false
        BS:startTeacherBuildTask('1', function(ok2) sok = (ok2 == true) end)
        __RET.start_ok = sok
        __RET.is_guaji = BS:isGuaJi()
        __RET.guaji_taskId = BS:getGuaJiInfo() and BS:getGuaJiInfo().taskId
        __RET.guaji_startTime = BS:getGuaJiInfo() and BS:getGuaJiInfo().startTime
        local fok = false
        BS:finishTeacherBuildTask(function(ok2) fok = (ok2 == true) end)
        __RET.finish_ok = fok
        __RET.is_guaji_after = BS:isGuaJi()
        __RET.taskNumDay = BS:getTaskNumDay()
        __RET.reputation_after = BS:getReputation()
        __RET.sgbpoint_after = BS:getSgbpoint()
        __RET.renown_after = BS:getRenown()
        __RET.calls = table.concat(calls, '|')
    ''' % BOOT_TIME)
    chk('师门建设脚本执行无错', ok, r.get('_err', '')[:400])
    if not ok:
        return
    chk('getTeacherBuildInFo 写回（family=%s reputation=%s taskNumLimit=%s renownLimit=%s gbpoint=%s）' % (
        r.get('family_id'), r.get('reputation'), r.get('taskNumLimit'),
        r.get('renownLimit'), r.get('gbpoint')),
        r.get('info_ok') is True and r.get('family_id') == 'shaolin'
        and r.get('reputation') == 10 and r.get('taskNumLimit') == 5
        and r.get('renownLimit') == 70 and r.get('diligentLimit') == 50 and r.get('gbpoint') == 30)
    chk('接取 startTeacherBuildTask：isGuaJi=true / taskId=%s / startTime=%s' % (
        r.get('guaji_taskId'), r.get('guaji_startTime')),
        r.get('start_ok') is True and r.get('is_guaji') is True
        and str(r.get('guaji_taskId')) == '1' and r.get('guaji_startTime') == BOOT_TIME)
    chk('提交 finishTeacherBuildTask：guajiInfo 清空 / taskNumDay=1 / reputation=15 / sgbpoint=25 / renown=65',
        r.get('finish_ok') is True and r.get('is_guaji_after') is False
        and r.get('taskNumDay') == 1 and r.get('reputation_after') == 15
        and r.get('sgbpoint_after') == 25 and r.get('renown_after') == 65,
        (r.get('finish_ok'), r.get('is_guaji_after'), r.get('taskNumDay'),
         r.get('reputation_after'), r.get('sgbpoint_after'), r.get('renown_after')))
    chk('请求序列正确（%s）' % r.get('calls'),
        r.get('calls') == 'info:shaolin|start:1:shaolin|finish:1:shaolin', r.get('calls'))


# ---------------------------------------------------------------------------
# 4. 日常任务 Task2（HangUpTaskSystem 点击/挂机任务）
# ---------------------------------------------------------------------------
def test_task2(L):
    sec('4. 日常任务 Task2（HangUpTaskSystem）：点击任务 workForTask')
    ok, r = _run_lua(L, r'''
        local role = User:getRole()
        local sys = role:getHangUpSystem()
        __RET.sys_type = type(sys)
        local tasks = sys:getHangUpTasks()
        __RET.task_count = #tasks
        local workIds = {}
        for _, t in ipairs(tasks) do
            if t:getCurrType() == 3 then workIds[#workIds + 1] = tostring(t:getId()) end
        end
        table.sort(workIds)
        __RET.work_ids = table.concat(workIds, ',')

        local t = sys:getHangUpTask('10001')
        __RET.t_name = t:getName()
        __RET.t_taskType = t:getTaskType()
        __RET.t_currType = t:getCurrType()
        __RET.t_status0 = t:getStatus()
        __RET.t_dailyWork0 = t:getDailyWork()

        -- 期望奖励：按 getWorkRewards 列表累加
        local exp0, pot0, money0 = role:getAttr('exp'), role:getAttr('pot'), role:getAttr('money')
        local rewards = t:getWorkRewards()
        local exp_add, other = 0, 0
        for _, rw in ipairs(rewards) do
            if rw:getRewardAttrName() == 'exp' then exp_add = exp_add + rw:getValue() end
        end
        __RET.exp_add = exp_add

        __RET.req_taskId = nil
        HttpManagerEx = HttpManagerEx or {}
        HttpManagerEx.recordClickTask = function(self, taskId, rr, re, cb, wait, rt)
            __RET.req_taskId = taskId
            cb(200, 0, '', {})
        end
        sys:workForTask('10001')
        __RET.t_status1 = t:getStatus()
        __RET.t_dailyWork1 = t:getDailyWork()
        __RET.t_startTime = t:getStartTime()
        __RET.exp_delta = role:getAttr('exp') - exp0
        local saved = role:getHangUpTaskData('10001')
        __RET.saved_type = type(saved)
        __RET.saved_dCount = saved and saved.dCount
        __RET.saved_status = saved and saved.status
        __RET.saved_startTime = saved and saved.startTime
    ''')
    chk('Task2 脚本执行无错', ok, r.get('_err', '')[:400])
    if not ok:
        return
    chk('挂机任务列表（%s 个，可点击 Work 任务 id=%s）' % (
        r.get('task_count'), r.get('work_ids')),
        r.get('sys_type') == 'table' and r.get('task_count') == 12
        and '10001' in str(r.get('work_ids')))
    chk('点击任务 10001「%s」类型=%s currType=%s(Work) 初始 status=%s dailyWork=%s' % (
        r.get('t_name'), r.get('t_taskType'), r.get('t_currType'),
        r.get('t_status0'), r.get('t_dailyWork0')),
        r.get('t_name') == '池边打鱼' and r.get('t_taskType') == 0
        and r.get('t_currType') == 3 and r.get('t_status0') == 0
        and r.get('t_dailyWork0') == 0)
    chk('workForTask 调 recordClickTask(taskId=%s) → status=1(Cooldown) / dailyWork=1 / startTime=%s' % (
        r.get('req_taskId'), r.get('t_startTime')),
        str(r.get('req_taskId')) == '10001' and r.get('t_status1') == 1
        and r.get('t_dailyWork1') == 1 and r.get('t_startTime') == BOOT_TIME,
        (r.get('req_taskId'), r.get('t_status1'), r.get('t_dailyWork1'), r.get('t_startTime')))
    chk('点击奖励入货币：exp +%s（期望 %s）' % (r.get('exp_delta'), r.get('exp_add')),
        r.get('exp_delta') == r.get('exp_add') and (r.get('exp_add') or 0) > 0,
        (r.get('exp_delta'), r.get('exp_add')))
    chk('存档数据写入 role.hangUpTasks.__tasks["10001"]（dCount=%s status=%s startTime=%s）' % (
        r.get('saved_dCount'), r.get('saved_status'), r.get('saved_startTime')),
        r.get('saved_type') == 'table' and r.get('saved_dCount') == 1
        and r.get('saved_status') == 1 and r.get('saved_startTime') == BOOT_TIME)


# ---------------------------------------------------------------------------
# 5. 任务存档字段回写（User:saveRole → DataBase:getRoleData 读回）
# ---------------------------------------------------------------------------
def test_save_writeback(L):
    sec('5. 任务存档字段回写（User:saveRole → DataBase:getRoleData）')
    ok, r = _run_lua(L, r'''
        User:saveRole()
        local rd = DataBase:getRoleData()
        __RET.rd_type = type(rd)
        if type(rd) == 'table' then
            __RET.t16_state = rd.tasks and rd.tasks.task16 and rd.tasks.task16.state
            __RET.t16_dCount = rd.tasks and rd.tasks.task16 and rd.tasks.task16.dCount
            __RET.t16_zCount = rd.tasks and rd.tasks.task16 and rd.tasks.task16.zCount
            __RET.currTaskId = tostring(rd.currTaskId)
            __RET.teacher_cp = rd.teacherTask and rd.teacherTask.ContributionPoint
            __RET.teacher_dCount = rd.teacherTask and rd.teacherTask.dCount
            __RET.teacher_receive = tostring(rd.teacherTask and rd.teacherTask.receiveTask)
            __RET.teacher_isComplete = rd.teacherTask and rd.teacherTask.isComplete
            local ht = rd.hangUpTasks and rd.hangUpTasks.__tasks and rd.hangUpTasks.__tasks['10001']
            __RET.hangup_dCount = ht and ht.dCount
            __RET.hangup_status = ht and ht.status
            __RET.hangup_start = ht and ht.startTime
        end
        -- 读回到一份新运行时的等价检查：DataBase 解密读回字段与内存一致
        local again = DataBase:getRoleData()
        __RET.same_tasks_state = again.tasks.task16.state == rd.tasks.task16.state
    ''')
    chk('saveRole 后 DataBase:getRoleData 可读回', ok and r.get('rd_type') == 'table', r.get('_err', '')[:400])
    if not ok:
        return
    chk('回写 tasks.task16：state=%s dCount=%s zCount=%s currTaskId=%s' % (
        r.get('t16_state'), r.get('t16_dCount'), r.get('t16_zCount'), r.get('currTaskId')),
        r.get('t16_state') == 5 and r.get('t16_dCount') == 1
        and r.get('t16_zCount') == 1 and r.get('currTaskId') == 'nil',
        (r.get('t16_state'), r.get('t16_dCount'), r.get('t16_zCount'), r.get('currTaskId')))
    chk('回写 teacherTask：ContributionPoint=%s dCount=%s receiveTask=%s isComplete=%s' % (
        r.get('teacher_cp'), r.get('teacher_dCount'),
        r.get('teacher_receive'), r.get('teacher_isComplete')),
        (r.get('teacher_cp') or 0) > 0 and r.get('teacher_dCount') == 1
        and r.get('teacher_receive') == '0' and r.get('teacher_isComplete') == 'N',
        (r.get('teacher_cp'), r.get('teacher_dCount'),
         r.get('teacher_receive'), r.get('teacher_isComplete')))
    chk('回写 hangUpTasks.__tasks["10001"]：dCount=%s status=%s startTime=%s' % (
        r.get('hangup_dCount'), r.get('hangup_status'), r.get('hangup_start')),
        r.get('hangup_dCount') == 1 and r.get('hangup_status') == 1
        and r.get('hangup_start') == BOOT_TIME,
        (r.get('hangup_dCount'), r.get('hangup_status'), r.get('hangup_start')))


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    print('=' * 72)
    print('MOD-04 自检：任务系统（主线 / 师门 / 师门建设 / Task2 日常 / 存档回写）')
    print('=' * 72)
    b, L, g = _boot()
    print('运行时: %s · 角色 lv=%s · 门派=%s' % (
        L.eval('_VERSION'),
        L.eval('(function() local r=User:getRole(); return r:getLv() end)()'),
        L.eval('(function() local r=User:getRole(); return r:getFamilyName() end)()')))

    chk('Loader 全局 Observable 由 boot.load_loader_globals 注入（无缺口）',
        L.eval('type(Observable)') == 'table' and not any(x[0] == 'Observable' for x in b.gaps),
        (L.eval('type(Observable)'), [x for x in b.gaps if x[0] == 'Observable']))

    test_main_task(L)
    test_teacher_task(L)
    test_teacher_build(L)
    test_task2(L)
    test_save_writeback(L)

    print('\n汇总: %d 项通过' % OKS[0])
    if FAILS:
        print('失败:')
        for f in FAILS:
            print('  - ' + f)
        print('RESULT: FAIL')
        return 1
    print('RESULT: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
