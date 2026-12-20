# -*- coding: utf-8 -*-
"""pc_client/probes/activity/run.py —— MOD-09 活动/商城/钱包/邮件 headless 自检（返工版）

★ 2026-12-20 打回返工（总头 reject）：旧版签到/购买只做「私服契约源码 grep」+
  客户端方法存在性检查，未跑真实行为；商城购买还是手调私有 __updateCurrency(-100)。
  本版改为 **起私服 127.0.0.1:7900（复用 probes/biwu/run.py 的 LocalServer 模式），
  走购买入口/端点往返 + 签到端点往返**，用真实响应驱动客户端模型落账：

  1. 真实购买 1 例：GM 充值保证余额 → buy_black_goods 端点（签名/FZJH03 加密往返）
     → 断言服务端钱包元宝实扣（wallet.json 前后差 == 价格）+ 客户端按响应 goodsList
       经 GoodsHelper:fromNetworkGrantGoods 真入包（背包计数增加）；重复 trans_id 回放不重复扣。
  2. 真实签到 1 例：get_login_reward_list → 选可领 rid → get_login_reward 端点往返
     → 响应 reward 经 fromNetworkGrantGoods 真入账 + 再次列表断言 state 1→2。
  3. 元旦登录 2→5：get_login_yuandan_info → set_login_yuandan_reward 端点往返
     → 奖励入账 + 状态 2→5（REWARD_STATE 1未开始/2未领取/3补领/5已领取）。
  4. 邮件附件 receiveReward、钱包 addAttr 仍是本地原版模型真实行为断言。
  5. 契约 grep / 方法存在性 → **降为辅助**（[辅助] 前缀，不计入失败、不影响 rc）。

硬约束：绝不访问官方 119.23.215.99:9529 —— socket 守卫白名单仅 127.0.0.1/::1/localhost。

状态文件在跑前快照、跑后恢复（同 biwu reset_biwu_state），保证可重复、不污染共享账。

用法：D:/software/python/python pc_client/probes/activity/run.py
"""
from __future__ import annotations

import glob
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT)
sys.path.insert(0, CLIENT)

PORT = 7900
OFFICIAL = ('119.23.215.99', 9529)
FAILS = []
OKS = [0]
AUX = [0]
_CONN_LOG = []        # 所有 connect 目标（证明只连本机）
BLOCKED = []          # 守卫拦截的非本机连接

# ---------------------------------------------------------------- 网络守卫 --
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _check_addr(address):
    host = address[0] if isinstance(address, (tuple, list)) else address
    port = address[1] if isinstance(address, (tuple, list)) and len(address) > 1 else None
    _CONN_LOG.append((str(host), port))
    if str(host) not in ('127.0.0.1', '::1', 'localhost'):
        BLOCKED.append((str(host), port))
        raise OSError('MOD-09 GUARD: blocked non-local connection %s' % (address,))


def _guarded_connect(self, address):
    _check_addr(address)
    return _ORIG_CONNECT(self, address)


def _guarded_create(address, *args, **kwargs):
    _check_addr(address)
    return _ORIG_CREATE(address, *args, **kwargs)


socket.socket.connect = _guarded_connect
socket.create_connection = _guarded_create


def _port_open(port, timeout=1.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(('127.0.0.1', port))
        return True
    except OSError:
        return False
    finally:
        s.close()


class LocalServer:
    """127.0.0.1:PORT 私服：已开就复用，没开临时拉起并跑完关闭（biwu 同款）。"""

    def __init__(self, port=PORT):
        self.port = port
        self.proc = None
        self.log = None

    def __enter__(self):
        if _port_open(self.port):
            print('  [server] reuse 127.0.0.1:%d' % self.port)
            return self
        jh = os.path.join(ROOT, 'jhserver')
        script = os.path.join(jh, 'fz_boot_server.py')
        if not os.path.isfile(script):
            raise RuntimeError('找不到私服脚本: %s' % script)
        self.log = tempfile.TemporaryFile(mode='w+', encoding='utf-8', errors='replace')
        cmd = [sys.executable, 'fz_boot_server.py', '--port', str(self.port),
               '--no-relay', '--no-snapshot']
        self.proc = subprocess.Popen(cmd, cwd=jh, stdout=self.log, stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 30:
            if _port_open(self.port):
                print('  [server] started jhserver 127.0.0.1:%d (%.1fs)'
                      % (self.port, time.time() - t0))
                return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        self.__exit__(None, None, None)
        raise RuntimeError('私服启动失败 127.0.0.1:%d' % self.port)

    def __exit__(self, *exc):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    self.proc.kill()
                    self.proc.wait(timeout=3)
                except Exception:  # noqa: BLE001
                    pass
            self.proc = None
        if self.log is not None:
            try:
                self.log.close()
            except Exception:  # noqa: BLE001
                pass
            self.log = None
        return False


# -------------------------------------------------------------------- 断言 --
def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def aux(label, cond, detail=''):
    """辅助断言（契约 grep / 方法存在性）：不计失败、不影响 rc。"""
    AUX[0] += 1
    print('  [辅助] %s %s%s' % ('OK' if cond else 'note', label,
                                (' — ' + str(detail)) if (detail != '' and not cond) else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


# -------------------------------------------------------------- 状态快照 --
_ROOT_STATE_DIR = os.path.join(ROOT, 'jhserver')
_ROOT_STATE_NAMES = ('wallet.json', 'items_state.json', 'action_festival_state.json',
                     'shop_store_state.json')


def _state_paths():
    base = os.path.join(ROOT, 'jhserver', 'data', 'users')
    out = []
    for p in _ROOT_STATE_NAMES:
        out.extend(glob.glob(os.path.join(base, '*', p)))
        out.extend(glob.glob(os.path.join(base, '*', 'roles', '*', 'state', p)))
    # 根级 legacy 状态文件也纳入（含不存在的候选，便于识别并清理运行期新建的残留）
    for p in _ROOT_STATE_NAMES:
        out.append(os.path.join(_ROOT_STATE_DIR, p))
    return sorted(set(out))


def snapshot_states():
    snap = {}
    for p in _state_paths():
        try:
            snap[p] = open(p, encoding='utf-8').read()
        except OSError:
            snap[p] = None
    return snap


def restore_states(snap):
    for p, text in snap.items():
        try:
            if text is None:
                # 原本不存在：根级 legacy 文件若被运行期新建，收尾时清掉，避免复跑残留
                if os.path.dirname(p) == _ROOT_STATE_DIR and os.path.isfile(p):
                    os.remove(p)
                continue
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        except OSError:
            pass


def reset_login_state():
    """清空签到领取标记，保证可复跑（配合结束恢复）。"""
    paths = glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'roles', '*',
                                   'state', 'action_festival_state.json'))
    for path in paths:
        try:
            st = json.loads(open(path, encoding='utf-8').read())
            st.setdefault('login', {})['got'] = {}
            st.setdefault('yuandan', {})['got'] = {}
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(st, f, ensure_ascii=False)
        except Exception:  # noqa: BLE001
            pass


def wallet_yuanbao():
    paths = glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'wallet.json'))
    for p in paths:
        try:
            d = json.loads(open(p, encoding='utf-8').read())
            cur = d.get('currencies', {})
            v = cur.get('yuanbao', 0)
            if isinstance(v, dict):
                v = v.get('value', v.get('num', 0))
            return int(v)
        except Exception:  # noqa: BLE001
            continue
    return None


def read_contract(name):
    p = os.path.join(ROOT, 'jhserver', 'fz_api', name + '.py')
    return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''


# ------------------------------------------------------------------ 运行时 --
def make_runtime(silent=True):
    from core.boot import BootRuntime
    from core.loop import MainLoop
    b = BootRuntime(silent=silent)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()
    # 已知无头缺口：LogSystem 全局 + PopText 静默（见 mod_activity.lua）
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('LogSystem.enabled = false')
    g.PopText = lambda *a: None
    g.PopYuanBaoBuyItemLayer = lambda *a: None
    L.execute('SetTime(1700000000)')  # WEB_TIME 坑：Definition 重置 0
    return b, L, MainLoop(L)


def net_request(L, loop, method, url, body, var='__r', timeout_frames=1500):
    """走 50_net 的 Net.request（真实 HTTP + 签名 + JMForLua 加解密），pump 到回调。"""
    L.execute('''%s = {done = false}
Net.request(%r, %s, nil, %r, 10, function(status, body, xhr)
  local plain = JMForLua:decrypt(body)
  local okj, doc = pcall(json.decode, plain)
  %s = {done = true, status = status, ok = okj,
        errcode = okj and doc.errcode or -1,
        errmsg = okj and tostring(doc.errmsg or '') or '',
        data = okj and doc.data or nil, plain = tostring(plain)}
end)''' % (var, method, url, body, var))
    for _ in range(timeout_frames):
        if L.eval(var + '.done') == True:  # noqa: E712
            return True
        loop.tick(1.0 / 60)
        time.sleep(0.003)
    return L.eval(var + '.done') == True  # noqa: E712


def enc_body(L, table_expr):
    """Lua 侧把 table 编成 FZJH03 JHHU 密文串，返回给 Net.request 做真实 POST body。"""
    return L.eval('JMForLua:encrypt(json.encode(%s), "FZJH03")' % table_expr)


def main():
    from core.boot import BootRuntime  # noqa: F401  提前触发依赖检查
    print('=== MOD-09 活动/商城/钱包/邮件 headless 自检（返工版·真实端点往返） ===')

    snap = snapshot_states()
    try:
      with LocalServer(PORT):
        b, L, loop = make_runtime()

        def ev(code):
            """表达式优先（L.eval），语句块回退（L.execute）。"""
            try:
                return L.eval(code)
            except Exception:  # noqa: BLE001
                return L.execute(code)

        # -------------------------------------------------------- 1 守卫 --
        sec('1. 私服 7900 + 网络守卫（绝不拨官方）')
        chk('DOMAIN 指向私服 127.0.0.1:7900',
            ev('DOMAIN') == 'http://127.0.0.1:7900/api/v5/', ev('DOMAIN'))
        chk('PC_NET_ROOT 指向私服',
            ev('PC_NET_ROOT') == 'http://127.0.0.1:7900/', ev('PC_NET_ROOT'))
        hk = b.handshake()
        chk('exchange_publickey 握手（会话钥登记）', hk.get('keys_registered', 0) >= 1, hk)

        # ------------------------------------------- 2 真实购买（端点往返）--
        sec('2. 真实购买 1 例（buy_black_goods 端点往返 → 货币实扣 + 入包）')
        # GM 充值保证余额（真实端点）
        ok = net_request(L, loop, 'post', 'DOMAIN.."test_chongzhi/4"', '', '__top')
        chk('GM 充值端点可达（test_chongzhi/4）', ok and L.eval('__top.errcode') == 0,
            ev('return __top.errcode, __top.errmsg'))
        # 取黑市货架第一件真商品（id/itemId/price）
        ok = net_request(L, loop, 'get', 'DOMAIN.."black_market_store"', '', '__bm')
        chk('黑市货架端点可达（black_market_store）', ok and L.eval('__bm.errcode') == 0,
            ev('return __bm.errcode, __bm.errmsg'))
        goods_id = ev('local l=__bm.data and __bm.data.list; return l and tostring(l[1].id) or nil')
        goods_item = ev('local l=__bm.data and __bm.data.list; return l and l[1].itemId or nil')
        price = ev('local l=__bm.data and __bm.data.list; return l and tonumber(l[1].price) or nil')
        chk('货架返回可购真商品（id/itemId/price）',
            bool(goods_id) and bool(goods_item) and isinstance(price, (int, float)) and price > 0,
            (goods_id, goods_item, price))
        print('  商品 id=%s itemId=%s price=%s' % (goods_id, goods_item, price))

        yuanbao_before = wallet_yuanbao()
        before_item = int(ev('User:getRole():getItemCount("%s")' % goods_item))
        # 唯一交易号（避免历史回放干扰）
        trans_id = 'p09_%d' % int(time.time() * 1000)
        body = enc_body(L, '{goodsInfo={{itemId="%s",number=1,price=%d,priceUnit="yuanbao",id=%s}},'
                           'client_trans_id="%s"}' % (goods_id, int(price), goods_id, trans_id))
        ok = net_request(L, loop, 'post', 'DOMAIN.."buy_black_goods"', body, '__buy')
        buy_code = ev('return __buy.status, __buy.errcode')
        chk('buy_black_goods 端点往返（HTTP 200 + errcode 0）',
            ok and buy_code[0] == 200 and buy_code[1] == 0, buy_code)
        n_granted = ev('local d=__buy.data; return d and d.goodsList and #d.goodsList or 0')
        chk('响应含真实发货清单 goodsList（≥1）',
            isinstance(n_granted, (int, float)) and n_granted >= 1, n_granted)
        # 货币实扣：服务端钱包前后差 == 价格
        yuanbao_after = wallet_yuanbao()
        chk('货币实扣：服务端钱包元宝减少 == 商品价',
            yuanbao_before is not None and yuanbao_after is not None and
            yuanbao_before - yuanbao_after == int(price),
            '%s -> %s（应扣 %s）' % (yuanbao_before, yuanbao_after, price))
        # 入包：按真实响应 goodsList 走客户端原版发货入口
        grant = ev('''
local GH = require("app.models.Store.GoodsHelper")
local GR = require("app.models.Store.GrantGoodRequest")
local gl = {}
for i, v in ipairs(__buy.data.goodsList) do
  table.insert(gl, {id = tostring(v.id), num = v.number})
end
local ok, ret = pcall(function()
  return GH:fromNetworkGrantGoods(User:getRole(), GR:create({goodsList = gl, dataVersion = 2}))
end)
return ok, #gl
''')
        after_item = int(ev('User:getRole():getItemCount("%s")' % goods_item))
        chk('真实入包：响应 goodsList 经 fromNetworkGrantGoods → 背包 +%d' % int(n_granted),
            grant[0] is True and after_item - before_item >= 1,
            '%s -> %s（grant=%s）' % (before_item, after_item, grant))
        # 幂等：同 trans_id 重放，不重复扣款
        ok2 = net_request(L, loop, 'post', 'DOMAIN.."buy_black_goods"', body, '__buy2')
        yuanbao_replay = wallet_yuanbao()
        chk('重复交易回放：不再扣款',
            ok2 and L.eval('__buy2.errcode') == 0 and yuanbao_replay == yuanbao_after,
            '%s vs %s' % (yuanbao_after, yuanbao_replay))
        print('  购买：元宝 %s→%s（-%s），背包 %s→%s'
              % (yuanbao_before, yuanbao_after, price, before_item, after_item))

        # --------------------------------------- 3 真实签到（get_login_reward）--
        sec('3. 真实签到 1 例（get_login_reward 端点往返 → 奖励入账 + state 1→2）')
        reset_login_state()
        ok = net_request(L, loop, 'get', 'DOMAIN.."get_login_reward_list"', '', '__lr')
        chk('get_login_reward_list 端点可达', ok and L.eval('__lr.errcode') == 0,
            ev('return __lr.errcode, __lr.errmsg'))
        rid = ev('local d=__lr.data and __lr.data.list; '
                 'for _,p in ipairs(d or {}) do for _,r in ipairs(p.daily_reward or {}) do '
                 'if r.state==1 then return tonumber(r.rid) end end end return nil')
        chk('列表存在可领取档（state==1，含 rid）',
            isinstance(rid, (int, float)) and rid > 0, rid)
        rw_id = ev('local d=__lr.data.list; for _,p in ipairs(d) do for _,r in ipairs(p.daily_reward or {}) '
                   'do if r.rid==%d then return tostring(r.reward[1].id) end end end return nil' % int(rid))
        rw_item = ev('local ok,G=pcall(function() return require("app.models.Store.GoodsHelper")'
                     ':getGoodsResClass("%s") end); if not ok then return nil end; return G:getItemId()' % rw_id)
        rw_num = ev('local d=__lr.data.list; for _,p in ipairs(d) do for _,r in ipairs(p.daily_reward or {}) '
                    'do if r.rid==%d then return tonumber(r.reward[1].num) end end end return nil' % int(rid))
        sign_before = int(ev('User:getRole():getItemCount("%s")' % rw_item))
        state_before = ev('local d=__lr.data.list; for _,p in ipairs(d) do for _,r in ipairs(p.daily_reward or {}) '
                          'do if r.rid==%d then return tonumber(r.state) end end end return nil' % int(rid))
        body = enc_body(L, '{activityId=1, rid=%d, isEmail=false, dataVer=1, currencyVersion=0}'
                        % int(rid))
        ok = net_request(L, loop, 'post', 'DOMAIN.."get_login_reward"', body, '__sg')
        sg_code = ev('return __sg.status, __sg.errcode')
        chk('get_login_reward 端点往返（HTTP 200 + errcode 0）',
            ok and sg_code[0] == 200 and sg_code[1] == 0, (sg_code, ev('__sg.errmsg')))
        grant = ev('''
local GH = require("app.models.Store.GoodsHelper")
local GR = require("app.models.Store.GrantGoodRequest")
local d = __sg.data
if not (d and d.reward) then return false, 0 end
local ok = pcall(function()
  return GH:fromNetworkGrantGoods(User:getRole(),
    GR:create({goodsList = d.reward, dataVersion = d.dataVer, currencyVersion = d.currencyVersion}))
end)
return ok, #d.reward
''')
        sign_after = int(ev('User:getRole():getItemCount("%s")' % rw_item))
        chk('奖励入账：响应 reward 经 fromNetworkGrantGoods → 背包 +%s' % rw_num,
            grant[0] is True and sign_after - sign_before >= int(rw_num or 1),
            '%s -> %s（grant=%s）' % (sign_before, sign_after, grant))
        # state 1→2：再查列表确认该 rid 已领
        ok = net_request(L, loop, 'get', 'DOMAIN.."get_login_reward_list"', '', '__lr2')
        state_after = ev('local d=__lr2.data.list; for _,p in ipairs(d) do for _,r in ipairs(p.daily_reward or {}) '
                         'do if r.rid==%d then return tonumber(r.state) end end end return nil' % int(rid))
        chk('签到状态落盘：列表 state %s→2' % state_before,
            ok and state_before == 1 and state_after == 2,
            '%s -> %s' % (state_before, state_after))
        print('  签到：rid=%s %s×%s，背包 %s→%s，state %s→%s'
              % (rid, rw_item, rw_num, sign_before, sign_after, state_before, state_after))

        # ------------------------------------------- 4 元旦登录 2→5（端点往返）--
        sec('4. 元旦登录 2→5（set_login_yuandan_reward 端点往返 → 奖励入账 + state 2→5）')
        ok = net_request(L, loop, 'get', 'DOMAIN.."get_login_yuandan_info"', '', '__yd')
        chk('get_login_yuandan_info 端点可达', ok and L.eval('__yd.errcode') == 0,
            ev('return __yd.errcode, __yd.errmsg'))
        yd_key = ev('local r=__yd.data and __yd.data.relist; return r and r[1].rewards[1].key or nil')
        yd_state0 = ev('local r=__yd.data and __yd.data.relist; return r and tonumber(r[1].state) or nil')
        yd_before = int(ev('User:getRole():getItemCount("%s")' % yd_key))
        body = enc_body(L, '{rewardId=1}')
        ok = net_request(L, loop, 'post', 'DOMAIN.."set_login_yuandan_reward"', body, '__yr')
        chk('set_login_yuandan_reward 端点往返（HTTP 200 + errcode 0）',
            ok and ev('return __yr.status') == 200 and L.eval('__yr.errcode') == 0,
            ev('return __yr.errcode, __yr.errmsg'))
        # 真实客户端按 type/key/value 直发（LoginRewardLayer）
        ev('local r=__yr.data.reward[1]; User:getRole():addItemCount(r.key, r.value)')
        yd_after = int(ev('User:getRole():getItemCount("%s")' % yd_key))
        chk('元旦奖励入账：响应 key/value → 背包 +1', yd_after - yd_before >= 1,
            '%s -> %s' % (yd_before, yd_after))
        ok = net_request(L, loop, 'get', 'DOMAIN.."get_login_yuandan_info"', '', '__yd2')
        yd_state1 = ev('local r=__yd2.data and __yd2.data.relist; return r and tonumber(r[1].state) or nil')
        chk('元旦状态落盘：state %s→5' % yd_state0,
            ok and yd_state0 == 2 and yd_state1 == 5,
            '%s -> %s' % (yd_state0, yd_state1))
        print('  元旦：%s 背包 %s→%s，state %s→%s'
              % (yd_key, yd_before, yd_after, yd_state0, yd_state1))

        # ------------------------------------- 5 邮件附件 / 钱包（本地原版行为）--
        sec('5. 邮件附件 + 钱包（本地原版模型真实行为）')
        mail_before_item = int(ev('User:getRole():getItemCount("dabuwan")'))
        mail_before_money = int(ev('User:getRole():getAttr("money")'))
        ev('''
local M = require("app.models.MailBox.MailBoxModel")
__mail = M:create(User:getRole())
__mail_ok, __mail_err = pcall(function()
  __mail:receiveReward({
    loc_items={{id="dabuwan", num=5}}, loc_attrs={{id="money", num=200}},
    net_items={}, net_attrs={}, new_currencys={}, title_items={}
  })
end)
''')
        mail_after_item = int(ev('User:getRole():getItemCount("dabuwan")'))
        mail_after_money = int(ev('User:getRole():getAttr("money")'))
        chk('领邮件附件入包（+5 大补丸）', L.eval('__mail_ok') is True and mail_after_item - mail_before_item == 5,
            '%s -> %s' % (mail_before_item, mail_after_item))
        chk('领邮件附件货币（+200）', mail_after_money - mail_before_money == 200,
            '%s -> %s' % (mail_before_money, mail_after_money))
        w0 = int(ev('User:getRole():getAttr("money")'))
        ev('User:getRole():addAttr("money", 500)')
        chk('钱包碎银 +500', int(ev('User:getRole():getAttr("money")')) - w0 == 500)

        # ------------------------------------------------- 6 辅助（契约 grep）--
        sec('6. 辅助断言（契约 grep / 方法存在性 —— 不计失败、不影响 rc）')
        fest = read_contract('action_festival')
        aux('get_login_reward 契约存在', 'get_login_reward' in fest)
        aux('签到 REWARD_STATE 1/2/3/5 契约', 'REWARD_STATE' in fest and '已领取' in fest)
        shop = read_contract('shop_store')
        for ep in ('get_jhms_desc', 'get_jhms_reward', 'buy_goods_3'):
            aux('商城端点 %s 契约存在' % ep, ep in shop)
        aux('月卡字段 title_status/title_receive_per_day 契约',
            'title_status' in shop and 'title_receive_per_day' in shop)
        acts = read_contract('activities')
        aux('活动 get_daily_task_reward 契约', 'get_daily_task_reward' in acts)
        aux('商城限购字段 limitBoughtCount/buyLimit 契约',
            'limitBoughtCount' in shop or 'buyLimit' in shop)
        wallet = read_contract('wallet')
        aux('wallet 单一真源 currencies 契约', 'currencies' in wallet)
        aux('items_currency 币种定义 yuanbao/money 契约',
            'yuanbao' in read_contract('items_currency'))
        aux('客户端 BaiDuanGe 模型可 require + doReward 方法',
            ev('local ok,m=pcall(require,"app.models.Action.BaiDuanGe"); '
               'return ok and type(m.doReward)=="function"') is True)

        # ------------------------------------------------ 7 守卫汇总 --
        sec('7. 全程仅 127.0.0.1:7900（守卫汇总）')
        guard_works = False
        before = len(BLOCKED)
        try:
            _check_addr(OFFICIAL)
        except OSError:
            guard_works = True
        finally:
            if len(BLOCKED) > before:
                BLOCKED.pop()
            if _CONN_LOG and _CONN_LOG[-1][0] == OFFICIAL[0]:
                _CONN_LOG.pop()
        chk('守卫对官方 IP 主动抛错（有效性）', guard_works)
        chk('守卫拦截非本机连接 == 0（运行期）', len(BLOCKED) == 0, BLOCKED[:5])
        distinct = sorted(set(h for h, _ in _CONN_LOG))
        chk('所有连接目标均为本机', all(h in ('127.0.0.1', '::1', 'localhost') for h in distinct), distinct)
        chk('未连接官方 119.23.215.99:9529', ('119.23.215.99', 9529) not in _CONN_LOG)
        print('  连接目标: %s（共 %d 次 connect）' % (distinct, len(_CONN_LOG)))

    finally:
      restore_states(snap)
      socket.socket.connect = _ORIG_CONNECT
      socket.create_connection = _ORIG_CREATE

    print('\nRESULT: %s（%d 项核心断言通过 / %d 失败；辅助 %d 项）'
          % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS), AUX[0]))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
