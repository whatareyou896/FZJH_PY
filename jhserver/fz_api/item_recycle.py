# -*- coding: utf-8 -*-
"""物品回收活动「画影楼」（`maskitemschange`）。

官方实现：`src/modules/Wishs/ItemRecycleService.php` + 两张配置表：
  · `res/activity/exchangeActivity.json`  活动窗口 / 回收货币 / 总上限
  · `res/activity/exchangeRecycle.json`   可回收物品（4 种面具）与次数

私服口径：官方窗口 2026-09-10..2026-09-24 已结束，本服长期开放；
数值仍按官方表：1 个面具 → 2 个「纵横」（`zongheng`），每种库存 3 次，
活动总上限 24 个纵横。

客户端（`models/Action/GoodsAndCurrencyExchange.lua`）读：
  data.act_name / detail_desc / recycleList[] / currencyInfo / retrievalType
回收只读 data.recycleItem.itemId/num、data.currencyVersion；
客户端随后在本地扣掉 `recycleItem.num` 个面具。
"""
import time

NAME = 'item_recycle'
TITLE = '画影楼（物品回收）'
ENDPOINTS = [
    'get_recycle_activity_info',
    'recycle_items',
]

STATE = 'item_recycle_state.json'
ACTIVITY_ID = 'maskitemschange'
ACT_NAME = '画影楼'
CURRENCY = 'zongheng'
TOTAL_LIMIT = 24
DETAIL_DESC = ['回收面具，换取纵横', '每种面具可回收 3 次，活动累计上限 24 个纵横']

# 官方 exchangeRecycle.json（recycleshelf = 1）
RECYCLE = {
    1: {'rid': 1, 'itemId': '25maskitem01', 'costNum': 1, 'icon': 'Image/UI/StoreUI/xiangzi1.png',
        'exchangeNum': 2, 'inventory': 3, 'dailyRecycleLimit': -1},
    2: {'rid': 2, 'itemId': '25znqmask', 'costNum': 1, 'icon': 'Image/UI/StoreUI/xiangzi1.png',
        'exchangeNum': 2, 'inventory': 3, 'dailyRecycleLimit': -1},
    3: {'rid': 3, 'itemId': '26cjmask', 'costNum': 1, 'icon': 'Image/UI/StoreUI/xiangzi1.png',
        'exchangeNum': 2, 'inventory': 3, 'dailyRecycleLimit': -1},
    4: {'rid': 4, 'itemId': '26znqmask', 'costNum': 1, 'icon': 'Image/UI/StoreUI/xiangzi1.png',
        'exchangeNum': 2, 'inventory': 3, 'dailyRecycleLimit': -1},
}


def _load(ctx):
    st = ctx.load_json(STATE, {})
    if not isinstance(st, dict):
        st = {}
    today = time.strftime('%Y-%m-%d')
    daily = st.get('daily')
    if not isinstance(daily, dict) or daily.get('date') != today:
        daily = {'date': today, 'counts': {}}
        st['daily'] = daily
    daily.setdefault('counts', {})
    total = st.setdefault('total', {})
    total.setdefault('counts', {})
    return st


def _count(bucket, key):
    try:
        return int((bucket.get('counts') or {}).get(str(key), 0) or 0)
    except (TypeError, ValueError):
        return 0


def _bump(bucket, key, n):
    counts = bucket.setdefault('counts', {})
    counts[str(key)] = _count(bucket, key) + int(n)


def _wallet(ctx):
    import fz_api.items_currency as _IC
    return int(_IC.get_currency(ctx, CURRENCY) or 0)


def handle(ctx):
    ep = ctx.endpoint
    if ep not in ENDPOINTS:
        return None
    st = _load(ctx)
    daily, total = st['daily'], st['total']

    if ep == 'get_recycle_activity_info':
        recycle = []
        for rid in sorted(RECYCLE):
            r = RECYCLE[rid]
            row = {
                'rid': rid, 'recycleItemId': r['itemId'], 'recycleNum': r['costNum'],
                'icon': r['icon'], 'obtainNum': r['exchangeNum'],
            }
            if r['inventory'] > 0:
                row['recyclableCount'] = max(0, r['inventory'] - _count(total, rid))
            if r['dailyRecycleLimit'] > 0:
                row['dailyRecycleLimit'] = r['dailyRecycleLimit']
                row['dailyRecycleCount'] = _count(daily, rid)
            recycle.append(row)
        currency = {
            'id': CURRENCY, 'num': _wallet(ctx),
            'totalObtainLimit': TOTAL_LIMIT,
            'totalObtainCount': _count(total, CURRENCY),
        }
        return ctx.ok({
            'act_name': ACT_NAME,
            'detail_time': '长期开放',
            'detail_desc': DETAIL_DESC,
            'recycleList': recycle,
            'currencyInfo': currency,
            'retrievalType': 1,
        }, '★ 画影楼（%d 种面具，纵横 %d/%d）'
           % (len(recycle), _count(total, CURRENCY), TOTAL_LIMIT))

    # recycle_items
    rid = ctx.int_param('rid')
    num = ctx.int_param('num')
    r = RECYCLE.get(rid)
    if r is None:
        return ctx.fail('参数异常', '★ 画影楼：未知 rid=%r' % rid)
    if num <= 0:
        return ctx.fail('参数异常', '★ 画影楼：数量无效 num=%r' % num)

    left_total = _count(total, rid)
    if r['inventory'] > 0 and left_total + num > r['inventory']:
        return ctx.fail('剩余兑换次数不足，无法兑换！',
                        '★ 画影楼：rid=%d 库存 %d，已换 %d' % (rid, r['inventory'], left_total))
    if r['dailyRecycleLimit'] > 0:
        got_day = _count(daily, rid)
        if got_day + num > r['dailyRecycleLimit']:
            return ctx.fail('达到单日兑换限制，无法兑换！',
                            '★ 画影楼：rid=%d 今日已换 %d' % (rid, got_day))

    obtain = r['exchangeNum'] * num
    total_got = _count(total, CURRENCY)
    if total_got >= TOTAL_LIMIT:
        return ctx.fail('已达到纵横的活动获得总上限，无法回收！',
                        '★ 画影楼：纵横已达总上限 %d' % TOTAL_LIMIT)
    if total_got + obtain > TOTAL_LIMIT:
        obtain = TOTAL_LIMIT - total_got

    import fz_api.items_currency as _IC
    need = r['costNum'] * num
    ok, src = _IC.take_item(ctx, r['itemId'], need)
    if not ok:
        return ctx.fail('面具数量不足，无法回收！',
                        '★ 画影楼：需要 %s ×%d' % (r['itemId'], need))
    got = _IC.add_currency(ctx, CURRENCY, obtain)
    if got is None:
        # `take_item` 的契约：src='local' 表示服务端**本来就没掌握**这件
        # （客户端本地背包），没有可退回的服务端数量；此时补数量等于造物。
        if src != 'local':
            _IC.add_count(ctx, r['itemId'], need)
        return ctx.fail('回收失败！', '★ 画影楼：纵横入账失败，已退回面具'
                        if src != 'local' else '★ 画影楼：纵横入账失败（本地物品，无需退回）')

    _bump(total, rid, num)
    _bump(total, CURRENCY, obtain)
    _bump(daily, rid, num)
    _bump(daily, CURRENCY, obtain)
    ctx.save_json(STATE, st)
    return ctx.ok({
        'recycleItem': {'itemId': r['itemId'], 'num': need},
        'currencyVersion': 0,
    }, '★ 画影楼：%s ×%d → 纵横 +%d（余 %d）'
       % (r['itemId'], need, obtain, got))
