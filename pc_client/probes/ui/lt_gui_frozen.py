# -*- coding: utf-8 -*-
"""lt_gui_frozen.py —— UI-06E 冻结 exe 自带私服启停自检（offscreen）

不手工起私服：只跑打包后的 FZJHClient.exe --smoke 子进程，由冻结 launcher 自起
FZJHServer.exe（--port 7900 --no-relay --no-snapshot）。断言：
  - 前置：7900 关闭 + 清理本探针遗留的 FZJHServer.exe（不杀别人进程）
  - 子进程 rc=0 且输出 SMOKE PASS；期间 7900 曾监听 + 出现 FZJHServer.exe 进程（自证自起）
  - 退出后 7900 释放、无残留 FZJHServer.exe
  - jhserver 状态快照 + finally 还原（源码树 + dist 内冻结服务端运行资源）
  - 两轮一致 RESULT: PASS；socket 守卫仅 127.0.0.1（正面测官方 IP 拦截）

用法：D:/software/python/python pc_client/probes/ui/lt_gui_frozen.py
"""
from __future__ import annotations

import glob
import os
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client/
ROOT = os.path.dirname(CLIENT)                             # fzjh_re/
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.dirname(HERE))                  # probes/（_common）

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from _common import chk, sec, FAILS, OKS, port_open, wait_port_free  # noqa: E402

APPDIR = os.path.join(CLIENT, 'packaging', 'dist', 'FZJHClient')
CLIENT_EXE = os.path.join(APPDIR, 'FZJHClient.exe')
SERVER_EXE = os.path.join(APPDIR, 'server', 'FZJHServer.exe')
SERVER_NAME = 'FZJHServer.exe'
PORT = 7900
PORT_WAIT = 45.0          # 等其它 agent 释放 7900（不杀别人进程）
RUN_TIMEOUT = 180.0

# ---- socket 守卫：白名单仅本机（正面测官方 IP 拦截）----
OFFICIAL = ('119.23.215.99', 9529)
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _is_local(addr):
    try:
        return addr[0] in ('127.0.0.1', 'localhost', '::1')
    except Exception:  # noqa: BLE001
        return False


def _guard_check(addr):
    if not _is_local(addr):
        raise OSError('UI-06E GUARD: blocked non-local connection %s' % (addr,))


def _guarded_connect(self, address):
    _guard_check(address)
    return _ORIG_CONNECT(self, address)


def _guarded_create(address, *args, **kwargs):
    _guard_check(address)
    return _ORIG_CREATE(address, *args, **kwargs)


socket.socket.connect = _guarded_connect
socket.create_connection = _guarded_create


# ---- 进程/状态工具 ----
def _server_pids():
    """当前 FZJHServer.exe PID 列表（仅本探针自己的二进制名）。

    优先 psutil（本沙箱 tasklist 返回空，不能用）；tasklist 仅作兜底。
    """
    try:
        import psutil
        return [p.info['pid'] for p in psutil.process_iter(['pid', 'name'])
                if (p.info.get('name') or '').lower() == SERVER_NAME.lower()]
    except ImportError:
        pass
    try:
        out = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'],
                             capture_output=True, text=True, timeout=15).stdout
    except Exception:  # noqa: BLE001
        return []
    pids = []
    for line in out.splitlines():
        parts = line.split('","')
        if len(parts) >= 2 and parts[0].strip('"').lower() == SERVER_NAME.lower():
            try:
                pids.append(int(parts[1].strip('"')))
            except ValueError:
                pass
    return pids


def _kill_residual():
    """清理本探针遗留的 FZJHServer.exe（不碰其它 python/私服进程）。"""
    killed = 0
    try:
        import psutil
        for pid in _server_pids():
            try:
                p = psutil.Process(pid)
                for c in p.children(recursive=True):
                    c.kill()
                p.kill()
                killed += 1
            except Exception:  # noqa: BLE001
                pass
        return killed
    except ImportError:
        pass
    for pid in _server_pids():
        try:
            subprocess.run(['taskkill', '/PID', str(pid), '/F', '/T'],
                           capture_output=True, timeout=10)
            killed += 1
        except Exception:  # noqa: BLE001
            pass
    return killed


def _state_paths():
    """源码树 + dist 冻结服务端运行资源里的运行期 json/txt 状态。"""
    pats = ('*state*.json', 'wallet.json', 'identity.json', 'account_archive_state.json',
            'session_key.txt', 'session_token.txt')
    out = set()
    for base in (os.path.join(ROOT, 'jhserver'),
                 os.path.join(APPDIR, 'server', '_internal', 'jhserver')):
        if not os.path.isdir(base):
            continue
        for pat in pats:
            out.update(glob.glob(os.path.join(base, pat)))
            out.update(glob.glob(os.path.join(base, 'data', 'users', '*', pat)))
            out.update(glob.glob(os.path.join(base, 'data', 'users', '*', 'roles', '*', 'state', pat)))
    return sorted(out)


def snapshot_states():
    return {p: (open(p, encoding='utf-8', errors='replace').read()
                if os.path.isfile(p) else None) for p in _state_paths()}


def restore_states(snap):
    for p, text in snap.items():
        if text is None:
            continue
        try:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        except OSError:
            pass


def _lua_hardcode():
    """dist 内 *.lua 是否含 E:/PythonProject 硬编码。"""
    bad = []
    for dp, _, fs in os.walk(APPDIR):
        for f in fs:
            if not f.endswith('.lua'):
                continue
            p = os.path.join(dp, f)
            try:
                if 'E:/PythonProject' in open(p, encoding='utf-8', errors='ignore').read():
                    bad.append(p)
            except OSError:
                pass
    return bad


def _wait_7900_free():
    return wait_port_free(PORT, timeout=PORT_WAIT, interval=0.5)


def run_round(no):
    """跑一轮 frozen --smoke；返回 (ok, detail) 并写 chk。"""
    sec('round %d · 前置：7900 关闭 + 无残留' % no)
    free = _wait_7900_free()
    chk('R%d 前置 7900 空闲（等其它 agent 释放）' % no, free,
        'port_open=%s' % port_open(PORT))
    if not free:
        return False, '7900 被占用'
    killed = _kill_residual()
    chk('R%d 前置无残留 FZJHServer.exe' % no, not _server_pids(),
        'killed=%d' % killed)

    sec('round %d · 跑 frozen FZJHClient.exe --smoke（不手工起私服）' % no)
    env = os.environ.copy()
    env['QT_QPA_PLATFORM'] = 'offscreen'
    saw_port = threading.Event()
    saw_srv = threading.Event()
    stop = threading.Event()

    def poll():
        n = 0
        while not stop.is_set():
            if port_open(PORT, timeout=0.2):
                saw_port.set()
            n += 1
            if n % 5 == 0 and _server_pids():   # ~1s 查一次进程
                saw_srv.set()
            stop.wait(0.2)

    t = threading.Thread(target=poll, daemon=True)
    t.start()
    try:
        p = subprocess.Popen([CLIENT_EXE, '--smoke'], cwd=APPDIR, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding='utf-8', errors='replace')
        try:
            out, _ = p.communicate(timeout=RUN_TIMEOUT)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            rc = -999
    finally:
        stop.set()
        t.join(timeout=2)

    tail = '\n'.join(out.splitlines()[-6:]) if out else '(no output)'
    chk('R%d frozen --smoke rc=0' % no, rc == 0, 'rc=%s; %s' % (rc, tail))
    chk('R%d 输出 SMOKE PASS' % no, 'SMOKE PASS' in (out or ''), tail)
    chk('R%d 期间 7900 曾监听' % no, saw_port.is_set())
    chk('R%d 期间出现 FZJHServer.exe（自证自起）' % no, saw_srv.is_set())
    chk('R%d 退出后 7900 释放' % no, not port_open(PORT))
    chk('R%d 退出后无残留 FZJHServer.exe' % no, not _server_pids())
    ok = (rc == 0 and 'SMOKE PASS' in (out or '') and saw_port.is_set()
          and saw_srv.is_set() and not port_open(PORT) and not _server_pids())
    return ok, tail


def main():
    sec('0. 产物与守卫前置')
    chk('FZJHClient.exe 存在', os.path.isfile(CLIENT_EXE), CLIENT_EXE)
    chk('FZJHServer.exe 存在（UI-06E）', os.path.isfile(SERVER_EXE), SERVER_EXE)
    bi = os.path.join(APPDIR, 'BUILD_INFO.txt')
    commit = ''
    if os.path.isfile(bi):
        for line in open(bi, encoding='utf-8', errors='replace'):
            if line.startswith('source_commit='):
                commit = line.split('=', 1)[1].strip()
    chk('BUILD_INFO source_commit 非空', bool(commit), commit)
    blocked = False
    try:
        _guard_check(OFFICIAL)
    except OSError:
        blocked = True
    chk('socket 守卫对官方 IP 抛错（有效性）', blocked)
    bad_lua = _lua_hardcode()
    chk('dist *.lua 无 E:/PythonProject 硬编码', not bad_lua,
        '%d files' % len(bad_lua))
    if not os.path.isfile(CLIENT_EXE) or not os.path.isfile(SERVER_EXE):
        print('\nRESULT: FAIL（产物缺失，请先 build_exe.py）')
        return 1

    snap = snapshot_states()
    results = []
    try:
        for no in (1, 2):
            ok, _ = run_round(no)
            results.append(ok)
            restore_states(snap)     # 每轮后还原，保证两轮同基线
    finally:
        restore_states(snap)
        # 兜底：若异常退出，只清自己的 FZJHServer.exe，等端口释放
        _kill_residual()
        _wait_7900_free()
        socket.socket.connect = _ORIG_CONNECT
        socket.create_connection = _ORIG_CREATE

    chk('两轮一致 PASS', results == [True, True], str(results))
    print('\nRESULT: %s（%d 项通过 / %d 项失败；两轮 %s）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS), results))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
