# -*- coding: utf-8 -*-
"""packaging/launcher.py —— UI-06A 私服生命周期（127.0.0.1:7900）

ensure_server()：端口已开则复用（不杀别人的进程）；空闲则定位 fz_boot_server.py
（ROOT/jhserver 或 exe 同级 jhserver/），用 sys.executable 起
``--port 7900 --no-relay --no-snapshot``，等端口就绪（≤30s）。
stop()：只终止自己拉起的进程；未拉起时不碰端口。
找不到脚本时抛可读错误（GUI 可弹提示，不静默）。
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time

PORT = 7900
HOST = '127.0.0.1'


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


def ensure_server(port=PORT, root=None, timeout=30.0, log_path=None):
    """确保私服在跑。返回 (reused, proc)：reused=True 表示复用已有，proc=None。

    空闲则拉起子进程并等端口；超时/找不到抛 RuntimeError（可读）。
    """
    if port_open(port):
        return True, None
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
