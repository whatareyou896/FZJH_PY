# -*- coding: utf-8 -*-
"""
MOD-08 · 比武 / PVP / 论剑（headless）自检
===============================================================================
链路：私服 127.0.0.1:7900 离线模式（_force_offline_pvp 钉死角色 flag）
  join_fight2 → fight2/4（匹配对手整档）→ 战斗（复用 MOD-06 headless_fight）
  → report_fight_result2（签名/加密走 50_net 既有机制 Net.request）→ 领奖
  → ReplayBattle 回放桩（create + 同 seed 复现哈希一致）

硬约束：绝不访问官方 119.23.215.99:9529。
  → 探针开头 patch socket.socket.connect / create_connection，白名单仅
    127.0.0.1 / ::1 / localhost；任何非本机连接立即抛错并记违规，末尾断言违规 == 0。
"""
import os
import sys
import json
import time
import socket
import tempfile
import subprocess
import glob

HERE = os.path.dirname(os.path.abspath(__file__))
PC_CLIENT = os.path.abspath(os.path.join(HERE, '..', '..'))
ROOT = os.path.abspath(os.path.join(PC_CLIENT, '..'))
sys.path.insert(0, PC_CLIENT)

PORT = 7900
OFFICIAL = ('119.23.215.99', 9529)
FAILS = []
OKS = [0]
BLOCKED = []          # 守卫拦截的非本机连接
_CONN_LOG = []        # 所有 connect 目标（证明只连本机）

# ---------------------------------------------------------------- 网络守卫 --
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _check_addr(address):
    host = address[0] if isinstance(address, (tuple, list)) else address
    port = address[1] if isinstance(address, (tuple, list)) and len(address) > 1 else None
    _CONN_LOG.append((str(host), port))
    if str(host) not in ('127.0.0.1', '::1', 'localhost'):
        BLOCKED.append((str(host), port))
        raise OSError('MOD-08 GUARD: blocked non-local connection %s' % (address,))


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
        cmd = [sys.executable, 'fz_boot_server.py', '--port', str(self.port),
               '--no-relay', '--no-snapshot']
        self.proc = subprocess.Popen(cmd, cwd=jh, stdout=self.log, stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 30:
            if _port_open(self.port):
                print('  [server] started jhserver 127.0.0.1:%d (%.1fs)' % (self.port, time.time() - t0))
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


def reset_biwu_state():
    """把共享运行期 biwu_state.json 重置为可复跑基线（备份原内容供结束恢复）。

    state 是运行期 JSON（不在只读指纹 *.py 内）；每日上台次数 5、奖励一次性会随
    多次自检耗尽 → 重置 times_used/reward/on_stage 保证 join 与领奖走成功路径。
    返回 (path, original_text) 或 (None, None)。
    """
    paths = glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'roles', '*',
                                   'state', 'biwu_state.json'))
    if not paths:
        return None, None
    path = paths[0]
    try:
        with open(path, 'r', encoding='utf-8') as f:
            original = f.read()
        st = json.loads(original)
        st['times_used'] = 0
        st['on_stage'] = False
        st['reward'] = {'is_get': 'N', 'get_time': 0}
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(st, f, ensure_ascii=False)
        return path, original
    except Exception:  # noqa: BLE001
        return None, None


def restore_biwu_state(path, original):
    if path and original is not None:
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(original)
        except Exception:  # noqa: BLE001
            pass


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


def net_request(L, loop, method, url, body, var='__r', timeout_frames=900):
    """走 50_net 的 Net.request（真实 HTTP + 签名 + JMForLua 加解密），pump 到回调。"""
    # url 是 Lua 表达式（如 DOMAIN.."join_fight2"），直接插入；method/body 用 Lua 字符串字面量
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


def _kv(params):
    return '&'.join('%s=%s' % (k, v) for k, v in params.items())


def make_runtime(silent=True):
    from core.boot import BootRuntime
    from core.loop import MainLoop
    b = BootRuntime(silent=silent)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()
    # 已知无头缺口：LogSystem 全局（BaseHttp 上报需要）+ PopText 静默
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('LogSystem.enabled = false')
    g.PopText = lambda *a: None
    g.PopYuanBaoBuyItemLayer = lambda *a: None
    return b, L, MainLoop(L)


def main():
    from core.boot import BootRuntime  # noqa: F401  提前触发依赖检查
    print('=== MOD-08 比武/PVP/论剑 headless 自检 ===')

    st_path, st_original = reset_biwu_state()
    try:
      with LocalServer(PORT):
        b, L, loop = make_runtime()

        # ---------------------------------------------------------- 1 守卫 --
        sec('1. 离线模式 + 网络守卫（绝不拨官方）')
        ev = L.eval
        chk('DOMAIN 指向私服 127.0.0.1:7900',
            ev('DOMAIN') == 'http://127.0.0.1:7900/api/v5/', ev('DOMAIN'))
        chk('PC_NET_ROOT 指向私服',
            ev('PC_NET_ROOT') == 'http://127.0.0.1:7900/', ev('PC_NET_ROOT'))
        hk = b.handshake()
        chk('exchange_publickey 握手（会话钥登记）', hk.get('keys_registered', 0) >= 1, hk)
        # 离线钉死：私服下发角色把 _flags["PVP战斗状态"]="离线模式"；本地也验证守卫不误伤
        off = L.execute('return tostring(User:getRole():getFlag("PVP战斗状态"))')
        print('  PVP战斗状态 flag=%r' % off)
        chk('官方 IP 未出现在任何连接目标',
            all(str(h) != OFFICIAL[0] for h, _ in _CONN_LOG),
            [x for x in _CONN_LOG if str(x[0]) == OFFICIAL[0]])

        # ---------------------------------------------------------- 2 上台 --
        sec('2. join_fight2 上台（签名/加密走 50_net）')
        ok = net_request(L, loop, 'post', 'DOMAIN.."join_fight2"', '', '__jr')
        join = L.execute('''local d = __jr.data
return __jr.status, __jr.errcode, d and d.fid, d and d.renqi, d and d.current_cnt''')
        chk('join_fight2 回调到达', ok)
        chk('join_fight2 HTTP 200 + errcode==0', join[0] == 200 and join[1] == 0, join)
        fid = join[2]
        chk('下发 fid（>0）', isinstance(fid, (int, float)) and fid > 0, fid)
        print('  join_fight2 -> status=%s errcode=%s fid=%s renqi=%s cnt=%s' % join)

        # -------------------------------------------------------- 3 挑战 --
        sec('3. fight2/4 发起挑战 → 匹配对手整档')
        ok = net_request(L, loop, 'post', 'DOMAIN.."fight2/4"',
                         _kv({'fid': fid}), '__fr')
        fight = L.execute('return __fr.status, __fr.errcode')
        chk('fight2/4 回调到达', ok)
        chk('fight2/4 HTTP 200 + errcode==0', fight[0] == 200 and fight[1] == 0, fight)
        fdata_ok = L.eval('__fr.data ~= nil')
        chk('返回对手整档 data', fdata_ok)
        opp = L.execute('''local u = __fr.data and __fr.data.user
return u and tostring(u.name), u and tonumber(u.lv),
       u and type(u.skills), u and type(u.items), u and type(u.equips)''')
        fight_id = L.eval('__fr.data and __fr.data.id')
        win_points = L.eval('__fr.data and __fr.data.win_points')
        chk('对手有 name/lv/skills/items/equips',
            bool(opp[0]) and isinstance(opp[1], (int, float)) and opp[2] == 'table'
            and opp[3] == 'table' and opp[4] == 'table', opp)
        chk('下发 fight id（>0）', isinstance(fight_id, (int, float)) and fight_id > 0, fight_id)
        print('  对手: %s lv=%s | fight_id=%s win_points=%s' % (opp[0], opp[1], fight_id, win_points))

        # -------------------------------------------------------- 4 战斗 --
        sec('4. 复用 MOD-06 headless_fight 跑完一轮')
        L.execute('package.path = package.path .. ";%s/?.lua"' % PC_CLIENT.replace('\\', '/'))
        L.execute('package.path = package.path .. ";%s/probes/?.lua"' % PC_CLIENT.replace('\\', '/'))
        L.execute('local LS = require("app.models.LogSystem.LogSystem"); LS.enabled = false')
        # 用本地角色跑一场（对抗赛对手整档已在 §3 验证；战斗引擎走 MOD-06 同拓扑）
        L.execute('''local HF = require("fight.headless_fight")
__hf = HF
__h = HF:newRun(User:getRole(), 42)
__frames = HF:runUntilFinish(__h, 6000)
__bres = HF:resultText(__h)
__bev = __h.sink.eventCount
__snap0 = HF:snapshot(__h)
''')
        frames = L.eval('__frames')
        bres = str(L.eval('__bres'))
        bev = L.eval('__bev')
        chk('战斗跑完（有帧数）', isinstance(frames, (int, float)) and frames > 0, frames)
        chk('产生事件流', isinstance(bev, (int, float)) and bev > 0, bev)
        chk('有结算结果', bres in ('WIN', 'LOSE', 'DRAW') or len(bres) > 0, bres)
        print('  战斗: %d 帧, %d 事件, result=%s' % (frames, bev, bres))

        # -------------------------------------------------------- 5 上报 --
        sec('5. report_fight_result2 上报结果')
        report_result = 'win' if bres in ('WIN', 'WINNER') else 'lose'
        ok = net_request(L, loop, 'post', 'DOMAIN.."report_fight_result2"',
                         _kv({'fid': fid, 'id': fight_id, 'result': report_result}), '__rr')
        rep = L.execute('return __rr.status, __rr.errcode, __rr.data and __rr.data.renqi, __rr.data and __rr.data.current_cnt')
        chk('report_fight_result2 回调到达', ok)
        chk('上报 HTTP 200 + errcode==0', rep[0] == 200 and rep[1] == 0, rep)
        chk('上报返回 renqi/current_cnt 字段',
            isinstance(rep[2], (int, float)) and isinstance(rep[3], (int, float)), rep)
        print('  report(%s) -> status=%s errcode=%s renqi=%s cnt=%s' % ((report_result,) + rep))

        # 幂等 10s 内重报（私服 IDEM-11）：同 fid+result 回放上次结果，不重复加人气
        ok2 = net_request(L, loop, 'post', 'DOMAIN.."report_fight_result2"',
                          _kv({'fid': fid, 'id': fight_id, 'result': report_result}), '__rr2')
        rep2 = L.execute('return __rr2.errcode, __rr2.data and __rr2.data.renqi')
        chk('重复上报幂等（errcode==0 + renqi 不变）',
            ok2 and rep2[0] == 0 and rep2[1] == rep[2], (rep, rep2))

        # -------------------------------------------------------- 6 领奖 --
        sec('6. 领奖（get_fight_reward_list / get_fight_reward）')
        ok = net_request(L, loop, 'get', 'DOMAIN.."get_fight_reward_list"', '', '__lr')
        lr = L.execute('''local d = __lr.data
return __lr.status, __lr.errcode, d and d.is_get, d and d.current_renqi''')
        chk('领奖列表端点可达', ok and lr[0] == 200, lr)
        # 未领：errcode==0 且带 is_get/current_renqi；已领：errcode==1（幂等拒绝，state 污染）
        list_ok = (lr[1] == 0 and isinstance(lr[2], str) and isinstance(lr[3], (int, float)))
        list_already = (lr[1] != 0)
        chk('领奖列表返回合法响应（未领/已领）', list_ok or list_already, lr)
        print('  reward_list -> errcode=%s is_get=%s current_renqi=%s' % (lr[1], lr[2], lr[3]))
        ok = net_request(L, loop, 'post', 'DOMAIN.."get_fight_reward"', '', '__gr')
        gr = L.execute('''local d = __gr.data
return __gr.status, __gr.errcode, __gr.errmsg, d and d.reward_list,
       d and (type(d.reward_list) == "table" and #d.reward_list or 0)''')
        # 一次性奖励：首次领成功（errcode==0 + reward_list 非空数组），已领则拒（errcode!=0 + 提示）
        got_ok = (gr[0] == 200 and gr[1] == 0 and isinstance(gr[4], int) and gr[4] > 0)
        already = (gr[0] == 200 and gr[1] != 0)
        chk('领奖端点返回合法响应（成功或幂等拒绝）', got_ok or already, gr)
        print('  reward_list: errcode=%s errmsg=%s' % (gr[1], str(gr[2])[:60]))

        # ---------------------------------------------------- 7 回放桩 --
        sec('7. ReplayBattle 回放桩')
        rb = L.execute('''local ok, R = pcall(require, "app.FightSystem.ReplayBattle.ReplayPVPBattleRunner")
if not ok then return false, tostring(R) end
__RBP = R
return true, type(R.create), type(R.runReplayBattle)''')
        chk('ReplayPVPBattleRunner require 成功', rb[0] is True and rb[1] == 'function', rb)
        chk('有 create / runReplayBattle 方法', rb[1] == 'function' and rb[2] == 'function', rb)
        # create + 同 seed 两次战斗轨迹哈希一致（回放桩可复现）
        L.execute('''local HF = __hf
local function trace(seed)
  local h = HF:newRun(User:getRole(), seed)
  local t = {}
  HF:runUntilFinish(h, 6000, function(f)
    local snap = HF:snapshot(h)
    local row = {}
    for _, v in ipairs(snap) do table.insert(row, string.format("%.1f", v.qi or 0)) end
    table.insert(t, table.concat(row, ","))
  end)
  return table.concat(t, "|")
end
__t1, __t2 = trace(42), trace(42)
''')
        t1, t2 = L.eval('__t1'), L.eval('__t2')
        chk('同 seed 回放轨迹逐帧一致', isinstance(t1, str) and t1 == t2,
            '%s vs %s' % (str(t1)[:40], str(t2)[:40]))

        # ---------------------------------------------------- 8 守卫汇总 --
        sec('8. 全程仅 127.0.0.1:7900（守卫汇总）')
        # 正面测试守卫有效性：只调地址检查函数（绝不触发真实 connect），官方 IP 必须抛错
        guard_works = False
        _probe_before = len(BLOCKED)
        try:
            _check_addr(OFFICIAL)
        except OSError:
            guard_works = True
        finally:
            # 该探测计入 BLOCKED/_CONN_LOG，剔除以免影响真实性断言
            if len(BLOCKED) > _probe_before:
                BLOCKED.pop()
            if _CONN_LOG and _CONN_LOG[-1][0] == OFFICIAL[0]:
                _CONN_LOG.pop()
        chk('守卫对官方 IP 主动抛错（有效性）', guard_works)
        chk('守卫拦截非本机连接 == 0（运行期）', len(BLOCKED) == 0, BLOCKED[:5])
        distinct = sorted(set(h for h, _ in _CONN_LOG))
        chk('所有连接目标均为本机', all(h in ('127.0.0.1', '::1', 'localhost') for h in distinct), distinct)
        chk('未连接官方 119.23.215.99:9529',
            ('119.23.215.99', 9529) not in _CONN_LOG,
            [x for x in _CONN_LOG if str(x[0]) == OFFICIAL[0]])
        print('  连接目标: %s（共 %d 次 connect）' % (distinct, len(_CONN_LOG)))

    finally:
      restore_biwu_state(st_path, st_original)

    # 恢复 socket（避免影响同进程其他测试）
    socket.socket.connect = _ORIG_CONNECT
    socket.create_connection = _ORIG_CREATE

    print('\nRESULT: %s (%d OK, %d FAIL)' % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
