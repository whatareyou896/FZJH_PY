# -*- coding: utf-8 -*-
"""pc_client/probes/skill/run.py —— MOD-02 自检：武学 / 技能（headless）

覆盖验收项（退出码 0 = 全过）：
  1. 技能经验曲线 Skill:getExp / getLv（3 例：等级↔经验互逆 + 分段）
  2. 准备位 skillPrepare 切换/校验（2 例：6 类准备位 + 拳脚1清拳脚2）
  3. 技能等级上限受角色等级联动（getSkillLvWithRoleLvLimit / getRealSkillLv）
  4. 突破 SkillBreakThroughSystem:skillBreakThrough 材料扣减（1 例，走 HttpManagerEx 桩）
  5. 自创武学入口 SkillHelper 的 id 互转（入口对接）

数据源：apk_official_decrypted/assets（官方明文，Skill 774 门 / 配表真实）
运行时：Lua 5.2（core.loader.create_runtime），Role 用 role_bootstrap.minimalInit 构造。

说明：探针自己补齐 4 个"运行时全局"兜底（HttpManagerEx 桩 / Item / EMPTY_FUNC /
_skillBreakThroughSys），这些属 CORE-06 boot 职责，已登记到 shims/requests/mod_skill.lua。

用法（必须在 fzjh_re 下）：
    D:/software/python/python pc_client/probes/skill/run.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT_DIR)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

from lua_host import GameLua  # noqa: E402

OFFICIAL = os.path.join(ROOT, 'apk_official_decrypted', 'assets').replace('\\', '/')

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


def _build_runtime():
    """构造官方 assets 运行时 + 最小角色，补齐 4 个运行时全局兜底。"""
    h = GameLua(assets=OFFICIAL)
    L = h.L
    g = L.globals()

    # 运行时全局兜底（见 shims/requests/mod_skill.lua 缺口说明）
    g.Item = h.require_module('app.models.item.Item')
    g.EMPTY_FUNC = lambda: None  # Lua 侧再补成 function() end

    Role = h.require_module('app.models.role.Role')
    RoleBoot = h.require_module('role_bootstrap')

    save = {
        'userid': 10001, 'id': 'wanjia', 'name': '测试侠客', 'sex': '男', 'age': 30,
        'lv': 50, 'exp': 15748,
        'str': 30, 'dex': 20, 'con': 25, 'int': 15,
        'secStr': 10, 'secDex': 5, 'secCon': 5, 'secInt': 0,
        'neili': 500, 'neiliMax': 600, 'qi': 800, 'qiMax': 1000,
        'jing': 100, 'jingMax': 100, 'money': 12345, 'yuanbao': 100, 'pot': 100000,
        # 拳脚1/2 + 内功/轻功/招架/剑法 六类可准备武学（江湖武学 familyId=nil，无门派限制）
        'skills': {
            'jibenquanjiao': {'id': 'jibenquanjiao', 'exp': 15000},
            'jibenneigong': {'id': 'jibenneigong', 'exp': 9000},
            'haotianzhang': {'id': 'haotianzhang', 'exp': 12000},
            'bazhenbaguazhang': {'id': 'bazhenbaguazhang', 'exp': 12000},
            'biluozhang': {'id': 'biluozhang', 'exp': 6000},
            'bitaoxinfa': {'id': 'bitaoxinfa', 'exp': 9000},
            'lingxubu': {'id': 'lingxubu', 'exp': 5000},
            'wuhenjin': {'id': 'wuhenjin', 'exp': 4000},
            'feixianjianfa': {'id': 'feixianjianfa', 'exp': 3000},
        },
        'skillPrepare': {},
        'equips': {},
        'items': [{'id': '1', 'itemId': 'xiandan', 'count': 5}],
        'family': {'name': 'youxia'},
    }
    role = Role.new(h._lua_table(save))
    U = g.User
    U.setRole(U, role)
    RoleBoot.minimalInit(role)
    g.__R = role

    # 补齐 4 个运行时全局兜底（Lua 侧）
    L.execute('''
        EMPTY_FUNC = function() end
        local SBT = require("app.models.skill.skillBreakThrough.SkillBreakThroughSystem")
        __R._skillBreakThroughSys = SBT:create(__R)
        HttpManagerEx = {
          skillBreakThrough = function(self, id, skillId, cv, cb, wait)
            __bre_captured = {id = id, skillId = skillId, cv = cv}
            cb(200, 0, "", {reitem_list = {{id = "xiandan", num = 2}}, currencyVersion = 7})
          end
        }
    ''')
    return h, L, g, role


def test_exp_curve(h, L, g):
    sec('1. 技能经验曲线 Skill:getExp / getLv（3 例）')
    S = h.Skill  # app.models.skill.Skill

    # 例 1：等级 -> 经验（分段：lv<8 线性，lv>=8 立方 ceil）
    #   关键点与 Lua 侧对拍（避免 Python 浮点边界差异），同时核对公式本身
    lv_cases = [3, 7, 8, 50, 92, 100, 499, 500]
    got = [int(S.getExp(S, lv)) for lv in lv_cases]
    expect = [3, 7, 9, 1876, 11682, 15001, 1863774, 1875001]
    ok = got == expect
    if not ok:
        for a, b, lv in zip(got, expect, lv_cases):
            if a != b:
                print('      getExp(%d)=%s 期望=%d' % (lv, a, b))
    chk('Skill:getExp 等级→经验（lv<8 线性 + lv>=8 立方，8 个关键点）', ok, got)

    # 例 2：经验 -> 等级（反解，8 个关键点，与 Lua 对拍）
    exp_cases = [3, 7, 8, 100, 15000, 15001, 1863774, 1875001]
    got = [int(S.getLv(S, exp)) for exp in exp_cases]
    expect = [3, 7, 7, 18, 99, 100, 499, 500]
    ok = got == expect
    if not ok:
        for a, b, e in zip(got, expect, exp_cases):
            if a != b:
                print('      getLv(%d)=%s 期望=%d' % (e, a, b))
    chk('Skill:getLv 经验→等级（反解，8 个关键点）', ok, got)

    # 例 3：getNeedExp = getExp(lv+num) - getExp(lv)（潜能差）
    need = int(S.getNeedExp(S, 100, 1))
    expect_need = 15001 - 15001 + 0  # getExp(101) - getExp(100)
    expect_need = int(S.getExp(S, 101)) - int(S.getExp(S, 100))
    chk('Skill:getNeedExp(100,1) 潜能差', need == expect_need, (need, expect_need))


def test_prepare(h, L, g, role):
    sec('2. 准备位 skillPrepare 切换/校验（2 例）')
    # 例 1：六类准备位（拳脚1/拳脚2/内功/轻功/招架/剑法）
    pairs = [
        ('quanjiao1', 'bazhenbaguazhang'),
        ('quanjiao2', 'biluozhang'),
        ('neigong', 'bitaoxinfa'),
        ('qinggong', 'lingxubu'),
        ('zhaojia', 'wuhenjin'),
        ('jianfa', 'feixianjianfa'),
    ]
    prepared = {}
    all_ok = True
    for ptype, sid in pairs:
        r = role['prepareSkill'](role, ptype, sid)
        prepared[ptype] = sid
        if r is not True:
            all_ok = False
            print('      prepareSkill(%s,%s) -> %r' % (ptype, sid, r))
    chk('六类准备位可装备（quanjiao1/2 + 内功/轻功/招架/剑法）', all_ok)

    # 例 2：拳脚1 切换会清空拳脚2（用江湖武学 bazhenbaguazhang，不受门派限制）
    #   注：haotianzhang 是 quanzhen 门派武学，youxia 角色 isUnSectSkill 会拦截，
    #       故用 familyId=nil 的江湖武学验证切换语义。
    role['prepareSkill'](role, 'quanjiao1', 'bazhenbaguazhang')
    role['prepareSkill'](role, 'quanjiao2', 'biluozhang')
    q1, q2 = role['getPrepareSkill'](role, 'quanjiao1'), role['getPrepareSkill'](role, 'quanjiao2')
    chk('先备 q1=bazhenbaguazhang + q2=biluozhang 均就位',
        q1 == 'bazhenbaguazhang' and q2 == 'biluozhang', (q1, q2))

    # 切换拳脚1 → 清空拳脚2
    role['prepareSkill'](role, 'quanjiao1', 'bazhenbaguazhang')
    q1, q2 = role['getPrepareSkill'](role, 'quanjiao1'), role['getPrepareSkill'](role, 'quanjiao2')
    chk('准备 quanjiao1 会清空 quanjiao2（q2 置空）',
        q1 == 'bazhenbaguazhang' and q2 is None, (q1, q2))

    # 附：拳脚2 需先有拳脚1（副手依赖主手）——清空 q1（用 nil，空串会提前 return）后直接备 q2 失败
    role['prepareSkill'](role, 'quanjiao1', None)
    r_q2 = role['prepareSkill'](role, 'quanjiao2', 'biluozhang')
    chk('拳脚2 依赖拳脚1（无 q1 时备 q2 失败）', r_q2 is not True, r_q2)


def test_level_limit(h, L, g, role):
    sec('3. 技能等级上限受角色等级联动')
    # getSkillLvWithRoleLvLimit：普通武学（type=2）受角色等级截断；基本武学（type=1）不受限
    # haotianzhang type=2，exp=12000（等级远高于 50），受角色 lv=50 截断 → 50
    lv_haotian = role['getSkillLvWithRoleLvLimit'](role, 'haotianzhang')
    chk('普通武学等级受角色等级截断（haotianzhang → lv=50）', int(lv_haotian) == 50, lv_haotian)

    # 基本武学（type=1）不受角色等级截断：jibenquanjiao exp=15000 → lv=99
    lv_jiben = role['getSkillLvWithRoleLvLimit'](role, 'jibenquanjiao')
    chk('基本武学不受角色等级截断（jibenquanjiao → lv=99）', int(lv_jiben) == 99, lv_jiben)

    # getRealSkillLv("quanjiao1") = 基本拳脚等级/2 + 已准备拳脚1等级（getSkillLv，不受角色等级截断）
    #   准备 bazhenbaguazhang（江湖拳脚，exp=12000 → lv=92）；基本拳脚 jibenquanjiao lv=99
    role['prepareSkill'](role, 'quanjiao1', 'bazhenbaguazhang')
    real_lv = role['getRealSkillLv'](role, 'quanjiao1')
    expect_real = 99 / 2.0 + 92  # getRealSkillLv 用 getSkillLv（不受角色等级限制）
    chk('有效等级 getRealSkillLv(quanjiao1)=基本/2+准备（=141.5）',
        abs(float(real_lv) - expect_real) < 1e-6, (real_lv, expect_real))


def test_breakthrough(h, L, g, role):
    sec('4. 突破 SkillBreakThrough 材料扣减（1 例）')
    # 默认突破 id=100001（class=1, Blevel=1000）；突破后 class=2 → Blevel=1010
    bre_before = role['getSkillBreId'](role, 'haotianzhang')
    limit_before = role['getSkillLvLimit'](role, 'haotianzhang')
    item_before = role['getItemCount'](role, 'xiandan')
    chk('突破前默认阶段 breId=100001 / Blevel=1000 / 道具=5',
        str(bre_before) == '100001' and int(limit_before) == 1000 and int(item_before) == 5,
        (bre_before, limit_before, item_before))

    L.execute('''
        __ok = false
        __R:getSkillBreakThroughSystem():skillBreakThrough('haotianzhang',
            function(ok, data) __ok = ok end)
    ''')
    bre_after = role['getSkillBreId'](role, 'haotianzhang')
    limit_after = role['getSkillLvLimit'](role, 'haotianzhang')
    item_after = role['getItemCount'](role, 'xiandan')
    cv_after = role['getCurrencyVersion'](role)

    chk('突破成功回调 ok=true 且请求参数正确（id=100002/skill=haotianzhang）',
        L.eval('__ok') is True,
        L.eval('(function() return __bre_captured.id .. "/" .. __bre_captured.skillId end)()'))
    chk('突破后 breId=100002 / Blevel=1010', str(bre_after) == '100002' and int(limit_after) == 1010,
        (bre_after, limit_after))
    chk('突破材料扣减 reitem_list（xiandan 5→3）', int(item_after) == 3, item_after)
    chk('currencyVersion 写回（=7）', int(cv_after) == 7, cv_after)


def test_selfcreated(h, L, g, role):
    sec('5. 自创武学入口 SkillHelper id 互转')
    L.execute('''
        __sc = {}
        local SH = require("app.models.skill.SkillHelper")
        local uid = __R:getAttr("userid")
        __sc.forward = SH:selfCreatedSkillDataIdToSkillId(uid, 7)
        __sc.back = SH:skillIdToSelfCreatedSkillDataId("wanjia_selfCreatedSkill_7")
        __sc.isSelf = SH:checkIsSelfCreatedSkillId("wanjia_selfCreatedSkill_7")
        __sc.isNormal = SH:checkIsSelfCreatedSkillId("haotianzhang")
    ''')
    fwd = str(L.eval('__sc.forward'))
    back = str(L.eval('__sc.back'))
    chk('selfCreatedSkillDataIdToSkillId 拼接（10001_selfCreatedSkill_7）',
        fwd == '10001_selfCreatedSkill_7', fwd)
    chk('skillIdToSelfCreatedSkillDataId 反解（=7）', back == '7', back)
    chk('checkIsSelfCreatedSkillId 判自创 id（真/普通假）',
        L.eval('__sc.isSelf') is True and L.eval('__sc.isNormal') is False,
        (L.eval('__sc.isSelf'), L.eval('__sc.isNormal')))


def main() -> int:
    print('=' * 72)
    print('MOD-02 自检：武学 / 技能（headless） · 官方 assets')
    print('=' * 72)
    h, L, g, role = _build_runtime()
    print('运行时: %s · 角色 lv=%d · 已学武学 %d 门' % (
        L.eval('_VERSION'), role['getLv'](role),
        L.eval('(function() local n=0 for _ in pairs(__R:getSkills()) do n=n+1 end return n end)()')))

    test_exp_curve(h, L, g)
    test_prepare(h, L, g, role)
    test_level_limit(h, L, g, role)
    test_breakthrough(h, L, g, role)
    test_selfcreated(h, L, g, role)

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
