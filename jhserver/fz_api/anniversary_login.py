# -*- coding: utf-8 -*-
"""新版登录奖励「十载共此约」（`tenyearslogin`）。

官方实现：`src/modules/Wishs/NewLoginReward.php`（ARCHIVE）。
配置：`res/activity/anniversarylevellogin*.json`，三张表原样搬到这里：
  · `anniversarylevellogin.json`  活动窗口 / 奖池列表
  · `anniversarylevelloginPZ.json` 循环池 1 + 累计池 2/3/4
  · `anniversarylevelloginJL.json` rewardsid → goodsid/goodsnum

私服口径（与 `_activity_forever` 一致）：官方窗口 2026-07-09..2026-09-30
早已结束，本服**长期开放**；奖励内容仍严格取自官方三张表，不改数值。

客户端（`models/Action/LoginMultipleReward.lua`）只读：
  act_name / detail_desc / loginDayCount /
  cyclic_pools{poolId,poolType,name,text,rewards,totalCount,receivedCount,
               availableCount,accumulateCount} /
  cumulative_pools[{poolId,poolType,name,text,rewards[{goodsId,num,day,state}]}]
领取回包只读 data.reward / data.dataVer / data.currencyVersion。
"""
import time

NAME = 'anniversary_login'
TITLE = '十载共此约（登录累计奖励）'
ENDPOINTS = [
    'get_new_login_reward_Info',
    'claim_all_new_login_reward',
    'claim_single_new_login_reward',
]

STATE = 'anniversary_login_state.json'
ACTIVITY_ID = 'tenyearslogin'
ACT_NAME = '十载共此约'
DETAIL_DESC = ['每日登录累计天数，领取循环与累计奖励', '等级不足时奖励保留，达标后可一次性领取']

# 官方 anniversarylevelloginJL.json：rewardsid -> (goodsid, goodsnum)
REWARDS = {
    1: ('400034', 30), 2: ('400058', 1),
    101: ('300004', 1), 102: ('300142', 5), 103: ('300143', 5),
    104: ('300007', 1), 105: ('300004', 2), 106: ('300022', 2),
    107: ('300005', 1), 108: ('300005', 3), 109: ('300002', 1),
    110: ('400001', 50), 120: ('300021', 1), 121: ('300230', 5),
    122: ('300058', 2), 123: ('300230', 10), 124: ('300058', 4),
    125: ('301280', 2), 126: ('400003', 15), 127: ('400008', 15),
    130: ('400005', 200), 131: ('300144', 1), 132: ('300003', 1),
    133: ('400037', 100), 134: ('400037', 200), 135: ('400037', 300),
    136: ('400037', 400), 137: ('400002', 20), 138: ('300581', 1),
    139: ('301281', 2),
}

# 官方 anniversarylevelloginPZ.json：
#   type [1, maxClaim] = 循环池；type [2] = 累计池；limited [1,[min,max]] = 等级区间。
CYCLIC = {
    'poolId': 1, 'poolType': 1, 'name': '日曦之礼',
    'text': '玩家角色等级需达到：50级以上，方可领取\n\n未满足等级条件前，奖励会保留。'
            '在活动结束前，达到奖池所需等级要求，可一次性领取。',
    'limited': [1, [50, 99999]], 'maxClaim': 30,
    'rewards': [{'goodsId': REWARDS[1][0], 'num': REWARDS[1][1]},
                {'goodsId': REWARDS[2][0], 'num': REWARDS[2][1]}],
}

CUMULATIVE = [
    (2, '出鞘之礼', 100, [(1, 101), (2, 101), (3, 101), (4, 101), (5, 102),
                          (6, 103), (7, 102), (8, 103), (9, 104), (10, 104),
                          (11, 105), (12, 105), (13, 106), (14, 106), (15, 106),
                          (16, 106), (17, 107), (18, 107), (19, 107), (20, 107),
                          (21, 108), (22, 108), (23, 108), (24, 108), (25, 109),
                          (26, 109), (27, 109), (28, 110), (29, 110), (30, 110)]),
    (3, '问剑之礼', 300, [(1, 120), (2, 120), (3, 120), (4, 121), (5, 121),
                          (6, 121), (7, 121), (8, 122), (9, 122), (10, 122),
                          (11, 123), (12, 123), (13, 123), (14, 124), (15, 124),
                          (16, 124), (17, 125), (18, 125), (19, 125), (20, 126),
                          (21, 126), (22, 126), (23, 126), (24, 126), (25, 127),
                          (26, 127), (27, 127), (28, 127), (29, 127), (30, 127)]),
    (4, '登峰之礼', 600, [(1, 130), (2, 130), (3, 130), (4, 131), (5, 131),
                          (6, 131), (7, 131), (8, 107), (9, 107), (10, 132),
                          (11, 133), (12, 134), (13, 135), (14, 136), (15, 137),
                          (16, 137), (17, 137), (18, 137), (19, 137), (20, 108),
                          (21, 108), (22, 108), (23, 108), (24, 138), (25, 139),
                          (26, 139), (27, 139), (28, 139), (29, 139), (30, 139)]),
]


def _level(ctx):
    ua = ctx.param('userAttr')
    if isinstance(ua, dict) and ua.get('lv') is not None:
        try:
            return int(ua.get('lv') or 0)
        except (TypeError, ValueError):
            return 0
    try:
        import fz_api.role_data as _rd
        return int((_rd.current_role(ctx) or {}).get('lv') or 0)
    except Exception:                              # noqa: BLE001
        return 0


def _load(ctx):
    st = ctx.load_json(STATE, {})
    if not isinstance(st, dict):
        st = {}
    st.setdefault('days', 0)
    st.setdefault('today', '')
    cyc = st.setdefault('cyclic', {})
    for k in ('claimed', 'claimable', 'accumulate'):
        cyc[k] = int(cyc.get(k) or 0)
    cum = st.setdefault('cumulative', {})
    if not isinstance(cum, dict):
        st['cumulative'] = cum = {}
    return st


def _field(pool_id, day):
    return '%s_%s' % (pool_id, day)


def _daily_record(st):
    """官方 `setLoginRecord()`：每天首次进入 +1 天；循环池累计 +1（不超过 maxClaim）。"""
    today = time.strftime('%Y-%m-%d')
    if st.get('today') == today:
        return False
    st['today'] = today
    st['days'] = int(st.get('days') or 0) + 1
    if st['days'] <= CYCLIC['maxClaim']:
        st['cyclic']['accumulate'] += 1
    return True


def _unlock(st, level, days):
    cyc = st['cyclic']
    if cyc['accumulate'] > 0 and level >= CYCLIC['limited'][1][0]:
        cyc['claimable'] += cyc['accumulate']
        cyc['accumulate'] = 0
    cum = st['cumulative']
    for pool_id, _name, min_lv, rows in CUMULATIVE:
        for day, rid in rows:
            f = _field(pool_id, day)
            state = int(cum.get(f, 0) or 0)
            if state == 0 and level >= min_lv and day <= days:
                cum[f] = 1


def _grant(ctx, items, is_email=0):
    """官方 `dispatchRewards()`：`isEmail=1`（本活动客户端固定发 1）全部走邮件，
    回包 `reward` 为空 + `msg`；否则直接入包并回 reward 数组。"""
    items = list(items)
    if is_email:
        import fz_api.mailbox as _MB
        _MB.add_system_mail(
            ctx, ACT_NAME,
            '少侠，我们在发放奖励时发现您背包已满/道具已达可持有上限，'
            '这是我们替您保管的道具，请注意领取。', items)
        return []
    import fz_api.content_fill as _CF
    out = []
    for gid, num in items:
        if _CF._grant(ctx, gid, num) is None:
            return None
        out.append({'id': gid, 'num': num})
    return out


def _claim_cyclic(ctx, st, level, is_email=0):
    n = int(st['cyclic']['claimable'] or 0)
    if n <= 0:
        return ctx.fail('暂无可领取的奖励', '★ 十载共此约：循环池无可领')
    items = [(r['goodsId'], r['num'] * n) for r in CYCLIC['rewards']]
    reward = _grant(ctx, items, is_email)
    if reward is None:
        return ctx.fail('奖励领取失败', '★ 十载共此约：循环池发货失败')
    st['cyclic']['claimed'] += n
    st['cyclic']['claimable'] = 0
    data = {
        'reward': reward,
        'currencyVersion': 0,
        'receivedCount': st['cyclic']['claimed'],
        'availableCount': 0,
    }
    if is_email:
        data['msg'] = '道具已通过江湖游驿发放，请前往领取。'
    return ctx.ok(data, '★ 十载共此约：循环奖励 ×%d' % n)


def _claim_all_cumulative(ctx, st, is_email=0):
    cum = st['cumulative']
    fields, items = {}, {}
    for pool_id, _name, _lv, rows in CUMULATIVE:
        for day, rid in rows:
            f = _field(pool_id, day)
            if int(cum.get(f, 0) or 0) == 1:
                fields[f] = 2
                goods, num = REWARDS[rid]
                items[goods] = items.get(goods, 0) + num
    if not fields or not items:
        return ctx.fail('暂无可领取的奖励', '★ 十载共此约：累计池无可领')
    reward = _grant(ctx, list(items.items()), is_email)
    if reward is None:
        return ctx.fail('奖励领取失败', '★ 十载共此约：累计池发货失败')
    cum.update(fields)
    data = {'reward': reward, 'currencyVersion': 0}
    if is_email:
        data['msg'] = '道具已通过江湖游驿发放，请前往领取。'
    return ctx.ok(data, '★ 十载共此约：一键领取累计 %d 格' % len(fields))


def _claim_single(ctx, st, is_email=0):
    pool_id = ctx.int_param('poolId')
    day = ctx.int_param('day')
    f = _field(pool_id, day)
    if int(st['cumulative'].get(f, 0) or 0) != 1:
        return ctx.fail('奖励不可领取', '★ 十载共此约：%s 状态不是可领' % f)
    rid = next((r for pid, _n, _lv, rows in CUMULATIVE if pid == pool_id
                for d, r in rows if d == day), None)
    if rid is None:
        return ctx.fail('奖励不存在', '★ 十载共此约：未知 poolId/day %s/%s' % (pool_id, day))
    goods, num = REWARDS[rid]
    reward = _grant(ctx, [(goods, num)], is_email)
    if reward is None:
        return ctx.fail('奖励领取失败', '★ 十载共此约：发货失败')
    st['cumulative'][f] = 2
    data = {'reward': reward, 'currencyVersion': 0}
    if is_email:
        data['msg'] = '道具已通过江湖游驿发放，请前往领取。'
    return ctx.ok(data, '★ 十载共此约：单领 %s' % f)


def handle(ctx):
    ep = ctx.endpoint
    if ep not in ENDPOINTS:
        return None
    st = _load(ctx)
    level = _level(ctx)

    if ep == 'get_new_login_reward_Info':
        _daily_record(st)
        _unlock(st, level, int(st.get('days') or 0))
        ctx.save_json(STATE, st)
        cyc = st['cyclic']
        cumulative = []
        for pool_id, name, min_lv, rows in CUMULATIVE:
            rewards = []
            for day, rid in rows:
                goods, num = REWARDS[rid]
                rewards.append({'goodsId': goods, 'num': num, 'day': day,
                                'state': int(st['cumulative'].get(_field(pool_id, day), 0) or 0)})
            cumulative.append({
                'poolId': pool_id, 'poolType': 2, 'name': name,
                'text': '玩家角色等级需达到：%d级以上，方可领取' % min_lv,
                'rewards': rewards,
            })
        return ctx.ok({
            'act_name': ACT_NAME,
            'detail_time': '长期开放',
            'detail_desc': DETAIL_DESC,
            'loginDayCount': int(st.get('days') or 0),
            'cyclic_pools': {
                'poolId': CYCLIC['poolId'], 'poolType': CYCLIC['poolType'],
                'name': CYCLIC['name'], 'text': CYCLIC['text'],
                'rewards': CYCLIC['rewards'], 'totalCount': CYCLIC['maxClaim'],
                'receivedCount': cyc['claimed'], 'availableCount': cyc['claimable'],
                'accumulateCount': cyc['accumulate'],
            },
            'cumulative_pools': cumulative,
        }, '★ 十载共此约（登录 %d 天，循环可领 %d）'
           % (int(st.get('days') or 0), cyc['claimable']))

    try:
        typ = ctx.int_param('type', 1)
    except (TypeError, ValueError):
        typ = 1
    is_email = ctx.int_param('isEmail', 0)
    if ep == 'claim_all_new_login_reward':
        res = (_claim_cyclic(ctx, st, level, is_email) if typ == 1
               else _claim_all_cumulative(ctx, st, is_email))
    else:
        res = _claim_single(ctx, st, is_email)
    if res and res.get('errcode') == 0:
        ctx.save_json(STATE, st)
    return res
