# -*- coding: utf-8 -*-
"""pc_client/probes/meridian/run.py —— MOD-03 自检：经脉 / 神兵 / 拳脚 / 自创 / 领悟

验收（5 个子系统各 >=3 断言；神兵/经脉加成在 final_attr 中观测）：
  1. 经脉：init 8 脉穴道表 / 等级曲线 / 冲穴状态机 / 印记进 final_attr('atk')
  2. 神兵：特效直算（ATK 公式对拍）/ 空效 0 / final_attr 加成通过印记链验证
  3. 拳脚：initData 天赋字段 / 资源表合法 id / 天赋页技巧与特性
  4. 自创：两类武学 / 招式表生成（ZhaoCreator setters+序列化）/ 模板 id
  5. 领悟：境界表 9 级 / 残页表 657 种 / 服务端 6 接口契约（只读源码核对）

运行时：Lua 5.2 + role_host.RoleHost（apk_decrypted 原版）。
公共 shim 缺口（Audio/PopText/Record/DataBase 等）在探针内本地兜底，
已登记 shims/requests/mod_meridian.lua，不阻塞验收。

用法：D:/software/python/python pc_client/probes/meridian/run.py
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT)
sys.path.insert(0, CLIENT)

from role_host import RoleHost, DEFAULT_SAVE  # noqa: E402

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


def build():
    h = RoleHost()
    L = h.L
    g = L.globals()

    # ---- 公共缺口兜底（Loader 职责；见 shims/requests/mod_meridian.lua） ----
    g.PopText = lambda *a: None
    g.Audio = L.execute('return {stopAllEffects=function() end, playEffect=function() end}')
    g.DataBase = L.execute('return {getLuaTable=function() return nil end, setLuaTable=function() end}')
    g.HttpManagerEx = L.execute('return {addRecordCount=function() end}')
    g.XingZhenEffects = L.execute('return {removeZouxueEffectByKey=function() end}')
    g.EMPTY_FUNC = lambda: None
    g.Item = L.execute('return require("app.models.item.Item")')

    # 原版模块（真实 require）
    L.execute('''
Meridian = require("app.models.Meridian.Meridian")
Meridian:init()
SBE = require("app.models.ShenBing.ShenBingEffct"); SBE:init()
FFRM = require("app.models.FistFootSystem.FistFootResManager")
FS = require("app.models.FistFootSystem.FistFootSystem")
SkillCreator = require("app.models.SelfCreatedSkillSystem.SkillCreator")
ZhaoCreator = require("app.models.SelfCreatedSkillSystem.ZhaoCreator")
''')
    return h, L, g


def main():
    h, L, g = build()
    print('== MOD-03 经脉/神兵/拳脚/自创/领悟 自检 ==')

    # ============================================================
    sec('1. 经脉（Meridian）')
    meridian_count = int(L.eval('#Meridian.MeridianAcupoint'))
    chk('init() 建 8 条经脉', meridian_count == 8, meridian_count)
    chk('穴道表非空（第1条经脉含穴道）',
        int(L.eval('#Meridian.MeridianAcupoint[1].acupointList')) > 0)
    lv_curve = [L.eval('Meridian:getMeridianLv(%d)' % e) for e in (0, 100, 10000, 999999)]
    chk('等级曲线 getMeridianLv 单调递增', lv_curve == sorted(lv_curve) and lv_curve[-1] > lv_curve[0], lv_curve)
    chk('穴道编号可查', L.execute('local a=Meridian:getAcupoint(1,1); return a and a.id==1') is True)

    # 冲穴：对第 1 穴道强制走一次 acupointBreak（state 1→2），状态推进
    role = h.create_role()
    before = L.eval('User:getRole():getAttr("meridian").acupointState')
    chk('初始 acupointState=1', int(before) == 1, before)
    # 用\"冲穴成功\"时限旗标固定事件=1（原版 getRandomEventState 语义）
    L.execute('''
User:getRole():setTimeLimitFlag("冲穴成功", 2, 9999)
__break_ok = pcall(Meridian.acupointBreak, Meridian, 1, 1, function() end)
__mstate = User:getRole():getAttr("meridian").acupointState
''')
    bok = L.eval('__break_ok')
    after = int(L.eval('__mstate'))
    chk('acupointBreak 冲穴成功 state 1→2', bool(bok) and after == 2, (bok, after))

    # 经脉印记进 atk 链（getBuffAttr via \"经脉印记攻击力提升\"+dukangyin）
    role2 = h.create_role()
    atk_base = role2.final_attr('atk')
    buff_val = float(L.eval('Meridian:getMeridianBuffValue("dukangyin")'))
    L.execute('User:getRole():setTimeLimitFlag("经脉印记攻击力提升", 1, 9999)')
    atk_buffed = role2.final_attr('atk')
    expected = atk_base + __import__('math').ceil(atk_base * buff_val)
    chk('经脉印记加成进 final_attr(atk)', abs(atk_buffed - expected) < 1e-6,
        'base=%.4f buff=%.4f got=%.4f expect=%.4f' % (atk_base, buff_val, atk_buffed, expected))

    chk('getMeridianAttrValue 可读经脉属性',
        int(L.execute('local m=User:getRole():getAttr("meridian"); m.attrTotal.atk=7; return User:getRole():getMeridianAttrValue("atk")')) == 7)

    # ============================================================
    sec('2. 神兵（ShenBingEffct + RoleModule atk 钩子）')
    chk('SHENBINGSYS 开关为 true', L.eval('SHENBINGSYS') is True)
    specials = int(L.execute('local gw=require("script.others.godweapon"); local n=0; for _ in pairs(gw.weaponSpecials) do n=n+1 end; return n'))
    chk('特效配置表非空（%d 条）' % specials, specials > 0)
    effect_id = str(L.execute('''
local gw=require("script.others.godweapon")
for k,v in pairs(gw.weaponSpecials) do
    if v.specialnumber=="ATK" then return tostring(v.specialid) end
end
return ""
'''))
    chk('找到 ATK 类特效 id', effect_id.startswith('special'), effect_id)
    # 直算：special017 = floor(currStr*9+7*CN+100)；用真实 role 传参
    role3 = h.create_role()
    g._sb_weapon = L.execute('return {effct1="special017", cuilianCount=5, weight=100}')
    extra = L.eval('SBE:getWeaponExtraAtk(_sb_weapon, User:getRole())')
    curr_str = role3.final_attr('currStr')
    expect_extra = float(__import__('math').floor(curr_str * 9 + 7 * 5 + 100))
    chk('ATK 特效直算对拍（floor(currStr*9+7*CN+100)）',
        abs(float(extra) - expect_extra) < 1e-6, 'lua=%s py=%.1f' % (extra, expect_extra))
    chk('空效武器加成=0', L.eval('SBE:getWeaponExtraAtk({effct1=""}, User:getRole())') == 0)
    # 走 RoleModule_GetBaseAttr_GetAtk 的 getBuffAttr 钩子（神兵 addAtk）
    L.execute('''
local w={id="sb_t", itemId="sb_t", name="测试神兵", type="剑", wpType="神兵",
         effct1="special017", cuilianCount=5, weight=100}
Item.__items = Item.__items or {}
Item.__items["sb_t"] = w
''')
    chk('ATK 特效 id 可被 getEffectAttr 反查', L.execute('local a=SBE:getEffectAttr("%s"); return a ~= nil and a.specialnumber=="ATK"' % effect_id) is True)
    # 神兵本体经 _shenbingCache → RoleModule getBuffAttr(addAtk) → final_attr('atk')
    # 原版语义：神兵本体在 shenBingItems，getOneItemByKey 优先读 _shenbingCache。
    g.ShenBingEffct = L.execute('return require("app.models.ShenBing.ShenBingEffct")')
    role_s = h.create_role()
    atk_s0 = role_s.final_attr('atk')
    L.execute('''
local role = User:getRole()
local w = {id="sb_t", itemId="sb_t", name="测试神兵", type="剑", wpType="神兵",
           effct1="special017", cuilianCount=5, weight=100}
role._shenbingCache = role._shenbingCache or {}
role._shenbingCache["sb_t"] = w
role.equips.weapon = {itemId="sb_t", id="sb_t"}
''')
    atk_s1 = role_s.final_attr('atk')
    chk('神兵加成进 final_attr(atk)（shenBingItems 本体路径）',
        atk_s1 > atk_s0, 'base=%.4f after=%.4f' % (atk_s0, atk_s1))

    # ============================================================
    sec('3. 拳脚（FistFootSystem + 天赋页）')
    role4 = h.create_role()
    L.execute('''
__ok_fs, __fs = pcall(FS.create, FS, User:getRole())
__fs_data = {accpoint=10, feelPoint=5, characterPoint=3, reflectExp=100,
             guajiInfo={}, branchInfo={}}
__ok_init, __e_init = pcall(FS.initData, __fs, __fs_data)
''')
    chk('FistFootSystem:create 成功', L.eval('__ok_fs') is True)
    chk('initData 装入天赋字段', L.eval('__ok_init') is True and
        int(L.eval('__fs:getAccpoint()')) == 10 and
        int(L.eval('__fs:getFeelPoint()')) == 5 and
        int(L.eval('__fs:getCharacterPoint()')) == 3, L.eval('__e_init'))
    chk('空 guajiInfo 表示未在修行', L.eval('__fs:isGuaJi()') is not True)
    branch_ids = [int(x) for x in L.execute('''
local m=FFRM.__branchGroup; local t={}; for k in pairs(m) do table.insert(t,tonumber(k)) end
table.sort(t); return t
''') or []]
    chk('分支资源表 5 类合法 id', len(branch_ids) == 5, branch_ids)
    chk('getBranchMap(10010) 非空', int(L.eval('table.length(FFRM:getBranchMap(10010))')) > 0)
    chk('天赋技巧资源可查', L.execute('local ok,d=pcall(FFRM.getTechniqueData,FFRM,10001,1); return ok and d~=nil') is True)
    chk('角色特性资源可查', L.eval('FFRM:getCharacterData(131023, 1) ~= nil') is True)

    # ============================================================
    sec('4. 自创武学（SkillCreator / ZhaoCreator）')
    first_types = L.execute('local t=SkillCreator:getSkillFirstTypeList(); local out={}; for k,v in pairs(t) do out[tonumber(k)]=tostring(v.name or v.type or v) end; return out')
    chk('两类自创武学（拳脚/兵器）', first_types is not None and len(first_types) >= 2, first_types)
    chk('ZhaoCreator:create 成功', L.execute('local ok,z=pcall(ZhaoCreator.create, ZhaoCreator); return ok and type(z)=="table"') is True)
    L.execute('''
__ok_z, __z = pcall(ZhaoCreator.create, ZhaoCreator)
__ok_set, __e_set = pcall(function()
    __z:setIndex(1); __z:setQuality(3); __z:setLv(5); __z:setZhaoId(40001001)
    __z:setZhaoName("测试自创招式")
end)
''')
    chk('招式表 setter 链可用', L.eval('__ok_set') is True and
        int(L.eval('__z:getIndex()')) == 1 and
        str(L.eval('__z:getZhaoName()')) == '测试自创招式', L.eval('__e_set'))
    chk('SkillCreator 模板 id 可设/可读', L.execute('''
local ok,c=pcall(SkillCreator.create, SkillCreator, {});
if not ok then return false end
c:setTemplateId(1001); return c:getTemplateId()==1001
''') is True)
    chk('自创招式序列化入口存在', L.eval('type(ZhaoCreator.deserializable)=="function" and type(ZhaoCreator.initialize)=="function"') is True)

    # ============================================================
    sec('5. 领悟（ActiveZhaoMeditate 配置表 + 私服契约）')
    L.execute('''
__lvl = require("script.skill.activeZhaoMeditateLevel").data
__canye = require("script.skill.activeZhaoMeditateCanye").data
__iconst = require("script.skill.activeZhaoMeditateConst").data
''')
    chk('境界表 1..9 存在', all(int(L.eval('__lvl[%d].id' % i)) == i for i in range(1, 10)))
    canye_n = int(L.execute('local n=0; for _ in pairs(__canye) do n=n+1 end; return n'))
    chk('残页表非空（%d 种）' % canye_n, canye_n > 100)
    chk('残页含 toEnergyBase/toProficiencyBase/costTimeBase',
        L.execute('local v=__canye.ailaoshanjianyicanye; return v~=nil and v.toEnergyBase~=nil and v.toProficiencyBase~=nil and v.costTimeBase~=nil') is True)
    chk('领悟常量表可读（powerToProficiencyBase）',
        L.eval('__iconst.powerToProficiencyBase ~= nil') is True)
    # 私服契约：只读源码核对 6 个端点 + 客户端方法名映射
    insight_src = open(os.path.join(ROOT, 'jhserver', 'fz_api', 'insight.py'), encoding='utf-8').read()
    endpoints = ['get_insight_data', 'start_insight', 'cancel_insight',
                 'complete_insight', 'execute_fuse', 'advance_insight_realm']
    missing = [e for e in endpoints if "'%s'" % e not in insight_src]
    chk('私服 6 个领悟端点契约齐备', not missing, missing)
    chk('客户端方法映射齐全（start/cancel/complete/fuse/advance）',
        all(m in insight_src for m in ['startActiveZhaoMeditate', 'cancelActiveZhaoMeditate',
                                       'completeActiveZhaoMeditate', 'executeFuseActiveZhaoCanYe',
                                       'advanceActiveZhaoMeditateLevel']))
    # 官方 APK 无 ActiveZhaoMeditateSystem（私服 client_fz 专属）→ 契约层验证
    client_fz = os.path.join(ROOT, 'jhserver', 'client_fz', 'src', 'app', 'models', 'skill',
                             'ActiveZhaoMeditate', 'ActiveZhaoMeditateSystem.lua')
    chk('私服客户端领悟系统源码存在（只读核对）', os.path.isfile(client_fz), client_fz)

    # ============================================================
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
