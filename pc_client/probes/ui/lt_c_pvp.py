# -*- coding: utf-8 -*-
"""lt_c_pvp.py —— UI-05C 长尾界面·比武 PVP 自检（offscreen，3 屏）

3 屏（每屏 ≥3 断言：打开 / 读原版数据 / 真实往返或真实模型行为）：
  1. biwu_panel     比武：上台 join_fight2 → 挑战 fight2/4 → 上报 report_fight_result2
                    （win + 10s 幂等重报）→ 领奖 get_fight_reward_list / get_fight_reward
  2. lunjian_panel  论剑：get_fight_board/2 人气榜、get_fight_reward_notice 奖励预览、
                    get_fight_reward_list 我的奖励、add_record/<key> 每日统计 + get_fight_msg2 战报
  3. pvp_match_panel 匹配/战报：pvp_roleData_verify 参战校验往返；
                    pvp1 PVPRoom:addData/takeData/hasZhao 真实模型状态变化；
                    ReplayPVPBattleRunner:create 回放器就绪

网络与状态约束：
  * 只通过 127.0.0.1:7900 私服端点通信（LocalServer 复用 pc_client/probes/_common.py）；
    socket 守卫白名单仅 127.0.0.1/::1/localhost，绝不连接官方 119.23.215.99:9529。
  * 探针运行前快照、finally 还原 jhserver 运行期状态 biwu_state.json / misc_extra_state.json
    （含新建文件清理），保证两轮一致、不污染共享账。
  * BootRuntime 用 TemporaryDirectory saves_dir 隔离本地存档；Lua print 静默。

用法：D:/software/python/python pc_client/probes/ui/lt_c_pvp.py
"""
from __future__ import annotations

import glob
import json
import os
import socket
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client
ROOT = os.path.dirname(CLIENT)                             # fzjh_re
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.join(CLIENT, 'probes'))

from PyQt5.QtWidgets import QApplication                    # noqa: E402

from _common import LocalServer, port_open                  # noqa: E402

FAILS = []
OKS = [0]
PORT = 7900
OFFICIAL = ('119.23.215.99', 9529)
STATE_NAMES = ('biwu_state.json', 'misc_extra_state.json')

# ---------------------------------------------------------------- 网络守卫 --
BLOCKED = []
_CONN_LOG = []
_ORIG_CONNECT = socket.socket.connect
_ORIG_CREATE = socket.create_connection


def _check_addr(address):
    host = address[0] if isinstance(address, (tuple, list)) else address
    port = address[1] if isinstance(address, (tuple, list)) and len(address) > 1 else None
    _CONN_LOG.append((str(host), port))
    if str(host) not in ('127.0.0.1', '::1', 'localhost'):
        BLOCKED.append((str(host), port))
        raise OSError('UI-05C GUARD: blocked non-local connection %s' % (address,))


def _guarded_connect(self, address):
    _check_addr(address)
    return _ORIG_CONNECT(self, address)


def _guarded_create(address, *args, **kwargs):
    _check_addr(address)
    return _ORIG_CREATE(address, *args, **kwargs)


socket.socket.connect = _guarded_connect
socket.create_connection = _guarded_create


class QuietServer(LocalServer):
    """复用 _common.LocalServer，但吞掉带耗时的 [server] started 行（保证两轮输出一致）。"""

    def __enter__(self):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            return super().__enter__()


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label, flush=True)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''),
              flush=True)


def aux(label, cond, detail=''):
    """辅助断言（require/方法存在性）：只打印，不计失败、不影响 rc。"""
    print('  [辅助] %s — %s%s' % (label, 'OK' if cond else 'N/A',
                                  (' ' + str(detail)) if (detail and not cond) else ''),
          flush=True)


def sec(t):
    print('\n--- ' + t + ' ---', flush=True)


# ---------------------------------------------------------------- 状态快照 --
# UI-05J：active role 状态路径适配。
#   服务端把 lunjian_records 等写进 active_role.json 指向的 roles/<rid>/state/，
#   旧探针恒读 roles/legacy/state/ → create_role 后计数断言失败。
#   这里按服务端同一套规则解析目标目录：active_role.json(roleId) →
#   account_archive_state.json(active/slots) → 无 active 则 legacy。
_USERS = os.path.join(ROOT, 'jhserver', 'data', 'users')
_ARCHIVE_STATE = os.path.join(ROOT, 'jhserver', 'account_archive_state.json')


def _read_json(path, default=None):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _resolve_role_state_dir():
    """返回当前 active role 的 state 目录（与私服 identity.active_role_id 一致）。
    无 active/roleId 时回退 roles/legacy/state（旧基线）。"""
    legacy = None
    for acc in sorted(glob.glob(os.path.join(_USERS, '*'))):
        if not os.path.isdir(acc):
            continue
        legacy = legacy or os.path.join(acc, 'roles', 'legacy', 'state')
        act = _read_json(os.path.join(acc, 'active_role.json')) or {}
        rid = str(act.get('roleId') or '').strip()
        if not rid or rid in ('legacy', 'empty'):
            continue
        cand = os.path.join(acc, 'roles', rid, 'state')
        if os.path.isdir(cand):
            return cand
    # active_role.json 缺失时查 account_archive_state.accounts.<*>.active/slots
    astate = _read_json(_ARCHIVE_STATE) or {}
    for _acc, a in (astate.get('accounts') or {}).items():
        if not isinstance(a, dict):
            continue
        active = a.get('active')
        for slot in (a.get('slots') or []):
            if not isinstance(slot, dict):
                continue
            if active in (None, '', 0, '0') and int(slot.get('index') or 0) != 0:
                continue
            rid = str(slot.get('roleId') or '').strip()
            if not rid or rid == 'empty':
                continue
            for acc_dir in sorted(glob.glob(os.path.join(_USERS, '*'))):
                cand = os.path.join(acc_dir, 'roles', rid, 'state')
                if os.path.isdir(cand):
                    return cand
    return legacy or os.path.join(_USERS, 'legacy', 'roles', 'legacy', 'state')


def _state_dirs():
    """所有角色 state 目录（快照/还原全覆盖，避免遗漏 active 切换前的旧目录）。"""
    pats = os.path.join(_USERS, '*', 'roles', '*', 'state', '*.json')
    return sorted(set(os.path.dirname(p) for p in glob.glob(pats)))


def _active_role_files():
    """active_role.json 全量（快照/还原含新建即清）。"""
    return sorted(glob.glob(os.path.join(_USERS, '*', 'active_role.json')))


def snapshot_states():
    snap = {}
    # 角色级状态（active + legacy）与 jhserver 根级 mixed 状态都要快照；
    # active_role.json 也纳入，保证新建角色目录/指针在 finally 还原（新建即清）。
    dirs = list(_state_dirs()) + [os.path.join(ROOT, 'jhserver')]
    for d in dirs:
        for n in STATE_NAMES:
            p = os.path.join(d, n)
            snap[p] = open(p, 'rb').read() if os.path.isfile(p) else None
    for p in _active_role_files():
        snap[p] = open(p, 'rb').read()
    return snap


def restore_states(snap):
    for p, data in snap.items():
        try:
            if data is None:
                if os.path.isfile(p):
                    os.remove(p)
            else:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f:
                    f.write(data)
        except OSError:
            pass


def prepare_biwu_state():
    """运行前把 active role 的 biwu_state 复位为可复跑基线（原内容已快照，finally 还原）。
    同时复位 legacy 目录以兼容无 active 基线。"""
    targets = [_resolve_role_state_dir()] + _state_dirs()
    for d in dict.fromkeys(targets):
        p = os.path.join(d, 'biwu_state.json')
        if not os.path.isfile(p):
            continue
        try:
            st = json.loads(open(p, encoding='utf-8').read())
            st['times_used'] = 0
            st['on_stage'] = False
            st['reward'] = {'is_get': 'N', 'get_time': 0}
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(st, f, ensure_ascii=False)
        except (OSError, ValueError):
            pass


def read_lunjian_count(key):
    # 优先 active role 目标目录（服务端真实写入处），legacy 兜底兼容旧基线。
    targets = [_resolve_role_state_dir()] + _state_dirs()
    for d in dict.fromkeys(targets):
        p = os.path.join(d, 'biwu_state.json')
        if os.path.isfile(p):
            try:
                st = json.loads(open(p, encoding='utf-8').read())
                recs = st.get('lunjian_records') or {}
                return int(recs.get(key, 0))
            except (OSError, ValueError):
                continue
    return -1


# ---------------------------------------------------------------- 运行时 --
def boot(td):
    from core.boot import BootRuntime
    b = BootRuntime(silent=True, saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('LogSystem.enabled = false')
    L.execute('SetTime(1797687600)')
    return b, L


def net_request(L, loop, method, url_expr, params_expr=None, var='__r', frames=1800):
    """走 50_net 的 Net.request 真实往返（HTTP + 签名 + JMForLua 加解密）。

    POST 带 params_expr 时按原版方式用 JMForLua:encrypt(json.encode(...), "FZJH03")
    加密上行 JSON（服务端据正文解参）；GET/无参 POST 传空正文。
    """
    if method == 'post' and params_expr:
        body_lua = 'local __body = JMForLua:encrypt(json.encode(%s), "FZJH03")' % params_expr
    else:
        body_lua = 'local __body = ""'
    code = '''%s = {done = false}
%s
Net.request(%r, %s, nil, __body, 10, function(status, resp, xhr)
  local plain = JMForLua:decrypt(resp)
  local okj, doc = pcall(json.decode, plain)
  %s = {done = true, status = status, ok = okj,
        errcode = okj and doc.errcode or -1,
        errmsg = okj and tostring(doc.errmsg or '') or '',
        data = okj and doc.data or nil}
end)''' % (var, body_lua, method, url_expr, var)
    L.execute(code)
    for _ in range(frames):
        if L.eval(var + '.done') == True:  # noqa: E712
            return True
        loop.tick(1.0 / 60)
        time.sleep(0.003)
    return L.eval(var + '.done') == True  # noqa: E712


def lua_table(L, code):
    from core.storage import lua_to_py
    val = L.execute(code)
    if val is None:
        return {}
    return lua_to_py(val)


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.biwu_panel import BiwuPanel
    from ui.panels.lunjian_panel import LunjianPanel
    from ui.panels.pvp_match_panel import PvpMatchPanel
    from ui.panels.asset_icon import AssetIcons
    from core.loop import MainLoop

    print('== UI-05C 比武 PVP 3 屏自检（offscreen）==', flush=True)
    snaps = snapshot_states()
    prepare_biwu_state()
    pre_open = port_open(PORT)
    td = tempfile.TemporaryDirectory(prefix='fz_lt_c_')
    try:
        with QuietServer(PORT):
            b, L = boot(td)
            loop = MainLoop(L)
            # 静默 Lua 调试打印（原版 PVP 模型有 print），保证两轮输出稳定
            L.execute('print = function() end')
            hk = b.handshake()

            # ============================================================
            sec('1. biwu_panel 比武（上台/挑战/上报/领奖，真实 127.0.0.1:7900 往返）')
            chk('私服握手成功（FZJH03 会话钥登记 ≥1）',
                isinstance(hk, dict) and hk.get('keys_registered', 0) >= 1, hk)

            p = BiwuPanel(role_handle=b.role)
            chk('比武面板可打开（offscreen）', (p.show() is None) and p.isVisible())
            icons = AssetIcons()
            pm = icons.icon()
            p.set_icon_pixmap(pm)
            chk('AssetIcons 可用并注入图标 pixmap',
                icons.available() and pm is not None and not p.icon_lbl.pixmap().isNull(),
                (icons.available(), pm is not None))

            # ---- 上台 join_fight2 ----
            joins = []

            def _on_join():
                ok = net_request(L, loop, 'post', 'DOMAIN.."join_fight2"', None, '__jr')
                data = lua_table(L, '''
local d = __jr.data or {}
return {status=__jr.status, errcode=__jr.errcode, fid=tonumber(d.fid) or 0,
        renqi=tonumber(d.renqi) or 0, current_cnt=tonumber(d.current_cnt) or 0,
        today_max_point=tonumber(d.today_max_point) or 0}
''')
                data['done'] = ok
                joins.append(data)
                p.set_status({'on_stage': True, 'fid': data.get('fid'),
                              'renqi': data.get('renqi'),
                              'current_cnt': data.get('current_cnt')})
                p.set_result('上台成功 fid=%s' % data.get('fid'))

            p.join_requested.connect(_on_join)
            p.btn_join.click()
            j = joins[0] if joins else {}
            chk('「上台」按钮发信号并完成 join_fight2 往返（HTTP 200 + errcode 0）',
                len(joins) == 1 and j.get('done') is True and j.get('status') == 200
                and j.get('errcode') == 0, j)
            fid = int(j.get('fid') or 0)
            chk('上台下发 fid>0 并回填面板（状态=台上 + 结果文案）',
                fid > 0 and p.status().get('on_stage') is True
                and p.status().get('fid') == fid and str(fid) in p.result_text(),
                (fid, p.status(), p.result_text()))

            # ---- 挑战 fight2/4（加密 JSON 上行）----
            fights = []

            def _on_challenge(fight_type):
                ok = net_request(L, loop, 'post', 'DOMAIN.."fight2/4"',
                                 '{fid=%d}' % fid, '__fr')
                data = lua_table(L, '''
local d = __fr.data or {}
local u = d.user or {}
return {status=__fr.status, errcode=__fr.errcode, fight_type="%s",
        fight_id=tonumber(d.id) or 0, win_points=tonumber(d.win_points) or 0,
        name=tostring(u.name or ""), lv=tonumber(u.lv) or 0,
        menpai=tostring(u.menpai or (u.family and u.family.name) or "")}
''' % fight_type)
                data['done'] = ok
                fights.append(data)
                p.set_opponent({'name': data.get('name'), 'lv': data.get('lv'),
                                'menpai': data.get('menpai'),
                                'fight_id': data.get('fight_id'),
                                'win_points': data.get('win_points')})
                p.set_result('匹配对手：%s（lv%s）' % (data.get('name'), data.get('lv')))

            p.challenge_requested.connect(_on_challenge)
            p.btn_challenge.click()
            f = fights[0] if fights else {}
            chk('「发起挑战」发信号 fight_type=4 并完成 fight2/4 往返（errcode 0）',
                len(fights) == 1 and f.get('fight_type') == '4'
                and f.get('done') is True and f.get('status') == 200
                and f.get('errcode') == 0, f)
            chk('匹配对手下发整档字段（name/lv/fight_id/win_points>0）并回填面板',
                bool(f.get('name')) and (f.get('lv') or 0) > 0
                and (f.get('fight_id') or 0) > 0 and (f.get('win_points') or 0) > 0
                and p.opponent().get('fight_id') == f.get('fight_id')
                and f.get('name', '') in p.opponent_view.plain(), f)
            fight_id = int(f.get('fight_id') or 0)

            # ---- 上报 report_fight_result2（win + 10s 幂等重报）----
            reports = []

            def _on_report(result):
                ok = net_request(L, loop, 'post', 'DOMAIN.."report_fight_result2"',
                                 '{fid=%d, id=%d, result="%s"}' % (fid, fight_id, result),
                                 '__rr')
                data = lua_table(L, '''
local d = __rr.data or {}
return {status=__rr.status, errcode=__rr.errcode, result="%s",
        current_cnt=tonumber(d.current_cnt) or 0,
        win_times=tonumber(d.win_times) or 0,
        win_points=tonumber(d.win_points) or 0,
        renqi=tonumber(d.renqi) or 0, stage_renqi=tonumber(d.stage_renqi) or 0,
        lose_points=tonumber(d.lose_points) or 0}
''' % result)
                data['done'] = ok
                reports.append(data)
                p.set_status({'on_stage': True, 'fid': fid,
                              'renqi': data.get('renqi'),
                              'current_cnt': data.get('current_cnt'),
                              'win_times': data.get('win_times')})
                p.set_result('上报 %s：回合 %s / 连胜 %s / 人气 %s' % (
                    result, data.get('current_cnt'), data.get('win_times'),
                    data.get('renqi')))

            p.report_requested.connect(_on_report)
            p.set_report_result('win')
            p.btn_report.click()
            r1 = reports[0] if reports else {}
            chk('「上报结果」发信号 win 并完成 report_fight_result2 往返（errcode 0）',
                len(reports) == 1 and r1.get('result') == 'win'
                and r1.get('done') is True and r1.get('status') == 200
                and r1.get('errcode') == 0, r1)
            chk('上报 win 真实生效（current_cnt=1 / win_times=1 / win_points>0）并回填状态',
                r1.get('current_cnt') == 1 and r1.get('win_times') == 1
                and (r1.get('win_points') or 0) > 0
                and p.status().get('current_cnt') == 1
                and '回合 1' in p.status_lbl.text(), r1)
            # 10 秒内同 fid+result 重报：服务端幂等回放，不重复加回合/连胜
            p.btn_report.click()
            r2 = reports[1] if len(reports) > 1 else {}
            chk('同 fid+result 重复上报幂等（current_cnt/win_times 不变）',
                len(reports) == 2 and r2.get('errcode') == 0
                and r2.get('current_cnt') == r1.get('current_cnt')
                and r2.get('win_times') == r1.get('win_times'), (r1, r2))

            # ---- 领奖 get_fight_reward_list + get_fight_reward ----
            rewards = []

            def _on_reward():
                ok1 = net_request(L, loop, 'get', 'DOMAIN.."get_fight_reward_list"', None, '__rl')
                info = lua_table(L, '''
local d = __rl.data or {}
return {status=__rl.status, errcode=__rl.errcode,
        is_get=tostring(d.is_get or ""), reward=tostring(d.reward or ""),
        current_renqi=tonumber(d.current_renqi) or 0,
        current_sort=tonumber(d.current_sort) or 0,
        last_renqi=tonumber(d.last_renqi) or 0, last_sort=tonumber(d.last_sort) or 0}
''')
                ok2 = net_request(L, loop, 'post', 'DOMAIN.."get_fight_reward"', '{}', '__gr')
                grant = lua_table(L, '''
local d = __gr.data or {}
local lines = {}
for i, v in ipairs(d.reward_list or {}) do lines[i] = tostring(v) end
return {status=__gr.status, errcode=__gr.errcode, lines=lines,
        n=#lines, renqi=tonumber(d.renqi) or 0}
''')
                record = {'list_ok': ok1, 'info': info, 'grant_ok': ok2, 'grant': grant}
                rewards.append(record)
                p.set_rewards(grant.get('lines') or [])
                p.set_result('领奖：%s 共 %d 项（%s）' % (
                    grant.get('n'), grant.get('n'),
                    (grant.get('lines') or [''])[0]))

            p.reward_requested.connect(_on_reward)
            p.btn_reward.click()
            rw = rewards[0] if rewards else {}
            rz = rw.get('info') or {}
            gr = rw.get('grant') or {}
            chk('「领奖」先查 get_fight_reward_list（HTTP 200 + errcode 0 + is_get/名次字段）',
                len(rewards) == 1 and rw.get('list_ok') is True
                and rz.get('status') == 200 and rz.get('errcode') == 0
                and rz.get('is_get') in ('Y', 'N') and (rz.get('current_sort') or 0) >= 1
                and bool(rz.get('reward')), rz)
            chk('get_fight_reward 领奖成功（HTTP 200 + errcode 0 + reward_list 非空）并回填面板',
                rw.get('grant_ok') is True and gr.get('status') == 200
                and gr.get('errcode') == 0 and (gr.get('n') or 0) > 0
                and len(p.rewards()) == gr.get('n')
                and p.reward_list.count() == gr.get('n')
                and p.reward_lbl.text() == '奖励列表（%d）' % gr.get('n'),
                (gr, p.rewards()))
            aux('BiWu 模型可 require/init（真实 HTTP 走 Net.request；BiWu 模型回调依赖 YXHelper 不在本屏路径）',
                L.execute('local B=require("app.models.BiWu.BiWu"); B:init(); return type(B.getDefaultText)=="function"') is True)
            p.close()

            # ============================================================
            sec('2. lunjian_panel 论剑（人气榜/奖励预览/我的奖励/每日统计，真实 127.0.0.1:7900 往返）')
            p2 = LunjianPanel(role_handle=b.role)
            chk('论剑面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())

            board_calls = []

            def _on_refresh(board_type):
                ok = net_request(L, loop, 'get',
                                 'DOMAIN.."get_fight_board/%s"' % board_type, None, '__br')
                data = lua_table(L, '''
local d = __br.data or {}
local b = d.body or {}
local rows = {}
for i, r in ipairs(b.list or {}) do
  rows[i] = {sort=tonumber(r.sort) or 0, name=tostring(r.name or ""),
             lv=tonumber(r.lv) or 0,
             menpai=tostring(r.menpai or (r.family and r.family.name) or ""),
             renqi=tonumber(r.renqi) or 0}
end
local mine = b.mine or {}
return {status=__br.status, errcode=__br.errcode, rows=rows, n=#rows,
        renqi=tonumber(b.renqi) or 0,
        sort=tonumber(b.sort) or tonumber(mine.sort) or 0,
        mine_name=tostring(mine.name or "")}
''')
                data['done'] = ok
                board_calls.append(data)
                p2.set_rankings(data.get('rows') or [])
                p2.set_summary({'renqi': data.get('renqi'), 'sort': data.get('sort'),
                                'total': data.get('n')})
                p2.set_result('人气榜 %d 条 · 我第 %s 名' % (
                    data.get('n'), data.get('sort')))

            p2.refresh_requested.connect(_on_refresh)
            p2.btn_refresh.click()
            bd = board_calls[0] if board_calls else {}
            chk('「刷新本周人气榜」完成 get_fight_board/2 往返（HTTP 200 + errcode 0 + 10 行）',
                len(board_calls) == 1 and bd.get('done') is True
                and bd.get('status') == 200 and bd.get('errcode') == 0
                and (bd.get('n') or 0) >= 1 and len(p2.rankings()) == bd.get('n'),
                (bd.get('status'), bd.get('errcode'), bd.get('n')))
            first = (bd.get('rows') or [{}])[0]
            chk('榜单行含原版字段（sort/name/lv/menpai/renqi）并注入面板摘要',
                (first.get('sort') or 0) >= 1 and bool(first.get('name'))
                and (first.get('lv') or 0) > 0 and (first.get('renqi') or 0) > 0
                and p2.rank_list.count() == bd.get('n')
                and first.get('name', '') in p2.rank_list.item(0).text()
                and str(bd.get('sort')) in p2.summary_lbl.text(), first)
            sel = p2.select_ranking(0)
            chk('榜单项可选中并在详情展示（name 出现）',
                bool(sel) and sel.get('name') == first.get('name')
                and first.get('name', '') in p2.detail.plain(), p2.detail.plain()[:80])

            notice_calls = []

            def _on_notice():
                ok = net_request(L, loop, 'get',
                                 'DOMAIN.."get_fight_reward_notice"', None, '__nt')
                notice = lua_table(L, '''
local d = __nt.data or {}
return {status=__nt.status, errcode=__nt.errcode, notice=tostring(d.notice or "")}
''')
                notice['done'] = ok
                notice_calls.append(notice)
                p2.set_notice(notice.get('notice'))
                p2.set_result('奖励预览 %d 行（%s）' % (
                    len(notice.get('notice', '').split('?')), notice.get('status')))

            p2.notice_requested.connect(_on_notice)
            p2.btn_notice.click()
            nt = notice_calls[0] if notice_calls else {}
            chk('「奖励预览」完成 get_fight_reward_notice 往返（HTTP 200 + errcode 0）',
                len(notice_calls) == 1 and nt.get('done') is True
                and nt.get('status') == 200 and nt.get('errcode') == 0, nt)
            chk('奖励预览含宗师/高手/新秀分组并显示在面板',
                '宗师组' in nt.get('notice', '') and '新秀组' in nt.get('notice', '')
                and '宗师组' in p2.notice_view.plain(), p2.notice_view.plain()[:80])

            reward_info_calls = []

            def _on_reward_info():
                ok = net_request(L, loop, 'get',
                                 'DOMAIN.."get_fight_reward_list"', None, '__rl2')
                d = lua_table(L, '''
local x = __rl2.data or {}
return {status=__rl2.status, errcode=__rl2.errcode,
        errmsg=tostring(__rl2.errmsg or ""),
        is_get=tostring(x.is_get or ""), reward=tostring(x.reward or ""),
        current_renqi=tonumber(x.current_renqi) or 0,
        current_sort=tonumber(x.current_sort) or 0,
        last_renqi=tonumber(x.last_renqi) or 0, last_sort=tonumber(x.last_sort) or 0}
''')
                d['done'] = ok
                reward_info_calls.append(d)
                if d.get('errcode') == 0:
                    lines = [
                        '本周人气：%s' % d.get('current_renqi'),
                        '本周名次：%s' % d.get('current_sort'),
                        '上周统计：人气 %s 第 %s 名' % (d.get('last_renqi'), d.get('last_sort')),
                        '奖励：%s' % d.get('reward'),
                        '领取状态：%s' % d.get('is_get'),
                    ]
                else:
                    lines = ['领取状态：已领取', '提示：%s' % (d.get('errmsg') or '')]
                p2.set_rewards(lines)
                p2.set_result('我的奖励：%s' % lines[0])

            p2.reward_info_requested.connect(_on_reward_info)
            p2.btn_reward_info.click()
            ri = reward_info_calls[0] if reward_info_calls else {}
            ri_ok = ((ri.get('errcode') == 0 and (ri.get('current_sort') or 0) >= 1
                      and bool(ri.get('reward')))
                     or (ri.get('errcode') == 1 and bool(ri.get('errmsg'))))
            chk('「我的奖励」get_fight_reward_list 合法响应（未领字段 / 已领提示）',
                len(reward_info_calls) == 1 and ri.get('done') is True
                and ri.get('status') == 200 and ri_ok, ri)
            chk('我的奖励字段回填面板（非空列表 + 结果文案）',
                len(p2.rewards()) >= 2 and p2.reward_list.count() == len(p2.rewards())
                and bool(p2.result_text()), (p2.rewards(), p2.result_text()))

            record_calls = []
            lv_txt = str(L.eval('tostring(User:getRole():getLv())'))
            key = 'lunjian_%s_0' % lv_txt
            p2.set_record_key(key)
            count_before = read_lunjian_count(key)

            def _on_record(rec_key):
                ok1 = net_request(L, loop, 'get',
                                  'DOMAIN.."add_record/%s"' % rec_key, None, '__ar')
                add = lua_table(L, '''
return {status=__ar.status, errcode=__ar.errcode, errmsg=tostring(__ar.errmsg or "")}
''')
                add['done'] = ok1
                add['key'] = rec_key
                ok2 = net_request(L, loop, 'get', 'DOMAIN.."get_fight_msg2"', None, '__rm')
                msg = lua_table(L, '''
local d = __rm.data or {}
local out = {}
for i, m in ipairs(d.watch_msg or {}) do out[i] = tostring(m.msg or "") end
return {status=__rm.status, errcode=__rm.errcode, msgs=out, n=#out,
        watch_cnt=tonumber(d.watch_cnt) or 0}
''')
                msg['done'] = ok2
                record_calls.append(add)
                p2.set_records(msg.get('msgs') or [])
                after = read_lunjian_count(rec_key)
                p2.set_result('每日论剑统计 %s 累计 %d 次 · 战报 %d 条' % (rec_key, after, msg.get('n')))

            p2.record_requested.connect(_on_record)
            p2.btn_record.click()
            rc = record_calls[0] if record_calls else {}
            count_after = read_lunjian_count(key)
            chk('「每日论剑统计」add_record/lunjian_<lv>_0 往返（HTTP 200 + errcode 0）',
                len(record_calls) == 1 and rc.get('done') is True
                and rc.get('status') == 200 and rc.get('errcode') == 0
                and rc.get('key') == key, (rc, key))
            chk('服务端 biwu_state.lunjian_records 计数 +1（真实落盘状态变化）',
                count_before >= 0 and count_after == count_before + 1,
                (count_before, count_after, key))
            chk('论剑战报 get_fight_msg2 注入面板（6 条非空）',
                len(p2.records()) == 6 and p2.record_list.count() == 6
                and all(p2.records()) and not p2.result_text() == '', p2.records()[:1])
            p2.close()

            # ============================================================
            sec('3. pvp_match_panel 匹配/战报（pvp_roleData_verify + pvp1 PVPRoom + ReplayPVPBattleRunner）')
            p3 = PvpMatchPanel(role_handle=b.role)
            chk('PVP 匹配面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())

            # 真实角色属性 → 参战数据校验 pvp_roleData_verify（加密 JSON 上行）
            L.execute('''
function __pvp_role_datas()
  local r = User:getRole()
  local function n(v, d) v = tonumber(v); if not v then return d end; return v end
  local attr = {
    looks = n(r:getAttr("looks"), 18),
    jingMax = n(r:getJingMax(), 100),
    neiLiLimit = n(r:getAttr("neiliMax"), 600),
    qiMax = n(r:getFinalAttr("qiMax"), 1000),
    atk = n(r:getFinalAttr("atk"), 500),
    dodge = n(r:getFinalAttr("dodge"), 100),
    def = n(r:getFinalAttr("def"), 300),
    damage = 50, protect = 20,
    str = n(r:getAttr("str"), 30), dex = n(r:getAttr("dex"), 20),
    int = n(r:getAttr("int"), 15), con = n(r:getAttr("con"), 25),
    currStr = 10, currDex = 5, currInt = 0, currCon = 5,
    inheritCount = 0, age = n(r:getAttr("age"), 30),
  }
  return {roleDatas={selfCreatedSkillData={}, roleAttrData=attr}}
end
''')
            verify_calls = []

            def _on_verify():
                ok = net_request(L, loop, 'post',
                                 'DOMAIN.."pvp_roleData_verify"',
                                 '__pvp_role_datas()', '__pv')
                data = lua_table(L, '''
local d = __pv.data or {}
return {status=__pv.status, errcode=__pv.errcode,
        verify=tonumber(d.verify) or 0, errmsg=tostring(__pv.errmsg or "")}
''')
                data['done'] = ok
                verify_calls.append(data)
                p3.set_status('参战数据已校验（verify=%s）' % data.get('verify'))
                p3.set_result('参战数据校验通过 verify=%s' % data.get('verify'))

            p3.verify_requested.connect(_on_verify)
            p3.btn_verify.click()
            pv = verify_calls[0] if verify_calls else {}
            chk('「校验参战数据」完成 pvp_roleData_verify 往返（HTTP 200 + errcode 0 + verify=1）',
                len(verify_calls) == 1 and pv.get('done') is True
                and pv.get('status') == 200 and pv.get('errcode') == 0
                and pv.get('verify') == 1, pv)
            chk('校验结果回填面板状态与文案',
                'verify=1' in p3.status_text() and 'verify=1' in p3.result_text(),
                (p3.status_text(), p3.result_text()))

            # pvp1 PVPRoom 真实模型：招式流 addData → takeData / hasZhao
            room = lua_table(L, '''
__room = require("app.models.pvp1.PVPRoom").new(function() end)
__room:addData({index=0, x_f="u1", x_m="au"})
__room:addData({index=1, x_f="u2", x_m="ac"})
local d0 = __room:takeData(0)
return {count=__room.fightDataCount,
        first_xf=tostring(d0 and d0.x_f or ""),
        first_xm=tostring(d0 and d0.x_m or ""),
        has_u1=__room:hasZhao("u1", 0, "au"),
        has_u2_au=__room:hasZhao("u2", 0, "au")}
''')
            chk('pvp1 PVPRoom:addData 写入 2 条招式流（takeData 可读）',
                room.get('count') == 2 and room.get('first_xf') == 'u1'
                and room.get('first_xm') == 'au', room)
            chk('PVPRoom:hasZhao 按角色/模式命中（u1/au=True, u2/au=False）',
                room.get('has_u1') is True and room.get('has_u2_au') is False, room)

            matches = [{'rid': 'pvp1', 'name': '论剑匹配（离线招式流）',
                        'players': room.get('count'), 'state': '可战'}]
            reports = []
            for idx in range(int(room.get('count') or 0)):
                rec = lua_table(L, '''
local d = __room:takeData(%d)
return {x_f=tostring(d and d.x_f or ""), x_m=tostring(d and d.x_m or "")}
''' % idx)
                reports.append({'id': str(idx),
                                'title': '第%d式 %s' % (idx + 1, rec.get('x_f')),
                                'result': rec.get('x_m'), 'time': ''})
            p3.set_matches(matches)
            p3.set_reports(reports)
            chk('匹配/战报列表注入面板（1 匹配 / 2 条战报）',
                len(p3.matches()) == 1 and p3.match_list.count() == 1
                and len(p3.reports()) == 2 and p3.report_list.count() == 2,
                (p3.matches(), p3.reports()))
            sm = p3.select_match(0)
            chk('匹配项可选中（详情含 pvp1 / 可战）',
                bool(sm) and sm.get('rid') == 'pvp1' and 'pvp1' in p3.detail.plain()
                and '可战' in p3.detail.plain(), p3.detail.plain()[:80])

            # 核心按钮：开始匹配 → pvp1 PVPRoom:addData 追加第 3 条招式（模型状态变化）
            match_calls = []

            def _on_match(rid):
                res = lua_table(L, '''
local n = __room.fightDataCount
__room:addData({index=n, x_f="u3", x_m="au"})
local d = __room:takeData(n)
return {rid="%s", added=n, count=__room.fightDataCount,
        x_f=tostring(d and d.x_f or ""),
        has_u3=__room:hasZhao("u3", n, "au")}
''' % rid)
                match_calls.append(res)
                # 同步面板匹配列表与战报列表
                p3.set_matches([{'rid': 'pvp1', 'name': '论剑匹配（离线招式流）',
                                 'players': res.get('count'), 'state': '可战'}])
                reports.append({'id': str(res.get('added')),
                                'title': '第%d式 %s' % ((res.get('added') or 0) + 1,
                                                       res.get('x_f')),
                                'result': 'au', 'time': ''})
                p3.set_reports(reports)
                p3.set_result('匹配成功：%s 追加第 %s 条招式（共 %s）' % (
                    rid, (res.get('added') or 0) + 1, res.get('count')))

            p3.match_requested.connect(_on_match)
            p3.select_match(0)
            p3.btn_match.click()
            mc = match_calls[0] if match_calls else {}
            chk('「开始匹配」发信号 rid=pvp1 → 原版 PVPRoom:addData 追加招式（2→3）',
                len(match_calls) == 1 and mc.get('rid') == 'pvp1'
                and mc.get('count') == 3 and mc.get('x_f') == 'u3'
                and mc.get('has_u3') is True, mc)
            chk('匹配后面板刷新（players=3 / 战报 2→3）',
                p3.matches()[0].get('players') == 3
                and len(p3.reports()) == 3 and p3.report_list.count() == 3
                and '3' in p3.result_text(), (p3.matches(), p3.result_text()))

            # 战报回放：ReplayPVPBattleRunner:create 真实模型构造
            replay_calls = []

            def _on_replay(rid):
                res = lua_table(L, '''
local R = require("app.FightSystem.ReplayBattle.ReplayPVPBattleRunner")
local inst = R.create({}, {})
return {rid="%s", ok=(type(inst)=="table"),
        has_run=(type(R.runReplayBattle)=="function"),
        has_create=(type(R.create)=="function")}
''' % rid)
                replay_calls.append(res)
                p3.set_result('战报回放器就绪：第 %s 条（ReplayPVPBattleRunner）' % rid)

            p3.replay_requested.connect(_on_replay)
            p3.select_report(0)
            p3.btn_replay.click()
            rp = replay_calls[0] if replay_calls else {}
            chk('「回放战报」发信号 → ReplayPVPBattleRunner:create 构造实例成功',
                len(replay_calls) == 1 and rp.get('rid') == '0'
                and rp.get('ok') is True and rp.get('has_run') is True
                and rp.get('has_create') is True, rp)
            chk('战报选中详情与回放结果回填面板',
                '第1式' in p3.detail.plain()
                and 'ReplayPVPBattleRunner' in p3.result_text(),
                (p3.detail.plain()[:60], p3.result_text()))
            aux('pvp1 PVPClient 可 require（离线不连 120.24.215.82:9530）',
                L.execute('return require("app.models.pvp1.PVPClient") ~= nil') is True)
            p3.close()

        # ---- 私服退出后：端口释放 + 守卫汇总 ----
        if not pre_open:
            chk('自启私服随探针退出（7900 端口释放）', not port_open(PORT))
        else:
            aux('复用既有 7900 私服（未自启，不校验端口释放）', True)

        sec('4. 网络守卫汇总（仅 127.0.0.1，绝不拨官方 119.23.215.99:9529）')
        guard_works = False
        _before = len(BLOCKED)
        try:
            _check_addr(OFFICIAL)
        except OSError:
            guard_works = True
        finally:
            if len(BLOCKED) > _before:
                BLOCKED.pop()
            if _CONN_LOG and str(_CONN_LOG[-1][0]) == OFFICIAL[0]:
                _CONN_LOG.pop()
        chk('守卫对官方 IP 主动抛错（有效性）', guard_works)
        chk('守卫拦截非本机连接 == 0（运行期）', len(BLOCKED) == 0, BLOCKED[:5])
        distinct = sorted(set(str(h) for h, _ in _CONN_LOG))
        chk('所有连接目标均为本机（127.0.0.1/::1/localhost）',
            bool(distinct) and all(h in ('127.0.0.1', '::1', 'localhost') for h in distinct),
            distinct)
        chk('未连接官方 119.23.215.99:9529',
            ('119.23.215.99', 9529) not in _CONN_LOG,
            [x for x in _CONN_LOG if str(x[0]) == OFFICIAL[0]][:3])
    finally:
        restore_states(snaps)
        socket.socket.connect = _ORIG_CONNECT
        socket.create_connection = _ORIG_CREATE
        td.cleanup()

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)), flush=True)
    if FAILS:
        print('FAILED:', FAILS, flush=True)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
