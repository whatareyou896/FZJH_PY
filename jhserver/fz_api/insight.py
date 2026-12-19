# -*- coding: utf-8 -*-
"""主动招式「领悟」（insight）—— 服务端结算。

背景（#4）：`ActiveZhaoMeditateSystem.lua`（只在私服 client_fz 里，官方 2.1.02 没有
这套系统）一共发 6 个请求，服务端此前**一个都没实现**：

| 客户端调用 | URL | 服务端旧行为 |
| :--- | :--- | :--- |
| `getActiveZhaoMeditateInfo` | `get_insight_data` | 宽容兜底 ⇒ errcode 0 + 空 data |
| `startActiveZhaoMeditate`  | `start_insight` | 同上 |
| `cancelActiveZhaoMeditate` | `cancel_insight` | 同上 |
| `completeActiveZhaoMeditate`| `complete_insight` | 同上 |
| `executeFuseActiveZhaoCanYe`| `execute_fuse` | 同上 |
| `advanceActiveZhaoMeditateLevel` | `advance_insight_realm` | 同上 |

于是「领悟」界面能点、状态不落盘、境界永远 0、尘世感悟永远 0 —— 表现为
「武学领悟效果异常」。

本模块按客户端**真表**重算（不信任上行数值）：
  * `activeZhaoMeditateLevel.lua["data"]`  —— 境界 1..9：周融汇上限 / 加成 / 升级消耗
  * `activeZhaoMeditateCanye.lua["data"]`  —— 657 种残页：`toEnergyBase/toProficiencyBase/costTimeBase`
  * `activeZhaoMeditateConst.lua["data"]`  —— `powerToProficiencyBase=10` / `powerCostTimeBase=144`
  * `activeZhao.lua`                        —— 招式 id 是否存在
  * 角色档 `skills` / `zhaoShuXiang`        —— 已学武学、残页数量
"""
from __future__ import annotations

import json
import math
import os
import time

NAME = 'insight'
TITLE = '武学领悟（主动招式）'
ENDPOINTS = [
    'get_insight_data',
    'start_insight',
    'cancel_insight',
    'complete_insight',
    'execute_fuse',
    'advance_insight_realm',
]

STATE = 'insight_state.json'

#: 默认境界（客户端 `getCurrActiveZhaoLevelClass()` 要求 1..9 存在）
DEFAULT_REALM = 1
#: 境界表最大等级（表里 9 行）
MAX_REALM = 9


# ---------------------------------------------------------------------------
# 路径 / 表
# ---------------------------------------------------------------------------
def _fz_res(*parts):
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        'client_fz', 'res', 'script')
    if not os.path.isdir(base):
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            '..', 'client_fz', 'res', 'script')
    return os.path.join(base, *parts)


_TABLES = {}


def _lua(path):
    if path in _TABLES:
        return _TABLES[path]
    val = {}
    try:
        import sys
        if os.path.dirname(os.path.dirname(os.path.abspath(__file__))) not in sys.path:
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import fz_luatable
        val = fz_luatable.load_lua_table(path) or {}
    except Exception:                          # noqa: BLE001
        val = {}
    if not isinstance(val, dict):
        val = {}
    _TABLES[path] = val
    return val


def _levels():
    d = _lua(_fz_res('skill', 'activeZhaoMeditateLevel.lua')).get('data') or {}
    return {int(k): v for k, v in d.items() if isinstance(v, dict)}


def _canye():
    return _lua(_fz_res('skill', 'activeZhaoMeditateCanye.lua')).get('data') or {}


def _const(key, default=0):
    d = _lua(_fz_res('skill', 'activeZhaoMeditateConst.lua')).get('data') or {}
    row = d.get(key) or {}
    try:
        return float(row.get('content'))
    except (TypeError, ValueError):
        return default


def _zhao_exists(zhao_id):
    t = _lua(_fz_res('skill', 'activeZhao.lua'))
    for key in ('ActiveZhao', 'data', 'Sheet1'):
        d = t.get(key)
        if isinstance(d, dict) and zhao_id in d:
            return True
    # 有些版本是平铺表
    return zhao_id in t


def _level_row(realm):
    return _levels().get(int(realm)) or {}


# ---------------------------------------------------------------------------
# 通用
# ---------------------------------------------------------------------------
def _num(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _s(v):
    return '' if v is None else str(v)


def _now():
    return int(time.time())


def _week():
    import fz_api.gametime as _gt
    return str(_gt.game_week())


def _load(ctx):
    st = ctx.load_json(STATE, {}) or {}
    if not isinstance(st, dict):
        st = {}
    st.setdefault('realmLevel', DEFAULT_REALM)
    st.setdefault('energy', 0)
    st.setdefault('fusedCount', 0)
    st.setdefault('weekKey', _week())
    st.setdefault('activeInsights', [])
    st.setdefault('log', [])
    # 周重置：只清"本周融汇数量"，不清尘世感悟
    if _s(st.get('weekKey')) != _week():
        st['weekKey'] = _week()
        st['fusedCount'] = 0
    if not isinstance(st.get('activeInsights'), list):
        st['activeInsights'] = []
    return st


def _save(ctx, st):
    st.pop('_cache', None)
    st['log'] = (st.get('log') or [])[-200:]
    ctx.save_json(STATE, st)


def _mark(st, action, detail):
    st.setdefault('log', []).append({'t': _now(), 'a': _s(action), 'd': _s(detail)})


def _role(ctx):
    try:
        import fz_api.role_data as RD
        return RD.current_role(ctx) or {}
    except Exception:                       # noqa: BLE001
        return {}


def _skill_lv(exp):
    """`Skill:getLv`（`Skill.lua:1057-1073`）：exp<8 直接当等级，否则反解三次方。"""
    try:
        e = float(exp)
    except (TypeError, ValueError):
        return 0
    if e < 8:
        return int(e)
    try:
        return int(math.floor(((e - 1) / 0.015) ** (1.0 / 3.0)))
    except (ValueError, OverflowError):
        return 0


def _role_skill_lv(role, skill_id):
    sk = (role.get('skills') or {}).get(skill_id)
    if not isinstance(sk, dict):
        return 0
    return _skill_lv(sk.get('exp'))


def _residual_pages(role, item_id):
    n = 0
    for row in (role.get('zhaoShuXiang') or []):
        if isinstance(row, dict) and _s(row.get('itemId')) == item_id:
            n += _num(row.get('count'))
    return n


def _wallet_get(ctx, kind):
    try:
        import fz_api.items_currency as IC
        return int(IC.get_currency(ctx, kind))
    except Exception:                       # noqa: BLE001
        return 0


def _wallet_add(ctx, kind, n):
    try:
        import fz_api.items_currency as IC
        return IC.add_currency(ctx, kind, n)
    except Exception:                       # noqa: BLE001
        return None


def _currency_version(ctx):
    """回一份货币版本：客户端只在 `data.currencyVersion` 存在时才 set。"""
    try:
        import fz_api.items_currency as IC
        st = IC._load(ctx)
        return _num(st.get('currencyVersion'), 1)
    except Exception:                       # noqa: BLE001
        return 1


# ---------------------------------------------------------------------------
# 领悟数值（照 `ActiveZhaoMeditateSystem:calAddZhaoExp/calNeedTime` 抄）
# ---------------------------------------------------------------------------
def _calc_time(realm, canye_id, canye_num, csgw_num):
    row = _level_row(realm)
    canye = _canye().get(canye_id) or {}
    cost_base = _num(canye.get('costTimeBase'))
    need = cost_base * canye_num + _num(_const('powerCostTimeBase')) * csgw_num
    return int(need)


def _calc_exp(realm, canye_id, canye_num, csgw_num):
    row = _level_row(realm)
    canye = _canye().get(canye_id) or {}
    c1 = math.floor((_num(canye.get('toProficiencyBase')) + _num(row.get('canyeToProficiencyAdd'))) * canye_num)
    c2 = math.floor((_num(_const('powerToProficiencyBase')) + _num(row.get('powerToProficiencyAdd'))) * csgw_num)
    return int(c1 + c2)


def _calc_fuse_energy(realm, fuse_cost):
    row = _level_row(realm)
    add = _num(row.get('canyeToPowerAdd'))
    total = 0.0
    detail = {}
    for item_id, num in (fuse_cost or {}).items():
        n = _num(num)
        if n <= 0:
            continue
        base = _num((_canye().get(item_id) or {}).get('toEnergyBase'))
        gain = (base + add) * n
        if gain > 0:
            detail[_s(item_id)] = int(math.floor(gain))
            total += gain
    return int(math.floor(total)), detail


# ---------------------------------------------------------------------------
# 接口
# ---------------------------------------------------------------------------
def _wallet_energy(ctx):
    """尘世感悟唯一账本 = 钱包 `meditateenergy`；state.energy 只做兼容镜像。"""
    try:
        import fz_api.items_currency as _ic
        return int(_ic.get_currency(ctx, 'meditateenergy') or 0)
    except Exception:                              # noqa: BLE001
        return 0


def _ep_get(ctx, st):
    _e = _wallet_energy(ctx)
    st['energy'] = _e
    return ctx.ok({
        'meditateenergyNum': _e,
        'fusedCount': _num(st.get('fusedCount')),
        'realmLevel': _num(st.get('realmLevel'), DEFAULT_REALM),
        'activeInsights': [r for r in (st.get('activeInsights') or []) if isinstance(r, dict)],
        'currencyVersion': _currency_version(ctx),
    }, '★ 领悟信息：境界 %d / 尘世感悟 %d / 本周融汇 %d / 进行中 %d'
       % (_num(st.get('realmLevel'), DEFAULT_REALM), _num(st.get('energy')),
          _num(st.get('fusedCount')), len(st.get('activeInsights') or [])))


def _ep_start(ctx, st):
    if st.get('activeInsights'):
        return ctx.fail('当前已在领悟中，请先完成或取消', '★ start_insight：已有进行中的领悟')
    data = ctx.param('insightData')
    if not isinstance(data, dict):
        return ctx.fail('领悟参数错误', '★ start_insight：缺少 insightData')
    zhao_id = _s(data.get('zhaoId'))
    if not zhao_id or not _zhao_exists(zhao_id):
        return ctx.fail('招式不存在', '★ start_insight：zhaoId=%r 不在 activeZhao.lua' % zhao_id)

    canye_id = _s(data.get('canyeId')) or (zhao_id + 'canye')
    if canye_id != zhao_id + 'canye':
        return ctx.fail('残页与招式不匹配', '★ start_insight：canyeId=%r 与 %s 不匹配'
                        % (canye_id, zhao_id))
    canye_num = _num(data.get('canyeCost'))
    csgw_num = _num(data.get('meditateenergyCost'))
    if canye_num <= 0 and csgw_num <= 0:
        return ctx.fail('请至少投入一张残页或一点尘世感悟', '★ start_insight：投入为 0')

    role = _role(ctx)
    have_page = _residual_pages(role, canye_id)
    if canye_num > have_page:
        return ctx.fail('残页数量不足', '★ start_insight：残页 %s 需要 %d，只有 %d'
                        % (canye_id, canye_num, have_page))
    energy = _wallet_energy(ctx)
    if csgw_num > energy:
        return ctx.fail('尘世感悟不足', '★ start_insight：需要 %d，只有 %d' % (csgw_num, energy))

    realm = _num(st.get('realmLevel'), DEFAULT_REALM)
    need_time = _calc_time(realm, canye_id, canye_num, csgw_num)
    add_exp = _calc_exp(realm, canye_id, canye_num, csgw_num)
    if need_time <= 0:
        return ctx.fail('领悟时间计算异常', '★ start_insight：needTime=0（残页表缺 %s）' % canye_id)

    now = _now()
    rec = {
        'zhaoId': zhao_id,
        'meditateenergyCost': csgw_num,
        'canyeId': canye_id,
        'startTime': now,
        'canyeCost': canye_num,
        'needTime': need_time,
        'addZhaoExp': add_exp,
    }
    if csgw_num:
        if _wallet_add(ctx, 'meditateenergy', -csgw_num) is None:
            return ctx.fail('尘世感悟扣除失败', '★ start_insight：钱包扣 meditateenergy 失败')
        st['energy'] = _wallet_energy(ctx)
    st['activeInsights'] = [rec]
    _mark(st, 'start_insight', '%s 投入残页 %d / 感悟 %d → %d 秒 / %d 熟练度'
          % (zhao_id, canye_num, csgw_num, need_time, add_exp))
    _save(ctx, st)
    return ctx.ok({'currencyVersion': _currency_version(ctx)},
                  '★ 开始领悟 %s：%d 秒后完成，+%d 熟练度' % (zhao_id, need_time, add_exp))


def _ep_cancel(ctx, st):
    zhao_id = _s(ctx.param('zhaoId') or ctx.param('zhaoid'))
    items = [r for r in (st.get('activeInsights') or []) if isinstance(r, dict)]
    keep = [r for r in items if zhao_id and _s(r.get('zhaoId')) != zhao_id]
    if len(keep) == len(items):
        return ctx.fail('没有在领悟该招式', '★ cancel_insight：%r 不在进行中' % zhao_id)
    st['activeInsights'] = keep
    _mark(st, 'cancel_insight', '%s 取消（材料不返还）' % zhao_id)
    _save(ctx, st)
    # 客户端取消后本地清空列表，不需要额外字段
    return ctx.ok({'currencyVersion': _currency_version(ctx)},
                  '★ 取消领悟 %s（投入材料不返还）' % zhao_id)


def _ep_complete(ctx, st):
    zhao_id = _s(ctx.param('zhaoId') or ctx.param('zhaoid'))
    items = [r for r in (st.get('activeInsights') or []) if isinstance(r, dict)]
    rec = None
    for r in items:
        if _s(r.get('zhaoId')) == zhao_id:
            rec = r
            break
    if rec is None:
        # ★ 2026-11-25（接口审计 MI-02）：丢响应后客户端重试不应丢熟练度。
        #   同一招式 60 秒内的 complete 重试回放上次成功结果。
        last = st.get('lastComplete') if isinstance(st.get('lastComplete'), dict) else {}
        if (str(last.get('zhaoId') or '') == zhao_id
                and time.time() - _num(last.get('ts')) < 60):
            return ctx.ok({'currencyVersion': _currency_version(ctx),
                           'addZhaoExp': _num(last.get('addZhaoExp'))},
                          '★ 领悟完成重试 %s：回放上次结果' % zhao_id)
        return ctx.fail('没有在领悟该招式', '★ complete_insight：%r 不在进行中' % zhao_id)
    finish = _num(rec.get('startTime')) + _num(rec.get('needTime'))
    if _now() + 2 < finish:
        return ctx.fail('领悟还未完成', '★ complete_insight：%s 还差 %d 秒'
                        % (zhao_id, finish - _now()))
    st['activeInsights'] = [r for r in items if r is not rec]
    st['lastComplete'] = {'zhaoId': zhao_id, 'ts': time.time(),
                          'addZhaoExp': _num(rec.get('addZhaoExp'))}
    _mark(st, 'complete_insight', '%s 完成，+%d 熟练度' % (zhao_id, _num(rec.get('addZhaoExp'))))
    _save(ctx, st)
    # 熟练度由客户端 `addSkillZhaoExp` 落到角色档；这里只保证"不重复结算"
    return ctx.ok({'currencyVersion': _currency_version(ctx),
                   'addZhaoExp': _num(rec.get('addZhaoExp'))},
                  '★ 领悟完成 %s：+%d 熟练度' % (zhao_id, _num(rec.get('addZhaoExp'))))


def _ep_fuse(ctx, st):
    fuse_cost = ctx.param('fuseCost')
    if not isinstance(fuse_cost, dict) or not fuse_cost:
        return ctx.fail('融汇参数错误', '★ execute_fuse：缺少 fuseCost')
    # ★ 2026-11-25（接口审计 MI-02）：同一批残页 10 秒内的重试回放
    #   上次结果，不再重复加尘世感悟/扣残页。
    _sig = json.dumps(fuse_cost, sort_keys=True, ensure_ascii=False)
    _last = st.get('lastFuse') if isinstance(st.get('lastFuse'), dict) else {}
    if (_last.get('sig') == _sig
            and time.time() - _num(_last.get('ts')) < 10
            and isinstance(_last.get('resp'), dict)):
        return ctx.ok(_last['resp'], '★ 融汇重试：回放上次结果')
    role = _role(ctx)
    for item_id, num in fuse_cost.items():
        n = _num(num)
        if n <= 0:
            continue
        have = _residual_pages(role, _s(item_id))
        if n > have:
            return ctx.fail('残页数量不足', '★ execute_fuse：%s 需要 %d，只有 %d'
                            % (_s(item_id), n, have))
    realm = _num(st.get('realmLevel'), DEFAULT_REALM)
    add_num, detail = _calc_fuse_energy(realm, fuse_cost)
    if add_num <= 0:
        return ctx.fail('这些残页无法融汇', '★ execute_fuse：计算得到 0 尘世感悟')
    limit = _num(_level_row(realm).get('weeklyEnergyLimit'))
    fused = _num(st.get('fusedCount'))
    if limit and fused + add_num > limit:
        add_num = max(0, limit - fused)
    if add_num <= 0:
        return ctx.fail('本周融汇已达上限', '★ execute_fuse：本周 %d/%d' % (fused, limit))
    if _wallet_add(ctx, 'meditateenergy', add_num) is None:
        return ctx.fail('尘世感悟入账失败', '★ execute_fuse：钱包加 meditateenergy 失败')
    st['energy'] = _wallet_energy(ctx)
    st['fusedCount'] = fused + add_num
    resp = {'meditateenergyNum': _num(st.get('energy')),
            'fusedCount': _num(st.get('fusedCount')),
            'addNum': add_num,
            'currencyVersion': _currency_version(ctx)}
    st['lastFuse'] = {'sig': _sig, 'ts': time.time(), 'resp': resp}
    _mark(st, 'execute_fuse', '融汇 +%d（%s），本周 %d/%d'
          % (add_num, json.dumps(detail, ensure_ascii=False), st['fusedCount'], limit))
    _save(ctx, st)
    return ctx.ok(resp, '★ 融汇成功：+%d 尘世感悟（本周 %d/%d）'
                  % (add_num, st['fusedCount'], limit))


#: `upgradeNeedSkillList` 的 firstType → 客户端 `wxclassify` 归类
_FIRST_TYPE_WX = {
    1: ('quan', 'zhang', 'zhi', 'tui', 'zhua'),          # 拳脚
    2: ('jian', 'dao', 'gun', 'bian', 'shuangchi', 'anqi', 'fu', 'qiang', 'qin'),  # 兵器
    3: ('neigong',),                                     # 内功
    4: ('qinggong',),                                    # 轻功
    5: ('zhaojia',),                                     # 招架
    6: ('zhishi',),                                      # 知识/绝世
}


def _advance_missing(role, row):
    """照 `AdvanceCondition.lua` 检查两个条件；返回缺失说明（空串=通过）。"""
    skills = role.get('skills') or {}
    need_total = _num(row.get('upgradeNeedSkillTotal'))
    if need_total == -1:
        return '当前已达到最大等级'
    real = []
    for sid, sk in skills.items():
        if not isinstance(sk, dict):
            continue
        real.append((_s(sid), _skill_lv(sk.get('exp'))))
    if need_total and len(real) < need_total:
        return '还需收集 %d 门武学' % (need_total - len(real))

    groups = row.get('upgradeNeedSkillList') or []
    smap = _lua(_fz_res('skill', 'skill.lua')).get('skills') or {}
    for g in groups:
        if not isinstance(g, (list, tuple)) or len(g) < 4:
            continue
        ctype, stype, slv, snum = _num(g[0]), _num(g[1]), _num(g[2]), _num(g[3])
        if snum <= 0:
            continue
        hit = 0
        for sid, lv in real:
            if lv < slv:
                continue
            sk = smap.get(sid) or {}
            wx = _s(sk.get('wxclassify'))
            if ctype == 1:
                if wx in _FIRST_TYPE_WX.get(stype, ()):  # firstType
                    hit += 1
            elif ctype == 2:
                # 二级类型：按 wxclassify 粗匹配（剑/刀/棍/鞭…），无法细分时按一级算
                if wx in _FIRST_TYPE_WX.get(stype, ()) or wx == _s(stype):
                    hit += 1
        if hit < snum:
            return '还需要 %d 门 %d 级武学（类型 %d）' % (snum - hit, slv, stype)
    return ''


def _ep_advance(ctx, st):
    realm = _num(st.get('realmLevel'), DEFAULT_REALM)
    if realm >= MAX_REALM:
        return ctx.fail('领悟境界已达最高', '★ advance_insight_realm：realm=%d' % realm)
    # ★ 2026-11-25（接口审计 MI-02）：晋升成功后的 10 秒内重试回放，
    #   不再从新境界再扣一遍材料/多升一级。
    _last_adv = st.get('lastAdvance') if isinstance(st.get('lastAdvance'), dict) else {}
    if (_num(_last_adv.get('newRealm')) == realm
            and time.time() - _num(_last_adv.get('ts')) < 10
            and isinstance(_last_adv.get('resp'), dict)):
        return ctx.ok(_last_adv['resp'], '★ 晋升重试：回放上次结果')
    row = _level_row(realm)
    role = _role(ctx)
    missing = _advance_missing(role, row)
    if missing:
        return ctx.fail(missing, '★ advance_insight_realm：%s' % missing)
    costs = row.get('upgradeCost') or []
    for pair in costs:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        kind, num = _s(pair[0]), _num(pair[1])
        if num <= 0:
            continue
        have = _wallet_get(ctx, kind)
        if have < num:
            return ctx.fail('晋升材料不足', '★ advance_insight_realm：%s 需要 %d，只有 %d'
                            % (kind, num, have))
        if _wallet_add(ctx, kind, -num) is None:
            return ctx.fail('晋升材料扣除失败', '★ advance_insight_realm：扣 %s 失败' % kind)
    st['realmLevel'] = realm + 1
    st['energy'] = _wallet_energy(ctx)
    resp = {'realmLevel': realm + 1,
            'meditateenergyNum': _wallet_energy(ctx),
            'currencyVersion': _currency_version(ctx)}
    st['lastAdvance'] = {'ts': time.time(), 'newRealm': realm + 1, 'resp': resp}
    _mark(st, 'advance_insight_realm', '境界 %d → %d（消耗 %s）'
          % (realm, realm + 1, json.dumps(costs, ensure_ascii=False)))
    _save(ctx, st)
    return ctx.ok(resp, '★ 领悟境界提升到 %d 级' % (realm + 1))


_HANDLERS = {
    'get_insight_data': _ep_get,
    'start_insight': _ep_start,
    'cancel_insight': _ep_cancel,
    'complete_insight': _ep_complete,
    'execute_fuse': _ep_fuse,
    'advance_insight_realm': _ep_advance,
}


def handle(ctx):
    fn = _HANDLERS.get(ctx.endpoint)
    if fn is None:
        return None
    st = _load(ctx)
    return fn(ctx, st)
