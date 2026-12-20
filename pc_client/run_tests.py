# -*- coding: utf-8 -*-
"""pc_client/run_tests.py —— INT-02 回归测试套件（一条命令串行跑全量自检）

用法（必须在 fzjh_re 下，解释器用 D:/software/python/python）：
    D:/software/python/python pc_client/run_tests.py
    D:/software/python/python pc_client/run_tests.py --only net boot   # 只跑子集（调试用）
    D:/software/python/python pc_client/run_tests.py --list
    D:/software/python/python pc_client/run_tests.py --report <path>

行为：
  * 串行执行 TESTS 列表（storage → cc → bus → net → third → role → skill → boot → fight
    → replay → meridian → task → map → biwu → challenge → activity → homeland → e2e →
    assets_extract → ui(UI-01) → ui --panels A(UI-02) → ui --panels B(UI-03) →
    ui/fight_demo(UI-04) → core/loader.py → lua_host.py → role_host.py → core/loop.py；
    INT-02H 补 biwu/challenge/activity，INT-02I 补 homeland/ui_panels_b，
    INT-02J 补 e2e/assets_extract 后共 27 项）。
  * 每一项的 PASS 判定：退出码 == 0（且输出中不得出现 `RESULT: FAIL` 行）；超时/异常 ⇒ FAIL。
  * 任一失败 ⇒ 整体退出码 1；全绿 ⇒ 退出码 0；套件互斥锁被占用 ⇒ 退出码 2。
  * 套件级互斥锁（R17）：套件启动时创建 `.fzjh_suite.lock`（JSON：pid/started/argv），
    检测到存活的其它会话锁即提示并 rc=2 退出（不抢占，避免并行会话互杀私服/互删临时目录）；
    进程已退出的过期锁自动清理；结束时（含异常）释放自己的锁。
  * 独占端口门禁（R17）：起跑时若 7900/7917 已被外部会话占用 → 不抢杀，直接 rc=2 提示退出
    （仅"过期锁遗留"场景才清理遗留 fz_boot_server）；每项起私服前端口被外部插入则短暂等待，
    仍占用则中止 rc=2。套件不再在收尾无差别清 7900/7917，避免误杀并行验证会话。
  * 私服残留处理：net/boot/replay/biwu/activity 探针自启 127.0.0.1:7900，homeland 探针自启
    专属 127.0.0.1:7917；每个起私服项退出后校验其端口已释放（7917/7900 未释放判 FAIL 并
    清掉残留 fz_boot_server，只杀命令行含 fz_boot_server 的进程）。
  * 共享状态保护（INT-02H/INT-02I/INT-02J）：biwu/challenge/activity/homeland/e2e 标记
    preserve_state，执行前按字节快照 jhserver 运行期状态（STATE_NAMES 指定的角色状态 +
    jhserver 根级 *.json + 整棵 jhserver/data、saves、backups、work 树，含文件与目录结构），
    执行后按字节原样还原、删除运行期新建文件/目录并清理运行期新建根级残留——即使探针
    中途超时/异常也会恢复；e2e 自管的建号/上传/三次重启产生的 active_role、新 role 目录、
    saves、backups 等均被还原，跑后 jhserver 状态字节一致。
  * 账号基线隔离（INT-02I）：boot/replay 标记 no_role_baseline——共享账号被 e2e 建号后
    download_user_file_2 会下发角色档，两项的「无档 errcode=1 / seeded=True」前置失效；
    套件在其运行期临时还原「account_archive_state active=0 + 无 active_role.json」基线，
    结束后按字节原样还原（含删除基线期新建的 active_role.json）。
  * e2e（INT-02J）：core/e2e.py 自身 refetch + 启停 7900 三轮；套件不预起私服，只做
    起跑端口空闲校验与跑后端口释放校验（needs_server=True 沿用端口门禁语义），不双重启动。
  * 资产保护（INT-02J）：assets_extract 标记 preserve_assets——执行前快照 pc_client/assets
    （内容 + atime/mtime ns），执行后原样还原并清理 .tmp_build 空目录，避免 os.replace
    原子替换造成 mtime 变化把 assets 指纹弄脏（不依赖脚本自身幂等覆盖 mtime）。
  * 临时目录清理：套件开始/每项结束后清理探针产生的临时目录/文件
    （前缀 fz_task_ / fz_replay_ / fzjh_storage_probe_ / fzjh_zip_import_ / fzjh_v2_ / fz_ui03_）。
  * fixture 保护：replay 探针会重新录制并覆盖 `pc_client/fixtures/*.json`（内容是带时间戳的
    响应，属 CORE-07 产物、非本任务所有权）；套件在 replay 执行前快照该目录（内容 + mtime ns），
    执行后原样还原，避免每次跑回归都把 fixtures 改脏。
  * 每次运行覆盖生成 `pc_client/tests/test_report.md`（每项名称/命令/结果/耗时/尾部关键输出）。
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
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
HOMELAND_PORT = 7917
DEFAULT_REPORT = os.path.join(HERE, 'tests', 'test_report.md')
FIXTURE_DIR = os.path.join(HERE, 'fixtures')               # replay 探针会重写，跑完还原
ASSETS_DIR = os.path.join(HERE, 'assets')                 # assets_extract 原子替换改 mtime，跑完还原
LOCK_PATH = os.path.join(ROOT, '.fzjh_suite.lock')         # 套件级互斥锁（R17）

# 探针自启私服的端口（LocalServer / BootRuntime 网络模式）
SERVER_PORT = PORT
SERVER_PORTS = (PORT, HOMELAND_PORT)
# 探针临时目录/文件前缀（只清这些，避免误删系统临时文件）
TEMP_PREFIXES = ('fz_task_', 'fz_replay_', 'fzjh_storage_probe_', 'fzjh_zip_import_',
                 'fzjh_v2_', 'fz_ui03_')
# 会自启 / 复用私服的探针（7900 默认端口；homeland 用专属 7917）
SERVER_PROBES = ('net', 'boot', 'replay', 'biwu', 'activity', 'homeland', 'e2e', 'e2e_gui')
# 共享运行期状态文件名（INT-02H：biwu/challenge/activity 跑前快照、跑后按字节还原；
# INT-02I 增补 homeland 的 5 个状态文件）
JH_ROOT = os.path.join(ROOT, 'jhserver')
JH_DATA_USERS = os.path.join(JH_ROOT, 'data', 'users')
STATE_NAMES = ('wallet.json', 'items_state.json', 'action_festival_state.json',
               'shop_store_state.json', 'biwu_state.json',
               'homeland_land_state.json', 'homeland_home_state.json',
               'homeland_person_state.json', 'homeland_state.json', 'homeland.json')
# INT-02J：e2e/私服会新建 role 目录、saves、backups 等运行期文件 → 整树快照（文件 + 目录结构）
STATE_TREE_ROOTS = (
    os.path.join(JH_ROOT, 'data'),
    os.path.join(JH_ROOT, 'saves'),
    os.path.join(JH_ROOT, 'backups'),
    os.path.join(JH_ROOT, 'work'),
)


@dataclass
class TestItem:
    name: str            # 短名（报告 / --only 用）
    title: str           # 中文说明
    args: list           # 传给子进程的参数（相对 fzjh_re）
    timeout: float = 240.0
    needs_server: bool = False
    server_port: int = 0              # 0=默认 7900；homeland 专属 7917
    preserve_fixtures: bool = False   # 跑完把 pc_client/fixtures/ 还原成跑前快照
    preserve_state: bool = False      # 跑完把 jhserver 共享状态文件/状态树还原成跑前快照
    preserve_assets: bool = False     # 跑完把 pc_client/assets/ 还原成跑前快照（内容 + mtime ns）
    no_role_baseline: bool = False    # 运行期临时隔离「账号无活跃角色」基线（boot/replay 前置）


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
             ['pc_client/probes/boot/run.py'], needs_server=True, no_role_baseline=True),
    TestItem('fight', 'MOD-06 战斗系统（固定种子无头战斗）',
             ['pc_client/probes/fight/run.py'], timeout=300.0),
    TestItem('replay', 'CORE-07 录制 / 回放 / 日志 / 未定义全局守卫',
             ['pc_client/probes/replay/run.py'], needs_server=True,
             preserve_fixtures=True, no_role_baseline=True),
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
    TestItem('homeland', 'MOD-07 家园 / 买地 / 摆家具 / 派仆人（专属端口 7917 自启私服）',
             ['pc_client/probes/homeland/run.py'], needs_server=True,
             server_port=HOMELAND_PORT, preserve_state=True),
    TestItem('e2e', 'INT-01 端到端联调（真实私服全链路 + 连续两次重启一致；e2e 自管 7900 起停）',
             ['pc_client/core/e2e.py'], timeout=300.0,
             needs_server=True, preserve_state=True),
    TestItem('e2e_gui', 'UI-06C GUI 点击流端到端（offscreen 面板信号→原版模型 + 重启存档一致；自管 7900）',
             ['pc_client/core/e2e_gui.py'], timeout=300.0,
             needs_server=True, preserve_state=True),
    TestItem('assets_extract', 'INT-04 资源解包（只读 APK → pc_client/assets，原子幂等）',
             ['pc_client/assets_extract/run.py'], timeout=300.0, preserve_assets=True),
    TestItem('ui', 'UI-01 PyQt5 UI 框架 / 通用控件 / Lua 桥（默认无参 offscreen）',
             ['pc_client/probes/ui/run.py']),
    TestItem('ui_panels_a', 'UI-02 核心界面组 A（--panels A）',
             ['pc_client/probes/ui/run.py', '--panels', 'A']),
    TestItem('ui_panels_b', 'UI-03 核心界面组 B（--panels B，46 项）',
             ['pc_client/probes/ui/run.py', '--panels', 'B']),
    TestItem('ui_panels_all', 'UI-05Z 聚合收口（--panels all：UI-01/A/B + lt_a..h 共 11 组 370 项）',
             ['pc_client/probes/ui/run.py', '--panels', 'all'], timeout=600.0),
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


def _wait_port_free(port=SERVER_PORT, timeout=1.5):
    """等端口释放（最多 timeout 秒）；返回是否已释放。"""
    t0 = time.time()
    while _port_open(port):
        if time.time() - t0 >= timeout:
            return False
        time.sleep(0.1)
    return True


def cleanup_stale_server(context='', port=SERVER_PORT):
    """清理残留在 127.0.0.1:<port> 的 fz_boot_server 进程；返回说明列表。"""
    port = int(port or SERVER_PORT)
    notes = []
    if not _port_open(port):
        return notes
    pids = _listening_pids(port)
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
        while time.time() - t0 < 6.0 and _port_open(port):
            time.sleep(0.1)
        if _port_open(port):
            notes.append('端口 %d 仍被占用（结束进程后未释放）' % port)
    if foreign:
        for pid, cmd in foreign:
            notes.append('%s端口 %d 被非 fz_boot_server 进程占用 pid=%d（%s）' % (
                (context + '：') if context else '', port, pid, cmd))
    if not pids and _port_open(port):
        notes.append('端口 %d 在监听但未找到 PID（探针将尝试复用）' % port)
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
    files += glob.glob(os.path.join(JH_ROOT, '*.json'))
    for root in STATE_TREE_ROOTS:
        for dirpath, _dirs, filenames in os.walk(root):
            for fn in filenames:
                files.append(os.path.join(dirpath, fn))
    return sorted(set(os.path.normpath(p) for p in files))


def snapshot_states():
    """整树状态快照：files(path->bytes|None) + dirs(已存在目录集合)。"""
    snap = {}
    for p in state_paths():
        try:
            if os.path.isfile(p):
                with open(p, 'rb') as f:
                    snap[p] = f.read()
            else:
                snap[p] = None
        except OSError:
            snap[p] = None
    dirs = set()
    for root in STATE_TREE_ROOTS:
        rn = os.path.normpath(root)
        if os.path.isdir(rn):
            dirs.add(rn)
            for dp, dns, _fns in os.walk(rn):
                for d in dns:
                    dirs.add(os.path.normpath(os.path.join(dp, d)))
    return {'files': snap, 'dirs': dirs}


def restore_states(saved):
    """按字节还原状态文件/整树，清理运行期新建文件与目录。返回 (写回数, 清理数)。"""
    tree_mode = isinstance(saved, dict) and 'files' in saved
    if tree_mode:
        files, saved_dirs = saved['files'], saved.get('dirs', set())
    else:
        files, saved_dirs = saved, set()
    written = 0
    removed = 0
    for p, data in files.items():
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
    # 整树：删除运行期新建文件（不在快照 files 内）、清理新建目录（不在快照 dirs 内）
    if tree_mode:
        for root in STATE_TREE_ROOTS:
            rn = os.path.normpath(root)
            if not os.path.isdir(rn):
                continue
            for dp, dns, fns in os.walk(rn, topdown=False):
                for fn in fns:
                    p = os.path.normpath(os.path.join(dp, fn))
                    if p not in files:
                        try:
                            os.remove(p)
                            removed += 1
                        except OSError:
                            pass
                for d in dns:
                    dp2 = os.path.normpath(os.path.join(dp, d))
                    if dp2 not in saved_dirs:
                        try:
                            os.rmdir(dp2)
                        except OSError:
                            pass
            if rn not in saved_dirs:
                try:
                    os.rmdir(rn)
                except OSError:
                    pass
    return written, removed


def _prune_empty_under(base):
    """自底向上删除 base 下的空目录（只 rmdir 空目录，不删文件）。"""
    if not os.path.isdir(base):
        return
    for dp, _dns, _fns in os.walk(base, topdown=False):
        try:
            os.rmdir(dp)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# 账号「无活跃角色」基线隔离（INT-02I，boot / replay 前置）
#   共享账号被联调/e2e 建号（active_role.json + account_archive_state 槽位）后，
#   download_user_file_2 会下发角色档：boot 的「无档→errcode=1」与 replay 的
#   「seeded=True」前置失效（core/boot.py 尚未二次解密 data，见 INT-01 记录）。
#   套件在这两项运行期临时还原「账号存在但 active=0、无 active_role.json」基线，
#   结束后按字节原样还原（含删除基线期服务端新建的 active_role.json）。
# ---------------------------------------------------------------------------
ACCOUNT_ARCHIVE = os.path.join(JH_ROOT, 'account_archive_state.json')


def _active_role_files():
    return sorted(glob.glob(os.path.join(JH_DATA_USERS, '*', 'active_role.json')))


def isolate_no_role_baseline():
    saved = {}
    for p in [ACCOUNT_ARCHIVE] + _active_role_files():
        try:
            with open(p, 'rb') as f:
                saved[p] = f.read()
        except OSError:
            saved[p] = None
    acct = ''
    if saved.get(ACCOUNT_ARCHIVE):
        try:
            doc = json.loads(saved[ACCOUNT_ARCHIVE].decode('utf-8'))
            keys = list((doc.get('accounts') or {}).keys())
            if keys:
                acct = keys[0]
        except Exception:  # noqa: BLE001
            pass
    if not acct and os.path.isdir(JH_DATA_USERS):
        dirs = [d for d in sorted(os.listdir(JH_DATA_USERS))
                if os.path.isdir(os.path.join(JH_DATA_USERS, d))]
        acct = dirs[0] if dirs else ''
    try:
        os.makedirs(os.path.dirname(ACCOUNT_ARCHIVE), exist_ok=True)
        with open(ACCOUNT_ARCHIVE, 'w', encoding='utf-8') as f:
            json.dump({'accounts': {acct: {'active': 0}}} if acct else {'accounts': {}}, f,
                      ensure_ascii=False)
    except OSError:
        pass
    for p in _active_role_files():
        try:
            os.remove(p)
        except OSError:
            pass
    return saved


def restore_no_role_baseline(saved):
    # 删除基线期服务端新建的 active_role.json（跑前不在 saved 里的）
    for p in _active_role_files():
        if p not in saved:
            try:
                os.remove(p)
            except OSError:
                pass
    for p, data in saved.items():
        try:
            if data is None:
                if os.path.isfile(p):
                    os.remove(p)
                continue
            cur = None
            if os.path.isfile(p):
                with open(p, 'rb') as f:
                    cur = f.read()
            if cur != data:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f:
                    f.write(data)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# 套件级互斥锁（R17）：防止并行会话互杀私服 / 互删临时目录造成假失败
#   `.fzjh_suite.lock`（JSON：pid/started/argv）；检测到存活锁 → rc=2 提示退出；
#   进程已退出的过期锁自动清理；结束时（含异常）释放自己的锁。
# ---------------------------------------------------------------------------
def _pid_alive(pid):
    if not pid or int(pid) <= 0:
        return False
    if os.name == 'nt':
        try:
            import ctypes
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            k32 = ctypes.windll.kernel32
            k32.OpenProcess.restype = ctypes.c_void_p
            k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
            h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, int(pid))
            if not h:
                return False
            try:
                k32.GetExitCodeProcess.restype = ctypes.c_int
                k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p,
                                                   ctypes.POINTER(ctypes.c_ulong)]
                code = ctypes.c_ulong()
                ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
                return bool(ok) and code.value == STILL_ACTIVE
            finally:
                k32.CloseHandle.restype = ctypes.c_int
                k32.CloseHandle.argtypes = [ctypes.c_void_p]
                k32.CloseHandle(h)
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def read_lock():
    try:
        with open(LOCK_PATH, encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def acquire_suite_lock(argv=None):
    """返回 (ok, message, stale_cleaned)。存活锁不抢占；过期锁自动清理。"""
    stale = False
    info = read_lock()
    if info:
        pid = int(info.get('pid') or 0)
        if pid != os.getpid() and _pid_alive(pid):
            return False, ('已有回归/验证会话正在运行：.fzjh_suite.lock pid=%d started=%s（%s）'
                           % (pid, info.get('started') or '?',
                              ' '.join(str(a) for a in (info.get('argv') or []))[:80])), False
        stale = True
        try:
            os.remove(LOCK_PATH)
        except OSError:
            pass
    payload = {
        'pid': os.getpid(),
        'started': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'argv': list(argv or []),
    }
    try:
        fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        other = read_lock()
        return False, ('套件锁竞争失败：.fzjh_suite.lock pid=%s' % other.get('pid')), stale
    except OSError as e:  # noqa: BLE001
        return False, '无法创建套件锁 .fzjh_suite.lock: %s' % e, stale
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False)
    return True, '已获取套件互斥锁 .fzjh_suite.lock（pid=%d）' % os.getpid(), stale


def _port_owner_summary(port):
    """端口占用者摘要（pid + 命令行前 120 字），用于 rc=2 提示。"""
    pids = sorted(_listening_pids(port))
    if not pids:
        return '无 PID'
    items = []
    for pid in pids:
        cmd = _cmdline(pid)
        items.append('%d=%s' % (pid, (cmd[:120] if cmd else '<unknown>')))
    return '; '.join(items)


def _claim_busy_ports():
    """套件起跑前检查 7900/7917 是否空闲；返回占用中的端口列表。"""
    return [p for p in SERVER_PORTS if _port_open(p)]


def release_suite_lock():
    info = read_lock()
    if int(info.get('pid') or 0) == os.getpid():
        try:
            os.remove(LOCK_PATH)
        except OSError:
            pass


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


def build_report(results, total_elapsed, started_at, argv, cleanup_notes, lock_msg=''):
    passed = sum(1 for r in results if r['ok'])
    failed = len(results) - passed
    lines = []
    lines.append('# 回归测试报告（INT-02 / INT-02H / INT-02I / INT-02J）')
    lines.append('')
    lines.append('- 时间: %s' % started_at)
    lines.append('- 解释器: `%s`（Python %s）' % (PY, sys.version.split()[0]))
    lines.append('- 工作目录: `%s`' % ROOT.replace('\\', '/'))
    lines.append('- 命令: `%s`' % ' '.join(
        ['"' + PY + '"' if ' ' in PY else PY, 'pc_client/run_tests.py'] + list(argv)))
    lines.append('- 套件: 全量 %d 项（本次执行 %d 项；INT-02H 补 biwu/challenge/activity，'
                 'INT-02I 补 homeland/ui_panels_b，INT-02J 补 e2e/assets_extract，'
                 'UI-06C 补 e2e_gui）' % (
                     len(TESTS), len(results)))
    lines.append('- 互斥锁: %s' % (lock_msg or '未使用'))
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

    # R17：套件级互斥锁（同一时间只允许一个回归会话；并行会话会互杀私服/互删临时目录）
    locked, lock_msg, stale_lock = acquire_suite_lock(argv)
    if not locked:
        print('[!] ' + lock_msg)
        print('    已退出（rc=2）：等另一会话结束后重跑；若锁进程已退出，下次运行会自动清理过期锁。')
        return 2

    cleanup_notes = []
    started_at = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    t_all = time.time()

    print('=' * 78)
    print('INT-02 回归测试套件 · 共 %d 项 · 串行执行 · 解释器 %s' % (len(items), PY))
    print('=' * 78)
    print('[lock] ' + lock_msg)

    try:
        # R17：套件独占 7900/7917。起跑时端口被占 → 不抢杀外部会话，直接 rc=2 提示；
        # 仅当检测到「过期锁」（上一个套件异常退出）时才清理其遗留的 fz_boot_server。
        busy = _claim_busy_ports()
        if busy and stale_lock:
            for p in busy:
                cleanup_notes += cleanup_stale_server('清理过期锁遗留', port=p)
            busy = _claim_busy_ports()
        if busy:
            print('[!] 端口被外部会话占用：%s' % ' | '.join(
                '%d（%s）' % (p, _port_owner_summary(p)) for p in busy))
            print('    已退出（rc=2）：回归套件需要独占 7900/7917，避免互杀私服/干扰共享状态；'
                  '请等其它会话结束后重跑。')
            return 2
        cleanup_notes += cleanup_leftover_temp()

        results = []
        for idx, item in enumerate(items, 1):
            sport = item.server_port or SERVER_PORT
            # 会起私服的探针：改由探针自启（本项端口须空闲；若被外部会话插入则短暂等待）
            if item.needs_server and not _wait_port_free(sport, timeout=10.0):
                print('[!] 执行 %s 前检测到端口 %d 被外部会话占用（%s）；套件中止（rc=2，不互踩）。'
                      % (item.name, sport, _port_owner_summary(sport)))
                return 2
            before_temp = _temp_entries()
            fx_saved = snapshot_files(FIXTURE_DIR) if item.preserve_fixtures else None
            assets_saved = snapshot_files(ASSETS_DIR) if item.preserve_assets else None
            st_saved = snapshot_states() if item.preserve_state else None
            acct_saved = isolate_no_role_baseline() if item.no_role_baseline else None
            res = run_item(item, timeout=args.timeout)
            if acct_saved is not None:
                restore_no_role_baseline(acct_saved)
            # 执行后：共享状态按字节原样还原（状态文件 + data/saves/backups/work 整树；超时/异常也会还原）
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
            # 执行后：还原 pc_client/assets（内容 + mtime ns）并清理 .tmp_build 空目录
            if assets_saved is not None:
                as_touched, as_removed = restore_files(ASSETS_DIR, assets_saved)
                _prune_empty_under(os.path.join(ASSETS_DIR, '.tmp_build'))
                if as_touched or as_removed:
                    cleanup_notes.append('%s 还原 pc_client/assets（写回 %d / 删除 %d）' % (
                        item.name, as_touched, as_removed))
            # 执行后：校验自启私服已随探针退出（端口释放）；未释放判 FAIL 并强制清理残留
            if item.needs_server:
                if not _wait_port_free(sport, timeout=1.5):
                    res['ok'] = False
                    note = '自启私服未退出（端口 %d 未释放）' % sport
                    res['note'] = (res['note'] + '；' + note) if res['note'] else note
                    cleanup_notes += cleanup_stale_server('执行 %s 后' % item.name, port=sport)
                    if _port_open(sport):
                        cleanup_notes.append('%s 结束后端口 %d 仍被占用（%s）'
                                             % (item.name, sport, _port_owner_summary(sport)))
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

        # 收尾清理临时项（端口已逐项校验释放；不再无差别清 7900/7917，避免误杀外部会话）
        removed = _remove_temp_entries({n for n in _temp_entries() if n.startswith(TEMP_PREFIXES)})
        if removed:
            cleanup_notes.append('套件结束后清理临时项 %d 个' % len(removed))

        # 去重清理说明（保持顺序）
        seen = set()
        cleanup_notes = [x for x in cleanup_notes if not (x in seen or seen.add(x))]

        report = build_report(results, total_elapsed, started_at, argv or [], cleanup_notes, lock_msg)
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
    finally:
        release_suite_lock()


if __name__ == '__main__':
    sys.exit(main())
