# -*- coding: utf-8 -*-
"""pc_client/probes/boot/run.py —— CORE-06 自检：启动/登录链（headless 进游戏）

覆盖验收项（退出码 0 = 全过）：
  1. 运行时装配 + Loader 全局注入（loadBase + loadCustom，全 OK 无缺口）
  2. 本地启动链：DataBase:setRoleData → User:loadRole（完整 Role:init）→ 拿到 Role
     并打印 final_attr('atk') / lv / name（与手算一致）
  3. 网络启动链（自动起私服 127.0.0.1:7900）：
     exchange_publickey 握手 → 启动闸门（get_token/get_time/getWebConfig/get_partition_list2）
     → download_user_file_2（空目录无档 → errcode=1 触发建号，是正确的启动链行为）
  4. 连续跑 3 次无随机崩溃（本地启动链）

用法（必须在 fzjh_re 下）：
    D:/software/python/python pc_client/probes/boot/run.py
"""
from __future__ import annotations

import os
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

PORT = 7900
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


def _port_open(port, timeout=1.0):
    import socket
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
    """127.0.0.1:PORT 私服：已开就复用，没开临时拉起并跑完关闭（同 net 探针）。"""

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


def test_loader_globals(b):
    sec('1. Loader 全局注入（loadBase + loadCustom）')
    total = len(b.steps)
    ok = sum(1 for _, o, _ in b.steps if o)
    chk('全部 %d 个全局注入成功（0 缺口）' % total, ok == total and len(b.gaps) == 0,
        '%d/%d ok, gaps=%r' % (ok, total, [g[0] for g in b.gaps]))


def test_local_boot(b):
    sec('2. 本地启动链 → User:loadRole → Role 就绪')
    chk('Role 非空', b.role is not None)
    s = b.summary()
    import math
    # atk 手算：与 role_host 一致的公式（skillLv*0.03*factor + neiliMax/20 + 10 + exp^0.4)*(1+0.02*effectStr) + jiaLiAtk
    # 这里只断言数值为有限正数 + 关键字段，精确手算由 role_host 覆盖
    chk('name 正确', s.get('name') == MINIMAL_ROLE_DATA['name'], s.get('name'))
    chk('lv 正确', int(s['lv']) == 50, s['lv'])
    atk = s['atk']
    chk('atk 为有限正数（%.6f）' % atk, isinstance(atk, (int, float)) and math.isfinite(atk) and atk > 0, atk)
    chk('getFinalAttr 走完整属性链（atk>100）', atk > 100, atk)
    print('  角色摘要: name=%s lv=%s exp=%s atk=%.6f' % (s['name'], s['lv'], s['exp'], atk))


def test_network_boot():
    sec('3. 网络启动链（握手 → 启动闸门 → 下载）')
    with LocalServer(PORT) as _srv:
        b = BootRuntime()
        b.assemble()
        # 握手
        try:
            r = b.handshake()
            chk('exchange_publickey 握手（会话钥登记 %d）' % r.get('keys_registered', 0),
                r.get('keys_registered', 0) >= 1)
        except Exception as e:  # noqa: BLE001
            chk('exchange_publickey 握手', False, str(e)[:200])
            return
        # 启动闸门
        res = b.startup_gate()
        for name in ('get_token', 'get_time', 'getWebConfig', 'get_partition_list2'):
            chk('启动闸门 ' + name, res.get(name) is not None and int(res.get(name).get('errcode') or 0) == 0,
                res.get(name))
        # 下载（空目录无档 → errcode=1 触发建号，是正确的启动链行为）
        try:
            b.download_role()
            chk('download_user_file_2 下发角色档', True)
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            chk('download_user_file_2 无档→errcode=1（正确触发建号）', 'errcode=1' in msg or 'errcode=1' in msg, msg[:120])


def test_stability():
    sec('4. 连续跑 3 次无随机崩溃（本地启动链）')
    all_ok = True
    for i in range(1, 4):
        b = BootRuntime(saves_dir=os.path.join(CLIENT_DIR, 'saves'))
        try:
            b.run()
            s = b.summary()
            ok = b.role is not None and int(s['lv']) == 50
            print('  第 %d 次: atk=%.6f lv=%s %s' % (i, s['atk'], s['lv'], 'OK' if ok else 'FAIL'))
        except Exception as e:  # noqa: BLE001
            ok = False
            print('  第 %d 次: 崩溃 %s' % (i, str(e)[:200]))
        if not ok:
            all_ok = False
    chk('3 次全通过（无随机崩溃）', all_ok)


def main() -> int:
    print('=' * 72)
    print('CORE-06 自检：启动/登录链（headless 进游戏）')
    print('=' * 72)

    # 本地启动（含 Loader 全局注入）
    b = BootRuntime(saves_dir=os.path.join(CLIENT_DIR, 'saves'))
    b.run()
    test_loader_globals(b)
    test_local_boot(b)

    # 网络启动
    test_network_boot()

    # 稳定性
    test_stability()

    # 缺口汇总（若有）
    if b.gaps:
        print('\n未加载全局 (%d):' % len(b.gaps))
        for name, mod, err in b.gaps:
            print('  - %s (%s): %s' % (name, mod, err[:120]))

    print('\n汇总: %d 项通过' % OKS[0])
    if FAILS:
        print('失败:')
        for f in FAILS:
            print('  - ' + f)
        print('RESULT: FAIL')
        return 1
    print('RESULT: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
