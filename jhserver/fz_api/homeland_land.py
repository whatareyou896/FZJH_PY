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
"""家园「地理」模块 —— 车夫传送 / 地皮买卖竞价回收 / 搬家 / 求购。

契约出处（都在她 `C:\\apkwork\\fangzhi_lua_dec\\assets\\src` 里逐个读过）：

  * `app/extends/Http/HttpManager.lua`（URL 与上行参数）
      getLandStoreList(fbId,npcId)      → get_land_store_list   POST {fbId,npcId}
      biddingLand(dpId,npcId,price)     → bidding_land          POST {dpId,npcId,price}
      getbiddingLand(dpId)              → get_bidding_land      POST {dpId}
      querybiddingInfo()                → query_bidding_info    GET
      moveHomeland(dpId,mid)            → move_home_land        POST {dpId,mid}
      getBiddingReturnPoint(dpId)       → get_bidding_return_point POST {dpId}
      getManagePayment(dpId)            → get_manage_payment/DPID GET
      recycleLand(dpId)                 → recycle_land          POST {dpId}
      getLocationMax(mapIndex)          → get_location_max/MAPINDEX GET
      getLocationMap(loc_mark)          → get_location_map      POST {loc_mark}
      getShenShiReward(type,objId,mid,up_data) → get_shenshi_reward
      getGuaikeReward(isMenKe,menKeId,mid,guaikeLv) → get_guaike_reward
      checkDreamRoleDataIsOverdue(userData) → settle_overdue_dream

  * 读哪些字段（**类型已逐个核对**，给错就被应答回调里的 xpcall 吞掉 ⇒ 客户端整体卡死）：
      get_land_store_list  : list(表) / hasLand(字符串 "Y"/"N") / point(数字)
                             list 每项：dpId(字符串) high_price(数字) state(数字)
                             high_name(字符串) surplusTime(数字，仅 state>=2 时被 `- GetTime()`)
      query_bidding_info   : list(表) / point(数字)
                             list 每项：**pairs 遍历**，故必须是数组；dpId(字符串)
                             bid_state(数字 1竞价中/2竞价成功/3竞价失败) high_price(数字)
                             high_name(字符串) return_point(数字) dsc(字符串)
                             surplusTime(数字)
      bidding_land         : surplusTime(数字) remove_point(数字)；errcode==2 时还要
                             high_price(数字) high_name(字符串)
      get_bidding_land     : 回调只判 errcode，data 不读
      get_bidding_return_point : return_point(数字，会与 _currPoint 相加)
      get_manage_payment   : day(数字) total_pay(数字)（`DiQiModel:checkManagementCost`）
      get_location_max     : max(表，**必须 4 项** `#data.max == 4`；
                             CheFuQianWangLayer 按 {城市区域,城市方向,村庄,村内区域} 取上限)
      get_location_map     : list(表)（`UserMap:goVillageMap` 直接 `pairs` 遍历）
      get_guaike_reward    : yinpiao/yueli/weiwang(数字) activityItems(表，元素 {itemId,num})
                             defaultZhongCheng(数字) level_up(布尔) trait(表)
      get_shenshi_reward   : type==1 → pay_base{unit,val}；type==2 → pay_time(数字，时间戳)；
                             其它 → mobanSkill(表)
      settle_overdue_dream : errcode==0 时读 eventsInfo(表) 与 reward(表)（RewardManager2）
      move_home_land / recycle_land : 回调只判 errcode

  * 资源表（内容全取她自己的表，不另造）：
      `res/script/others/familylist.lua`
          ["房屋地皮"]  1088 块地 —— dpId / name / place / startprice / cost /
                        color / dsc / roomdsc / dirMark / fbId / dpRoomId 都是现成的。
                        `DiQiModel:initDpList` 就是按 `dpId` 索引这张表；
                        `DiQiModel:getDpInfoById(dpId)` 用 dpId 回查（缺了会 assert）。
          ["房契模板"]  152 种房型，`fqId` 与 `房屋地皮` 的 `dpId` 同号。
          ["大门信息"]  doorid/doorname/doordcost —— 大门模板（本模块只读不动）。
      `res/script/map/map.lua` + `res/script/map/mapRoom/fb206..fb209.lua`
          小村庄 4 张（扬州/苏州/襄阳/长安），每村 14 个带 `flag1` 的空地房间
          —— `get_location_max` / `get_location_map` 的上限从这儿数出来。
      `app/models/map/UserMapRelation.lua`（**她客户端的常量表**，直接照抄）：
          villageMapId[index] → 村副本；城市段 = 4 段（1-4 / 5-8 / 9-12 / 13-16）
          村庄索引 26 个、村内区域 20 个、`CheFuQianWangLayer:setTotalList(startIndex, limit)`
          要求 `#limit == 4`。
      `app/models/npc/CheFuModel.lua`  车夫按钮（询址 / 回家 / 递函 / 回城）
      `app/views/layer/HomelandLayer/CheFuQianWangLayer.lua` 三选一目的地
      `app/views/layer/HomelandLayer/PurchaseLayer/{BuyLandLayer,BiddingLayer,BiddingQueryLayer}.lua`
      `app/views/layer/HomelandLayer/AskToBuyLayer.lua`  求购（走 `push_affair`，
          由 `homeland_furniture` 模块落盘，本模块不抢那个接口名）

  * 状态（**真写盘**）：
      `work/homeland_land_state.json` —— 本模块自己的账本：
          bids{uid|dpId:{price,high_name,deadline,return_point,bid_state,claimed}}
          on_land{dpId,location,moved_at,mid} / owned / events(流水)
      **银票不另造第二份钱**：一律读写 `work/homeland_state.json.currency.yinpiao`
      （`fz_boot_server.py:405` / `homeland_life.py` / `items_currency.py` /
      `misc_systems.py` 都读它，是这个工程唯一一份钱袋子）。
      另**只增量**写 `work/homeland_state.json` 的 `dpId` / `location` 两个键
      （`DiQiModel:moveHomeland` 成功后 `FangQiModel:updateInfo({location=...,dpId=...})`），
      **不碰** fqId / name / employees / furniture / affairs / rooms。

  * 避开：`buy_homeland` / `get_house_info` / `get_land_info` / `get_common_fuben` /
    `get_user_map` / `get_homeland_cost` / `push_affair` 已经有人做了，本模块**不声明**它们。
"""
import json
import os
import re
import time

NAME = 'homeland_land'
TITLE = '家园·车夫/地皮/搬迁/求购'
ENDPOINTS = [
    # —— 地皮买卖 / 竞价 / 回收 ——
    'get_land_store_list', 'bidding_land', 'get_bidding_land', 'query_bidding_info',
    'get_bidding_return_point', 'recycle_land', 'get_manage_payment',
    # ★ 2026-12-06：房契面板「每日固定开支」；官方 `HomelandController::getHomelandCost()`。
    'get_homeland_cost',
    # —— 搬家 / 地皮落位 ——
    'move_home_land', 'get_land_info_by_dp',
    # —— 车夫（询址 / 传送） ——
    'get_location_max', 'get_location_map',
    # —— 家园房客 / 身世 / 梦境 ——
    # ★ 2026-11-25（接口审计 GUAike）：`get_guaike_reward` 的正确实现
    #   在 homeland_person（会按 isMenKe 推进忠诚度）；本模块以前也声明它，
    #   按模块名字母序先命中，恒回 defaultZhongCheng=0 且不发银票。
    #   这里移除声明，让 homeland_person 接管。
    'get_shenshi_reward', 'settle_overdue_dream',
]

STATE = 'homeland_land_state.json'          # 本模块账本
HOME_STATE = 'homeland_state.json'          # 老板已有账本（只增量写 dpId/location）

# 地皮城 → 她自己的 fbId（`房屋地皮.fbId`）。`get_land_store_list` 的上行 fbId 是
# 「住宅区」副本（fb301/302/303/304，见 HomelandModule 的 commonMapList）。
COMMON_MAP_LIST = {'fb301': 'fb10', 'fb302': 'fb15', 'fb303': 'fb20', 'fb304': 'fb25'}
FB_IDS = ('fb10', 'fb15', 'fb20', 'fb25')

# 她 `UserMapRelation.lua` 的常量（照抄，别改）
VILLAGE_MAP_ID = {
    1: 'fb206', 5: 'fb206', 9: 'fb206', 13: 'fb206', 17: 'fb206', 22: 'fb206', 25: 'fb206',
    2: 'fb207', 6: 'fb207', 10: 'fb207', 14: 'fb207', 18: 'fb207', 21: 'fb207', 26: 'fb207',
    3: 'fb208', 7: 'fb208', 11: 'fb208', 15: 'fb208', 19: 'fb208', 23: 'fb208',
    4: 'fb209', 8: 'fb209', 12: 'fb209', 16: 'fb209', 20: 'fb209', 24: 'fb209',
}
# `HomelandModule.lua:100 "询址"` 里的 mapIndex / startIndex 映射
CITY_INDEX = {'fb10': 1, 'fb15': 2, 'fb20': 3, 'fb25': 4}
CITY_START = {'fb10': 1, 'fb15': 5, 'fb20': 9, 'fb25': 13}
# 村庄名（`UserMapRelation.villageRelation` 的全量 26 条）
VILLAGE_NAME = {
    1: '白头村', 2: '莲花村', 3: '日暮村', 4: '金刀村', 5: '飞来村', 6: '三水村',
    7: '海棠村', 8: '石湖村', 9: '白云村', 10: '芦苇村', 11: '东林村', 12: '泗水村',
    13: '清水村', 14: '渔歌村', 15: '大兴村', 16: '青山村', 17: '十里村', 18: '瑶歌村',
    19: '玉带村', 20: '杏花村', 21: '云梦村', 22: '云来村', 23: '长乐村', 24: '丰乐村',
    25: '龙泉村', 26: '莫愁村',
}
# 村内区域（`villageAreaRelation`，**只有 20 条** ⇒ 上限必须 ≤ 20，否则她拼 nil 崩）
VILLAGE_AREA = {
    1: '村头', 2: '村尾', 3: '东村头', 4: '西村头', 5: '南村头', 6: '北村头',
    7: '东村尾', 8: '西村尾', 9: '南村尾', 10: '北村尾', 11: '东村', 12: '西村',
    13: '南村', 14: '北村', 15: '东村口', 16: '西村口', 17: '南村口', 18: '北村口',
    19: '东南村口', 20: '东北村口',
}
CITY = {'fb10': '扬州', 'fb15': '苏州', 'fb20': '襄阳', 'fb25': '长安'}

#: 竞价窗口。★ 2026-10-21（审计）：原来 7 天 —— 单机没有别的竞拍者，
#: 玩家必须干等 7 天才开奖、才出现「领取地契」。改成 60 秒（仍能看到倒计时）。
BID_WINDOW = 60
#: ★★ 2026-10-24：开奖后的**领契/退票窗口**。以前开奖代码又复用 BID_WINDOW=60 秒
#: ⇒ 客户端 `BiddingQueryLayer` 显示"领取剩余时间：0小时1分钟"随即归零，看着像坏了。
#: 对齐地契物品自身的 3 天寿命（`DiQiModel:getDiQi` 的 `timeend = 3600*24*3`）。
CLAIM_WINDOW = 86400 * 3
#: ★ 欠租多少天官府收回地契（官方：15 天，见 `Affair.lua:344` 与 affair_id=10 的文案）
TAX_RECLAIM_DAYS = 15
#: ★★ 2026-10-25（老板拍板）：**欠税收地默认关闭** —— 地税只做**展示**（欠多少天/
#:    多少钱照常算、照常显示，缴纳也不真扣钱），但**绝不收地**。
#:    老板原话："万一用户长时间不上线仆人和地契直接过期怎么办"。
#:    `_settle_tax`/`settle_tax_now` 都看这个开关；要恢复官方惩罚改 True 即可。
TAX_RECLAIM_ENABLED = False
STORE_LIMIT = 12                            # `get_land_store_list` 一次给几块地（够铺满面板）
COLOR_RE = re.compile(r'(HIY|NOR|HIW|HIG|HIR|HIB|CYN|YEL|PNK|WHT|RED|GRN|BLU|MAG)')
DP_ROOM_PREFIX = ('fb301', 'fb302', 'fb303', 'fb304')


# ---------------------------------------------------------------------------
# 她自己的表
# ---------------------------------------------------------------------------


def _dp_table(ctx):
    """`familylist.lua["房屋地皮"]` —— 1088 块地（dpId 为键）。"""
    cache = getattr(_dp_table, '_cache', None)
    if cache:
        return cache
    dp = {}
    try:
        import fz_homeland_map
        dp = fz_homeland_map._tables().get('dp') or {}       # 服务端已经在用，直接借它的缓存
    except Exception:                                        # noqa: BLE001
        dp = {}
    if not dp:
        try:
            import fz_luatable
            fam = fz_luatable.load_lua_table(
                _fz_res('others', 'familylist.lua'))
            dp = fam.get('房屋地皮') or {}
        except Exception:                                    # noqa: BLE001
            dp = {}
    by_id = {v['dpId']: v for v in dp.values() if v.get('dpId')}
    _dp_table._cache = by_id
    return by_id


def _fq_table(ctx):
    """`familylist.lua["房契模板"]` —— 152 种房型（fqId 为键）。"""
    cache = getattr(_fq_table, '_cache', None)
    if cache:
        return cache
    out = {}
    try:
        import fz_homeland_map
        out = fz_homeland_map._tables().get('fq') or {}
    except Exception:                                        # noqa: BLE001
        out = {}
    if not out:
        try:
            import fz_luatable
            fam = fz_luatable.load_lua_table(
                _fz_res('others', 'familylist.lua'))
            out = fam.get('房契模板') or {}
        except Exception:                                    # noqa: BLE001
            out = {}
    _fq_table._cache = out
    return out


def _village_rooms(map_id):
    """某个村副本里带 `flag1` 的空地房间（`mapRoom/fb206..fb209.lua`）。"""
    cache = getattr(_village_rooms, '_cache', None)
    if cache is None:
        cache = {}
        _village_rooms._cache = cache
    if map_id in cache:
        return cache[map_id]
    rows = []
    try:
        import fz_luatable
        p = os.path.join(_fz_res('map', 'mapRoom'),
                         map_id + '.lua')
        if os.path.exists(p):
            for rid, r in fz_luatable.load_lua_table(p).items():
                if isinstance(r, dict) and r.get('flag1') is not None:
                    rows.append({'roomId': rid, 'loc_sort': r.get('flag1'),
                                 'name': r.get('name') or '空地',
                                 'fbname': r.get('fbname') or '',
                                 'dpRoomId': r.get('dpRoomId') or '',
                                 'dsc': r.get('dsc') or ''})
            rows.sort(key=lambda x: x['loc_sort'])
    except Exception:                                        # noqa: BLE001
        rows = []
    cache[map_id] = rows
    return rows


def _city_of(fb_id):
    """fb301/302/303/304 → fb10/15/20/25；已经是 fb10/15/20/25 就原样。"""
    s = str(fb_id or '')
    if s in COMMON_MAP_LIST:
        return COMMON_MAP_LIST[s]
    if s in FB_IDS:
        return s
    m = re.search(r'fb(\d+)', s)
    if m:
        # 城市副本号：10/15/20/25 → 就近取城
        for fb in FB_IDS:
            if re.search(r'fb0*%s$' % fb[2:], s) or fb[2:] in m.group(1):
                return fb
    return 'fb10'


def _arg(ctx, i, name=None, default=''):
    """安全取 `ctx.args[i]`（**空列表 `if ctx.args` 也是真** ⇒ 必须判长度）。"""
    if len(ctx.args) > i and ctx.args[i] not in (None, ''):
        return ctx.args[i]
    if name:
        v = ctx.param(name)
        if v not in (None, ''):
            return v
    return default


def _fail_with(ctx, data, errmsg, note, errcode=1):
    """errcode!=0 但**回调体仍要读 data** 的场合（`BiddingLayer` 的 errcode==2 分支）。

    `ctx.fail()` 只回 errcode+errmsg，她的 `setPrice(2, data.high_price)` 会拿到 nil
    ⇒ `attempt to compare/concatenate nil` 被 xpcall 吞掉。这里手拼一份带 data 的错误应答。
    """
    import time
    payload = {'errcode': errcode, 'errmsg': errmsg, 'data': data, 'rand_t': time.time()}
    if 'dataVer' not in payload['data']:
        payload['data'] = dict(payload['data'])
        payload['data']['dataVer'] = ctx.deps['next_dataver']()
    return ctx.enc(payload), note


def _strip_color(s):
    return COLOR_RE.sub('', str(s or ''))


# ---------------------------------------------------------------------------
# 账本
# ---------------------------------------------------------------------------
def _load(ctx):
    st = ctx.load_json(STATE, None)
    if not isinstance(st, dict):
        st = {}
    st.setdefault('bids', {})               # {uid|dpId: {...}}
    st.setdefault('owned', [])              # 买过但没搬入的地皮
    st.setdefault('on_land', {})            # 已经搬入的地皮
    st.setdefault('events', [])             # 竞价流水（日志用）
    return st


def _save(ctx, st):
    ctx.save_json(STATE, st)
    return st


def _bkey(ctx, dp_id):
    # ★ 统一角色账：权威 userid（原实现读请求头/正文 userid ⇒ 落成 '248475' 或 'me'）
    import fz_api.role_data as _rd
    return '%s|%s' % (_rd.uid(ctx), dp_id)


def _points(ctx, st):
    """银票 —— **只认 `homeland_state.json.currency.yinpiao`**。

    ★ 那是全工程唯一一份钱袋子（`fz_boot_server.py:405` / `homeland_life.py` /
      `items_currency.py` / `misc_systems.py` 都读它）⇒ 本模块**不另造第二份钱**，
      只在竞价时真扣、退票时真加。老账本里若留着 `point`，第一次读就并过去。
    """
    # ★★ 2026-10-21（货币统一）：银票**只认统一钱包**。
    #   删掉了三层回退（旧 `homeland_state.currency` → 本模块 `st['point']`）——
    #   三层回退就是"服务器读取不同版本数据"的典型形态。
    import fz_api.wallet as _W
    st.pop('point', None)                       # 旧本地副本不再认
    return int(_W.get(ctx, 'yinpiao', 0))


def _set_points(ctx, st, value):
    """设银票 —— 唯一账本 `fz_api.wallet`（无回退）。"""
    st.pop('point', None)                       # 不再留本地副本，免得两边对不上
    import fz_api.wallet as _W
    _W.set_(ctx, 'yinpiao', max(0, int(value)))


def _home_affairs(ctx, mid):
    """读 `homeland_home_state.json` 里某个家的事务（只读，不抢写）。"""
    try:
        p = ctx.data_file('homeland_home_state.json')
        if mid and os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                hs = json.load(f) or {}
            return (((hs.get('homes') or {}).get(str(mid)) or {}).get('affairs') or [])
    except Exception:                          # noqa: BLE001
        pass
    return []


def _tax_days(ctx, st, now):
    """玩家当前住所**连续未缴地税的天数**（与 `get_manage_payment` 同一个口径）。

    口径优先级：地税事务的 `affair_val.pay_time`（`process_affair` 缴税时推到现在）
    → 退回 `on_land.moved_at`。两处都没有就是 0。
    """
    on = st.get('on_land') or {}
    if not on.get('dpId'):
        return 0, ''
    try:
        _hm = (ctx.deps or {}).get('home_mid')
        mid = str(_hm()) if callable(_hm) else str(ctx.param('mid') or '')
    except Exception:                          # noqa: BLE001
        mid = ''
    for aff in _home_affairs(ctx, mid):
        if not isinstance(aff, dict) or int(aff.get('affair_id') or 0) != 2:
            continue
        pt = int((aff.get('affair_val') or {}).get('pay_time') or 0)
        if pt:
            return max(0, (now - pt) // 86400), str(on.get('dpId'))
        break
    return max(0, (now - int(on.get('moved_at') or now)) // 86400), str(on.get('dpId'))


def _village_of(dp):
    """地皮所在城 → 官府把人安置的村子（全部取自她自己的常量表）。"""
    city = _city_of((dp or {}).get('fbId'))
    idx = CITY_START.get(city, 1)
    return '%s%s' % (CITY.get(city, ''), VILLAGE_NAME.get(idx, '白头村'))


def _settle_tax(ctx, st, now):
    """★ 欠租满 `TAX_RECLAIM_DAYS` 天 → 官府收回地契、家园退回村庄。

    ★★ 2026-10-25（老板拍板）：**默认关闭**（`TAX_RECLAIM_ENABLED=False`）——
      地税只展示不扣钱，也**永不收地**：玩家多久不上线都不会丢地/丢仆人。
      函数体保留（历史与文案都在），开关打开即恢复官方惩罚。

    官方规则（她客户端两处文案原话）：
      * `Affair.lua:344`「若是连续15日未缴地税，这土地只怕要被收回了」
      * `Affair.lua:541-551`（affair_id=10「土地回收」）
        「由于您已15天未缴纳地税，您的土地X已被官府收回了，我们搬至了Y」

    老实现只把欠费天数发给客户端显示，**从不真的收地** —— 玩家可以欠一辈子。
    """
    on = st.get('on_land') or {}
    dp_id = str(on.get('dpId') or '')
    if not TAX_RECLAIM_ENABLED:
        return False
    if not dp_id:
        return False
    days, _ = _tax_days(ctx, st, now)
    if days < TAX_RECLAIM_DAYS:
        return False
    dp = _dp_table(ctx).get(dp_id) or {}
    village = _village_of(dp)
    # ① 地契作废：不再"住在这块地上"
    st['on_land'] = {}
    st['owned'] = [d for d in (st.get('owned') or []) if d != dp_id]
    home = ctx.load_json(HOME_STATE, {}) or {}
    home['dpId'] = ''
    home['location'] = village
    ctx.save_json(HOME_STATE, home)
    # ② 背包里的地契（她 `DiQiModel:getDiQi` 本地发的 `dq_<dpId>`）—— 能删就删
    try:
        import fz_api.items_currency as _ic
        _ic.add_count(ctx, 'dq_%s' % dp_id, -999)
    except Exception:                          # noqa: BLE001
        pass
    # ③ 缴税事务归零（免得面板继续催"欠 N 天"）
    try:
        _hm = (ctx.deps or {}).get('home_mid')
        mid = str(_hm()) if callable(_hm) else ''
        p = ctx.data_file('homeland_home_state.json')
        if mid and os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                hs = json.load(f) or {}
            for aff in (((hs.get('homes') or {}).get(mid) or {}).get('affairs') or []):
                if isinstance(aff, dict) and int(aff.get('affair_id') or 0) == 2:
                    av = aff.get('affair_val') or {}
                    av['pay_time'] = int(now)
                    aff['affair_val'] = av
                    break
            # ★ 原子写（原来直接 open('w') 写**活存档**：回收时机恰逢欠税 15 天，
            #   面板/事务正在同时读写，半截 JSON 会让整个家园读不出来）
            import fz_api.role_data as _rd
            _rd.write_json_atomic(p, hs)
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('地皮回收：重置缴税事务失败：%s' % e)
        except Exception:                      # noqa: BLE001
            pass
    # ④ 推一条「土地回收」事务给她（affair_id=10）
    try:
        import fz_api.homeland_furniture as _hf
        _hm = (ctx.deps or {}).get('home_mid')
        mid = str(_hm()) if callable(_hm) else ''
        _hf.push_system_affair(ctx, mid, 10, {
            'dpId': dp_id, 'name': str(dp.get('name') or ''),
            'location': village,
        }, dp_id)
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('地皮回收：推事务失败：%s' % e)
        except Exception:                      # noqa: BLE001
            pass
    _save(ctx, st)
    ctx.log('★ 地皮回收：%s 欠地税 %d 天（≥%d），官府收回，家园退回 %s'
            % (dp_id, days, TAX_RECLAIM_DAYS, village))
    return True


def settle_tax_now(ctx):
    """给**别的模块**调用的入口：立刻跑一次「欠租 15 天收回地契」检查。

    返回是否**真的**收回了（没到 15 天 / 没有地 → False）。
    用途：`homeland_furniture` 的缴税事务在扣钱之前先问一句 ——
    已经欠满 15 天就别再收钱了（土地马上/已经被官府收走）。
    """
    try:
        st = _load(ctx)
        return bool(_settle_tax(ctx, st, int(time.time())))
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('地皮回收检查失败：%s' % e)
        except Exception:                      # noqa: BLE001
            pass
        return False


def _set_on_land(ctx, st, dp_id, location, mid):
    st['on_land'] = {'dpId': dp_id, 'location': location,
                     'moved_at': int(time.time()), 'mid': mid}
    st['owned'] = [d for d in st.get('owned') or [] if d != dp_id]
    # `DiQiModel:moveHomeland` → `FangQiModel:updateInfo({location=..., dpId=...})`
    home = ctx.load_json(HOME_STATE, {}) or {}
    home['dpId'] = dp_id
    home['location'] = location
    ctx.save_json(HOME_STATE, home)
    return st


def _settle_bids(ctx, st):
    """竞价自动开奖 —— 到点的竞价出结果（**同一块地价高者得**，其余退票）。

    ★★ 2026-10-21（审计）：老实现逐条看「我自己是不是最高」——
      `top == uid` 恒成立（因为 `bids` 的键就是 `uid|dpId`，一条记录里
      `top_uid` 和 `uid` 永远是同一个人）⇒ **"被别人超过"那半边是死代码**，
      多人竞同一块地时谁都不会被判负。现在按 `dpId` 分组比较，
      组内 `high_price` 最大者得标、其余转 `bid_state=3` 并把各自的钱挂上退票。
    """
    now = int(time.time())
    due = []
    for key, b in (st.get('bids') or {}).items():
        if not isinstance(b, dict) or b.get('claimed'):
            continue
        if int(b.get('bid_state') or 0) != 1:
            continue
        if int(b.get('deadline') or 0) > now:
            continue
        due.append((key, b))
    if not due:
        return st
    groups = {}
    for key, b in due:
        groups.setdefault(str(b.get('dpId') or ''), []).append((key, b))
    for dp_id, items in groups.items():
        # 赢家 = 价最高；平局按最早 deadline、再按 uid 稳定（避免每次开奖结果不同）
        items.sort(key=lambda kv: (-int(kv[1].get('high_price') or 0),
                                   int(kv[1].get('deadline') or 0),
                                   str(kv[1].get('uid') or '')))
        _wk, win = items[0]
        win['bid_state'] = 2                      # 得标 → 可领地契
        win['dsc'] = '您已竞拍该土地成功，可领取对应地契。'
        win['surplusTime'] = now + CLAIM_WINDOW
        ctx.log('地皮竞价开奖：%s 由 %s 以 %s 银票竞得（可领地契）'
                % (dp_id, win.get('high_name'), win.get('high_price')))
        for _lk, b in items[1:]:
            b['bid_state'] = 3                    # 落败 → 退银票
            b['return_point'] = int(b.get('price') or 0)
            b['dsc'] = '已有人出价比您更高，现将您竞价花费的 %s 银票返还。' % b['return_point']
            b['surplusTime'] = now + CLAIM_WINDOW
            ctx.log('地皮竞价开奖：%s 被 %s 以 %s 银票超过（可退 %s）'
                    % (dp_id, win.get('high_name'), win.get('high_price'), b['return_point']))
    _save(ctx, st)
    return st


# ---------------------------------------------------------------------------
# 单条应答体（字段名/类型严格照她回调体给）
# ---------------------------------------------------------------------------
def _row_store(dp, st, ctx, now):
    """`BuyLandLayer:bingRow` 要的一条（其余字段由她 `Helper:tableCover(v, dpInfo)` 补）。"""
    dp_id = dp.get('dpId')
    b = (st.get('bids') or {}).get(_bkey(ctx, dp_id)) or {}
    price = int(dp.get('startprice') or 0)
    state = 1                                   # 1 上架  2 竞拍中  3 竞拍截止
    high_name = ''
    row = {
        'dpId': str(dp_id),
        'high_price': price,
        'state': state,
        'high_name': high_name,
        'cost': int(dp.get('cost') or 0),
        'place': str(dp.get('place') or ''),
        'name': str(dp.get('name') or ''),
        'color': str(dp.get('color') or 'HIW'),
    }
    if b.get('bid_state') in (1, 2):
        # ★ 2 = **已经得标、还没领地契**：也要显示成"竞拍中/最高价是你"，
        #   否则售地表会把已赢的地块重新画成"上架"，玩家以为自己没赢。
        row['high_price'] = int(b.get('high_price') or price)
        row['state'] = 2
        row['high_name'] = str(b.get('high_name') or '')
        row['surplusTime'] = int(b.get('deadline') or (now + BID_WINDOW))
    elif b.get('bid_state') == 3:
        row['high_price'] = int(b.get('high_price') or price)
        row['state'] = 3
        row['high_name'] = str(b.get('high_name') or '')
        row['surplusTime'] = int(b.get('surplusTime') or (now + BID_WINDOW))
    return row


def _row_query(dp, b, now):
    """`BiddingQueryLayer:initRightList` 要的一条（`pairs` 遍历 ⇒ 外层必须是数组）。"""
    row = {
        'dpId': str(dp.get('dpId') or b.get('dpId') or ''),
        'bid_state': int(b.get('bid_state') or 1),
        'high_price': int(b.get('high_price') or 0),
        'high_name': str(b.get('high_name') or ''),
        'return_point': int(b.get('return_point') or 0),
        'dsc': str(b.get('dsc') or ''),
        'surplusTime': int(b.get('surplusTime') or (now + BID_WINDOW)),
    }
    return row


# ---------------------------------------------------------------------------
def _homeland_cost(ctx, st, now, dp_tbl):
    """官方 `getHomelandCost(mid)`：仆役薪资 + 地税欠费。

    返回 `{servants_pay:{yinpiao,yuanbao}, land_pay:{daily,total}}`。
    - 仆役：读 `homeland_person_state.json` 的 employees，跳过管家，按 `price_unit` 汇总；
    - 地税：当前已搬入地皮（`on_land.dpId`）的 `cost` × 入住天数。
    """
    mid = str(_arg(ctx, 0, 'mid'))
    servants = {'yinpiao': 0, 'yuanbao': 0}
    p = ctx.data_file('homeland_person_state.json')
    if os.path.exists(p):
        try:
            with open(p, encoding='utf-8') as f:
                ps = json.load(f) or {}
            for e in (ps.get('employees') or []):
                if not isinstance(e, dict):
                    continue
                em = str(e.get('mid') or '')
                if mid not in ('', '0') and em not in ('', '0', mid):
                    continue
                if str(e.get('jobType') or e.get('job') or '') == 'guanjia001':
                    continue
                base = e.get('pay_base') if isinstance(e.get('pay_base'), dict) else {}
                unit = str(e.get('price_unit') or base.get('unit') or 'yinpiao')
                if unit not in servants:
                    unit = 'yinpiao'
                try:
                    val = int(e.get('price') if e.get('price') is not None
                              else base.get('val') or 0)
                except (TypeError, ValueError):
                    val = 0
                servants[unit] += max(0, val)
        except Exception as e:                     # noqa: BLE001
            ctx.log('房契开支：读仆役账失败（按 0 算）：%s' % e)

    daily = 0
    total = 0
    on = st.get('on_land') or {}
    dp_id = str(on.get('dpId') or '')
    if dp_id:
        dp = dp_tbl.get(dp_id) or {}
        try:
            daily = int(dp.get('cost') or 0)
        except (TypeError, ValueError):
            daily = 0
        try:
            moved = int(on.get('moved_at') or now)
        except (TypeError, ValueError):
            moved = now
        total = daily * max(0, (now - moved) // 86400)
    return {'servants_pay': servants, 'land_pay': {'daily': daily, 'total': total}}


def handle(ctx):
    ep = ctx.endpoint
    st = _load(ctx)
    now = int(time.time())
    _settle_bids(ctx, st)
    _settle_tax(ctx, st, now)               # ★ 欠租满 15 天 → 官府收回地契
    dp_tbl = _dp_table(ctx)

    # ---------------------------------------------------------------- 售地表
    if ep == 'get_land_store_list':
        # `HomelandModule.lua:411 ["购地"]` → `BuyLandLayer:showLayer(map.id, currRole.id)`
        fb = _city_of(_arg(ctx, 0, 'fbId') or ctx.param('mapId') or 'fb301')
        npc = str(ctx.param('npcId') or '')
        # 优先按她表里同城的 `房屋地皮`（fbId 一致）；不够就按 place 前缀补
        rows = [v for v in dp_tbl.values() if v.get('fbId') == fb]
        if not rows:
            city = CITY.get(fb, '')
            rows = [v for v in dp_tbl.values() if city and str(v.get('place') or '').startswith(city)]
        if not rows:                                   # 再兜底：任何一块都别回空表
            rows = list(dp_tbl.values())
        # ★★ 2026-10-21（审计）：去掉「城中心优先 + 硬截 12 块」。
        #   以前每城只卖同样的 12 块 50000 银票的城中心地，另外 260 块
        #   （24000-36000 银票）玩家永远看不到也买不到。
        #   现在按**价格升序**铺全城（便宜的在前），dpId 稳定排序保证顺序不变。
        rows.sort(key=lambda v: (int(v.get('startprice') or 0), str(v.get('dpId') or '')))
        lst = [_row_store(v, st, ctx, now) for v in rows]
        has_land = 'Y' if (st.get('on_land') or {}).get('dpId') else 'N'
        point = _points(ctx, st)
        ctx.log('售地表 %s（npc=%s）：%d 块，银票 %d，hasLand=%s'
                % (fb, npc or '-', len(lst), point, has_land))
        return ctx.ok({'list': lst, 'hasLand': has_land, 'point': point},
                      '★ 售地表（%s，%d 块，取自 familylist["房屋地皮"]）' % (fb, len(lst)))

    # ---------------------------------------------------------------- 竞价
    if ep == 'bidding_land':
        # `BiddingLayer:86` → biddingLand(dpId, npcId, _land.high_price + {100,500,1000})
        dp_id = str(_arg(ctx, 0, 'dpId'))
        dp = dp_tbl.get(dp_id)
        if not dp:
            return ctx.fail('没有这块地皮的信息：%s' % dp_id, '★ 竞价失败（dpId 不在她表里）')
        try:
            price = int(float(ctx.param('price') or 0))
        except (TypeError, ValueError):
            price = 0
        start = int(dp.get('startprice') or 0)
        key = _bkey(ctx, dp_id)
        b = (st['bids'].get(key) or {})
        top = int(b.get('high_price') or start)
        # ★ 2026-10-21（审计）：竞价人名字取**玩家角色名**，不是 HTTP 头的 pkname
        #   （那是安卓包名 com.xxx，面板会显示「当前最高价：com.zzxxa.mud」）。
        try:
            import fz_api.role_data as _rd
            _role = _rd.current_role(ctx) or {}
        except Exception:                          # noqa: BLE001
            _role = {}
        mine_name = str(_role.get('name') or ctx.param('name') or '侠客')
        uid = str(_role.get('userid') or ctx.headers.get('userid') or '')
        if price <= top:
            # ★ errcode==2 时她**只读 data**：`setPrice(2, data.high_price)`、
            #   `setCurrHighName(..., data.high_name)` ⇒ 这两个字段必须给，
            #   否则 `setCurrHighName` 里 `type(name) ~= "string"` 直接 return（价格也不刷新）。
            #   ★★ 2026-10-24（白领地契漏洞）：被压价时**不得落任何记录** ——
            #     旧实现给一个从没赢过的玩家也 setdefault 出 `bid_state=1` 的档，
            #     而 `get_bidding_land` 只认 `bid_state in (1,2)` ⇒ 出价 500 被压价后
            #     直接"领地契"成功（探针实测复现）。现在只回显当前最高价，
            #     不写盘；真实记录只属于真赢过的人。
            return _fail_with(ctx, {'high_price': top, 'high_name': b.get('high_name') or '',
                                    'surplusTime': int(b.get('deadline') or now + BID_WINDOW)},
                              '当前最高价已经是%d银票了' % top,
                              '★ 竞价被压过（%s 当前 %d）' % (dp_id, top), errcode=2)
        point = _points(ctx, st)
        # ★ `BiddingLayer:84` 传的是**绝对价** `_land.high_price + aPrice`，
        #   所以只补收差额（之前已为这块地付过的部分不重复扣）；从未出价则差额=全额。
        paid = int(b.get('price') or 0)
        if not b.get('uid'):
            paid = 0
        need = price - paid
        removed = 0
        if need > 0:
            if point < need:
                return ctx.fail('银票不足，需要%d银票' % need, '★ 竞价失败（银票不足）')
            removed = need
            _set_points(ctx, st, point - need)
        b.update({
            'dpId': dp_id, 'uid': uid, 'npcId': str(ctx.param('npcId') or ''),
            'price': price, 'high_price': price, 'top_uid': uid,
            'high_name': mine_name, 'bid_state': 1, 'deadline': now + BID_WINDOW,
            'return_point': 0, 'claimed': False,
            'dsc': '竞价人为：%s' % mine_name,
        })
        st['bids'][key] = b
        st.setdefault('events', []).append(
            {'t': now, 'dpId': dp_id, 'uid': uid, 'price': price, 'remove_point': removed})
        st['events'] = st['events'][-40:]
        _save(ctx, st)
        ctx.log('地皮竞价 %s → %d 银票（扣 %d，剩 %d）' % (dp_id, price, removed, _points(ctx, st)))
        return ctx.ok({'surplusTime': now + BID_WINDOW, 'remove_point': removed,
                       'high_price': price, 'high_name': mine_name},
                      '★ 竞价成功（%s %d 银票，扣 %d）' % (dp_id, price, removed))

    # ---------------------------------------------------------------- 竞价结果查询
    if ep == 'query_bidding_info':
        rows = []
        for key, b in (st.get('bids') or {}).items():
            if b.get('claimed'):
                continue                                 # 已领地契的不再挂面板上
            if not b.get('dpId'):
                continue
            dp = dp_tbl.get(b['dpId'])
            if not dp:
                continue                                 # 她 `getDpInfoById` 会 assert，必须过滤
            rows.append(_row_query(dp, b, now))
        rows.sort(key=lambda r: (r['bid_state'], r['dpId']))
        point = _points(ctx, st)
        ctx.log('购地信息：%d 条竞价记录，银票 %d' % (len(rows), point))
        return ctx.ok({'list': rows, 'point': point},
                      '★ 竞价信息（%d 条，真数据）' % len(rows))

    # ---------------------------------------------------------------- 领地契
    if ep == 'get_bidding_land':
        dp_id = str(_arg(ctx, 0, 'dpId'))
        key = _bkey(ctx, dp_id)
        b = (st.get('bids') or {}).get(key)
        if not b or int(b.get('bid_state') or 0) != 2:
            return ctx.fail('还没有竞拍成功，暂时不能领取地契：%s' % dp_id,
                            '★ 领地契失败：bid_state=%s'
                            % (b.get('bid_state') if isinstance(b, dict) else 'none'))
        if int(b.get('deadline') or 0) > now:
            return ctx.fail('竞价尚未截止，暂时不能领取地契。',
                            '★ 领地契失败：deadline 未到')
        if b.get('claimed'):
            return ctx.fail('该地契已经领取过了。', '★ 领地契失败：已领取')
        b['bid_state'] = 2
        b['claimed'] = True
        b['claim_time'] = now
        if dp_id not in st['owned']:
            st['owned'].append(dp_id)
        _save(ctx, st)
        ctx.log('领取地契：%s（她 `DiQiModel:getDiQi` 会加物品 dq_%s）' % (dp_id, dp_id))
        return ctx.ok({}, '★ 领取地契（%s）' % dp_id)

    # ---------------------------------------------------------------- 退银票
    if ep == 'get_bidding_return_point':
        dp_id = str(_arg(ctx, 0, 'dpId'))
        key = _bkey(ctx, dp_id)
        b = (st.get('bids') or {}).get(key)
        back = int((b or {}).get('return_point') or 0)
        if b:
            b['return_point'] = 0
            b['bid_state'] = 3
            if not b.get('claimed'):
                st['bids'].pop(key, None)                # 领过票就不再挂在购地信息里
        _set_points(ctx, st, _points(ctx, st) + back)
        _save(ctx, st)
        ctx.log('竞价返还：%s → %d 银票（现在 %d）' % (dp_id, back, _points(ctx, st)))
        return ctx.ok({'return_point': back},
                      '★ 返还银票（%s，%d）' % (dp_id, back))

    # ---------------------------------------------------------------- 搬家
    if ep == 'move_home_land':
        # `DiQiModel:moveHomeland` → moveHomeland(dpId, fq.mid)
        dp_id = str(_arg(ctx, 0, 'dpId'))
        mid = str(_arg(ctx, 1, 'mid'))
        dp = dp_tbl.get(dp_id)
        if not dp:
            return ctx.fail('没有这块地皮的信息：%s' % dp_id, '★ 搬家失败（dpId 不在她表里）')
        # ★★ 2026-10-21（审计）：搬入必须**先持有地契**。
        #   老实现不看所有权 ⇒ 只要知道 dpId 就能白住任何一块地
        #   （竞价/求购/领地契三道门全被绕过）。
        #   合法来源三种：竞价赢了并领过地契 / 求购成交并领过地契 / 本来就住这儿。
        _b = (st.get('bids') or {}).get(_bkey(ctx, dp_id)) or {}
        _have = (dp_id in (st.get('owned') or [])
                 or bool(_b.get('claimed'))
                 or str((st.get('on_land') or {}).get('dpId') or '') == dp_id)
        # ★★ 2026-10-24（「买了地皮却搬不进去」）：**再认一种持有证据 —— 背包里的地契物品**。
        #
        #   客户端的门槛是 `DiQiModel` 遍历背包里 `dq_<dpId>` 这件物品
        #   （`DiQiModel.lua:134` / `:535` 的 `id = "dq_" .. dpId`）：
        #   没这件物品它连「搬入」按钮都不给（提示「此地皮已被回收」）。
        #   而服务端只认 `st['owned']`，那份**只在 `get_bidding_land`（领地契）时写入**。
        #   于是出现最典型的错位：
        #       · 玩家背包里**有**地契（客户端认为可搬） 
        #       · 服务端 `owned` 里**没有**（比如地契是别处发的、或曾经搬走过一次
        #         —— `_set_on_land` 会把 dpId 从 owned 里**删掉**，退租/回收后又不在）
        #   ⇒ 客户端按钮点得动，服务端回「您还没有这块地的地契，无法搬入。」
        if not _have:
            try:
                import fz_api.items_currency as _ic
                _have = int(_ic.get_count(ctx, 'dq_%s' % dp_id) or 0) > 0
                if _have:
                    ctx.log('搬家放行：背包里有地契 dq_%s（owned 里没有，按物品算）' % dp_id)
            except Exception as _e:                # noqa: BLE001
                ctx.log('搬家：查地契物品失败（不因此放行）：%s' % _e)
        if not _have:
            return ctx.fail('您还没有这块地的地契，无法搬入。',
                            '★ 搬家被拒：%s 不在 owned、无已领取竞价、背包也无 dq_%s'
                            % (dp_id, dp_id))
        location = '%s%s' % (dp.get('place') or '', dp.get('name') or '')
        _set_on_land(ctx, st, dp_id, location, mid)
        _save(ctx, st)
        # ★★ 2026-10-25（「搬迁未实际搬入」）：搬入不能只写地皮账本 —— 客户端
        #   靠**存档里的 `Homeland.fq.dpId/location`** 认家的地址（FangQiModel 读它、
        #   车夫/搬家 UI 也读它）。以前服务端只改 `homeland_land_state`，存档 fq 要等
        #   客户端自己上传才更新 ⇒ 中途退游戏/上传没触发，重登就"搬了个寂寞"。
        #   现在**服务端直接把存档 fq 落盘**（与客户端 updateInfo 同值），顺带把
        #   背包里的地契物品删掉（客户端 deleteDiQiItem 只删它本地那份）。
        try:
            import json as _json2
            import fz_api.role_data as _rd
            import fz_api.save_transfer as _st2
            # ★ 2026-11-25（接口审计 HLF-01）：搬家是“整份角色档读-改-写”，
            #   必须与 save_upload/download 共用同一把锁；否则上传写入后，
            #   搬家再写回旧快照，会把整份进度覆盖回更早状态。
            with _st2._LOCK:
                _sp = _rd.canonical_path(ctx)
                with open(_sp, encoding='utf-8') as _f:
                    _save_doc = _json2.load(_f)
                _role = (_save_doc[0] if isinstance(_save_doc, list) and _save_doc
                         else _save_doc)
                _hm = _role.get('Homeland') if isinstance(_role.get('Homeland'), dict) else {}
                _fq = _hm.get('fq') if isinstance(_hm.get('fq'), dict) else {}
                if _fq:
                    _fq['dpId'] = dp_id
                    _fq['location'] = location
                    _hm['fq'] = _fq
                    _role['Homeland'] = _hm
                    _rd.write_json_atomic(_sp, _save_doc)
                    ctx.log('搬家落盘：存档 fq.dpId/location → %s / %s'
                            % (dp_id, location))
        except Exception as _e:                # noqa: BLE001
            ctx.log('搬家写存档 fq 失败（地皮账已记，客户端上传会兜底）：%s' % _e)
        try:
            import fz_api.items_currency as _ic2
            # add_count 对负数有"不够不扣"护栏 ⇒ 按现有数量精确清零
            _dq_n = int(_ic2.get_count(ctx, 'dq_%s' % dp_id) or 0)
            if _dq_n > 0:
                _ic2.add_count(ctx, 'dq_%s' % dp_id, -_dq_n)
        except Exception:                      # noqa: BLE001
            pass
        ctx.log('搬家落位：%s → %s（`FangQiModel:updateInfo` 会写 location/dpId）'
                % (dp_id, location))
        # ★★ 2026-10-25（「招了仆人搬家后进不去」）：搬家后立刻重排已雇人员的房间。
        #   客户端进家时 `HomelandRoleTemplate:initRoleConditions` →
        #   `checkRoleIsInRightRoom` → `map:getRoomById(role.fjId)` 对不存在的房间
        #   **没有 nil 保护**（下一行 `.roomType` 直接崩）⇒ 只要有一个人的 fjId
        #   落在新家房间集合之外，进家就卡死。搬完就修，别等下次进家。
        try:
            import fz_api.homeland_person as _hp
            _reval = getattr(_hp, 'revalidate_rooms', None)
            if callable(_reval):
                _n = _reval(ctx, mid)
                if _n:
                    ctx.log('搬家后房间重排：%d 人' % _n)
        except Exception as _e_re:              # noqa: BLE001
            ctx.log('搬家后房间重排失败（进家时仍会兜底）：%s' % _e_re)
        return ctx.ok({}, '★ 搬入土地（%s %s）' % (dp_id, location))

    # ---------------------------------------------------------------- 回收地皮
    if ep == 'recycle_land':
        # `DiQiModel:recycleLand`：地契超时未搬入 ⇒ 地皮回库存、删背包地契
        dp_id = str(_arg(ctx, 0, 'dpId'))
        key = _bkey(ctx, dp_id)
        st['owned'] = [d for d in st.get('owned') or [] if d != dp_id]
        st['bids'].pop(key, None)
        if (st.get('on_land') or {}).get('dpId') == dp_id:
            st['on_land'] = {}                       # 搬过又被回收 ⇒ 她那边也会清 dpId
            home = ctx.load_json(HOME_STATE, {}) or {}
            home['dpId'] = ''
            home['location'] = ''
            ctx.save_json(HOME_STATE, home)
        _save(ctx, st)
        ctx.log('回收地皮：%s 回到库存' % dp_id)
        return ctx.ok({}, '★ 回收地皮（%s）' % dp_id)

    # ---------------------------------------------------------------- 地税欠费
    if ep == 'get_manage_payment':
        dp_id = str(_arg(ctx, 0, 'dpId'))
        dp = dp_tbl.get(dp_id) or {}
        on = st.get('on_land') or {}
        event_base = 0
        if on.get('dpId') and on.get('dpId') == dp_id:
            moved = int(on.get('moved_at') or now)
            day = max(0, (now - moved) // 86400)
        else:
            # ★★ 2026-10-21（货币统一审计 finding #10）：`on_land` 只记**当前**那块地。
            #   玩家有多块地、或刚从别处搬来时，其它 dpId 会恒回 `day=0` ——
            #   面板显示"不欠税"，实际事务里还挂着几天没缴。
            #   现在退回读**该家园地税事务**的上次缴费时间（真正被 `process_affair` 用的那份）。
            day = 0
            try:
                _hm = (ctx.deps or {}).get('home_mid')
                mid = str(_hm()) if callable(_hm) else str(ctx.param('mid') or '')
                import json as _json
                # 事务账本在 `homeland_home_state.json`（`homes[<mid>].affairs`），
                # 不是 `homeland_person_state`（那份的 homes 是空的）。
                p = ctx.data_file('homeland_home_state.json')
                if mid and os.path.exists(p):
                    with open(p, encoding='utf-8') as f:
                        _hs = _json.load(f) or {}
                    for aff in (((_hs.get('homes') or {}).get(mid) or {}).get('affairs') or []):
                        if not isinstance(aff, dict) or int(aff.get('affair_id') or 0) != 2:
                            continue
                        _av = aff.get('affair_val') or {}
                        try:
                            pt = int(_av.get('pay_time') or 0)
                        except (TypeError, ValueError):
                            pt = 0
                        try:
                            event_base = int(_av.get('pay_base') or 0)
                        except (TypeError, ValueError):
                            event_base = 0
                        if pt:
                            day = max(0, (now - pt) // 86400)
                        break
            except Exception as e:                 # noqa: BLE001
                try:
                    ctx.log('地税欠费：读事务失败（按 0 天）：%s' % e)
                except Exception:                  # noqa: BLE001
                    pass
        # `cost` = 她的「元宝/天」地税；地皮表里没填时退回事务里的 `pay_base`
        cost = int(dp.get('cost') or 0) or event_base
        total = day * cost
        ctx.log('地皮欠费 %s：欠 %d 天 × %d = %d 元宝' % (dp_id or '-', day, cost, total))
        return ctx.ok({'day': day, 'total_pay': total},
                      '★ 地税欠费（%s：%d 天 / %d 元宝）' % (dp_id or '-', day, total))

    if ep == 'get_homeland_cost':
        data = _homeland_cost(ctx, st, now, dp_tbl)
        sp = data['servants_pay']
        lp = data['land_pay']
        return ctx.ok(data, '★ 房契开支（仆役 %d 银票 / %d 元宝；地税 %d/天，共 %d）'
                      % (sp['yinpiao'], sp['yuanbao'], lp['daily'], lp['total']))

    # ---------------------------------------------------------------- 按 dpId 查地（补领地契用）
    if ep == 'get_land_info_by_dp':
        dp_id = str(_arg(ctx, 0, 'dpId'))
        dp = dp_tbl.get(dp_id) or {}
        b = (st.get('bids') or {}).get(_bkey(ctx, dp_id)) or {}
        return ctx.ok({
            'dpId': dp_id, 'name': str(dp.get('name') or ''), 'place': str(dp.get('place') or ''),
            'dsc': str(dp.get('dsc') or ''), 'roomdsc': str(dp.get('roomdsc') or ''),
            'startprice': int(dp.get('startprice') or 0), 'cost': int(dp.get('cost') or 0),
            'color': str(dp.get('color') or 'HIW'), 'fbId': str(dp.get('fbId') or ''),
            'dpRoomId': str(dp.get('dpRoomId') or ''),
            'bid_state': int(b.get('bid_state') or 0),
            'now_time': now,
        }, '★ 地皮信息（%s）' % dp_id)

    # ---------------------------------------------------------------- 车夫·询址上限
    if ep == 'get_location_max':
        # `HomelandModule.lua:100 ["询址"]` → getLocationMax(mapIndex)
        #   她随后 `layer:setTotalList(startIndex, limit)`：
        #     limit[1] 城市区域上限（分段）  limit[2] 城市方向上/下界  limit[3] 村庄上限
        #     limit[4] 村内区域上限（**必须 ≤ 她 villageAreaRelation 的 20 条**）
        raw = str(_arg(ctx, 0, 'mapIndex', '1'))
        m = re.search(r'\d+', raw)
        idx = int(m.group()) if m else 1
        fb = {1: 'fb10', 2: 'fb15', 3: 'fb20', 4: 'fb25'}.get(idx, 'fb10')
        start = CITY_START[fb]
        # 城市方向：她那段 cityDirRelation 是 5 条一段（1-4 / 5-8 / 9-12 / 13-16）
        limits = [start + 3, start + 3, start + 6, 14]
        ctx.log('车夫询址上限 mapIndex=%d(%s) → max=%s' % (idx, fb, limits))
        return ctx.ok({'max': limits},
                      '★ 询址上限（%s → %s，取自 UserMapRelation）' % (fb, limits))

    # ---------------------------------------------------------------- 车夫·传送到村
    if ep == 'get_location_map':
        # `UserMap:goVillageMap` → getLocationMap(loc_mark={城市区域,城市方向,村庄,村内区域})
        #   她拿 `data.list` 去 `Helper:tableCover(toMap.room[mRoomId], roomInfo)`
        #   —— 用 `roomInfo.loc_sort` 去配房间的 `flag1`。我们按这个契约把村里
        #   14 个空地房间的真实 `flag1/roomId/name/dsc` 发下去，**她自己的地图资源**
        #   决定布局（`res/script/map/mapRoom/fb206..fb209.lua`）。
        loc = ctx.param('loc_mark')
        if not isinstance(loc, (list, tuple)):
            try:
                import json
                loc = json.loads(str(ctx.param('loc_mark') or '[]'))
            except Exception:                                # noqa: BLE001
                loc = []
        loc = list(loc or [])
        try:
            village = int(loc[2]) if len(loc) > 2 else 1
        except (TypeError, ValueError):
            village = 1
        map_id = VILLAGE_MAP_ID.get(village, 'fb206')
        on = st.get('on_land') or {}
        out = []
        for r in _village_rooms(map_id):
            row = {
                'loc_sort': int(r['loc_sort']),
                'roomId': str(r['roomId']),
                'name': str(r['name'] or '空地'),
                'dsc': str(r['dsc'] or '一块土地，里面荒草丛生。'),
                'dpRoomId': str(r['dpRoomId'] or ''),
            }
            if on.get('dpId'):
                # 已经搬入的地皮：把 dpId 挂上，`HomelandRoomUtil:outDoorByDp` 要找它
                row['dpId'] = str(on['dpId'])
                row['location'] = str(on.get('location') or '')
                row['mid'] = str(on.get('mid') or '')
            out.append(row)
        ctx.log('车夫传送 loc_mark=%s → %s（%s），%d 个空地房间'
                % (loc, map_id, VILLAGE_NAME.get(village, ''), len(out)))
        return ctx.ok({'list': out},
                      '★ 村庄地皮表（%s %s，%d 个空地）'
                      % (VILLAGE_NAME.get(village, ''), map_id, len(out)))

    # ---------------------------------------------------------------- 江湖怪客奖励
    if ep == 'get_guaike_reward':
        # `JiangHuGuaiKeModel:getWinRewards`（:195-）
        dp = _pick_on_land(ctx, st, dp_tbl)
        level = int(ctx.param('guaikeLv') or 1)
        cost = int(dp.get('cost') or 0)
        yinpiao = max(50, cost * 3)
        yueli = 20 + 10 * max(1, level)
        weiwang = 5 + 5 * max(1, level)
        data = {
            'yinpiao': yinpiao, 'yueli': yueli, 'weiwang': weiwang,
            'activityItems': [],
            'defaultZhongCheng': 0,
            'level_up': False,
            'trait': {},
        }
        ctx.log('怪客奖励：%s 级 lv=%d → 银票%d 阅历%d 威望%d'
                % (str(ctx.param('guaikeName') or '-'), level, yinpiao, yueli, weiwang))
        return ctx.ok(data, '★ 江湖怪客奖励（银票%d/阅历%d/威望%d）' % (yinpiao, yueli, weiwang))

    # ---------------------------------------------------------------- 身世任务奖励
    if ep == 'get_shenshi_reward':
        # `MapOuYuModule.lua:78 ["完成身世任务"]`（注释里写死了应答形状）
        #   type==1 → pay_base{unit,val}；type==2 → pay_time(时间戳)；type==3 → mobanSkill(表)
        try:
            rtype = int(float(ctx.param('type') or 0))
        except (TypeError, ValueError):
            rtype = 0
        data = {}
        if rtype == 1:
            data['pay_base'] = {'unit': 'yinpiao', 'val': 20}
        elif rtype == 2:
            days = 7
            try:
                days = max(1, int(float(ctx.param('up_data') or 7)))
            except (TypeError, ValueError):
                days = 7
            data['pay_time'] = now + days * 86400
        elif rtype == 3:
            data['mobanSkill'] = {}
        # ★★ 2026-10-24（「身世任务做了不显示结束」）：**必须在这里写 shenshi_status=3**。
        #
        #   以前这段只回奖励数据、不推进状态。而客户端判定"是否完成"是
        #   `HomelandRoleUtil:isFinishLiftEvent` → `extra.shenshi_status == 3`，
        #   而客户端**只在 1（已解锁）/ 2（已接受）两处写这个字段，从来不写 3**
        #   （`ShenShiTask.lua` 全库只有 unlockTask/acceptTask 两处 setAttr）。
        #   ⇒ 任务做完仍停在 2 ⇒ 面板永远显示"进行中"；
        #   更糟：`ShenShiTask:repairData` 见到 status==2 又没有 `ssTask` 会
        #   **重新创建任务**（任务复活、能反复领奖）。
        #
        #   ★ 注意：`homeland_person.py` 里那份同名实现写 3 是对的，但端点已归属本模块
        #     （见 `homeland_person.py:160` 的 `'get_shenshi_reward': ('homeland_land',)`），
        #     所以那份是死代码 —— 真正生效的只有这里。
        def _sv(v):
            return '' if v is None else str(v)

        extra_written = None
        try:
            import fz_api.homeland_person as _hp
            pst = ctx.load_json(_hp.STATE, None)
            if not isinstance(pst, dict):
                pst = {}
            objs = [e for e in (pst.get('employees') or []) if isinstance(e, dict)]
            rw = _sv(ctx.param('objId'))
            emp = _hp._find_emp(pst, rw)
            if emp is None and len(objs) == 1:
                # 单人家园：上行 id 与 rwId 对不上也让它收尾（日志留痕便于精修）
                emp = objs[0]
                extra_written = 'objId=%s 不符 → 兜底用 %s' % (rw, _sv(emp.get('rwId')))
            if emp is not None:
                ex = emp.setdefault('extra', {})
                if not isinstance(ex, dict):
                    ex = {}
                    emp['extra'] = ex
                ex['shenshi_status'] = 3
                if rtype == 1:
                    ex['pay_half'] = 1
                elif rtype == 2:
                    ex['free_pay_days'] = days
                elif rtype == 3:
                    skills = emp.get('mobanSkill')
                    if not isinstance(skills, dict):
                        skills = {}
                        emp['mobanSkill'] = skills
                    up = ctx.param('up_data')
                    if isinstance(up, dict):
                        for k, v in up.items():
                            skills[_sv(k)] = v
                ctx.save_json(_hp.STATE, pst)
                if extra_written is None:
                    extra_written = 'rwId=%s' % _sv(emp.get('rwId'))
            else:
                extra_written = '查无此人（上行 %s，府上 %d 人）' % (rw, len(objs))
        except Exception as _e:                    # noqa: BLE001
            extra_written = '写状态失败：%s' % _e
        ctx.log('身世任务奖励：type=%s objId=%s → %s；shenshi_status=3（%s）'
                % (rtype, ctx.param('objId'), sorted(data.keys()), extra_written))
        return ctx.ok(data, '★ 身世任务奖励（type=%d，已完成 %s）' % (rtype, extra_written))

    # ---------------------------------------------------------------- 梦境过期结算
    if ep == 'settle_overdue_dream':
        # `XiangLuModel.lua:297` → checkDreamRoleDataIsOverdue
        #   errcode==0 时才读 `data.eventsInfo`(表) 与 `data.reward`(表)；
        #   errcode==2/-2 她会转去 `getDreamRoleData()`。
        # ★ 2026-10-04 修复「入梦不生效」：以前这里回 ctx.ok（errcode=0="有过期梦境，
        #   请结算"），客户端每次睡觉都打印"大于72小时没继续梦境闯荡…结算："然后
        #   **结算完不继续** ⇒ 永远入不了梦（客户实测）。我们这边没有存过期梦境，
        #   正确语义 = errcode=2（无过期梦境 → 她直接走入梦/开新梦流程）。
        ctx.log('梦境过期结算：无过期数据，回 errcode=2 让她走入梦流程')
        return ctx.fail('没有需要结算的过期梦境', '★ 梦境过期结算（errcode=2，放行走入梦）', 2)

    return None


def _pick_on_land(ctx, st, dp_tbl):
    """当前搬入的那块地；没有就退回自己家的同号地皮，再退同城第一块。"""
    on = (st.get('on_land') or {}).get('dpId')
    if on and on in dp_tbl:
        return dp_tbl[on]
    home = ctx.load_json(HOME_STATE, {}) or {}
    fq = home.get('fqId')
    if fq and fq in dp_tbl:
        return dp_tbl[fq]
    for v in dp_tbl.values():
        if str(v.get('place') or '').startswith('扬州'):
            return v
    return next(iter(dp_tbl.values()), {})
