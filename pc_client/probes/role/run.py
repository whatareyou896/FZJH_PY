# -*- coding: utf-8 -*-
"""MOD-01 自检：角色 / 装备 / 背包 / 物品（headless）

用法（必须在 fzjh_re 下）：
    D:/software/python/python pc_client/probes/role/run.py

验收：
  * 默认档穿一把剑后 final_attr('atk') 与原版公式一致（Python 手算）
  * getCurrTypeByWeapon 随武器切换 jianfa <-> quanjiao
  * 物品增删 8 例断言（非折叠剑 / 可折叠大补丸 / onlyId 删除 / 背包容量）
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, CLIENT)

from role_host import RoleHost, DEFAULT_SAVE  # noqa: E402

SWORD = '2020duanwu3'       # HIC天问剑，type=剑 / canFold=0 / equipPart=weapon
FOLDABLE = 'dabuwan'        # 大补丸，type=消耗品 / canFold=1 / 上限 99/格


def check(label, ok, detail=''):
    print('%-46s %s %s' % (label, 'PASS' if ok else 'FAIL', detail if not ok else ''))
    return bool(ok)


def _prepare(host):
    """补 Loader.lua 中本探针需要的两个全局（见 shim 请求 mod_role.lua）。"""
    L = host.L
    g = L.globals()
    g.EMPTY_FUNC = lambda: None
    g.ShenBingEffct = L.execute('return require("app.models.ShenBing.ShenBingEffct")')
    L.execute('''
        Item = require("app.models.item.Item")
        Item:initOneItem("%s")
        Item:initOneItem("%s")
    ''' % (SWORD, FOLDABLE))


def _role_with_sword_skill(host):
    save = dict(DEFAULT_SAVE)
    skills = dict(DEFAULT_SAVE['skills'])
    skills['jibenjianfa'] = {'id': 'jibenjianfa', 'exp': 12000}
    save['skills'] = skills
    return host.create_role(save)


def expected_atk(role, ctype):
    """复刻原版 RoleModule_GetBaseAttr_GetAtk.getBaseAttr 的 Python 手算。"""
    exp = role.get_exp()
    eff = role.effect_str()
    neili_max = role.final_attr('neiliMax')
    jia_li = role.final_attr('jiaLi')
    lv, fac = role.skill_lv_and_factor(ctype, 'atk')
    jia_atk = 0.0
    if role.attr('neili') >= jia_li:
        plv, pfac = role.skill_lv_and_factor(ctype, 'powerAtkRate')
        jia_atk = jia_li * pfac * (1 + plv / 500.0) * (0.49 + 0.001 * eff)
    return (lv * 0.03 * fac + neili_max / 20.0 + 10 + exp ** 0.4) * (1 + 0.02 * eff) + jia_atk


def main():
    failures = []

    # ---------- A. 装备剑 + final_attr('atk') 手算 ----------
    host = RoleHost()
    _prepare(host)
    role = _role_with_sword_skill(host)
    R = role.role
    L = host.L

    before_atk = role.final_attr('atk')
    before_ok = check('默认档无武器 -> quanjiao',
                      R['getCurrTypeByWeapon'](R) == 'quanjiao')
    if not before_ok:
        failures.append('默认武器类型')

    ok, sword_item = R['addItemCount'](R, SWORD, 1)
    R['setEquipByName'](R, 'weapon', sword_item)
    after_type = R['getCurrTypeByWeapon'](R)
    after_atk = role.final_attr('atk')
    expect = expected_atk(role, 'jianfa')
    equip_part = R['getEquipByName'](R, 'weapon')
    equip_id = equip_part['itemId'] if equip_part else None

    check('穿剑 -> equips.weapon.itemId', equip_id == SWORD, str(equip_id))
    check('穿剑 -> getCurrTypeByWeapon == jianfa', after_type == 'jianfa', str(after_type))
    check('穿剑 -> atk 与原版公式一致', abs(after_atk - expect) < 1e-6,
          'lua=%.9f expect=%.9f' % (after_atk, expect))
    check('穿剑 -> atk 实际改变（非恒等桩）', abs(after_atk - before_atk) > 1e-6,
          'before=%.9f after=%.9f' % (before_atk, after_atk))

    R['setEquipByName'](R, 'weapon', None)
    unequip_ok = check('卸剑 -> 回到 quanjiao 且 atk 还原',
                       R['getCurrTypeByWeapon'](R) == 'quanjiao'
                       and abs(role.final_attr('atk') - before_atk) < 1e-6)
    if not unequip_ok:
        failures.append('卸剑还原')

    # ---------- B. 物品增删 8 例 ----------
    host2 = RoleHost()
    _prepare(host2)
    role2 = host2.create_role()
    R2 = role2.role
    host2.L.globals().__role = R2
    host2.L.execute('''
        function __item_ids(itemId)
            local out = {}
            for _, v in ipairs(__role:getItemsWithItemId(itemId)) do
                table.insert(out, v.id)
            end
            return out
        end
    ''')

    def count(item_id):
        return R2['getItemCount'](R2, item_id)

    def add(item_id, n, only_id=None):
        return R2['addItemCount'](R2, item_id, n, None, only_id)  # (itemId,count,time,onlyId)

    def ids(item_id):
        n = int(host2.L.eval('#__item_ids("%s")' % item_id))
        return [host2.L.eval('__item_ids("%s")[%d]' % (item_id, i)) for i in range(1, n + 1)]

    def record(label, ok, detail=''):
        if not check(label, ok, detail):
            failures.append(label)

    ok1, _ = add(SWORD, 1)
    record('物品#1 新增非折叠剑 x1', ok1 is True and count(SWORD) == 1)

    ok2, _ = add(SWORD, 1)
    sword_ids = ids(SWORD)
    record('物品#2 再加一把 -> 2 个不同实例',
           ok2 is True and count(SWORD) == 2 and len(set(sword_ids)) == 2,
           str(sword_ids))

    ok3, _ = add(FOLDABLE, 5)
    record('物品#3 新增可折叠 x5', ok3 is True and count(FOLDABLE) == 5)

    ok4, _ = add(FOLDABLE, 3)
    fold_ids = ids(FOLDABLE)
    stack_count = host2.L.eval('__role:getItemsWithItemId("%s")[1].count' % FOLDABLE)
    record('物品#4 再叠 x3 -> 单格 count=8',
           ok4 is True and count(FOLDABLE) == 8 and len(fold_ids) == 1 and stack_count == 8,
           'ids=%s count=%s' % (fold_ids, stack_count))

    ok5, _ = add(FOLDABLE, -3)
    record('物品#5 取走 x3 -> 余 5', ok5 is True and count(FOLDABLE) == 5)

    removed = sword_ids[0]
    ok6, _ = add(SWORD, -1, removed)
    left = ids(SWORD)
    record('物品#6 按 onlyId 删除指定剑',
           ok6 is True and count(SWORD) == 1 and removed not in left and len(left) == 1,
           'removed=%s left=%s' % (removed, left))

    ok7, _ = add(SWORD, -1)
    record('物品#7 取走最后一把 -> 0', ok7 is True and count(SWORD) == 0)

    ok8, _ = add(SWORD, 500)
    record('物品#8 超背包容量被拒', ok8 is False and count(SWORD) == 0)

    print('物品增删断言: 8 例')
    if failures:
        print('FAILURES: ' + '; '.join(failures))
        print('RESULT: FAIL')
        return 1
    print('RESULT: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
