# -*- coding: utf-8 -*-
"""pc_client/probes/_common.py —— 探针公共 harness（INT-05 / R16 收敛）

被 probes/{activity,biwu,boot,homeland,net,replay}/run.py 复用，消除重复的
LocalServer / chk / sec / port_open / read_contract 定义；所有路径由 __file__ 推导，
不含硬编码绝对路径。

提供：
  * FAILS / OKS / chk / sec         —— 断言计数与统一输出（[OK] / [FAIL] / --- 段标题）
  * read_contract(name)             —— 读私服契约源码 jhserver/fz_api/<name>.py（只读）
  * port_open / wait_port_free      —— 本机端口探测（仅 127.0.0.1）
  * LocalServer(port, ...)          —— 127.0.0.1:<port> 私服：已开即复用，没开临时拉起并跑完关闭
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))   # pc_client/probes
PC_CLIENT = os.path.dirname(HERE)                   # pc_client/
ROOT = os.path.dirname(PC_CLIENT)                   # fzjh_re/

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


def read_contract(name):
    """读私服端点契约源码 jhserver/fz_api/<name>.py（只读；缺失返回空串）。"""
    p = os.path.join(ROOT, 'jhserver', 'fz_api', name + '.py')
    return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''


def port_open(port, timeout=1.0):
    """探测 127.0.0.1:<port> 是否有监听；仅连接本机，不触外网。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(('127.0.0.1', int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def wait_port_free(port, timeout=5.0, interval=0.1):
    """等待端口释放（直到 port_open 为 False）；返回是否已释放。"""
    t0 = time.time()
    while port_open(port):
        if time.time() - t0 >= timeout:
            return False
        time.sleep(interval)
    return True


class LocalServer:
    """127.0.0.1:<port> 私服：已开就复用，没开临时拉起并跑完关闭（唯一实现）。

    可选参数保持各探针既有行为/输出文案：
      no_snapshot=True        拉起时追加 --no-snapshot（默认；net 探针传 False 仅 --no-relay）
      reuse_suffix=''         reuse 行后缀（net 传 ' (already running)'）
      fullwidth_secs=False    started 行秒数用全角括号（net 传 True）
      log_tail_on_fail=False  启动失败异常附带日志尾部 2000 字（net 传 True）
    """

    def __init__(self, port=7900, no_snapshot=True, reuse_suffix='',
                 fullwidth_secs=False, log_tail_on_fail=False):
        self.port = int(port)
        self.no_snapshot = bool(no_snapshot)
        self.reuse_suffix = reuse_suffix
        self.fullwidth_secs = bool(fullwidth_secs)
        self.log_tail_on_fail = bool(log_tail_on_fail)
        self.proc = None
        self.log = None

    def __enter__(self):
        if port_open(self.port):
            print('  [server] reuse 127.0.0.1:%d%s' % (self.port, self.reuse_suffix))
            return self
        jh = os.path.join(ROOT, 'jhserver')
        script = os.path.join(jh, 'fz_boot_server.py')
        if not os.path.isfile(script):
            raise RuntimeError('找不到私服脚本: %s' % script)
        self.log = tempfile.TemporaryFile(mode='w+', encoding='utf-8', errors='replace')
        cmd = [sys.executable, 'fz_boot_server.py', '--port', str(self.port), '--no-relay']
        if self.no_snapshot:
            cmd.append('--no-snapshot')
        self.proc = subprocess.Popen(cmd, cwd=jh, stdout=self.log, stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 30:
            if port_open(self.port):
                secs = time.time() - t0
                if self.fullwidth_secs:
                    print('  [server] started jhserver 127.0.0.1:%d（%.1fs）' % (self.port, secs))
                else:
                    print('  [server] started jhserver 127.0.0.1:%d (%.1fs)' % (self.port, secs))
                return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        out = ''
        if self.log_tail_on_fail:
            try:
                self.log.seek(0)
                out = self.log.read()[-2000:]
            except Exception:  # noqa: BLE001
                pass
        self.__exit__(None, None, None)
        if self.log_tail_on_fail:
            raise RuntimeError('私服启动失败（127.0.0.1:%d）:\n%s' % (self.port, out))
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
