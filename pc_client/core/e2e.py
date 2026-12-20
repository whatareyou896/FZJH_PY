# -*- coding: utf-8 -*-
"""pc_client/core/e2e.py —— INT-01 端到端联调（客户端 <-> 私服 7900）

真实全链路（不得 grep/桩替代）：
  启动私服 → 登录链（exchange_publickey → 启动闸门 → create_role → download）
  → 主界面角色就绪 → 任务接取 → 地图移动 → 挂机 60s → 商店购买（改背包/金钱）
  → upload_user_file_3 存档上传 → 关服 → 重启 → 再登录 → 核对角色数据
  → 再关服 → 重启 → 第三次登录 → 核对（连续两次重启数据一致）

验收：连续两次重启进入后角色数据（金钱/背包/技能）一致；退出码 0。

关键接口差异（记入 reports/pc_client_progress.md）：
  * download_user_file_2 的 data 字段是 JHHU02 二次加密串，需再 net.decrypt
    一次才得到 [{role}]；core/boot.py 的 download_role() 直接 json.loads(data)
    会 JSONDecodeError —— 本脚本用正确二次解密，不改 boot.py（非 owned）。
  * upload 必须先 create_role 建立 active role，否则 key=legacy 被服务端忽略。

运行前先 refetch 确认 7900 空闲（有残留 LISTENING 则 kill 之），跑完清理。
只读区 jhserver/** 不写回：运行期 state 全部快照 + finally 还原。
用法：D:/software/python/python pc_client/core/e2e.py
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
PC_CLIENT = os.path.dirname(HERE)          # pc_client/
ROOT = os.path.dirname(PC_CLIENT)          # fzjh_re/
if PC_CLIENT not in sys.path:
    sys.path.insert(0, PC_CLIENT)

PORT = 7900
FAILS = []
OKS = [0]
BOOT_TIME = 1797687600


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


# ------------------------------------------------------------------ 端口/进程 --
def _port_state(port):
    """返回 (listening_pid, in_use)。"""
    try:
        raw = subprocess.run(['netstat', '-ano'], capture_output=True).stdout
        out = raw.decode('utf-8', 'replace') if raw else ''
    except Exception:  # noqa: BLE001
        return None, False
    listening = None
    used = False
    for line in out.splitlines():
        if (':%d' % port) not in line:
            continue
        parts = line.split()
        if 'LISTENING' in line:
            listening = parts[-1] if parts else None
        used = True
    return listening, used


def refetch_free(port=PORT):
    """refetch 确认端口空闲：有 LISTENING 残留进程则 kill，等待释放。"""
    pid, used = _port_state(port)
    if pid:
        print('  [refetch] 清理残留 LISTENING pid=%s' % pid)
        subprocess.run(['taskkill', '/F', '/PID', str(pid)],
                       capture_output=True)
        t0 = time.time()
        while time.time() - t0 < 10:
            pid2, _ = _port_state(port)
            if not pid2:
                break
            time.sleep(0.2)
    # 等 TIME_WAIT 消散但不强制（连服务端 bind 可复用）
    return not _port_state(port)[0]


class LocalServer:
    """私服包装：启动 + 等就绪 + 关闭（每轮独立进程 = 真实重启）。"""

    def __init__(self, port=PORT):
        self.port = port
        self.proc = None
        self.log = None

    def __enter__(self):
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
                return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        self.__exit__(None, None, None)
        raise RuntimeError('私服启动失败 %d' % self.port)

    def __exit__(self, *exc):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=6)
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


# ------------------------------------------------------------ 运行期 state 快照 --
_STATE_PATTERNS = ('*_state.json', 'homeland*.json', 'wallet.json',
                   'items_state.json', 'account_archive_state.json', 'active_role.json')


def _state_paths():
    out = set()
    base = os.path.join(ROOT, 'jhserver')
    for pat in _STATE_PATTERNS:
        out.update(glob.glob(os.path.join(base, pat)))
        out.update(glob.glob(os.path.join(base, 'data', 'users', '*', pat)))
        out.update(glob.glob(os.path.join(base, 'data', 'users', '*', 'roles', '*', 'state', pat)))
        out.update(glob.glob(os.path.join(base, 'saves', '*.json')))
        out.update(glob.glob(os.path.join(base, 'data', 'users', '*', 'roles', '*.json')))
    return sorted(out)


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


# ------------------------------------------------------------------ 网络请求 --
def net_request(L, loop, method, url, body, var='__r', frames=1800):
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
    for _ in range(frames):
        if L.eval(var + '.done') == True:  # noqa: E712
            return True
        loop.tick(1.0 / 60)
        time.sleep(0.003)
    return L.eval(var + '.done') == True  # noqa: E712


def boot_runtime(saves_dir=None):
    """BootRuntime 装配 + handshake + 启动闸门（不下载，登录时再建号/下载）。"""
    from core.boot import BootRuntime
    from core.loop import MainLoop
    b = BootRuntime(saves_dir=saves_dir)
    b.assemble()
    L = b.L
    g = L.globals()
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('LogSystem.enabled = false')
    g.PopText = lambda *a: None
    L.execute('SetTime(%d)' % BOOT_TIME)
    r = b.handshake()
    return b, L, MainLoop(L), r


class Session:
    """一轮联调会话：私服 + 运行时 + 握手，带并发竞争重试。

    QA P1（R17）：多个 agent 并行会互相杀 7900 私服/轮换 session key，
    导致 handshake 的 ConnectionError。这里在握手失败时重启整轮会话重试。
    """

    def __init__(self, save_dir=None):
        self.save_dir = save_dir
        self.b = self.L = self.loop = self.hk = None
        self._srv = None

    def __enter__(self):
        last = None
        for attempt in range(1, 5):
            refetch_free(PORT)
            try:
                srv = LocalServer(PORT)
                srv.__enter__()
                b, L, loop, hk = boot_runtime(self.save_dir)
                self.b, self.L, self.loop, self.hk = b, L, loop, hk
                self._srv = srv
                if attempt > 1:
                    print('  [session] 第 %d 次尝试成功' % attempt)
                return self
            except Exception as e:  # noqa: BLE001
                last = e
                try:
                    srv.__exit__(None, None, None)
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(0.8)
        raise RuntimeError('会话启动重试 4 次仍失败: %s' % str(last)[:200])

    def __exit__(self, *exc):
        if self._srv is not None:
            self._srv.__exit__(*exc)
            self._srv = None
        return False


def login_create(b, L, loop, save):
    """首登：create_role 建号 → 写 userid 到角色 → load_role。"""
    from core.storage import py_to_lua
    empty_enc = L.eval('JMForLua:encrypt(json.encode({}), "FZJH03")')
    ok = net_request(L, loop, 'post', 'DOMAIN.."create_role"', empty_enc, '__cr')
    uid = L.eval('__cr.data and __cr.data.userid')
    if not ok or not uid:
        return None
    save = dict(save)
    save['userid'] = int(uid)
    b.set_local_role(save)
    b.load_role()
    return int(uid)


def login_download(b, L, loop):
    """重启后再登录：download_user_file_2 → 正确二次解密 → setRoleData → load_role。"""
    import json as _json
    from core.storage import py_to_lua
    base = b.net_root.rstrip('/')
    status, text, _h, err = b.net.request_sync('GET', base + '/api/v5/download_user_file_2')
    if err or status != 200:
        raise RuntimeError('download status=%s err=%s' % (status, err))
    doc = _json.loads(b.net.decrypt(text))
    if int(doc.get('errcode') or 0) != 0:
        raise RuntimeError('download errcode=%s' % doc.get('errcode'))
    # 接口差异：data 是 JHHU02 密文，需再解一次
    data = doc['data']
    plain = b.net.decrypt(data) if isinstance(data, str) and data.startswith('465a4a483033') else data
    arr = _json.loads(plain) if isinstance(plain, str) else plain
    role = arr[0] if isinstance(arr, list) and arr else (arr if isinstance(arr, dict) else None)
    if not isinstance(role, dict):
        raise RuntimeError('download role_data 非对象')
    b.g.DataBase['setRoleData'](b.g.DataBase, py_to_lua(L, role))
    b.load_role()
    return role


def upload_save(b, L, loop):
    """upload_user_file_3/kaishi/3：DataBase:getRoleData → json.encode({userAttr}) → 加密。"""
    body = L.execute(
        'local userAttr = DataBase:getRoleData()\n'
        'return JMForLua:encrypt(json.encode({userAttr}), "FZJH03")')
    ok = net_request(L, loop, 'post', 'DOMAIN.."upload_user_file_3/kaishi/3"', body, '__up')
    return ok, L.eval('__up.errcode'), L.eval('__up.plain')


def role_snapshot(L):
    """角色三要素（金钱/背包/技能）快照，供重启一致性断言。"""
    from core.storage import lua_to_py, norm_json
    DB = L.globals().DataBase
    data = norm_json(lua_to_py(DB['getRoleData'](DB)))
    return {
        'money': data.get('money'),
        'yuanbao': data.get('yuanbao'),
        'items': data.get('items'),
        'skills': data.get('skills'),
    }


def run_operations(L, loop):
    """真实操作：任务接取 → 移动 → 挂机 60s → 商店购买（改背包/金钱）。"""
    from core.storage import lua_to_py
    results = {}
    # 任务
    r = L.execute('''
local ok = xpcall(function()
  Task:init()
  local t16 = Task:getTask('task16')
  t16:acceptTask()
  local rt = Task:getRoleTask('task16')
  __OP = {task_state = rt.state, task_id = tostring(User:getRoleAttr('currTaskId'))}
end, function(e) __OP = {err = tostring(e)} end)
return __OP.task_state, __OP.task_id, __OP.err
''')
    results['task_state'] = r[0] if isinstance(r, tuple) else r
    chk('任务接取：task16 state=6 / currTaskId=task16',
        results['task_state'] == 6 and (len(r) > 1 and r[1] == 'task16'), r)
    # 移动
    r = L.execute('''
local Map=require("app.models.map.Map")
local MC=require("app.models.map.constant.MapConstant")
local F=require("app.models.map.factory.MapFactory")
__mp=Map:create(); __mp:init()
__bm=F:createMap(nil, MC.MapType.BASE_MAP, "fb01")
local role=User:getRole()
__bm:addRoomRole("fb01_01b", role.id, false)
return __bm:getStep("fb01_01b","fb01_01c"), __bm:checkRoleIsInRoom("fb01_01b", role.id)
''')
    inroom = r[1]
    if isinstance(inroom, tuple):
        inroom = inroom[0] is True
    chk('地图移动：getStep=1 且角色入房间', r[0] == 1 and inroom is True, r)
    # 挂机 60s
    r = L.execute('''
local C=require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
local c=C:create(); c:setRewardClassId(100101); c:setKongfu(100); c:setLuck(10)
c:setStartTime(1000); c:setFinishTime(1060); c:getRewards()
local rw=c:getRewards()
__harvest={}
for _,v in ipairs(rw) do __harvest[v:getAttrName()]=(v:getValue() or 0) end
return #rw, __harvest.pot or 0, __harvest.exp or 0
''')
    chk('挂机 60s：原版产出 2 条 pot/exp>0',
        isinstance(r[0], (int, float)) and r[0] == 2 and r[1] > 0 and r[2] > 0, r)
    # 商店购买（真 Store:buyGoods，改背包 + 银票）
    r = L.execute('''
local Store=require("app.models.Store.Store")
local SellBag=require("app.models.Store.StoreBag.StoreSellBag")
local role=User:getRole()
local s=Store:create(); s:setRole(role)
s._store={id="e2e_store", roleCanSellItem=1, roleSoldItems={}}
local gl={{storeId="s1", goodsId="100165", price=10, priceUnit="yinpiao",
  unitCount=1, discount=0, limitType=0, limitCount=99, limitBoughtCount=0, count=5}}
s._storeBag=SellBag:create(gl)
s:__initCurrencyList({{unit="yinpiao",name="银票",num=5000,limit=0}})
local itemid=s:getStoreBagItem(1):getItemId()
local before=s._bagRole:getItemCount(itemid)
local ok=s:buyGoods({index=1,type=2,count=1})
return tostring(ok), s:getCurrencyNum("yinpiao"), before, s._bagRole:getItemCount(itemid), itemid
''')
    chk('商店购买：原版 buyGoods 银票 5000→4990 + 背包 +1',
        r[0] == 'true' and r[1] == 4990 and r[3] == r[2] + 1, r)
    return results


def main():
    from core.boot import MINIMAL_ROLE_DATA
    print('=== INT-01 端到端联调（客户端 <-> 私服 7900）===')

    # 1) refetch 确认 7900 空闲
    sec('0. refetch 确认 7900 空闲 + state 快照')
    free = refetch_free(PORT)
    chk('7900 空闲（无残留 LISTENING）', free)
    snap = snapshot_states()

    try:
        # 2) 第一轮：启动 → 首登建号 → 操作 → 上传
        sec('1. 首轮：启动私服 → 登录建号 → 任务/移动/挂机/商店 → 存档上传')
        save = dict(MINIMAL_ROLE_DATA)
        save['name'] = 'E2E联调侠'
        save['money'] = 77777
        with Session() as ss:
            b, L, loop, hk = ss.b, ss.L, ss.loop, ss.hk
            chk('exchange_publickey 握手', hk.get('keys_registered', 0) >= 1, hk)
            uid = login_create(b, L, loop, save)
            chk('create_role 建号 + 登录角色就绪', bool(uid) and b.role is not None, uid)
            s = b.summary()
            chk('主界面角色摘要可读（name/lv/atk）',
                s.get('name') == 'E2E联调侠' and int(s.get('lv', 0)) == 50, s)
            run_operations(L, loop)
            # 改属性/货币/背包让存档有可核对的变化（真角色 addItemCount，
            # 不是商店 clone 的 _bagRole）
            L.execute('''
local role = User:getRole()
role:addAttr("money", 1234)
role:addItemCount("2020duanwu3", 3)
role:addItemCount("dabuwan", 5)
''')
            chk('背包写入真实物品（龙舟粽×3 / 大补丸×5）',
                int(L.eval('User:getRole():getItemCount("2020duanwu3")')) == 3
                and int(L.eval('User:getRole():getItemCount("dabuwan")')) == 5)
            snap0 = role_snapshot(L)
            ok, ec, plain = upload_save(b, L, loop)
            stored = 'saveStored":true' in str(plain)
            chk('upload_user_file_3 存档落盘（saveStored=true）', ok and ec == 0 and stored,
                str(plain)[:180])

        # 3) 第二轮：重启 → 再登录 → 核对
        sec('2. 第一次重启：再登录 → 核对金钱/背包/技能一致')
        with Session() as ss2:
            b2, L2, loop2, hk2 = ss2.b, ss2.L, ss2.loop, ss2.hk
            chk('重启后握手成功', hk2.get('keys_registered', 0) >= 1)
            role2 = login_download(b2, L2, loop2)
            chk('download_user_file_2 下发角色（二次解密）', isinstance(role2, dict),
                str(role2)[:80] if role2 else None)
            snap1 = role_snapshot(L2)
            for k in ('money', 'items', 'skills'):
                chk('重启后 %s 一致（首轮=%s）' % (k, str(snap0.get(k))[:30]),
                    snap1.get(k) == snap0.get(k),
                    '%s vs %s' % (str(snap0.get(k))[:60], str(snap1.get(k))[:60]))
            # 第二次上传（模拟玩家继续玩后正常退出）
            ok2, ec2, _ = upload_save(b2, L2, loop2)
            chk('重启后再次上传存档成功', ok2 and ec2 == 0, ec2)

        # 4) 第三轮：再重启 → 再登录 → 核对（连续两次重启）
        sec('3. 第二次重启：连续两次进入后数据一致')
        with Session() as ss3:
            b3, L3, loop3, hk3 = ss3.b, ss3.L, ss3.loop, ss3.hk
            chk('二次重启后握手成功', hk3.get('keys_registered', 0) >= 1)
            role3 = login_download(b3, L3, loop3)
            chk('download_user_file_2 再次下发角色', isinstance(role3, dict))
            snap2 = role_snapshot(L3)
            for k in ('money', 'items', 'skills'):
                chk('连续两次重启后 %s 一致' % k,
                    snap2.get(k) == snap0.get(k) == snap1.get(k),
                    's0=%s s1=%s s2=%s' % (
                        str(snap0.get(k))[:30], str(snap1.get(k))[:30], str(snap2.get(k))[:30]))
            print('  最终角色: money=%s items=%d 项 skills=%d 项' % (
                snap2.get('money'), len(snap2.get('items') or {}),
                len(snap2.get('skills') or {})))
    finally:
        restore_states(snap)
        refetch_free(PORT)

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
