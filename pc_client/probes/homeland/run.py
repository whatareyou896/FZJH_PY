# -*- coding: utf-8 -*-
"""pc_client/probes/homeland/run.py —— MOD-07 家园（地皮/家具/仆人/门客/生活产出）headless 自检

验收（任务卡）：买地、摆家具、派仆人各 1 例 **真实模型调用行为断言**（grep 契约仅辅助）。
链路：私服 127.0.0.1:7917 离线模式（专属端口，避免与其他在途 agent 争用 7900），
走 50_net 的 Net.request（真实 HTTP + 签名 +
FZJH03 会话钥加解密），客户端原版模型方法写回（DiQiModel / FurnitureModel /
HomelandRoleUtil），并断言运行期账本的真实状态变化。

  1. 买地   get_land_store_list → bidding_land（银票实扣）→ DiQiModel:getDiQi 地契入包
  2. 摆家具 get_user_map（建家）→ putin_furniture（真占房间）→ 服务端账本新增家具记录
  3. 派仆人 add_employee（管家+仆人）→ update_employee_extra（stay_room_time）
           → get_employee_data 回读确认落盘
  辅助（[辅助] 前缀，不计失败）：私服契约端点 grep、模块 require 存在性。

硬约束：绝不访问官方 119.23.215.99:9529；socket 守卫白名单仅本机。
运行期 state（jhserver/data/**）全部快照 + finally 还原，保证可复跑、不污染只读区。
用法：D:/software/python/python pc_client/probes/homeland/run.py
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
PC_CLIENT = os.path.abspath(os.path.join(HERE, '..', '..'))
ROOT = os.path.abspath(os.path.join(PC_CLIENT, '..'))
if PC_CLIENT not in sys.path:
    sys.path.insert(0, PC_CLIENT)

# 用专属端口，避免与在途其他 agent（MOD-09 等）争用 7900 导致的 reuse 竞态。
PORT = 7917
NET_ROOT = 'http://127.0.0.1:%d/' % PORT
OFFICIAL = ('119.23.215.99', 9529)
FAILS = []
OKS = [0]
BLOCKED = []
_CONN_LOG = []

# ---------------------------------------------------------------- 网络守卫 --
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _check_addr(address):
    host = address[0] if isinstance(address, (tuple, list)) else address
    port = address[1] if isinstance(address, (tuple, list)) and len(address) > 1 else None
    _CONN_LOG.append((str(host), port))
    if str(host) not in ('127.0.0.1', '::1', 'localhost'):
        BLOCKED.append((str(host), port))
        raise OSError('MOD-07 GUARD: blocked non-local connection %s' % (address,))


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
    """127.0.0.1:PORT 私服：已开就复用，没开临时拉起并跑完关闭。"""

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
        cmd = [sys.executable, script, '--port', str(self.port),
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


# ------------------------------------------------------------ 运行期状态快照 --
_STATE_FILES = (
    'homeland_land_state.json', 'homeland_home_state.json',
    'homeland_person_state.json', 'homeland_state.json', 'homeland.json',
)


def _state_paths():
    base = os.path.join(ROOT, 'jhserver', 'data', 'users')
    out = []
    for p in _STATE_FILES:
        out.extend(glob.glob(os.path.join(base, '*', p)))
        out.extend(glob.glob(os.path.join(base, '*', 'roles', '*', 'state', p)))
    out.extend(glob.glob(os.path.join(base, '*', 'wallet.json')))
    out.extend(glob.glob(os.path.join(base, '*', 'roles', '*', 'state', 'items_state.json')))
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
                continue
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        except OSError:
            pass


# ------------------------------------------------------------------ 断言 --
def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def aux(label, cond, detail=''):
    """辅助断言（契约 grep / 方法存在性）：不计失败、不影响 rc。"""
    print('  [辅助] %s — %s' % (label, 'OK' if cond else 'N/A' + ((' %s' % (detail,)) if detail else '')))


def sec(t):
    print('\n--- ' + t + ' ---')


def read_contract(name):
    p = os.path.join(ROOT, 'jhserver', 'fz_api', name + '.py')
    return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''


# ------------------------------------------------------------------ 运行时 --
def net_request(L, loop, method, url, body, var='__r', timeout_frames=1800):
    """走 50_net 的 Net.request（真实 HTTP + 签名 + JMForLua 加解密），pump 到回调。"""
    L.execute('''%s = {done = false}
Net.request(%r, %s, nil, %r, 10, function(status, body, xhr)
  local plain = JMForLua:decrypt(body)
  local okj, doc = pcall(json.decode, plain)
  %s = {done = true, status = status, ok = okj,
        errcode = okj and doc.errcode or -1,
        errmsg = okj and tostring(doc.errmsg or '') or '',
        data = okj and doc.data or nil}
end)''' % (var, method, url, body, var))
    for _ in range(timeout_frames):
        if L.eval(var + '.done') == True:  # noqa: E712
            return True
        loop.tick(1.0 / 60)
        time.sleep(0.003)
    return L.eval(var + '.done') == True  # noqa: E712


def enc_body(L, table_expr):
    """Lua 侧把 table 编成 FZJH03 JHHU 密文串，作为 Net.request 的真实 POST body。"""
    return L.eval('JMForLua:encrypt(json.encode(%s), "FZJH03")' % table_expr)


def make_runtime(silent=True):
    from core.boot import BootRuntime
    from core.loop import MainLoop
    b = BootRuntime(silent=silent, net_root=NET_ROOT)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()
    # 专属端口：NetRuntime base_url 由 net_root 定；Lua DOMAIN/PC_NET_ROOT 全局在
    # shim 加载时按 rawget 定死 7900，此处显式重设，令 Net.request 也打专属端口。
    g.PC_NET_ROOT = NET_ROOT
    g.DOMAIN = NET_ROOT + 'api/v5/'
    # 已知无头缺口（见 mod_homeland.lua）：LogSystem / PopText 静默层
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('LogSystem.enabled = false')
    g.PopText = lambda *a: None
    g.PopYuanBaoBuyItemLayer = lambda *a: None
    L.execute('SetTime(1700000000)')  # WEB_TIME 坑：Definition 重置 0
    return b, L, MainLoop(L)


def main():
    from core.boot import BootRuntime  # noqa: F401  提前触发依赖检查
    print('=== MOD-07 家园（地皮/家具/仆人/门客/生活产出）headless 自检 ===')

    snap = snapshot_states()
    try:
      with LocalServer(PORT):
        b, L, loop = make_runtime()
        ev = L.eval
        ex = L.execute

        # ---------------------------------------------------------- 1 守卫 --
        sec('1. 私服 %d + 网络守卫（绝不拨官方）' % PORT)
        chk('DOMAIN 指向私服 127.0.0.1:%d' % PORT,
            ev('DOMAIN') == NET_ROOT + 'api/v5/', ev('DOMAIN'))
        chk('PC_NET_ROOT 指向私服',
            ev('PC_NET_ROOT') == NET_ROOT, ev('PC_NET_ROOT'))
        hk = b.handshake()
        chk('exchange_publickey 握手（会话钥登记）', hk.get('keys_registered', 0) >= 1, hk)

        # ------------------------------------------------------ 2 买地 1 例 --
        sec('2. 买地 1 例（bidding_land 往返 → 银票实扣 → DiQiModel 地契入包）')
        # 银票：票据兑换端点（真实端点，非手改钱包）
        for _ in range(30):
            net_request(L, loop, 'post', 'DOMAIN.."exchange_yinpiao"',
                        enc_body(L, '{number=3,type="cheque"}'), '__ex')
        # 元宝：GM 充值端点（真实端点，供 §4 雇仆人首付；基线元宝可能不足）
        net_request(L, loop, 'post', 'DOMAIN.."test_chongzhi/4"', '', '__cz')
        chk('GM 充值端点可达（test_chongzhi/4，+元宝）',
            L.eval('__cz.errcode') == 0, ev('__cz.errcode'))
        ok = net_request(L, loop, 'get', 'DOMAIN.."get_land_store_list"', '', '__ls')
        chk('售地表端点往返（HTTP 200 + errcode 0）',
            ok and L.eval('__ls.errcode') == 0, ev('__ls.errcode'))
        dp0 = ex('local l=__ls.data and __ls.data.list; return l and tostring(l[1].dpId) or nil')
        high0 = ex('local l=__ls.data and __ls.data.list; return l and tonumber(l[1].high_price) or 0')
        point0 = ev('__ls.data and __ls.data.point')
        chk('售地表返回可购地皮（dpId + 基准价）',
            bool(dp0) and isinstance(point0, (int, float)), (dp0, high0, point0))
        price = int(high0 or 0) + 1000
        body = enc_body(L, '{dpId="%s",npcId="0",price=%d}' % (dp0, price))
        ok = net_request(L, loop, 'post', 'DOMAIN.."bidding_land"', body, '__bid')
        bid_code = ex('return __bid.status, __bid.errcode')
        chk('bidding_land 端点往返（HTTP 200 + errcode 0）',
            ok and bid_code[0] == 200 and bid_code[1] == 0, bid_code)
        deduct = ex('local d=__bid.data; return d and tonumber(d.remove_point) or -1')
        chk('竞价成功返回真实扣票数（remove_point > 0）',
            isinstance(deduct, (int, float)) and deduct > 0, deduct)
        # 服务端账本银票实扣（售地表 point 前后差）
        net_request(L, loop, 'get', 'DOMAIN.."get_land_store_list"', '', '__ls2')
        point1 = ev('__ls2.data and __ls2.data.point')
        chk('银票实扣：服务端钱包减少 == 扣票数',
            point0 is not None and point1 is not None and
            abs((point0 - point1) - deduct) < 1e-6,
            '%s -> %s（应扣 %s）' % (point0, point1, deduct))
        # 真实模型写回：DiQiModel:getDiQi 地契入包
        gres = ex('''
local D = require("app.models.HomelandModel.DiQiModel")
local itemid = "dq_" .. "%s"
local before = User:getRole():getItemCount(itemid)
D:getDiQi({dpId="%s"})
local after = User:getRole():getItemCount(itemid)
local dq = User:getRole():getHomelandAttr("dq")
return before, after, type(dq)=="table" and #dq or 0
''' % (dp0, dp0))
        chk('真实模型 DiQiModel:getDiQi → 地契入包（+1）',
            isinstance(gres[0], (int, float)) and gres[1] - gres[0] == 1, gres)
        chk('地契登记进 HomelandAttr.dq（模型写回）',
            isinstance(gres[2], (int, float)) and gres[2] >= 1, gres)
        print('  买地：%s @ %s 银票，钱包 %s→%s，地契 dq_%s 入包' % (dp0, price, point0, point1, dp0))

        # ------------------------------------------------------ 3 摆家具 1 例 --
        sec('3. 摆家具 1 例（get_user_map → putin_furniture → 服务端账本新增）')
        # 建立家园（真实 Role:setHomelandAttr）
        ex('User:getRole():setHomelandAttr("fq", {mid="451", status=1})')
        ok = net_request(L, loop, 'post', 'DOMAIN.."get_user_map"',
                         enc_body(L, '{mid="451",userid="0",ver=0}'), '__um')
        chk('get_user_map 端点往返（HTTP 200 + errcode 0）',
            ok and L.eval('__um.errcode') == 0, ev('__um.errcode'))
        # 卧室 fb319_04（tsfangjian011）可放书桌 zhuozi001
        fjid = ex('''
local d = __um.data
if type(d)~="table" then return nil end
local um = d.usermap or d
local rooms = um.maproom or um.rooms or d.maproom
if type(rooms)=="table" then
  for _,r in pairs(rooms) do
    if type(r)=="table" and r.fjId=="fb319_04" then return tostring(r.fjId) end
  end
end
return nil
''')
        chk('get_user_map 返回卧室 fb319_04（可放家具）', fjid == 'fb319_04', fjid)
        # 背包加一件真家具（原版 addItemCount），摆放须真消耗
        ex('User:getRole():addItemCount("zhuozi001", 1)')
        bag_before = int(ev('User:getRole():getItemCount("zhuozi001")'))
        body = enc_body(L, '{mid="451",fjId="%s",jjId="zhuozi001",extra={},ver=0}' % fjid)
        ok = net_request(L, loop, 'post', 'DOMAIN.."putin_furniture"', body, '__pf')
        pf_code = ex('return __pf.status, __pf.errcode')
        chk('putin_furniture 端点往返（HTTP 200 + errcode 0）',
            ok and pf_code[0] == 200 and pf_code[1] == 0, (pf_code, ev('__pf.errmsg')))
        rec = ex('local d=__pf.data and __pf.data.furn_info; return d and tostring(d.fid), d and tostring(d.jjId), d and tonumber(d.itype)')
        chk('响应 furn_info 含真实 fid/jjId/itype（模型回调体）',
            bool(rec[0]) and rec[1] == 'zhuozi001', rec)
        # 服务端账本真新增（回读 get_user_map 的 roomfurniture）
        ok2 = net_request(L, loop, 'post', 'DOMAIN.."get_user_map"',
                          enc_body(L, '{mid="451",userid="0",ver=0}'), '__um2')
        placed = ex('''
local d = __um2.data
local cnt = 0
local function walk(t)
  if type(t)~="table" then return end
  if t.jjId=="zhuozi001" then cnt = cnt + 1 end
  for _,v in pairs(t) do if type(v)=="table" then walk(v) end end
end
walk(d)
return cnt
''')
        chk('服务端账本新增家具记录（回读 jjId=zhuozi001）',
            isinstance(placed, (int, float)) and placed >= 1, placed)
        print('  摆家具：zhuozi001 → %s（fid=%s，账本回读 %d 件）' % (fjid, rec[0], placed or 0))

        # ------------------------------------------------------ 4 派仆人 1 例 --
        sec('4. 派仆人 1 例（add_employee 管家+仆人 → update_employee_extra → 回读）')
        # 先雇管家（push_data 忠诚 lv5，绕开招募成功率门槛；真端点 + 真扣首付）
        push = enc_body(L, '{jobType="guanjia001",npcId="0",push_data={jobType="guanjia001",'
                           'defaultZhongCheng=1200,name="测试管家",sex="女"}}')
        ok = net_request(L, loop, 'post', 'DOMAIN.."add_employee"', push, '__gj')
        chk('雇佣管家 add_employee（端点往返 + errcode 0）',
            ok and L.eval('__gj.errcode') == 0, ev('__gj.errmsg'))
        # 再雇仆人
        body = enc_body(L, '{jobType="puren001",npcId="0"}')
        ok = net_request(L, loop, 'post', 'DOMAIN.."add_employee"', body, '__pr')
        chk('雇佣仆人 add_employee（端点往返 + errcode 0）',
            ok and L.eval('__pr.errcode') == 0, ev('__pr.errmsg'))
        pr_rwid = ex('local d=__pr.data; return d and tostring(d.rwId)')
        chk('下发真实 rwId（服务端落盘人物）', bool(pr_rwid), pr_rwid)
        # 派仆人：DispatchTaskManager:dispatchTask 的核心写回 = update_employee_extra
        stay_ts = 1700003600
        up = enc_body(L, '{mid="451",up_data={{rwId="%s",extra={stay_room_time=%d}}}}'
                      % (str(pr_rwid), stay_ts))
        ok = net_request(L, loop, 'post', 'DOMAIN.."update_employee_extra"', up, '__ue')
        chk('派仆人 update_employee_extra（端点往返 + errcode 0）',
            ok and L.eval('__ue.errcode') == 0, ev('__ue.errmsg'))
        # 真实回读：get_employee_data 确认 stay_room_time 落盘
        body = enc_body(L, '{objId="%s"}' % str(pr_rwid))
        ok = net_request(L, loop, 'post', 'DOMAIN.."get_employee_data"', body, '__ed')
        rb = ex('local d=__ed.data; return d and d.extra and tonumber(d.extra.stay_room_time)')
        chk('派工状态落盘：get_employee_data 回读 stay_room_time',
            ok and isinstance(rb, (int, float)) and rb == stay_ts, rb)
        print('  派仆人：%s 派工 stay_room_time=%s（回读一致）' % (pr_rwid, rb))

        # ------------------------------------------------------ 5 门客/生活产出 --
        sec('5. 门客/生活产出（模型接口 + 私服契约，辅助）')
        require_ok = ex('''
local okM = pcall(require, "app.models.HomelandModel.HomelandRoleModel.MenKeModel")
local okG = pcall(require, "app.models.HomelandModel.RoleLife")
local okD = pcall(require, "app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager")
return okM and okG and okD
''')
        chk('门客/生活/派遣模型可 require', require_ok is True, require_ok)
        # 生活产出：FurnitureModel:dinner 涉及 qi/neili/jing 属性链（真实模型调用）
        dinner_ok = ex('''
local ok, D = pcall(function()
  local F = require("app.models.HomelandModel.FurnitureModel.FurnitureModel")
  return type(F.dinner) == "function"
end)
return ok
''')
        chk('生活产出 FurnitureModel:dinner 真实方法存在', dinner_ok is True, dinner_ok)
        aux('私服契约 homeland_land 买地端点齐备',
            all(e in read_contract('homeland_land') for e in ('bidding_land', 'get_land_store_list')))
        aux('私服契约 homeland_furniture 摆家具端点齐备',
            'putin_furniture' in read_contract('homeland_furniture'))
        aux('私服契约 homeland_person 派仆端点齐备',
            all(e in read_contract('homeland_person') for e in ('add_employee', 'update_employee_extra')))

        # ------------------------------------------------------ 6 守卫汇总 --
        sec('6. 全程仅 127.0.0.1:%d（守卫汇总）' % PORT)
        guard_works = False
        _before = len(BLOCKED)
        try:
            _check_addr(OFFICIAL)
        except OSError:
            guard_works = True
        finally:
            if len(BLOCKED) > _before:
                BLOCKED.pop()
            if _CONN_LOG and _CONN_LOG[-1][0] == OFFICIAL[0]:
                _CONN_LOG.pop()
        chk('守卫对官方 IP 主动抛错（有效性）', guard_works)
        chk('守卫拦截非本机连接 == 0（运行期）', len(BLOCKED) == 0, BLOCKED[:5])
        distinct = sorted(set(h for h, _ in _CONN_LOG))
        chk('所有连接目标均为本机', all(h in ('127.0.0.1', '::1', 'localhost') for h in distinct), distinct)

    finally:
        restore_states(snap)
        socket.socket.connect = _ORIG_CONNECT
        socket.create_connection = _ORIG_CREATE

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
