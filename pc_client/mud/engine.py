# -*- coding: utf-8 -*-
"""mud/engine.py —— 文字 MUD 引擎（可玩版）

连续游戏循环：场景文字 → 选项 → 动作 → 文字反馈 → 再选项。
数据全部来自原版：
  - 房间描述/出口/NPC：res/script/map/mapRoom/<map>.lua
  - NPC 名字/描述：res/script/map/mapRole/*.lua + mapRoleBase/*.lua
  - 对话文本：res/script/map/mapConditionAndResult/<map>.lua 的 rlt_textNN（arg2 台词）
  - 任务：res/script/map/map.lua 的 completeConditionName / completeAward
  - 角色：原版 RoleHost/RoleHandle；战斗：原版 FightSystem（mud/fight.py）

任务链：接任务 → 按提示走到 NPC → 对话 → 战斗 → 战胜 → 交任务领奖。
"""
from __future__ import annotations

import os

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PC)
RES = os.path.join(ROOT, 'apk_official_decrypted', 'assets', 'res', 'script')
ROOM_DIR = os.path.join(RES, 'map', 'mapRoom')
ROLE_DIR = os.path.join(RES, 'map', 'mapRole')
ROLEBASE_DIR = os.path.join(RES, 'map', 'mapRoleBase')
RESULT_DIR = os.path.join(RES, 'map', 'mapConditionAndResult')

DIR_NAME = {'up': '北', 'down': '南', 'left': '西', 'right': '东',
            'upstairs': '上', 'downstairs': '下', 'north': '北', 'south': '南',
            'west': '西', 'east': '东'}


def _tv(t, key, default=None):
    try:
        v = t[key]
        return default if v is None else v
    except (KeyError, TypeError):
        return default


class MudEngine:
    def __init__(self, host=None, map_id='fb01', start_room=None):
        if host is None:
            import sys
            if PC not in sys.path:
                sys.path.insert(0, PC)
            from role_host import RoleHost
            host = RoleHost()
        self.host = host
        self.L = host.L
        self.rh = getattr(host, 'role_handle', None)
        if self.rh is None and hasattr(host, 'create_role'):
            self.rh = host.create_role()
        self.map_id = map_id
        self.rooms = self._load_rooms(map_id)
        self.room_id = start_room or self._entry_room(map_id)
        self.log = []
        self.visited = set()
        self.kills = 0
        self.steps = 0
        self.npcs = self._load_npcs()
        self.texts = self._load_texts()
        self.quest = self._load_quests()
        self.quest_state = None       # None / accepted / done
        self.dialog = None            # {'npc','lines','options'}

    # ---------- 原版数据加载 ----------
    def _dofile(self, path):
        p = path.replace('\\', '/')
        if not os.path.isfile(p):
            return None
        try:
            return self.L.eval('dofile(%r)' % p)
        except Exception:
            return None

    def _load_rooms(self, map_id):
        t = self._dofile(os.path.join(ROOM_DIR, map_id + '.lua'))
        if t is None:
            raise FileNotFoundError('房间配表不存在: %s' % map_id)
        ids = set(str(k) for k in t.keys())
        rooms = {}
        for rid in ids:
            r = t[rid]
            rooms[rid] = {
                'id': rid,
                'name': str(_tv(r, 'name') or ''),
                'dsc': str(_tv(r, 'dsc') or ''),
                'exits': {k: str(r[k]) for k in DIR_NAME
                          if _tv(r, k) and str(r[k]) in ids},
                'roles': [str(_tv(r, k)) for k in ('role1', 'role2', 'role3', 'role4')
                          if _tv(r, k)],
                'fightBackground': str(_tv(r, 'fightBackground') or '城镇室外'),
            }
        return rooms

    def _entry_room(self, map_id):
        m = self._dofile(os.path.join(RES, 'map', 'map.lua'))
        if m:
            try:
                entry = str(m['map'][map_id]['entryRoom1'])
                if entry in self.rooms:
                    return entry
            except Exception:
                pass
        return sorted(self.rooms)[0]

    def _load_npcs(self):
        npcs = {}
        for d in (ROLE_DIR, ROLEBASE_DIR):
            t = self._dofile(os.path.join(d, self.map_id + '.lua'))
            if not t:
                continue
            for k in t.keys():
                v = t[k]
                nm = _tv(v, 'name')
                if not nm:
                    continue
                nid = str(k)
                ent = npcs.setdefault(nid, {'id': nid, 'name': str(nm)})
                for f in ('dsc', 'baseId', 'lv', 'qi', 'neili', 'sex',
                          'canTalk', 'canKill', 'results1', 'conditions1'):
                    fv = _tv(v, f)
                    if fv is not None and ent.get(f) in (None, ''):
                        ent[f] = fv
        # 地点 NPC 只有 baseId，用 mapRoleBase 里的基类条目补描述等
        for ent in npcs.values():
            bid = ent.get('baseId')
            base = npcs.get(bid) if bid else None
            if base:
                for f in ('dsc', 'lv', 'qi', 'neili', 'sex'):
                    if ent.get(f) in (None, '') and base.get(f) not in (None, ''):
                        ent[f] = base[f]
        return npcs

    def _load_texts(self):
        t = self._dofile(os.path.join(RESULT_DIR, self.map_id + '.lua'))
        out = {}
        if not t:
            return out
        for k in t.keys():
            ks = str(k)
            if 'text' not in ks:
                continue
            arg2 = _tv(t[k], 'arg2')
            if arg2:
                out[ks] = str(arg2)
        return out

    def _load_quests(self):
        m = self._dofile(os.path.join(RES, 'map', 'map.lua'))
        out = []
        if not m:
            return out
        try:
            mp = m['map'][self.map_id]
            cond = str(_tv(mp, 'completeConditionName1') or '')
            if cond:
                out.append({
                    'id': 'main_' + self.map_id,
                    'name': '金牛武馆·' + cond,
                    'target': cond,
                    'reward': {
                        'exp': _tv(mp, 'completeAwardValue1_1'),
                        'pot': _tv(mp, 'completeAwardValue1_2'),
                        'money': _tv(mp, 'completeAwardValue1_4'),
                    },
                })
        except Exception:
            pass
        return out

    def _npc_lines(self, nid):
        ent = self.npcs.get(nid, {})
        lines = []
        import re
        for m in re.findall(r'text(\d+)', str(ent.get('results1') or '')):
            key = 'rlt_text' + m
            if key in self.texts:
                lines.append(self.texts[key])
        if not lines:
            dsc = str(ent.get('dsc') or '')
            lines = ['「%s」%s' % (ent.get('name', nid), dsc or '看了你一眼，没有说话。')]
        return lines

    # ---------- 角色 ----------
    def snapshot(self):
        s = {}
        for key in ('name', 'money', 'yuanbao'):
            try:
                s[key] = self.rh.attr(key)
            except Exception:
                s[key] = None
        try:
            s['lv'] = self.rh.get_lv()
        except Exception:
            s['lv'] = None
        for key in ('qi', 'qiMax', 'neili', 'neiliMax', 'jing', 'jingMax', 'exp', 'pot'):
            try:
                s[key] = self.rh.final_attr(key)
            except Exception:
                s[key] = None
        return s

    def _can_fight(self, nid):
        """NPC 是否可切磋：原版 canKill=1，或是当前任务目标。"""
        ent = self.npcs.get(nid, {})
        try:
            if int(ent.get('canKill') or 0) == 1:
                return True
        except Exception:
            pass
        if self.quest:
            nm = str(ent.get('name', ''))
            tgt = str(self.quest[0].get('target', ''))
            if nm and (nm in tgt or tgt in nm):
                return True
        return False

    def room_view(self):
        """当前房间的结构化视图（给原版风格 UI 用）。"""
        r = self.rooms[self.room_id]
        self.visited.add(self.room_id)
        exits = []
        for d, nid in r['exits'].items():
            nb = self.rooms.get(nid, {})
            exits.append({'dir': d, 'id': nid, 'name': nb.get('name', nid)})
        npcs = []
        for nid in r['roles']:
            if nid in self.npcs:
                ent = self.npcs[nid]
                npcs.append({'id': nid, 'name': ent.get('name', nid),
                             'desc': str(ent.get('dsc') or ''),
                             'can_fight': self._can_fight(nid)})
        quest = None
        if self.quest:
            quest = {'name': self.quest[0]['name'], 'target': self.quest[0]['target'],
                     'state': self.quest_state, 'reward': self.quest[0]['reward']}
        return {'id': self.room_id, 'name': r['name'], 'dsc': r['dsc'] or '',
                'exits': exits, 'npcs': npcs, 'quest': quest}

    # ---------- 游戏循环 ----------
    def look(self):
        r = self.rooms[self.room_id]
        self.visited.add(self.room_id)
        lines = ['【%s】%s' % (r['name'], r['id']), r['dsc'] or '这里什么也没有。']
        here = [self.npcs[nid]['name'] for nid in r['roles'] if nid in self.npcs]
        if here:
            lines.append('这里还有：' + '、'.join(here))
        exits = '、'.join(DIR_NAME[k] for k in r['exits'])
        lines.append('出口：' + (exits or '无'))
        if self.quest_state == 'accepted' and self.quest:
            lines.append('【当前任务】%s（目标：%s）' %
                         (self.quest[0]['name'], self.quest[0]['target']))
        return lines

    def options(self):
        if self.dialog:
            return list(self.dialog['options'])
        r = self.rooms[self.room_id]
        opts = []
        for k, nid in r['exits'].items():
            nb = self.rooms.get(nid, {})
            opts.append(('go:' + k, nb.get('name', nid)))
        for nid in r['roles']:
            if nid in self.npcs:
                nm = self.npcs[nid]['name']
                opts.append(('talk:' + nid, nm))
        if self.quest and self.quest_state is None:
            opts.append(('quest:accept', '接取任务：' + self.quest[0]['name']))
        if self.quest and self.quest_state == 'done':
            opts.append(('quest:turnin', '交还任务，领取奖励'))
        opts.append(('look', '再看看四周'))
        opts.append(('status', '查看自身状态'))
        return opts

    def act(self, key):
        if self.dialog:
            out = self._dialog_act(key)
        elif key == 'look':
            out = self.look()
        elif key == 'status':
            s = self.snapshot()
            out = ['你：%s（Lv%s）' % (s.get('name'), s.get('lv')),
                   '气血 %s · 内力 %s · 精力 %s' % (s.get('qi'), s.get('neili'), s.get('jing')),
                   '银两 %s · 元宝 %s' % (s.get('money'), s.get('yuanbao')),
                   '已走过 %d 个房间，击败 %d 人' % (len(self.visited), self.kills)]
        elif key.startswith('go:'):
            d = key[3:]
            nxt = self.rooms[self.room_id]['exits'].get(d)
            if not nxt:
                out = ['那个方向没有路。']
            else:
                self.room_id = nxt
                self.steps += 1
                out = ['你往%s走了几步……' % DIR_NAME[d],
                       '你进入了【%s】。' % self.rooms[nxt]['name']]
        elif key.startswith('talk:'):
            out = self._talk(key[5:])
        elif key.startswith('fight:'):
            nid = key[6:]
            out = self._fight(nid, self.npcs.get(nid, {}).get('name', nid))
        elif key == 'quest:accept':
            out = ['你接下了任务：%s。' % self.quest[0]['name'],
                   '目标：%s。' % self.quest[0]['target'],
                   '（提示：在武馆里找到相关 NPC，交谈或战胜即可推进。）']
            self.quest_state = 'accepted'
        elif key == 'quest:turnin':
            q = self.quest[0]
            rw = q['reward']
            try:
                self.rh.add_attr('exp', int(rw.get('exp') or 0))
                self.rh.add_attr('money', int(rw.get('money') or 0))
            except Exception:
                pass
            out = ['任务「%s」完成！' % q['name'],
                   '获得 经验 %s · 潜能 %s · 银两 %s' %
                   (rw.get('exp'), rw.get('pot'), rw.get('money'))]
            self.quest_state = None
            self.quest = []
        else:
            out = ['（未知动作 %s）' % key]
        self.log.extend(out)
        return out

    def _talk(self, nid):
        ent = self.npcs.get(nid, {})
        nm = ent.get('name', nid)
        lines = self._npc_lines(nid)
        opts = []
        if self._can_fight(nid):
            opts.append(('fight:' + nid, '切磋'))
        opts.append(('dlg:leave', '告辞'))
        self.dialog = {'npc': nid, 'name': nm,
                       'desc': str(ent.get('dsc') or ''),
                       'can_fight': self._can_fight(nid),
                       'lines': lines, 'options': opts}
        # 任务推进：对话目标 NPC
        if self.quest_state == 'accepted' and self.quest:
            if nm in self.quest[0]['target'] or self.quest[0]['target'] in nm:
                self.quest_state = 'done'
                lines.append('（任务目标达成，可去交还任务。）')
        return ['「%s」：' % nm] + lines

    def _dialog_act(self, key):
        if key.startswith('dlg:leave'):
            self.dialog = None
            return ['你离开了对话。']
        if key.startswith('fight:'):
            nid = key[6:]
            self.dialog = None
            return self._fight(nid, self.npcs.get(nid, {}).get('name', nid))
        return ['（对话选项尚未接入）']

    def _fight(self, nid, name=None):
        """原版 FightSystem 完整版战斗（招式/Buff/伤害/事件全部原版）。"""
        from mud.fight import run_fight
        name = name or self.npcs.get(nid, {}).get('name', nid)
        try:
            self.L.execute('local LS=require("app.models.LogSystem.LogSystem"); LS.enabled=false')
        except Exception:
            pass
        role = getattr(self.rh, 'role', None)
        if role is None:
            try:
                role = self.host.create_role().role
            except Exception:
                role = None
        if role is None:
            return ['（战斗失败：无法取得原版 Role 对象）']
        import hashlib
        seed = int(hashlib.md5((self.room_id + name).encode()).hexdigest()[:8], 16) % 99999 + 1
        r = run_fight(self.L, role, enemy_name=name, seed=seed)
        # 保存完整结果（含逐帧演出数据）供画面窗口消费
        self.last_fight = r
        self.last_fight['scene'] = str(_tv(self.rooms[self.room_id], 'fightBackground', '')
                                       or '城镇室外')
        out = ['你向「%s」发起挑战！' % name] + r['report']
        if r['result'] == 'WIN':
            self.kills += 1
            if self.quest_state == 'accepted' and self.quest:
                tgt = self.quest[0]['target']
                if name in tgt or tgt in name or ('张风' in tgt and name == '张风'):
                    self.quest_state = 'done'
                    out.append('任务目标达成！去交还任务领奖。')
            try:
                self.rh.add_attr('money', 10)
            except Exception:
                pass
            out.append('战利品：银两 +10。')
        return out
