# -*- coding: utf-8 -*-
"""江湖钱庄桥 · 私服侧（三世界货币互通 v1，2026-10-05 游戏开发-04）

链路：MUD(FluffOS) LPC socket → adb forward tcp:7911 tcp:7900 → 本私服
      GET /bridge/bank?key=ZJKEY&action=balance|deposit|withdraw&n=数量
本模块：只动服务端钱袋 homeland_state.json["currency"]（与全私服共用一份）。
明文协议（不走客户端加密），key 防误触；deposit=MUD 存进江湖（信任调用方已扣自身账本），
withdraw=从江湖取出（本端校验余额）。改本文件**热加载生效**，不用重启私服。

汇率/币种（v1）：MUD 元宝(dbase.yuanbao) ↔ 江湖元宝(currency.yuanbao)，1:1，单笔 1~1000000。
v2 备忘：银两/金钱侧要等"江湖 money 权威账本"理清；江湖→MUD 的 UI 入口与 payd.c(3001) 注入同理。
"""

NAME = 'bridge_bank'      # 不是游戏接口：不给 ENDPOINTS，load_modules 自动跳过路由
KEY = '123456789abcd'     # = 武动仙途 include/zjmud.h 的 ZJKEY
MAX_N = 1000000


class _BridgeCtx(object):
    """钱袋助手（items_currency）需要的最小 ctx：只做 homeland_state.json 读写。"""

    def __init__(self, here, account='default'):
        self._here = here
        # ★ 2026-10-21 统一记录处：钱袋子已改成**按账号隔离**的统一钱包
        #   （`data/users/<uuid>/wallet.json`）。桥这边必须知道操作**谁的**账号，
        #   否则会落到 `default` 账号上（表现为"MUD 存进来的钱游戏里看不到"）。
        #   取值顺序：调用方 `?account=<uuid>` → 环境变量 `FZ_BRIDGE_ACCOUNT` → default。
        self.headers = {'uuid': str(account or 'default')}

    def data_file(self, name):
        import os
        return os.path.join(self._here, name)

    def load_json(self, name, default=None):
        import json
        try:
            with open(self.data_file(name), encoding='utf-8') as f:
                return json.load(f)
        except Exception:                     # noqa: BLE001
            return default if default is not None else {}

    def save_json(self, name, obj):
        import json
        with open(self.data_file(name), 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)


def _items_currency():
    """拿热加载体系里那份 items_currency（与游戏接口同一实例，保证账本一致）。"""
    import fz_api
    for lst in (getattr(fz_api, '_ROUTES', None) or {}).values():
        for m in lst:
            if getattr(m, 'NAME', '') == 'items_currency':
                return m
    return None


def handle(here, log, qs):
    """qs: parse_qs 结果。返回明文 dict（由 fz_boot_server 序列化回桥）。"""
    def q(k, d=''):
        v = qs.get(k)
        return v[0] if v else d

    ic = _items_currency()
    if ic is None:
        return {'errcode': 500, 'errmsg': 'items_currency not loaded'}
    if q('key') != KEY:
        return {'errcode': 403, 'errmsg': 'bad key'}

    # 账号：`?account=<uuid>` 优先，其次环境变量，最后 default
    import os as _os
    _acct = q('account', _os.environ.get('FZ_BRIDGE_ACCOUNT', 'default'))
    bctx = _BridgeCtx(here, _acct)
    act = q('action', 'balance')
    try:
        n = int(float(q('n', '0')))
    except (TypeError, ValueError):
        n = 0

    if act == 'balance':
        return {'errcode': 0, 'yuanbao': ic.get_currency(bctx, 'yuanbao')}

    if act == 'attr':
        # 江湖角色主档（012 属性条互通）：读**当前 active role** 的归档
        # ★ 2026-10-27：不再内联 md5(常量)；身份统一走 role_data/identity。
        import fz_api.role_data as _rd
        sp = _rd.canonical_path()
        try:
            import json
            with open(sp, encoding='utf-8') as f:
                d = json.load(f)
            r = d[0] if isinstance(d, list) else d

            def _i(k):
                try:
                    return int(float(r.get(k, 0)))
                except (TypeError, ValueError):
                    return 0
            return {'errcode': 0, 'name': str(r.get('name') or ''),
                    'lv': _i('lv'),
                    'qi': _i('qi'), 'qiMax': _i('qiMax'),
                    'neili': _i('neili'), 'neiliMax': _i('neiliMax'),
                    'jing': _i('jing'), 'jingMax': _i('jingMax'),
                    'exp': _i('exp'), 'pot': _i('pot'), 'money': _i('money')}
        except Exception as e:                # noqa: BLE001
            return {'errcode': 500, 'errmsg': 'attr: %r' % e}

    if act in ('deposit', 'withdraw'):
        if n < 1 or n > MAX_N:
            return {'errcode': 2, 'errmsg': '单笔限 1~%d' % MAX_N}
        v = ic.add_currency(bctx, 'yuanbao', n if act == 'deposit' else -n)
        if v is None:
            return {'errcode': 4, 'errmsg': '江湖元宝不足' if act == 'withdraw' else '账本异常'}
        log('%s %d -> 江湖元宝=%d' % (act, n, v))
        return {'errcode': 0, 'yuanbao': v}

    return {'errcode': 1, 'errmsg': '未知 action'}
