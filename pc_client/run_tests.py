# -*- coding: utf-8 -*-
"""pc_client/run_tests.py —— INT-02 回归测试套件（一条命令串行跑全量自检）

用法（必须在 fzjh_re 下，解释器用 D:/software/python/python）：
    D:/software/python/python pc_client/run_tests.py
    D:/software/python/python pc_client/run_tests.py --only net boot   # 只跑子集（调试用）
    D:/software/python/python pc_client/run_tests.py --list
    D:/software/python/python pc_client/run_tests.py --report <path>

行为：
  * 串行执行 TESTS 列表（storage → cc → bus → net → third → role → skill → boot → fight
    → replay → meridian → task → map → biwu → challenge → activity → ui(UI-01)
    → ui --panels A(UI-02) → ui/fight_demo(UI-04) → core/loader.py → lua_host.py
    → role_host.py → core/loop.py；INT-02H 补入 biwu/challenge/activity 后共 23 项）。
  * 每一项的 PASS 判定：退出码 == 0（且输出中不得出现 `RESULT: FAIL` 行）；超时/异常 ⇒ FAIL。
  * 任一失败 ⇒ 整体退出码 1；全绿 ⇒ 退出码 0。
  * 私服残留处理：net/boot/replay/biwu/activity 探针会自启 127.0.0.1:7900 的 jhserver；
    套件在每个 "会起私服"的探针前后都会检查端口，发现残留的 fz_boot_server 进程就
    taskkill 清掉（只杀命令行含 fz_boot_server 的 python 进程，不碰无关服务），保证反复跑结果一致。
  * 共享状态保护（INT-02H）：biwu/challenge/activity 标记 preserve_state，执行前快照
    jhserver/data 下角色状态（wallet / items_state / action_festival_state /
    shop_store_state / biwu_state，含 jhserver 根级 legacy 候选），执行后按字节原样还原，
    并清理运行期新建的状态残留——即使探针中途超时/异常，biwu_state.json 等也会恢复。
  * 临时目录清理：套件开始/每项结束后清理探针产生的临时目录/文件
    （前缀 fz_task_ / fz_replay_ / fzjh_storage_probe_ / fzjh_zip_import_ / fzjh_v2_）。
  * fixture 保护：replay 探针会重新录制并覆盖 `pc_client/fixtures/*.json`（内容是带时间戳的
    响应，属 CORE-07 产物、非本任务所有权）；套件在 replay 执行前快照该目录（内容 + mtime ns），
    执行后原样还原，避免每次跑回归都把 fixtures 改脏。
  * 每次运行覆盖生成 `pc_client/tests/test_report.md`（每项名称/命令/结果/耗时/尾部关键输出）。
"""
from __future__ import annotations

import argparse
import datetime
import glob
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/
ROOT = os.path.dirname(HERE)                              # fzjh_re/
PY = sys.executable
PORT = 7900
DEFAULT_REPORT = os.path.join(HERE, 'tests', 'test_report.md')
FIXTURE_DIR = os.path.join(HERE, 'fixtures')               # replay 探针会重写，跑完还原

# 探针自启私服的端口（LocalServer / BootRuntime 网络模式）
SERVER_PORT = PORT
# 探针临时目录/文件前缀（只清这些，避免误删系统临时文件）
TEMP_PREFIXES = ('fz_task_', 'fz_replay_', 'fzjh_storage_probe_', 'fzjh_zip_import_', 'fzjh_v2_')
# 会自启 / 复用 127.0.0.1:7900 私服的探针
SERVER_PROBES = ('net', 'boot', 'replay', 'biwu', 'activity')
# 共享运行期状态文件名（INT-02H：biwu/challenge/activity 跑前快照、跑后按字节还原）
JH_ROOT = os.path.join(ROOT, 'jhserver')
JH_DATA_USERS = os.path.join(JH_ROOT, 'data', 'users')
STATE_NAMES = ('wallet.json', 'items_state.json', 'action_festival_state.json',
               'shop_store_state.json', 'biwu_state.json')


@dataclass
class TestItem:
    name: str            # 短名（报告 / --only 用）
    title: str           # 中文说明
    args: list           # 传给子进程的参数（相对 fzjh_re）
    timeout: float = 240.0
    needs_server: bool = False
    preserve_fixtures: bool = False   # 跑完把 pc_client/fixtures/ 还原成跑前快照
    preserve_state: bool = False      # 跑完把 jhserver 共享状态文件还原成跑前快照


# 顺序 = 任务卡点名顺序（串行）
TESTS = [
    TestItem('storage', 'CORE-01 存档持久化 / DataBase 真实化',
             ['pc_client/probes/storage/run.py']),
    TestItem('cc', 'CORE-02 cc.* 无头核心桩 + 调度器',
             ['pc_client/probes/cc/run.py']),
    TestItem('bus', 'CORE-04 事件/协程底座（MainCoroutinePool/MessageCenter）',
             ['pc_client/probes/bus/run.py'], timeout=180.0),
    TestItem('net', 'CORE-05 网络传输 + 加解密 + 签名 + 握手（自启私服）',
             ['pc_client/probes/net/run.py'], needs_server=True),
    TestItem('third', 'CORE-03 third.* 库 shim',
             ['pc_client/probes/third/run.py']),
    TestItem('role', 'MOD-01 角色 / 装备 / 背包 / 物品',
             ['pc_client/probes/role/run.py']),
    TestItem('skill', 'MOD-02 武学 / 技能',
             ['pc_client/probes/skill/run.py']),
    TestItem('boot', 'CORE-06 启动/登录链（本地档 + 私服网络闸门）',
             ['pc_client/probes/boot/run.py'], needs_server=True),
    TestItem('fight', 'MOD-06 战斗系统（固定种子无头战斗）',
             ['pc_client/probes/fight/run.py'], timeout=300.0),
    TestItem('replay', 'CORE-07 录制 / 回放 / 日志 / 未定义全局守卫',
             ['pc_client/probes/replay/run.py'], needs_server=True, preserve_fixtures=True),
    TestItem('meridian', 'MOD-03 经脉 / 神兵 / 拳脚 / 自创武学 / 领悟',
             ['pc_client/probes/meridian/run.py']),
    TestItem('task', 'MOD-04 任务系统（主线 / 师门 / 师门建设 / 日常）',
             ['pc_client/probes/task/run.py']),
    TestItem('map', 'MOD-05 地图 / 行动 / 移动 / 挂机',
             ['pc_client/probes/map/run.py']),
    TestItem('biwu', 'MOD-08 比武 / PVP 匹配 / 战报 / 领奖（自启私服）',
             ['pc_client/probes/biwu/run.py'], needs_server=True, preserve_state=True),
    TestItem('challenge', 'MOD-10 挑战地图 / 梦境 / 传承 / 师门 / 杂项',
             ['pc_client/probes/challenge/run.py'], preserve_state=True),
    TestItem('activity', 'MOD-09 活动 / 商城 / 钱包 / 邮件（真实购买/签到/元旦，自启私服）',
             ['pc_client/probes/activity/run.py'], needs_server=True, preserve_state=True),
    TestItem('ui', 'UI-01 PyQt5 UI 框架 / 通用控件 / Lua 桥（默认无参 offscreen）',
             ['pc_client/probes/ui/run.py']),
    TestItem('ui_panels_a', 'UI-02 核心界面组 A（--panels A）',
             ['pc_client/probes/ui/run.py', '--panels', 'A']),
    TestItem('ui_fight_demo', 'UI-04 战斗演出（offscreen 事件驱动）',
             ['pc_client/probes/ui/fight_demo.py']),
    TestItem('core_loader', 'CORE-00 shim 装配 + 全局检查',
             ['pc_client/core/loader.py']),
    TestItem('lua_host', 'lua_host 公式/属性宿主冒烟',
             ['pc_client/lua_host.py']),
    TestItem('role_host', 'role_host 属性链 9 项对拍',
             ['pc_client/role_host.py']),
    TestItem('core_loop', 'CORE-04 主循环冒烟（MainLoop）',
             ['pc_client/core/loop.py']),
]


# ---------------------------------------------------------------------------
# 环境清理：残留私服（127.0.0.1:7900）
# ---------------------------------------------------------------------------
def _port_open(port=SERVER_PORT, timeout=0.3):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect(('127.0.0.1', int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _listening_pids(port=SERVER_PORT):
    """通过 netstat 找监听该端口的 PID（Windows）；非 Windows 返回空集合。"""
    pids = set()
    if os.name != 'nt':
        return pids
    try:
        r = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=15)
    except Exception:  # noqa: BLE001
        return pids
    for line in (r.stdout or '').splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != 'TCP':
            continue
        if parts[3].upper() != 'LISTENING':
            continue
        if parts[1].endswith(':%d' % int(port)):
            try:
                pids.add(int(parts[4]))
            except ValueError:
                pass
    return pids


def _cmdline(pid):
    """取进程命令行（Windows: PowerShell CIM）。失败返回空串。"""
    if os.name == 'nt':
        ps = "(Get-CimInstance Win32_Process -Filter 'ProcessId=%d').CommandLine" % int(pid)
        try:
            r = subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                               capture_output=True, text=True, encoding='utf-8',
                               errors='replace', timeout=20)
            return (r.stdout or '').strip()
        except Exception:  # noqa: BLE001
            return ''
    return ''


def _kill_pid(pid):
    if os.name == 'nt':
        try:
            # 不读 taskkill 输出（中文系统是 GBK，避免解码坑）
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(int(pid))],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        except Exception:  # noqa: BLE001
            pass
    else:
        try:
            os.kill(int(pid), 9)
        except Exception:  # noqa: BLE001
            pass


def cleanup_stale_server(context=''):
    """清理残留在 127.0.0.1:7900 的 fz_boot_server 进程；返回说明列表。"""
    notes = []
    if not _port_open(SERVER_PORT):
        return notes
    pids = _listening_pids(SERVER_PORT)
    killed = []
    foreign = []
    for pid in sorted(pids):
        cmd = _cmdline(pid)
        if 'fz_boot_server' in cmd.lower():
            _kill_pid(pid)
            killed.append((pid, cmd[:160]))
        else:
            foreign.append((pid, cmd[:160] or '<unknown cmdline>'))
    if killed:
        for pid, cmd in killed:
            notes.append('%s发现残留私服 pid=%d，已结束（%s）' % (
                (context + '：') if context else '', pid, cmd or 'fz_boot_server.py'))
        # 等端口释放
        t0 = time.time()
        while time.time() - t0 < 6.0 and _port_open(SERVER_PORT):
            time.sleep(0.1)
        if _port_open(SERVER_PORT):
            notes.append('端口 %d 仍被占用（结束进程后未释放）' % SERVER_PORT)
    if foreign:
        for pid, cmd in foreign:
            notes.append('%s端口 %d 被非 fz_boot_server 进程占用 pid=%d（%s）' % (
                (context + '：') if context else '', SERVER_PORT, pid, cmd))
    if not pids and _port_open(SERVER_PORT):
        notes.append('端口 %d 在监听但未找到 PID（探针将尝试复用）' % SERVER_PORT)
    return notes


# ---------------------------------------------------------------------------
# 环境清理：探针临时目录
# ---------------------------------------------------------------------------
def _temp_dir():
    return tempfile.gettempdir()


def _temp_entries():
    try:
        return set(os.listdir(_temp_dir()))
    except OSError:
        return set()


def _remove_temp_entries(names):
    removed = []
    base = _temp_dir()
    for name in sorted(names):
        if not name.startswith(TEMP_PREFIXES):
            continue
        p = os.path.join(base, name)
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p, ignore_errors=True)
            else:
                os.remove(p)
            removed.append(name)
        except OSError:
            pass
    return removed


def cleanup_leftover_temp():
    """清理上次残留的探针临时目录（只匹配已知前缀）。"""
    names = {n for n in _temp_entries() if n.startswith(TEMP_PREFIXES)}
    removed = _remove_temp_entries(names)
    return ['清理残留临时项 %d 个（%s）' % (len(removed), ', '.join(removed[:4]) + (
        ' …' if len(removed) > 4 else ''))] if removed else []


# ---------------------------------------------------------------------------
# fixture 保护：replay 探针会重新录制覆盖 pc_client/fixtures/*.json（CORE-07 产物）
#   —— 执行前快照（字节 + atime/mtime ns），执行后原样还原，避免把别人的产物改脏
# ---------------------------------------------------------------------------
def snapshot_files(dirpath):
    saved = {}
    if not os.path.isdir(dirpath):
        return saved
    for root, _dirs, files in os.walk(dirpath):
        for fn in files:
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, dirpath)
            try:
                st = os.stat(p)
                with open(p, 'rb') as f:
                    saved[rel] = (f.read(), st.st_atime_ns, st.st_mtime_ns)
            except OSError:
                pass
    return saved


def restore_files(dirpath, saved):
    """把目录还原成 saved 快照（内容 + atime/mtime ns）。返回 (写回数, 删除数)。"""
    touched = 0
    removed = 0
    if os.path.isdir(dirpath):
        for root, _dirs, files in os.walk(dirpath):
            for fn in files:
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, dirpath)
                if rel not in saved:
                    try:
                        os.remove(p)
                        removed += 1
                    except OSError:
                        pass
    for rel, (data, atime_ns, mtime_ns) in saved.items():
        p = os.path.join(dirpath, rel)
        same = False
        try:
            if os.path.isfile(p) and os.path.getsize(p) == len(data):
                st = os.stat(p)
                if st.st_mtime_ns == mtime_ns:
                    with open(p, 'rb') as f:
                        same = (f.read() == data)
        except OSError:
            same = False
        if same:
            continue
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'wb') as f:
                f.write(data)
            try:
                os.utime(p, ns=(atime_ns, mtime_ns))
            except OSError:
                pass
            touched += 1
        except OSError:
            pass
    return touched, removed


# ---------------------------------------------------------------------------
# 共享状态保护（INT-02H）：biwu/challenge/activity 会改写 jhserver/data 下状态
#   biwu 探针自身会重置/还原 biwu_state.json，activity 自身快照 wallet/items/festival/store，
#   套件再在进程外按字节快照兜底：探针超时/异常退出也能原样还原，并清理运行期新建残留。
# ---------------------------------------------------------------------------
def state_paths():
    files = []
    for n in STATE_NAMES:
        files += glob.glob(os.path.join(JH_DATA_USERS, '*', n))
        files += glob.glob(os.path.join(JH_DATA_USERS, '*', 'roles', '*', 'state', n))
    for n in STATE_NAMES:
        # 根级 legacy 候选（含不存在项，便于识别并清理运行期新建的残留）
        files.append(os.path.join(JH_ROOT, n))
    return sorted(set(os.path.normpath(p) for p in files))


def snapshot_states():
    snap = {}
    for p in state_paths():
        try:
            with open(p, 'rb') as f:
                snap[p] = f.read()
        except OSError:
            snap[p] = None
    return snap


def restore_states(saved):
    """按字节还原状态文件；跑前不存在的根级候选若被新建则删除。返回 (写回数, 清理数)。"""
    written = 0
    removed = 0
    for p, data in saved.items():
        try:
            if data is None:
                if os.path.isfile(p):
                    os.remove(p)
                    removed += 1
                continue
            cur = None
            if os.path.isfile(p):
                with open(p, 'rb') as f:
                    cur = f.read()
            if cur != data:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f:
                    f.write(data)
                written += 1
        except OSError:
            pass
    return written, removed


# ---------------------------------------------------------------------------
# 子进程执行
# ---------------------------------------------------------------------------
def _child_env():
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    env.setdefault('QT_QPA_PLATFORM', 'offscreen')
    return env


def _kill_tree(proc):
    if os.name == 'nt':
        try:
            # 不读 taskkill 输出（中文系统是 GBK，避免解码坑）
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            return
        except Exception:  # noqa: BLE001
            pass
    try:
        proc.kill()
    except Exception:  # noqa: BLE001
        pass


def _cmd_str(args):
    def q(a):
        return '"%s"' % a if (' ' in a or '\t' in a) else a
    return ' '.join(q(a) for a in [PY] + list(args))


def run_item(item: TestItem, timeout=None):
    """串行跑一项探针，返回结果 dict。"""
    to = float(timeout or item.timeout)
    cmd = [PY] + list(item.args)
    script = os.path.join(ROOT, item.args[0])
    res = {
        'name': item.name, 'title': item.title, 'args': list(item.args),
        'cmd': _cmd_str(item.args), 'needs_server': item.needs_server,
        'ok': False, 'rc': None, 'timed_out': False, 'elapsed': 0.0,
        'output': '', 'note': '', 'started': datetime.datetime.now().strftime('%H:%M:%S'),
    }
    if not os.path.isfile(script):
        res['note'] = '脚本不存在: %s' % script
        return res
    env = _child_env()
    t0 = time.time()
    try:
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding='utf-8', errors='replace', env=env)
    except Exception as e:  # noqa: BLE001
        res['elapsed'] = time.time() - t0
        res['note'] = '启动失败: %s' % e
        return res
    try:
        out, _ = proc.communicate(timeout=to)
    except subprocess.TimeoutExpired:
        res['timed_out'] = True
        _kill_tree(proc)
        try:
            out, _ = proc.communicate(timeout=10)
        except Exception:  # noqa: BLE001
            out = ''
    res['elapsed'] = time.time() - t0
    out = out or ''
    res['output'] = out
    res['rc'] = proc.returncode
    fail_marker = bool(re.search(r'(?m)^\s*RESULT:\s*FAIL\b', out))
    res['ok'] = (not res['timed_out']) and proc.returncode == 0 and not fail_marker
    if res['timed_out']:
        res['note'] = '超时（>%.0fs）被终止' % to
    elif fail_marker and proc.returncode == 0:
        res['note'] = '输出含 RESULT: FAIL 但退出码 0'
    elif proc.returncode != 0:
        res['note'] = '退出码 %s' % proc.returncode
    return res


# ---------------------------------------------------------------------------
# 输出 / 报告
# ---------------------------------------------------------------------------
def tail_lines(text, n, maxlen=220):
    lines = [ln.rstrip() for ln in (text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')]
    lines = [ln for ln in lines if ln.strip()]
    tail = lines[-n:] if n > 0 else lines
    return [ln if len(ln) <= maxlen else ln[:maxlen] + ' …' for ln in tail]


def _fmt_secs(s):
    return '%.2fs' % s


def build_report(results, total_elapsed, started_at, argv, cleanup_notes):
    passed = sum(1 for r in results if r['ok'])
    failed = len(results) - passed
    lines = []
    lines.append('# 回归测试报告（INT-02 / INT-02H）')
    lines.append('')
    lines.append('- 时间: %s' % started_at)
    lines.append('- 解释器: `%s`（Python %s）' % (PY, sys.version.split()[0]))
    lines.append('- 工作目录: `%s`' % ROOT.replace('\\', '/'))
    lines.append('- 命令: `%s`' % ' '.join(
        ['"' + PY + '"' if ' ' in PY else PY, 'pc_client/run_tests.py'] + list(argv)))
    lines.append('- 套件: 全量 %d 项（本次执行 %d 项；INT-02H 补入 biwu / challenge / activity）' % (
        len(TESTS), len(results)))
    lines.append('- 判定: 每项退出码为 0 且输出无 `RESULT: FAIL` 行才算 PASS')
    lines.append('- 结果: **%s** — 通过 %d / 失败 %d，总耗时 %s' % (
        'PASS' if failed == 0 else 'FAIL', passed, failed, _fmt_secs(total_elapsed)))
    lines.append('- 环境清理: %s' % ('；'.join(cleanup_notes) if cleanup_notes else '无残留（无需清理）'))
    lines.append('')
    lines.append('## 汇总')
    lines.append('')
    lines.append('| # | 名称 | 说明 | 结果 | 耗时 | 命令 |')
    lines.append('|---|---|---|---|---|---|')
    for i, r in enumerate(results, 1):
        lines.append('| %d | `%s` | %s | %s | %s | `%s` |' % (
            i, r['name'], r['title'], 'PASS' if r['ok'] else '**FAIL**',
            _fmt_secs(r['elapsed']), r['cmd'].replace('|', '\\|')))
    lines.append('')
    lines.append('## 详情')
    lines.append('')
    for i, r in enumerate(results, 1):
        lines.append('### %d. %s —— %s' % (i, r['name'], ('PASS' if r['ok'] else 'FAIL')))
        lines.append('')
        lines.append('- 说明: %s' % r['title'])
        lines.append('- 命令: `%s`' % r['cmd'])
        lines.append('- 结果: %s（rc=%s%s）' % (
            'PASS' if r['ok'] else 'FAIL', r['rc'],
            ('，' + r['note']) if r['note'] else ''))
        lines.append('- 耗时: %s（开始 %s）' % (_fmt_secs(r['elapsed']), r['started']))
        n = 30 if not r['ok'] else 12
        tail = tail_lines(r['output'], n)
        lines.append('- 尾部关键输出（最后 %d 行）:' % len(tail))
        lines.append('')
        lines.append('~~~text')
        if tail:
            lines.extend(tail)
        else:
            lines.append('(无输出)')
        lines.append('~~~')
        lines.append('')
    return '\n'.join(lines) + '\n'


def write_report(path, content):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def _select(items, only):
    if not only:
        return list(items)
    keys = []
    for o in only:
        keys.extend([x.strip().lower() for x in str(o).split(',') if x.strip()])
    picked = [it for it in items if any(k in it.name.lower() for k in keys)]
    return picked


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(
        prog='run_tests.py',
        description='INT-02 回归测试套件：一条命令串行跑全量自检（退出码 0 = 全绿）')
    ap.add_argument('--only', nargs='+', default=None,
                    metavar='NAME',
                    help='只跑名称包含这些子串的项（可逗号分隔；调试用，默认全量）')
    ap.add_argument('--list', action='store_true', help='列出全部测试项后退出')
    ap.add_argument('--report', default=DEFAULT_REPORT, help='报告输出路径（默认 pc_client/tests/test_report.md）')
    ap.add_argument('--timeout', type=float, default=None,
                    help='覆盖每项超时秒数（默认按各测试项设定，240s 左右）')
    args = ap.parse_args(argv)

    items = _select(TESTS, args.only)
    if args.list:
        for i, it in enumerate(TESTS, 1):
            print('%2d. %-14s %s' % (i, it.name, it.title))
        return 0
    if not items:
        print('[!] --only 没有匹配到任何测试项；--list 查看名称')
        return 2

    cleanup_notes = []
    started_at = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    t_all = time.time()

    print('=' * 78)
    print('INT-02 回归测试套件 · 共 %d 项 · 串行执行 · 解释器 %s' % (len(items), PY))
    print('=' * 78)

    # 套件开始前：清掉上次残留的私服 / 临时目录
    cleanup_notes += cleanup_stale_server('套件开始前')
    cleanup_notes += cleanup_leftover_temp()

    results = []
    for idx, item in enumerate(items, 1):
        # 会起私服的探针：执行前确保端口干净（不留上一个探针的私服）
        if item.needs_server:
            cleanup_notes += cleanup_stale_server('执行 %s 前' % item.name)
        before_temp = _temp_entries()
        fx_saved = snapshot_files(FIXTURE_DIR) if item.preserve_fixtures else None
        st_saved = snapshot_states() if item.preserve_state else None
        res = run_item(item, timeout=args.timeout)
        # 执行后：共享状态按字节原样还原（biwu_state.json 等；超时/异常也会还原）
        if st_saved is not None:
            st_written, st_removed = restore_states(st_saved)
            if st_written or st_removed:
                cleanup_notes.append('%s 还原 jhserver 状态文件（写回 %d / 清理新建 %d）' % (
                    item.name, st_written, st_removed))
        # 执行后：还原被探针重写的 fixture（fingerprint 保持与跑前一致）
        if fx_saved is not None:
            fx_touched, fx_removed = restore_files(FIXTURE_DIR, fx_saved)
            if fx_touched or fx_removed:
                cleanup_notes.append('%s 还原 pc_client/fixtures（写回 %d / 删除 %d）' % (
                    item.name, fx_touched, fx_removed))
        # 执行后：清理本项留下的私服 / 临时目录
        if item.needs_server or _port_open(SERVER_PORT):
            cleanup_notes += cleanup_stale_server('执行 %s 后' % item.name)
        removed = _remove_temp_entries(_temp_entries() - before_temp)
        if removed:
            cleanup_notes.append('%s 清理临时项 %d 个' % (item.name, len(removed)))
        results.append(res)
        mark = 'PASS' if res['ok'] else 'FAIL'
        extra = ('  # ' + res['note']) if res['note'] else ''
        print('[%2d/%2d] %-14s %s  %7s%s' % (
            idx, len(items), res['name'], mark, _fmt_secs(res['elapsed']), extra), flush=True)
        if not res['ok']:
            for ln in tail_lines(res['output'], 12, maxlen=180):
                print('        | ' + ln, flush=True)

    total_elapsed = time.time() - t_all
    passed = sum(1 for r in results if r['ok'])
    failed = len(results) - passed

    # 收尾再查一次（防止最后一个探针的私服残留）
    cleanup_notes += cleanup_stale_server('套件结束后')
    removed = _remove_temp_entries({n for n in _temp_entries() if n.startswith(TEMP_PREFIXES)})
    if removed:
        cleanup_notes.append('套件结束后清理临时项 %d 个' % len(removed))

    # 去重清理说明（保持顺序）
    seen = set()
    cleanup_notes = [x for x in cleanup_notes if not (x in seen or seen.add(x))]

    report = build_report(results, total_elapsed, started_at, argv or [], cleanup_notes)
    try:
        write_report(args.report, report)
        report_msg = '报告: %s' % args.report.replace('\\', '/')
    except Exception as e:  # noqa: BLE001
        report_msg = '报告写入失败: %s' % e

    print('-' * 78)
    if failed:
        print('失败项: ' + ', '.join(r['name'] for r in results if not r['ok']))
    print('汇总: 通过 %d / 失败 %d / 共 %d，总耗时 %s' % (passed, failed, len(results), _fmt_secs(total_elapsed)))
    if cleanup_notes:
        print('环境清理: ' + '；'.join(cleanup_notes[:6]) + (' …' if len(cleanup_notes) > 6 else ''))
    print(report_msg)
    print('RESULT:', 'PASS' if failed == 0 else 'FAIL')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
