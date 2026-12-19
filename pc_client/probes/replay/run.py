# -*- coding: utf-8 -*-
"""pc_client/probes/replay/run.py —— CORE-07 自检：录制/回放 + 未定义全局告警 + LogSystem 落文件

流程（退出码 0 = 全过）：
  1. 录制阶段：拉起本地私服 127.0.0.1:7900，经 **cc.XMLHttpRequest** 走启动链
     （exchange_publickey 握手 → get_token/get_time/getWebConfig/get_partition_list2
     → download_user_file_2 → DataBase:setRoleData → User:loadRole），把每个响应录到
     `pc_client/fixtures/<seq>_<endpoint>.json`。
  2. 回放阶段：关闭私服 + 阻断 socket.connect（断网），同一段 Lua 启动链只靠 fixture
     跑通，拿到同一 Role（name/lv/atk 一致），零未命中、零网络调用。
  3. 验收断言：fixture 数量 >= 启动链接口数（6）、命名规范、回放结果与录制一致。
  4. 未定义全局告警：故意读未定义全局 → 告警 + 汇总 + 落盘 undefined_globals.log。
  5. LogSystem/MainLogSystem 落文件：pc_client/logs/logsystem.log 含探针写入的两条标记。
  6. replay.log 记录录制/回放阶段。

用法（必须在 fzjh_re 下）：
    D:/software/python/python pc_client/probes/replay/run.py
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT_DIR)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

from core.boot import BootRuntime, MINIMAL_ROLE_DATA  # noqa: E402
from core.replay import (  # noqa: E402
    DEFAULT_FIXTURES_DIR, DEFAULT_LOGS_DIR, STARTUP_ENDPOINTS,
    FixtureStore, RecordingNet, ReplayNet, ReplayLogger, StartupChainRunner,
    UndefinedGlobalGuard, install_lua_log_bridge,
)

PORT = 7900
FIX_DIR = DEFAULT_FIXTURES_DIR
LOG_DIR = DEFAULT_LOGS_DIR

FAILS = []
OKS = [0]


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


def _port_open(port, timeout=0.5):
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
    """127.0.0.1:PORT 私服：已开就复用，没开临时拉起、跑完关闭（同 probes/boot）。"""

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


def test_record(logger):
    sec('1. 录制阶段（真实私服 + cc.XMLHttpRequest 启动链 → fixtures）')
    store = FixtureStore(FIX_DIR)
    store.clear()
    tmp_saves = tempfile.mkdtemp(prefix='fz_replay_rec_')
    b = BootRuntime(saves_dir=tmp_saves)
    b.assemble()
    install_lua_log_bridge(b.L, logger)
    net = RecordingNet(b.L, store, base_url=b.net_root,
                       seed_role=MINIMAL_ROLE_DATA, logger=logger)
    net.attach(b.L)
    try:
        with LocalServer(PORT):
            res = StartupChainRunner(b, net, logger=logger).run()
    finally:
        try:
            net.close()
        except Exception:  # noqa: BLE001
            pass
        shutil.rmtree(tmp_saves, ignore_errors=True)

    print('  录制结果: ok=%s err=%s frames=%s' % (res['ok'], res['error'], res['frames']))
    for s in res['steps']:
        print('    %-24s %s %s' % (s['name'], 'OK' if s['ok'] else 'FAIL', s['info']))
    chk('录制启动链跑到 Role 就绪', res['ok'] is True and res['summary'] is not None,
        res.get('error'))
    names = [s['name'] for s in res['steps']]
    chk('启动链覆盖 6 个接口（握手 + 4 闸门 + 下载）',
        names == STARTUP_ENDPOINTS, names)
    chk('6 步全 OK', all(s['ok'] for s in res['steps']), res['steps'])
    recorded = [r['endpoint'] for r in net.recorded]
    chk('录制到 6 个响应（>= 启动链接口数 6）',
        len(recorded) == 6 and set(recorded) == set(STARTUP_ENDPOINTS), recorded)
    # fixture 文件命名 <seq>_<endpoint>.json
    files = sorted(f for f in os.listdir(FIX_DIR) if f.endswith('.json'))
    pat = re.compile(r'^\d{2}_[A-Za-z0-9_]+\.json$')
    chk('fixture 文件命名 <seq>_<endpoint>.json（6 个）',
        len(files) == 6 and all(pat.match(f) for f in files), files)
    loaded = FixtureStore(FIX_DIR).all()
    chk('fixture 文件可解析且 seq 1..6 有序',
        [d.get('seq') for d in loaded] == [1, 2, 3, 4, 5, 6]
        and [d.get('endpoint') for d in loaded] == STARTUP_ENDPOINTS,
        [(d.get('seq'), d.get('endpoint')) for d in loaded])
    # 下载响应：私服无存档时由 seed_role 合成（线格式同服务端，标 seeded）
    dl = [d for d in loaded if d.get('endpoint') == 'download_user_file_2'][0]
    chk('download_user_file_2 fixture 为有效角色响应（seeded=%s，body 加密）'
        % dl.get('seeded'),
        isinstance(dl.get('body'), str) and len(dl['body']) > 64 and dl.get('seeded') is True,
        (dl.get('seeded'), len(dl.get('body') or '')))
    return res


def test_replay(rec_res, logger):
    sec('2. 回放阶段（断网 + 无服务端进程，同一段 Lua 启动链）')
    # 确认私服进程已停
    chk('回放前 127.0.0.1:7900 无监听', not _port_open(PORT))

    # 阻断网络：任何 socket.connect 调用直接抛错（断网模拟）
    orig_connect = socket.socket.connect
    blocked_attempts = []

    def _blocked(self, *a, **k):
        blocked_attempts.append((self, a))
        raise OSError('network disabled (replay offline mode)')

    socket.socket.connect = _blocked
    tmp_saves = tempfile.mkdtemp(prefix='fz_replay_rep_')
    try:
        store = FixtureStore(FIX_DIR)
        store.reset()
        b = BootRuntime(saves_dir=tmp_saves)
        b.assemble()
        install_lua_log_bridge(b.L, logger)
        guard = UndefinedGlobalGuard().install(b.L, verbose=True, logger=logger)
        rnet = ReplayNet(b.L, store, base_url=b.net_root, logger=logger)
        rnet.attach(b.L)
        res = StartupChainRunner(b, rnet, logger=logger).run()
        pending = int(b.L.eval('_PC_CC.pending()'))
        net_calls_after_chain = rnet.network_calls
        # 额外：确认 ReplayNet 的同步网络 API 是禁用的
        try:
            rnet.request_sync('GET', 'http://127.0.0.1:7900/api/v5/get_time')
            sync_blocked = False
        except RuntimeError:
            sync_blocked = True
        guard_snap = guard.snapshot()
    finally:
        socket.socket.connect = orig_connect
        try:
            rnet.close()
        except Exception:  # noqa: BLE001
            pass
        shutil.rmtree(tmp_saves, ignore_errors=True)

    print('  回放结果: ok=%s err=%s frames=%s' % (res['ok'], res['error'], res['frames']))
    for s in res['steps']:
        print('    %-24s %s %s' % (s['name'], 'OK' if s['ok'] else 'FAIL', s['info']))
    chk('断网下回放完成启动链并拿到 Role', res['ok'] is True and res['summary'] is not None,
        res.get('error'))
    chk('回放 6 步全 OK、顺序同录制',
        [s['name'] for s in res['steps']] == STARTUP_ENDPOINTS and all(s['ok'] for s in res['steps']),
        res['steps'])
    chk('6 个响应全部来自 fixture（served=6, misses=0）',
        rnet.served == STARTUP_ENDPOINTS and not rnet.misses,
        (rnet.served, rnet.misses))
    chk('回放期间零网络调用（blocked_attempts=0, chain 后 net.network_calls=0）',
        len(blocked_attempts) == 0 and net_calls_after_chain == 0,
        (len(blocked_attempts), net_calls_after_chain))
    chk('ReplayNet.request_sync 在回放模式禁用', sync_blocked)
    chk('回放结束 pump 无残留（_PC_CC.pending()==0）', pending == 0, pending)
    s1, s2 = rec_res.get('summary') or {}, res.get('summary') or {}
    chk('回放与录制角色一致（name/lv/exp 相同，atk 误差<1e-9）',
        s1.get('name') == s2.get('name') and int(s1.get('lv', -1)) == int(s2.get('lv', -2))
        and abs(float(s1.get('atk', 0)) - float(s2.get('atk', 0))) < 1e-9,
        (s1, s2))
    # 回放时也装了未定义全局守卫：记录链路不应缺关键全局（允许已知良性符号）
    #   ft           = 原版业务代码里一处遗留的未定义全局读（告警可见但不影响链）
    #   PC_WALLTIME  = MainLoop（测试控制面）读墙钟钩子，由 core.loop 注入，非业务全局
    benign = {'ft', 'PC_WALLTIME'}
    unexpected = sorted({e['key'] for e in guard_snap} - benign)
    chk('回放启动链未出现未登记的未定义全局（良性探针键除外）',
        unexpected == [], unexpected)
    return res


def test_undefined_global(logger):
    sec('3. 统一未定义全局告警 + 汇总')
    tmp_saves = tempfile.mkdtemp(prefix='fz_replay_guard_')
    try:
        b = BootRuntime(saves_dir=tmp_saves)
        b.assemble()
        guard = UndefinedGlobalGuard().install(b.L, verbose=True, logger=logger)
        b.L.execute('local _x = __probe_missing_global_xyz')
        b.L.execute('local _y = __probe_missing_global_xyz')
        snap = guard.snapshot()
        found = [e for e in snap if e['key'] == '__probe_missing_global_xyz']
        summary = guard.summary_dict()
        report = guard.format_report()
        text = guard.write_log(logger=logger)
        logp = os.path.join(LOG_DIR, 'undefined_globals.log')
        on_disk = ''
        if os.path.isfile(logp):
            with open(logp, encoding='utf-8') as f:
                on_disk = f.read()
    finally:
        shutil.rmtree(tmp_saves, ignore_errors=True)

    chk('读到未定义全局被记录（__probe_missing_global_xyz x2）',
        len(found) == 1 and found[0]['count'] == 2, snap[:5])
    chk('首次读取带 traceback 定位', bool(found and found[0]['trace']))
    chk('汇总字典 / 文本报告包含该符号',
        summary.get('__probe_missing_global_xyz') == 2 and '__probe_missing_global_xyz' in report,
        summary)
    chk('汇总落盘 pc_client/logs/undefined_globals.log',
        os.path.isfile(logp) and '__probe_missing_global_xyz' in on_disk
        and '__probe_missing_global_xyz' in text, logp)


def test_logsystem(logger):
    sec('4. LogSystem / MainLogSystem 落文件')
    tmp_saves = tempfile.mkdtemp(prefix='fz_replay_log_')
    marker1 = 'REPLAY-PROBE-LOGSYSTEM-%d' % int(time.time())
    marker2 = 'REPLAY-PROBE-MAINLOGSYSTEM-%d' % int(time.time())
    try:
        b = BootRuntime(saves_dir=tmp_saves)
        b.assemble()
        lgr = install_lua_log_bridge(b.L, logger)
        b.L.execute('LogSystem:log("%s", "arg2")' % marker1)
        b.L.execute('MainLogSystem:log("%s")' % marker2)
    finally:
        shutil.rmtree(tmp_saves, ignore_errors=True)

    ls_log = os.path.join(LOG_DIR, 'logsystem.log')
    content = ''
    if os.path.isfile(ls_log):
        with open(ls_log, encoding='utf-8') as f:
            content = f.read()
    chk('LogSystem:log 写入 pc_client/logs/logsystem.log', marker1 in content, ls_log)
    chk('MainLogSystem:log 写入同一文件', marker2 in content, ls_log)
    chk('ReplayLogger 记录内存缓冲', any(marker1 in ln for ln in lgr.logsystem_lines))
    return content


def test_replay_log(logger):
    sec('5. 录制/回放阶段日志')
    rl = os.path.join(LOG_DIR, 'replay.log')
    content = ''
    if os.path.isfile(rl):
        with open(rl, encoding='utf-8') as f:
            content = f.read()
    chk('replay.log 存在且含 record 与 replay 记录',
        os.path.isfile(rl) and 'record #01 exchange_publickey' in content
        and 'replay exchange_publickey' in content, rl)
    chk('replay.log 含 chain 完成记录', 'chain done=True ok=True' in content)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    print('=' * 72)
    print('CORE-07 自检：接口录制/回放 + 未定义全局告警 + LogSystem 落文件')
    print('=' * 72)
    os.makedirs(LOG_DIR, exist_ok=True)
    # 每次跑先清掉上次的 replay.log / logsystem.log（保留 undefined 汇总追加即可，这里也清）
    for n in ('replay.log', 'logsystem.log', 'undefined_globals.log'):
        p = os.path.join(LOG_DIR, n)
        if os.path.isfile(p):
            try:
                os.remove(p)
            except OSError:
                pass

    logger = ReplayLogger(LOG_DIR)
    logger.log('=== CORE-07 replay probe start ===')
    try:
        rec_res = test_record(logger)
        test_replay(rec_res, logger)
        test_undefined_global(logger)
        test_logsystem(logger)
        test_replay_log(logger)
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        FAILS.append('unexpected: %s' % e)
        print('\n[FAIL] unexpected exception: %s' % e)

    print('\n汇总: %d 项通过, %d 项失败' % (OKS[0], len(FAILS)))
    if FAILS:
        for f in FAILS:
            print('  - ' + f)
        print('RESULT: FAIL')
        return 1
    print('RESULT: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
