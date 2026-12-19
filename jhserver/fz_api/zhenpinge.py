# -*- coding: utf-8 -*-
"""江湖珍品阁 —— 有状态的抽奖/兑换（2026-11-25 接口审计 MAP-03）。

以前这三个接口在 `fz_boot_server.dynamic_answer` 里是固定假应答：
列表恒给 9999 珍品券、抽奖忽略 `times` 恒发第一件、兑换忽略 `id/num`
恒发第一件。客户端只拿这些数字做本地前置检查，所以可以无限免费抽/兑。

本模块接回 `fz_api` 路由（dispatch 先于宿主内联），把珍品券放进统一钱包
`zhenpinquan1`，抽奖/兑换都真扣、真落抽奖次数与兑换次数。
"""
import json
import os
import random

NAME = 'zhenpinge'
TITLE = '江湖珍品阁'
ENDPOINTS = [
    'get_zhenpinge_lottery_list',
    'do_zhenpinge_lottery',
    'exchange_zhenpinge_goods',
]

STATE = 'zhenpinge_state.json'
CURRENCY = 'zhenpinquan1'
CURRENCY_NAME = '珍品券'
BUTTONS = [
    {'times': 1, 'removeCurrency': 50, 'name': '抽1次'},
    {'times': 5, 'removeCurrency': 240, 'name': '抽5次'},
]
EXCHANGE_LIMIT = 5


def _tpl(ctx):
    here = ''
    try:
        here = (ctx.deps or {}).get('here') or ''
    except Exception:                              # noqa: BLE001
        here = ''
    for p in (os.path.join(here, 'boot_templates', 'api_v5_zhenpinge_goods.json'),
              os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           '..', 'boot_templates', 'api_v5_zhenpinge_goods.json')):
        try:
            with open(p, encoding='utf-8') as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
        except Exception:                          # noqa: BLE001
            continue
    return {}


def _state(ctx):
    d = ctx.load_json(STATE, {}) or {}
    if not isinstance(d, dict):
        d = {}
    d.setdefault('lottery_times', 0)
    d.setdefault('exchange_counts', {})
    if not isinstance(d['exchange_counts'], dict):
        d['exchange_counts'] = {}
    return d


def _bal(ctx):
    import fz_api.items_currency as ic
    return int(ic.get_currency(ctx, CURRENCY) or 0)


def _spend(ctx, n):
    import fz_api.items_currency as ic
    if n <= 0:
        return _bal(ctx)
    return ic.add_currency(ctx, CURRENCY, -int(n))


def _list(ctx, st):
    tpl = _tpl(ctx)
    lot = [{'id': g['id'], 'num': 1, 'showType': 1}
           for g in (tpl.get('lottery') or [])[:8] if g.get('id')]
    exc = []
    for i, g in enumerate((tpl.get('exchange') or [])[:8]):
        exc.append({
            'id': i + 1, 'goodsId': g['id'], 'num': 1, 'number': 1,
            'need': (i + 1) * 10, 'exchangeCount': EXCHANGE_LIMIT,
            'name': g.get('name') or g['id'], 'title': '',
            'introText': g.get('dsc') or '', 'thankText': '',
        })
    bal = _bal(ctx)
    return {
        'act_name': '江湖珍品阁', 'act_times': 1,
        'lottery_times': int(st.get('lottery_times') or 0),
        'detail_time': '长期开放',
        'detail_desc': ['用珍品券兑换珍稀奖励', '每日可免费抽奖一次'],
        'end_time': 4102416000,               # 2100-01-01，客户端只判 < now
        'currency': {'id': CURRENCY, 'name': CURRENCY_NAME, 'count': bal},
        'exchange_currency': {'id': CURRENCY, 'name': CURRENCY_NAME, 'count': bal},
        'exchangeCurrencyCount': bal, 'breakevenNum': 5,
        'button': BUTTONS, 'buy_good': {'id': 1, 'itemId': 'yuanbao', 'name': '元宝'},
        'prize': [], 'reward': {}, 'msg': '',
        'lottery_list': lot, 'exchange_list': exc,
    }


def _do_lottery(ctx, st):
    times = int(ctx.int_param('times', 1) or 1)
    conf = next((b for b in BUTTONS if int(b.get('times') or 0) == times), None)
    if conf is None:
        return ctx.fail('抽奖次数无效', '★ 珍品阁抽奖：times=%s' % times)
    cost = int(conf.get('removeCurrency') or 0)
    bal = _bal(ctx)
    if bal < cost:
        return ctx.fail('珍品券不足，需要 %d 张' % cost,
                        '★ 珍品阁抽奖：珍品券 %d < %d' % (bal, cost))
    left = _spend(ctx, cost)
    if left is None:
        return ctx.fail('珍品券不足', '★ 珍品阁抽奖：扣券失败')
    tpl = _tpl(ctx).get('lottery') or []
    pool = [g for g in tpl if g.get('id')]
    prizes = []
    if pool:
        # 有放回抽取；五连抽就发 5 件（以前恒只发第一件）。
        for _ in range(times):
            g = random.choice(pool)
            prizes.append({'id': g['id'], 'itemId': g.get('itemId'),
                           'name': g.get('name') or g['id'],
                           'icon': g.get('icon') or '', 'num': 1})
    st['lottery_times'] = int(st.get('lottery_times') or 0) + times
    ctx.save_json(STATE, st)
    return ctx.ok({
        'prize': prizes,
        'currency': int(left), 'exchange_currency': int(left),
        'lottery_times': st['lottery_times'],
        'currencyVersion': 0,
    }, '★ 珍品阁抽奖 %d 次（- %d 券，余 %d）'
        % (times, cost, int(left)))


def _do_exchange(ctx, st):
    rid = ctx.param('id') or ctx.param('rewardId')
    if rid in (None, ''):
        return ctx.fail('缺少兑换奖励 id', '★ 珍品阁兑换：缺 id')
    try:
        rid = int(rid)
    except (TypeError, ValueError):
        return ctx.fail('兑换奖励 id 无效', '★ 珍品阁兑换：id=%s' % rid)
    num = int(ctx.int_param('num', ctx.int_param('exchangeNum', 1)) or 1)
    num = max(1, min(99, num))
    tpl = _tpl(ctx).get('exchange') or []
    if rid < 1 or rid > len(tpl):
        return ctx.fail('兑换奖励不存在', '★ 珍品阁兑换：id=%d 越界' % rid)
    g = tpl[rid - 1]
    need = rid * 10 * num
    used = int((st.get('exchange_counts') or {}).get(str(rid), 0) or 0)
    if used + num > EXCHANGE_LIMIT:
        return ctx.fail('该奖励兑换次数已达上限',
                        '★ 珍品阁兑换：id=%d 已换 %d/%d' % (rid, used, EXCHANGE_LIMIT))
    bal = _bal(ctx)
    if bal < need:
        return ctx.fail('珍品券不足，需要 %d 张' % need,
                        '★ 珍品阁兑换：珍品券 %d < %d' % (bal, need))
    left = _spend(ctx, need)
    if left is None:
        return ctx.fail('珍品券不足', '★ 珍品阁兑换：扣券失败')
    st.setdefault('exchange_counts', {})[str(rid)] = used + num
    ctx.save_json(STATE, st)
    return ctx.ok({
        'reward': {'id': g['id'], 'goodsId': g['id'], 'itemId': g.get('itemId'),
                   'name': g.get('name') or g['id'], 'icon': g.get('icon') or '',
                   'num': num},
        'msg': '兑换成功', 'exchangeCurrencyCount': int(left),
        'currencyVersion': 0,
    }, '★ 珍品阁兑换 %s×%d（- %d 券，余 %d）'
        % (g.get('name') or g['id'], num, need, int(left)))


def handle(ctx):
    ep = ctx.endpoint
    if ep not in ENDPOINTS:
        return None
    st = _state(ctx)
    if ep == 'get_zhenpinge_lottery_list':
        return ctx.ok(_list(ctx, st), '★ 江湖珍品阁（珍品券 %d）' % _bal(ctx))
    if ep == 'do_zhenpinge_lottery':
        return _do_lottery(ctx, st)
    if ep == 'exchange_zhenpinge_goods':
        return _do_exchange(ctx, st)
    return None
