# -*- coding: utf-8 -*-
"""packaging/launcher.py —— 私服生命周期（127.0.0.1:7900）

ensure_server()：端口已开则复用（不杀别人的进程）；空闲则拉起私服，等端口就绪（≤30s）。
stop()：只终止自己拉起的进程；未拉起时不碰端口。

两种模式（UI-06E）：
  * 源码模式：定位 fz_boot_server.py，用 sys.executable（解释器等）起脚本 —— 逻辑不变。
  * 冻结模式（sys.frozen 或 exe 且同目录 _internal）：**绝不拿 sys.executable 当 python**
    （冻结后它是 FZJHClient.exe 本身）。优先起同目录 FZJHServer.exe；其次 FZJH_PYTHON
    环境变量 + 同目录 jhserver/fz_boot_server.py；都没有时抛可读错误（不静默）。

两模式统一 ``--port 7900 --no-relay --no-snapshot``，找不到/超时抛 RuntimeError。
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time

PORT = 7900
HOST = '127.0.0.1'
SERVER_ARGS = ('--no-relay', '--no-snapshot')


def _here():
    return os.path.dirname(os.path.abspath(__file__))


def port_open(port=PORT, host=HOST, timeout=0.3):
    """端口是否有 LISTENING（可 connect）。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def is_frozen():
    """是否冻结分发：sys.frozen 为真，或 sys.executable 是 .exe 且同目录有 _internal。"""
    if getattr(sys, 'frozen', False):
        return True
    exe = os.path.abspath(sys.executable or '')
    if exe.lower().endswith('.exe') and os.path.isdir(
            os.path.join(os.path.dirname(exe), '_internal')):
        return True
    return False


def exe_dir():
    """冻结后 exe 所在目录（源码模式为 sys.executable 所在目录）。"""
    return os.path.dirname(os.path.abspath(sys.executable or ''))


def find_server_exe():
    """冻结模式：定位 FZJHServer.exe（exe 同级 → server/ 子目录）。"""
    d = exe_dir()
    for p in (os.path.join(d, 'FZJHServer.exe'),
              os.path.join(d, 'server', 'FZJHServer.exe')):
        if os.path.isfile(p):
            return p
    return None


def find_server_script(root=None):
    """定位 fz_boot_server.py：显式 root/jhserver → pc_client 父目录 → exe 同级 jhserver。"""
    here = _here()
    pc_client = os.path.dirname(here)
    repo = os.path.dirname(pc_client)
    candidates = []
    if root:
        candidates.append(os.path.join(root, 'jhserver', 'fz_boot_server.py'))
    candidates += [
        os.path.join(repo, 'jhserver', 'fz_boot_server.py'),
        os.path.join(os.path.dirname(repo), 'jhserver', 'fz_boot_server.py'),
        os.path.join(here, 'jhserver', 'fz_boot_server.py'),
        os.path.join(os.getcwd(), 'jhserver', 'fz_boot_server.py'),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def _frozen_launch(port=PORT, root=None):
    """冻结模式返回 (cmd, workdir)；找不到抛可读错误。绝不用 sys.executable 当 python。"""
    srv_exe = find_server_exe()
    if srv_exe:
        return [srv_exe, '--port', str(port)] + list(SERVER_ARGS), os.path.dirname(srv_exe)
    # 次选：显式 FZJH_PYTHON + 同目录 jhserver/fz_boot_server.py
    py = os.environ.get('FZJH_PYTHON')
    script = find_server_script(root)
    if py and script:
        return [py, os.path.basename(script), '--port', str(port)] + list(SERVER_ARGS), \
            os.path.dirname(script)
    raise RuntimeError(
        '冻结模式找不到私服：未发现同目录 FZJHServer.exe，且未设置 FZJH_PYTHON。'
        '请确认分发包完整（server/FZJHServer.exe），或手动启动私服：'
        'FZJH_PYTHON=<python.exe> 后运行 jhserver/fz_boot_server.py --port 7900 '
        '--no-relay --no-snapshot，再重启客户端。')


def ensure_server(port=PORT, root=None, timeout=30.0, log_path=None):
    """确保私服在跑。返回 (reused, proc)：reused=True 表示复用已有，proc=None。

    空闲则拉起子进程并等端口；超时/找不到抛 RuntimeError（可读）。
    """
    if port_open(port):
        return True, None
    if is_frozen():
        cmd, workdir = _frozen_launch(port, root)
    else:
        script = find_server_script(root)
        if not script:
            raise RuntimeError(
                '找不到私服 fz_boot_server.py（已找 ROOT/jhserver 与 exe 同级 jhserver/）。'
                '请确认分发包带 jhserver 运行集，或在源码目录运行。')
        workdir = os.path.dirname(script)
        cmd = [sys.executable, os.path.basename(script),
               '--port', str(port), '--no-relay', '--no-snapshot']
    log = None
    if log_path:
        try:
            log = open(log_path, 'w', encoding='utf-8', errors='replace')
        except OSError:
            log = None
    try:
        proc = subprocess.Popen(cmd, cwd=workdir,
                                stdout=log or subprocess.DEVNULL,
                                stderr=subprocess.STDOUT)
    except Exception as exc:  # noqa: BLE001
        if log:
            log.close()
        raise RuntimeError('启动私服失败: %s' % exc)

    deadline = time.time() + timeout
    while time.time() < deadline:
        if port_open(port):
            return False, proc
        if proc.poll() is not None:
            tail = ''
            if log_path and os.path.isfile(log_path):
                try:
                    tail = open(log_path, encoding='utf-8', errors='replace').read()[-300:]
                except OSError:
                    pass
            raise RuntimeError('私服进程提前退出 rc=%s；日志尾部: %s' % (proc.poll(), tail))
        time.sleep(0.2)
    stop(proc)
    raise RuntimeError('私服启动超时（>%ss，端口 %d 未就绪）' % (timeout, port))


def stop(proc):
    """只终止自己拉起的进程（proc=None 时什么都不做）。"""
    if proc is None:
        return
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    except Exception:  # noqa: BLE001
        pass
