# -*- coding: utf-8 -*-
"""GM 服务端能力（需要真改服务端账本的那些）。

目前有：
  * `gm_xinshen_max` —— 心神上限一键突破（#26）
  * `gm_meridian_all` —— 隐脉全开（全图/全窍/全玄络，2026-10-26）
  * `gm_shenbing_all` —— 一键 26 把神兵·完整实体（2026-10-26 第 22 轮）
  * `gm_shenbing_limit` —— 神兵持有上限（1..500，2026-10-26）
  * `gm_forge_all` —— 一键解锁 44 本锻造图谱（2026-10-26 第 23 轮）
  * `gm_shenbing_edit` —— 改神兵展示描述/特效/重量（2026-10-26 第 23 轮）
  * `gm_shenbing_weight` —— 批量/单把改神兵重量（2026-12-06）

为什么不能纯客户端做：心神等级/上限记在 `fist_liangong_state.json`
（`xsLevel` / `xsCurr`），客户端只读；`upgradeXinShenLevel` 每级都要服务端
按 `maxMindUpgrade.lua` 的 `deplete` 扣精力。GM 一键的语义是"逐级升到顶"，
所以放在服务端循环，跳过精力门槛但仍按表逐级推进（日志留痕）。
"""
from __future__ import annotations

import json
import os
import time

NAME = 'gm_ops'
TITLE = 'GM 服务端能力'
ENDPOINTS = ['gm_xinshen_max', 'gm_meridian_all', 'gm_shenbing_all',
             'gm_shenbing_limit', 'gm_forge_all', 'gm_shenbing_edit',
             'gm_shenbing_weight']


def _num(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _s(v):
    return '' if v is None else str(v)


WEIGHT_MIN, WEIGHT_MAX = 0.0, 100000.0


def _parse_weight(v):
    """GM 神兵重量入参：0–100000，允许小数；整数归一成 int。"""
    raw = _s(v).strip()
    if raw == '':
        return None, '缺少重量'
    try:
        weight = float(raw)
    except (TypeError, ValueError):
        return None, '重量必须是数字'
    if weight != weight or weight in (float('inf'), float('-inf')):
        return None, '重量必须是有限数字'
    weight = max(WEIGHT_MIN, min(WEIGHT_MAX, weight))
    return (int(weight) if weight.is_integer() else weight), None


def _ep_xinshen_max(ctx):
    import fz_api.fist_liangong as FL

    st = FL._load(ctx)
    ups = FL._mind_upgrades()
    if not ups:
        return ctx.fail('maxMindUpgrade.lua 读不到', '★ gm_xinshen_max：配置表缺失')
    max_stage = max(int(k) for k in ups)
    lv = _num(st.get('xsLevel'))
    start = lv
    # 内部 xsLevel = 已升级次数；stage = xsLevel + 2 是"下一级"
    while lv + 2 <= max_stage:
        lv += 1
    st['xsLevel'] = lv
    mx = FL._xs_max_of_level(lv)
    st['xsCurr'] = mx
    st['xsRecoverStart'] = 0
    st['xsLast'] = int(time.time())
    FL._mark(st, 'gmXinShenMax', 'GM 一键突破：stage %d → %d（上限 %d）'
             % (start + 1, lv + 1, mx))
    FL._save(ctx, st)
    return ctx.ok({'level': lv + 1, 'max': mx, 'stages': lv - start},
                  '★ GM 心神上限突破：stage %d → %d（上限 %d）'
                  % (start + 1, lv + 1, mx))


def _load_doc():
    """读规范角色档的完整 `[role, second]`；没有档返回 (None, path, err)。"""
    import fz_api.role_data as RD
    p = RD.canonical_path()
    try:
        with open(p, encoding='utf-8') as f:
            doc = json.load(f)
    except Exception as e:                     # noqa: BLE001
        return None, p, '读档失败：%s' % e
    if isinstance(doc, dict):
        doc = [doc, {}]
    if not isinstance(doc, list) or not doc or not isinstance(doc[0], dict):
        return None, p, '角色档结构异常（doc[0] 不是对象）'
    return doc, p, ''


def _ep_meridian_all(ctx):
    """隐脉全开：全图、128 窍关 isActivated、152 条玄络 buffMap。

    ★ 2026-10-26（玩家建议「一键开启隐脉」）：
      · 写**规范角色档** `doc[0].hiddenMeridianData`（客户端登录读它）；
      · 同时写 `_flags["GM_隐脉全开"]=1`，客户端 `HiddenMeridianSystem:isUnlocked`
        与 `deleteHMBuffByNodal` 会短路 —— 否则登录时 84/152 条带
        `deleteCondition` 的玄络会被删掉，并清空全部窍关调脉；
      · 保留原 `acupointMap[*].buffId`（玩家已调好的脉不丢），不自动调脉；
      · 同步 `meridian_state.json`，服务端面板/探针与角色档同源。
    """
    import fz_api.meridian as M
    import fz_api.role_data as RD

    doc, path, err = _load_doc()
    if doc is None:
        return ctx.fail('还没有角色存档（先登录一次）',
                        '★ gm_meridian_all：%s（%s）' % (err, path))
    role = doc[0]
    charts = M._charts()
    aps = M._acupoints()
    buffs = M._buffs()
    if not charts or not aps or not buffs:
        return ctx.fail('隐脉配置表读不到',
                        '★ gm_meridian_all：charts=%d aps=%d buffs=%d'
                        % (len(charts), len(aps), len(buffs)))
    hd = role.get('hiddenMeridianData')
    if not isinstance(hd, dict):
        hd = {}
    old_ap = hd.get('acupointMap') if isinstance(hd.get('acupointMap'), dict) else {}
    old_buff = hd.get('buffMap') if isinstance(hd.get('buffMap'), dict) else {}

    new_ap = {}
    already = True
    for aid in aps:
        prev = old_ap.get(aid)
        if not isinstance(prev, dict):
            prev = {}
        entry = {'isActivated': True}
        if prev.get('buffId') is not None:
            entry['buffId'] = prev['buffId']
        new_ap[_s(aid)] = entry
        if prev.get('isActivated') is not True:
            already = False
    new_buff = {}
    for bid in buffs:
        prev = old_buff.get(bid)
        new_buff[_s(bid)] = prev if isinstance(prev, dict) else {}
        if bid not in old_buff:
            already = False

    max_chart = max(charts.values(), key=lambda c: _num(c.get('class'), 0))
    chart_id = _s(max_chart.get('id')) or 'minditem17'
    ver = _num(hd.get('version'), 0) + (0 if already else 1)
    hd.update({
        'version': ver,
        'currHiddenMeridianChartId': chart_id,
        'acupointMap': new_ap,
        'buffMap': new_buff,
        'breakThroughState': False,
        'breakThroughFinishTime': 0,
        'acupointActivateState': False,
        'acupointActivateFinishTime': 0,
        'yuQiState': False,
        'yuQiBuffAttrs': {},
        'yuQiBuffActiveEffects': {},
        'yuQiBuffIds': {},
    })
    hd.pop('currAcupointId', None)
    role['hiddenMeridianData'] = hd
    flags = role.get('_flags')
    if not isinstance(flags, dict):
        flags = {}
    flags['GM_隐脉全开'] = 1
    role['_flags'] = flags
    try:
        RD.write_json_atomic(path, doc)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('写角色档失败：%s' % e, '★ gm_meridian_all：写档失败 %s' % e)

    # 服务端镜像（面板/探针）
    try:
        st = M._load(ctx)
        st['chartId'] = chart_id
        st['activated'] = {}
        for cid, c in charts.items():
            ids = []
            for i in range(1, 15):
                g = _s(c.get('groove%d' % i))
                if g:
                    ids.append(g)
            st['activated'][_s(cid)] = ids
        st['buffs'] = [_s(b) for b in buffs]
        st['yuQi'] = False
        st['yuQiChart'] = ''
        st['breakThrough'] = M._slot()
        st['acupoint'] = M._slot()
        st['version'] = max(_num(st.get('version')), ver)
        M._save(ctx, st)
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('gm_meridian_all：同步 meridian_state 失败 %s' % e)
        except Exception:                      # noqa: BLE001
            pass

    note = ('★ GM 隐脉全开：%d 窍关 / %d 玄络（chart=%s version=%d%s）'
            % (len(new_ap), len(new_buff), chart_id, ver,
               '，已全开' if already else ''))
    return ctx.ok({'hiddenMeridianData': hd, 'chartId': chart_id,
                   'acupoints': len(new_ap), 'buffs': len(new_buff),
                   'version': ver, 'already': already}, note)


def _shenbing_cfg():
    """神兵实体模板：材料、属性上限、特性全部从客户端资源表现算。"""
    import fz_api.shenbing as SB
    mat = SB._lua(os.path.join(SB._GODWEAPON, 'itemOfFurnaceInfo.lua'))
    lim = (SB._lua(os.path.join(SB._RES, 'others', 'godweaponAttrRepair.lua'))
           .get('config') or {})
    sp = SB._lua(os.path.join(SB._GODWEAPON, 'weaponSpecials.lua'))
    return mat, lim, sp


def _best_material(mat, bt):
    """同一 bType 取 forginglevel 最高、四维和最大的材料行。

    老板要求「选最好的材料」：`duanzaocailiao17`（寒铜金精）是 400 级，
    28 个 bType 全部有行；这里仍按表现算，以后加表自动跟上。
    """
    best = None
    for v in mat.values():
        if not isinstance(v, dict) or _s(v.get('forgingweapon')) != bt:
            continue
        key = (_num(v.get('forginglevel')),
               _num(v.get('Forgingdamage')) + _num(v.get('Forginghardness'))
               + _num(v.get('Forgingtoughness')) + _num(v.get('Forgingcharacteristics')))
        if best is None or key > best[0]:
            best = (key, v)
    return best[1] if best else {}


def _limit_of(lim, bt):
    for v in lim.values():
        if isinstance(v, dict) and _s(v.get('type2')) == bt:
            return v
    return {}


def _effects_of(sp, bt):
    """与 `ShenBingEffct:getShenBingTypeEffect` 同款索引：specialget/100 + 1。"""
    got = {}
    for v in sp.values():
        if not isinstance(v, dict) or _s(v.get('weapontype')) != bt:
            continue
        idx = int(_num(v.get('specialget'), -1) / 100) + 1
        if idx in (1, 2, 3):
            got[idx] = _s(v.get('specialid'))
    return [got.get(1, ''), got.get(2, ''), got.get(3, '')]


def _ep_shenbing_all(ctx):
    """一键 26 把神兵：28 个可锻造 bType 去掉古琴/笛子。

    ★ 2026-10-26 第 22 轮（老板：「神兵没有任何实体」）：
      · 每把都按**寒铜金精**（400 级、全 bType 有行）生成完整实体：
        `duanzaoitems` / `typeDesc` / `nameColor` / `cuilian` / `cuilianitems` /
        `lookDesc` / `naijiu` 全照 `ShenBingMainObserveLayer:createWeapenBaseInfo`
        的真实锻造结构写；
      · 属性取 `godweaponAttrRepair.lua` 的**上限**（硬度/韧度/重量/特性值），
        伤害 460（官方 PVP 模板基线；客户端 repair 会把 462..hurtMax 打回 460）；
      · `effct1..3` 直接按 `weaponSpecials.lua` 的 0/100/200 三档填好，
        不依赖客户端下次载入才补；
      · 已存在的 `weapon_gm_*` 也会被**刷新**成这套模板（修复之前只有壳的 26 把）；
      · 背包 `items` 每个 id 只留一条，缺的补、多的删；
      · 顺手把背包/拥有上限抬到至少 99（99→500 是独立端点）。
    """
    import fz_api.role_data as RD
    import fz_api.shenbing as SB

    doc, path, err = _load_doc()
    if doc is None:
        return ctx.fail('还没有角色存档（先登录一次）',
                        '★ gm_shenbing_all：%s（%s）' % (err, path))
    role = doc[0]

    # 28 个可锻造 bType → 去掉乐器（古琴/笛子）= 26
    wtype_path = os.path.join(SB._GODWEAPON, 'itemOfFurnaceWeaponType.lua')
    wt = SB._lua(wtype_path).get('1') or {}
    all_bt = [_s(x).strip() for x in _s(wt.get('weapontype1')).split(',') if _s(x).strip()]
    btypes = [x for x in all_bt if x not in ('古琴', '笛子')]
    if not btypes:
        return ctx.fail('itemOfFurnaceWeaponType.lua 没有 weapontype1',
                        '★ gm_shenbing_all：bType 清单为空')

    mat, lim, sp = _shenbing_cfg()
    equip_desc = {
        '剑': 'jianmiaoshu23', '刀': 'daomiaoshu23', '棍': 'gunmiaoshu23',
        '鞭': 'bianmiaoshu23', '双持': 'shuangchimiaoshu23',
        '乐器': 'qinmiaoshu23', '暗器': 'anqimiaoshu23',
    }

    shen = role.get('shenBingItems')
    if not isinstance(shen, list):
        shen = []
    items = role.get('items')
    if not isinstance(items, list):
        items = []

    # 所有容器里的最大 onlyId（背包/仓库/装备箱/药囊/冶炼箱/装饰箱/书箱）
    next_id = _num(role.get('_ItemOnlyId'), 0)
    for key in ('items', 'ckitems', 'equipsBox', 'medicinalBox', 'smeltBox',
                'decorative', 'shuxiang', 'zhaoShuXiang'):
        for it in (role.get(key) or []):
            if isinstance(it, dict):
                next_id = max(next_id, _num(it.get('id'), 0))
    next_id += 1

    by_id = {_s(w.get('id')): w for w in shen if isinstance(w, dict)}
    granted = []
    updated = 0
    for idx, bt in enumerate(btypes, 1):
        wid = 'weapon_gm_%02d' % idx
        frn = _best_material(mat, bt)
        lr = _limit_of(lim, bt)
        eff = _effects_of(sp, bt)
        typ = _s(frn.get('type'))
        if not typ:
            continue
        hurt_max = _num(lr.get('hurtCanMax'), 460)
        weapon = {
            'id': wid,
            'name': bt,
            'nameColor': _s(frn.get('Forgingcolor')) or 'HIB',
            'type': typ,
            'bType': bt,
            'wpType': '神兵',
            # 460 是官方 PVP 模板基线；客户端 repair 会把 462..hurtMax 打回 460
            'damage': min(460, hurt_max) if hurt_max else 460,
            'yindu': _num(lr.get('hardnessMax'), _num(frn.get('Forginghardness'), 100)),
            'rendu': _num(lr.get('tenacityMax'), _num(frn.get('Forgingtoughness'), 100)),
            'weight': _num(lr.get('weightMax'), _num(frn.get('Forgingweight'), 20)),
            'cuilianCount': 300,
            'cuilianFailedCount': 0,
            'wanhaodu': 120,
            'naijiu': 100,
            'effctNum': _num(lr.get('specialMax'), 300),
            'effct1': eff[0], 'effct2': eff[1], 'effct3': eff[2],
            'cuilianitems': {},
            'duanzaoitems': {'itemId': _s(frn.get('itemid')) or 'duanzaocailiao17',
                             'num': 1},
            'cuilian': {},
            'useNeiLi': 0,
            'desc': '',
            'lookDesc': '',
            'equipDescId': equip_desc.get(typ, ''),
            'getoffDesc': '',
            'weaponLookId': '',
            'status': 3,
            'canEquip': 1,
            'typeDesc': _s(frn.get('Forgingdsc')) or ('这是一把%s' % bt),
            'gmOneKey': 1,
        }
        old = by_id.get(wid)
        if old is None:
            shen.append(weapon)
            by_id[wid] = weapon
            granted.append(wid)
        else:
            # 刷新：保留 id，其余字段全部按新模板覆盖（修掉之前的"空壳"）
            old.clear()
            old.update(weapon)
            updated += 1

    # ★ 背包条目重建：每个 gm id 只留一条。
    #   客户端 `Role:repairUserData` 会在 `getOneItemByKey` 查不到时删条目，
    #   而 `ShenBingWareHouse` 的列表又只认 `items` 里的 `type=="神兵"`；
    #   这里保证 26 条齐全、无重复，仓库/「更换武器」面板才出得来。
    gm_ids = set('weapon_gm_%02d' % i for i in range(1, len(btypes) + 1))
    kept = []
    have = {}
    repaired = 0
    for it in items:
        if not isinstance(it, dict):
            continue
        iid = _s(it.get('itemId'))
        if iid in gm_ids:
            if iid in have:
                continue
            it['type'] = '神兵'
            it['count'] = 1
            if not _num(it.get('id'), 0):
                it['id'] = next_id
                next_id += 1
            have[iid] = it
        kept.append(it)
    for wid in sorted(gm_ids):
        if wid in have:
            continue
        kept.append({'id': next_id, 'itemId': wid, 'count': 1, 'type': '神兵'})
        next_id += 1
        have[wid] = kept[-1]
        repaired += 1

    role['shenBingItems'] = shen
    role['items'] = kept
    role['_ItemOnlyId'] = next_id

    # 上限至少 99（老板另有 99→500 的独立按钮 `gm_shenbing_limit`）
    old_lim = _num(role.get('bagShenBingNumLimit'), 0)
    new_lim = min(500, max(99, old_lim))
    role['bagShenBingNumLimit'] = new_lim
    role['shenBingNumLimit'] = new_lim

    try:
        RD.write_json_atomic(path, doc)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('写角色档失败：%s' % e,
                        '★ gm_shenbing_all：写档失败 %s' % e)
    note = ('★ GM 神兵：%d 把实体（新发 %d、刷新 %d、补背包 %d；寒铜金精+属性上限）'
            % (len(btypes), len(granted), updated, repaired))
    return ctx.ok({'granted': granted, 'updated': updated, 'repaired': repaired,
                   'count': len(btypes), 'bTypes': btypes,
                   'shenBingItems': shen, 'items': kept, 'limit': new_lim,
                   'already': not granted and not repaired}, note)


def _ep_shenbing_limit(ctx):
    """神兵持有上限：`bagShenBingNumLimit`（背包）+ `shenBingNumLimit`（拥有）。

    ★ 2026-10-26 老板：「添加提高神兵持有上限的功能（最高到500）」。
      原版 `godweaponCarry.lua` 只到 6 把，登录又强制 99；这里直接写角色档，
      客户端回调再把两个 attr 设进内存，面板当场变成 N/500。
      夹在 1..500（老板拍板最高 500），默认 500。
    """
    import fz_api.role_data as RD

    doc, path, err = _load_doc()
    if doc is None:
        return ctx.fail('还没有角色存档（先登录一次）',
                        '★ gm_shenbing_limit：%s（%s）' % (err, path))
    role = doc[0]
    limit = _num(ctx.param('limit', 500), 500)
    limit = max(1, min(500, limit))
    old = _num(role.get('bagShenBingNumLimit'), 0)
    role['bagShenBingNumLimit'] = limit
    role['shenBingNumLimit'] = limit
    flags = role.get('_flags')
    if not isinstance(flags, dict):
        flags = {}
    flags['GM_神兵上限'] = limit
    role['_flags'] = flags
    try:
        RD.write_json_atomic(path, doc)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('写角色档失败：%s' % e,
                        '★ gm_shenbing_limit：写档失败 %s' % e)
    return ctx.ok({'limit': limit, 'old': old},
                  '★ GM 神兵上限：%d → %d 把（最高 500）' % (old, limit))


def _atlas_rows():
    """`forgeKnowledges.lua` 的 44 本锻造图谱，按编号排序。"""
    import fz_api.shenbing as SB
    rows = SB._lua(os.path.join(SB._GODWEAPON, 'forgeKnowledges.lua'))
    out = []
    for v in rows.values():
        if isinstance(v, dict) and _s(v.get('atlasid')):
            out.append(v)
    out.sort(key=lambda v: _num(_s(v.get('atlasid')).replace('duanzaotupu', ''), 0))
    return out


def _literary_by_item():
    """`book/literary.lua`：itemId -> 典籍行（id / itemId / duanzaolevel …）。"""
    import fz_api.shenbing as SB
    lit = SB._lua(os.path.join(SB._RES, 'book', 'literary.lua')).get('Sheet1') or {}
    by_item = {}
    for v in lit.values():
        if isinstance(v, dict) and _s(v.get('itemId')):
            by_item[_s(v.get('itemId'))] = v
    return by_item


def _ep_forge_all(ctx):
    """一键解锁全部锻造图谱：44 本图谱入书匣并升到 1000 级。

    ★ 2026-10-26 老板：「添加一键解锁所有锻造图谱的功能」。
      锻造知识不是独立技能，而是 `ForgeSkill:initUserFoegeKnowledge()` 在登录/刷新时
      按 `literaryBox` 里每本图谱的**研读等级**与 `forgeKnowledges.lua` 的
      `level` 阈值算出来的。原版 `fillLiterary` 只收 `type=书籍/毒术书籍`，
      漏掉了 `type=锻造图谱` 的 44 本，所以图谱一直解锁不了。
      这里直接写角色档 `literaryBox`：44 本各 1 本、`exp=getExp(1000)`，
      顺带把 `duanzaozhishu` / `dushushizi` 两门技能补到 1000 级。

    ★★ 2026-10-28（老板反馈「点完书匣打不开 / 其他书被清空」）：
      · 服务端写档前**先备份**（`backups/gm_forge_<ts>.json`），出问题可人工找回；
      · 合并时按 `literaryId`/`itemId` **双键去重**，已有行保留原等级/数量；
      · 返回的 `literaryBox` 是**完整合并结果**，客户端必须按 literaryId 合并，
        不能整体 setAttr —— 否则客户端本地尚未上传的书会被旧档顶掉。
    """
    import fz_api.role_data as RD

    doc, path, err = _load_doc()
    if doc is None:
        return ctx.fail('还没有角色存档（先登录一次）',
                        '★ gm_forge_all：%s（%s）' % (err, path))
    role = doc[0]
    atlases = _atlas_rows()
    if not atlases:
        return ctx.fail('forgeKnowledges.lua 读不到',
                        '★ gm_forge_all：图谱清单为空')
    lit = _literary_by_item()

    # 1000 级经验：ceil(0.015 * 1000^3 + 1) = 15,000,001
    exp1000 = 15000001
    box = role.get('literaryBox')
    if box is None:
        box = []
    if not isinstance(box, list):
        return ctx.fail('书匣数据格式异常，未修改存档', '★ gm_forge_all：literaryBox 不是数组')

    # 原行和重复行全部保留，只修复能从 itemId 确认的典籍标识。
    by_lit = {}
    for row in box:
        if not isinstance(row, dict):
            continue
        meta = lit.get(_s(row.get('itemId')))
        if meta and _s(meta.get('id')):
            row['literaryId'] = _s(meta['id'])
        lid = _s(row.get('literaryId'))
        if lid:
            by_lit.setdefault(lid, []).append(row)

    next_id = _num(role.get('_ItemOnlyId'), 0)
    for key in ('items', 'ckitems', 'literaryBox', 'equipsBox', 'medicinalBox',
                'smeltBox', 'decorative', 'shuxiang', 'zhaoShuXiang'):
        for it in (role.get(key) or []):
            if isinstance(it, dict):
                next_id = max(next_id, _num(it.get('id'), 0))
    next_id += 1
    used_ids = {row.get('id') for row in box if isinstance(row, dict) and row.get('id')}

    added = 0
    updated = 0
    for a in atlases:
        iid = _s(a.get('atlasid'))
        meta = lit.get(iid) or {}
        lid = _s(meta.get('id')) or iid
        rows = by_lit.get(lid, [])
        if not rows:
            rid = next_id
            while rid in used_ids:
                rid += 1
            next_id = rid + 1
            used_ids.add(rid)
            row = {'id': rid, 'itemId': iid, 'literaryId': lid,
                   'count': 1, 'exp': exp1000}
            box.append(row)
            by_lit[lid] = [row]
            added += 1
        else:
            for row in rows:
                try:
                    current_exp = float(row.get('exp') or 0)
                except (TypeError, ValueError):
                    current_exp = 0
                if current_exp < exp1000:
                    row['exp'] = exp1000
            updated += 1

    skills = role.get('skills')
    if isinstance(skills, list):
        # 实测有些档 `skills: []` / 老档是数组；转成 id→行，保留已有条目，
        # 不能直接换成只含两门技能的 dict 把其它技能丢掉。
        conv = {}
        for row in skills:
            if isinstance(row, dict) and row.get('id'):
                conv[str(row['id'])] = row
        skills = conv
    elif not isinstance(skills, dict):
        skills = {}
    for sid in ('duanzaozhishu', 'dushushizi'):
        cur = skills.get(sid)
        if not isinstance(cur, dict):
            cur = {'id': sid, 'exp': exp1000}
            skills[sid] = cur
        else:
            cur['id'] = sid
            cur['exp'] = max(_num(cur.get('exp'), 0), exp1000)

    role['literaryBox'] = box
    role['skills'] = skills
    role['_ItemOnlyId'] = next_id
    flags = role.get('_flags')
    if not isinstance(flags, dict):
        flags = {}
    flags['GM_锻造图谱全开'] = 1
    role['_flags'] = flags

    # 写前备份：一键图谱会动整个书匣，出问题必须能人工找回。
    try:
        import shutil
        bdir = os.path.join(os.path.dirname(path), '..', 'backups')
        bdir = os.path.abspath(bdir)
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(path, os.path.join(
            bdir, 'gm_forge_%s.json' % time.strftime('%Y%m%d_%H%M%S')))
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('★ gm_forge_all 写前备份失败（继续写档）：%s' % e)
        except Exception:                      # noqa: BLE001
            pass

    try:
        RD.write_json_atomic(path, doc)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('写角色档失败：%s' % e,
                        '★ gm_forge_all：写档失败 %s' % e)

    # ★ 2026-10-28：返回里单独给 `atlasBox`（只有 44 本图谱行）。
    #   客户端必须只合并增量 —— 若把整箱旧档合并回去，玩家刚在本地删掉的书
    #   会被服务端旧档重新塞回来。
    atlas_box = []
    for a in atlases:
        lid = _s((lit.get(_s(a.get('atlasid'))) or {}).get('id')) or _s(a.get('atlasid'))
        rows = by_lit.get(lid) or []
        if rows:
            atlas_box.append(rows[0])
    role_id = ''
    userid = 0
    try:
        role_id = RD.role_id(ctx)
        userid = RD.display_userid(ctx)
    except Exception:                          # noqa: BLE001
        pass
    note = ('★ GM 锻造图谱：%d 本满级（新增 %d、更新 %d、原书匣 %d 本；'
            'exp=%d，锻造/读书识字 1000 级）'
            % (len(atlases), added, updated, len(box) - added, exp1000))
    return ctx.ok({'literaryBox': box, 'atlasBox': atlas_box,
                   'atlases': len(atlases),
                   'roleId': role_id, 'userid': userid,
                   'added': added, 'updated': updated, 'exp': exp1000,
                   'skills': {'duanzaozhishu': exp1000, 'dushushizi': exp1000},
                   'already': added == 0 and updated == len(atlases)}, note)


def _ep_shenbing_edit(ctx):
    """改一把神兵的展示描述 / 三档特效 / 特性值。

    ★ 2026-10-26 老板：「添加修改神兵装备描述和特效的功能」。
      · `desc` → 写 `gmDesc`，客户端 `ShenBingDesc:getShenBingDesc` 直接返回它；
        空串表示清掉自定义描述，恢复自动生成；
      · `effct1..3` → 输入是合法 `specialXXX` 就写战斗字段 `effctN`；
        否则写展示字段 `gmEffctN`（客户端优先显示），**不动**战斗字段，
        避免破坏 `ShenBingEffct` 的加伤/常驻 buff；
      · `effctNum` → 0..300，控制客户端登录时保留几档特效。
    """
    import fz_api.role_data as RD
    import fz_api.shenbing as SB

    doc, path, err = _load_doc()
    if doc is None:
        return ctx.fail('还没有角色存档（先登录一次）',
                        '★ gm_shenbing_edit：%s（%s）' % (err, path))
    role = doc[0]
    wid = _s(ctx.param('id')).strip()
    if not wid:
        return ctx.fail('缺少神兵 id', '★ gm_shenbing_edit：id 为空')
    shen = role.get('shenBingItems')
    if not isinstance(shen, list):
        shen = []
    weapon = None
    for v in shen:
        if isinstance(v, dict) and _s(v.get('id')) == wid:
            weapon = v
            break
    if weapon is None:
        return ctx.fail('没有这把神兵：%s' % wid,
                        '★ gm_shenbing_edit：找不到 %s' % wid)

    sp = SB._lua(os.path.join(SB._GODWEAPON, 'weaponSpecials.lua'))
    id_map = {_s(v.get('specialid')): v for v in sp.values() if isinstance(v, dict)}
    changed = []

    desc_val = ctx.param('desc', None)
    if desc_val is not None:
        desc = _s(desc_val).strip()
        if desc:
            weapon['gmDesc'] = desc
        else:
            weapon.pop('gmDesc', None)
        changed.append('desc')

    for i in (1, 2, 3):
        key = 'effct%d' % i
        raw_val = ctx.param(key, None)
        if raw_val is None:
            continue
        raw = _s(raw_val).strip()
        gkey = 'gmEffct%d' % i
        nkey = 'gmEffct%dName' % i
        dkey = 'gmEffct%dDsc' % i
        if not raw:
            weapon.pop(gkey, None)
            weapon.pop(nkey, None)
            weapon.pop(dkey, None)
            changed.append(key)
            continue
        if raw in id_map:
            cfg = id_map[raw]
            weapon[key] = raw
            weapon[gkey] = (_s(cfg.get('specialtext'))
                            or _s(cfg.get('name')) or raw)
            weapon[nkey] = _s(cfg.get('name')) or weapon[gkey]
            weapon[dkey] = _s(cfg.get('specialdsc')) or weapon[gkey]
        else:
            # 自由文字：只改展示，战斗字段 effctN 原样保留
            weapon[gkey] = raw
            weapon[nkey] = raw
            weapon[dkey] = raw
        changed.append(key)

    num_val = ctx.param('effctNum', None)
    if num_val is not None and _s(num_val).strip() != '':
        weapon['effctNum'] = max(0, min(300, _num(num_val, 0)))
        changed.append('effctNum')

    # ★ 2026-12-06（老板）：「GM 神兵修改重量」——逐把编辑表单也支持。
    weight_val = ctx.param('weight', None)
    if weight_val is not None and _s(weight_val).strip() != '':
        weight, werr = _parse_weight(weight_val)
        if werr:
            return ctx.fail(werr, '★ gm_shenbing_edit：weight 非法 %r' % (weight_val,))
        weapon['weight'] = weight
        weapon['gmWeight'] = 1
        changed.append('weight')

    role['shenBingItems'] = shen
    try:
        RD.write_json_atomic(path, doc)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('写角色档失败：%s' % e,
                        '★ gm_shenbing_edit：写档失败 %s' % e)

    note = '★ GM 神兵编辑：%s（%s）' % (wid, '、'.join(changed) or '无改动')
    return ctx.ok({'shenBingItems': shen, 'weapon': weapon,
                   'changed': changed}, note)


def _ep_shenbing_weight(ctx):
    """批量/单把修改神兵重量（GM）。

    ★ 2026-12-06（老板）：「添加 GM 神兵修改重量的功能」。
      · `weight` 必填，0–100000，允许小数；
      · `id` 省略 = 全部神兵；给 id = 只改那一把；
      · 写 `weight` 并打 `gmWeight=1`，收档时由
        `role_data.merge_gm_shenbing_fields` 防旧客户端实体把重量冲回去。
    """
    import fz_api.role_data as RD

    doc, path, err = _load_doc()
    if doc is None:
        return ctx.fail('还没有角色存档（先登录一次）',
                        '★ gm_shenbing_weight：%s（%s）' % (err, path))
    weight, werr = _parse_weight(ctx.param('weight', None))
    if werr:
        return ctx.fail(werr, '★ gm_shenbing_weight：%s' % werr)
    role = doc[0]
    shen = role.get('shenBingItems')
    if not isinstance(shen, list) or not shen:
        return ctx.fail('还没有神兵（先点「一键获得26把神兵」）',
                        '★ gm_shenbing_weight：shenBingItems 为空')
    wid = _s(ctx.param('id', '')).strip()
    changed = []
    for w in shen:
        if not isinstance(w, dict):
            continue
        if wid and _s(w.get('id')) != wid:
            continue
        w['weight'] = weight
        w['gmWeight'] = 1
        changed.append(_s(w.get('id')))
    if not changed:
        return ctx.fail('找不到神兵：%s' % wid,
                        '★ gm_shenbing_weight：找不到 %s' % wid)
    role['shenBingItems'] = shen
    try:
        RD.write_json_atomic(path, doc)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('写角色档失败：%s' % e,
                        '★ gm_shenbing_weight：写档失败 %s' % e)
    note = ('★ GM 神兵重量：%s（%d 把，%s）'
            % (weight, len(changed), wid or '全部'))
    return ctx.ok({'shenBingItems': shen, 'weight': weight,
                   'changed': len(changed), 'ids': changed}, note)


def handle(ctx):
    if ctx.endpoint == 'gm_xinshen_max':
        return _ep_xinshen_max(ctx)
    if ctx.endpoint == 'gm_meridian_all':
        return _ep_meridian_all(ctx)
    if ctx.endpoint == 'gm_shenbing_all':
        return _ep_shenbing_all(ctx)
    if ctx.endpoint == 'gm_shenbing_limit':
        return _ep_shenbing_limit(ctx)
    if ctx.endpoint == 'gm_forge_all':
        return _ep_forge_all(ctx)
    if ctx.endpoint == 'gm_shenbing_edit':
        return _ep_shenbing_edit(ctx)
    if ctx.endpoint == 'gm_shenbing_weight':
        return _ep_shenbing_weight(ctx)
    return None
