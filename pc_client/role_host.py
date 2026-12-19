# -*- coding: utf-8 -*-
"""pc_client/role_host.py —— 第二步：最小角色存档 → 还原 Role 对象 → 完整属性链

原理：
  - `lua_host.GameLua` 已提供 Lua 5.1 运行时 + shim 层 + 原版 RoleFormula/Skill。
  - 本模块用「真实 `require`」加载原版 `app.models.role.Role`（4300+ Lua 文件里的
    类定义，含所有混入的 Role_* 方法），按最小存档构造实例，执行裁剪版 init
    （见 `role_bootstrap.lua`：跳过与属性计算无关的挂机/UI 系统），然后直接调用
    原版 `role:getFinalAttr(name)` / `role:getBaseAttr(name)` / `role:setAttr(...)`。

最小存档只需给出角色数据字段（与客户端存档同名），其余走 Role 类默认值：
  userid, name, sex, age, lv, exp, str/dex/con/int, sec*,
  neili*, qi*, jing*, skills, skillPrepare, equips, items, family ...

用法：
  from role_host import RoleHost
  h = RoleHost()
  role = h.create_role()                 # 默认最小存档
  print(role.final_attr("atk"))          # 走完整属性链
  print(role.final_attrs(["atk", "def", "dodge", "parry"]))
  h.demo()                               # 自检 + 手算校验
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua_host import GameLua  # noqa: E402

# ---------------------------------------------------------------------------
# 默认最小存档（纯数据）
#   - lv/exp 一致：exp = floor(0.1 * (lv+4)^3 + 1) 之上（Role_Attr:getLv 由 exp 反解）
#   - 准备拳脚武功 haotianzhang（玉京掌，atk=85 / powerAtkRate=12）
#   - 无装备（getCurrTypeByWeapon → 拳脚 → quanjiao1）
#   - neili >= jiaLi（满足加力攻击的判定）
# ---------------------------------------------------------------------------
DEFAULT_SAVE = {
    'userid': 10001,
    'id': 'wanjia',
    'name': '测试侠客',
    'sex': '男',
    'age': 30,
    'lv': 50,
    'exp': 15748,                # 50 级阈值 = 0.1*(50+4)^3+1 = 15747.4 → 取 15748，getLv()==50
    'str': 30, 'dex': 20, 'con': 25, 'int': 15,
    'secStr': 10, 'secDex': 5, 'secCon': 5, 'secInt': 0,
    'neili': 500, 'neiliMax': 600,
    'qi': 800, 'qiMax': 1000,
    'jing': 100, 'jingMax': 100,
    'money': 12345, 'yuanbao': 100,
    # 技能：id -> {id, exp}
    'skills': {
        'jibenquanjiao': {'id': 'jibenquanjiao', 'exp': 15000},
        'jibenzhaojia': {'id': 'jibenzhaojia', 'exp': 8000},
        'jibenqinggong': {'id': 'jibenqinggong', 'exp': 6000},
        'jibenneigong': {'id': 'jibenneigong', 'exp': 9000},
        'haotianzhang': {'id': 'haotianzhang', 'exp': 12000},
    },
    # 准备技能：类型 -> skillId
    'skillPrepare': {
        'quanjiao1': 'haotianzhang',
    },
    'equips': {},
    'items': {},
    'family': {'name': 'youxia'},
}


def make_save(**overrides):
    """基于默认最小存档做一层浅覆盖。"""
    save = dict(DEFAULT_SAVE)
    save.update(overrides)
    return save


class RoleHandle:
    """Python 侧的 Role 对象代理（方法调用保持 Lua 冒号语义）。"""

    def __init__(self, host, role):
        self.host = host
        self.role = role
        self.L = host.L

    def _use(self):
        """原版多处按 User:getRole() 判定“是否当前玩家”（如技能等级上限），
        每次访问前把 User 指针切回本角色，保证多角色场景下结果稳定。"""
        U = self.L.globals().User
        U.setRole(U, self.role)

    # ---- 属性访问（走真实 Role_* 方法） ----
    def raw(self, name):
        """存档里的原始字段。"""
        return self.role[name]

    def attr(self, name):
        """role:getAttr(name) —— 原始字段值。"""
        self._use()
        return self.role['getAttr'](self.role, name)

    def base_attr(self, name):
        """role:getBaseAttr(name) —— 基础属性（不含加成）。"""
        self._use()
        return self.role['getBaseAttr'](self.role, name)

    def final_attr(self, name):
        """role:getFinalAttr(name) —— 最终属性（基础 + 增益）。"""
        self._use()
        return self.role['getFinalAttr'](self.role, name)

    def final_attrs(self, names):
        return {n: self.final_attr(n) for n in names}

    def set_attr(self, name, value):
        """role:setAttr(name, value) —— 改存档字段（会触发联动检查）。"""
        self._use()
        return self.role['setAttr'](self.role, name, value)

    def add_attr(self, name, value):
        """role:addAttr(name, value)。"""
        self._use()
        return self.role['addAttr'](self.role, name, value)

    # ---- 角色派生值 ----
    def get_lv(self):
        self._use()
        return self.role['getLv'](self.role)

    def get_exp(self):
        self._use()
        return self.role['getExp'](self.role)

    def effect_str(self):
        self._use()
        return self.role['getEffectStr'](self.role)

    def effect_dex(self):
        self._use()
        return self.role['getEffectDex'](self.role)

    def skill_lv_and_factor(self, s_type, f_name):
        self._use()
        lv, factor = self.role['getSkillLvAndFactor'](self.role, s_type, f_name)
        return lv, factor

    def skill_lv(self, skill_id):
        self._use()
        return self.role['getSkillLv'](self.role, skill_id)

    # ---- 常用汇总 ----
    def summary(self):
        attrs = ['atk', 'def', 'dodge', 'parry', 'qiMax', 'neiliMax',
                 'effectStr', 'effectDex', 'effectCon', 'effectInt', 'jiaLi']
        out = {}
        for a in attrs:
            try:
                out[a] = self.final_attr(a)
            except Exception as e:  # 缺失属性不阻断
                out[a] = 'ERR: %s' % str(e)[:80]
        return out


class RoleHost(GameLua):
    """在 GameLua（公式/Skill）之上，加载 Role 类并提供角色构造。"""

    def __init__(self):
        super().__init__()
        # 真实 require：Role.lua（内含 Role_Item/Role_Skill/Role_Attr/... 的混入）
        self.Role = self.require_module('app.models.role.Role')
        # 裁剪版 init（只做属性计算相关的前半段）
        self.RoleBoot = self.require_module('role_bootstrap')

    def create_role(self, save=None, **overrides):
        """用最小存档构造并初始化一个 Role 对象。"""
        data = dict(DEFAULT_SAVE)
        if save:
            data.update(save)
        if overrides:
            data.update(overrides)
        role = self.Role.new(self._lua_table(data))
        # User 单例：与原版 User:loadRole 顺序一致 —— 先挂 _role 再 init
        # （updateRoleBuff 里的经脉等回调会在 init 期间就调 getFinalAttr，需要 User:getRole()）
        User = self.L.globals().User
        User.setRole(User, role)
        self.RoleBoot.minimalInit(role)
        return RoleHandle(self, role)

    # ---- 自检：Lua 结果 vs Python 手算 ----
    def demo(self):
        print('=' * 72)
        print('第二步：最小角色存档 → 还原 Role 对象 → 完整属性链')
        print('=' * 72)
        save = DEFAULT_SAVE
        print('存档摘要: name=%s lv=%s exp=%s age=%s 技能=%s 准备=%s 装备=%s'
              % (save['name'], save['lv'], save['exp'], save['age'],
                 list(save['skills'].keys()), save['skillPrepare'], save['equips']))
        role = self.create_role()

        print('\n--- 基础字段（getAttr）---')
        for f in ['name', 'sex', 'age', 'lv', 'exp', 'str', 'dex', 'con', 'int',
                  'secStr', 'secDex', 'secCon', 'secInt', 'neili', 'neiliMax',
                  'qi', 'qiMax', 'money']:
            print('  %-8s = %s' % (f, role.attr(f)))

        print('\n--- 派生方法 ---')
        print('  getLv()        = %s' % role.get_lv())
        print('  getExp()       = %s' % role.get_exp())
        print('  getEffectStr() = %s' % role.effect_str())
        print('  getEffectDex() = %s' % role.effect_dex())
        slv, sfac = role.skill_lv_and_factor('quanjiao1', 'atk')
        print('  getSkillLvAndFactor("quanjiao1","atk") = (%s, %s)' % (slv, sfac))
        print('  getSkillLv("jibenquanjiao") = %s' % role.skill_lv('jibenquanjiao'))
        print('  getSkillLv("haotianzhang")  = %s' % role.skill_lv('haotianzhang'))

        print('\n--- getFinalAttr（走 RoleModule 子模块链）---')
        res = role.summary()
        for k, v in res.items():
            if isinstance(v, float):
                print('  %-10s = %.6f' % (k, v))
            else:
                print('  %-10s = %s' % (k, v))

        # ---------- 手算校验 ----------
        print('\n--- 手算校验（Python 直接套原版公式）---')
        ok = 0
        total = 0

        def check(label, expect, got):
            nonlocal ok, total
            total += 1
            same = (isinstance(got, (int, float)) and abs(float(expect) - float(got)) < 1e-9)
            if same:
                ok += 1
            print('  %-36s 期望=%-20.10g Lua=%-20.10g %s'
                  % (label, float(expect), float(got), 'OK' if same else 'DIFF'))

        exp = role.get_exp()
        eff_str = role.effect_str()
        eff_dex = role.effect_dex()
        # effectStr = str + 0.5 * secStr
        check('effectStr = str + 0.5*secStr', 30 + 0.5 * 10, eff_str)
        # effectDex = dex + 0.5 * secDex
        check('effectDex = dex + 0.5*secDex', 20 + 0.5 * 5, eff_dex)

        # atk = (skillLv*0.03*factor + neiliMax/20 + 10 + exp^0.4) * (1 + 0.02*effectStr) + jiaLiAtk
        neili_max = role.final_attr('neiliMax')
        jia_li = role.final_attr('jiaLi')
        # getJiaLiAtk: jiaLi*factor2*(1+skillLv/500)*(0.49+0.001*effectStr)，neili<jiaLi 时为 0
        slv_p, fac_p = role.skill_lv_and_factor('quanjiao1', 'powerAtkRate')
        jiali_atk = 0.0
        if role.attr('neili') >= jia_li:
            jiali_atk = jia_li * fac_p * (1 + slv_p / 500.0) * (0.49 + 0.001 * eff_str)
        expect_atk = (slv * 0.03 * sfac + neili_max / 20.0 + 10 + exp ** 0.4) * (1 + 0.02 * eff_str) + jiali_atk
        check('atk（含 skillLv/factor/jiaLiAtk）', expect_atk, role.final_attr('atk'))

        # def = (5*skillLv*factor/120 + exp^0.4 + 10) * (1.35 + effectDex*0.005)
        dslv, dfac = role.skill_lv_and_factor('zhaojia', 'def')
        expect_def = (5 * dslv * dfac / 120.0 + exp ** 0.4 + 10) * (1.35 + eff_dex * 0.005)
        check('def', expect_def, role.final_attr('def'))

        # dodge = (skillLv*0.012*factor + 10 + 0.2*exp^0.5) * (1.6 + 0.01*effectDex)
        qlv, qfac = role.skill_lv_and_factor('qinggong', 'dodge')
        expect_dodge = (qlv * 0.012 * qfac + 10 + 0.2 * exp ** 0.5) * (1.6 + 0.01 * eff_dex)
        check('dodge', expect_dodge, role.final_attr('dodge'))

        # parry = (skillLv*15*factor)/200
        plv, pfac = role.skill_lv_and_factor('zhaojia', 'parry')
        expect_parry = (plv * 15 * pfac) / 200.0
        check('parry', expect_parry, role.final_attr('parry'))

        # 技能等级：Skill:getLv(exp) = floor(((exp-1)/0.015)^(1/3))
        sk_lv = role.skill_lv('jibenquanjiao')
        import math
        expect_sk_lv = math.floor(((15000 - 1) / 0.015) ** (1.0 / 3.0))
        check('Skill:getLv(15000)', expect_sk_lv, sk_lv)

        # ---------- 动态改存档字段 → 重算 ----------
        # 注意：str/dex/con/int 是先天属性，原版 Role_Attr:setAttr 对“当前玩家”直接 return，
        #       要用后天属性 secStr 来验证（effectStr = str + 0.5*secStr）。
        print('\n--- 动态改字段 setAttr("secStr", 30) ---')
        role.set_attr('secStr', 30)
        eff2 = role.effect_str()
        check('effectStr（secStr=30 → 45）', 45, eff2)
        slv2, sfac2 = role.skill_lv_and_factor('quanjiao1', 'atk')
        exp2 = role.get_exp()
        # jiaLiAtk 里的 effectStr 也变了，重算
        expect_jia2 = 0.0
        if role.attr('neili') >= jia_li:
            expect_jia2 = jia_li * fac_p * (1 + slv_p / 500.0) * (0.49 + 0.001 * eff2)
        expect_atk2 = (slv2 * 0.03 * sfac2 + neili_max / 20.0 + 10 + exp2 ** 0.4) * (1 + 0.02 * eff2) + expect_jia2
        check('atk（secStr=30 重算）', expect_atk2, role.final_attr('atk'))

        print('\n手算校验: %d/%d 通过' % (ok, total))
        return ok == total


def _selftest():
    h = RoleHost()
    ok = h.demo()
    print('\nRESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(_selftest())
