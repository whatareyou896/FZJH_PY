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
# ★ 2026-10-04 商城空货架修复：客户端资源表解析——PC 开发树优先，设备上自动回退
#   到包内 client_fz 副本（jhserver/client_fz = fangzhi_lua_dec 的同步拷贝）。
def _fz_res(*parts):
    base = os.path.join(_OFF_FZ_ROOT, 'res', 'script')
    if not os.path.isdir(base):
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            '..', 'client_fz', 'res', 'script')
    return os.path.join(base, *parts)

# -*- coding: utf-8 -*-
"""挑战副本 / 挑战地图 —— 1:1 还原她的 `ChallengeMapSystem` 契约。

契约来源（她的 lua，逐个读过）：
  * `assets/src/app/models/ChallengeMap/ChallengeMapSystem.lua`
      - `enterChallengeMap`        → `challengemap_enter`
            读 `data.level`（数字，`role:getLv() < level` → 等级不足）
            读 `data.sign`（对象；`sign[1]`/`sign[2]` 拿去 `role:getFlag(sign[1])` 比对，
            所以必须是 **对象**，给 nil 也可能被 `sign and sign[1]` 跳过后没事，但给字符串必崩）
      - `challengeMapConfirmConsume` → `challengemap_confirm_consume`（只读 errcode）
      - `challengeMapFinish`         → `challengemap_finish`  读 `data.award_id`（字符串）
            `award_id` 会被喂给 `RewardManager:getRewardArrayWithRewardSchemeWithoutRestriction`，
            **该策略 id 查不到时 RewardManager 直接 error() ⇒ 应答回调被 xpcall 吞掉 ⇒ 客户端卡死**，
            所以这里只回她在 `rewardScheme.lua` 里真有的策略 id（155 张副本的 awardId 全部命中）。
      - `challengeMapGetAward`       → `challengemap_award`
            读 `data.award_list`（数组，元素 `{type,id,num}`，逐条 `getAward` 后送
            `ChallengeMapFinishPresenter:setListViewReward` 再读 id/num/type；**缺了必崩**）
            读 `data.msg`（字符串，可空） / `data.currencyVersion`（数字）
      - `challengeMapIsCustoms`     → `challengemap_is_customs`（只读 errcode，data 不读）
      - `reEnterChallengemap`       → `reenter_challengemap`
            读 `data.challengemap`（对象） → `data.challengemap.map_id`（字符串）
            再 `ChallengeMapResource:getMapInfoById(map_id)`，**map_id 必须是 mapInfo 的键**，
            否则 `__enterMap` → `createMap` 里 assert 失败 ⇒ 卡死。
  * `assets/src/app/models/ChallengeMap/ChallengeMapConstant.lua`
      - `FinishType.Normal=1 / Faster=2`
      - `RewardType.Loc_Item=1 / Loc_Attr=2 / net_Res=3 / BasicTitle=4`
  * `assets/src/app/models/ChallengeMap/ChallengeMapResource.lua`
      - 副本表 = `script.challengeMap.mapInfo["map"]`；标记表 = `script.challengeMap.flags["flag"]`

数据来源（她自己的资源表，运行期惰性解析）：
  * `res/script/challengeMap/mapInfo.lua` 的 `["map"]` —— 副本 id / 名称 / 等级 / 章节 / 奖励策略 /
    资源奖励 `rsesources=[["amartial",45],...]` / `sign` / `ExpendItem`（155 张，全用上）
  * `res/script/store/shoplist.lua` 的 `["Sheet1"]` —— `rsesources` 里的 `itemId` 反查成
    `Item:getOneItemByKey` 认的货架键（形如 "400040"），155 张副本的 rsesources 全部能反查到

状态：`work/challengemap_state.json` —— 进入 / 扣料 / 通关 / 领奖都真写盘。
"""
import os
import copy
import time

NAME = 'challenge_map'
TITLE = '挑战地图/挑战副本'
ENDPOINTS = [
    'get_user_anecdote',
    'challengemap_enter',
    'challengemap_finish',
    'challengemap_award',
    'challengemap_confirm_consume',
    'challengemap_is_customs',
    'challengemap_abort_entry',
    'reenter_challengemap',
]

#: 轶闻值上限。轶闻副本最高档的 `strain` 是 90（15/30/45/60/75/90 六档），
#: 官方语义是"用轶闻值换入场资格"；旧的 5 会让所有需要扣点的副本都进不去。
ANECDOTES_MAX = 90

STATE = 'challengemap_state.json'

RES = _fz_res()
MAPINFO = RES + r'/challengeMap/mapInfo.lua'
SHOPLIST = RES + r'/store/shoplist.lua'
REWARDSCHEME = RES + r'/rewardScheme.lua'

# ChallengeMapConstant.RewardType
RT_ITEM, RT_ATTR, RT_NET, RT_TITLE = 1, 2, 3, 4


def _s(v):
    return '' if v is None else str(v)


_CACHE = {}




def _lua_table(path, sheet=None):
    try:
        import fz_luatable
        t = fz_luatable.load_lua_table(path)
    except Exception:                          # noqa: BLE001
        return {}
    if not isinstance(t, dict):
        return {}
    if sheet is not None:
        v = t.get(sheet)
        return v if isinstance(v, dict) else {}
    return t


def _maps():
    """`res/script/challengeMap/mapInfo.lua["map"]` —— 副本 id → 副本配置。"""
    c = _CACHE.get('map')
    if c is None:
        c = _lua_table(MAPINFO, 'map')
        _CACHE['map'] = c
    return c


def _shop():
    c = _CACHE.get('shop')
    if c is None:
        c = _lua_table(SHOPLIST, 'Sheet1')
        _CACHE['shop'] = c
    return c


def _shop_by_itemid():
    """`itemId`（如 'amartial'）→ 货架键（如 '400040'）。"""
    c = _CACHE.get('shop_rev')
    if c is None:
        c = {}
        for k, v in _shop().items():
            iid = v.get('itemId') if isinstance(v, dict) else None
            if iid is not None:
                c.setdefault(str(iid), str(k))
        _CACHE['shop_rev'] = c
    return c


def _schemes():
    c = _CACHE.get('scheme')
    if c is None:
        c = _lua_table(REWARDSCHEME, 'rewardScheme')
        _CACHE['scheme'] = c
    return c


def _map_info(map_id):
    return _maps().get(str(map_id)) or {}


def _default_map_id():
    m = _maps()
    for k in ('tzfb0101',):                    # 她的第一张普通副本（天龙诡寺）
        if k in m:
            return k
    for k, v in m.items():
        if isinstance(v, dict) and v.get('type') == 1:
            return k
    return next(iter(m), '')


def _award_id(mi):
    """只回她 `rewardScheme.lua` 里真有的策略 id —— 查不到会被 RewardManager error() 吞掉。"""
    aid = str(mi.get('awardId') or '')
    if aid and aid in _schemes():
        return aid
    for k, v in _schemes().items():
        if isinstance(v, dict) and v.get('type') == '策略':
            return k
    return ''


def _clean_award_id(mi):
    """「匆匆了事」用 `cleanId`（最基本报酬）；查不到才回正常 awardId。"""
    aid = str(mi.get('cleanId') or '')
    if aid and aid in _schemes():
        return aid
    return _award_id(mi)


def _award_list_from_map(mi):
    """副本表 `rsesources=[["amartial",45],...]` → `{type,id,num}`（id 用 shoplist 的键）。"""
    rev = _shop_by_itemid()
    shop = _shop()
    out = []
    for r in mi.get('rsesources') or []:
        if not isinstance(r, (list, tuple)) or len(r) < 2:
            continue
        iid = str(r[0])
        num = int(r[1] or 1)
        key = rev.get(iid)
        if key and key in shop:
            out.append({'type': RT_ITEM, 'id': key, 'num': num,
                        'name': (shop.get(key) or {}).get('name') or iid})
        else:
            out.append({'type': RT_ATTR, 'id': iid, 'num': num, 'name': iid})
    return out


def _clean_award_list(raw, mi):
    """把上行 `award_list` 擦成完整对象；空就用她副本表里的 rsesources。"""
    out = []
    if isinstance(raw, (list, tuple)):
        for it in raw:
            if not isinstance(it, dict):
                continue
            o = {'type': int(it.get('type') or RT_ITEM),
                 'id': it.get('id'),
                 'num': int(it.get('num') or 1)}
            if o['id'] is None:
                continue
            o['id'] = str(o['id'])
            out.append(o)
    return out or _award_list_from_map(mi)


def _state(ctx):
    st = ctx.load_json(STATE, None)
    if not isinstance(st, dict):
        st = {}
    st.setdefault('current_map', '')           # 正在进行的副本（reenter 用）
    st.setdefault('entered', {})               # map_id → 进入次数
    st.setdefault('consumed', {})              # map_id → 已扣的 {id:num}
    st.setdefault('finished', {})              # map_id → 通关次数
    st.setdefault('awarded', {})               # map_id → 领奖次数
    st.setdefault('award_id', '')              # 上次 finish 回的策略 id
    st.setdefault('award_list', [])
    st.setdefault('currencyVersion', 1)
    # 老档没有这个字段时直接给满：否则所有需要轶闻值的副本仍然进不去。
    if 'anecdote' not in st:
        st['anecdote'] = ANECDOTES_MAX
    # ★ 2026-11-23（链路复核）：旧账里可能已经存过 `anecdoteMax=5`
    #   （早期内联实现/中间版本）。只 `setdefault` 会把这个 5 一路带下去，
    #   标题栏仍是 5/5。上限只升不降，统一抬到当前 ANECDOTES_MAX。
    try:
        _old_max = int(st.get('anecdoteMax') or 0)
    except (TypeError, ValueError):
        _old_max = 0
    st['anecdoteMax'] = max(ANECDOTES_MAX, _old_max)
    # 上限从 5/其他小值迁到 90 时，旧账里的余额通常也被旧上限压到 <=5。
    # 只抬上限不补余额，玩家依旧进不了 15/30/… 的副本；迁到新上限时补满一次。
    if _old_max < ANECDOTES_MAX:
        try:
            _old_val = int(st.get('anecdote') or 0)
        except (TypeError, ValueError):
            _old_val = 0
        st['anecdote'] = max(_old_val, ANECDOTES_MAX)
    if not isinstance(st.get('attempt'), dict):
        st['attempt'] = {}                     # 本次入场是否真扣了轶闻值
    # ★ 2026-11-25（接口审计 challengemap-anecdote）：以前退本/战败净扣、
    #   全服没有任何恢复途径，几次后 strain>0 副本永久进不去。按 05:00
    #   游戏日补满一次（与其它每日玩法同口径）。
    _day = time.strftime('%Y%m%d', time.localtime(time.time() - 5 * 3600))
    if str(st.get('anecdote_day') or '') != _day:
        st['anecdote_day'] = _day
        st['anecdote'] = int(st.get('anecdoteMax') or ANECDOTES_MAX)
    return st


def _anecdote_value(st):
    try:
        return max(0, int(st.get('anecdote') or 0))
    except (TypeError, ValueError):
        return 0


def _strain_of(mi):
    try:
        return max(0, int(mi.get('strain') or 0))
    except (TypeError, ValueError):
        return 0


def _notebook_bypass(mi, consume_map=None):
    """该副本能否用「奇闻札记」跳过轶闻值消耗。

    官方票务是 `ExpendItem` 的“任一满足”组：`{tzn01003,1}` 或 `{challengelv4,1}`。
    只要这次实际扣掉的消耗里包含 `challengelv*`，就视为札记入场，不再扣轶闻值。
    `consume_map` 为空时只按配置表判断（用于入场前预检）。
    """
    expend = mi.get('ExpendItem')
    if not isinstance(expend, (list, tuple)):
        return False
    for group in expend:
        if not isinstance(group, (list, tuple)):
            continue
        for item in group:
            if isinstance(item, dict):
                iid = _s(item.get('id'))
            elif isinstance(item, (list, tuple)) and item:
                iid = _s(item[0])
            else:
                iid = ''
            if iid.startswith('challengelv'):
                if consume_map is None:
                    return True
                for consumed in consume_map:
                    if isinstance(consumed, dict) and _s(consumed.get('id')) == iid:
                        return True
    return False


def _save(ctx, st):
    ctx.save_json(STATE, st)


def handle(ctx):
    ep = ctx.endpoint
    st = _state(ctx)

    # ------------------------------------------------ 轶闻值进度（标题栏读）
    if ep == 'get_user_anecdote':
        an = _anecdote_value(st)
        return ctx.ok({'number': an, 'max_number': int(st.get('anecdoteMax') or ANECDOTES_MAX)},
                      '★ 江湖轶闻进度（%d/%d）' % (an, int(st.get('anecdoteMax') or ANECDOTES_MAX)))

    # ------------------------------------------------ 进入前：等级 / 标记
    if ep == 'challengemap_enter':
        # ★ 2026-12-03：写接口不再用 `_default_map_id()` 兜底。空 map_id 以前会
        #   按 tzfb0101 的 strain=15 扣点并写错 current_map（实测 90→75）。
        #   正常客户端永远带非空 id；缺参直接拒绝。
        map_id = str(ctx.param('map_id') or (ctx.args[0] if ctx.args else ''))
        if not map_id:
            return ctx.fail('缺少 map_id', '★ 进入副本：上行没有 map_id', errcode=1)
        mi = _map_info(map_id)
        if not mi:
            return ctx.fail('找不到这个副本（%s）' % map_id, '★ 进入副本：未知 map_id=%s' % map_id)
        sign = mi.get('sign')
        if not isinstance(sign, (list, tuple)) or len(sign) < 2:
            sign = {}                          # 必须给对象：她读 sign[1]/sign[2]
        # ★ 2026-11-23：轶闻值是入场门槛。`strain>0` 时要求持有足够点数，
        #   但该副本的 ExpendItem 含「奇闻札记」时允许札记入场（不扣点）。
        strain = _strain_of(mi)
        # ★ 2026-12-03：同一张图已经有“本次真正扣过轶闻值”的 attempt 时，
        #   enter 视为 confirm 响应丢失后的重试：不再做余额门槛、不清 attempt、
        #   不重复计入入场次数。否则客户端重连后先调 enter 会把凭据清掉，
        #   再 confirm 会二次扣点（实测 90→75→60）。
        _prev_attempt = st.get('attempt') if isinstance(st.get('attempt'), dict) else {}
        _entered_before = int(st['entered'].get(map_id) or 0)
        _retry_same = (str(st.get('current_map') or '') == map_id
                       and _prev_attempt.get('charged')
                       and _entered_before > 0)
        if not _retry_same:
            if strain and not _notebook_bypass(mi) and _anecdote_value(st) < strain:
                return ctx.fail('轶闻值不足（需要 %d，当前 %d）' % (strain, _anecdote_value(st)),
                                '★ 进入副本：轶闻值不足 %d/%d' % (strain, _anecdote_value(st)))
            st['current_map'] = map_id
            # 新一次入场先清掉上一轮的扣点凭据；只有本次 confirm_consume 真正扣了
            # 轶闻值才会重新写 attempt，避免旧账在“匆匆了事/换图”时被二次返还。
            st['attempt'] = {}
            st['entered'][map_id] = int(st['entered'].get(map_id) or 0) + 1
        _save(ctx, st)
        data = {
            'level': int(mi.get('level') or 1),        # 数字
            'sign': list(sign) if sign else {},        # 对象
            'challengemap': {'map_id': map_id},        # 对象（reenter 走同一套）
            'map_id': map_id,
            'msg': '',
            'anecdote': _anecdote_value(st),            # 供客户端刷新"我的轶闻"
        }
        ctx.log('[挑战地图] 进入前查询 %s《%s》lv=%s（第 %d 次，轶闻 %d/%d）'
                % (map_id, mi.get('name') or '', data['level'], st['entered'][map_id],
                   _anecdote_value(st), ANECDOTES_MAX))
        return ctx.ok(data, '★ 挑战副本进入信息《%s》' % (mi.get('name') or map_id))

    # ------------------------------------------------ 确认扣料
    if ep == 'challengemap_confirm_consume':
        map_id = str(ctx.param('map_id') or (ctx.args[0] if ctx.args else ''))
        if not map_id:
            return ctx.fail('缺少 map_id', '★ 确认扣料：上行没有 map_id', errcode=1)
        mi = _map_info(map_id)
        # 同一张图已经确认过扣料（响应丢失后的重试）：回放现场，不再二次扣点。
        # `challengemap_enter` 对“同图已 charged”的重试会保留 attempt；真正的新进场
        # （current_map 不同/attempt 为空/已 leave/finish）仍会清掉旧凭据。
        _prev_attempt = st.get('attempt') if isinstance(st.get('attempt'), dict) else {}
        if (str(_prev_attempt.get('map_id') or '') == map_id
                and str(st.get('current_map') or '') == map_id):
            return ctx.ok({'map_id': map_id,
                           'attempt': dict(_prev_attempt), 'msg': '',
                           'anecdote': _anecdote_value(st)},
                          '★ 确认扣料重试：%s 已确认（不重复扣点）' % map_id)
        raw = ctx.param('consume_map') or (ctx.body_obj or {}).get('consume_map')
        consume_map = []
        if isinstance(raw, (list, tuple)):
            for it in raw:
                if isinstance(it, dict) and it.get('id') is not None:
                    consume_map.append({'id': str(it.get('id')), 'num': int(it.get('num') or 1)})
        st['consumed'][map_id] = {c['id']: c['num'] for c in consume_map}
        # ★ 2026-11-23：确认扣料时真扣轶闻值。札记入场不扣；扣完低于 0 直接失败，
        #   不写 `current_map`，避免留下一个进不去的进行中副本。
        strain = _strain_of(mi)
        charged = False
        if strain and not _notebook_bypass(mi, consume_map):
            an = _anecdote_value(st)
            if an < strain:
                return ctx.fail('轶闻值不足（需要 %d，当前 %d）' % (strain, an),
                                '★ 确认扣料：轶闻值不足 %d/%d' % (strain, an))
            st['anecdote'] = an - strain
            charged = True
        st['attempt'] = {'map_id': map_id, 'strain': strain, 'charged': charged}
        st['current_map'] = map_id
        _save(ctx, st)
        ctx.log('[挑战地图] 确认扣料 %s → %s（轶闻 %d/%d）'
                % (map_id, consume_map, _anecdote_value(st), ANECDOTES_MAX))
        return ctx.ok({'map_id': map_id, 'consume_map': consume_map, 'msg': '',
                       'anecdote': _anecdote_value(st)},
                      '★ 确认扣除副本消耗（%d 项）' % len(consume_map))

    # ------------------------------------------------ 进场失败回滚
    if ep == 'challengemap_abort_entry':
        # 客户端 `__enterMap` 失败（脏背包/资源异常）时调用：只回滚“本次确认扣过、
        # 但从未真正进入”的 strain；正常战斗失败/主动退出仍走 leave，不退款。
        map_id = str(ctx.param('map_id') or (ctx.args[0] if ctx.args else ''))
        if not map_id:
            map_id = str(st.get('current_map') or '')
        attempt = st.get('attempt') if isinstance(st.get('attempt'), dict) else {}
        refund = 0
        if (map_id and str(attempt.get('map_id') or '') == map_id
                and attempt.get('charged')):
            refund = _strain_of({'strain': attempt.get('strain')})
            if refund:
                mx = int(st.get('anecdoteMax') or ANECDOTES_MAX)
                st['anecdote'] = min(mx, _anecdote_value(st) + refund)
        st['current_map'] = ''
        st['attempt'] = {}
        st['pending_award'] = {}
        _save(ctx, st)
        ctx.log('[挑战地图] 进场失败回滚 %s：返还轶闻 %d（现 %d/%d）'
                % (map_id or '?', refund, _anecdote_value(st),
                   int(st.get('anecdoteMax') or ANECDOTES_MAX)))
        return ctx.ok({'map_id': map_id, 'refund': refund,
                       'anecdote': _anecdote_value(st), 'msg': ''},
                      '★ 挑战副本进场失败回滚（返还轶闻 %d）' % refund)

    # ------------------------------------------------ 通关结算（回奖励策略 id）
    if ep == 'challengemap_finish':
        map_id = str(ctx.param('map_id') or (ctx.args[0] if ctx.args else ''))
        if not map_id:
            return ctx.fail('缺少 map_id', '★ 通关：上行没有 map_id', errcode=1)
        # ★ 2026-12-03：leave 之后不能再 finish；否则“确认扣料→leave(退款)→
        #   finish→award”可以在净消耗为 0 的情况下拿完整奖励。
        if str(st.get('current_map') or '') != map_id:
            return ctx.fail('当前没有进行中的副本',
                            '★ 通关被拒：%s 不在进行中（current_map=%r）'
                            % (map_id, st.get('current_map')), errcode=1)
        finish_type = int(ctx.int_param('finish_type', 1) or 1)
        mi = _map_info(map_id)
        if not mi:
            return ctx.fail('找不到这个副本（%s）' % map_id, '★ 通关：未知 map_id=%s' % map_id)
        done = (int(st['finished'].get(map_id) or 0) > 0
                or int(st['awarded'].get(map_id) or 0) > 0)
        # ★ 2026-11-25（接口审计 challengemap-fastclear）：
        #   「匆匆了事」必须已通关过；没通关的副本不能直接 finish(2) 拿奖。
        if finish_type == 2 and not done:
            return ctx.fail('该副本尚未通关，不能匆匆了事',
                            '★ 快速通关被拒：%s 没有通关记录' % map_id)
        aid = _clean_award_id(mi) if finish_type == 2 else _award_id(mi)
        if finish_type == 1:
            st['finished'][map_id] = int(st['finished'].get(map_id) or 0) + 1
        st['current_map'] = ''
        st['award_id'] = aid
        # 快速通关只给最基本一档；正常通关才给整档 rsesources。
        _alist = _award_list_from_map(mi)
        st['award_list'] = _alist if finish_type == 1 else _alist[:1]
        # 一次 finish 只能对应一次 award；重复 award 由下面的 pending 闸门拒绝。
        st['pending_award'] = {'map_id': map_id, 'finish_type': finish_type,
                               'award_id': aid}
        # ★ 2026-11-23：通关即返还本次**真正扣过**的轶闻值（上限 90）。
        #   「匆匆了事」没有经过 confirm_consume，不能凭空加回点数。
        attempt = st.get('attempt') if isinstance(st.get('attempt'), dict) else {}
        # 只有正常通关（finish_type=1）才返还；“匆匆了事”(2) 是客户端直接
        # finish，不经过 confirm_consume，不能拿旧 attempt 返点。
        if (finish_type == 1
                and str(attempt.get('map_id') or '') == map_id
                and attempt.get('charged')):
            refund = _strain_of({'strain': attempt.get('strain')})
            if refund:
                st['anecdote'] = min(ANECDOTES_MAX, _anecdote_value(st) + refund)
        st['attempt'] = {}
        _save(ctx, st)
        data = {
            'award_id': aid,                            # 字符串，必须能在 rewardScheme 里查到
            'map_id': map_id,
            'finish_type': finish_type,
            'msg': '',
            'currencyVersion': int(st['currencyVersion']),
            'anecdote': _anecdote_value(st),
        }
        ctx.log('[挑战地图] 通关 %s《%s》 finish_type=%s → 策略 %s（第 %d 次，轶闻 %d/%d）'
                % (map_id, mi.get('name') or '', finish_type, aid, st['finished'][map_id],
                   _anecdote_value(st), ANECDOTES_MAX))
        return ctx.ok(data, '★ 挑战副本通关《%s》（奖励策略 %s）' % (mi.get('name') or map_id, aid))

    # ------------------------------------------------ 领奖（回 award_list）
    if ep == 'challengemap_award':
        map_id = str(ctx.param('map_id') or (ctx.args[0] if ctx.args else ''))
        if not map_id:
            return ctx.fail('缺少 map_id', '★ 领奖：上行没有 map_id', errcode=1)
        mi = _map_info(map_id)
        grant_type = int(ctx.int_param('type', 1) or 1)      # 1 直接发放 / 2 背包不足走邮件
        pending = st.get('pending_award') if isinstance(st.get('pending_award'), dict) else {}
        # ★ 2026-11-25（接口审计 challengemap-fastclear/mail）：一次 finish
        #   只允许对应一次 award；重复 award 不再返回整档奖励。
        if str(pending.get('map_id') or '') != map_id:
            return ctx.fail('没有待领取的副本奖励',
                            '★ 领奖被拒：%s 没有 pending_award' % map_id, errcode=1)
        raw = ctx.param('award_list') or (ctx.body_obj or {}).get('award_list')
        award_list = _clean_award_list(raw or st.get('award_list'), mi)
        st['awarded'][map_id] = int(st['awarded'].get(map_id) or 0) + 1
        st['award_list'] = copy.deepcopy(award_list)
        st['pending_award'] = {}
        st['currencyVersion'] = int(st.get('currencyVersion') or 1) + 1
        if grant_type == 2:
            # ★ 2026-11-25：背包满时真实投递邮件；以前只回文案、award_list=[]。
            try:
                import fz_api.mailbox as _mb
                _items = [(str(x.get('id')), int(x.get('num') or 1))
                          for x in award_list if x.get('id') is not None]
                if _items:
                    _mb.add_system_mail(ctx, '挑战副本奖励', '背包已满，奖励已通过江湖邮驿发放。',
                                        _items)
            except Exception as _e:                 # noqa: BLE001
                ctx.log('[挑战地图] 背包满发邮件失败：%s' % _e)
                return ctx.fail('邮件发送失败，请先整理背包',
                                '★ 领奖：邮件投递失败 %s' % _e, errcode=1)
        _save(ctx, st)
        data = {
            'award_list': award_list if grant_type == 1 else [],
            'msg': '' if grant_type == 1 else '背包已满，奖励已通过江湖邮驿发放。',
            'map_id': map_id,
            'isEmail': 1 if grant_type == 2 else 0,
            'currencyVersion': int(st['currencyVersion']),
        }
        ctx.log('[挑战地图] 领奖 %s《%s》 type=%s → %d 项'
                % (map_id, mi.get('name') or '', grant_type, len(data['award_list'])))
        return ctx.ok(data, '★ 领取挑战副本奖励《%s》（%d 项）'
                      % (mi.get('name') or map_id, len(data['award_list'])))

    # ------------------------------------------------ 能否"匆匆了事"
    if ep == 'challengemap_is_customs':
        map_id = str(ctx.param('map_id') or (ctx.args[0] if ctx.args else '') or _default_map_id())
        mi = _map_info(map_id)
        done = int(st['finished'].get(map_id) or 0) > 0 or int(st['awarded'].get(map_id) or 0) > 0
        ctx.log('[挑战地图] 快速通关资格 %s → %s' % (map_id, done))
        # ★ 2026-11-25（接口审计 challengemap-fastclear）：客户端只看 errcode；
        #   资格放在 data.is_customs 里客户端根本不读 ⇒ 以前任何副本都能快速通关。
        if not done:
            return ctx.fail('该副本尚未通关，不能匆匆了事',
                            '★ 快速通关资格：%s 没有通关记录' % map_id, errcode=1)
        return ctx.ok({'is_customs': 1, 'map_id': map_id,
                       'strain': int(mi.get('strain') or 0), 'msg': ''},
                      '★ 挑战副本快速通关资格（可）')

    # ------------------------------------------------ 重进未完成副本
    if ep == 'reenter_challengemap':
        map_id = str(st.get('current_map') or '')
        if not map_id or not _map_info(map_id):
            return ctx.fail('当前没有未完成的挑战副本', '★ 重进副本：没有进行中的副本')
        mi = _map_info(map_id)
        data = {
            'challengemap': {'map_id': map_id, 'level': int(mi.get('level') or 1),
                             'name': mi.get('name') or ''},
        }
        ctx.log('[挑战地图] 重进未完成副本 %s《%s》' % (map_id, mi.get('name') or ''))
        return ctx.ok(data, '★ 重进挑战副本《%s》' % (mi.get('name') or map_id))

    return None
