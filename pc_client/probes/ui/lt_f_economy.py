# -*- coding: utf-8 -*-
"""lt_f_economy.py —— UI-05F 长尾界面·经济长尾 自检（offscreen，4 屏）

4 屏（每屏 ≥3 断言：打开 / 读原版数据 / 真实往返或真实模型行为）：
  1. black_store_panel  黑市：GET black_market_store 货架 → 选中展示 →
                        POST buy_black_goods（FZJH03 加密 JSON 上行）：
                        服务端钱包元宝实扣 == 商品价、响应 goodsList 经原版
                        GoodsHelper:fromNetworkGrantGoods 真实入包、同 trans_id
                        幂等重放不再扣款。
  2. pay_panel          充值/钱包：GET get_yuanbao（User:setRoleAttr 写回角色余额）+
                        GET get_applestore_list（官方 4 档充值商品）→ 选中展示 →
                        POST check_pay_sign（服务端短路发放元宝）→ 重查 get_yuanbao
                        确认三方余额一致（端点 / wallet.json / 角色属性）。
  3. exchange_panel     活动兑换：GET get_anniversary_login_list（周年登录有礼 7 档）+
                        GET get_anniversary_reward_list（每日充值奖励 15 档）→
                        POST get_anniversary_login_reward（按原版模型回调
                        role:addItemCount 真实入包、重查状态 1→2、重复领取 errcode 1）→
                        POST get_anniversary_reward（data[date]=0、重查 1→2）。
  4. goods_info_panel   物品详情：GET get_goods/<goodsId> + 原版 GoodsHelper
                        getGoodsResClass 对拍 → Item:getItemByKey 取真实物品属性 →
                        ItemDescInfo:getNormalWeaponDescInfo（伤害/6 条属性）与
                        getArmorDescInfo（保护力/武藏评分）→ 面板展示 + 关闭。

网络与状态约束：
  * 真实网关只连 127.0.0.1:7900（LocalServer 复用 pc_client/probes/_common.py）；
    socket 守卫白名单仅 127.0.0.1/::1/localhost，并正面测试拦截官方
    119.23.215.99:9529（阻断后才抛错，绝不真实拨号）。
  * 运行前按字节快照、finally 还原 jhserver 运行期状态（wallet / items_state /
    action_festival_state / shop_store_state，含角色 state 目录与根级 legacy 候选），
    并清理运行期新建的残留文件，保证两轮一致、不污染共享账。
  * BootRuntime 用 TemporaryDirectory saves_dir 隔离本地存档；Lua print 静默。

用法：D:/software/python/python pc_client/probes/ui/lt_f_economy.py
"""
from __future__ import annotations

import glob
import json
import os
import socket
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client
ROOT = os.path.dirname(CLIENT)                             # fzjh_re
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.join(CLIENT, 'probes'))

from PyQt5.QtWidgets import QApplication                    # noqa: E402

from _common import LocalServer, port_open                  # noqa: E402

FAILS = []
OKS = [0]
PORT = 7900
OFFICIAL = ('119.23.215.99', 9529)
STATE_NAMES = ('wallet.json', 'items_state.json',
               'action_festival_state.json', 'shop_store_state.json')

# ---------------------------------------------------------------- 网络守卫 --
BLOCKED = []
_CONN_LOG = []
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _check_addr(address):
    host = address[0] if isinstance(address, (tuple, list)) else address
    port = address[1] if isinstance(address, (tuple, list)) and len(address) > 1 else None
    _CONN_LOG.append((str(host), port))
    if str(host) not in ('127.0.0.1', '::1', 'localhost'):
        BLOCKED.append((str(host), port))
        raise OSError('UI-05F GUARD: blocked non-local connection %s' % (address,))


def _guarded_connect(self, address):
    _check_addr(address)
    return _ORIG_CONNECT(self, address)


def _guarded_create(address, *args, **kwargs):
    _check_addr(address)
    return _ORIG_CREATE(address, *args, **kwargs)


socket.socket.connect = _guarded_connect
socket.create_connection = _guarded_create


class QuietServer(LocalServer):
    """复用 _common.LocalServer，但吞掉带耗时的 [server] started 行（保证两轮输出一致）。"""

    def __enter__(self):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            return super().__enter__()


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label, flush=True)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''),
              flush=True)


def aux(label, cond, detail=''):
    """辅助断言（require/方法存在性/契约文件）：只打印，不计失败、不影响 rc。"""
    print('  [辅助] %s — %s%s' % (label, 'OK' if cond else 'N/A',
                                  (' ' + str(detail)) if (detail and not cond) else ''),
          flush=True)


def sec(t):
    print('\n--- ' + t + ' ---', flush=True)


# ---------------------------------------------------------------- 状态快照 --
def _state_paths():
    base = os.path.join(ROOT, 'jhserver', 'data', 'users')
    out = []
    for n in STATE_NAMES:
        out.extend(glob.glob(os.path.join(base, '*', n)))
        out.extend(glob.glob(os.path.join(base, '*', 'roles', '*', 'state', n)))
        # 根级 legacy 状态候选（含不存在的，便于识别并清理运行期新建残留）
        out.append(os.path.join(ROOT, 'jhserver', n))
    return sorted(set(os.path.normpath(p) for p in out))


def snapshot_states():
    snap = {}
    for p in _state_paths():
        try:
            with open(p, 'rb') as f:
                snap[p] = f.read()
        except OSError:
            snap[p] = None
    return snap


def restore_states(snap):
    for p, data in snap.items():
        try:
            if data is None:
                if os.path.isfile(p):
                    os.remove(p)
                continue
            if os.path.isfile(p):
                with open(p, 'rb') as f:
                    if f.read() == data:
                        continue
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'wb') as f:
                f.write(data)
        except OSError:
            pass


def wallet_yuanbao():
    for p in glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'wallet.json')):
        try:
            d = json.loads(open(p, encoding='utf-8').read())
            cur = d.get('currencies', {})
            v = cur.get('yuanbao', 0)
            if isinstance(v, dict):
                v = v.get('value', v.get('num', 0))
            return int(v)
        except (OSError, ValueError):
            continue
    return None


# ---------------------------------------------------------------- 运行时 --
def boot(td):
    from core.boot import BootRuntime
    b = BootRuntime(silent=True, saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('LogSystem.enabled = false')
    L.execute('SetTime(1797687600)')
    return b, L


def net_request(L, loop, method, url_expr, params_expr=None, var='__r', frames=1800):
    """走 50_net 的 Net.request 真实往返（HTTP + 签名 + JMForLua 加解密）。

    POST 带 params_expr 时按原版方式用 JMForLua:encrypt(json.encode(...), "FZJH03")
    加密上行 JSON（服务端据正文解参）；GET/无参 POST 传空正文。
    """
    if method == 'post' and params_expr:
        body_lua = 'local __body = JMForLua:encrypt(json.encode(%s), "FZJH03")' % params_expr
    else:
        body_lua = 'local __body = ""'
    code = '''%s = {done = false}
%s
Net.request(%r, %s, nil, __body, 10, function(status, resp, xhr)
  local plain = JMForLua:decrypt(resp)
  local okj, doc = pcall(json.decode, plain)
  %s = {done = true, status = status, ok = okj,
        errcode = okj and doc.errcode or -1,
        errmsg = okj and tostring(doc.errmsg or '') or '',
        data = okj and doc.data or nil}
end)''' % (var, body_lua, method, url_expr, var)
    L.execute(code)
    for _ in range(frames):
        if L.eval(var + '.done') == True:  # noqa: E712
            return True
        loop.tick(1.0 / 60)
        time.sleep(0.003)
    return L.eval(var + '.done') == True  # noqa: E712


def lua_table(L, code):
    from core.storage import lua_to_py
    val = L.execute(code)
    if val is None:
        return {}
    return lua_to_py(val)


def main():
    app = QApplication.instance() or QApplication([])          # noqa: F841
    from ui.panels.black_store_panel import BlackStorePanel
    from ui.panels.pay_panel import PayPanel
    from ui.panels.exchange_panel import ExchangePanel
    from ui.panels.goods_info_panel import GoodsInfoPanel
    from ui.panels.asset_icon import AssetIcons
    from core.loop import MainLoop

    print('== UI-05F 经济长尾 4 屏自检（offscreen）==', flush=True)
    snaps = snapshot_states()
    pre_open = port_open(PORT)
    td = tempfile.TemporaryDirectory(prefix='fz_lt_f_')
    try:
        with QuietServer(PORT):
            b, L = boot(td)
            loop = MainLoop(L)
            L.execute('print = function() end')
            hk = b.handshake()

            # ============================================================
            sec('1. black_store_panel 黑市（货架/购买，真实 127.0.0.1:7900 往返：实扣+入包+幂等）')
            chk('私服握手成功（FZJH03 会话钥登记 ≥1）',
                isinstance(hk, dict) and hk.get('keys_registered', 0) >= 1, hk)
            p = BlackStorePanel(role_handle=b.role)
            chk('黑市面板可打开（offscreen）', (p.show() is None) and p.isVisible())
            icons = AssetIcons()
            pm = icons.icon()
            p.set_icon_pixmap(pm)
            chk('AssetIcons 可用并注入图标 pixmap',
                icons.available() and pm is not None and not p.icon_lbl.pixmap().isNull(),
                (icons.available(), pm is not None))

            # ---- 刷新货架 black_market_store ----
            shelf_calls = []

            def _on_refresh():
                ok = net_request(L, loop, 'get', 'DOMAIN.."black_market_store"', None, '__bm')
                data = lua_table(L, '''
local d = __bm.data or {}
local rows = {}
for i, v in ipairs(d.list or {}) do
  rows[i] = {id=tostring(v.id or ""), itemId=tostring(v.itemId or ""),
             name=tostring(v.name or ""), price=tonumber(v.price) or 0,
             priceUnit=tostring(v.priceUnit or ""), count=tonumber(v.count) or 0,
             discount=tonumber(v.discount) or 0}
end
return {status=__bm.status, errcode=__bm.errcode, rows=rows, n=#rows}
''')
                data['done'] = ok
                shelf_calls.append(data)
                p.set_goods(data.get('rows') or [])
                p.set_currency(wallet_yuanbao() or 0)
                p.set_result('货架已刷新：%d 件' % (data.get('n') or 0))

            p.refresh_requested.connect(_on_refresh)
            p.btn_refresh.click()
            sh = shelf_calls[0] if shelf_calls else {}
            rows = sh.get('rows') or []
            first = rows[0] if rows else {}
            chk('「刷新货架」完成 black_market_store 往返（HTTP 200 + errcode 0 + 商品≥1）',
                len(shelf_calls) == 1 and sh.get('done') is True
                and sh.get('status') == 200 and sh.get('errcode') == 0
                and (sh.get('n') or 0) >= 1,
                (sh.get('status'), sh.get('errcode'), sh.get('n')))
            chk('货架行含原版字段（id/itemId/name/price>0）并回填面板列表/标题',
                bool(first.get('id')) and bool(first.get('itemId')) and bool(first.get('name'))
                and (first.get('price') or 0) > 0 and len(p.goods()) == len(rows)
                and p.list.count() == len(rows)
                and first.get('name', '') in p.list.item(0).text(), first)
            sel = p.select_goods(0)
            chk('选中货架项在详情展示（名称/物品/价格）',
                bool(sel) and sel.get('id') == first.get('id')
                and sel.get('name', '') in p.detail.plain()
                and sel.get('itemId', '') in p.detail.plain()
                and str(first.get('price')) in p.detail.plain(),
                p.detail.plain()[:120])

            # ---- 真实购买 buy_black_goods（加密 JSON 上行 + 实扣 + 入包）----
            ok_top = net_request(L, loop, 'post', 'DOMAIN.."test_chongzhi/4"', None, '__top')
            top = lua_table(L, 'return {status=__top.status, errcode=__top.errcode}')
            chk('购买前余额准备：GM 充值端点 test_chongzhi/4 可达（errcode 0）',
                ok_top is True and top.get('status') == 200 and top.get('errcode') == 0, top)

            goods_id = str(first.get('id'))
            goods_item = str(first.get('itemId'))
            price = int(first.get('price') or 0)
            yuanbao_before = wallet_yuanbao()
            bag_before = int(L.eval('User:getRole():getItemCount("%s")' % goods_item))
            trans_id = 'ui05f_%d' % int(time.time() * 1000)
            buy_body = ('{goodsInfo={{itemId="%s", number=1, price=%d, '
                        'priceUnit="yuanbao", id=%s}}, client_trans_id="%s"}'
                        % (goods_item, price, goods_id, trans_id))
            buys = []

            def _on_buy(gid):
                ok = net_request(L, loop, 'post', 'DOMAIN.."buy_black_goods"', buy_body, '__buy')
                data = lua_table(L, '''
local d = __buy.data or {}
local gl = d.goodsList or {}
local out = {}
for i, v in ipairs(gl) do
  out[i] = {id=tostring(v.id or ""), number=tonumber(v.number) or 0}
end
return {status=__buy.status, errcode=__buy.errcode, goods=out, n=#out}
''')
                data['done'] = ok
                data['gid'] = gid
                data['wallet_after'] = wallet_yuanbao()
                # 原版发货入口：响应 goodsList → fromNetworkGrantGoods
                grant = lua_table(L, '''
local GH = require("app.models.Store.GoodsHelper")
local GR = require("app.models.Store.GrantGoodRequest")
local gl = {}
for i, v in ipairs((__buy.data and __buy.data.goodsList) or {}) do
  table.insert(gl, {id = tostring(v.id), num = v.number})
end
local ok, ret = pcall(function()
  return GH:fromNetworkGrantGoods(User:getRole(), GR:create({goodsList = gl, dataVersion = 2}))
end)
return {ok=ok, n=#gl}
''')
                data['grant_ok'] = grant.get('ok')
                data['bag_after'] = int(L.eval('User:getRole():getItemCount("%s")' % goods_item))
                buys.append(data)
                p.set_currency(data.get('wallet_after') or 0)
                if ok and data.get('errcode') == 0:
                    p.set_result('购买成功：%s ×1，元宝 -%d（余 %s）' % (
                        goods_item, price, data.get('wallet_after')))
                else:
                    p.set_result('购买失败：%s' % data.get('errmsg', ''))

            p.buy_requested.connect(_on_buy)
            p.select_goods(0)
            p.btn_buy.click()
            by = buys[0] if buys else {}
            chk('「购买」按钮发信号 goods_id 并完成 buy_black_goods 往返（HTTP 200 + errcode 0）',
                len(buys) == 1 and by.get('gid') == goods_id and by.get('done') is True
                and by.get('status') == 200 and by.get('errcode') == 0, by)
            chk('响应含真实发货清单 goodsList（≥1）', (by.get('n') or 0) >= 1, by.get('goods'))
            chk('货币实扣：服务端钱包元宝减少 == 商品价（%d）' % price,
                yuanbao_before is not None and by.get('wallet_after') is not None
                and yuanbao_before - by.get('wallet_after') == price,
                '%s -> %s' % (yuanbao_before, by.get('wallet_after')))
            chk('真实入包：响应 goodsList 经 GoodsHelper:fromNetworkGrantGoods → 背包 +%d'
                % (by.get('n') or 0),
                by.get('grant_ok') is True and (by.get('bag_after') or 0) - bag_before >= 1,
                '%s -> %s' % (bag_before, by.get('bag_after')))
            chk('面板回填实扣后余额与购买结果文案',
                str(by.get('wallet_after')) in p.currency_text()
                and '购买成功' in p.result_text()
                and goods_item in p.result_text(), (p.currency_text(), p.result_text()))

            # ---- 幂等重放：同 client_trans_id 不重复扣款 ----
            ok_rp = net_request(L, loop, 'post', 'DOMAIN.."buy_black_goods"', buy_body, '__buy2')
            rp = lua_table(L, 'return {status=__buy2.status, errcode=__buy2.errcode}')
            yuan_replay = wallet_yuanbao()
            p.set_currency(yuan_replay or 0)
            p.set_result('幂等：同交易号重放不重复扣款（余 %s）' % yuan_replay)
            chk('同交易号幂等重放：不再扣款（钱包不变）',
                ok_rp is True and rp.get('status') == 200 and rp.get('errcode') == 0
                and yuan_replay == by.get('wallet_after'),
                (rp, by.get('wallet_after'), yuan_replay))
            chk('幂等结果回填面板（余额不变 + 文案含 幂等/不重复扣款）',
                str(yuan_replay) in p.currency_text()
                and '不重复扣款' in p.result_text(), p.result_text())
            print('  购买：元宝 %s→%s（-%s），背包 %s→%s'
                  % (yuanbao_before, by.get('wallet_after'), price,
                     bag_before, by.get('bag_after')))
            aux('原版 Store/StoreSellBag 模型可 require（本地货架仅辅助）',
                L.execute('local ok1=pcall(require,"app.models.Store.Store");'
                          'local ok2=pcall(require,"app.models.Store.StoreBag.StoreSellBag");'
                          'return ok1 and ok2') is True)
            p.close()

            # ============================================================
            sec('2. pay_panel 充值/钱包（get_yuanbao + get_applestore_list + check_pay_sign 真实往返）')
            p2 = PayPanel(role_handle=b.role)
            chk('充值面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())
            pay_refresh = []

            def _on_pay_refresh():
                ok1 = net_request(L, loop, 'get', 'DOMAIN.."get_yuanbao"', None, '__yb')
                yb = lua_table(L, '''
local d = __yb.data or {}
return {status=__yb.status, errcode=__yb.errcode,
        yuanbao=tonumber(d.yuanbao) or 0}
''')
                # 原版 StoreLayer:refreshYuanBaoNumber：服务端余额写回角色属性
                L.execute('User:setRoleAttr("yuanbao", %d)' % yb.get('yuanbao', 0))
                ok2 = net_request(L, loop, 'get', 'DOMAIN.."get_applestore_list"', None, '__as')
                store = lua_table(L, '''
local d = __as.data or {}
local rows = {}
for i, v in ipairs(d.list or {}) do
  rows[i] = {id=tostring(v.id or ""), name=tostring(v.name or ""),
             dsc=tostring(v.dsc or ""), yuanbao=tonumber(v.yuanbao) or 0,
             real_price=tonumber(v.real_price) or 0, key=tostring(v.key or "")}
end
return {status=__as.status, errcode=__as.errcode,
        store_status=tostring(d.store_status or ""),
        title=tostring(d.title or ""), rows=rows, n=#rows}
''')
                rec = {'yb_done': ok1, 'yb': yb, 'store_done': ok2, 'store': store,
                       'role_yuanbao': int(L.eval('User:getRole():getAttr("yuanbao")') or 0),
                       'wallet_yb': wallet_yuanbao()}
                pay_refresh.append(rec)
                p2.set_wallet({'yuanbao': yb.get('yuanbao', 0)})
                p2.set_products(store.get('rows') or [])
                p2.set_result('钱包与充值档位已刷新：元宝 %s / %d 档'
                              % (yb.get('yuanbao'), store.get('n') or 0))

            p2.refresh_requested.connect(_on_pay_refresh)
            p2.btn_refresh.click()
            pr = pay_refresh[0] if pay_refresh else {}
            ybr = pr.get('yb') or {}
            st = pr.get('store') or {}
            prows = st.get('rows') or []
            pf = prows[0] if prows else {}
            chk('「刷新」完成 get_yuanbao 往返（HTTP 200 + errcode 0）',
                len(pay_refresh) == 1 and pr.get('yb_done') is True
                and ybr.get('status') == 200 and ybr.get('errcode') == 0, ybr)
            chk('get_yuanbao 余额与服务端钱包/角色属性一致（User:setRoleAttr 写回）',
                ybr.get('yuanbao') == pr.get('wallet_yb')
                and pr.get('role_yuanbao') == ybr.get('yuanbao')
                and str(ybr.get('yuanbao')) in p2.wallet_text(),
                (ybr.get('yuanbao'), pr.get('wallet_yb'), pr.get('role_yuanbao'),
                 p2.wallet_text()))
            chk('get_applestore_list 完成往返（store_status=OPEN + 档位≥1 + 字段完整）',
                pr.get('store_done') is True and st.get('status') == 200
                and st.get('errcode') == 0 and st.get('store_status') == 'OPEN'
                and (st.get('n') or 0) >= 1 and bool(pf.get('name'))
                and (pf.get('yuanbao') or 0) > 0 and (pf.get('real_price') or 0) > 0
                and bool(pf.get('key')), (st.get('store_status'), pf))
            chk('充值档位回填面板（列表数=接口条数 + 首行含名称/元宝）',
                len(p2.products()) == len(prows) and p2.list.count() == len(prows)
                and pf.get('name', '') in p2.list.item(0).text()
                and str(pf.get('yuanbao')) in p2.list.item(0).text(), pf)
            selp = p2.select_product(0)
            chk('选中档位详情展示（商品键/元宝）',
                bool(selp) and selp.get('key') == pf.get('key')
                and pf.get('key', '') in p2.detail.plain()
                and str(pf.get('yuanbao')) in p2.detail.plain(),
                p2.detail.plain()[:120])

            # ---- 真实充值 check_pay_sign（服务端短路发放元宝）----
            pay_calls = []
            yb_before = ybr.get('yuanbao')

            def _on_recharge(key):
                ok = net_request(L, loop, 'post', 'DOMAIN.."check_pay_sign"',
                                 '{key="%s"}' % key, '__pay')
                d = lua_table(L, '''
local d = __pay.data or {}
return {status=__pay.status, errcode=__pay.errcode,
        key=tostring(d.key or ""), yuanbao=tonumber(d.yuanbao) or 0,
        balance=tonumber(d.balance) or 0, name=tostring(d.name or "")}
''')
                d['done'] = ok
                d['req_key'] = key
                # 充值后原版刷新钱包（get_yuanbao）+ 写回角色属性
                ok2 = net_request(L, loop, 'get', 'DOMAIN.."get_yuanbao"', None, '__yb2')
                yb2 = lua_table(L, '''
local x = __yb2.data or {}
return {status=__yb2.status, errcode=__yb2.errcode,
        yuanbao=tonumber(x.yuanbao) or 0}
''')
                L.execute('User:setRoleAttr("yuanbao", %d)' % yb2.get('yuanbao', 0))
                d['refresh_done'] = ok2
                d['yb_after'] = yb2
                d['wallet_yb'] = wallet_yuanbao()
                d['role_yb'] = int(L.eval('User:getRole():getAttr("yuanbao")') or 0)
                pay_calls.append(d)
                p2.set_wallet({'yuanbao': yb2.get('yuanbao', 0)})
                if ok and d.get('errcode') == 0:
                    p2.set_result('充值成功：%s +%d 元宝（余额 %s）' % (
                        d.get('name'), d.get('yuanbao'), yb2.get('yuanbao')))
                else:
                    p2.set_result('充值失败：%s' % d.get('errcode'))

            p2.recharge_requested.connect(_on_recharge)
            p2.select_product(0)
            p2.btn_recharge.click()
            pc = pay_calls[0] if pay_calls else {}
            yba = pc.get('yb_after') or {}
            chk('「充值」按钮发信号 product key 并完成 check_pay_sign 往返（HTTP 200 + errcode 0）',
                len(pay_calls) == 1 and pc.get('req_key') == pf.get('key')
                and pc.get('done') is True and pc.get('status') == 200
                and pc.get('errcode') == 0, pc)
            chk('check_pay_sign 真实发放元宝（+%s，balance %s→%s）'
                % (pf.get('yuanbao'), yb_before, yba.get('yuanbao')),
                pc.get('yuanbao') == pf.get('yuanbao')
                and pc.get('balance') == yb_before + pf.get('yuanbao')
                and pc.get('refresh_done') is True and yba.get('status') == 200
                and yba.get('errcode') == 0 and yba.get('yuanbao') == pc.get('balance'),
                (pc.get('yuanbao'), pc.get('balance'), yba))
            chk('充值后余额三方一致（get_yuanbao / wallet.json / 角色 yuanbao 属性）并回填面板',
                pc.get('wallet_yb') == pc.get('balance')
                and pc.get('role_yb') == pc.get('balance')
                and str(pc.get('balance')) in p2.wallet_text(),
                (pc.get('wallet_yb'), pc.get('role_yb'), p2.wallet_text()))
            chk('充值结果文案回填面板（成功 + 档位名 + 余额）',
                '充值成功' in p2.result_text() and pf.get('name', '') in p2.result_text()
                and str(pc.get('balance')) in p2.result_text(), p2.result_text())
            aux('StoreLayer/PayLayer 契约文件存在于原版解密资产',
                os.path.isfile(os.path.join(
                    ROOT, 'apk_official_decrypted', 'assets', 'src', 'app', 'views',
                    'layer', 'StoreLayer', 'PayLayer.lua')))
            p2.close()

            # ============================================================
            sec('3. exchange_panel 活动兑换（周年登录有礼 / 每日充值奖励，真实 127.0.0.1:7900 往返）')
            p3 = ExchangePanel(role_handle=b.role)
            chk('兑换面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())
            ex_refresh = []

            def _on_ex_refresh():
                ok1 = net_request(L, loop, 'get', 'DOMAIN.."get_anniversary_login_list"',
                                  None, '__al')
                login = lua_table(L, '''
local d = __al.data or {}
local rows = {}
for i, v in ipairs(d.list or {}) do
  local parts = {}
  for _, rw in ipairs(v.rewards or {}) do
    parts[#parts+1] = tostring(rw.name or "") .. "×" .. tostring(rw.num or 1)
  end
  rows[i] = {rid=tonumber(v.rid) or 0, day=tonumber(v.day) or 0,
             state=tonumber(v.state) or 0, reward_text=table.concat(parts, "、")}
end
return {status=__al.status, errcode=__al.errcode,
        act_name=tostring(d.act_name or ""), detail_desc=d.detail_desc,
        rows=rows, n=#rows}
''')
                ok2 = net_request(L, loop, 'get',
                                  'DOMAIN.."get_anniversary_reward_list"', None, '__cl')
                charge = lua_table(L, '''
local l = __cl.data or {}
local rows = {}
for i, v in ipairs(l) do
  local rw = (v.reward or {})[1] or {}
  rows[i] = {date=tonumber(v.date) or 0,
             is_received=tonumber(v.is_received) or 0,
             reward_text=tostring(rw.name or "") .. "×" .. tostring(rw.num or rw.number or 1)}
end
return {status=__cl.status, errcode=__cl.errcode, rows=rows, n=#rows}
''')
                desc = login.get('detail_desc')
                if isinstance(desc, list):
                    desc = '\n'.join(str(x) for x in desc)
                ex_refresh.append({'login_done': ok1, 'login': login,
                                   'charge_done': ok2, 'charge': charge})
                p3.set_title(login.get('act_name'), desc or '')
                p3.set_login_rewards(login.get('rows') or [])
                p3.set_charge_rewards(charge.get('rows') or [])
                p3.set_result('活动兑换已刷新：登录有礼 %d 档 / 充值奖励 %d 档'
                              % (login.get('n') or 0, charge.get('n') or 0))

            p3.refresh_requested.connect(_on_ex_refresh)
            p3.btn_refresh.click()
            er = ex_refresh[0] if ex_refresh else {}
            lg = er.get('login') or {}
            cg = er.get('charge') or {}
            lrows = lg.get('rows') or []
            crows = cg.get('rows') or []
            lf = lrows[0] if lrows else {}
            cf = crows[0] if crows else {}
            chk('「刷新」完成 get_anniversary_login_list 往返（HTTP 200 + errcode 0 + 7 档）',
                len(ex_refresh) == 1 and er.get('login_done') is True
                and lg.get('status') == 200 and lg.get('errcode') == 0
                and (lg.get('n') or 0) == 7 and bool(lg.get('act_name'))
                and bool(lf.get('reward_text')), lg)
            chk('登录有礼回填面板（标题含活动名 / 列表 7 行 / 首行「登录第1天」）',
                lg.get('act_name', '') in p3.title_text()
                and len(p3.login_rewards()) == 7 and p3.login_list.count() == 7
                and '登录第1天' in p3.login_list.item(0).text(), p3.title_text())
            chk('「刷新」完成 get_anniversary_reward_list 往返（HTTP 200 + errcode 0 + 15 档）',
                er.get('charge_done') is True and cg.get('status') == 200
                and cg.get('errcode') == 0 and (cg.get('n') or 0) == 15
                and (cf.get('date') or 0) > 0
                and cf.get('is_received') in (0, 1, 2)
                and bool(cf.get('reward_text')), cg)
            chk('每日充值奖励回填面板（列表 15 行 + 标签含 15）',
                len(p3.charge_rewards()) == 15 and p3.charge_list.count() == 15
                and '15' in p3.charge_lbl.text(), p3.charge_lbl.text())
            sell = p3.select_login(0)
            chk('选中登录有礼条目详情展示（第1天/状态/奖励名）',
                bool(sell) and sell.get('rid') == lf.get('rid')
                and '第1天' in p3.detail.plain()
                and '可领取' in p3.detail.plain()
                and lf.get('reward_text', '').split('×')[0] in p3.detail.plain(),
                p3.detail.plain()[:120])

            # ---- 领取登录奖励 get_anniversary_login_reward ----
            claim_calls = []

            def _on_claim(rid):
                ok = net_request(L, loop, 'post', 'DOMAIN.."get_anniversary_login_reward"',
                                 '{rid=%s, is_enough=false, dataVer=5}' % rid, '__ac')
                d = lua_table(L, '''
local x = __ac.data or {}
local r = x.reward or {}
local f = r[1] or {}
return {status=__ac.status, errcode=__ac.errcode, n=#r,
        id=tostring(f.id or ""), num=tonumber(f.num) or 0,
        name=tostring(f.name or ""), type=tonumber(f.type) or 0}
''')
                d['done'] = ok
                d['rid'] = rid
                if ok and d.get('errcode') == 0 and d.get('id'):
                    before = int(L.eval('User:getRole():getItemCount("%s")' % d['id']))
                    # 原版 AnniversaryLoginReward:__doReward：type==1 → role:addItemCount(v.id, v.num)
                    grant = L.execute(
                        'local ok=pcall(function() User:getRole():addItemCount("%s", %d) end);'
                        ' return ok' % (d['id'], int(d.get('num') or 0)))
                    after = int(L.eval('User:getRole():getItemCount("%s")' % d['id']))
                    d.update({'before': before, 'after': after, 'grant_ok': grant})
                claim_calls.append(d)
                # 领后重查列表：该档状态 1→2 并回填面板
                ok2 = net_request(L, loop, 'get',
                                  'DOMAIN.."get_anniversary_login_list"', None, '__al2')
                relist = lua_table(L, '''
local d = __al2.data or {}
local rows = {}
for i, v in ipairs(d.list or {}) do
  local parts = {}
  for _, rw in ipairs(v.rewards or {}) do
    parts[#parts+1] = tostring(rw.name or "") .. "×" .. tostring(rw.num or 1)
  end
  rows[i] = {rid=tonumber(v.rid) or 0, day=tonumber(v.day) or 0,
             state=tonumber(v.state) or 0, reward_text=table.concat(parts, "、")}
end
return {status=__al2.status, errcode=__al2.errcode, rows=rows}
''')
                d['relist_done'] = ok2
                d['relist'] = relist
                if ok and d.get('errcode') == 0:
                    p3.set_login_rewards(relist.get('rows') or [])
                    p3.select_login(0)
                    p3.set_result('领取成功：%s ×%s（奖励物品ID %s）'
                                  % (d.get('name'), d.get('num'), d.get('id')))

            p3.claim_requested.connect(_on_claim)
            p3.select_login(0)
            p3.btn_claim.click()
            cl = claim_calls[0] if claim_calls else {}
            rel = cl.get('relist') or {}
            rel_row = (rel.get('rows') or [{}])[0]
            chk('「领取登录奖励」发信号 rid 并完成 get_anniversary_login_reward 往返'
                '（HTTP 200 + errcode 0 + reward 非空）',
                len(claim_calls) == 1 and cl.get('rid') == str(lf.get('rid'))
                and cl.get('done') is True and cl.get('status') == 200
                and cl.get('errcode') == 0 and (cl.get('n') or 0) >= 1
                and bool(cl.get('id')) and (cl.get('num') or 0) >= 1, cl)
            chk('奖励按原版模型逻辑 role:addItemCount(id,num) 真实入包（%s %s→%s）'
                % (cl.get('id'), cl.get('before'), cl.get('after')),
                cl.get('grant_ok') is True and bool(cl.get('id'))
                and (cl.get('after') or 0) == (cl.get('before') or 0) + (cl.get('num') or 0),
                (cl.get('id'), cl.get('before'), cl.get('after'), cl.get('name')))
            chk('领取后重查列表：该档状态 1→2 并回填面板（已领取）',
                cl.get('relist_done') is True and rel.get('status') == 200
                and rel_row.get('rid') == lf.get('rid') and rel_row.get('state') == 2
                and p3.login_rewards()[0].get('state') == 2
                and '已领取' in p3.login_list.item(0).text(),
                (rel_row, p3.login_list.item(0).text()))
            chk('领取结果文案回填面板（成功 + 奖励名 + 物品ID）',
                '领取成功' in p3.result_text()
                and cl.get('name', '') in p3.result_text()
                and str(cl.get('id')) in p3.result_text(), p3.result_text())

            # 重复领取被服务端拒绝
            ok_again = net_request(L, loop, 'post', 'DOMAIN.."get_anniversary_login_reward"',
                                   '{rid=%s, is_enough=false, dataVer=5}' % lf.get('rid'),
                                   '__ac2')
            again = lua_table(L, '''
return {status=__ac2.status, errcode=__ac2.errcode,
        errmsg=tostring(__ac2.errmsg or "")}
''')
            chk('同档重复领取被服务端拒绝（errcode 1 该奖励已领取）',
                ok_again is True and again.get('status') == 200
                and again.get('errcode') == 1 and '已领取' in again.get('errmsg', ''),
                again)

            # ---- 领取每日充值奖励 get_anniversary_reward ----
            charge_calls = []
            pick = next((i for i, r in enumerate(p3.charge_rewards())
                         if r.get('is_received') == 1), 0)

            def _on_charge_claim(date):
                ok = net_request(L, loop, 'post', 'DOMAIN.."get_anniversary_reward"',
                                 '{list={%s}}' % date, '__acr')
                d = lua_table(L, '''
local x = __acr.data or {}
return {status=__acr.status, errcode=__acr.errcode, val=x["%s"]}
''' % date)
                d['done'] = ok
                d['date'] = str(date)
                ok2 = net_request(L, loop, 'get',
                                  'DOMAIN.."get_anniversary_reward_list"', None, '__cl2')
                relist = lua_table(L, '''
local l = __cl2.data or {}
local rows = {}
for i, v in ipairs(l) do
  local rw = (v.reward or {})[1] or {}
  rows[i] = {date=tonumber(v.date) or 0,
             is_received=tonumber(v.is_received) or 0,
             reward_text=tostring(rw.name or "") .. "×" .. tostring(rw.num or rw.number or 1)}
end
return {status=__cl2.status, errcode=__cl2.errcode, rows=rows}
''')
                d['relist_done'] = ok2
                d['relist'] = relist
                charge_calls.append(d)
                p3.set_charge_rewards(relist.get('rows') or [])
                p3.select_charge(str(date))
                if ok and d.get('errcode') == 0 and str(d.get('val')) == '0':
                    p3.set_result('充值奖励领取成功：%s' % date)

            p3.charge_claim_requested.connect(_on_charge_claim)
            picked = p3.select_charge(pick)
            p3.btn_charge_claim.click()
            cc = charge_calls[0] if charge_calls else {}
            picked_date = str(picked.get('date') if picked else '')
            crow = next((r for r in (cc.get('relist') or {}).get('rows', [])
                         if str(r.get('date')) == picked_date), {})
            chk('「领取充值奖励」完成 get_anniversary_reward 往返'
                '（HTTP 200 + errcode 0 + data[date]=0）',
                len(charge_calls) == 1 and cc.get('done') is True
                and cc.get('date') == picked_date and cc.get('status') == 200
                and cc.get('errcode') == 0 and str(cc.get('val')) == '0', cc)
            chk('领取后重查 get_anniversary_reward_list：该日 is_received 1→2 并回填面板',
                cc.get('relist_done') is True and crow.get('is_received') == 2
                and any(str(r.get('date')) == picked_date and r.get('is_received') == 2
                        for r in p3.charge_rewards())
                and '领取成功' in p3.result_text(), (crow, p3.result_text()))
            aux('AnniversaryLoginReward 模型可 require（模型回调链依赖 YXHelper，本屏真实请求走 Net.request）',
                L.execute('return require("app.models.Action.AnniversaryLoginReward") ~= nil') is True)
            p3.close()

            # ============================================================
            sec('4. goods_info_panel 物品详情（get_goods + GoodsHelper + ItemDescInfo 真实模型）')
            p4 = GoodsInfoPanel(role_handle=b.role)
            chk('物品详情弹窗可打开（offscreen）', (p4.show() is None) and p4.isVisible())
            detail_calls = []

            def _on_detail(goods_id):
                ok = net_request(L, loop, 'get',
                                 'DOMAIN.."get_goods/%s"' % goods_id, None, '__gd')
                g = lua_table(L, '''
local d = __gd.data or {}
return {status=__gd.status, errcode=__gd.errcode, id=tostring(d.id or ""),
        name=tostring(d.name or ""), itemId=tostring(d.itemId or ""),
        price=tonumber(d.price) or 0, dsc1=tostring(d.dsc1 or ""),
        icon=tostring(d.icon or ""), unit=tostring(d.unit or ""),
        itype=tonumber(d.itype) or 0}
''')
                res = lua_table(L, '''
local ok, G = pcall(function()
  return require("app.models.Store.GoodsHelper"):getGoodsResClass("%s")
end)
if not ok then return {ok=false, err=tostring(G)} end
return {ok=true, name=tostring(G:getName() or ""), dsc=tostring(G:getDsc() or ""),
        icon=tostring(G:getIcon() or ""), itemId=tostring(G:getItemId() or "")}
''' % goods_id)
                desc = {}
                if g.get('errcode') == 0 and g.get('itemId'):
                    desc = lua_table(L, '''
local Item = require("app.models.item.Item")
local DI = require("app.models.item.ItemDescInfo")
local item = Item:getItemByKey("%s")
if not item then return {ok=false, reason="no item"} end
if (tonumber(item.protect) or 0) > 0 then
  local ok, info = pcall(function() return DI:getArmorDescInfo(item) end)
  if not ok then return {ok=false, reason=tostring(info)} end
  return {ok=true, kind="armor", name=tostring(info.name or ""),
          protect=tonumber(info.protect) or 0, score=tonumber(info.score) or 0,
          desc=tostring(info.desc or ""), attrs={}}
elseif item.getWeaponDamage ~= nil then
  local ok, info = pcall(function()
    return DI:getNormalWeaponDescInfo(item, false, User:getRole())
  end)
  if not ok then return {ok=false, reason=tostring(info)} end
  local attrs = {}
  for i, a in ipairs(info.attrs or {}) do
    attrs[i] = {name=tostring(a.name or ""), state=tostring(a.state or ""),
                stateDesc=tostring(a.stateDesc or ""), valueDesc=tostring(a.valueDesc or "")}
  end
  return {ok=true, kind="weapon", name=tostring(info.name or ""),
          damage=tonumber(info.damage) or 0, score=tonumber(info.score) or 0,
          desc=tostring(info.desc or ""), attrs=attrs}
end
return {ok=false, reason="not weapon/armor"}
''' % g.get('itemId'))
                detail_calls.append({'gid': goods_id, 'done': ok, 'goods': g,
                                     'res': res, 'desc': desc})
                p4.set_goods(g)
                if desc.get('ok'):
                    p4.set_desc_info(desc)
                    p4.set_result('详情已加载：%s（%s）' % (g.get('name'), desc.get('kind')))
                else:
                    p4.set_result('仅商品信息：%s' % g.get('name'))

            p4.detail_requested.connect(_on_detail)

            # ---- 武器：300161 嬉笑鬼 ----
            p4.set_goods({'id': '300161'})
            p4.btn_detail.click()
            dc = detail_calls[0] if detail_calls else {}
            g = dc.get('goods') or {}
            res = dc.get('res') or {}
            desc = dc.get('desc') or {}
            attrs = desc.get('attrs') or []
            chk('「查询详情」发信号 goods_id=300161 并完成 get_goods/300161 往返'
                '（HTTP 200 + errcode 0 + name/itemId/price/dsc）',
                len(detail_calls) == 1 and dc.get('gid') == '300161'
                and dc.get('done') is True and g.get('status') == 200
                and g.get('errcode') == 0 and bool(g.get('name'))
                and bool(g.get('itemId')) and (g.get('price') or 0) > 0
                and bool(g.get('dsc1')), g)
            chk('原版 GoodsHelper:getGoodsResClass 与接口一致（name/itemId/icon/dsc）',
                res.get('ok') is True and res.get('name') == g.get('name')
                and res.get('itemId') == g.get('itemId')
                and res.get('icon') == g.get('icon') and bool(res.get('dsc')),
                (res, g.get('name'), g.get('itemId')))
            chk('ItemDescInfo:getNormalWeaponDescInfo 真实详情（伤害>0 / 6 条属性 / 【硬度】）',
                desc.get('ok') is True and desc.get('kind') == 'weapon'
                and (desc.get('damage') or 0) > 0 and len(attrs) == 6
                and attrs[0].get('name') == '【硬度】'
                and bool(attrs[0].get('valueDesc')), desc)
            chk('武器详情回填面板（名称/价格/描述/伤害力/属性 6 条）',
                g.get('name', '') in p4.name_text()
                and str(g.get('price')) in p4.price_text()
                and '伤害力+' in p4.detail_text()
                and '【硬度】' in p4.detail_text()
                and p4.attr_count() == 6
                and g.get('dsc1', '')[:10] in p4.detail_text(),
                (p4.name_text(), p4.price_text(), p4.attr_count()))
            chk('结果文案回填（详情已加载 + 商品名）',
                '详情已加载' in p4.result_text()
                and g.get('name', '') in p4.result_text(), p4.result_text())

            # ---- 护具：300195 君莫愁 ----
            p4.set_goods({'id': '300195'})
            p4.btn_detail.click()
            dc2 = detail_calls[1] if len(detail_calls) > 1 else {}
            g2 = dc2.get('goods') or {}
            desc2 = dc2.get('desc') or {}
            chk('护具 300195：get_goods + ItemDescInfo:getArmorDescInfo（保护力/武藏评分>0）',
                len(detail_calls) == 2 and dc2.get('gid') == '300195'
                and g2.get('status') == 200 and g2.get('errcode') == 0
                and desc2.get('ok') is True and desc2.get('kind') == 'armor'
                and (desc2.get('protect') or 0) > 0
                and (desc2.get('score') or 0) > 0, (g2, desc2))
            chk('护具详情回填面板（名称/保护力/武藏评分/描述）',
                g2.get('name', '') in p4.name_text()
                and ('保护力+%s' % desc2.get('protect')) in p4.detail_text()
                and '武藏评分' in p4.detail_text()
                and bool(desc2.get('desc'))
                and desc2.get('desc', '')[:8] in p4.detail_text(),
                (p4.name_text(), p4.detail_text()[:120]))

            close_calls = []
            p4.close_requested.connect(lambda: close_calls.append(1))
            p4.btn_close.click()
            chk('「关闭」按钮发 close_requested 并隐藏弹窗',
                len(close_calls) == 1 and not p4.isVisible(),
                (len(close_calls), p4.isVisible()))
            aux('ItemDescInfo / GoodsHelper 导出方法存在（函数类型检查）',
                L.execute('''local DI=require("app.models.item.ItemDescInfo")
local GH=require("app.models.Store.GoodsHelper")
return type(DI.getNormalWeaponDescInfo)=="function" and type(DI.getArmorDescInfo)=="function"
  and type(GH.getGoodsResClass)=="function"''') is True)

        # ---- 私服退出后：端口释放 + 守卫汇总 ----
        if not pre_open:
            chk('自启私服随探针退出（7900 端口释放）', not port_open(PORT))
        else:
            aux('复用既有 7900 私服（未自启，不校验端口释放）', True)

        sec('5. 网络守卫汇总（仅 127.0.0.1，绝不拨官方 119.23.215.99:9529）')
        guard_works = False
        _before = len(BLOCKED)
        try:
            _check_addr(OFFICIAL)
        except OSError:
            guard_works = True
        finally:
            if len(BLOCKED) > _before:
                BLOCKED.pop()
            if _CONN_LOG and str(_CONN_LOG[-1][0]) == OFFICIAL[0]:
                _CONN_LOG.pop()
        chk('守卫对官方 IP 主动抛错（有效性）', guard_works)
        chk('守卫拦截非本机连接 == 0（运行期）', len(BLOCKED) == 0, BLOCKED[:5])
        distinct = sorted(set(str(h) for h, _ in _CONN_LOG))
        chk('所有连接目标均为本机（127.0.0.1/::1/localhost）',
            bool(distinct) and all(h in ('127.0.0.1', '::1', 'localhost')
                                   for h in distinct), distinct)
        chk('未连接官方 119.23.215.99:9529',
            ('119.23.215.99', 9529) not in _CONN_LOG,
            [x for x in _CONN_LOG if str(x[0]) == OFFICIAL[0]][:3])
    finally:
        restore_states(snaps)
        socket.socket.connect = _ORIG_CONNECT
        socket.create_connection = _ORIG_CREATE
        td.cleanup()

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)), flush=True)
    if FAILS:
        print('FAILED:', FAILS, flush=True)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
