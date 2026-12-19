# -*- coding: utf-8 -*-
"""pc_client/lua_host.py —— 第一步骨架：用 lupa 内嵌 Lua 5.1 跑原版属性/技能计算。

设计：
  - 运行时装配交给 core/loader.py（create_runtime：Lua 5.1 + 7 个 shim + package.path）
  - Python 侧提供干净的 API：calc(name, **params)、skill_exp/lv
  - 加载原版 RoleFormula / Skill 两个纯逻辑模块；Skill 挂回全局（属性链直接引用 Skill）

用法：
  D:/software/python/python pc_client/lua_host.py            # 自检
  from lua_host import GameLua; g=GameLua(); g.demo()
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.loader import create_runtime  # noqa: E402


class GameLua:
    """原版 Lua 计算引擎的 Python 宿主（运行时由 core.loader 装配）。"""

    def __init__(self, assets=None, extra_path=None):
        self.L = create_runtime(assets=assets, extra_path=extra_path)
        self._dofile = self.L.globals().dofile
        # 原版计算模块（纯逻辑，不依赖引擎的部分）
        # 用 require 而非 dofile：走 package.loaded，避免同一模块被重复执行
        self.RoleFormula = self.require_module('app.models.formula.RoleFormula')
        self.Skill = self.require_module('app.models.skill.Skill')
        # 原版 Loader 把 Skill 挂全局（cc.exports.Skill = ...），属性链里有直接引用 Skill 的地方
        self.L.globals().Skill = self.Skill
        # 缓存公式名（lupa 的 _LuaTable 支持 .keys()）
        self._formula_names = set(k for k in self.RoleFormula['formulas'].keys() if isinstance(k, str))

    def require_module(self, modname):
        """通过原版 Lua 加载链 require 模块（依赖从 package.path 解析）。"""
        return self.L.globals().require(modname)

    def _load(self, rel):
        return self._dofile(os.path.join(self.L.globals().PC_ASSETS, rel).replace('\\', '/'))

    def _lua_value(self, v):
        if isinstance(v, dict):
            t = self.L.table()
            for k, val in v.items():
                t[k] = self._lua_value(val)
            return t
        if isinstance(v, (list, tuple)):
            t = self.L.table()
            for i, val in enumerate(v, 1):
                t[i] = self._lua_value(val)
            return t
        return v

    def _lua_table(self, d):
        """Python dict -> Lua table（递归，支持 list）。"""
        if isinstance(d, dict):
            t = self.L.table()
            for k, v in d.items():
                t[k] = self._lua_value(v)
            return t
        if isinstance(d, (list, tuple)):
            t = self.L.table()
            for i, v in enumerate(d, 1):
                t[i] = self._lua_value(v)
            return t
        return d

    # ---------- 公式计算 ----------
    def formula_names(self):
        return sorted(self._formula_names)

    def calc(self, name, **params):
        """调用原版 RoleFormula 公式。例：g.calc('lv', exp=100000)"""
        if name not in self._formula_names:
            raise KeyError('未知公式: %s（可用: %s）' % (name, ', '.join(self.formula_names())))
        fn = self.RoleFormula['formulas'][name]
        return fn(self._lua_table(params))

    def try_calc(self, name, **params):
        """容错版：返回 (ok, value_or_error)。"""
        try:
            return True, self.calc(name, **params)
        except Exception as e:
            return False, str(e)[:300]

    # ---------- 技能经验/等级 ----------
    def skill_exp(self, lv):
        """Skill:getExp(lv) —— 等级转经验（潜能）。"""
        return self.Skill.getExp(self.Skill, lv)

    def skill_lv(self, exp):
        """Skill:getLv(exp) —— 经验转等级。"""
        return self.Skill.getLv(self.Skill, exp)

    # ---------- 自检 ----------
    def demo(self):
        print('=== 原版 Lua 计算引擎自检（Lua 5.1 via lupa）===')
        print('可用公式 (%d): %s' % (len(self._formula_names), ', '.join(self.formula_names())))
        print()
        print('--- 技能经验曲线 Skill:getExp ---')
        for lv in [7, 8, 50, 100, 500, 1000]:
            print('  lv=%-5d -> exp=%s' % (lv, self.skill_exp(lv)))
        print()
        print('--- 经验反解 Skill:getLv ---')
        for exp in [7, 8, 100000, 15001, 1875001]:
            print('  exp=%-9s -> lv=%s' % (exp, self.skill_lv(exp)))
        print()
        print('--- 角色公式 RoleFormula ---')
        cases = [
            ('lv', dict(exp=100000)),
            ('exp', dict(lv=50)),
            ('kongfu', dict(realNeigong=300, realQinggong=200, realWugong=400, realZhaojia=100, lv=50)),
            ('qiMax', dict(age=30, neiliMax=500, factor=50, neiLiLimit=600, effectCon=20, con=30)),
            ('jiaLiMax', dict(neigongLv=100, prepareNeigongLv=80)),
            ('neiLiLimit', dict(neigongLv=100, effectCon=20, effectStr=20, effectDex=20)),
        ]
        for name, params in cases:
            ok, val = self.try_calc(name, **params)
            print('  %-12s %-55s -> %s' % (name, params, ('OK ' + str(val)) if ok else ('ERR ' + str(val)[:60])))


if __name__ == '__main__':
    g = GameLua()
    g.demo()
