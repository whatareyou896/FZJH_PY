# -*- coding: utf-8 -*-
# ================= 离线包路径根（fz_make_offline_bundle.py 自动注入） =================
# 手机上整个服务端就是一个目录，表在哪、状态写哪，全部相对包根算。
# （有的模块原来把绝对路径写死，本身没 import os —— 这里一并补上）
import os
import os as _osp


def _off_find_bundle(_f):
    """从模块所在目录往上找包根（认 fz_boot_server.py）。
    ★ fz_api/*.py 的 __file__ 在 <根>/fz_api/ 下，直接 dirname 会算错一层。"""
    _d = _osp.path.dirname(_osp.path.abspath(_f))
    for _ in range(6):
        if _osp.path.exists(_osp.path.join(_d, 'fz_boot_server.py')):
            return _d
        _u = _osp.path.dirname(_d)
        if _u == _d:
            break
        _d = _u
    return _osp.path.dirname(_osp.path.abspath(_f))


_OFF_BUNDLE = _off_find_bundle(__file__)
_OFF_FZ_ROOT = _osp.path.join(_OFF_BUNDLE, 'client_fz')
_OFF_INK_ROOT = _osp.path.join(_OFF_BUNDLE, 'client_ink')
_OFF_WORK_ROOT = _OFF_BUNDLE
# =====================================================================================
# -*- coding: utf-8 -*-
"""家园（玩家副本）地图生成器 —— 把 `get_user_map` 的应答真正造出来。

★ 为什么必须自己造：
  `UserMap:initUserMap`（`app/models/map/UserMap.lua:107`）用应答里的
  `mapInfo.usermap` + `mapInfo.maproom` 现拼一张地图。客户端**没有** fb319 这类地图文件
  （`res/script/newmap/map/maps/fb319.lua` 不存在），所以家园地图 100% 由服务端下发。
  回空壳 ⇒ `initUserMap` 返回 nil ⇒ `BaseItem.lua:1271 map._isComingIn` 报
  `attempt to index local 'map'` ⇒ 被 xpcall 吞掉 ⇒ **客户端 UI 整体卡死**（点了没反应）。

★ 数据来源（全是她自己的表）：
  `res/script/others/familylist.lua`
      ["房契模板"]   fqId → {hxId(户型), roomid(房间类型分号表), roomnum, name, typedsc}
      ["普通房间"]   ptfangjianNNN → {name, desc, stepMusic}
      ["特殊房间类型"] 1..26 → {roomtype, admit}   （**表键 ≠ 房型号**：22 起错位，见 `_type_maps`）
      ["特殊房屋"]   26 条 → {roomid, roomname, neizhiitem, ...}（房型号的唯一权威）
      ["房屋地皮"]   dpId → {name, place, fbId, ...}（地址文本）
  `res/script/others/familytype.lua`
      huxingNNN → { "1".."N" → {roomId(fjId), name, up/down/left/right..., specialid} }
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fz_luatable import load_lua_table          # noqa: E402

RES = os.path.join(_OFF_FZ_ROOT, 'res', 'script', 'others')
_FAMILY = os.path.join(RES, 'familylist.lua')
_TYPE = os.path.join(RES, 'familytype.lua')
_STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'homeland.json')

_cache = {}


def _state_file(name, ctx=None):
    """角色级 state 的真实路径。

    ★★ 2026-11-08（「搬迁地皮后只在初始地块」）：角色作用域迁移（`identity.json`
      的 `scopeMigration=done`）之后，`homeland.json` / `homeland_land_state.json`
      都在 `data/users/<账号>/roles/<角色>/state/` 下；包根只留迁移前的旧副本。
      以前这里直接拼模块所在目录，读的永远是**迁移前那份初始地皮** ⇒
      `get_user_map` 下发的 `dpId` 不跟随搬家，出门又回到原地。
      传 ctx 时走 `fz_api.scopes`；不传 ctx（CLI / 老测试）保持旧路径。
    """
    if ctx is not None:
        try:
            import fz_api.scopes as _S
            return _S.path(ctx, name)
        except Exception:                           # noqa: BLE001
            pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), name)


def _load_state(ctx, name, default=None):
    """按角色作用域读一份 JSON；没有 ctx 时读包根（兼容旧调用）。"""
    if ctx is not None:
        try:
            import fz_api.scopes as _S
            return _S.load(ctx, name, default)
        except Exception:                           # noqa: BLE001
            pass
    try:
        with open(_state_file(name, None), encoding='utf-8') as f:
            return json.load(f)
    except Exception:                               # noqa: BLE001
        return default

LINK_KEYS = ('center', 'left', 'leftUp', 'up', 'rightUp', 'right', 'rightDown', 'down', 'leftDown')
# 方向 → 坐标偏移（y 向上为正）
OFFSET = {
    'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0),
    'leftUp': (-1, 1), 'rightUp': (1, 1), 'leftDown': (-1, -1), 'rightDown': (1, -1),
    'center': (0, 0),
}


def _tables():
    if not _cache:
        fam = load_lua_table(_FAMILY)
        typ = load_lua_table(_TYPE)
        _cache['fq'] = fam.get('房契模板') or {}
        _cache['pt'] = fam.get('普通房间') or {}
        _cache['ts'] = fam.get('特殊房间类型') or {}
        _cache['sr'] = fam.get('特殊房屋') or {}
        _cache['dp'] = fam.get('房屋地皮') or {}
        _cache['hx'] = typ
    return _cache


def list_houses():
    """所有可买房型：fqId / 名称 / 户型 / 房间数 / 售价。"""
    t = _tables()
    out = []
    for _, v in t['fq'].items():
        out.append({'fqId': v.get('fqId'), 'name': re.sub(r'(HIY|NOR|HIW|HIG|HIR|HIB|CYN|YEL|PNK)', '', v.get('name') or ''),
                    'hxId': v.get('hxId'), 'roomnum': v.get('roomnum'), 'cost': v.get('cost')})
    return out


def find_fq(fq_id):
    t = _tables()
    for _, v in t['fq'].items():
        if v.get('fqId') == fq_id:
            return v
    return None


def fq_by_mid(mid, ctx=None):
    """我们在 `work/homeland.json` 里记的 mid→fqId。

    没有记录时回 `default`（服务端会把它设成老板真实那张房契），再兜底 `yangzhou001`。
    ★ 2026-11-08：传 ctx 时按角色作用域读；角色档里的 `Homeland.fq.fqId` 是
      `get_user_map` / `get_common_fuben` 的共同真源，映射缺失时用它兜底。
    """
    if ctx is not None:
        d = _load_state(ctx, 'homeland.json', {}) or {}
        if isinstance(d, dict):
            fq = d.get(str(mid)) or d.get('default')
            if fq:
                return fq
        fq = _fq_from_role_save(ctx)
        if fq:
            return fq
        return 'yangzhou001'
    try:
        with open(_STATE, encoding='utf-8') as f:
            d = json.load(f)
        return d.get(str(mid)) or d.get('default') or 'yangzhou001'
    except Exception:                       # noqa: BLE001
        return 'yangzhou001'


def _fq_from_role_save(ctx):
    """角色档里的房契 id（`Homeland.fq` 的三种形态都认）。"""
    if ctx is None:
        return ''
    try:
        import fz_api.role_data as _rd
        role = _rd.read_role(_rd.canonical_path(ctx))
        fq = (role.get('Homeland') or {}).get('fq') if isinstance(role, dict) else None
        items = []
        if isinstance(fq, dict):
            items = [fq] + [v for v in fq.values() if isinstance(v, dict)]
        elif isinstance(fq, list):
            items = [v for v in fq if isinstance(v, dict)]
        for item in items:
            fid = str(item.get('fqId') or '')
            if fid and find_fq(fid):
                return fid
    except Exception:                       # noqa: BLE001
        pass
    return ''


def fq_by_mid_exact(mid, ctx=None):
    """只认**明确登记过**的 mid（给服务端判断要不要补登记用）。"""
    if ctx is not None:
        d = _load_state(ctx, 'homeland.json', {}) or {}
        return d.get(str(mid)) if isinstance(d, dict) else None
    try:
        with open(_STATE, encoding='utf-8') as f:
            d = json.load(f)
        return d.get(str(mid))
    except Exception:                       # noqa: BLE001
        return None


def _pick_dp(fq_id):
    """给家园挑一块**真实存在**的地皮（`房屋地皮` 的键就是 dpId）。

    优先同名（`yangzhou003` 的房一般配 `yangzhou003` 的地）；没有就退到同城第一块。
    `outDoorByDp` 会拿 `dpRoomId`（`fb301;fb301_215`）当"屋外"的出口。
    """
    dp = _tables()['dp']
    if fq_id in dp:
        return fq_id
    # 键是 "1","10",... 数字串，值是 dpId；按 dpId 名字近似匹配
    for _, v in dp.items():
        if v.get('dpId') == fq_id:
            return fq_id
    for _, v in dp.items():
        if str(v.get('dpId') or '').startswith('yangzhou'):
            return v.get('dpId')
    for _, v in list(dp.items())[:1]:
        return v.get('dpId') or ''
    return ''


def set_mid(mid, fq_id, ctx=None):
    if ctx is not None:
        d = _load_state(ctx, 'homeland.json', {}) or {}
        if not isinstance(d, dict):
            d = {}
        d[str(mid)] = fq_id
        d.setdefault('default', fq_id)
        try:
            import fz_api.scopes as _S
            _S.save(ctx, 'homeland.json', d)
            return d
        except Exception:                           # noqa: BLE001
            pass
    try:
        with open(_STATE, encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                       # noqa: BLE001
        d = {}
    d[str(mid)] = fq_id
    d.setdefault('default', fq_id)
    try:
        with open(_STATE, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    return d


def _type_maps():
    if 'rev_ts' not in _cache:
        t = _tables()
        rev_ts, rev_pt = {}, {}
        # ★★ 2026-11-15（「阳口悬钟·昭阳轩里炉子变成了湖心亭」）：
        #   `特殊房间类型` 的**表键**从 22 起就不等于房型号 —— 键 22=玉露泉 却是
        #   `tsfangjian023`，一路错位到键 26=昭阳轩 实际是 `tsfangjian027`。
        #   以前按 `'tsfangjian%03d' % int(key)` 反查 ⇒ 昭阳轩被判成
        #   `tsfangjian026` = 翠微湖 ⇒ 内置家具取成翠微湖的 `tingyuan001`（湖心亭）。
        #   唯一权威是 `特殊房屋[].roomid`（客户端 `HomelandRoomUtil:getSpeciaRoomAttr`
        #   也是按它查的），所以按 roomname → roomid 建表。
        for _, v in t['sr'].items():
            if not isinstance(v, dict):
                continue
            rid = (v.get('roomid') or '').strip()
            label = (v.get('roomname') or '').strip()
            if rid:
                rev_ts.setdefault(label, rid)
        for k, v in t['ts'].items():
            if not isinstance(v, dict):
                continue
            label = (v.get('roomtype') or '').strip()
            if label and label not in rev_ts:
                rev_ts[label] = 'tsfangjian%03d' % int(k)
        for k, v in t['pt'].items():
            rev_pt.setdefault((v.get('name') or '').strip(), v.get('roomid'))
        _cache['rev_ts'], _cache['rev_pt'] = rev_ts, rev_pt
    return _cache['rev_ts'], _cache['rev_pt']


def room_type_of(hx_room, tpl, ridx):
    """房间类型（她 UI 靠 `roomType` 决定标题/特殊功能）。

    ★ 判定顺序（`familylist.房契模板.roomid` 那张分号表**顺序本身和她 familytype
      对不上**——huxing002 里 练功房/仓库 就是反的，所以不能只按下标吃）：
        1. `familytype` 自己写了 `roomType`（长廊 = `ptfangjian001`）→ 直接用
        2. 按房间**名字**反查 `特殊房间类型`（练功房→`tsfangjian009`、卧室→`tsfangjian011`）
        3. 按名字反查 `普通房间`
        4. 房/室后缀不同但词干唯一时使用同一房型
        5. 都不中时才按房契清单回退，不能将未知房间当作结构出口
    """
    if hx_room.get('roomType'):
        return hx_room['roomType'], ridx
    rev_ts, rev_pt = _type_maps()
    name = (hx_room.get('name') or '').strip()
    if name in rev_ts:
        return rev_ts[name], ridx
    if name in rev_pt:
        return rev_pt[name], ridx
    if name.endswith(('房', '室')):
        stem = name[:-1]
        matches = {rtype for label, rtype in rev_ts.items()
                   if label.endswith(('房', '室')) and label[:-1] == stem}
        if len(matches) == 1:
            return matches.pop(), ridx
    seq = [s for s in (tpl.get('roomid') or '').split(';') if s]
    while ridx < len(seq):
        candidate = seq[ridx]
        ridx += 1
        if candidate not in ('tsfangjian002', 'tsfangjian003', 'tsfangjian004'):
            return candidate, ridx
    return None, ridx


def room_desc(rtype, name):
    t = _tables()
    if rtype and rtype.startswith('pt'):
        e = t['pt'].get(rtype) or {}
        if e.get('desc'):
            return e['desc']
    if rtype and rtype.startswith('ts'):
        num = rtype.replace('tsfangjian', '')
        e = t['ts'].get(str(int(num))) or t['ts'].get(num) or {}
        if e.get('roomtype'):
            return '这里是%s。' % e['roomtype']
    return '这里是%s。' % (name or '房间')


def _rooms_of(hx):
    """把一张户型表摊成**有序房间列表**。

    ★★ 2026-10-01 关键修复（老板："一键提升之后家园还是很小 / 去扬州网络错误"）：
      各户型的键**不是同一种**：
        · huxing001/002/004/010 …  键是序号 `"1" "2" "3"` …
        · **huxing011 / huxing012（顶级户型）** 键是 **roomId**（`fb317_01` / `fb318_01` …）
      老代码只收 `str(k).isdigit()` ⇒ 顶级户型摊出来是**空表** ⇒ 一路兜底到
      huxing001（5 间房）。老板花大价钱升的"阳口悬钟"（63 间）就变成了 5 间小屋。
      这里两种键都认。
    """
    if not isinstance(hx, dict):
        return []
    digs = [k for k in hx.keys() if str(k).isdigit()]
    if digs:
        out = [dict(hx[k]) for k in sorted(digs, key=lambda x: int(x))]
    else:
        out = []
        for k, v in sorted(hx.items()):
            if isinstance(v, dict):
                r = dict(v)
                # ★ roomId-keyed 那种表里，房间号写在 `id` 字段（`fb318_01`），没有 `roomId`
                r.setdefault('roomId', r.get('id') or k)
                out.append(r)
        return out
    for r in out:
        r.setdefault('roomId', r.get('id'))
    return out


def _layout(hx, rooms, fq_id):
    """按房间连线做 BFS 摆格子，返回 (格子字典, 读序房间id列表)。"""
    by_id = {r['roomId']: r for r in rooms}
    start = None
    for r in rooms:
        if r.get('specialid') == 1:
            start = r
            break
    if start is None:
        start = rooms[0]

    pos = {}
    order = []
    queue = [(start['roomId'], 0, 0)]
    pos[start['roomId']] = (0, 0)
    while queue:
        rid, x, y = queue.pop(0)
        order.append(rid)
        r = by_id.get(rid)
        if not r:
            continue
        for key in LINK_KEYS:
            nb = r.get(key)
            if not isinstance(nb, str) or not nb or nb in pos or nb not in by_id:
                continue
            dx, dy = OFFSET[key]
            pos[nb] = (x + dx, y + dy)
            queue.append((nb, x + dx, y + dy))
    # 连线没覆盖到的房间（数据不全时）补在后面
    for r in rooms:
        if r['roomId'] not in pos:
            pos[r['roomId']] = (max(p[0] for p in pos.values()) + 1, 0)
            order.append(r['roomId'])
    return pos, order, by_id


def layout_rooms(rooms, start=''):
    """对**已生效**的 maproom 行（fjId 键）做连线 BFS 摆格子。

    ★ 2026-10-30：`build_user_map` 用的是房契户型；`patch_maproom` 之后
      改造/拆房/扩建才生效。总览图必须以**补丁后**的房间为准重摆，否则
      「房间改了、地图不变」。这里不依赖 static 户型的 `specialid`：
      优先用调用方给的入口，其次找 `tsfangjian002`（屋外），最后第一间。
    """
    by_id = {}
    for r in rooms or []:
        if isinstance(r, dict) and r.get('fjId'):
            by_id[str(r['fjId'])] = r
    if not by_id:
        return {}, [], by_id
    if start not in by_id:
        start = ''
        for rid, r in by_id.items():
            if r.get('roomType') == 'tsfangjian002':
                start = rid
                break
    if start not in by_id:
        start = next(iter(by_id))

    pos = {start: (0, 0)}
    order = []
    queue = [(start, 0, 0)]
    while queue:
        rid, x, y = queue.pop(0)
        order.append(rid)
        r = by_id.get(rid) or {}
        for key in LINK_KEYS:
            nb = r.get(key)
            nb = str(nb) if isinstance(nb, str) else ''
            if not nb or nb in pos or nb not in by_id or nb == rid:
                continue
            dx, dy = OFFSET[key]
            # 同一格已被占（数据冲突）就跳过他，最后由 missing 兜底放最下行
            if (x + dx, y + dy) in pos.values():
                continue
            pos[nb] = (x + dx, y + dy)
            queue.append((nb, x + dx, y + dy))
    # 连线覆盖不到的（拆房后孤立、数据不全）：单独放最下面一行
    missing = [rid for rid in by_id if rid not in pos]
    if missing:
        y = min(p[1] for p in pos.values()) - 1
        x0 = min(p[0] for p in pos.values())
        for i, rid in enumerate(missing):
            pos[rid] = (x0 + i, y)
            order.append(rid)
    return pos, order, by_id


def rebuild_overview(maproom, entry=''):
    """用补丁后的 maproom 重算 `mapAppearance` / `mapAppearanceIndex` / 入口。

    返回 `(appearance, index, entry_room)`。空地图返回 `('', '', '')`。
    """
    rooms = [r for r in (maproom or [])
             if isinstance(r, dict) and r.get('fjId')]
    if not rooms:
        return '', '', ''
    pos, order, by_id = layout_rooms(rooms, entry)
    app_name, app_index = _render(None, rooms, pos, order, by_id)
    if entry not in by_id:
        entry = ''
        for rid, r in by_id.items():
            if r.get('roomType') == 'tsfangjian002':
                entry = rid
                break
    if entry not in by_id:
        entry = order[0] if order else ''
    return app_name, app_index, entry


def _render(hx, rooms, pos, order, by_id):
    """生成 mapAppearance（名字网格）和 mapAppearanceIndex（id 网格）。

    ★ `TotalMapUI:createRoomGroupNode`（:354）断言
      `#roomIdArray == #mapRoomNamePosArray` —— 名字分组数必须 = id 个数，
      所以两张网格要**同一个读序**。
    """
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    min_x, max_x = min(xs), max(xs)
    width = max(2, max(len(by_id[rid].get('name') or '房间') for rid in pos))
    name_lines, id_lines = [], []
    for y in range(max(ys), min(ys) - 1, -1):
        row = sorted([rid for rid, p in pos.items() if p[1] == y], key=lambda r: pos[r][0])
        if not row:
            continue
        cells = {pos[rid][0]: rid for rid in row}
        line = ''
        for x in range(min_x, max_x + 1):
            rid = cells.get(x)
            name = (by_id[rid].get('name') or '房间') if rid else ''
            line += name + '　' * (width - len(name))
            if x < max_x:
                other = cells.get(x + 1)
                linked = rid and other and (by_id[rid].get('right') == other
                                             or by_id[other].get('left') == rid)
                line += '—' if linked else '　'
        name_lines.append(line.rstrip('　'))
        id_lines.append(','.join(row))
        if y > min(ys):
            marks = ['　'] * ((max_x - min_x + 1) * (width + 1))
            for rid in row:
                x = pos[rid][0]
                for direction, symbol, shift in (('down', '▏', 0),
                                                  ('leftDown', '╱', -1),
                                                  ('rightDown', '╲', 1)):
                    target = by_id[rid].get(direction)
                    if target in pos and pos[target] == (x + shift, y - 1):
                        offset = (x - min_x) * (width + 1) + width // 2
                        if shift:
                            offset += shift * ((width + 1) // 2)
                        if 0 <= offset < len(marks):
                            marks[offset] = symbol
            if any(mark != '　' for mark in marks):
                name_lines.append(''.join(marks).rstrip('　'))
    return '\n'.join(name_lines), '\n'.join(id_lines)


def _current_land_dp(default_dp, ctx=None):
    """玩家当前实际所住地皮（`homeland_land_state.on_land`）；没有就回房契默认。

    ★★ 2026-11-08：必须按角色作用域读。迁移后真的地皮账在
      `data/users/<账号>/roles/<角色>/state/homeland_land_state.json`；
      包根只剩迁移前那份「初始地皮」⇒ 以前搬家后 `usermap.dpId` 永远回到初始地块。
    """
    d = _load_state(ctx, 'homeland_land_state.json', {}) or {}
    try:
        dp = str((d.get('on_land') or {}).get('dpId') or '')
        if dp and dp != 'None':
            return dp
    except Exception:                              # noqa: BLE001
        pass
    return default_dp


def build_user_map(mid, owner='', ctx=None):
    """造 `get_user_map` 的 `data`。"""
    fq_id = fq_by_mid(mid, ctx)
    tpl = find_fq(fq_id)
    if tpl is None:
        fq_id, tpl = 'yangzhou001', find_fq('yangzhou001')
    hx_id = tpl.get('hxId')
    hx = _tables()['hx'].get(hx_id) or _tables()['hx'].get('huxing001')

    rooms = _rooms_of(hx)
    # ★ 2026-10-01：顶级房型（yangzhou152 → huxing012）**没有房间清单** ⇒ rooms 空
    #   ⇒ `_layout` 里 `rooms[0]` 抛 IndexError ⇒ get_user_map 500/404 ⇒ 客户端
    #   「前往房屋」显示"网络连接失败"。这里兜底：
    #     ① 换一个非空户型（huxing001…）；② 实在没有就给一间默认房 + 一个默认户型，
    #   保证地图永远能生成（宁可简陋也不能整条路挂掉）。
    if not rooms:
        for _alt in ('huxing001', 'huxing002', 'huxing003', 'huxing004'):
            _a = _tables()['hx'].get(_alt)
            if isinstance(_a, dict) and _a:
                hx = _a
                rooms = _rooms_of(_a)
                if rooms:
                    break
    if not rooms:
        hx = {'1': {'roomId': 'fb999_01', 'name': '卧室', 'type': 1}}
        rooms = [dict(hx['1'])]

    overview_rooms = [dict(r, fjId=r['roomId']) for r in rooms]
    overview_entry = next((r['roomId'] for r in rooms if r.get('specialid') == 1), rooms[0]['roomId'])
    pos, order, by_id = layout_rooms(overview_rooms, overview_entry)
    app_name, app_index = _render(hx, rooms, pos, order, by_id)

    fq_name = re.sub(r'(HIY|NOR|HIW|HIG|HIR|HIB|CYN|YEL|PNK)', '', tpl.get('name') or '家园')
    # ★★ 2026-10-25（「地契变更无效」）：dpId 不能钉死在房契模板的默认地皮上 ——
    #   玩家竞价搬入新地后，`usermap.dpId` 必须跟着走（客户端 `outDoorByDp` 按它把
    #   家门连到对应城市的街道房间；以前永远连旧地址 ⇒ 搬家"看起来无效"）。
    #   真源：homeland_land_state.on_land（move_home_land 写）。
    dp_id = _current_land_dp(_pick_dp(fq_id), ctx)
    dp = {v['dpId']: v for v in _tables()['dp'].values() if v.get('dpId')}.get(dp_id) or {}
    addr = '%s%s' % (dp.get('place') or '', dp.get('name') or '')
    title = dp.get('name') or fq_name

    maproom = []
    ridx = 0
    for r in rooms:
        rid = r['roomId']
        rtype, ridx = room_type_of(r, tpl, ridx)
        # ★ 家园「屋外」这间要**明确写成"你的宅院"**：
        #   `HomelandRoomUtil:outDoorByDp` 会把屋外的 `name` 改写成城市里那个房间名
        #   （我们家门口就在「扬州大街」上，所以她改成"扬州大街"）⇒ 站在家里标题却和街上一样，
        #   很容易以为自己没进去。标题改不了（是她的代码），但 **desc 是我们的**，写清楚。
        if rtype == 'tsfangjian002':
            desc = '这里是你的宅院（%s·%s），往里走可进门前、大门、各间屋子。' % (
                dp.get('place') or '', dp.get('name') or fq_name)
        else:
            desc = room_desc(rtype, r.get('name'))
        room = {
            'fjId': rid,
            'name': r.get('name') or '房间',
            'roomType': rtype or '',
            # ★★ 2026-10-24：每个房间行必须带 **mid** —— 客户端 `templateByCustom["门"]`
            #   判 `tonumber(fq.mid) ~= tonumber(room.mid)` ⇒ 不等就把大门的
            #   「改造大门/改造门联」按钮禁掉还"大门拦住了你"（老板实测大门不可用）。
            #   顺带对齐 `BaseMap:isUserMap` 的同款判定。
            'mid': int(mid) if str(mid).isdigit() else 0,
            'desc': desc,
            'stepMusic': 'jiaobu',
            'dirIndex': 0,
            'connectPoint': 0,
            'permission': 0,
            'enterable': 1,
            'visible': 1,
            'canLeave': 1,
            'mapHide': 0,
            'operations': {},
        }
        for key in LINK_KEYS:
            v = r.get(key)
            if isinstance(v, str) and v:
                room[key] = v
        maproom.append(room)

    # 入口：屋外（specialid=1），兜底第一个
    entry = rooms[0]['roomId']
    for r in rooms:
        if r.get('specialid') == 1:
            entry = r['roomId']
            break

    fq_name = re.sub(r'(HIY|NOR|HIW|HIG|HIR|HIB|CYN|YEL|PNK)', '', tpl.get('name') or '家园')
    # ★ `dpId`（地皮）**必须有**：`HomelandModule:entryMap`（:564）会调
    #   `HomelandRoomUtil:updateDoorOutInfo(map)`：
    #     `if map.dpId and map.dpId ~= "" then outDoorByDp(map)`     ← 走这条就够了
    #     `elseif map.mid then outDoorByNoDp(map)`                   ← 这条要 map.loc_mark[3]/loc_sort
    #   没有 dpId 就会去读 `loc_mark` ⇒ `HomelandRoomUtil.lua:761
    #   attempt to index field 'loc_mark' (a nil value)`（已实测）。
    # ★ `fqId`/`houseName`/`location` 也必须有：`HomelandModule:repairData`（:618-638）会
    #   `if map.fqId ~= fq.fqId then local fqtemplate = getFangQiTemplateById(map.fqId)`
    #   ⇒ map.fqId 为 nil 就 `attempt to index local 'fqtemplate'`（已实测）。
    #   顺带把我们算出来的地址写回 `fq.location`，修掉"你的房屋地址为0"。
    usermap = {
        'mid': int(mid) if str(mid).isdigit() else 0,
        'name': title,
        'mapAppearance': app_name,
        'mapAppearanceIndex': app_index,
        'entryRoom': entry,
        'BGM': 'bgm001',
        'roomnum': len(rooms),
        'dpId': dp_id,
        'fqId': fq_id,
        # ★★ 2026-10-01：**`hxId` 必须有**。管家那排按钮里「户型图」的开关是
        #   `HomelandRoleTemplate.lua:477`：
        #       if openHuXing[map.hxId] == true then openOrCloseBtnFunc(role,"户型图","open")
        #   以前没给 ⇒ `map.hxId` 是 nil ⇒ 白名单查不到 ⇒ **户型图按钮永远不出现**
        #   （老板截图里管家只有 交谈/房屋事务/赏赐/仆人管理）。
        'hxId': hx_id,
        'houseName': title,
        'location': addr,
    }
    return {
        'usermap': usermap,
        'maproom': maproom,
        'roomfurniture': [],
        'roomperson': [],
        'owner': owner or '',
        'ver': 1,
    }


if __name__ == '__main__':
    fqid = sys.argv[1] if len(sys.argv) > 1 else 'yangzhou001'
    mid = sys.argv[2] if len(sys.argv) > 2 else '0'
    if fqid != 'auto':
        os.environ['FZ_FQ'] = fqid
    data = build_user_map(mid)
    um = data['usermap']
    print('户型 =', find_fq(fq_by_mid(mid)).get('hxId'), ' 房间数 =', len(data['maproom']))
    print('--- mapAppearanceIndex ---')
    print(um['mapAppearanceIndex'])
    print('--- mapAppearance ---')
    print(um['mapAppearance'])
    print('--- maproom[0] ---')
    print(json.dumps(data['maproom'][0], ensure_ascii=False))
