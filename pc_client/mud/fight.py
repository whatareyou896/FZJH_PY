# -*- coding: utf-8 -*-
"""mud/fight.py —— 文字 MUD 接原版 FightSystem 完整版

调用 pc_client/mud/headless_fight.lua（从 probes/fight 同拓扑复制，敌人名可注入），
真正跑原版 BattleSystem（招式/Buff/伤害/随机种子），从逐帧 snapshot 生成战报文字。
不重写战斗公式，不简化——用户要求"战斗换成原版 FightSystem 完整版"。
"""
from __future__ import annotations

import os

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUD = os.path.dirname(os.path.abspath(__file__))


def _ensure_path(L):
    """让 Lua 能 require('headless_fight')（mud 目录）与 fight 探针同拓扑。"""
    L.execute('package.path = package.path .. ";%s/?.lua"' % MUD.replace('\\', '/'))
    L.execute('package.path = package.path .. ";%s/?.lua"' %
              os.path.join(PC, 'probes').replace('\\', '/'))


def run_fight(L, role, enemy_name='对手', seed=None,
              max_frames=6000, mark_every=0):
    """跑一场原版战斗，返回 dict(frames/result/events/report/snapshots)。

    role: lupa 侧原版 Role 对象（host.role）
    seed: 随机种子（不传用房间/敌人名哈希，保证可复现）
    """
    _ensure_path(L)
    if seed is None:
        seed = (abs(hash(enemy_name)) % 99999) + 1
    g = L.globals()
    g._pc_fight_role = role
    g._pc_fight_seed = int(seed)
    g._pc_fight_enemy = enemy_name
    g._pc_fight_mark = int(mark_every)
    L.execute(r'''
local HF = require("headless_fight")
local ok, h = pcall(function()
    return HF:newRun(_pc_fight_role, _pc_fight_seed, _pc_fight_enemy)
end)
if not ok then
    __fight_err = tostring(h)
    __frames, __result, __events, __snaps, __event_log = 0, "ERROR", 0, {}, {}
else
    __fight_err = nil
    __snaps = {}
    __frame_ev = {}
    __frames = HF:runUntilFinish(h, 6000, function(f)
        local snap = HF:snapshot(h)
        local row = {}
        for _, v in ipairs(snap) do
            table.insert(row, {id = v.id, name = v.name, qi = v.qi, qiMax = v.qiMax,
                               neili = v.neili, neiliMax = v.neiliMax, tili = v.tili})
        end
        __snaps[f] = row
        __frame_ev[f] = h.sink.eventCount
    end)
    __result = HF:resultText(h)
    __events = h.sink.eventCount
    -- 战报文字（Lua 侧生成，兼容旧摘要）
    __report_lines = {}
    local function put(s) table.insert(__report_lines, tostring(s)) end
    put("你与「" .. _pc_fight_enemy .. "」展开了一场激战。")
    local keys = {}
    for k in pairs(__snaps) do table.insert(keys, k) end
    table.sort(keys)
    if #keys > 0 then
        local function fmt(f)
            local parts = {}
            for _, v in ipairs(__snaps[f]) do
                table.insert(parts, string.format("%s 气血 %.0f/%.0f", v.name or "?", v.qi or 0, v.qiMax or 0))
            end
            return table.concat(parts, "；")
        end
        put("开局：" .. fmt(keys[1]))
        local samples = {1, math.floor(__frames/4), math.floor(__frames/2),
                         math.floor(__frames*3/4), __frames}
        for _, f in ipairs(samples) do
            if f >= 1 and f <= __frames then
                local kf = keys[1]
                for _, k in ipairs(keys) do if k <= f then kf = k end end
                put(string.format("第 %d 帧：%s", f, fmt(kf)))
            end
        end
    end
    local zh = {WIN="你赢了！", LOSE="你败了。", RUNAWAY="你逃走了。",
                NO_WINNER="不分胜负。", ERROR="战斗异常。"}
    put(string.format("战斗结束（共 %d 逻辑帧，%d 事件）：%s",
        __frames, __events, zh[__result] or __result))
    -- 逐帧演出数据（每帧一条：{frame, players={{name,id,qi,qiMax,neili,neiliMax,tili}}}
    __frames_data = {}
    for f = 1, __frames do
        local players = {}
        for _, v in ipairs(__snaps[f] or {}) do
            table.insert(players, {name = v.name or "?", id = v.id,
                qi = v.qi or 0, qiMax = v.qiMax or 1,
                neili = v.neili or 0, neiliMax = v.neiliMax or 1,
                tili = v.tili or 0})
        end
        table.insert(__frames_data, {frame = f, players = players})
    end
    -- 逐事件演出流（带帧号）：原版打印文字 __msg + 冲刺/回位 __jump*
    -- 注意 sink.events 只保留前 2000 条，帧号用每帧事件累计数反查
    __event_log = {}
    local evs = h.sink.events
    local nf = #__frame_ev
    local fi = 1
    for i, ev in ipairs(evs) do
        while fi <= nf and __frame_ev[fi] < i do fi = fi + 1 end
        local fr = math.min(fi, nf)
        if ev.__msg ~= nil then
            table.insert(__event_log, {f = fr, k = "msg", s = tostring(ev.__msg)})
        elseif ev.__jumpDuration ~= nil then
            local tgt = ev.__targetId
            table.insert(__event_log, {f = fr, k = tgt and "jump" or "back",
                id = tostring(ev.__jumperId or ""),
                tgt = tgt and tostring(tgt) or ""})
        end
    end
end
''')
    err = L.eval('__fight_err')
    if err:
        return {'frames': 0, 'result': 'ERROR', 'events': 0,
                'report': ['原版战斗启动失败：%s' % err], 'snapshots': [],
                'frames_data': [], 'event_log': [], 'error': str(err)}

    frames = int(L.eval('__frames'))
    result = str(L.eval('__result'))
    events = int(L.eval('__events'))
    # 战报在 Lua 侧生成（避免 lupa 嵌套 table 转换的坑）
    _rep = L.execute('return __report_lines')
    report = [str(_rep[i]) for i in range(1, len(_rep) + 1)] if _rep else []
    # 演出帧数据（Lua table → Python list of dict）
    frames_data = _frames_to_py(L)
    event_log = _event_log_to_py(L)
    ids = []
    if frames_data and frames_data[0].get('players'):
        ids = [p['id'] for p in frames_data[0]['players']]
    return {'frames': frames, 'result': result, 'events': events,
            'report': report, 'frames_data': frames_data,
            'event_log': event_log, 'ids': ids,
            'enemy_name': enemy_name}


def _frames_to_py(L):
    out = []
    fd = L.eval('__frames_data')
    if not fd:
        return out
    for i in range(1, len(fd) + 1):
        row = fd[i]
        players = []
        pl = row['players']
        for j in range(1, len(pl) + 1):
            p = pl[j]
            players.append({
                'name': str(p['name']), 'id': str(p['id']),
                'qi': float(p['qi']), 'qiMax': float(p['qiMax']),
                'neili': float(p['neili']), 'neiliMax': float(p['neiliMax']),
                'tili': float(p['tili']) if p['tili'] is not None else 0.0,
            })
        out.append({'frame': int(row['frame']), 'players': players})
    return out


def _event_log_to_py(L):
    """逐事件演出流：[{frame, k: 'msg'|'jump'|'back', ...}]。"""
    out = []
    el = L.eval('__event_log')
    if not el:
        return out
    for i in range(1, len(el) + 1):
        row = el[i]
        k = str(row['k'])
        item = {'frame': int(row['f']), 'k': k}
        if k == 'msg':
            item['s'] = str(row['s'])
        else:
            item['id'] = str(row['id'])
            item['tgt'] = str(row['tgt'])
        out.append(item)
    return out


def _build_report(L, snaps, frames, result, events, enemy_name):
    """从逐帧 snapshot 生成可读战报（真实原版战斗数据）。"""
    if not frames:
        return ['战斗未能推进。']
    keys = sorted([int(k) for k in snaps.keys()]) if hasattr(snaps, 'keys') else []
    if not keys:
        return ['战斗无快照数据。']

    def names_at(f):
        row = snaps[f]
        out = []
        for v in row:
            nm = str(v['name']) if hasattr(v, '__getitem__') else str(v.get('name', '?'))
            qi = float(v['qi']) if hasattr(v, '__getitem__') else float(v.get('qi', 0))
            qm = float(v['qiMax']) if hasattr(v, '__getitem__') else float(v.get('qiMax', 1))
            out.append((nm, qi, qm))
        return out

    lines = ['你与「%s」展开了一场激战。' % enemy_name]
    # 首帧
    first = names_at(keys[0])
    lines.append('开局：' + '；'.join('%s 气血 %.0f/%.0f' % (n, q, m) for n, q, m in first))
    # 采样帧
    for f in (1, frames // 4, frames // 2, (frames * 3) // 4, frames):
        f = min(max(f, 1), keys[-1])
        if f not in snaps:
            continue
        st = names_at(f)
        lines.append('第 %d 帧：%s' % (f, '；'.join('%s %.0f/%.0f' % (n, q, m) for n, q, m in st)))
    zh = {'WIN': '你赢了！', 'LOSE': '你败了。',
          'RUNAWAY': '你逃走了。', 'NO_WINNER': '不分胜负。',
          'ERROR': '战斗异常。'}.get(result, result)
    lines.append('战斗结束（共 %d 逻辑帧，%d 事件）：%s' % (frames, events, zh))
    return lines
