# -*- coding: utf-8 -*-
"""pc_client/probes/fight/run.py —— MOD-06 战斗系统 headless 自检（demo 阶段）

验收（任务卡）：
  1. 同存档+同种子 3 场，逐帧 qi 轨迹一致（可复现）
  2. FightFormula 关键公式对拍（calAutoZhaoQiDamageAttackValue 等 7 例）
  3. PvE 结算写回 Role
  4. 退出码 0
"""
import os
import sys

_PC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, _PC)

import math  # noqa: E402

FAILURES = []


def check(name, cond, detail=''):
    print('  [%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                           (' | %s' % detail) if (detail and not cond) else ''))
    if not cond:
        FAILURES.append(name)
    return cond


def lua_floor(v, digits=0):
    """Helper:preciseDecimal(n, digits) = Helper:mathFloor(n*10^d)/10^d,
    mathFloor = floor(x + 1e-12)。"""
    return math.floor(v * (10 ** digits) + 1e-12) / (10 ** digits)


def main():
    from role_host import RoleHost
    host = RoleHost()
    L = host.L
    g = L.globals()

    # 静默 FightLog（海量）；战报（__fightReport 走 Helper:print_lua_table）保留
    L.execute('local LS = require("app.models.LogSystem.LogSystem"); LS.enabled = false')
    probes_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/')
    L.execute('package.path = package.path .. ";" .. %r' % (probes_dir + '/?.lua'))

    print('== MOD-06 战斗 headless 自检（demo）==')

    # ------------------------------------------------------------
    print('\n[1] FightFormula 关键公式对拍（Lua 原版 vs Python 复刻）')
    L.execute(r'''
local FF = require("app.FightSystem.FightFormula")
local BCC = require("app.FightSystem.Configuration.BattleConstConf")

local zhaoComb = {
    getAttack = function() return 30 end,
    getHit = function() return 20 end,
    getTopLimit = function() return 40 end,
    getAutoZhaoAtkDamageClass = function() return "0" end,
    getId = function() return "fake_zhao" end,
    getCombName = function() return "假招式" end
}
local attacker = {
    getAttr = function(self, k) if k == "name" then return "攻方" end return 0 end,
    getAtk = function() return 580.49 end,
    getPlusPointBattle = function() return 25 end,
    getDamage = function() return 50 end,
    getHitForce = function() return 120 end
}
local target = {
    getAttr = function(self, k) if k == "name" then return "守方" end return 0 end,
    getDef = function() return 123.4 end,
    getProtect = function() return 30 end,
    getDodgeForce = function() return 60 end,
    getParryForce = function() return 40 end,
    getHitForce = function() return 120 end
}

__f_qiDamage = FF:calAutoZhaoQiDamageAttackValue(zhaoComb, attacker, target)
__f_disability = FF:calDisabilityProbability(zhaoComb, attacker, target)
__f_qiMax = FF:calAutoZhaoQiMaxDamageAttackValue(__f_qiDamage, __f_disability, zhaoComb, attacker, target)
__f_dodge = FF:calAutoZhaoDodgeProbability(zhaoComb, attacker, target)
__f_parry = FF:calAutoZhaoParryProbability(zhaoComb, attacker, target)
__f_neiliCost = FF:calAutoAttackNeiliCost(25, 0, 0)
__f_tiliCost = FF:calAutoAttackTiliCost(33, 0, 0)

__consts = {}
local names = {
    "attackCorrectionFactor", "defCorrectionFactor", "zhaoCombAttackCorrectionFactor",
    "plusPointQiHurtFactorAddition", "qiMaxHurtCorrectionFactor",
    "disabledProbabilityCorrectionFactor", "zhaoDamageDisabledProbabilityCorrectionFactor",
    "dodgeProbabilityCorrectionFactor", "zhaoHitdodgeProbabilityCorrectionFactor",
    "debugParam_dodgeProbability", "parryProbabilityCorrectionFactor",
    "debugParam_parryProbability", "plusPointAutoZhaoNeiliCostCorrectionFactor"
}
for _, n in ipairs(names) do
    __consts[n] = BCC:get(n)
end
''')

    C = {k: float(L.eval('__consts.%s' % k)) for k in [
        'attackCorrectionFactor', 'defCorrectionFactor', 'zhaoCombAttackCorrectionFactor',
        'plusPointQiHurtFactorAddition', 'qiMaxHurtCorrectionFactor',
        'disabledProbabilityCorrectionFactor', 'zhaoDamageDisabledProbabilityCorrectionFactor',
        'dodgeProbabilityCorrectionFactor', 'zhaoHitdodgeProbabilityCorrectionFactor',
        'debugParam_dodgeProbability', 'parryProbabilityCorrectionFactor',
        'debugParam_parryProbability', 'plusPointAutoZhaoNeiliCostCorrectionFactor']}

    # Python 复刻（照源码公式）
    atk, dfn, attack, plus, qf = 580.49, 123.4, 30.0, 25.0, 0.0
    damage, protect, top = 50.0, 30.0, 40.0
    tdf, hf, zhit = 60.0, 120.0, 20.0
    pf = 40.0
    p_qiDamage = atk * C['attackCorrectionFactor'] * (1 + attack * C['zhaoCombAttackCorrectionFactor']) \
        / (dfn * C['defCorrectionFactor']) * (1 + plus * C['plusPointQiHurtFactorAddition'] + qf)
    p_disability = lua_floor(
        damage * C['disabledProbabilityCorrectionFactor'] / (protect + damage)
        * (1 + top * C['zhaoDamageDisabledProbabilityCorrectionFactor']), 4)
    p_qiMax = p_qiDamage * C['qiMaxHurtCorrectionFactor'] * p_disability
    p_dodge = lua_floor(max(
        tdf * C['dodgeProbabilityCorrectionFactor'] / (tdf + hf)
        * (1 - zhit * C['zhaoHitdodgeProbabilityCorrectionFactor'])
        + C['debugParam_dodgeProbability'], 0), 4) * 10000
    # 注意：源码取 target:getHitForce()（原版笔误/特殊设计，照录）
    p_parry = lua_floor(max(
        pf * C['parryProbabilityCorrectionFactor'] / (pf + hf) / 100
        + C['debugParam_parryProbability'], 0), 4) * 10000
    p_neiliCost = max(math.ceil(25 * C['plusPointAutoZhaoNeiliCostCorrectionFactor'] * 1 + 0), 0)
    p_tiliCost = max(math.ceil(33 * 1 + 0), 0)

    for name, lv, pv in [
        ('calAutoZhaoQiDamageAttackValue', L.eval('__f_qiDamage'), p_qiDamage),
        ('calDisabilityProbability', L.eval('__f_disability'), p_disability),
        ('calAutoZhaoQiMaxDamageAttackValue', L.eval('__f_qiMax'), p_qiMax),
        ('calAutoZhaoDodgeProbability', L.eval('__f_dodge'), p_dodge),
        ('calAutoZhaoParryProbability', L.eval('__f_parry'), p_parry),
        ('calAutoAttackNeiliCost', L.eval('__f_neiliCost'), p_neiliCost),
        ('calAutoAttackTiliCost', L.eval('__f_tiliCost'), p_tiliCost),
    ]:
        ok = abs(float(lv) - float(pv)) < 1e-6
        check('%s：Lua=%.6f Python=%.6f' % (name, float(lv), float(pv)), ok)

    # ------------------------------------------------------------
    # 战斗运行 helper（Python 驱动：每场新 role，轨迹逐帧哈希）
    L.execute(r'''
function __hash_trace(trace)
    local parts = {}
    local keys = {}
    for k in pairs(trace) do table.insert(keys, k) end
    table.sort(keys)
    for _, k in ipairs(keys) do
        table.insert(parts, k .. "=" .. tostring(trace[k]))
    end
    return #parts .. "|" .. table.concat(parts, ";")
end
''')

    def fight(seed, role, record_trace=True, mark=0):
        """执行一场战斗并返回 dict。"""
        g._pc_fight_seed = seed
        g._pc_fight_trace = record_trace
        g._pc_fight_mark = mark
        g._pc_fight_role = role
        L.execute(r'''
local HF = require("fight.headless_fight")
local role = _pc_fight_role
__h = HF:newRun(role, _pc_fight_seed)
__qi_trace = {}
__milestones = {}
local frames = HF:runUntilFinish(__h, 6000, function(f)
    if _pc_fight_trace then
        local snap = HF:snapshot(__h)
        local row = {}
        for _, v in ipairs(snap) do
            table.insert(row, string.format("%.1f", v.qi or 0))
        end
        __qi_trace[f] = table.concat(row, ",")
        if _pc_fight_mark > 0 and (f % _pc_fight_mark == 0) then
            local full = {}
            for _, v in ipairs(snap) do
                table.insert(full, string.format("%s:%.0f/%.0f", tostring(v.id), v.qi or 0, v.qiMax or 0))
            end
            table.insert(__milestones, "帧 " .. f .. " | " .. table.concat(full, ","))
        end
    end
end)
__frames = frames
__final = HF:snapshot(__h)
__result = HF:resultText(__h)
__events = __h.sink.eventCount
__hash = __hash_trace(__qi_trace)
''')
        out = {
            'frames': int(L.eval('__frames')),
            'result': str(L.eval('__result')),
            'events': int(L.eval('__events')),
            'hash': str(L.eval('__hash')),
            'milestones': [str(m) for m in (L.execute('return __milestones') or [])],
            'h': None,
        }
        return out

    # ------------------------------------------------------------
    print('\n[2] 一场完整战斗（seed=42，玩家 vs 克隆人，打印里程碑）')
    r1 = fight(42, host.create_role().role, record_trace=True, mark=400)
    print('  逻辑帧=%d 结果=%s 事件数=%d' % (r1['frames'], r1['result'], r1['events']))
    for m in r1['milestones']:
        print('    ' + m)
    check('战斗在 6000 帧内结束', 0 < r1['frames'] < 6000, str(r1['frames']))
    check('结果 ∈ {WIN,LOSE,RUNAWAY,NO_WINNER}',
          r1['result'] in ('WIN', 'LOSE', 'RUNAWAY', 'NO_WINNER'), r1['result'])
    check('战斗事件流输出 > 0（供 UI-04）', r1['events'] > 0, str(r1['events']))

    # ------------------------------------------------------------
    print('\n[3] 同存档 + 同种子 3 场：逐帧 qi 轨迹一致（可复现）')
    runs = [fight(42, host.create_role().role) for _ in range(3)]
    for i, r in enumerate(runs, 1):
        print('    第%d场：frames=%d result=%s events=%d hash=%s...' %
              (i, r['frames'], r['result'], r['events'], r['hash'][:24]))
    check('3 场帧数一致', len({r['frames'] for r in runs}) == 1, str([r['frames'] for r in runs]))
    check('3 场结果一致', len({r['result'] for r in runs}) == 1, str([r['result'] for r in runs]))
    check('3 场逐帧 qi 轨迹哈希一致', len({r['hash'] for r in runs}) == 1,
          str([r['hash'][:40] for r in runs]))

    # ------------------------------------------------------------
    print('\n[4] 不同种子 → 轨迹不同（随机性 sanity）')
    alt = fight(123, host.create_role().role)
    check('seed=123 轨迹 ≠ seed=42 轨迹', alt['hash'] != runs[0]['hash'])

    # ------------------------------------------------------------
    print('\n[5] PvE 结算写回 Role')
    role5 = host.create_role().role
    g._pc_fight_role = role5
    qi_before = float(L.eval('_pc_fight_role:getAttr("qi")'))
    g._pc_fight_seed = 7
    g._pc_fight_trace = False
    g._pc_fight_mark = 0
    L.execute(r'''
local HF = require("fight.headless_fight")
local role = _pc_fight_role
__h5 = HF:newRun(role, _pc_fight_seed)
HF:runUntilFinish(__h5, 6000)
HF:writeBack(role, __h5.player)
__qi_player = __h5.player:getAttr("qi")
''')
    qi_player = float(L.eval('__qi_player'))
    qi_after = float(L.eval('_pc_fight_role:getAttr("qi")'))
    print('    战斗前 qi=%s → 战斗后 qi=%s（玩家角色战斗末 qi=%s）' % (qi_before, qi_after, qi_player))
    check('写回后 role.qi == 玩家战斗末 qi', qi_after == qi_player,
          '%s vs %s' % (qi_after, qi_player))

    print('\nRESULT:', 'PASS' if not FAILURES else 'FAIL')
    return 0 if not FAILURES else 1


if __name__ == '__main__':
    sys.exit(main())
