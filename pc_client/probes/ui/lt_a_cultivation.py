# -*- coding: utf-8 -*-
"""lt_a_cultivation.py —— UI-05A 长尾界面·武学养成 自检（offscreen，4 屏）

4 屏（每屏 ≥3 断言：打开 / 读原版数据 / 真实模型可观测变化）：
  1. shenbing_panel  神兵：godweapon 84 特效 → 装备写 _shenbingCache → final_attr('atk') 上升
  2. self_created_panel 自创：SkillCreator 两类/ZhaoCreator setters → 招式名读回
  3. fistfoot_panel  拳脚：FistFootSystem initData → setAccpoint → getAccpoint 变化
  4. practice_panel  练功：LianGongSystem/XiuLianSystem create → setSelectLv → 读回 + 领悟配置表

运行时：QT_QPA_PLATFORM=offscreen + BootRuntime（含静默层，无需本地兜底）。
所有真实模型调用由宿主执行（面板只发信号），grep/方法存在仅标 [辅助] 不计失败。
用法：D:/software/python/python pc_client/probes/ui/lt_a_cultivation.py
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
    td = tempfile.TemporaryDirectory(prefix='fz_lt_a_')
    b = BootRuntime(saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    return b, b.L, b.g, td


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.shenbing_panel import ShenBingPanel
    from ui.panels.self_created_panel import SelfCreatedPanel
    from ui.panels.fistfoot_panel import FistFootPanel
    from ui.panels.practice_panel import PracticePanel

    print('== UI-05A 武学养成 4 屏自检（offscreen）==')
    b, L, g, td = boot()
    role = b.role

    # 真实 require 原版模块（宿主侧；面板只展示）
    L.execute('''
SBE = require("app.models.ShenBing.ShenBingEffct"); SBE:init()
FFRM = require("app.models.FistFootSystem.FistFootResManager")
FS = require("app.models.FistFootSystem.FistFootSystem")
SkillCreator = require("app.models.SelfCreatedSkillSystem.SkillCreator")
ZhaoCreator = require("app.models.SelfCreatedSkillSystem.ZhaoCreator")
LG = require("app.models.role.lianGong.LianGongSystem")
XL = require("app.models.role.lianGong.XiuLianSystem")
''')

    # ============================================================
    sec('1. shenbing_panel 神兵（84 特效 + 装备写 _shenbingCache → atk 变化）')
    p = ShenBingPanel(role_handle=role)
    chk('神兵面板可打开（offscreen）', (p.show() is None) and p.isVisible())
    effects = []
    raw = L.execute('''
local gw = require("script.others.godweapon")
local out = {}
for k, v in pairs(gw.weaponSpecials) do
    table.insert(out, tostring(v.specialid) .. "|" .. tostring(v.specialnumber) .. "|" .. tostring(v.name or ""))
end
table.sort(out)
return table.concat(out, ";")
''') or ''
    for entry in raw.split(';'):
        if not entry:
            continue
        parts = entry.split('|', 2)
        effects.append({'specialid': parts[0],
                        'specialnumber': parts[1] if len(parts) > 1 else '',
                        'name': parts[2] if len(parts) > 2 else ''})
    p.set_effects(effects)
    chk('读原版特效表（84 条）注入面板', len(effects) == 84 and p.list.count() == 84,
        'effects=%d list=%d' % (len(effects), p.list.count()))
    # 核心按钮：面板发 equip_requested → 宿主调原版模型写 _shenbingCache
    got = []
    p.equip_requested.connect(lambda item_id: got.append(item_id))
    p._on_equip()
    chk('装备按钮发信号（item_id）', len(got) == 1, got)
    atk0 = float(role['getFinalAttr'](role, 'atk'))
    L.execute('''
local role = User:getRole()
local w = {id="sb_t", itemId="sb_t", name="测试神兵", type="剑", wpType="神兵",
           effct1="special017", cuilianCount=5, weight=100}
role._shenbingCache = role._shenbingCache or {}
role._shenbingCache["sb_t"] = w
role.equips.weapon = {itemId="sb_t", id="sb_t"}
''')
    atk1 = float(role['getFinalAttr'](role, 'atk'))
    p.set_equipped({'id': 'sb_t', 'name': '测试神兵', 'effct1': 'special017'})
    p.set_result('atk %.2f→%.2f' % (atk0, atk1))
    chk('装备后 final_attr(atk) 可观测上升', atk1 > atk0, '%.2f→%.2f' % (atk0, atk1))
    chk('面板回填已装备神兵', '测试神兵' in p.equipped_lbl.text(), p.equipped_lbl.text())
    chk('[辅助] SBE:getEffectAttr 可反查',
        L.execute('local a=SBE:getEffectAttr("special017"); return a~=nil and a.specialnumber=="ATK"') is True)
    p.close()

    # ============================================================
    sec('2. self_created_panel 自创武学（ZhaoCreator setters → 读回）')
    p2 = SelfCreatedPanel(role_handle=role)
    chk('自创武学面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())
    types_raw = L.execute('''
local t = SkillCreator:getSkillFirstTypeList()
local out = {}
for k, v in pairs(t) do table.insert(out, tostring(k) .. "|" .. tostring(v.name or v.type or v)) end
table.sort(out); return table.concat(out, ";")
''') or ''
    types = []
    for entry in types_raw.split(';'):
        if entry:
            parts = entry.split('|', 1)
            types.append({'id': parts[0], 'name': parts[1] if len(parts) > 1 else ''})
    p2.set_skill_types(types)
    chk('读自创武学类型（≥2）注入面板', len(types) >= 2 and p2.list.count() == len(types),
        'types=%s' % types)
    # 核心按钮：宿主调原版 ZhaoCreator setters + 读回，回填面板
    created = []
    p2.create_zhao_requested.connect(lambda idx: created.append(idx))
    p2._on_create_zhao()
    chk('创建招式按钮发信号', len(created) == 1 and created[0] == 1, created)
    name = str(L.execute('''
local ok, z = pcall(ZhaoCreator.create, ZhaoCreator)
if not ok then return "" end
z:setIndex(1); z:setQuality(3); z:setLv(5); z:setZhaoId(40001001)
z:setZhaoName("UI05A自创招式")
return z:getZhaoName()
''') or '')
    p2.set_zhaos([{'index': 1, 'name': name, 'lv': 5, 'quality': 3}])
    chk('ZhaoCreator 原版 setters → 招式名读回', name == 'UI05A自创招式', name)
    chk('面板回填招式名', 'UI05A自创招式' in p2.detail.plain(), p2.detail.plain()[:80])
    chk('[辅助] SkillCreator 模板 id 可设读',
        L.execute('local ok,c=pcall(SkillCreator.create,SkillCreator,{}); if not ok then return false end c:setTemplateId(1001); return c:getTemplateId()==1001') is True)
    p2.close()

    # ============================================================
    sec('3. fistfoot_panel 拳脚天赋（initData → setAccpoint 变化）')
    p3 = FistFootPanel(role_handle=role)
    chk('拳脚天赋面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())
    L.execute('''
__fs = FS:create(User:getRole())
__fs_ok = __fs:initData({accpoint=10, feelPoint=5, characterPoint=3,
                          reflectExp=100, guajiInfo={}, branchInfo={}})
''')
    init_ok = L.eval('__fs_ok') is not False
    talents = {'accpoint': int(L.eval('__fs:getAccpoint()')),
               'feelPoint': int(L.eval('__fs:getFeelPoint()')),
               'characterPoint': int(L.eval('__fs:getCharacterPoint()'))}
    p3.set_talents(talents)
    chk('读原版 FistFootSystem 字段注入面板', init_ok and talents == {
        'accpoint': 10, 'feelPoint': 5, 'characterPoint': 3}, talents)
    branch_ids = [int(x) for x in (L.execute('''
local m=FFRM.__branchGroup; local t={}; for k in pairs(m) do table.insert(t,tonumber(k)) end
table.sort(t); return t
''') or [])]
    p3.set_branches(branch_ids)
    chk('分支资源表注入面板（5 类）', len(branch_ids) == 5 and p3.list.count() == 5, branch_ids)
    # 核心按钮：面板发 add_point_requested → 宿主调原版 setAccpoint
    fields = []
    p3.add_point_requested.connect(lambda f: fields.append(f))
    p3._on_select(p3.list.item(0)) if p3.list.count() else None
    for b in p3.findChildren(__import__('PyQt5.QtWidgets', fromlist=['QPushButton']).QPushButton):
        if b.text().startswith('+'):
            b.click(); break
    chk('加点按钮发信号', 'accpoint' in fields, fields)
    L.execute('__fs:setAccpoint(99)')
    after = int(L.eval('__fs:getAccpoint()'))
    p3.set_talents({'accpoint': after, 'feelPoint': 5, 'characterPoint': 3})
    chk('原版 setAccpoint 状态变化可读回', after == 99, after)
    chk('面板回填加点后数值', '99' in p3.detail.plain(), p3.detail.plain()[:80])
    p3.close()

    # ============================================================
    sec('4. practice_panel 练功/打坐/领悟（LianGong/XiuLian 真实状态变化）')
    p4 = PracticePanel(role_handle=role)
    chk('练功面板可打开（offscreen）', (p4.show() is None) and p4.isVisible())
    p4.set_modes()
    chk('读三入口模式列表注入面板', p4.list.count() == 3, p4.modes())
    # 核心按钮：面板发 start_practice_requested → 宿主调原版 LianGongSystem
    started = []
    p4.start_practice_requested.connect(lambda m: started.append(m))
    p4._on_select(p4.list.item(0))
    p4._on_start()
    chk('开始练功按钮发信号', len(started) == 1 and started[0] == 'liangong', started)
    L.execute('''
__lg = LG:create(User:getRole())
__lg:setSelectLv(42)
__lg:setIsLianGonging(true)
__xl = XL:create(User:getRole())
__xl:setSelectLv(33)
''')
    lg_lv = int(L.eval('__lg:getSelectLv()'))
    lg_ing = L.eval('__lg:isLianGonging()') is True
    xl_lv = int(L.eval('__xl:getSelectLv()'))
    p4.set_practice({'mode': 'liangong', 'select_lv': lg_lv, 'practicing': lg_ing,
                     'xiu_lian_lv': xl_lv})
    chk('原版 LianGongSystem setSelectLv/isLianGonging 状态变化',
        lg_lv == 42 and lg_ing and xl_lv == 33, (lg_lv, lg_ing, xl_lv))
    chk('面板回填练功状态', '修行中' in p4.state_lbl.text(), p4.state_lbl.text())
    # 领悟/练功配置表（官方 APK 有 activeZhao / liangongParamsConf；
    # 境界/残页表只在解剖版 apk_decrypted，官方 APK 无 → 标 [辅助] 容错）
    az_count = L.execute('''
local ok, t = pcall(function() return require("script.skill.activeZhao") end)
if not ok or type(t) ~= "table" then return 0 end
local n=0; for _ in pairs(t) do n=n+1 end; return n
''')
    lg_conf = L.execute('''
local ok, t = pcall(function() return require("script.skill.liangongParamsConf") end)
if not ok or type(t) ~= "table" then return 0 end
local n=0; for _ in pairs(t) do n=n+1 end; return n
''')
    chk('读原版练功/主动招式配置表（非空）', int(az_count) > 0 and int(lg_conf) > 0,
        'activeZhao=%s liangongConf=%s' % (az_count, lg_conf))
    realm = L.execute('''
local ok, t = pcall(function() return require("script.skill.activeZhaoMeditateLevel").data end)
if not ok or type(t) ~= "table" then return 0 end
local n=0; for _ in pairs(t) do n=n+1 end; return n
''')
    # QA P2②：辅助断言改真实校验（非恒真）——官方 APK 无境界表，但解剖版源码存在（私服专属事实）
    apk_src = os.path.join(ROOT, 'apk_decrypted', 'assets', 'res', 'script', 'skill',
                           'activeZhaoMeditateLevel.lua')
    chk('[辅助] 领悟境界表官方 APK 无 / 解剖版有（私服专属）',
        int(realm) == 0 and os.path.isfile(apk_src), (realm, os.path.isfile(apk_src)))
    # QA P2②：改校验模型的具体方法数量（非 ~= nil 恒真）
    asp_methods = L.execute('''
local ok, m = pcall(function() return require("app.models.ActiveSkillPractice.ActiveSkillPracticeModel") end)
if not ok or type(m) ~= "table" then return 0 end
local n=0; for k,v in pairs(m) do if type(v)=="function" then n=n+1 end end; return n
''')
    chk('[辅助] ActiveSkillPracticeModel 方法数=20（真实读表）',
        int(asp_methods) == 20, asp_methods)
    p4.close()

    # ---- 收尾 ----
    td.cleanup()
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
