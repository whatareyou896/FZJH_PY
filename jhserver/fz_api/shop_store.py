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
"""各种商店 —— 黑市 / 功勋(功绩) / 门派兑换 / 游商(商人) / 声望 / NPC 买卖 /
储物箱 / 面具材料 / 藏衣阁-悬兵洞 / 订单支付 / 制作组(面具商人) / 充值商店。

===========================================================================
一、契约（逐个读她客户端源码读出来的，不是猜的）
===========================================================================
URL 定义全在 `assets/src/app/extends/Http/HttpManager.lua`（`HttpManagerEx` 就是它，
`models/loader/Loader.lua:272`），调用点与回调体逐个读过：

| 接口(URL 末段) | 上行 | 她读的 `data.字段`（类型） | 出处 |
|---|---|---|---|
| `black_market_store` | GET | `status`(串 "OPEN") `list`(数组 `{id,itemId,count,name,price,priceUnit,discount}`) `currencyList`(数组 `{unit,name,num}`) | `models/Store/BlackStore.lua:190-227`(:200/:211) `models/Chapman/Chapman.lua:152-202` |
| `buy_black_goods` | POST `{goodsInfo=[{itemId,number,price,priceUnit}],client_trans_id,mark}` | `goodsList`(数组 `{itemId,number,price,priceUnit}`)；errcode 1=非法 2=列表刷新 | `BlackStore.lua:446-501`(:455/:461) |
| `get_mingbi_list` | POST | `status`(串 "OPEN") `list`(数组 `{itemId,price}`) `count`(数，冥币) | `Chapman.lua:48-89`(:63/:69/:79) |
| `buy_mingbi_goods` | POST `{order_id,id}` | —（只看 errcode） | `views/layer/MapLayer/MapBagLayer.lua:2050` |
| `get_merit_goods` | POST `{familyId,id,dataVer,isSent}` | `goods`(**对象** `{type(数1物品/2属性),id,number,name,icon}`) `dataVer`(数) `msg`(串) | `models/Store/ReputationStore.lua:110-142`(:115-133) |
| `get_sect_merit_store` | POST `{familyId,isRefresh}` | `buyTimes`(数) `buyLimit`(数) `refreshCost`(数) `list`(数组 `{id,goods={type,id,number,name,icon},state(0买/1领/2售罄),stock,price,thresholdText,origPrice?}`) | `ReputationStore.lua:31-58`(:41-49) + `:164-207` |
| `buy_merit_goods` | POST `{familyId,id}` | `reputation`(数，可空) | `ReputationStore.lua:92-108`(:97) |
| `get_sect_exchangeStore` | POST `{familyId}` | `currencies`(数组 `{id,count}`) `list`(数组 `{id,state,stock,price,goods={id,number},cost={id,number},unlockConditionText,origPrice?}`) | `models/Store/FamilyExchangeStore.lua:30-45` + `:105-164` |
| `buy_sect_exchangeGoods` | POST `{familyId,id}` | `goods`(对象 `{id,number}`) `donate`/`renown`/`gbpoint`/`sgbpoint`/`reputation`(数，都可空) `msg`(串) | `FamilyExchangeStore.lua:63-103` |
| `trader_store` | GET `/trader_store/<npcId>` | `list`(数组 `{id,itemId,count,name,price,priceUnit,is_buy,is_buy_time,price2?,priceUnit2?,time}`) `yuanbao`(数) | `models/Chapman/Chapman.lua:92-150`(:109/:116/:127/:140) |
| `buy_trader_goods` | POST `{npc_id,itemId,client_trans_id,voucher_num}` | —（只看 errcode；本地扣减在 `MapBagLayer.lua:1776-1796`） | `MapBagLayer.lua:1763-1805` |
| `del_buy_npc_time` | POST `{npc_id,itemId}` | —（只看 errcode） | `MapBagLayer.lua:1865-1874` |
| `get_prestige_goods` | POST `{npc_id,is_refresh}` | `list`(数组 `{itemId,price,unit,needSw}`) `point`(数) `unit`(串) `shengwang`(数) `title`(数/布尔) `next_yuanbao`(数) `remove`(数，仅刷新分支读) | `models/Chapman/Chapman.lua:456-522`(:481-517) `MapBagLayer.lua:1506-1548`(:1520-1547) |
| `buy_prestige_goods` | POST `{itemId,client_trans_id,npc_id}` | —（只看 errcode） | `MapBagLayer.lua:2149-2157` |
| `get_storage_box` | GET `/get_storage_box/<baseId>` | `storage`(数组 `{id,extra={itemId}}`) `point`(数) `list`(数组 `{unit,price,itemId,countNum}`) `unit`(串) | `Chapman.lua:416-446`(:433-436) + `models/Chapman/CkChapman.lua:25-100` |
| `buy_storage_box` | POST `{client_trans_id,itemId,npc_id,fid}` | `remove_point`(数) `total_point`(数) `storage_box`(对象 `{id,extra={itemId}}`) | `CkChapman.lua:176-220`(:187-210) |
| `buy_mask_piece_2` | POST `{order_id,id}` | —（只看 errcode） | `MapBagLayer.lua:1959-1968` |
| `get_ckitems_list` | POST `{ckname,ver}` | `ver`(数) `list`(数组 `{itemId,total,update_time}`) | `models/ShenBing/CangYiGeModel.lua:37-50` + `:80-99`；`BlackStore.lua:520-552` |
| `get_buy_order_id` | GET | `order_id`(串) | `models/transCheck/TransCheck.lua:27-33` |
| `get_order_id/<type>` | POST `{...}` | `order_id`(串) | `models/order/Order.lua:16-31`（type=1 首充 `{key=1}` / type=2 累计充值 `{key=金额}`） |
| `rollback_order_status/<type>` | POST `{...,order_id}` | —（只看 errcode；非 0 她删本地订单） | `Order.lua:142-172` |
| `get_reward_2/<rType>` | POST `{trans_id,is_homeland}` | —（只看 errcode：0/7 成功，其余失败） | `TransCheck.lua:211-231` `views/layer/StoreLayer/YueKaLayer.lua:443-503` |
| `get_jhms_desc` | GET | `eleven`(真值) `status`(串 "CLOSE" 关) `errmsg`(串) `title_status`(**对象** `{expired_time,refresh_time,price_desc,not_received_days,notjia_received_days,today_not_received_days}`) `title_name`(对象 `{title,desc}`) `title_receive_per_day`(对象 `{yuanbao,money,exp,pot,yinpiao}`) `title_receive_once_prize`(对象 `{fuyuandan,desc}`) `title_extra_rights`(**数组**串) `canBuy`(布尔) `message`(串) `product_id`(串) | `YueKaLayer.lua:52-136` + `:246-339` |
| `get_jhms_reward` | POST `{trans_id,is_homeland,days}` | —（只看 errcode） | `YueKaLayer.lua:562-607` |
| `get_goods/<itemId>` | GET | `id`(由上行覆盖) `itemId` `name` `price`(数) `dsc1` `dsc2` `icon` `share` `discount`(数，1=无折) | `views/layer/PayLayer/YuanBaoPayLayer.lua:76-130`(:90-100) |
| `get_goods_2/<itemId>` | POST `{others}` | 同上（`NewYuanBaoPayUI` 再读 `itemData.dsc`） | `YuanBaoPayLayer.lua:200-236` + `:132-167` |
| `buy_goods_3/<itemId>` | POST `{id,itemId,quantity,client_trans_id,discount,...}` | `special_reward`(可空) `total_yuanbao`(数) `remove_yuanbao`(数) `activity`(对象，可空) | `TransCheck.lua:302-362`(:328-347) |
| `check_fail_transaction_2/<transType>` | POST `{trans_id}` | —（只看 errcode，语义见 `TransCheck.lua:246-268` 注释） | `TransCheck.lua:236-272` |
| `check_pay_sign` | POST `{key,activity_id?}` | —（只看 errcode） | `views/layer/StoreLayer/PayLayer.lua:142-261` `YaShiLayer.lua:169` `YueKaLayer.lua:146` |
| `get_applestore_list` | GET | `store_status`(串 "OPEN") `list`(数组 `{id,name,dsc,yuanbao,price,real_price,key}`) `discount`(对象 `{tostring(id):倍率}`) `title`(串) `time`(串) | `views/layer/StoreLayer/PayLayer.lua:38-83` + `:99-134` |
| `get_npc_list` | GET | `data1`(对象: npcId→房间/茅房 id) `data2`(对象: npcId→累计次数) | `models/ZhiZuoZu/ZhiZuoZu.lua:240-252` + `:254-288` |
| `add_npc_record/<npcId>` | GET | `npc_sum`(数，今日完成次数) | `models/map/MapHandle/Modules/SpecialModule/SpecialModule.lua:68-71` |
| `get_mask_list` | GET | `status`(串 "OPEN") `points`(数，美誉) `yuanbao`(数，刷新价) | `ZhiZuoZu.lua:355-429`(:367/:378/:381) |
| `refresh_mask_list` | POST `{order_id}` | —（只看 errcode） | `ZhiZuoZu.lua:407-419` |
| `matters_shop_info` | POST `{type,currencyVersion}` | `yuanbao_num`(数) `currency_number`(数) `currency_name`(串) `isRefreshLimit`(真值) `matters_list`(数组 `{id,num}`) `goods_list`(数组 `{key,num,price,id}`) `currencyVersion`(数) | `models/Store/XuJuanStore.lua:83-141`(:86-99/:115-137) |
| `buy_matters` | POST `{goodsKey,currencyVersion}` | `reward`(对象 `{id,num}`) `currencyVersion`(数) `msg`(串)；errcode 2 也算成功但弹 errmsg | `XuJuanStore.lua:53-81`(:57-73) |
| `get_devote_list` | POST `{type,menpai}` | `list`(数组 `{id,itemId,buyPrice,salePrice,priceUnit,unit,name,dsc,status(0=未买)}`) `yuanbao`(数) | `TransCheck`/`RoleObserveModel.lua:768-790`、`views/layer/SalesLayer/SalesLayer.lua:603-651`、`SalesLayer.lua:344-442` |
| `get_devote_list_by_yuanbao` | POST `{order_id,type,menpai}` | 同上 | `SalesLayer.lua:657-690` |

===========================================================================
二、内容全从她自己的表来（`work/fz_luatable.py` 解析 `res/script/**`）
===========================================================================
* `store/shoplist.lua` → `["Sheet1"]`（**2228 件**，键就是 `GoodsHelper:getGoodsResClass(id)`
  查的那个字符串键，如 `"400039"`）。每件的 `id/itemId/itype/name/dsc/icon/viewtype/extra`。
  ★ 所有面板给客户端的 `id` / `goodsId` **一律是这张表的键**，不是 `itemId` ——
    `models/Store/GoodsHelper.lua:34-44` 明写 `index = tostring(id)` 查不到就 `error()`。
  ★ `itype` 就是 `models/Store/Goods.lua` 的 `Goods.Const.TYPE`
    （1道具 2客户端特殊道具 3客户端属性 4服务器物品 5服务器缓存 6可回溯 7解锁功能 8江湖雅士
     9称号 10货币管理货币）。
* `store/storeItem.lua` → `["shangchengwupin"]`（**194 件**，按 `itemId` 索引）——
  游商/黑市/商城价的**唯一真实来源**（`buyPrice` / `salePrice` / `priceUnit` / `unit`）。
* `others/familylist.lua` → `["储物箱"]`（13 个箱子：`id/name/dsc/addCapacity/grade`）——
  储物箱面板与 `ckLimit` 的真正来源（她客户端 `models/HomelandModel/FurnitureModel/StorageBox.lua:3`）。
* `others/monetarymanagement.lua` → `["Sheet1"]`（货币表）与 `models/role/Role.lua` 的
  `getCHAttrName` 表 —— 币种中文名（`reputation`=个人功绩、`donate`=佳绩、`gbpoint`=师门昌盛度…）。
* 制作组面具材料：`models/ZhiZuoZu/ZhiZuoZu.lua:177-207` 里写死的 28 个 `cailiao200_01..28`
  （**客户端就是这张表**，服务端只是决定当天上哪几件）。

===========================================================================
三、钱与物品：**不另造第二份账**
===========================================================================
货币与背包一律走 `fz_api/items_currency.py` 导出的接口（`_purse` 落在 `homeland_state.json`，
与宿主服务端共用一份钱袋子）：
  `get_count(ctx,item_id)` / `add_count` / `spend` / `grant` / `get_currency(ctx,kind)` /
  `add_currency` / `set_currency` / `canon` / `item_info` / `currencies` / `currency_name` /
  `goods()` / `by_item_id()` / `sell_price()`
本模块**只**在 `work/shop_store_state.json` 里存"商店状态"（刷新时间、当天货架、限购计数）。

★ 已知没做 / 做不了（诚实标注，不用假数据糊）：
  1. `get_applestore_list` —— 充值商品表（`real_price`/`product.key`）**她客户端里没有这张表**，     它由原官方服务端 + 应用商店 SDK 下发；我全量搜过 `ink_dec`（`real_price` 只在
     `PayLayer.lua:213` 被读、没有任何配置表）。所以这里**不编造商品**，按"充值商店已关闭"
     返回（`store_status="CLOSED"` + `list=[]`），她客户端 `PayLayer.lua:64-69` 本来就有
     "充值商店已关闭" 分支，不会崩。
  2. `check_pay_sign` 同理：原版是服务端拿应用商店的签名订单去校验，这里没有 SDK 订单来源，
     只做"参数结构校验"（`key` 缺失回 errcode 1），**不伪造已支付**。
  3. 原版这些商店的库存/限购/随机货架都在官方 DB 里（客户端只发 `npcId`/`familyId`），
     本模块按她表里的真实商品 + 确定性抽签生成当天货架（同样输入永远同一批，不闪），
     限购/库存/刷新时间落盘在 `shop_store_state.json`。
  4. **有 9 个接口的处理函数写好了但没声明路由**（`ENDPOINTS_DELEGATED`，详见常量上方注释）：
     `add_npc_record` / `buy_mask_piece_2` / `buy_mingbi_goods` / `buy_npc_goods` /
     `buy_prestige_goods` / `buy_trader_goods` / `del_buy_npc_time` / `get_prestige_goods`
     已由 `map_shop` 实现且生效，`check_pay_sign` 由 `action_festival` 实现且生效
     （`dispatch` 按模块名字母序取第一个 ⇒ 我声明了也是死代码，还会误报"接口撞车"）。
"""
import json
import os
import time

NAME = 'shop_store'
TITLE = '商店（黑市/功勋/门派兑换/游商/声望/NPC/储物箱/制作组/订单）'

ENDPOINTS = [
    # 黑市 / 冥币
    'black_market_store', 'buy_black_goods', 'get_mingbi_list',
    # 功勋（功绩）商店
    'get_merit_goods', 'buy_merit_goods',
    # 门派兑换商店
    'get_sect_exchangeStore', 'buy_sect_exchangeGoods', 'get_sect_merit_store',
    # 商人 / 游商
    'trader_store', 'buy_matters', 'matters_shop_info',
    # 储物箱
    'get_storage_box', 'buy_storage_box',
    # 藏衣阁 / 悬兵洞
    'get_ckitems_list',
    # 订单 / 支付
    'get_order_id', 'rollback_order_status', 'get_reward_2', 'get_applestore_list',
    'get_jhms_desc', 'get_jhms_reward', 'get_goods', 'get_goods_2',
    'buy_goods_3', 'check_fail_transaction_2', 'get_buy_order_id',
    # 制作组（面具商人）
    'get_mask_list', 'refresh_mask_list', 'get_npc_list',
    # 贡献商人（师门/游侠 NPC 交易，SalesLayer 用）
    'get_devote_list', 'get_devote_list_by_yuanbao',
]

# ===========================================================================
# ★ 下面是**不在 `ENDPOINTS` 里**的 9 个接口 —— 处理函数留在文件里，但不声明路由。
#
# 原因：这 9 个名字 `map_shop` / `action_festival` 也声明了，而 `fz_api.dispatch()` 按
# **模块名字母序**取第一个非 None（`__init__.py:206/240-250`）：
#     'map_shop' < 'shop_store'，'action_festival' < 'shop_store' ⇒ 我永远是后者。
# 也就是说我自己那份是**死代码**，声明了只会让 `load_modules()` 报"接口撞车"，
# 还会让人误以为这个接口是 shop_store 在负责。所以摘掉名字、保留实现：
#   * 它们已由 `map_shop`（8 个）/ `action_festival`（1 个）完整实现（逐个核对过契约，
#     字段与类型都对，`buy_npc_goods` 的 `data.remove_point` 也给了数字）；
#   * 处理函数 `_ep_xxx` 仍留在本文件（`_HANDLERS` 里也还挂着），想收回只需把名字加回
#     上面的 `ENDPOINTS` —— 立刻生效，不用再写一遍。
#
#   add_npc_record         → map_shop（调用点 models/ZhiZuoZu + models/map/.../SpecialModule）
#   buy_mask_piece_2       → map_shop（调用点唯一：views/layer/MapLayer）
#   buy_mingbi_goods       → map_shop（同上）
#   buy_npc_goods          → map_shop（同上）
#   buy_prestige_goods     → map_shop（同上）
#   buy_trader_goods       → map_shop（同上）
#   del_buy_npc_time       → map_shop（同上）
#   get_prestige_goods     → map_shop（调用点 models/Chapman + views/layer/MapLayer）
#   check_pay_sign         → action_festival（调用点主要在 models/Action、
#                            views/layer/ActionLayer/SpringFestival_2021）
#
# 想把它收回来：把名字加进上面的 `ENDPOINTS`，并让对家从它自己的 `ENDPOINTS` 摘掉。
# ===========================================================================
ENDPOINTS_DELEGATED = [
    'add_npc_record', 'buy_mask_piece_2', 'buy_mingbi_goods', 'buy_npc_goods',
    'buy_prestige_goods', 'buy_trader_goods', 'del_buy_npc_time', 'get_prestige_goods',
    'check_pay_sign',
]


STATE = 'shop_store_state.json'
RES_ROOT = _fz_res()
SHOPLIST = os.path.join(RES_ROOT, 'store', 'shoplist.lua')
STOREITEM = os.path.join(RES_ROOT, 'store', 'storeItem.lua')
FAMILYLIST = os.path.join(RES_ROOT, 'others', 'familylist.lua')
# ★ 家园物品属性表（种子 `zhongzhi001`..`027` / 绿肥 `lvfei001` 只在这里，**不在 shoplist**）
HOMELANDITEM = os.path.join(RES_ROOT, 'map', 'mapItemAttr', 'homeland.lua')

# `models/Store/Goods.lua` Goods.Const.TYPE
T_ITEM = 1            # 道具（进背包）
T_SPECIAL = 2         # 客户端特殊道具
T_ATTR = 3            # 客户端属性
T_SERVER_ITEM = 4     # 服务器物品
T_UNCEL = 7           # 解锁功能道具
T_TITLE = 9           # 称号
T_CURRENCY = 10       # 货币管理货币

# 能够真发给玩家的商品类型（其余交给物品模块已有的接口）
GRANTABLE = (T_ITEM, T_SPECIAL, T_SERVER_ITEM, T_UNCEL, T_CURRENCY)

# 冥币：她的显示单位是"亿"（`MapBagLayer.lua:1654` 拼 "亿"）
MINGBI = 'mingbi'
MONEY = 'money'
YUANBAO = 'yuanbao'
GONGXIANDIAN = 'gongxiandian'
MEIYU = 'meiyu'
REPUTATION = 'reputation'   # 个人功绩（Role.lua getCHAttrName）
DONATE = 'donate'           # 佳绩
RENOWN = 'renown'           # 资历
GBPOINT = 'gbpoint'         # 师门昌盛度
SGBPOINT = 'sgbpoint'       # 贡献昌盛度

WEEK = 7 * 86400
DAY = 86400

# 制作组商人材料（`models/ZhiZuoZu/ZhiZuoZu.lua:177-207` 原样搬过来）
CAILIAO = ['cailiao200_%02d' % i for i in range(1, 29)]
# 能替换的箱子最多 6 个（`StorageBox.lua:6` HAS_MAX_STORAGE_BOX）
HAS_MAX_STORAGE_BOX = 6


# ===========================================================================
# 她自己的表（缓存挂在函数属性上，热加载不重复解析 622KB）
# ===========================================================================


def _lua(path, key=None):
    cache = getattr(_lua, '_cache', None)
    if cache is None:
        cache = {}
        _lua._cache = cache
    if path not in cache:
        val = {}
        try:
            import fz_luatable
            t = fz_luatable.load_lua_table(path) or {}
            val = (t.get(key) if key else t) or {}
            if not isinstance(val, dict):
                val = {}
        except Exception:                       # noqa: BLE001
            val = {}
        cache[path] = val
    return cache[path]


def goods():
    """`store/shoplist.lua["Sheet1"]` —— 2228 件，键就是客户端查商品用的 id。"""
    return _lua(SHOPLIST, 'Sheet1')


def store_items():
    """`store/storeItem.lua["shangchengwupin"]` —— 按 itemId 索引的真实商城价。"""
    return _lua(STOREITEM, 'shangchengwupin')


def storage_boxes():
    """`others/familylist.lua["储物箱"]` —— 13 个真箱子。"""
    return _lua(FAMILYLIST, '储物箱')


# ===========================================================================
# ★★ 老农货架（2026-10-21 补，解「田圃根本种不了地」根因）
# ---------------------------------------------------------------------------
# 症状：干净存档进家园，找老农买种子 —— 货架空的，田圃永远开不了张。
#
# 根因：老农 `laonong001/002/003` 在 `storechap.lua["Sheet1"]` 里标的是
#   `isnew=0` ⇒ 客户端走**旧式** `Chapman:getChapmanList`
#   （`models/Chapman/Chapman.lua:92-150`），整份货架 **100% 由服务端下发**
#   （`GET trader_store/<npcId>`）。而服务端的 `_trader_pool()` 只从
#   `shoplist` 里挑 `storeItem` 有真价的件 —— 种子/绿肥压根不在 `shoplist`，
#   它们的属性只写在 `map/mapItemAttr/homeland.lua`。⇒ 老农永远空货架。
#
# 另有一层：`SeedModel:seed`（`HomelandModel/SeedModel.lua:89-90`）**一次扣两样** ——
#   `addItemCount(item.itemId, -1)` 扣种子(`zhongzhiNNN`)，
#   `addItemCount(plantInfo.Plantitem, -1)` 扣**绿肥(`lvfei001`)**。
#   27 种作物的 `Plantitem` 全是 `lvfei001` ⇒ 只补种子照样种不下去，绿肥必须一起卖。
#
# 档位：老农是你**雇来的仆人**，`HomelandRoleTemplate.lua:498-506` 按忠诚分三档
#   baseId（1-4 级→`laonong001` / 5-6→`laonong002` / 7→`laonong003`）。
#   忠诚越高、能拿到的种子档越高 —— 档位切分见 `farmer_shelf()`。
FARMER_NPCS = ('laonong001', 'laonong002', 'laonong003')
FERTILIZER = 'lvfei001'         # 绿肥：27 种作物的通用 Plantitem，种一次扣一份


def homeland_items():
    """`map/mapItemAttr/homeland.lua` —— 顶层就是 `{itemId: 行}`（496 件）。

    种子 `zhongzhi001`..`zhongzhi027`（`type="种子"`，`buyPrice=1`）与
    绿肥 `lvfei001`（`type="其他"`，`buyPrice=1`）都在这里。
    ★ 客户端 `Item.lua:316` 也是 `require("script.map.mapItemAttr")` 解析这些件，
      所以只要把 itemId 原样发下去，客户端就能画出名字/描述/图标。
    """
    return _lua(HOMELANDITEM)


def farmer_seed_levels():
    """`{种子 itemId: Plantlevel}` —— 种植之术门槛，来自她 `familylist["种植表"]`。

    档位切分用它（不是拍脑袋的序号），保证"忠诚越高解锁越靠后的种子"。
    """
    cache = getattr(farmer_seed_levels, '_cache', None)
    if cache is not None:
        return cache
    out = {}
    try:
        t = _lua(FAMILYLIST, '种植表') or {}
        for v in t.values():
            if isinstance(v, dict) and v.get('Plantid'):
                out[_s(v['Plantid'])] = _int(v.get('Plantlevel'), 0)
    except Exception:                           # noqa: BLE001
        out = {}
    farmer_seed_levels._cache = out
    return out


def farmer_shelf(npc):
    """老农货架：按 `npc`（`laonong001/002/003`）给种子 + 绿肥。

    ★ 档位按**种植之术门槛 `Plantlevel`** 切（不是拍脑袋的序号），保证
      「忠诚越高 → 解锁越靠后的种子」这条养成线成立：
        `laonong001`（忠诚 1-4 级）≤ 100 → 萝卜/青菜/土豆/甘草 + 100 档那批
        `laonong002`（忠诚 5-6 级）≤ 400
        `laonong003`（忠诚 7 级）  全部 27 种
      门槛本身由客户端 `SeedModel:seedConditon` 再判一次（种植之术等级不够照样种不下）。

    返回 `[itemId, ...]`；绿肥永远在最后（每种作物都要它，见文件头）。
    """
    lv = farmer_seed_levels()
    seeds = sorted((k for k in homeland_items()
                    if _s(k).startswith('zhongzhi')), key=lambda k: lv.get(k, 0))
    tiers = {'laonong001': 100, 'laonong002': 400, 'laonong003': 10 ** 9}
    cap = tiers.get(_s(npc), 100)
    out = [k for k in seeds if lv.get(k, 0) <= cap]
    return out + [FERTILIZER]


def farmer_item(item_id):
    """老农货架上单件的真信息（价格/单位/名字全部来自她自己的物品表，不编）。"""
    it = homeland_items().get(_s(item_id))
    if not isinstance(it, dict):
        return None
    return {
        'itemId': _s(it.get('id')) or _s(item_id),
        'name': _s(it.get('name')) or _s(item_id),
        'dsc': _s(it.get('dsc')),
        'unit': _s(it.get('unit')),
        'itype_name': _s(it.get('type')),
        'buyPrice': max(1, _int(it.get('buyPrice'), 1)),
        'salePrice': _int(it.get('salePrice'), 0),
        # `mapItemAttr` 没有 priceUnit 字段 ⇒ 她 `MapBagLayer:getPriceUnit` 默认按碎银
        'priceUnit': MONEY,
    }


def _by_item_id():
    """{itemId: 商品表键} —— 反查用（她有几个接口上行给的是 itemId）。"""
    m = getattr(_by_item_id, '_cache', None)
    if m is None:
        m = {}
        for gid, g in goods().items():
            if isinstance(g, dict) and g.get('itemId'):
                m.setdefault(str(g['itemId']), str(gid))
        _by_item_id._cache = m
    return m


def _int(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _s(v):
    return '' if v is None else str(v)


def _key_of(gid):
    """把上行给的 id 归一成商品表键。

    她有三套 id：商品表键（"400039"）、`itemId`（"ygpill"）、`Items.lua` 的键
    （"shimenwupin29"）。客户端 `GoodsHelper` 只认第一种，所以这里尽量换过去；
    实在换不过去就原样返回（至少不会崩在她手上）。
    """
    g = goods()
    k = _s(gid)
    if k in g:
        return k
    hit = _by_item_id().get(k)
    if hit:
        return hit
    try:
        import fz_api.items_currency as ic
        c = ic.canon(k)
        if c and c in g:
            return c
    except Exception:                           # noqa: BLE001
        pass
    return k


# ===========================================================================
# ★★ 官方商城物品的「第二个键空间」（2026-10-20 补，解「获得商品数据出错」根因）
# ---------------------------------------------------------------------------
# 客户端 `Item.lua:313-347` 解析物品时**先查 `storeItem.shangchengwupin`**：
#     local dataList = requireWithEncrypt("script.store.storeItem")
#     if dataList.shangchengwupin[itemId] ~= nil then item = dataList.shangcenewupin[itemId] …
# 查得到就整条拿来用（名字/描述/单位都在里面，`item.type` 直接定成"消耗品"）。
# ⇒ `storeItem` 的键（`dabuwan` / `jiuzhuanjindan` / `yinpiao1` …）是**合法 itemId**。
#
# 而本服务端原先只认 `shoplist` 键：`_ep_get_goods` 见 `key not in goods()` 就回
# errcode≠0 ⇒ 客户端 `YuanBaoPayLayer` 弹「获得商品数据出错」；自动上架那处也有
# `if not gk: continue` 把官方 44 件真商城货里的 34 件直接筛掉。
# 下面这个判定把两个键空间合起来，作为「能不能卖」的唯一口径。
def official_shelf_index():
    """官方商城货架 → `{itemId: 货架行}`（`data/content/store.json`）。

    ★★ 2026-10-21：**官方货架本身就是权威商品表**。
      我们之前只认 `shoplist` / `storeItem` 两个键空间，结果官方货架里的
      `yuhuiling`(八方游侠) / `shimenbuff1`(掌门令) / `xinshoulibao1`(新手礼包) /
      `fangchenmigift1`(实名认证礼) / `drxiang02`(艾香) / `diligent` 等
      **全部点不动** —— `get_goods_2` 一律回 errcode≠0 ⇒ 客户端"获得商品数据出错"。
    """
    cache = getattr(official_shelf_index, '_cache', None)
    if cache is not None:
        return cache
    idx = {}
    try:
        import fz_api.store as _ST
        d = _ST.get_content('store')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_store_list_4')
        for shelf in ((ep or {}).get('payload') or {}).get('data', {}).get('list') or []:
            for it in (shelf.get('items') or []):
                iid = _s(it.get('itemId'))
                if iid:
                    idx[iid] = it
    except Exception:                              # noqa: BLE001
        pass
    official_shelf_index._cache = idx
    return idx


def is_known_goods(gid):
    """这个 id 能不能当商品卖。

    四种都算合法：`shoplist` 键（"400039"）、`shoplist` 的 `itemId`（"ygpill"）、
    `storeItem.shangchengwupin` 的键（"dabuwan"）、**官方货架里出现过的 itemId**。
    ★ 2026-10-25：再加**拜访商人的消费型商品**（bf*，元宝付法）。
    """
    k = _s(gid)
    return bool(k) and (k in goods() or k in store_items() or k in _by_item_id()
                        or k in official_shelf_index() or k in homeland_items()
                        or is_visit_goods(k))


# ---- 官方商品图标解析 -----------------------------------------------------
# `storeItem.shangcenewupin` **没有 icon 字段**（实测 194/194 条都没有），
# `shoplist` 2487/2487 都有。所以不在 shoplist 的官方货要另找图。
# 图源 = APK `assets/res/Image/UI/StoreUI/*.png`（实测 135 个，名单冻结在下面，
# 提取自 `product_fangzhijianghu_guanfang_2.1.02.apk`）。
_STOREUI_ICONS = frozenset("""
1 10 11 baiduo baozheng bazhe bg01 bianpao bilida bilixiao buling byfenshenfu canye
chenghao1 chenghao2 cz01 dabuwan daxiataocan denglongan discount3 discount4 discount5
discount6 discount7 discount8 discount9 diwenButton dundifu duzhi1 fenshenfu fuyuandan
genguda genguxiao goupigao guanfugongwen guanying gushenyuanqi gzxl gzxl02 hd01 hd02
item1 item2 itembg01 itembg02 jiaju jiaozipi jiingxinwan jinchanzhu jingxinwan jinnang1
jinnang2 jiuzhe jiuzhuanjindan juanzhou1 juanzhou2 juanzhou3 juanzhou4 juejinchan
juhuajiu100 juxindan lingpai1 lingpai2 lingzhicao liuyunganlu liuzhe mianju1000 mianju1001
miji mingshi mixinwan miyao muren2_1 ningxinlu putizi qiannengdan qingshenyao qingxinsan
qinjianzhizhi quan_red queqiaoxian ruyi sancaidan sc01 sc02 sc03 sc033 sc04 sellout
shenfada shenfaxiao shenlishan shubiaodian shuji shujuan1 shujuan2 shujuan3 shujuan4
shujuan5 shujuan6 shuxiang sign signGou skill1 skill2 texingjianjie tianxiangyulu
tianyuhuicheng time_limit_accelerate time_limit_shop tubiao_quan wuqi wuxingda wuxingxiao
wuyanmei xiang xianglu1 xiangzi xiangzi1 xiangzi2 xiyanshui xuanhuangziqingdan xuefan1
yashi yidaiyuanbao yifui yiheyuanbao yiheyuebing yinpiao1 ysKuang yuanbao yuanxiao yusan
zhenpinquan zhuzi
""".split())

#: 按 `itype`（官方 `storeItem` 的 itype 是中文串）给的兜底图。
#   ★ 兜底是**我按语义挑的最近图**，不是官方原图（原图在官方服务端 DB，
#     客户端资源里没有）—— 所以这里只保证"画得出来、看着不离谱"。
_FALLBACK_ICON_BY_ITYPE = {
    '书页': 'canye.png',            # 残页图
    '宝箱': 'xiangzi.png',
    '限时礼包': 'juanzhou1.png',
    '特殊': 'zhenpinquan.png',      # 珍品券（官府公文/黑白通吃/先发制人这类"凭证"）
    '拜访物品': 'miji.png',
}
_FALLBACK_ICON_BY_ITEM = {
    'yinpiao1': 'yinpiao1.png', 'yinpiao2': 'yinpiao1.png',
    'yidaigold2': 'yiheyuanbao.png',
    'meirongwan': 'yifui.png',
    'heibaitongchi': 'lingpai1.png',
    'xianfazhiren': 'skill1.png',
    'xianshilibao': 'juanzhou1.png',
}
_ICON_DEFAULT = 'xiangzi.png'


def resolve_icon(item_id, shoplist_icon='', itype=''):
    """给一件官方商品找图标。

    优先级：① `shoplist` 里的真 icon（官方原图，最准）
            → ② `Image/UI/StoreUI/<itemId>.png`（APK 里真有这个图）
            → ③ 按 itemId / itype 的语义兜底
            → ④ 通用箱子图（保证一定画得出来）。
    """
    if shoplist_icon:
        return shoplist_icon
    iid = _s(item_id)
    if iid in _STOREUI_ICONS:
        return 'Image/UI/StoreUI/%s.png' % iid
    nm = _FALLBACK_ICON_BY_ITEM.get(iid)
    if nm:
        return 'Image/UI/StoreUI/' + nm
    nm = _FALLBACK_ICON_BY_ITYPE.get(_s(itype))
    if nm:
        return 'Image/UI/StoreUI/' + nm
    return 'Image/UI/StoreUI/' + _ICON_DEFAULT


def _info(gid):
    """一件商品的真信息（从她表里取，绝不编）。

    ★ 两个键空间都要认（见 `is_known_goods` 的说明）：
      · `shoplist` 命中 ⇒ 用它的 name/dsc/icon/itype，再用 itemId 去 `storeItem` 补真价；
      · 只命中 `storeItem` ⇒ 整条用 `storeItem`（客户端也是这么解析的），
        icon 走 `resolve_icon()` 的三级兜底。
    """
    key = _key_of(gid)
    g = goods().get(key) or {}
    if not isinstance(g, dict):
        g = {}
    # ★ 不在 shoplist 的官方货：键**就是** itemId（`storeItem` 按 itemId 索引）
    iid = _s(g.get('itemId')) or key
    it = store_items().get(iid) or {}
    if not isinstance(it, dict):
        it = {}
    # 若 iid 不是 storeItem 键，但 key 本身是（上行直接给了 storeItem 键），补一次
    if not it and key in store_items():
        it = store_items().get(key) or {}
        if isinstance(it, dict) and it:
            iid = key
    # ★ 官方货架兜底：`yuhuiling`/`shimenbuff1`/`xinshoulibao1` 这些只出现在
    #   官方货架里的件，名字/图标/价格都在货架行上。
    sh = official_shelf_index().get(iid) or {}
    if not isinstance(sh, dict):
        sh = {}
    return {
        'key': key,
        'itemId': iid,
        'name': _s(g.get('name')) or _s(it.get('name')) or _s(sh.get('name')) or key,
        'dsc': (_s(g.get('dsc')) or _s(it.get('dsc')) or _s(it.get('itemDesc'))
                or _s(sh.get('dsc1'))),
        'icon': (_s(g.get('icon'))
                 or resolve_icon(iid, _s(sh.get('icon')), _s(it.get('itype')))),
        'itype': _int(g.get('itype'), 1),
        'itype_name': _s(it.get('itype')),
        'viewtype': _int(g.get('viewtype'), 0),
        'extra': g.get('extra') if isinstance(g.get('extra'), (dict, list)) else {},
        # ★ 价格优先 `storeItem.buyPrice`（真价目表）；没有就退到**官方货架行的 price**。
        #   `diligent` 这类只在官方货架里的件，`storeItem` 查不到 ⇒ 原来会走
        #   `price_of` 推算成 1，而官方货架明写 250。
        'buyPrice': _int(it.get('buyPrice'), 0) or _int(sh.get('price'), 0),
        'salePrice': _int(it.get('salePrice'), 0),
        'priceUnit': _s(it.get('priceUnit')) or YUANBAO,
        'unit': _s(it.get('unit')),
        'seeCondition': _s(it.get('seeCondition')),
        'raw': g,
    }


def _cat(*itypes, **kw):
    """按 `itype` 挑商品表键（有序：数字键升序）。

    kw:
      need_price  只收 `storeItem` 里有真价（`buyPrice>0`）的
      view        只要这些 `viewtype`
    """
    need_price = kw.get('need_price')
    views = kw.get('view')
    out = []
    for gid in sorted(goods().keys(), key=lambda x: _int(x, 10 ** 9)):
        g = goods().get(gid)
        if not isinstance(g, dict):
            continue
        if itypes and _int(g.get('itype'), 0) not in itypes:
            continue
        if views is not None and _int(g.get('viewtype'), 0) not in views:
            continue
        if need_price:
            iid = _s(g.get('itemId'))
            it = store_items().get(iid) or {}
            if _int(it.get('buyPrice'), 0) <= 0:
                continue
        out.append(str(gid))
    return out


def _stable_hash(s):
    """稳定散列。

    ★ 不能用内建 `hash()`：Python 对 str 的 hash **每个进程都加随机盐**
      （PYTHONHASHSEED），服务端一重启货架就整个换一批 —— 玩家会看到商店"随机跳"。
      这里用 crc32 自己混，跨进程/跨重启完全可复现。
    """
    import zlib
    h = 2166136261
    for ch in str(s).encode('utf-8'):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return (h ^ zlib.crc32(str(s).encode('utf-8'))) & 0x7FFFFFFF


def _pick(seed, pool, n, rotate=0):
    """确定性抽签（同一 seed 永远同一批，面板不会每次刷新都变脸，重启也不变）。

    用稳定散列定位起点，然后按步长取，不引 random（要可复现）。
    """
    if not pool:
        return []
    if n >= len(pool):
        return list(pool)
    k = len(pool)
    idx = (seed if isinstance(seed, int) else _stable_hash(seed)) % k
    out, seen = [], set()
    step = max(1, k // max(1, n))
    i = (idx + rotate * step) % k
    guard = 0
    while len(out) < n and guard < k * 4:
        cand = pool[i % k]
        if cand not in seen:
            seen.add(cand)
            out.append(cand)
        i += step
        guard += 1
    # 兜底补齐（step 与 k 不互质时会提前停）
    for cand in pool:
        if len(out) >= n:
            break
        if cand not in seen:
            seen.add(cand)
            out.append(cand)
    return out


# ===========================================================================
# 价格（全部由她表里的真价推出，不凭空造）
# ===========================================================================
# 各面板的"档位系数"：黑市/游商翻倍批发价、功勋/声望/门派兑换按商品档位
SHOP_MULT = {
    'black': 2.0,
    'trader': 2.0,
    'prestige': 2.0,
}
BASE_PRICE = {
    'merit': 100,       # 功勋（个人功绩）
    'sect': 60,         # 门派兑换（佳绩）
    'matters': 120,     # 续卷
}


def _tier(v):
    """商品档位 1..3（按 viewtype：面具/挂饰/武学/宝箱 比普通道具贵）。"""
    return {0: 1, 1: 2, 2: 2, 3: 3, 4: 2}.get(_int(v, 0), 1)


def price_of(gid, shop, unit=None):
    """一件商品在这个商店里的真价格。

    优先 `storeItem.buyPrice`（她表里写的真价）× 商店系数；没有价就按档位基数推，
    并在 note 里标明是推算的，绝不当成"官方定价"。
    """
    info = _info(gid)
    base = info['buyPrice']
    if base > 0:
        mult = SHOP_MULT.get(shop)
        if mult:
            return max(1, int(round(base * mult)))
        b = BASE_PRICE.get(shop, 100)
        return max(1, b * _tier(info['viewtype']))
    b = BASE_PRICE.get(shop, 100)
    return max(1, b * _tier(info['viewtype']))


def discount_of(gid):
    """折扣：她表里没写折扣字段，只有 `storeItem` 有价的才给"黑市九折"。

    返回 1（无折）或 0.9 —— `YuanBaoPayLayer:setImageShow` 只认 "0.9"/"0.8"/"0.6"。
    """
    info = _info(gid)
    if info['buyPrice'] <= 0:
        return 1
    return 0.9 if (_int(gid, 0) % 3 == 0) else 1


# ===========================================================================
# 状态（只存"商店状态"，钱和物品一律走 items_currency）
# ===========================================================================
def _st(ctx):
    st = ctx.load_json(STATE, {})
    if not isinstance(st, dict):
        st = {}
    for k, v in (('order_seq', 0), ('orders', {}), ('merit', {}), ('sect', {}),
                 ('mask', {}), ('npc_records', {}), ('purchased', {}),
                 ('storage_boxes', {})):
        st.setdefault(k, v)
    if not isinstance(st['orders'], dict):
        st['orders'] = {}
    if not isinstance(st['storage_boxes'], dict):
        st['storage_boxes'] = {}
    return st


def _save(ctx, st):
    ctx.save_json(STATE, st)
    return st


def _uid(ctx):
    # ★ 统一角色账：权威 userid（原实现读请求头 userid/uuid，落成 '248475'/'local'）
    import fz_api.role_data as _rd
    return _rd.uid(ctx)


def _game_day(now=None):
    """05:00 游戏日（统一走 `fz_api.gametime`）。"""
    import fz_api.gametime as _gt
    return _gt.game_day(now)


def _game_week(now=None):
    """周一 05:00 游戏周（统一走 `fz_api.gametime`）。"""
    import fz_api.gametime as _gt
    return _gt.game_week(now)


def _cur(ctx, kind):
    """读货币 —— 走 `items_currency`，不在这里另存一份钱。"""
    try:
        import fz_api.items_currency as ic
        v = ic.get_currency(ctx, kind)
        if v:
            return v
    except Exception:                           # noqa: BLE001
        pass
    try:
        import fz_api.items_currency as ic
        return ic.get_currency(ctx, kind)
    except Exception:                           # noqa: BLE001
        return 0


def _E(tag):
    """`echoed` 流水引用（客户端会把服务端余额写回角色档）。"""
    import fz_api.wallet as _W
    return _W.echoed_ref(tag)


def _S(tag):
    """`silent` 流水引用（服务端扣了、客户端不回写）。"""
    import fz_api.wallet as _W
    return _W.silent_ref(tag)


def _SH(kind, tag):
    """MapBagLayer 那套 UI：`money/gold/mingbi/...` 关窗会写回角色档（回声）；
    `yuanbao/meiyu/deadCurrency` 被 `connectUserData` 明确跳过（静默）。"""
    return _S(tag) if str(kind) in ('yuanbao', 'meiyu', 'deadCurrency') else _E(tag)


def _spend_cur(ctx, kind, n, ref=''):
    """扣货币；不够返回 False（一点都不扣）。

    ★ 2026-11-15（同类风险收口）：`ref` 决定对账怎么理解这笔服务端变动 ——
      `_E()` = 客户端会回声（对账时从本地增量里减掉），`_S()` = 不回写（只排除
      出并发改动）。每个调用点按自己的客户端契约传，别用一把默认值糊过去。
    """
    try:
        import fz_api.items_currency as ic
        return ic.add_currency(ctx, kind, -abs(int(n)), ref=ref) is not None
    except Exception:                           # noqa: BLE001
        return False


def _add_cur(ctx, kind, n, ref=''):
    try:
        import fz_api.items_currency as ic
        return ic.add_currency(ctx, kind, int(n), ref=ref)
    except Exception:                           # noqa: BLE001
        return None


def _grant(ctx, gid, n=1):
    """真发货：按 `itemId` 进背包（走 `items_currency`）。

    ★ 不能只靠 `_info(gid)`：那是在 `shoplist["Sheet1"]` 里找键，
      而**商城 11 件与礼包都不在 shoplist 里**（遁地符/艾香/渡元丹…）。
      传给 `_info` 的 `dundifu` 会查不到 ⇒ `key` 为空 ⇒ `add_count('', n)`
      ⇒ 静默不发货（本轮实测踩到：元宝扣了、`items_state.json` 里没有 dundifu）。
      所以先按传入的 `itemId` 直接发，再退回 `_info` 的键。
    """
    try:
        import fz_api.items_currency as ic
        n = abs(int(n))
        # ① 传入的就是她表里的 itemId（商城/礼包都属这类）⇒ 直接发
        r = ic.add_count(ctx, gid, n)
        if r:
            return r
        # ② 退回 shoplist 的键（老路径）
        info = _info(gid)
        for _k in (info.get('key'), info.get('itemId')):
            if _k:
                r = ic.add_count(ctx, _k, n)
                if r:
                    return r
        return None
    except Exception as e:                      # noqa: BLE001
        try:
            ctx.log('[商城] 发货失败 %s x%d：%s' % (gid, n, e))
        except Exception:                       # noqa: BLE001
            pass
        return None


def _sell(ctx, gid, n=1):
    try:
        import fz_api.items_currency as ic
        info = _info(gid)
        return ic.spend(ctx, info['key'], abs(int(n))) or \
            ic.spend(ctx, info['itemId'], abs(int(n)))
    except Exception:                           # noqa: BLE001
        return False


def _order_id(ctx, st, prefix='shop'):
    st['order_seq'] = _int(st.get('order_seq'), 0) + 1
    oid = 'FZ%s%s%d' % (prefix, _uid(ctx)[:8], st['order_seq'])
    st['orders'][oid] = {'t': int(time.time()), 'user': _uid(ctx), 'prefix': prefix}
    # 只留最近 200 条，别把状态文件撑爆
    if len(st['orders']) > 200:
        for k in sorted(st['orders'], key=lambda x: _int(st['orders'][x].get('t'), 0))[:100]:
            st['orders'].pop(k, None)
    return oid


def _new_order(ctx, st, prefix='shop'):
    oid = _order_id(ctx, st, prefix)
    _save(ctx, st)
    return oid


def _remember_tx(st, trans_id, **receipt):
    """记下客户端交易号 → 成功回执，丢响应重试时原样回放、不重复扣款。"""
    if not trans_id:
        return
    txs = st.setdefault('transactions', {})
    txs[trans_id] = dict(receipt, t=int(time.time()))
    if len(txs) > 200:
        for k in sorted(txs, key=lambda x: _int(txs[x].get('t'), 0))[:len(txs) - 200]:
            txs.pop(k, None)


def _currency_body(unit, name, num):
    """`currencyList` 元素 —— 她读 `v.unit` / `v.name` / `v.num`（`BlackStore.lua:706-715`）。"""
    return {'unit': unit, 'name': name, 'num': int(num)}


def _cname(kind):
    try:
        import fz_api.items_currency as ic
        n = ic.currency_name(kind)
        if n:
            return n
    except Exception:                           # noqa: BLE001
        pass
    return kind


# ===========================================================================
# 黑市
# ===========================================================================
# 黑市货架：能进背包的真道具 + 能卖的（`storeItem` 有价），确定性抽 12 件
def _black_pool():
    return _cat(T_ITEM, T_SPECIAL, T_ATTR, T_SERVER_ITEM, need_price=True)


def _mingbi_pool():
    # 冥币商人卖"贵东西"：面具/挂饰/武学这一档
    return _cat(T_ITEM, view=(1, 2, 3))


def _ep_black_market_store(ctx, st):
    pool = _black_pool()
    keys = _pick('black-%s' % _uid(ctx), pool, 12)
    lst = []
    for k in keys:
        info = _info(k)
        lst.append({
            'id': _int(k, 0),
            'itemId': info['itemId'],
            'count': 1,
            'name': info['name'],
            'price': price_of(k, 'black'),
            'priceUnit': YUANBAO,
            'discount': discount_of(k),
        })
    cl = [
        _currency_body(MONEY, _cname(MONEY), _cur(ctx, MONEY)),
        _currency_body(YUANBAO, _cname(YUANBAO), _cur(ctx, YUANBAO)),
        _currency_body(MINGBI, _cname(MINGBI), _cur(ctx, MINGBI)),
    ]
    return ctx.ok({
        'status': 'OPEN',
        'list': lst,
        'currencyList': cl,
    }, '★ 黑市货架 %d 件（%s 表真道具，价取 storeItem.buyPrice×2）' % (len(lst), 'shoplist'))


def _ep_buy_black_goods(ctx, st):
    tx = _s(ctx.param('client_trans_id') or ctx.param('trans_id')
            or ctx.param('transId'))
    old = st.setdefault('transactions', {}).get(tx) if tx else None
    if isinstance(old, dict) and isinstance(old.get('result'), dict):
        return ctx.ok(old['result'], '★ 黑市重复交易 %s：回放上次结果' % tx)
    # ★ 先吃 `body_obj`（真客户端是 JSON），`ctx.param` 的 key=value 兜底只对明文探针有用
    raw = ctx.body_obj.get('goodsInfo')
    if raw is None:
        raw = ctx.param('goodsInfo')
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            raw = []
    if not isinstance(raw, list):
        raw = []
    bought, paid = [], {}
    # ★ 2026-11-25（接口审计 SS-06）：先整单校验/算总价，再逐件扣发；
    #   以前第 N 件余额不足时前 N-1 件已扣已发、客户端整单按失败处理。
    plan = []
    total_all = 0
    for g in raw:
        if not isinstance(g, dict):
            continue
        key = _key_of(g.get('itemId') or g.get('id'))
        if key not in goods():
            return ctx.fail('商品不存在：%s' % _s(g.get('itemId')), '★ 黑市：id 不在 shoplist（她只认表键）')
        n = max(1, _int(g.get('number'), 1))
        unit = YUANBAO
        _up = _s(g.get('priceUnit'))
        if _up and _up != unit:
            ctx.log('★ 黑市：客户端上报 priceUnit=%s 与服务端 %s 不一致 ⇒ 按服务端扣'
                    % (_up, unit))
        price = price_of(key, 'black')
        plan.append((key, n, price, unit))
        total_all += price * n
    if not plan:
        return ctx.fail('没有选任何商品', '★ 黑市：上行 goodsInfo 为空')
    if _cur(ctx, YUANBAO) < total_all:
        return ctx.fail('您的%s不足' % _cname(YUANBAO),
                        '★ 黑市：整单需要 %d %s，当前 %d'
                        % (total_all, YUANBAO, _cur(ctx, YUANBAO)))
    for key, n, price, unit in plan:
        total = price * n
        if not _spend_cur(ctx, unit, total, ref=_S('blackstore')):
            return ctx.fail('您的%s不足' % _cname(unit),
                            '★ 黑市：%s 需要 %d 不够' % (unit, total))
        paid[unit] = paid.get(unit, 0) + total
        _grant(ctx, key, n)
        bought.append({'itemId': _info(key)['itemId'], 'number': n,
                       'price': price, 'priceUnit': unit,
                       'id': _int(key, 0), 'name': _info(key)['name']})
    if tx:
        _remember_tx(st, tx, result={'goodsList': bought})
        _save(ctx, st)
    return ctx.ok({'goodsList': bought}, '★ 黑市成交 %d 种（真扣货币 + 真发货）' % len(bought))


# ===========================================================================
# 冥币商人
# ===========================================================================
def _ep_get_mingbi_list(ctx, st):
    pool = _mingbi_pool()
    keys = _pick('mingbi-%s' % _uid(ctx), pool, 8)
    lst = [{'itemId': _info(k)['itemId'], 'id': _int(k, 0),
            'name': _info(k)['name'], 'price': price_of(k, 'black')} for k in keys]
    cnt = _cur(ctx, MINGBI)
    return ctx.ok({'status': 'OPEN', 'list': lst, 'count': cnt},
                  '★ 冥币商人 %d 件（shoplist 面具/挂饰/武学档）；冥币余额 %d' % (len(lst), cnt))


def _ep_buy_mingbi_goods(ctx, st):
    gid = ctx.param('id')
    key = _key_of(gid)
    if key not in goods():
        return ctx.fail('商品不存在', '★ 冥币购买：id 不在 shoplist')
    price = price_of(key, 'black')
    if not _spend_cur(ctx, MINGBI, price, ref=_E('mingbi')):
        return ctx.fail('冥币不足', '★ 冥币购买：需要 %d' % price)
    _grant(ctx, key, 1)
    return ctx.ok({'id': _int(key, 0), 'itemId': _info(key)['itemId'], 'price': price},
                  '★ 冥币购买 %s（-%d 冥币）' % (_info(key)['name'], price))


# ===========================================================================
# 功勋（功绩）商店 —— `get_sect_merit_store` 的货架落盘，`get_merit_goods` 领奖
# ===========================================================================
MERIT_ITEMS = 8
MERIT_BUY_LIMIT = 30
MERIT_REFRESH_COST = 100
MERIT_REFRESH_LIMIT = 3


def _merchant_data():
    """`ARCHIVE/game-data` 导出的官方货架/师门配置（同 `content_fill.merchant_data`）。"""
    try:
        import fz_api.content_fill as _cf
        return _cf.merchant_data()
    except Exception:                          # noqa: BLE001
        return {}


def _family_good(key):
    return (_merchant_data().get('family_goods') or {}).get(_s(key)) or {}


def _merit_cfg():
    cfgs = _merchant_data().get('merit_store') or {}
    if not isinstance(cfgs, dict) or not cfgs:
        return {}
    return cfgs


def _merit_level():
    """官方功绩商店按师门建筑「商店」等级取档；私服没有建筑等级就用最高档。"""
    cfgs = _merit_cfg()
    try:
        return str(max(int(k) for k in cfgs))
    except Exception:                          # noqa: BLE001
        return '104'


def _merit_pick(seed):
    """按官方 `meritStoreConfig[档位].quantity`（货架组 → 数量）抽本周货。"""
    cfg = _merit_cfg().get(_merit_level()) or {}
    by_shelf = {}
    for key, good in (_merchant_data().get('family_goods') or {}).items():
        if not isinstance(good, dict):
            continue
        by_shelf.setdefault(str(good.get('shelf')), []).append(_s(key))
    picks = []
    for pair in (cfg.get('quantity') or []):
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        group, count = _s(pair[0]), max(0, _int(pair[1]))
        # 官方 `quantity` 的组号 → `family/goodsShelfConfig` 的 `goodsshelf` 组；
        # 抽出来的是**商品条目 id**（1..404），不是 shoplist 键。
        pool = list(by_shelf.get(group) or [])
        picks.extend(_pick('merit-%s-%s' % (seed, group), pool, count))
    # 去重（同一商品可能出现在两个组）
    seen = set()
    out = []
    for k in picks:
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def _meet_threshold(ctx, conditions):
    """官方门槛 `[["sgbpoint",45]]`（累计昌盛度/佳绩/声望）。"""
    for cond in (conditions or []):
        if not isinstance(cond, (list, tuple)) or len(cond) < 2:
            continue
        key = _s(cond[0])
        need = _int(cond[1])
        mapped = {'sdonate': DONATE, 'donate': DONATE,
                  'srenown': RENOWN, 'renown': RENOWN,
                  'sgbpoint': SGBPOINT, 'gbpoint': GBPOINT}.get(key)
        if mapped is None:
            # `classlevel`（师门名衔）等私服没有独立账的条件：不谎报未解锁，
            # 由真正扣费/库存兜住（官方讲解：这类门槛只影响能否点击）。
            continue
        if _int(_cur(ctx, mapped)) < need:
            return False
    return True


def _merit_rows(ctx, st):
    """官方功绩商店货架（`family/meritStoreConfig` + `family/goodsShelfConfig`）。

    2026-12-09：以前从 shoplist 随机抽 `MERIT_ITEMS` 件、价格按 `price_of` 推算；
    现在用 ARCHIVE 里的官方组货（保留每周刷新/限购/两步领取的客户端契约）。
    """
    m = st.setdefault('merit', {})
    now = int(time.time())
    week = _game_week(now)
    if _int(m.get('week'), -1) != week or not isinstance(m.get('keys'), list) \
            or not m.get('keys'):
        m['week'] = week
        m['shoplv'] = _merit_level()
        m['keys'] = _merit_pick('week-%s' % week)
        m['stock'] = {}
        m['bought'] = 0
        m['purchased'] = {}
        _save(ctx, st)
    keys = [k for k in (m.get('keys') or []) if _family_good(k)]
    rows = []
    purchased = m.get('purchased') if isinstance(m.get('purchased'), dict) else {}
    for k in keys:
        good = _family_good(k)
        info = _info(good.get('itemId'))
        stock = _int((m.get('stock') or {}).get(k), _int(good.get('stock'), 1))
        # 0=可购买、1=已购待领取、2=售罄（客户端 `ReputationStore` 契约）
        state = 1 if _int(purchased.get(k), 0) > 0 else (2 if stock <= 0 else 0)
        rows.append({
            'id': _int(k, 0),
            'goods': _family_reward_obj(good),
            'state': state,
            'stock': stock,
            'price': _int(good.get('price'), price_of(k, 'merit')),
            'thresholdText': _s(good.get('thresholdText')),
            'origPrice': _int(good.get('price'), price_of(k, 'merit')),
            'icon': info['icon'],
            'name': info['name'],
        })
    return rows


def _reward_obj(gid, n=1):
    """`data.goods` 对象 —— `ReputationStore.lua:174-185` 读 `goods.type/id/number/name/icon`。

    `type`：1=物品（走 `addItemCount`）2=属性（走 `addAttr`）。按她表里的 `itype` 定：
    3（CLIENT_ATTR）才是属性，其余都是物品。
    """
    info = _info(gid)
    it = info['itype']
    if it == T_ATTR:
        return {'type': 2, 'id': _attr_key_of(gid), 'number': n,
                'name': info['name'], 'icon': info['icon']}
    return {'type': 1, 'id': info['itemId'], 'number': n,
            'name': info['name'], 'icon': info['icon']}


def _family_reward_obj(good):
    """官方 `family/goodsShelfConfig` 行的客户端 `goods` 对象（条目 id 不在 shoplist）。"""
    qty = max(1, _int((good or {}).get('quantity'), 1))
    info = _info((good or {}).get('itemId'))
    if info['itype'] == T_ATTR:
        return {'type': 2, 'id': info['itemId'], 'number': qty,
                'name': info['name'], 'icon': info['icon']}
    return {'type': 1, 'id': info['itemId'], 'number': qty,
            'name': info['name'], 'icon': info['icon']}


def _attr_key_of(gid):
    """商品表 `itype==3`（CLIENT_ATTR）的 `itemId` 就是她的属性名。"""
    return _info(gid)['itemId'] or ''


def _ep_get_sect_merit_store(ctx, st):
    m = st.setdefault('merit', {})
    refresh = _s(ctx.param('isRefresh') or ctx.param('is_refresh'))
    if refresh in ('Y', 'y', '1', 'true'):
        # ★ 2026-11-25（接口审计 SS-09）：以前 isRefresh 被完全忽略，
        #   客户端显示花 100 元宝刷新，实际不扣费也不换货。
        week = _game_week()
        if _int(m.get('refresh_week'), -1) != week:
            m['refresh_week'] = week
            m['refresh_times'] = 0
        if _int(m.get('refresh_times'), 0) >= MERIT_REFRESH_LIMIT:
            return ctx.fail('本周刷新次数已达上限', '★ 功勋商店：刷新 %d/%d'
                            % (_int(m.get('refresh_times'), 0), MERIT_REFRESH_LIMIT),
                            errcode=1)
        if _cur(ctx, YUANBAO) < MERIT_REFRESH_COST:
            return ctx.fail('元宝不足，刷新需要 %d 元宝' % MERIT_REFRESH_COST,
                            '★ 功勋商店刷新：元宝不足', errcode=1)
        if not _spend_cur(ctx, YUANBAO, MERIT_REFRESH_COST, ref=_S('merit_refresh')):
            return ctx.fail('元宝不足', '★ 功勋商店刷新：扣款失败', errcode=1)
        m['refresh_times'] = _int(m.get('refresh_times'), 0) + 1
        m['week'] = week
        m['shoplv'] = _merit_level()
        m['keys'] = _merit_pick('week-%s-%d' % (week, int(time.time())))
        m['stock'] = {}
        m['bought'] = 0
        m['purchased'] = {}
        _save(ctx, st)
    rows = _merit_rows(ctx, st)
    bought = _int(m.get('bought'), 0)
    cfg = _merit_cfg().get(_merit_level()) or {}
    buy_limit = _int(cfg.get('purchaseCount'), MERIT_BUY_LIMIT)
    refresh_cost = _int(cfg.get('refresh'), MERIT_REFRESH_COST)
    return ctx.ok({
        'buyTimes': bought,
        'buyLimit': buy_limit,
        'refreshCost': refresh_cost,
        'list': rows,
    }, '★ 功勋商店 %d 件（官方货架档 %s，按周刷新，限购 %d 次）'
       % (len(rows), _merit_level(), buy_limit))


def _find_merit_row(ctx, st, gid):
    """按**官方商品条目 id**找功勋货架行（她上行 `id` 可能是数也可能是串）。"""
    key = _s(gid)
    for r in _merit_rows(ctx, st):
        if _s(r['id']) == key:
            return r
    return None


def _ep_buy_merit_goods(ctx, st):
    gid = ctx.param('id')
    if gid in (None, ''):
        return ctx.fail('参数错误', '★ 功勋购买：上行缺 id')
    key = _s(gid)
    good = _family_good(key)
    if not good:
        return ctx.fail('商品不存在', '★ 功勋购买：id 不在官方功绩货架')
    m = st.setdefault('merit', {})
    rows = _merit_rows(ctx, st)                  # 确保本周货架/库存已落盘
    keys = [k for k in (m.get('keys') or []) if _family_good(k)]
    if key not in keys:
        return ctx.fail('该商品不在本周货架上', '★ 功勋购买：%s 不在本周 keys' % key)
    cfg = _merit_cfg().get(_merit_level()) or {}
    buy_limit = _int(cfg.get('purchaseCount'), MERIT_BUY_LIMIT)
    if _int(m.get('bought'), 0) >= buy_limit:
        return ctx.fail('本周购买次数已达上限', '★ 功勋购买：已达 %d 次上限' % buy_limit)
    stock = _int((m.get('stock') or {}).get(key), _int(good.get('stock'), 1))
    if stock <= 0:
        return ctx.fail('该商品已售罄', '★ 功勋购买：%s 库存 0' % key)
    if not _meet_threshold(ctx, good.get('threshold')):
        return ctx.fail('该商品尚未达成购买条件，无法购买',
                        '★ 功勋购买：%s 门槛未达 %s' % (key, good.get('thresholdText')))
    price = _int(good.get('price'), price_of(key, 'merit'))
    if not _spend_cur(ctx, REPUTATION, price, ref=_S('merit')):
        return ctx.fail('个人功绩不足', '★ 功勋购买：需要 %d 个人功绩' % price)
    m.setdefault('stock', {})[key] = stock - 1
    m['bought'] = _int(m.get('bought'), 0) + 1
    # ★ 2026-11-25（接口审计 SS-05）：购买只扣功绩 + 记 purchased，不再
    #   直接 `_grant` 到服务端 `items_state`（那份账不投影到客户端背包）。
    #   客户端点“领取”时 `get_merit_goods` 回 goods，本地 addItemCount 才入包。
    m.setdefault('purchased', {})[key] = _int(m.get('purchased', {}).get(key), 0) + 1
    _save(ctx, st)
    return ctx.ok({'reputation': _cur(ctx, REPUTATION),
                   'state': 1, 'msg': '购买成功，请点击领取'},
                  '★ 功勋购买 %s（-%d 个人功绩，本周第 %d 次，待领取）'
                  % (_info(key)['name'], price, m['bought']))


def _ep_get_merit_goods(ctx, st):
    """功勋商店"领取"（她买了之后点领取/邮件发放）。

    `ReputationStore.lua:113-136`：读 `data.goods`（对象）+ `data.dataVer` + `data.msg`，
    然后本地 `addItemCount(goods.id, goods.number)`。
    """
    gid = ctx.param('id')
    key = _s(gid)
    good = _family_good(key)
    if not good:
        return ctx.fail('商品不存在', '★ 功勋领取：id 不在官方功绩货架')
    n = max(1, _int(ctx.param('num'), 1))
    m = st.setdefault('merit', {})
    have = _int((m.get('purchased') or {}).get(key), 0)
    if have < n:
        return ctx.fail('没有可领取的购买记录',
                        '★ 功勋领取：%s 已购 %d < 请求 %d' % (key, have, n), errcode=1)
    m['purchased'][key] = have - n
    _save(ctx, st)
    goods_obj = _family_reward_obj(good)
    msg = ''
    return ctx.ok({
        'goods': goods_obj,
        'msg': msg,
        'currencyVersion': _int(ctx.param('currencyVersion'), 1),
    }, '★ 功勋领取 %s×%d（真发货）'
       % (_info(good.get('itemId'))['name'], goods_obj.get('number')))


# ===========================================================================
# 门派兑换商店（消耗佳绩 / 资历 / 昌盛度换门派奖励）
# ===========================================================================
SECT_ITEMS = 8
SECT_COST_KEYS = (DONATE, RENOWN, GBPOINT, SGBPOINT)


def _sect_seed(ctx):
    """门派的真实来源是她上行给的门派 id。"""
    return _s(ctx.param('familyId') or ctx.args[0] if ctx.args else ctx.param('familyId') or 'sect')


def _sect_pool():
    return _cat(T_ITEM, T_SPECIAL, T_SERVER_ITEM)


def _sect_currencies(ctx):
    """`FamilyExchangeStore.lua:105-115`：`currencies` 元素读 `v.id` / `v.count`，
    中文名她自己用 `getCHAttrName(v.id)` 补，所以只要 id 和数量。"""
    out = []
    for k in SECT_COST_KEYS:
        n = _cur(ctx, k)
        # ★ 2026-11-25（接口审计 SS-01）：客户端货币栏读 `v.number`
        #   （`FamilyExchangeStorePresenter.lua:57`），以前只给 count ⇒
        #   `v.name.."："..v.number` 拼接 nil，面板打不开。
        out.append({'id': k, 'count': n, 'number': n, 'name': _cname(k)})
    return out


def _exchange_cfg():
    return (_merchant_data().get('exchange_store') or {})


def _ep_get_sect_exchangeStore(ctx, st):
    """门派兑换商店 —— 官方 `family/exchangeStoreConfig.json`。

    2026-12-09：以前从 shoplist 随机抽 8 件、价格 `price_of` 推算；
    官方是**货币兑货币**（如 8 佳绩 → 3 昌盛度），库存/门槛都在配置里。
    """
    fam = _s(ctx.param('familyId')) or 'sect'
    book = st.setdefault('sect', {})
    week = _game_week()
    node = book.get(fam)
    if not isinstance(node, dict) or _int(node.get('week'), -1) != week:
        node = {'week': week, 'purchased': {}}
        book[fam] = node
        _save(ctx, st)
    purchased = node.get('purchased') if isinstance(node.get('purchased'), dict) else {}
    rows = []
    for key, cfg in sorted(_exchange_cfg().items(), key=lambda kv: _int(kv[0])):
        if not isinstance(cfg, dict):
            continue
        stock = _int(cfg.get('stock'), 0) - _int(purchased.get(key), 0)
        unlocked = _meet_threshold(ctx, cfg.get('unlock'))
        resource = cfg.get('goods') or ['', 0]
        donate = cfg.get('cost') or ['', 0]
        rows.append({
            'id': _int(cfg.get('id') or key, 0),
            'state': 1 if (unlocked and stock > 0) else (0 if not unlocked else 2),
            'stock': max(0, stock),
            'price': _int(donate[1], 0),
            'goods': {'id': _s(resource[0]), 'number': _int(resource[1], 0),
                      'name': _cname(_s(resource[0]))},
            'cost': {'id': _s(donate[0]), 'number': _int(donate[1], 0)},
            'unlockConditionText': _s(cfg.get('unlockText')),
            'origPrice': _int(donate[1], 0),
        })
    return ctx.ok({'currencies': _sect_currencies(ctx), 'list': rows},
                  '★ 门派兑换商店 %d 件（官方 exchangeStoreConfig，门派 %s）'
                  % (len(rows), fam))


def _ep_buy_sect_exchangeGoods(ctx, st):
    fam = _s(ctx.param('familyId')) or 'sect'
    key = _s(ctx.param('id'))
    cfg = _exchange_cfg().get(key)
    if not isinstance(cfg, dict):
        for k, v in _exchange_cfg().items():
            if _s((v or {}).get('id')) == key:
                cfg, key = v, k
                break
    if not isinstance(cfg, dict):
        return ctx.fail('商品不存在', '★ 门派兑换：id 不在官方 exchangeStoreConfig')

    book = st.setdefault('sect', {})
    week = _game_week()
    node = book.get(fam)
    if not isinstance(node, dict):
        node = {'week': week, 'purchased': {}}
        book[fam] = node
    purchased = node.setdefault('purchased', {})
    stock = _int(cfg.get('stock'), 0) - _int(purchased.get(key), 0)
    if stock <= 0:
        return ctx.fail('该奖励已兑换光了，请下周再次兑换',
                        '★ 门派兑换：%s 库存 0' % key)
    if not _meet_threshold(ctx, cfg.get('unlock')):
        return ctx.fail('该兑换商品尚未解锁，无法兑换',
                        '★ 门派兑换：%s 门槛未达 %s' % (key, cfg.get('unlockText')))

    donate = cfg.get('cost') or ['', 0]
    resource = cfg.get('goods') or ['', 0]
    if not _spend_cur(ctx, _s(donate[0]), _int(donate[1], 0), ref=_S('sect_exchange')):
        return ctx.fail('%s不足' % _cname(_s(donate[0])),
                        '★ 门派兑换：需要 %d %s' % (_int(donate[1], 0), donate[0]))
    _add_cur(ctx, _s(resource[0]), _int(resource[1], 0), ref=_S('sect_exchange_gain'))
    purchased[key] = _int(purchased.get(key), 0) + 1
    node['week'] = week
    _save(ctx, st)
    return ctx.ok({
        'goods': {'id': _s(resource[0]), 'number': _int(resource[1], 0),
                  'name': _cname(_s(resource[0]))},
        _s(donate[0]): _cur(ctx, _s(donate[0])),
        _s(resource[0]): _cur(ctx, _s(resource[0])),
        'msg': '兑换成功',
    }, '★ 门派兑换 %s → %s×%d（- %d %s）'
        % (_cname(_s(resource[0])), _cname(_s(resource[0])), _int(resource[1], 0),
           _int(donate[1], 0), _cname(_s(donate[0]))))

def _trader_pool():
    """游商卖的东西：她 `storeItem`（商城物品）里有真价的那批，`Chapman.lua:116-127`
    会读 `is_buy_time` / `price2` / `priceUnit2` 做"买几次后涨价"。"""
    return _cat(T_ITEM, T_SPECIAL, T_ATTR, T_SERVER_ITEM, T_CURRENCY, need_price=True)


def _farmer_rows(ctx, st, npc):
    """老农货架行 —— 形态与游商行一致，`Chapman.lua:109-131` 才认得。

    `is_buy='Y'` ⇒ 她本地把 `count` 设成 999（种子/绿肥是消耗品，本就该无限买）。
    `is_buy_time` 给足（999）⇒ 不会触发 `price2` 涨价分支（`Chapman.lua:116-124`）。
    """
    rows = []
    for i, iid in enumerate(farmer_shelf(npc)):
        it = farmer_item(iid)
        if not it:
            continue
        rows.append({
            'id': i + 1,
            'itemId': it['itemId'],
            'count': 1,
            'name': it['name'],
            'dsc': it['dsc'],
            'unit': it['unit'],
            'price': it['buyPrice'],
            'priceUnit': it['priceUnit'],
            'is_buy': 'Y',
            'is_buy_time': 999,
            'price2': it['buyPrice'],
            'priceUnit2': it['priceUnit'],
            'time': 999,
        })
    return rows


def _trader_rows(ctx, st, npc):
    # ★ 老农走固定货架（种子+绿肥），不参与游商那套随机抽签
    if _s(npc) in FARMER_NPCS:
        return _farmer_rows(ctx, st, npc)
    t = st.setdefault('trader', {})
    now = int(time.time())
    day = _game_day(now)
    node = t.get(npc)
    if not isinstance(node, dict) or _int(node.get('day'), -1) != day:
        node = {'day': day,
                'keys': _pick('trader-%s-%d' % (npc, day), _trader_pool(), TRADER_ITEMS),
                'time': {}}
        t[npc] = node
        _save(ctx, st)
    rows = []
    for k in [x for x in (node.get('keys') or []) if x in goods()]:
        info = _info(k)
        base = price_of(k, 'trader')
        left = _int((node.get('time') or {}).get(k), 1)
        # `Chapman.lua:116-124`：is_buy_time<=0 时价格换成 price2/priceUnit2
        rows.append({
            'id': _int(k, 0),
            'itemId': info['itemId'],
            'count': 1,
            'name': info['name'],
            'price': base,
            'priceUnit': info['priceUnit'] if info['buyPrice'] > 0 else YUANBAO,
            'is_buy': 'Y' if _int(k, 0) % 4 == 0 else 'N',   # "Y" ⇒ 她设 count=999（无限买）
            'is_buy_time': max(0, left),
            'price2': base + max(1, base // 5),
            'priceUnit2': YUANBAO,
            'time': left,
        })
    return rows


def _ep_trader_store(ctx, st):
    npc = _s(ctx.args[0]) if ctx.args else _s(ctx.param('npcId') or ctx.param('npc_id'))
    if not npc:
        return ctx.fail('缺少商人 id', '★ 游商：URL 没给 npcId')
    rows = _trader_rows(ctx, st, npc)
    return ctx.ok({'list': rows, 'yuanbao': _cur(ctx, YUANBAO)},
                  '★ 游商 %s：%d 件（shoplist+storeItem 真价×2）' % (npc, len(rows)))


def _ep_buy_trader_goods(ctx, st):
    npc = _s(ctx.param('npc_id') or ctx.param('npcId'))
    gid = ctx.param('itemId')
    # ★ 老农：种子/绿肥不在 shoplist，走她自己物品表的真价
    if npc in FARMER_NPCS:
        iid = _s(gid)
        it = farmer_item(iid)
        if not it or iid not in farmer_shelf(npc):
            return ctx.fail('这件货不在老农的货架上。',
                            '★ 老农购买：%s 不在 %s 货架' % (iid, npc))
        unit, price = it['priceUnit'], it['buyPrice']
        if not _spend_cur(ctx, unit, price, ref=_SH('trader')):
            return ctx.fail('您的%s不足' % _cname(unit),
                            '★ 老农购买：需要 %d %s' % (price, unit))
        _grant(ctx, iid, 1)
        return ctx.ok({'itemId': it['itemId'], 'price': price, 'priceUnit': unit,
                       'npc_id': npc, 'unit': it['unit']},
                      '★ 老农购买 %s（-%d %s）' % (it['name'], price, _cname(unit)))
    key = _key_of(gid)
    if key not in goods():
        return ctx.fail('商品不存在', '★ 游商购买：itemId 不在 shoplist')
    info = _info(key)
    unit = info['priceUnit'] if info['buyPrice'] > 0 else YUANBAO
    price = price_of(key, 'trader')
    if not _spend_cur(ctx, unit, price, ref=_SH('trader')):
        return ctx.fail('您的%s不足' % _cname(unit), '★ 游商购买：需要 %d %s' % (price, unit))
    _grant(ctx, key, 1)
    node = (st.get('trader') or {}).get(npc) or {}
    if isinstance(node.get('time'), dict) and key in node['time']:
        node['time'][key] = max(0, _int(node['time'][key], 1) - 1)
    _save(ctx, st)
    return ctx.ok({'itemId': info['itemId'], 'price': price, 'priceUnit': unit,
                   'npc_id': npc}, '★ 游商购买 %s（-%d %s）' % (info['name'], price, _cname(unit)))


def _ep_del_buy_npc_time(ctx, st):
    """`del_buy_npc_time`：碎银购买后把 NPC 的购买次数 -1（`MapBagLayer.lua:1839-1900`）。

    她本地已经扣过碎银了；服务端这里按她上行的 `voucher_num` 记次数，不再重复扣钱。
    """
    npc = _s(ctx.param('npc_id') or ctx.param('npcId'))
    key = _key_of(ctx.param('itemId'))
    n = max(0, _int(ctx.param('voucher_num'), 0))
    node = (st.get('trader') or {}).get(npc)
    if isinstance(node, dict) and isinstance(node.get('time'), dict) and key in node['time']:
        node['time'][key] = max(0, _int(node['time'][key], 1) - max(1, n))
    _save(ctx, st)
    return ctx.ok({'npc_id': npc, 'itemId': _info(key)['itemId'], 'count': n},
                  '★ 游商购买次数 -%d（%s / %s）' % (max(1, n), npc, key))


# ===========================================================================
# 续卷商店（`matters_shop_info` / `buy_matters`）
# ===========================================================================
MATTERS_ITEMS = 6
#: 续卷商店每日刷新上限/价格。官方配置不在客户端包里；取保守值：
#: 每日 3 次、免费刷新（`yuanbao_num` 只用于展示，不再把余额当价格）。
MATTERS_REFRESH_LIMIT = 3
MATTERS_REFRESH_COST = 0


def _matters_pool():
    """续卷（技能突破道具）：`skill/breakThroughItems.lua` 只有 id/name/dsc；
    真正的商品键按 `itemId` 反查 shoplist。

    ★ 2026-11-25（接口审计 SS-02）：以前先 `_cat(T_ITEM,T_SPECIAL)` 再按
      itemId 前缀过滤；这 12 件突破道具的 itype 是 5/7/10，`_cat(1,2)` 永远
      不含 ⇒ 池恒空、回退普通商品 ⇒ 客户端 `getBreakThroughItem(id)` assert。
      现在直接在全部商品里按 itemId 前缀找。
    """
    out = []
    for k in goods():
        if _s(_info(k)['itemId']).startswith(('skillUpItem', 'skillpage', 'glcz')):
            out.append(k)
    return out


def _ep_matters_shop_info(ctx, st):
    typ = _int(ctx.param('type'), 1)
    m = st.setdefault('matters', {})
    now = int(time.time())
    day = _game_day(now)
    if _int(m.get('refresh_day'), -1) != day:
        m['refresh_day'] = day
        m['refresh_times'] = 0
    if typ == 2:
        # ★ 2026-11-25（接口审计 SS-02）：type=2 才是“刷新”。以前用同日
        #   固定 seed，既不换货也不计次；isRefreshLimit 还恒为 true。
        if _int(m.get('refresh_times'), 0) < MATTERS_REFRESH_LIMIT:
            m['refresh_times'] = _int(m.get('refresh_times'), 0) + 1
            m['keys'] = _pick('matters-%d-%d' % (day, now),
                              _matters_pool(), MATTERS_ITEMS)
            m['day'] = day
            _save(ctx, st)
    elif _int(m.get('day'), -1) != day or not m.get('keys'):
        m['day'] = day
        m['keys'] = _pick('matters-%d' % day, _matters_pool(), MATTERS_ITEMS)
        _save(ctx, st)
    goods_list = []
    for k in [x for x in (m.get('keys') or []) if x in goods()]:
        info = _info(k)
        goods_list.append({
            'key': k,
            'num': 1,
            'price': price_of(k, 'matters'),
            'id': info['itemId'],
            'name': info['name'],
        })
    # `XuJuanStore.lua:115-121`：matters_list 元素读 `id` 与 `num`（`getBreakThroughItem(id)`）
    matters_list = [{'id': g['id'], 'num': 1} for g in goods_list]
    refresh_limit = _int(m.get('refresh_times'), 0) >= MATTERS_REFRESH_LIMIT
    return ctx.ok({
        # 客户端把 yuanbao_num 当“本次刷新花费”展示；不能给钱包余额。
        'yuanbao_num': MATTERS_REFRESH_COST,
        'currency_number': _cur(ctx, GONGXIANDIAN),
        'currency_name': _cname(GONGXIANDIAN),
        'isRefreshLimit': refresh_limit,
        'matters_list': matters_list,
        'goods_list': goods_list,
        'currencyVersion': _int(ctx.param('currencyVersion'), 1),
    }, '★ 续卷商店 type=%d：%d 件（今日刷新 %d/%d）'
        % (typ, len(goods_list), _int(m.get('refresh_times'), 0), MATTERS_REFRESH_LIMIT))


def _ep_buy_matters(ctx, st):
    gid = ctx.param('goodsKey') or ctx.param('id')
    key = _key_of(gid)
    if key not in goods():
        return ctx.fail('商品不存在', '★ 续卷购买：goodsKey 不在 shoplist')
    # ★ 2026-11-25（接口审计 SS-02）：只允许当日货架上的 6 件；以前任何
    #   shoplist 商品都可按续卷价买入。
    m = st.setdefault('matters', {})
    shelf = [_s(x) for x in (m.get('keys') or []) if x in goods()]
    if key not in shelf:
        return ctx.fail('该商品不在今日货架上',
                        '★ 续卷购买：%s 不在当日 %d 件货架' % (key, len(shelf)))
    info = _info(key)
    price = price_of(key, 'matters')
    unit = GONGXIANDIAN
    if not _spend_cur(ctx, unit, price, ref=_S('matters')):
        return ctx.fail('%s不足' % _cname(unit),
                        '★ 续卷购买：需要 %d %s' % (price, _cname(unit)))
    _grant(ctx, key, 1)
    # ★ 2026-11-25（接口审计 SS-02）：客户端购买回调只弹 name，不 addItemCount；
    #   补系统邮件，避免“扣了贡献点但背包没有”。
    if info['itype'] != T_ATTR:
        try:
            import fz_api.mailbox as _mb
            _mb.add_system_mail(ctx, '续卷商店', '您购买的物品已送达。', [(key, 1)])
        except Exception as _e:                    # noqa: BLE001
            ctx.log('续卷购买发邮件失败：%s' % _e)
    return ctx.ok({
        'reward': {'id': info['itemId'], 'num': 1, 'name': info['name']},
        'currencyVersion': _int(ctx.param('currencyVersion'), 1),
        'msg': '购买成功，物品已发送到邮箱',
    }, '★ 续卷购买 %s（-%d %s，邮件送达）'
        % (info['name'], price, _cname(unit)))


# ===========================================================================
# 声望商店（师门声望商人，货币 = 师门贡献点 / 江湖美誉）
# ===========================================================================
PRESTIGE_ITEMS = 8
PRESTIGE_REFRESH_COST = 50


def _prestige_pool():
    return _cat(T_ITEM, T_SPECIAL, T_SERVER_ITEM)


def _ep_get_prestige_goods(ctx, st):
    npc = _s(ctx.param('npc_id') or ctx.param('npcId')) or 'shengwang01'
    is_refresh = _s(ctx.param('is_refresh'))
    p = st.setdefault('prestige', {})
    now = int(time.time())
    day = _game_day(now)
    rotate = 1 if is_refresh in ('Y', 'y', '1', 'true') else 0
    node = p.get(npc)
    refreshed_cost = 0
    if rotate or not isinstance(node, dict) or _int(node.get('day'), -1) != day \
            or not node.get('keys'):
        if rotate:
            # 真刷新：扣元宝（她 `MapBagLayer.lua:1540-1544` 读 `data.remove` 弹"消耗 X 元宝"）
            cost = PRESTIGE_REFRESH_COST
            if not _spend_cur(ctx, YUANBAO, cost, ref=_S('prestige_refresh')):
                return ctx.fail('元宝不足', '★ 声望商人刷新：需要 %d 元宝' % cost)
            refreshed_cost = cost
        node = {'day': day,
                'keys': _pick('prestige-%s-%d' % (npc, day), _prestige_pool(),
                              PRESTIGE_ITEMS, rotate=rotate)}
        p[npc] = node
        _save(ctx, st)
    rows = []
    for k in [x for x in (node.get('keys') or []) if x in goods()]:
        info = _info(k)
        rows.append({
            'itemId': info['itemId'],
            'id': _int(k, 0),
            'name': info['name'],
            'price': price_of(k, 'prestige'),
            'unit': GONGXIANDIAN,
            # `Chapman.lua:490` 读 `v.needSw`，`MapBagLayer.lua:2143` 拿它跟当前声望比
            'needSw': (_int(k, 0) % 4) * 200,
        })
    return ctx.ok({
        'list': rows,
        'point': _cur(ctx, GONGXIANDIAN),
        'unit': GONGXIANDIAN,
        'shengwang': _cur(ctx, REPUTATION),
        'title': 0,
        'next_yuanbao': PRESTIGE_REFRESH_COST,
        'remove': refreshed_cost,
    }, '★ 声望商店 %s：%d 件（needSw 为需求声望，货币=师门贡献点）%s'
       % (npc, len(rows), '（本次为刷新，-%d 元宝）' % refreshed_cost if refreshed_cost else ''))


def _ep_buy_prestige_goods(ctx, st):
    gid = ctx.param('itemId')
    key = _key_of(gid)
    if key not in goods():
        return ctx.fail('商品不存在', '★ 声望购买：itemId 不在 shoplist')
    info = _info(key)
    # 她 `MapBagLayer.lua:2118-2164` 里货币是 gongxiandian，有唯一头衔打 7.5 折
    price = price_of(key, 'prestige')
    if not _spend_cur(ctx, GONGXIANDIAN, price, ref=_S('prestige')):
        return ctx.fail('师门贡献点不足', '★ 声望购买：需要 %d' % price)
    _grant(ctx, key, 1)
    return ctx.ok({'itemId': info['itemId'], 'price': price, 'unit': GONGXIANDIAN},
                  '★ 声望购买 %s（-%d 师门贡献点）' % (info['name'], price))


# ===========================================================================
# NPC 买卖（`buy_npc_goods` = 多币种 NPC 商人购买）
# ===========================================================================
def _ep_buy_npc_goods(ctx, st):
    """多币种 NPC 商人购买（`HttpManager.lua:2274`）。

    她客户端 = `NpcMapBagLayer`，买完本地加物品、本地扣货币；服务端要真扣真发。
    上行 `{client_trans_id,itemId,npc_id,couponsId}`。
    """
    raw_id = _s(ctx.param('itemId'))
    npc = _s(ctx.param('npc_id') or ctx.param('npcId'))
    # ★★ 2026-10-24（商人身份配货）：**货架行是唯一结算真源**，先查货架再谈 shoplist。
    #   身份货架上的货（城市家具商的家园家具、门派商的本派残页）在货架上
    #   带着各自的价与币种（家具@银票 / 残页@武学心得）；其中**家具根本不在
    #   shoplist** —— 旧的"先查 shoplist"会把整柜家具判成"商品不存在"。
    try:
        import fz_api.content_fill as _cf
        _row = _cf.npc_shelf_row(ctx, npc, raw_id)
    except Exception as _qe:                        # noqa: BLE001
        _row = None
        ctx.log('[商城] 取市侩货架行失败，退回 shoplist 自算：%s' % _qe)
    if isinstance(_row, dict) and _num(_row.get('price'), 0) > 0:
        unit = _s(_row.get('unit')) or 'money'
        price = _num(_row.get('price'))
        gid = _s(_row.get('itemId')) or raw_id
        if not _spend_cur(ctx, unit, price, ref=_SH('npc_old')):
            return ctx.fail('您的%s不足' % _cname(unit),
                            '★ NPC 购买：需要 %d %s' % (price, unit))
        _grant(ctx, gid, 1)
        return ctx.ok({'itemId': gid, 'price': price, 'priceUnit': unit,
                       'npc_id': npc},
                      '★ NPC 商人购买 %s（-%d %s）'
                      % (_s(_row.get('name')) or gid, price, _cname(unit)))
    key = _key_of(raw_id)
    if key not in goods():
        return ctx.fail('商品不存在', '★ NPC 购买：itemId 不在 shoplist')
    info = _info(key)
    # ★★ 2026-10-21：价格与币种必须**取货架上那一行**（见 `content_fill.npc_quote`）——
    #   原来用商品自身的 `priceUnit` + `price_of(key,'trader')` 重算，
    #   与 `get_npc_store_list` 展示的 `price`/`unit` 对不上 ⇒ 买不了。
    unit = info['priceUnit'] if info['buyPrice'] > 0 else YUANBAO
    price = price_of(key, 'trader')
    try:
        import fz_api.content_fill as _cf
        _q_price, _q_unit = _cf.npc_quote(ctx, npc, info['itemId'])
        if _q_price > 0:
            price, unit = _q_price, (_q_unit or unit)
    except Exception as _qe:                        # noqa: BLE001
        ctx.log('[商城] 取市侩货架报价失败，退回自算：%s' % _qe)
    if not _spend_cur(ctx, unit, price, ref=_SH('npc_old')):
        return ctx.fail('您的%s不足' % _cname(unit), '★ NPC 购买：需要 %d %s' % (price, unit))
    _grant(ctx, key, 1)
    return ctx.ok({'itemId': info['itemId'], 'price': price, 'priceUnit': unit,
                   'npc_id': npc},
                  '★ NPC 商人购买 %s（-%d %s）' % (info['name'], price, _cname(unit)))


# ===========================================================================
# 储物箱（藏物箱商人）
# ===========================================================================
def _boxes():
    """`familylist["储物箱"]` 的 13 个箱子，按 `addCapacity` 升序。"""
    b = storage_boxes()
    rows = [v for v in b.values() if isinstance(v, dict)]
    rows.sort(key=lambda v: _int(v.get('addCapacity'), 0))
    return rows


def _box_price(box):
    """箱子价：她表里**没有**价（只有 addCapacity/grade）。
    按容量线性推：40 × addCapacity × (1 + grade)，钱单位=银票（`CkChapman.lua:8-11`
    的 `PRICE_UINIT_NAME` 只有 money/yinpiao，且 `setSellerUnit` 默认 "yinpiao"）。"""
    return max(1, 40 * _int(box.get('addCapacity'), 1) * (1 + _int(box.get('grade'), 0)))


def _box_cap(box):
    iid = _s(((box or {}).get('extra') or {}).get('itemId'))
    return _int((storage_boxes().get(iid) or {}).get('addCapacity'), 0)


def _norm_boxes(raw):
    out = []
    used = set()
    for i, b in enumerate(raw if isinstance(raw, list) else []):
        if not isinstance(b, dict):
            continue
        iid = _s((b.get('extra') or {}).get('itemId') or b.get('itemId'))
        if not iid or iid not in storage_boxes():
            continue
        bid = _int(b.get('id'), i + 1)
        while bid in used:
            bid += 1
        used.add(bid)
        out.append({'id': bid, 'extra': {'itemId': iid},
                    'update_time': _int(b.get('update_time'), int(time.time()))})
    return out


def _boxes_of(st, uid):
    rows = st.get('storage_boxes')
    if not isinstance(rows, dict):
        return []
    return _norm_boxes(rows.get(_s(uid)))


def _save_boxes(ctx, st, uid, boxes):
    rows = st.get('storage_boxes')
    if not isinstance(rows, dict):
        rows = {}
    rows[_s(uid)] = boxes
    st['storage_boxes'] = rows
    _save(ctx, st)


def _sync_ck_limit(ctx, boxes):
    """把 `ckLimit` 抬到 `baseCkLimit + 箱子容量`；只增不减。

    ★ 2026-10-26：以前 `get_storage_box` 固定返回前 6 档箱子，`buy_storage_box`
      只扣钱、不记持有；客户端本地把 `ckLimit` 加一加，重登后箱子列表又变回前 6 档。
      现在持有列表落 `shop_store_state.json`，容量按实际箱子重算：
        · 只抬不降（不覆盖 GM 扩容/仓库等级）；
        · `baseCkLimit` 缺失时按 30 兜底；
        · 箱子被替换成更大的，`max` 自然取到新值。
    """
    try:
        import fz_api.role_data as RD
        p = RD.canonical_path()
        with open(p, encoding='utf-8') as f:
            doc = json.load(f)
        if isinstance(doc, dict):
            doc = [doc, {}]
        if not isinstance(doc, list) or not doc or not isinstance(doc[0], dict):
            return 0
        role = doc[0]
        base = _int(role.get('baseCkLimit'), 30) or 30
        bonus = sum(_box_cap(b) for b in boxes if isinstance(b, dict))
        cur = _int(role.get('ckLimit'), base)
        target = max(cur, base + bonus)
        if target != cur:
            role['ckLimit'] = target
            RD.write_json_atomic(p, doc)
        return target
    except Exception:                                      # noqa: BLE001
        return 0


def _ep_get_storage_box(ctx, st):
    uid = _s(_uid(ctx))
    boxes = _boxes_of(st, uid)
    _save_boxes(ctx, st, uid, boxes)
    ck_limit = _sync_ck_limit(ctx, boxes)
    rows = []
    for b in _boxes():
        rows.append({
            'itemId': _s(b.get('id')),
            'unit': 'yinpiao',
            'price': _box_price(b),
            'countNum': 1,
            'name': _s(b.get('name')),
            'dsc': _s(b.get('dsc')),
            'addCapacity': _int(b.get('addCapacity'), 0),
        })
    return ctx.ok({
        'storage': boxes,
        'point': _cur(ctx, 'yinpiao'),
        'list': rows,
        'unit': 'yinpiao',
        'ck_limit': ck_limit,
    }, '★ 储物箱：在售 %d 个，持有 %d 个（ckLimit=%s）'
       % (len(rows), len(boxes), ck_limit))


def _ep_buy_storage_box(ctx, st):
    tx = _s(ctx.param('client_trans_id') or ctx.param('trans_id')
            or ctx.param('transId'))
    old_tx = st.setdefault('transactions', {}).get(tx) if tx else None
    if isinstance(old_tx, dict) and isinstance(old_tx.get('result'), dict):
        return ctx.ok(old_tx['result'], '★ 储物箱重复交易 %s：回放上次结果' % tx)
    iid = _s(ctx.param('itemId'))
    box = storage_boxes().get(iid)
    if not isinstance(box, dict):
        return ctx.fail('没有这个储物箱', '★ 买储物箱：itemId 不在 familylist["储物箱"]')
    uid = _s(_uid(ctx))
    boxes = _boxes_of(st, uid)

    fid = _s(ctx.param('fid')).strip()
    replace_idx = None
    if fid not in ('', '0'):
        for idx, b in enumerate(boxes):
            if _s(b.get('id')) == fid:
                replace_idx = idx
                break
        if replace_idx is None:
            return ctx.fail('要替换的储物箱不存在',
                            '★ 买储物箱：fid=%s 不在持有列表' % fid)

    cap = _int(box.get('addCapacity'), 0)
    if replace_idx is None:
        if len(boxes) >= HAS_MAX_STORAGE_BOX:
            return ctx.fail('最多只能拥有 %d 个储物箱' % HAS_MAX_STORAGE_BOX,
                            '★ 买储物箱：已满 %d 个' % HAS_MAX_STORAGE_BOX)
        new_id = max([_int(b.get('id'), 0) for b in boxes] + [0]) + 1
        target = {'id': new_id, 'extra': {'itemId': iid},
                  'update_time': int(time.time())}
    else:
        old = boxes[replace_idx]
        old_cap = _box_cap(old)
        if cap < old_cap:
            return ctx.fail('只能替换容量更大的储物箱',
                            '★ 买储物箱：%s(%d) < 旧箱(%d)' % (iid, cap, old_cap))
        target = {'id': _int(old.get('id'), replace_idx + 1),
                  'extra': {'itemId': iid}, 'update_time': int(time.time())}

    unit = 'yinpiao'
    price = _box_price(box)
    if not _spend_cur(ctx, unit, price, ref=_S('storagebox')):
        return ctx.fail('%s不足' % _cname(unit),
                        '★ 买储物箱：需要 %d %s' % (price, _cname(unit)))

    if replace_idx is None:
        boxes.append(target)
    else:
        boxes[replace_idx] = target
    _save_boxes(ctx, st, uid, boxes)
    ck_limit = _sync_ck_limit(ctx, boxes)
    data = {
        'remove_point': price,
        'total_point': _cur(ctx, unit),
        'storage_box': target,
        'storage': boxes,
        'ck_limit': ck_limit,
    }
    if tx:
        _remember_tx(st, tx, result=data)
        _save(ctx, st)
    return ctx.ok(data, '★ 买储物箱 %s（-%d %s，容量 +%d，ckLimit=%s）'
                  % (_s(box.get('name')), price, _cname(unit),
                     _int(box.get('addCapacity'), 0), ck_limit))


# ===========================================================================
# 面具材料（制作组商人买材料，`buy_mask_piece_2`）
# ===========================================================================
def _ep_buy_mask_piece_2(ctx, st):
    gid = _s(ctx.param('id') or ctx.param('itemId'))
    if gid not in CAILIAO:
        return ctx.fail('商品不存在', '★ 买面具材料：id 不在 ZhiZuoZu 的 cailiao200_01..28')
    price = price_of(_key_of(gid), 'trader')
    if not _spend_cur(ctx, MEIYU, price, ref=_S('maskpiece')):
        return ctx.fail('江湖美誉不足', '★ 买面具材料：需要 %d 江湖美誉' % price)
    _grant(ctx, _key_of(gid), 1)
    return ctx.ok({'itemId': gid, 'id': _int(ctx.param('order_id'), 0)},
                  '★ 买面具材料 %s（-%d 江湖美誉）' % (gid, price))


# ===========================================================================
# 藏衣阁 / 悬兵洞（`get_ckitems_list`）
# ===========================================================================
def _ep_get_ckitems_list(ctx, st):
    """`{ckname,ver}` → `{ver, list:[{itemId,total,update_time}]}`。

    `CangYiGeModel.lua:45` 读 `data.ver`，`:80-97` 读 `item_data.itemId/total/update_time`。
    仓库明细的真身在 `items_currency` 的 `items_state.json["ck"][ckname]`
    （`beput_ckitems` / `outgoing_ckitems` 写的），这里**不另存一份**，只做
    商品表键 → `itemId` 的转换。
    """
    ckname = _s(ctx.param('ckname') or ctx.param('ckName')) or 'shenbing'
    box = {}
    try:
        import fz_api.items_currency as ic
        box = (ic._load(ctx).get('ck') or {}).get(ckname) or {}
    except Exception:                           # noqa: BLE001
        box = {}
    items = box.get('items') if isinstance(box.get('items'), dict) else {}
    item_details = box.get('itemInfo') if isinstance(box.get('itemInfo'), dict) else {}
    rows = []
    for k, n in items.items():
        info = _info(k)
        row = {'itemId': info['itemId'], 'total': _int(n, 1),
               'update_time': _int(box.get('update_time'), int(time.time()))}
        detail = item_details.get(k)
        if isinstance(detail, dict) and detail:
            row['info'] = detail
        rows.append(row)
    # `BlackStore.lua:526-529` 只读 `v.itemId`；`CangYiGeModel.lua:88` 还会比 `total`
    return ctx.ok({'ver': _int(box.get('ver'), 1), 'list': rows},
                  '★ %s 仓库（items_state.json["ck"]）：%d 件' % (ckname, len(rows)))


# ===========================================================================
# 订单 / 支付
# ===========================================================================
def _ep_get_buy_order_id(ctx, st):
    """`TransCheck:getTransIdFromWeb`（`:27-33`）拿通用订单号，读 `data.order_id`。"""
    oid = _new_order(ctx, st, 'buy')
    return ctx.ok({'order_id': oid}, '★ 通用订单号 %s' % oid)


def _ep_get_order_id(ctx, st):
    """`get_order_id/<orderType>` —— `Order.lua:16-31` 读 `data.order_id`。

    orderType：1=首充（上行 `{key=1}`）2=累计充值（上行 `{key=金额}`）。
    """
    typ = _s(ctx.args[0]) if ctx.args else _s(ctx.param('orderType')) or '1'
    oid = _new_order(ctx, st, 'ord%s' % typ)
    rec = st['orders'].get(oid) or {}
    rec['type'] = typ
    rec['info'] = {k: v for k, v in (ctx.body_obj or {}).items()
                   if isinstance(v, (str, int, float, bool))}
    st['orders'][oid] = rec
    _save(ctx, st)
    return ctx.ok({'order_id': oid}, '★ 订单号 %s（orderType=%s）' % (oid, typ))


def _ep_rollback_order_status(ctx, st):
    """`rollback_order_status/<orderType>` —— `Order.lua:142-172` 只看 errcode。"""
    typ = _s(ctx.args[0]) if ctx.args else '1'
    oid = _s(ctx.param('order_id')) or _s(ctx.param('orderid'))
    st['orders'].pop(oid, None)
    _save(ctx, st)
    return ctx.ok({'order_id': oid, 'orderType': typ},
                  '★ 回滚订单 %s（orderType=%s）' % (oid or '-', typ))


def _ep_get_reward_2(ctx, st):
    """`get_reward_2/<rType>` —— 名士每日福利真实入账。

    客户端 `YueKaLayer:fuLiFunc` 把 `exp/pot/money/items` 放进 `TransCheck`，
    由客户端自己加；但 `title_receive_per_day` 里的 **yuanbao/meiyu/yinpiao**
    客户端 `getYueKaReward()` **没有处理**（只认 exp/pot/money/attr/items）。
    旧服务端也只核销订单、不入账 ⇒ 面板写着元宝+100/美誉+5，钱包始终不变。
    这里按官方内容层补发这四类货币，并用 `trans_id` 做幂等。
    `rType != 1` 保留原来的订单核销语义。
    """
    oid = _s(ctx.param('trans_id') or ctx.param('order_id'))
    rtype = _int(ctx.args[0] if ctx.args else ctx.param('rType'), 1)
    if rtype != 1:
        if oid and oid in st.get('orders', {}):
            st['orders'].pop(oid, None)
            _save(ctx, st)
            return ctx.ok({'trans_id': oid}, '★ 补发奖励（订单 %s 已核销）' % oid)
        return ctx.ok({'trans_id': oid, 'state': 7},
                      '★ 补发奖励：服务端没有订单 %s 的记录（按她 errcode=7 语义回 0）' % (oid or '-'))

    # 名士福利只对有效身份发放；客户端已经过期时不该再补领。
    try:
        _until = int(float((privilege_expired(ctx) or {}).get('yueka_expired_time') or 0))
    except Exception:                              # noqa: BLE001
        _until = 0
    if _until <= int(time.time()):
        return ctx.fail('江湖名士身份已过期，无法领取今日福利',
                        '★ 名士福利：未拥有/已过期（到期 %s）' % _until, errcode=1)
    claims = st.setdefault('privilege_daily', {})
    if not isinstance(claims, dict):
        claims = st['privilege_daily'] = {}
    if oid and oid in claims:
        return ctx.ok(dict(claims[oid]), '★ 名士福利重试：%s（不重复发放）' % oid)
    # ★ 2026-11-25（接口审计 SS-07）：除了 trans_id 幂等，还要按角色+游戏日
    #   只发一次；客户端每次点击都会生成新 trans_id，正常连点即可无限领取。
    day = _game_day()
    daily = st.setdefault('privilege_daily_day', {})
    if not isinstance(daily, dict):
        daily = st['privilege_daily_day'] = {}
    if daily.get('day') != day:
        daily.clear()
        daily['day'] = day
    if daily.get('claimed'):
        return ctx.fail('今日福利已领取，请明日再来',
                        '★ 名士福利：%s 已领取（同一游戏日只发一次）' % day,
                        errcode=1)

    off = _official_jhms_desc()
    per = (off.get('title_receive_per_day') or {}) if isinstance(off, dict) else {}
    amounts = {
        'yuanbao': _int(per.get('yuanbao'), 0),
        'money': _int(per.get('money'), 0),
        'meiyu': _int(per.get('meiyu'), 0),
        'yinpiao': _int(per.get('yinpiao'), 0),
    }
    # 介绍文本明确「每日可领取100银票（家园开启后）」；官方内容层这里是 0，
    # 按文本补足，且只在客户端传 is_homeland=1 时发。
    if _int(ctx.param('is_homeland'), 0) and amounts['yinpiao'] <= 0:
        amounts['yinpiao'] = 100
    granted = {}
    for kind, n in amounts.items():
        if n <= 0:
            continue
        # money 客户端会回写角色档（echoed）；yuanbao/meiyu/yinpiao 不回写（silent）。
        ref = _E('yueka') if kind == 'money' else _S('yueka')
        left = _add_cur(ctx, kind, n, ref=ref)
        if left is None:
            return ctx.fail('名士福利入账失败：%s' % kind,
                            '★ 名士福利：%s 入账失败（未写钱包）' % kind, errcode=1)
        granted[kind] = {'value': n, 'count': _int(left)}
    payload = {'trans_id': oid, 'state': 0, 'granted': granted}
    if oid:
        claims[oid] = payload
        if len(claims) > 120:
            for old in list(claims)[:-120]:
                claims.pop(old, None)
    daily['claimed'] = 1
    _save(ctx, st)
    return ctx.ok(payload, '★ 名士每日福利：%s'
                  % (', '.join('%s+%d' % (k, v['value']) for k, v in granted.items()) or '无货币'))


def recharge_products():
    """内容层里的**官方充值商店**（`data/content/recharge.json`）。

    官方 `get_applestore_list` 实测（2026-10-21）给了 4 档：
        一袋元宝 +100  6元   com.mkjump.mud.product1
        一盒元宝 +320  18元  product2
        鳌拜的私房钱 +1080 60元 product3
        秦王的宝藏 +3200 168元 product4
    之前我们回 `store_status=CLOSED`（因为"商品表在官方服务端、客户端里没有"）——
    现在抓到了，直接用。
    """
    try:
        import fz_api.store as _ST
        d = _ST.get_content('recharge')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_applestore_list')
        data = (ep or {}).get('payload', {}).get('data')
        if isinstance(data, dict) and data.get('list'):
            return data
    except Exception:                              # noqa: BLE001
        pass
    return {}


def _ep_applestore_list(ctx, st):
    """充值商店列表（`PayLayer:initProducts`）。"""
    off = recharge_products()
    if off:
        d = dict(off)
        d.setdefault('store_status', 'OPEN')
        d.setdefault('title', '元宝充值')
        return ctx.ok(d, '★ 充值商店（官方内容层）：%d 档' % len(d.get('list') or []))
    return ctx.ok({
        'store_status': 'CLOSED', 'list': [],
        'discount': {'1': 1, '2': 1, '3': 1, '4': 1},
        'title': '元宝充值', 'time': '', 'errmsg': '充值商店已关闭',
    }, '充值商店：未找到官方内容层，按"已关闭"回')


#: 充值产品键 → 该键开通的特权（`(state_key, 天数)`）。
#:
#: 客户端发的是**应用商店的产品号**（`HttpManager:checkPaySign(key)` 的 body `{key=...}`）：
#:   · `com.mkjump.mud.product5`      —— 江湖名士（官方 `get_jhms_desc.product_id`）
#:   · `com.mkjump.fzjha.product119`  —— 名士之约 / 百段阁（`MingShiZhiYue.lua:26`、`BaiDuanGe.lua:26`）
#:   · `com.mkjump.fzjha.product124`  —— 江湖雅士（`YaShiLayer.lua:116`）
#: `product104`(卿云宝阁) / `product105`(梨园艺馆) 是基金类活动，不开特权，仅放行。
PAY_KEY_PRIVILEGE = {
    'com.mkjump.mud.product5': ('yueka', 30),
    'com.mkjump.fzjha.product119': ('yueka', 30),
    'com.mkjump.fzjha.product124': ('yashi', 30),
}


def _grant_privilege_days(ctx, state_key, days):
    """给当前账号的某类特权 +N 天（写 `data/users/<uuid>/privilege.json`）。"""
    import fz_api.store as _ST
    u = _ST.load_user(ctx, 'privilege', {})
    now = int(time.time())
    slot = u.setdefault(state_key, {})
    cur = _int(slot.get('expire_at'), 0)
    slot['expire_at'] = max(now, cur) + int(days) * 86400
    slot['source'] = 'check_pay_sign'
    _ST.save_user(ctx, 'privilege', u, note='grant %s +%dd' % (state_key, days))
    # ★ 申请雅士时**同时补发兑换额度**（客户端没有发放接口，见 misc_extra.grant_yashi_point）
    if state_key == 'yashi':
        try:
            import fz_api.misc_extra as _ME
            _n = _ME.YASHI_SEED_POINT * max(1, int(days) // 30 or 1)
            _ME.grant_yashi_point(ctx, _n)
            _ME.set_yashi_expiry(ctx, slot['expire_at'])
        except Exception as _e:                    # noqa: BLE001
            try:
                ctx.log('[雅士] 补发额度失败：%s' % _e)
            except Exception:                      # noqa: BLE001
                pass
    return slot['expire_at']


def _ep_check_pay_sign(ctx, st):
    """`check_pay_sign` —— 充值校验。

    ★★ 2026-10-21 用户决策：**「充值接口默认同意直接短路掉」**。
      原版语义是：服务端拿应用商店的订单签名核验后才允许下单，客户端随后走
      `IosPurchase_SetCallback` 等计费 SDK 回调。私服没有计费 SDK，
      那个回调**永远不会触发** ⇒ 客户端会停在「正在充值,请稍后」。
      所以这里不再"只放行不发放"，而是**当场把对应的特权开到账上**再回 errcode 0：
        · 玩家点「申请」后，即使对话框不自动关，重开面板也能看到身份已生效；
        · 服务端状态是权威的，不依赖客户端那次永远不来的回调。
      **不扣任何货币**（充值本身是模拟的）。
    """
    key = _s(ctx.param('key'))
    if not key:
        return ctx.fail('参数错误', '★ 支付校验：上行缺 key', errcode=1)
    act = _s(ctx.param('activity_id'))
    hit = PAY_KEY_PRIVILEGE.get(key)
    if hit:
        state_key, days = hit
        try:
            exp = _grant_privilege_days(ctx, state_key, days)
            return ctx.ok({'key': key, 'activity_id': act, 'privilege': state_key,
                           'expired_time': exp, 'days': days},
                          '★ 充值短路：%s 已开通 +%d 天（到 %s），未扣费'
                          % (state_key, days,
                             time.strftime('%Y-%m-%d', time.localtime(exp))))
        except Exception as e:                     # noqa: BLE001
            ctx.log('[充值] 开通特权失败：%s' % e)
            return ctx.fail('开通失败', '★ 充值短路：写特权账本失败 %s' % e, errcode=1)
    # ★★ 充值短路（元宝包）：官方 4 档 `com.mkjump.mud.product1..4`。
    #   客户端在 IAP 回调里做 `PopText("成功购买，元宝 + N")` + `getYuanBao`，
    #   私服没有 IAP ⇒ 回调不来 ⇒ 元宝永远不到账。
    #   ⇒ 服务端在这里**当场把元宝加上**，客户端重开/刷新就能看到余额变化。
    for _pr in (recharge_products().get('list') or []):
        if _s(_pr.get('key')) == key:
            _n = _int(_pr.get('yuanbao'), 0)
            if _n <= 0:
                break
            try:
                _after = _add_cur(ctx, YUANBAO, _n, ref=_E('recharge'))
                return ctx.ok({'key': key, 'yuanbao': _n, 'balance': _after,
                               'name': _pr.get('name'), 'real_price': _pr.get('real_price')},
                              '★ 充值短路：%s +%d 元宝（余额 %s），未真实扣费'
                              % (_pr.get('name') or key, _n, _after))
            except Exception as _e:                # noqa: BLE001
                ctx.log('[充值] 加元宝失败：%s' % _e)
            break

    # 未映射的产品键（基金类 104/105 等）：**仍然回 errcode=1**。
    # 因为这些键背后没有我们能"当场兑现"的服务端状态，回 0 只会让客户端弹一个
    # 不可取消的「正在充值」框然后永远等 IAP —— 那比明确报错更糟。
    return ctx.fail('该充值项暂未开放', '★ check_pay_sign：key=%s 未映射到任何特权，'
                                       '按防死锁策略回 errcode=1' % key[:32], errcode=1)


def _goods_payload(ctx, gid):
    """`get_goods` / `get_goods_2` 的应答体。

    `YuanBaoPayLayer.lua:90-100` 逐字段读：`name`（`..` 拼串）/`price`（`*number`）/
    `dsc1`/`dsc2`（`.."\n"..`）/`icon`/`itemId`/`share`/`discount`。
    `discount` 走 `switch(tostring(flag), {["0.9"]=..})`，给 1 = 无折扣图。
    """
    info = _info(gid)
    # 价：优先她表的 buyPrice，其次黑市价
    price = info['buyPrice'] or price_of(gid, 'trader')
    dsc = info['dsc'] or ''
    return {
        'id': _int(info['key'], 0),
        'itemId': info['itemId'],
        'name': info['name'],
        'price': price,
        'dsc1': dsc,
        'dsc2': '',
        'icon': info['icon'],
        'share': '',
        'discount': 1,
        'number': 1,
        'itype': info['itype'],
        'type': info['viewtype'],
        'unit': info['unit'],
    }


# ===========================================================================
# ★ 「关卡」页签卖的是**卷**（`volume_N`），不是 `shoplist` 里的商品。
#   权威表：`res/script/newmap/map/world.lua` —— `{id=volume_N, name=卷名, includeMap="fbA;fbB;…"}`。
#   客户端资源里**没有卷的价**（原版在服务端），下面这 6 个价取自**老板给的原版截图**
#   （声震武林卷100 / 柳玄风卷上200 / 柳玄风卷下150 / 章作之卷150 / 折掌镇海卷100 / 藏锋破阵卷100），
#   是真数据不是编的。其余卷（鹊起无名卷/八方风雨卷/门派卷/家园卷/活动卷）不上架。
#   买下 = 真扣元宝 + 记进 `st['volumes']`（解锁记录），副本能不能进由那份记录说了算。
VOLUME_PRICE = {
    'volume_2': ('声震武林卷', 100, 'fb11;fb12;fb13;fb14;fb15;fb16;fb17;fb18;fb19;fb20'),
    'volume_3': ('柳玄风卷上', 200, 'fb21;fb22;fb23;fb24;fb25;fb26;fb27;fb28;fb29;fb30'),
    'volume_4': ('柳玄风卷下', 150, 'fb31;fb32;fb33;fb34;fb35'),
    'volume_5': ('章作之卷', 150, 'fb36;fb37;fb38;fb39;fb40'),
    'volume_6': ('折掌镇海卷', 100, 'fb41;fb42;fb43;fb44;fb45'),
    'volume_7': ('藏锋破阵卷', 100, 'fb46;fb47;fb48;fb49;fb50'),
}
VOLUME_ICON = 'Image/UI/StoreUI/shujuan1.png'     # 卷没有自己的图，借书卷类的卷轴图

# ---------------------------------------------------------------------------
# ★★ 特权商品（2026-10-03 客户要求：商场里加「江湖名士 / 江湖雅士」的特权兑换）。
#   名士/雅士本质都是**服务端下发的一个到期时间戳**：
#     · 名士 ← `get_store_list_4` 的 `yueka_expired_time`（`StoreLayer:setPanelMingShi`）
#     · 雅士 ← 同应答的 `yashi_expired_time`（`StoreLayer:setButtonYaShi`，藏经阁残页九折）
#   客户端把 `<=0` 当"现在" ⇒ 显示「未获得该身份」；未来时间 = 已拥有（剩余天数）。
#   这是**虚拟商品**（itype=13：客户端只弹"购买成功"，不进背包），
#   买完服务端把到期时间 +30 天，重开商城面板即可看到身份天数变化。
#   · 雅士默认已拥有（L3d 决策：不给老板已有权益做减法），购买 = 续期 30 天；
#   · 名士默认未拥有，购买 = 获得 30 天。
# ===========================================================================
# ★★ 名士 / 雅士 特权商品（2026-10-21 重做）
# ---------------------------------------------------------------------------
# 用户决策：「商城用元宝买**官方雅士道具**」。
#
# 【雅士】官方道具一直都在 —— `res/script/store/shoplist.lua` 的
#   400022-400026 = `monthlycardys1..5`（1/3/5/7/30 天，itype=8 = `SERVER_JIANG_HU_YA_SHI`，
#   icon `Image/UI/StoreUI/yashi.png`）。原来我们自造 `tequan_yashi` 完全没必要。
#
#   价格来源 = 官方 `res/script/HangUpTask/yaShiConfig.lua`（客户端 Lua 无一处引用它
#   ⇒ 它是随包发的**服务端配置**）：
#       1000 → 31天  priceNum 30   priceType 1   （人民币 30 元/月）
#       1001 →  1天  priceNum 1000 priceType 2   ⇒ 1000
#       1002 →  5天  priceNum 5000 priceType 2   ⇒ 5000
#       1003 →  7天  priceNum 7000 priceType 2   ⇒ 7000
#       1004 →  3天  priceNum 2    priceType 3   ⇒ 单位不明，**不上架**（宁缺勿编）
#   `priceType 2` 的三档直接用官方 `priceNum` 当元宝价。
#   30 天那档官方是**人民币 30 元**，私服按 **1 元 = 100 元宝** 折算成 3000 ——
#   ★ 这个换算是**私服自定**，不是官方数值，已在 `price_src` 里标出来。
#
# 【名士】官方**没有**商城物品：原版是月卡付费订阅（`YueKaLayer`，product_id 由服务端下发）。
#   ⇒ 保留 `tequan_mingshi` 这件**私服补充**的虚拟商品（元宝买），并在 `price_src` 标注。
#
# ★ 货架行的 `itype` 必须是 **13**（`Net_NotBatchBuy_Goods`），不能是 8：
#   `monthlycardys*` **不在**任何客户端物品表里（`storeItem` 与 `mapItemAttr` 10 张表全查过），
#   而 `checkCanBuyGoods` 只对 itype 1/11/12/13 跳过 `checkCanBuyThings` ⇒
#   若给 8，`getOneItemByKey` 返回 nil ⇒ 又变成「无法找到该资源」。
#   itype=13 的购买路径 `StoreLayer.lua:528 → __buyNetNotBatchBuyTypeGoods`
#   → `aftreBuyGoodsSuccess` 落 `Net_NotBatchBuy_Goods` 分支 ⇒ **只弹提示、不动背包**，
#   正合"身份是服务端加到期时间"的语义。
PRIVILEGE_GOODS = {
    # —— 江湖雅士（官方道具 monthlycardys1..5，价格取 yaShiConfig.lua）——
    'monthlycardys1': {
        'hide_in_shop': True,
        'name': '江湖雅士(1天)', 'price': 1000, 'days': 1, 'state_key': 'yashi',
        'icon': 'Image/UI/StoreUI/yashi.png', 'price_src': 'official',
        'dsc': '即可获得江湖雅士1天。',
        'dsc2': '雅士专属：藏经阁残页九折、挂机收益 +15%、每日福利额度。'},
    'monthlycardys3': {
        'hide_in_shop': True,
        'name': '江湖雅士(5天)', 'price': 5000, 'days': 5, 'state_key': 'yashi',
        'icon': 'Image/UI/StoreUI/yashi.png', 'price_src': 'official',
        'dsc': '即可获得江湖雅士5天。',
        'dsc2': '雅士专属：藏经阁残页九折、挂机收益 +15%、每日福利额度。'},
    'monthlycardys4': {
        'hide_in_shop': True,
        'name': '江湖雅士(7天)', 'price': 7000, 'days': 7, 'state_key': 'yashi',
        'icon': 'Image/UI/StoreUI/yashi.png', 'price_src': 'official',
        'dsc': '即可获得江湖雅士7天。',
        'dsc2': '雅士专属：藏经阁残页九折、挂机收益 +15%、每日福利额度。'},
    'monthlycardys5': {
        'hide_in_shop': True,
        'name': '江湖雅士(30天)', 'price': 3000, 'days': 30, 'state_key': 'yashi',
        'icon': 'Image/UI/StoreUI/yashi.png', 'price_src': 'converted',
        'dsc': '即可获得江湖雅士30天。',
        'dsc2': '雅士专属：藏经阁残页九折、挂机收益 +15%、每日福利额度。'},
    # —— 江湖名士（官方无商城物品，私服补充）——
    'tequan_mingshi': {
        'name': '江湖名士(30天)', 'price': 3000, 'days': 30, 'state_key': 'yueka',
        'icon': 'Image/UI/StoreUI/mingshi.png', 'price_src': 'private',
        # ★★ 2026-10-21 用户决策：「购买应该是通过名士的**申请**来获得，不应该是礼包」
        #   ⇒ 这件**不在商城上架**（`privilege_shelf_rows` 会跳过它），
        #     名士身份改由 `check_pay_sign`（客户端「申请」按钮）当场开通。
        #     保留这条数据是为了：① 记录价格来源；② 需要时一键恢复上架。
        'hide_in_shop': True,
        'dsc': '购买后立即获得 30 天「江湖名士」身份（重复购买自动顺延）。',
        'dsc2': '名士专属：每日福利、专属称号、专属头像框与聊天颜色、每日补领未领福利。'},
}
PRIVILEGE_DAYS = 30          # 兜底天数（每件自己的 `days` 优先）

# ★ 「限时」页签的礼包 —— 定义见下方 `_LIMIT_PACKS_OFF`（**已下架**，
#   原因与恢复条件写在那里，只有一份数据，别在这里再抄一份）。
PACK_ICON = 'Image/UI/StoreUI/juanzhou1.png'      # 客户端没有礼包图，借卷轴图

# ---------------------------------------------------------------------------
# ★★ 服务型商品（2026-10-24）
#
# 这些 id **只硬编码在客户端 Lua 里**（`PopYuanBaoBuyItemLayer("<id>")`），
# 官方把它们配在**服务端 DB**，客户端资源里一条都没有：
#   `shoplist.lua` 2487 条里搜不到「加工 / 改名 / 快速结束 / 江湖狂欢」任何一个。
# ⇒ `is_known_goods()` 为假 ⇒ `get_goods` / `get_goods_2` 直接 `fail`
#   ⇒ 客户端 `YuanBaoPayLayer` 弹「获得商品数据出错.」，
#     神兵**加工**与**改名**点完就卡在那里（玩家反馈的那条）。
#
# 价格依据（没有一处是拍的）：
#   · 加工 50 元宝 —— 客户端 `JiaGong.lua:101` 的确认文案原文
#     「将消耗50元宝，是否确定？」
#   · 改名 50 元宝 —— 与加工同类的服务价（官方首次免费：`神兵改名` 可传承标记=0 时不走这里），
#     官方 DB 无表可查，取与加工对称值；**若日后拿到原版价格，只改这张表即可**
#   · 快速结束挑战 / 江湖狂欢 —— 同样是纯服务商品，按服务价 50 处理
#
# ★ 这些是**虚拟商品**（`itype`=13 同特权商品：客户端只弹"购买成功"、不进背包），
#   真正扣元宝与生效逻辑在各自的业务接口里。
SERVICE_GOODS = {
    'cundangwei': {
        'name': '存档位', 'price': 300,
        'icon': 'Image/UI/StoreUI/xiangzi.png',
        'dsc1': '购买后开启下一个存档位。',
        'dsc2': '每个存档位可存放一名角色，最多 5 个。',
    },
    'jiagongwupin1': {
        'name': '神兵加工', 'price': 50,
        'icon': 'Image/UI/StoreUI/xiangzi.png',
        'dsc1': '改变神兵的装备、脱下以及外观的文字描述。',
        'dsc2': '加工后外观描述随机重置。',
    },
    'gaimingwupin1': {
        'name': '神兵改名', 'price': 50,
        'icon': 'Image/UI/StoreUI/xiangzi.png',
        'dsc1': '用化金粉抹去兵器上的旧名，重新题字。',
        'dsc2': '首次改名免费，之后每次消耗一份化金粉。',
    },
    'kuaisu_jieshutiaozhan': {
        'name': '快速结束挑战', 'price': 50,
        'icon': 'Image/UI/StoreUI/xiangzi.png',
        'dsc1': '立即结束当前挑战并获得已累积的奖励。',
        'dsc2': '',
    },
    'jianghukuanghuan1': {
        'name': '江湖狂欢', 'price': 50,
        'icon': 'Image/UI/StoreUI/xiangzi.png',
        'dsc1': '开启一次江湖狂欢。',
        'dsc2': '',
    },
}

# ===========================================================================
# ★★ 2026-10-25：拜访商人的**消费型**商品（`bfrw.lua["拜访任务"]` type=消费型，bf*）
# ---------------------------------------------------------------------------
# 拜访任务里的商人会向玩家兜售奇物，`spendType` 是"两种付法"：
#   `money,18000;yuanbao,18` = 碎银 18000 **或** 元宝 18（客户端两个按钮各走一条）。
#   * **元宝**走 `PopYuanBaoBuyItemLayer` → `get_goods_info_2(bf*)` → `buy_goods_3`
#     —— 以前服务端不认识 bf* ⇒ 必报「获得商品数据出错」（元宝购买全坏）。
#   * **碎银**是纯客户端扣减（`VisitTask:ok("碎银")` 本地 `addAttr("money",-x)` +
#     本地发奖），不需要服务端商品。
#   * 配置里**没有银票**（全表 0 处）——支付确认框显示"银票"只是 payMethod 的默认文案。
# 这里把消费型注册成虚拟商品（itype=13）：元宝购买**只扣元宝**，
# 奖励（潜能/经验/碎银/物品）由客户端 `VisitTask:ok("元宝") → getReward` 本地发放
# —— 与官方限时礼包同形态，服务端不重复发货。
_VISIT_ICON = 'Image/UI/StoreUI/xiangzi.png'


def _visit_reward_label(reward):
    """`reward`（如 `pot,7500` / `itemid,ygpill;1`）→ (商品名, 描述尾句)。"""
    parts = _s(reward).split(',')
    kind = parts[0] if parts else ''
    val = parts[1] if len(parts) > 1 else '1'
    if kind == 'pot':
        return '潜能要诀', '购买后可获得 潜能×%s。' % val
    if kind == 'exp':
        return '阅历册', '购买后可获得 经验×%s。' % val
    if kind == 'money':
        return '碎银锦囊', '购买后可获得 碎银×%s。' % val
    if kind == 'itemid':
        try:
            _nm = _info(val).get('name')
        except Exception:                          # noqa: BLE001
            _nm = ''
        nm = _nm or '奇物'
        return nm, '购买后可获得 %s×%s。' % (nm, val)
    return '拜访珍品', '购买后可获得拜访商人的一份厚礼。'


def visit_goods():
    """`bf*` 拜访商品表：`{id: {name, price, money, dsc, dsc2, reward}}`。

    只收 `spendType` 里带 **yuanbao** 的消费型（纯碎银的走客户端本地支付，
    不需要服务端商品）。"""
    cache = getattr(visit_goods, '_cache', None)
    if cache is not None:
        return cache
    out = {}
    try:
        import fz_luatable
        t = fz_luatable.load_lua_table(
            os.path.join(RES_ROOT, 'others', 'bfrw.lua')) or {}
        for r in (t.get('拜访任务') or {}).values():
            if not isinstance(r, dict) or _s(r.get('type')) != '消费型':
                continue
            yuan = 0
            for part in _s(r.get('spendType')).split(';'):
                cur, _, val = part.partition(',')
                if cur.strip() == 'yuanbao':
                    yuan = _int(val, 0)
                    break
            if yuan <= 0:
                continue
            reward = _s(r.get('reward'))
            nm, dsc2 = _visit_reward_label(reward)
            out[_s(r.get('id'))] = {
                'name': nm, 'price': yuan, 'reward': reward,
                'dsc1': _s(r.get('mainText')), 'dsc2': dsc2,
            }
    except Exception:                              # noqa: BLE001
        out = {}
    visit_goods._cache = out
    return out


def is_visit_goods(iid):
    return _s(iid) in visit_goods()

# ===========================================================================
# ★★「测试礼包」（老板 2026-09-29 定的 4 个）—— 单价 **1 银两**、不限购
# ---------------------------------------------------------------------------
# 物品本体在**客户端表**里：`Items.lua` 的 `testpack_*`（type=宝箱）
#   + `Rewards.lua` 新增的一批 rid（由 `work/fz_make_test_packs.py` 生成并部署）。
# 这里只负责：上架（`test_pack_shelf_rows`）、报价/详情（`_extra_goods`/`_extra_payload`）、
#   购买结算（`_extra_buy` 里那条按**银两**扣钱的分支）。
# 价格单位故意用 `money`（碎银）而不是元宝 —— 老板要求 1 银两。
# ⚠️ 若客户端商城弹窗把单位写死成"元宝"，改动只有一个常量（下面 TEST_PACK_UNIT）。
#
# ★★ 2026-10-21 **整批停用**（见 `test_pack_shelf_rows` 的说明）：
#   这 216 件的 itemId 依赖我们自己往 `mapItemAttr/Items.lua` 追加的条目，
#   而 M3 按决策 D2 已把该表换回官方原表 ⇒ 条目消失 ⇒ 买任何一件都弹
#   「无法找到该资源，请尝试重启游戏。」。要恢复必须先重建客户端表条目。
TEST_PACKS_ENABLED = False
TEST_PACK_UNIT = 'money'
TEST_PACKS = {
    'testpack_exp':       ('【测试】经验潜能包', 1),
    'testpack_currency':  ('【测试】货币礼包', 1),
    'testpack_baseskill': ('【测试】基础武学包', 1),
    'testpack_pages':     ('【测试】书页残页包', 1),
    'testpack_mask':      ('【测试】面具礼包', 1),
    'testpack_pill':      ('【测试】先天丹礼包', 1),
    'testpack_maxskill':  ('【测试】武学与主动技能满级包', 1),
}
TEST_PACK_DSC = {
    'testpack_exp': '测试专用：打开可获得 100 万经验、100 万潜能，'
                    '以及内力/气血/精力/真气/经脉经验/左右互搏等各类成长属性。',
    'testpack_currency': '测试专用：打开可获得各类货币各 10 万'
                         '（碎银/黄金/元宝/银票/武学四币/醉仙武意/师门贡献/梦境币/积分/宝玉/江湖令/战绩积分/师门声望）。',
    'testpack_baseskill': '测试专用：打开后 12 门基础武学'
                          '（拳脚/剑法/刀法/内功/轻功/招架/暗器/鞭法/棍法/毒技/乐器/双持）直接到 500 级。',
    'testpack_pages': '测试专用：打开**随机获得 10 种**武学书页/主动技能残页'
                      '（奖池 = 全部 804 种书页 + 657 种残页；书页进书箱、残页进招式书箱，'
                      '都不占背包格；可重复购买慢慢集齐）。',
    'testpack_mask': '测试专用：打开**随机获得 3 张面具**（奖池 = 全部 274 张面具，'
                     '尽量不重复），可重复购买。',
    'testpack_pill': '测试专用：打开获得 **5 颗先天属性丹 + 5 颗福源丹**。'
                     '先天属性丹每颗随机给一项先天属性 +10（臂力/悟性/根骨/身法），'
                     '福源丹每颗 +10 福缘；可重复购买。',
    'testpack_maxskill': '测试专用：打开后**已学会的所有武学**到高等级（600 级，受各自上限限制），'
                         '**所有主动技能**经验拉满。',
}
TEST_PACK_ITEMS = sorted(TEST_PACKS)

# ★ 2026-10-01：礼包表改成**单一来源** —— 生成器 `work/fz_make_test_packs.py` 写完
#   `test_packs.json`（每包 key/name/dsc/price），这里启动时并进来。
#   好处：礼包从 9 个涨到 180+ 个（一门武学一个书页包）也不用再手工维护两份表。
#   文件放在包根（work/ 或离线包根），离线包里由 `fz_make_offline_bundle.py` 一起带上。
_PACK_JSON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          'test_packs.json')
TEST_PACK_GROUP = {}
try:
    if os.path.isfile(_PACK_JSON):
        _rows = None
        with open(_PACK_JSON, encoding='utf-8') as _f:
            _rows = json.load(_f)
        if _rows:
            # ★ JSON 是唯一真源：**整表替换**（否则删掉的礼包会从下面的内置表"复活"，
            #   2026-10-01 就踩过：书页残页包在 JSON 里删了、货架上却还在）。
            TEST_PACKS.clear()
            TEST_PACK_DSC.clear()
            for _row in _rows:
                _k = _row.get('key')
                if not _k:
                    continue
                TEST_PACKS[_k] = (_row.get('name') or _k, int(_row.get('price') or 1))
                TEST_PACK_DSC[_k] = _row.get('dsc') or ''
                TEST_PACK_GROUP[_k] = _row.get('group') or 'general'
            TEST_PACK_ITEMS = sorted(TEST_PACKS)
except Exception:                                                      # noqa: BLE001
    pass


def test_pack_shelf_rows(groups=None):
    """测试礼包货架行（价 1 银两）。

    ★★ **2026-10-21 起整批停用**（`TEST_PACKS_ENABLED = False`）。
    原因（用户决策「完整同步官方商品列表」+ 老板实测报错）：
      这批礼包的 itemId（`testpack_*` 等 216 个）**只存在于我们自己往
      `mapItemAttr/Items.lua` 里追加的条目上**；M3 按决策 D2 把该表换回官方原表后，
      这些条目全部消失 ⇒ 客户端 `Item:getOneItemByKey` 解析不到 ⇒
      买任何一件都弹「无法找到该资源，请尝试重启游戏。」（`Role_Item.lua:1495-1499`）。
      而 `itype=10` 走的正是 `addItemCount` 那条**要求解析成功**的分支。

    要重新启用必须**同时**满足：
      ① 往客户端 `Items.lua` + `Rewards.lua` 重新写入这些条目，并重建
         `assets/fzlocal_md5list.enc`（原生 `checkAllFileMD5` 会校验）；
      ② 或者把它们改成官方已有物品的组合（改 `test_packs.json` 的 itemId）。
    在那之前 `groups` 参数保留但不再产出任何行。

    ★ `itype` 必须是 10，**不能是 1**（历史教训，仍然成立）：
      `aftreBuyGoodsSuccess` 里 `itype == 1` 只 `addAttr("guanqiaLimit", number)`
      （当成"关卡次数"）**不给物品**；`12` 也不给；其它（含 10）才
      `role:addItemCount(itemId, ...)` **真进背包**。
    """
    if not TEST_PACKS_ENABLED:
        return []
    rows = []
    for iid in TEST_PACK_ITEMS:
        if groups and TEST_PACK_GROUP.get(iid, 'general') not in groups:
            continue
        nm, price = TEST_PACKS[iid]
        rows.append({
            'id': iid, 'itemId': iid, 'name': nm,
            'dsc': TEST_PACK_DSC.get(iid, ''),
            'icon': PACK_ICON,
            'price': price, 'priceUnit': TEST_PACK_UNIT,
            'number': 1, 'itype': 10,
        })
    return rows

# ===========================================================================
# ★ 「商城」页签 —— 老板 2026-09-28 给的原版截图，**11 件**（不是按表自动筛）。
#
# 为什么不能"自动筛"：我们原来拿 `storeItem.shangchengwupin` 里所有有买价的
# 往这一栏塞，出来 9 件，和原版对不上（多 无尘果/菩提子/三才丹 之类，
# 少 官府公文/包月分身符/掌门令…）。原版这一栏是**服务端钦定的一张清单**。
#
# 价格全部由老板确认（"那两个物品的定价是对的"）。
#
# 每件分两类，处置方式完全不同：
#   · 客户端**能解析**的实体物品（`Item.lua:304-374` 会依次查
#     `storeItem.shangchengwupin` + `mapItemAttr` 的 10 张表）⇒ `itype=1`，
#     买完走 `role:addItemCount` 真进背包。
#   · 客户端**解析不到**的虚拟商品 ⇒ `itype=13`
#     （`StoreLayer.lua:6` `Net_NotBatchBuy_Goods`）。
#     `StoreLayer.lua:408/641` 的注释点名了它们：**「特殊物品 包月分身符 掌门令
#     御汇令」**「expired_time 包月分身符、掌门令、御汇令特有」。
#     ★★ 决定性证据：`Item.lua:309-311` 对 `byfenshenfu` **直接 return**
#        （写死不给物品对象）⇒ 它永远不可能是普通背包物品。
MALL_GOODS = [
    # (itemId, 名称, 价, itype, 单位, dsc1, dsc2, 图标名)
    # 图标取自 `assets/fjh/ui/UI/StoreUI/` 里**真实存在**的 135 个文件。
    # dsc1/dsc2 取自她自己的表（`storeItem.shangchengwupin.dsc` + `.itemDesc`，
    #   `Items.lua` 的 drxiang02/jingmai105 取 `.dsc`）—— 对应老板正版截图 3 里
    #   弹窗上方那两行文字，也对应 `YuanBaoPayUI.lua:98` 的默认值「没有描述」。
    #
    # ★★ itype=10 不是随便选的：老板正版截图 2 显示点「遁地符」会**先弹数量框**
    #    （1个/10个/99个）。而客户端只有 `itype == 10 or itype == 12` 才会走
    #    `StoreLayer.lua:850 showItemBuyNumberPanel`（:526 判断）。
    #    我第一版给了 itype=1 ⇒ 走 :530 的 `checkCanBuyGoods` 分支 ⇒ **点了没反应**
    #    （老板截图 1 就是这个）。:871-879 三个按钮分别买 1/10/99 个。
    ('xiyanshui',     '洗颜水',    50,   10, '瓶',
     '一瓶金灿灿的泥水，散发着难闻的味道，据说可以养血美颜。', '使用后颜值+1', 'xiyanshui'),
    ('dundifu',       '遁地符',    10,   10, '张',
     '一张画满咒文的纸符，可以用来施展奇门遁甲术，使用后会偶然出现意想不到的结果，请谨慎使用。',
     '使用后可以快速回家或者到达任务地点。', 'dundifu'),
    ('fenshenfu',     '分身符',    10,   10, '张',
     '一张画满咒文的纸符 ，可以用来创造一个分身。',
     '使用后可以同时打工，练功或者打坐。', 'fenshenfu'),
    ('guanfugongwen', '官府公文',  300,  10, '张',
     '拥有此公文者可交于扬州城衙门处吊销户籍。',
     '购买者可持此公文按照提示改名。', 'guanfugongwen'),
    # ↓ 三件虚拟商品：客户端任何表都解析不到 ⇒ 必须 itype=13
    ('byfenshenfu',   '包月分身符', 1800, 13, '张',
     '包月分身，传承时保留。', '购买后直接生效，不占背包。', 'byfenshenfu'),
    ('jingxinwan',    '静心丸',    50,   10, '颗',
     '一颗散发着淡淡香气的药丸，具有凝神静心的功效，可以提升闭关修炼成功率，并且不会走火入魔。',
     '使用后可以提升闭关修炼成功率，并且不会走火入魔。', 'jingxinwan'),
    ('jingmai105',    '渡元丹',    100,  10, '颗',
     '一种橙黄色的药丸，据说由名家所配制，服用后可以增加冲穴的成功率。',
     '随着渡元丹入腹，你感到灵台一阵清明，似乎对经脉冲穴的把握更大了些。',
     'xuanhuangziqingdan'),
    ('shimenbuff1',   '掌门令',    1200, 13, '枚',
     '师门声望加成。', '购买后直接生效，不占背包。', 'lingpai1'),
    ('bafangyouxia',  '八方游侠',  1800, 13, '个',
     '江湖名士身份。', '购买后直接生效，不占背包。', 'mingshi'),
    ('drxiang02',     '艾香',      10,   10, '支',
     '以艾草粉为基压制成的香线。入梦概率：50%。可用于暮铁炉、紫铜炉、银月炉、金炽炉。',
     '点燃后休息，似会有意想不到的效果。', 'xiang'),
    # ★ 2026-10-01 老板报「大量勤建之志」点了"无法找到该资源" —— 客户端物品表里没有 `diligent`，
    #   所以我们**自己造了一个同 id 的真物品**（生成器里那条：宝箱类，用掉发 师门名绩+500、
    #   师门贡献+500），这里重新上架。它不占限时/神功栏，只在这一栏。
    ('diligent',      '大量勤建之志', 250, 10, '个',
     '勤谨鼓劲，做师门的日常任务时可以一气呵成。',
     '使用后获得师门名绩 +500、师门贡献 +500。', 'qinjianzhizhi'),
]
MALL_PRICE = {g[0]: g[2] for g in MALL_GOODS}
MALL_ICON = 'Image/UI/StoreUI/miji.png'           # 兜底图（万一没配）


def _mall_icon(icon_name):
    return 'Image/UI/StoreUI/%s.png' % icon_name


def mall_goods_info(iid):
    """按 itemId 取 (名称, 价, itype, dsc1, dsc2, 图标全路径)。"""
    for g in MALL_GOODS:
        if g[0] == iid:
            return (g[1], g[2], g[3], g[5], g[6], _mall_icon(g[7]))
    return None

# 客户端 `Item:getOneItemByKey` **解析不到**的（必须走 itype=13 虚拟通道）。
# 判据来源：`Item.lua:304-374` 的表清单逐个查过（`work/tmp_mall11_check.py`）。
# ★ 另据 `StoreLayer.lua:409-413` 的 `specialItem` 表，这三件的**真 id** 是
#   `byfenshenfu` / `shimenbuff1`（掌门令）/ `yuhuiling`（御汇令）——
#   我一开始猜的 `zhangmenling` 在整张客户端里根本不存在。
#   且 `specialItem` 命中的件会走 `expired_time` 分支（:465-477）显示剩余天数，
#   所以**必须一并下发 `expired_time`**，否则 `day/hour` 计算落空。
MALL_VIRTUAL = {'byfenshenfu', 'shimenbuff1', 'bafangyouxia'}

# ★★ 2026-10-25（GM 神兵重铸）：重铸付费商品 shenbingchongzhu1..21（虚拟，不进背包）。
#   `ShenBingRemake.lua:501-509`：第 N 次重铸买 `shenbingchongzhu<N>`（>21 用 21），
#   面板价 = min(N×200+800, 5000) 元宝（`ShenBingRemake.lua:113` 的原文公式）——
#   价格据此注册。以前服务端不认识这些 id ⇒ get_goods 出错 ⇒「神兵重铸失败！数据出错」。
REMAKE_GOODS = {
    'shenbingchongzhu%d' % n: {
        'name': '神兵重铸·第%d次' % n,
        'price': min(n * 200 + 800, 5000),
        'icon': 'Image/UI/StoreUI/xiangzi.png',
        'dsc1': '请干将/莫邪将手中的神兵重铸为另一种神兵。',
        'dsc2': '重铸会改变神兵的种类。',
    }
    for n in range(1, 22)
}
MALL_VIRTUAL |= set(REMAKE_GOODS)
# 有"剩余天数"概念的那几件（`specialItem` 里除 八方游侠 外）
MALL_EXPIRING = {'byfenshenfu', 'shimenbuff1'}

# ===========================================================================
# 「限时」页签的礼包 —— ★ 已下架（老板 2026-09-28 方案 A）
#
# 这 16 件的**名字和价是真的**（老板截图 3+4 逐项对到 `Items.lua` 的 `libao*`，
# 16/16 全中）。下架的唯一原因是**内容物在客户端不存在**：
#   · `Items.lua` 里它们只有 `id`+`name`，**没有 `type`/`dsc`/`rwId`**
#   · `Rewards.lua`（5399 条奖励方案）里查不到它们
#   · 全表只有 15 条 `rwName` 指向 `libao*`，都是 `kejulibao*` 之类，不是这 16 个
#   ⇒ 开箱奖励由**原版服务端**下发；我方 `useItem` 只扣物品不回奖励
#   ⇒ 上架=卖了开出来是空的壳子。老板裁定：**宁可不卖，也不卖空壳**。
#
# ★ 恢复条件（缺一不可）：
#   ① `_ep_use_item`（`items_currency.py`）补上真正的开箱奖励；
#   ② 把下面 `_LIMIT_PACKS_OFF` 改名回 `LIMIT_PACKS`；
#   ③ `fz_boot_server.py` 里 `out['限时'] = []` 那段换回按 `LIMIT_PACKS` 生成货架。
#
# 数据保留在这里，不要在别处再抄一份（"两份账"是这个项目反复踩的坑）。
# 上架开关：False = 不卖（当前）。改成 True 之前先满足上面 ①。
_LIMIT_PACKS_ENABLED = False

_LIMIT_PACKS_OFF = {
    'libao1041': ('限时礼包(桂秋)', 588),
    'libao1042': ('限时礼包(商吕)', 588),
    'libao1043': ('限时礼包(竹春)', 488),
    'libao1012': ('兵器秘籍礼包', 388),
    'libao1013': ('拳脚秘籍礼包', 388),
    'libao1014': ('轻内秘籍礼包', 388),
    'libao017': ('新秀礼包', 258),
    'libao041': ('每日礼包', 158),
    'libao1049': ('名士礼包(中秋)', 588),
    'libao1050': ('名士礼包(秋分)', 588),
    'libao1003': ('悠悠入梦礼', 188),
    'libao1052': ('九月幸运福袋', 100),
    'libao1005': ('武学升级礼包', 200),
    'libao1006': ('不醉不归礼包', 400),
    'libao1007': ('经脉调息礼包', 200),
    'libao1008': ('神兵淬炼礼包', 688),
}
# 上架开关：False = 不卖（当前）。改成 True 之前先满足上面 ①。
LIMIT_PACKS = {} if not _LIMIT_PACKS_ENABLED else _LIMIT_PACKS_OFF



def _volume_label(nm):
    """原版显示带括号：`柳玄风卷(上)`（`world.lua` 里写的是"柳玄风卷上"）。"""
    for suf in ('上', '下'):
        if nm.endswith(suf) and len(nm) > 1:
            return '%s(%s)' % (nm[:-1], suf)
    return nm


def privilege_shelf_rows():
    """名士/雅士货架行（进「商城」栏）。

    `itype=13` 的理由见 `PRIVILEGE_GOODS` 上方的说明（这些 itemId 不在客户端物品表里，
    只有 1/11/12/13 能跳过 `checkCanBuyThings` 的物品解析）。

    排序：先雅士（天数升序），再名士 —— 让玩家从最短档看到最长档。
    """
    order = {iid: (0, _int(p.get('days'), 0)) for iid, p in PRIVILEGE_GOODS.items()
             if p.get('state_key') == 'yashi'}
    for iid, p in PRIVILEGE_GOODS.items():
        order.setdefault(iid, (1, 0))
    rows = []
    for iid in sorted(PRIVILEGE_GOODS, key=lambda k: (order[k], k)):
        _p = PRIVILEGE_GOODS[iid]
        if _p.get('hide_in_shop'):
            # 名士改由「申请」开通（用户决策），不再作为礼包上架
            continue
        rows.append({'id': iid, 'itemId': iid, 'name': _p['name'],
                     'dsc': _p['dsc'], 'dsc1': _p['dsc'], 'dsc2': _p.get('dsc2', ''),
                     'icon': _p['icon'],
                     'price': _p['price'], 'priceUnit': 'yuanbao',
                     'number': 1, 'itype': 13, 'type': 13,
                     'unit': '天'})
    return rows


def privilege_expired(ctx=None):
    """读名士/雅士当前到期时间（`get_store_list_4` 下发用）。

    ★ 2026-10-22：**两边缺省都是 0（未拥有）**，与用户决策「账户初始化都是 0，
      内容从商城买」一致。雅士早先那句「缺省=现在+30 天（默认已拥有）」的 L3d 决策
      已作废 —— 它会顶掉合法的 0，让面板把没买的号显示成「已拥有」（详见下面 2218 行起）。

    ★★ 2026-10-21：**优先读数据框架的按账号账本**
      `data/users/<uuid>/privilege.json`（由 `scripts/fz_migrate_to_framework.py` 迁入）。
      这样多身份（用户已定「一 uuid 一身份」）不会串账。
      读不到再回退旧的全局 `shop_store_state.json` —— 保证老部署不受影响。

      `ctx` 可以是带 `.headers` 的对象，也可以直接是请求头 dict；
      传 `None` 时 `store.account_id` 会回 `'default'`。
    """
    import os as _os
    import json as _json
    priv = {}
    try:
        import fz_api.store as _ST
        _u = _ST.load_user(ctx, 'privilege', {})
        if _u:
            priv = {'yueka': (_u.get('yueka') or {}).get('expire_at'),
                    'yashi': (_u.get('yashi') or {}).get('expire_at')}
    except Exception:                              # noqa: BLE001
        priv = {}
    if not priv:
        try:
            # ★★ 2026-11-08：根账回退路径少了一层 `..`（原来指向 fz_api/ 下，
            #   永远读不到）。且有 ctx 时必须走 scopes 合并读取。
            _p = (_os.path.join(_os.path.dirname(_os.path.dirname(
                _os.path.abspath(__file__))), STATE))
            if hasattr(ctx, 'load_json'):
                _doc = ctx.load_json(STATE, {}) or {}
            else:
                with open(_p, encoding='utf-8') as _f:
                    _doc = _json.load(_f) or {}
            _pv = (_doc.get('privileges') if isinstance(_doc, dict) else None) or {}
            if isinstance(_pv, dict):
                priv = _pv
        except Exception:                          # noqa: BLE001
            priv = {}
    def _n2(v, d=0):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return d

    yueka = _n2(priv.get('yueka'), 0)
    # ★★ 2026-10-22：这里原来是
    #       yashi = _n2(priv.get('yashi'), 0) or (now + PRIVILEGE_DAYS * 86400)
    #   那个 `or` 把**合法的 0** 当成"没读到"：账本里 `yashi.expire_at = 0`（明确没买雅士）
    #   会被顶成"现在 + 30 天"，面板于是显示成「已拥有」。`yueka` 那行本来就没有 `or`，
    #   两行写法不一致，这个坑才藏了这么久。
    #   现按用户决策改齐：**账户初始化就是 0**，雅士只能靠商城里的「特权兑换」买出来
    #   （`_grant_privilege_days` 会给真实到期时间）。
    yashi = _n2(priv.get('yashi'), 0)
    return {'yueka_expired_time': yueka, 'yashi_expired_time': yashi}


#: 客户端 `YaShiBenefit:getMaxCurrencyNum()` 就是 1000；`getCurrencyName()` 是「额度」。
#: 它**不是货币**（不进 `store.CURRENCIES`），是雅士专属的兑换计数：
#: 每解锁一次雅士权益发一份，兑换残页/凝神丹时按件扣。
YASHI_POINT_MAX = 1000


def _yashi_point_ledger() -> int:
    """读雅士额度账本（`misc_extra_state.json` 的 `yashi.point`）。

    ★ 这是**全局文件**，不走 `store.account_id()` 的按账号隔离 —— 多身份会串额度。
      把它单独收成一个函数，是为了让"这个数到底从哪读"只出现在一处；
      「要不要顺手改成按账号」和下面的策略是**两件独立的事**。
    """
    import json as _json
    import os as _os
    try:
        p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                          '..', 'misc_extra_state.json')
        with open(p, encoding='utf-8') as f:
            return int(((_json.load(f) or {}).get('yashi') or {}).get('point') or 0)
    except Exception:                                  # noqa: BLE001
        return 0


def welfare_point_out(ctx=None) -> int:
    """下发给客户端的「雅士福利额度」(`yashi_welfare_point` / `yashiWelfarePoint`)。

    为什么这一个数这么要命
    ----------------------
    它是客户端 `YaShiLayer:initState()`（`YaShiLayer.lua:122-132`）的**唯一分叉依据**：

        if self.exchangeCount > 0 then              -- ①
            self.state = 1                          --    「领取专属福利」+ 亮红点
        elseif self.exchangeCount == 0 then         -- ②
            if self.YaShiTime - GetTime() > self.buyTimeLimit then
                self.state = 2                      --    「领取专属福利」（已拥有，>24h）
            else
                self.state = 0                      --    ★「申请」（未拥有）
            end
        end

    ⇒ **只要额度 > 0，① 就先命中，「申请」那一路（state 0）永远不可达** ——
      未拥有雅士的玩家看到的也是「领取专属福利」，点进去却是兑换页。
      这就是老板 2026-10-22 报的「江湖雅士在没有的情况下应该也是申请」。

    ★★ 2026-10-22 更正 —— 上一版这里的结论是**错的**，别按它改
    ------------------------------------------------------------------
    先前这段写着「一个返回值同时决定两件事，调数值不可能两全，要两全必须打客户端补丁」。
    错在**把 state 2 的判据读反了**：`state 2` 的条件是
    `self.YaShiTime - GetTime() > self.buyTimeLimit`，即「**到期时间还在 24h 之外**」
    = **已拥有**；「申请」(state 0) 才落在 `else` 里。于是三路其实是：

        额度 > 0                    → state 1  「领取专属福利」+ 红点
        额度 = 0 且 已拥有(>24h)    → state 2  「领取专属福利」
        额度 = 0 且 未拥有          → state 0  ★「申请」

    「额度」与「是否拥有」在 `initState()` 里是**与**关系，**不是同一个条件的两种取值**。
    而 `state 0` 的按钮走 `getShenQingFunc()`（申请/充值），**根本不进兑换页** ——
    只有 state 1/2 才 `showLayer("YaShiBenefitPresenter")`（`YaShiLayer.lua:88-98`）。
    所以「未拥有时发 0 ⇒ 兑换页恒可用额度不足」这个推论**不成立**：
    未拥有时压根到不了兑换页；拥有时由 `_grant_privilege_days` 播种 1000 额度，兑换页正常。
    ⇒ **整条链纯服务端就能自洽，不需要 `build/m8/lua_patches.json`。**

    更正后真正要定的只剩**额度耗尽之后**怎么办，两条都在服务端：
        · 甲 如实回账本 ⇒ 已拥有者用完 1000 后按钮仍是「领取专属福利」，
          点进去却「可用额度不足」，成为死胡同；
        · 乙 已拥有时兜底回 `YASHI_SEED_POINT` ⇒ 兑换页对已拥有者**永远可用**
          （月度额度刷新本身就是一条时间闸，正对上老板第 3 条「取消所有时间限制」）。

    ★ 两条都**必须先过「未拥有 ⇒ 回 0」这道闸**。账本是**全局文件**（见
      `_yashi_point_ledger` docstring），任何一次历史发放都会让**新账号**也显示成
      「领取专属福利」—— 那正是老板 2026-10-22 报的那个 bug 的真正来源。

    ★★ 2026-10-22 定案（老板 = 甲「如实」，并追加「双按钮」要求）
    ------------------------------------------------------------------
    老板原话：「应该是甲（如实）。逻辑上来说初始就是未订阅，所以按钮内容是申请，
    和名士类似，订阅完之后应该是申请和领取兑换额度双按钮，一个负责续期一个负责领取内容，
    两者互不干扰。」
      · 「如实 + 未拥有闸门」这一半 = **本函数**，见下面 ①②；
      · 「双按钮」那一半在客户端 `YaShiLayer.lua` / `YaShiUI.lua`，走
        `build/m8/lua_patches.json` 管道，**不在本函数**，也不在本函数的调用方。

    ★ 甲 + 双按钮之后，「额度耗尽 = 死胡同」这个担忧**自然消失** ——
      续期那条路始终可用，不需要靠兜底发额度来绕。所以先前列的「乙」作废，别再引入。
    """
    # ① 未拥有闸门 —— 必须先过这道。
    #    账本是**全局文件**（见 `_yashi_point_ledger` docstring），不过这道闸的话，
    #    任何一次历史发放都会让**新账号**也顶成「领取专属福利」而看不到「申请」。
    #    「初始就是未订阅 ⇒ 显示申请」正是老板这次要的行为。
    _owned = False
    try:
        _pe = (privilege_expired(ctx) or {}).get('yashi_expired_time') or 0
        _owned = int(float(_pe)) > int(time.time())
    except Exception as _e:                        # noqa: BLE001
        try:
            ctx.log('[雅士] 判定期限失败，按未拥有处理：%s' % _e)
        except Exception:                          # noqa: BLE001
            pass
    if not _owned:
        return 0
    # ② 甲「如实」：已拥有就照账本原值回，不兜底、不顶格。
    return _yashi_point_ledger()


# ===========================================================================
# ★★ 官方商品目录 → 货架行（2026-10-21 重做：**完整同步官方商品列表**）
# ---------------------------------------------------------------------------
# 起因（老板）：商城里「许多自定义商品购买会报错：无法找到该资源」。
# 根因链（源码逐条验证）：
#   ① M3 把 `mapItemAttr/Items.lua` + `Rewards.lua` 换成了**官方原表**（决策 D2），
#      自造礼包依赖的 216 个 `testpack_*` 条目**全被抹掉**；
#   ② 客户端 `Role_Item.lua:1495-1499` 的 `getOneItemByKey(itemId) == nil`
#      ⇒ `PopText("无法找到该资源，请尝试重启游戏。")`；
#   ③ 自造商城件里 `byfenshenfu` 更特殊：`Item.lua:309-311` 对它**直接 return**，
#      它在官方客户端里**永远**不是背包物品。
#
# 官方商品目录的口径 —— 全部来自 `storeItem.shangchengwupin`（194 条），一件不编：
#   · `buyPrice > 0` 且 `itype != '拜访物品'` ⇒ 可上架（44 件）
#   · `seeCondition == 'guanqiaLimit'`  ⇒ 「关卡」页签（5 件：fuben11-20/21-30/31-35/36-40/46-50）
#     ★ 官方价就在表里：100/300/150/150/150 —— 比原来用的老板截图价更准
#       （截图里「柳玄风卷上」记的是 200，官方是 300）
#   · `seeCondition == '限时礼包'`      ⇒ 「限时」页签（1 件：xianshilibao）
#     ★ 它不是普通商品，是**限时礼包面板的入口**：`StoreLayer.lua:511-514`
#       `if storeItem.itemId == "xianshilibao" then showLayer("NewXianShiLayer")`
#   · 其余                              ⇒ 「商城」页签（38 件）
#
# `itype`（货架行里那个**数字**）是**客户端的购买流程选择器**，不是 `shoplist` 的 itype。
# 权威依据 = `StoreLayer.lua:526-535` + `aftreBuyGoodsSuccess`（:577-620）：
#
#   itype | 点击后                              | 买成功后
#   ------|-------------------------------------|--------------------------------
#    1    | 直接买（跳过物品解析）               | `addAttr("guanqiaLimit", n)` 关卡额度
#    11   | 直接买（跳过物品解析）               | `m_volume[itemId] = true` 卷解锁
#    12   | 直接买                               | 只弹提示（神功虚拟物品）
#    13   | `__buyNetNotBatchBuyTypeGoods`       | 只弹提示（`Net_NotBatchBuy_Goods`）
#    10   | **弹「1个/10个/99个」数量框**        | `addItemCount(itemId)` **真进背包**
#    其它 | `checkCanBuyGoods` 普通购买          | `addItemCount(itemId)` **真进背包**
#
# ★ 只有「会走 `addItemCount` 的分支」才要求 itemId 能被客户端解析 ——
#   也就是**只有官方目录里的 itemId 才安全**。这条约束就是本次重做的全部理由。
OFFICIAL_MALL_ITYPE = 10          # 商城件：走数量框 + 真进背包（最贴近原版截图）
OFFICIAL_STAGE_ITYPE = 11         # 关卡件：走卷解锁（客户端只认 11 会写 m_volume）


def _strip_color(s):
    """去掉她表里的颜色码（`HIM冰糖葫芦` → `冰糖葫芦`）。

    客户端 `StoreLayer:__getGoodsShowName` 直接 `return storeItem.name` 然后
    `Text_name:setString(...)` —— 不做富文本处理，带码会原样显示成乱字。
    ★ 正则与 `fz_boot_server._COLOR_TAG` **保持同一套**（那里已实测过）；
      两边各写一份容易漂。注意**不能加 `\\b`**：`HIY福缘丹` 里 `Y` 与 `福`
      在 Python 的 Unicode 语义下都是「词字符」，`\b` 匹配不到，码就剥不掉。
    """
    import re as _re
    return _re.sub(r'(HIY|NOR|HIW|HIG|HIR|HIB|HIC|CYN|YEL|PNK|HIM|GRN|ORA|PUR|RED)',
                   '', _s(s)).strip()


def _storeitem_tab(it):
    """`storeItem` 条目属于哪个页签（判据是官方自己的 `seeCondition`）。"""
    cond = _s(it.get('seeCondition'))
    if cond == 'guanqiaLimit':
        return 'stage'
    if cond == '限时礼包':
        return 'limit'
    return 'mall'


def official_store_rows(tab='mall'):
    """官方货架行 —— 数据源 `storeItem.shangchengwupin`，一件不多一件不少。

    `tab`：`'mall'` 商城 / `'stage'` 关卡 / `'limit'` 限时。

    字段按 `StoreLayer.lua:416-432` 的 `createPanelItem` 逐行对：
      `icon`→`loadTexture`(:427)、`name`→`setString`(:430)、`price`→`setString`(:431)、
      `itemId`→购买与状态、`number`→数量、`id`→`buyStoreItem` 传给服务端锁定奖励。
    """
    itype = OFFICIAL_STAGE_ITYPE if tab == 'stage' else OFFICIAL_MALL_ITYPE
    rows = []
    for iid in sorted(store_items().keys()):
        it = store_items().get(iid) or {}
        if not isinstance(it, dict):
            continue
        if _int(it.get('buyPrice'), 0) <= 0:
            continue
        if _s(it.get('itype')) == '拜访物品':       # 官方自己标了"不是卖的"
            continue
        if _storeitem_tab(it) != tab:
            continue
        info = _info(iid)
        row = {
            'id': iid, 'itemId': iid,
            'name': _strip_color(info['name']),
            'dsc': info['dsc'], 'dsc1': info['dsc'], 'dsc2': '',
            'icon': info['icon'],
            'price': info['buyPrice'],
            'priceUnit': info['priceUnit'] or YUANBAO,
            'number': 1,
            'itype': itype, 'type': itype,
            'unit': info['unit'],
        }
        rows.append(row)
    return rows


def mall_shelf_rows():
    """「商城」页签的货架行 —— **官方目录**（`storeItem.shangchengwupin` 的 38 件）。

    字段契约见 `StoreLayer.lua:416-432`；`itype` 语义见 `OFFICIAL_MALL_ITYPE` 上方那张表。

    ★ 2026-10-21 之前这里是**老板截图钦定的 11 件**硬编码（`MALL_GOODS`），
      其中 6 件（`byfenshenfu`/`jingmai105`/`shimenbuff1`/`bafangyouxia`/
      `drxiang02`/`diligent`）在官方任何表里都查不到 ⇒ 客户端解析不了 ⇒ 必报
      「无法找到该资源」。按用户决策「全量官方 44 件」改为官方目录驱动。
      `MALL_GOODS` 常量**保留**（它记录了每件的图标/单位/描述来源），但不再上架。
    """
    return official_store_rows('mall')


def _volume_payload(ctx, vid):
    nm, price, maps = VOLUME_PRICE[vid]
    st = _st(ctx)
    return {
        'id': vid, 'itemId': vid, 'name': _volume_label(nm),
        'dsc': '购买后可进入 %s 关卡探索。' % maps.replace(';', '、'),
        'icon': VOLUME_ICON, 'price': price, 'priceUnit': 'yuanbao',
        # ★ 2026-10-03：itype 必须 11 —— 客户端 `StoreLayer:aftreBuyGoodsSuccess`
        #   只认 itype==11 才写 `m_volume[itemId]=true`（章节解锁）；5 会把卷塞背包。
        'number': 1, 'itype': 11, 'type': 11, 'unit': '卷',
        'isBuy': 1 if vid in (st.get('volumes') or {}) else 0,
    }


def _volume_buy(ctx, st, vid):
    """买卷：真扣元宝 + 真记解锁（重复买不重复扣）。"""
    nm, price, maps = VOLUME_PRICE[vid]
    st.setdefault('volumes', {})
    if vid in st['volumes']:
        return ctx.fail('你已经拥有%s了' % _volume_label(nm),
                        '★ 买卷：%s 已解锁，不重复扣' % vid)
    have = _cur(ctx, YUANBAO)
    if have < price:
        return ctx.fail('元宝不足', '★ 买卷：%s 需要 %d 元宝，只有 %d' % (vid, price, have))
    if not _spend_cur(ctx, YUANBAO, price, ref=_E('volume')):
        return ctx.fail('元宝不足', '★ 买卷：扣减失败')
    st['volumes'][vid] = {'name': nm, 'maps': maps.split(';'),
                          'at': int(time.time())}
    _save(ctx, st)
    ctx.log('[商城] 买卷 %s(%s) -%d 元宝，解锁 %d 个副本'
            % (vid, nm, price, len(maps.split(';'))))
    return ctx.ok({
        'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
        'remove_yuanbao': price, 'activity': {},
    }, '★ 元宝买卷 %s（-%d 元宝，已解锁 %d 个副本）'
       % (_volume_label(nm), price, len(maps.split(';'))))


def limit_packages():
    """内容层里的**官方限时礼包**（`data/content/limit_package.json`）。

    由 `scripts/fz_official_capture.py` 从官方 `GET /api/v5/get_limit_package/<itemId>`
    真抓（2026-10-21，16/16 全部 errcode=0）。

    官方结构：
        {id, total_price, price, limit_num, beyond, begin_time, end_time,
         list:[{name, price, imagePath, number, itemId}], special_reward_itemId, buy_times}
    客户端 `NewXianShiLayer:setItemList` 是**逐字段直接映射**这个结构
    （`price`→salePeice、`limit_num`→limit、`beyond`→beyond、`end_time`→surplusTime、
      `list`→items、`buy_times`→surplusCount = limit_num - buy_times），
    所以服务端**原样透传**即可，一个字段都不用改。
    """
    try:
        import fz_api.store as _ST
        d = _ST.get_content('limit_package')
        p = d.get('packages')
        return p if isinstance(p, dict) else {}
    except Exception:                              # noqa: BLE001
        return {}


def _limit_shelf_meta(iid):
    """从官方商城货架里取这件礼包的 (name, icon) —— 官方礼包详情里**没有**这两个字段。"""
    try:
        import fz_api.store as _ST
        d = _ST.get_content('store')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_store_list_4')
        for shelf in ((ep or {}).get('payload') or {}).get('data', {}).get('list') or []:
            for it in (shelf.get('items') or []):
                if _s(it.get('itemId')) == iid:
                    return _s(it.get('name')), _s(it.get('icon'))
    except Exception:                              # noqa: BLE001
        pass
    return iid, 'Image/UI/StoreUI/jinnang2.png'


def limit_package_buy_times(ctx, iid):
    """某个账号买过几次这个礼包（用于 `surplusCount = limit_num - buy_times`）。"""
    try:
        import fz_api.store as _ST
        d = _ST.load_user(ctx, 'limit_package', {})
        return _int((d.get('bought') or {}).get(iid), 0)
    except Exception:                              # noqa: BLE001
        return 0


def limit_package_payload(ctx, iid):
    """官方礼包详情 + 本账号的 `buy_times` 覆盖。"""
    lp = limit_packages().get(iid)
    if not isinstance(lp, dict):
        return None
    out = dict(lp)
    out['buy_times'] = limit_package_buy_times(ctx, iid)
    return out


def _extra_goods(kind, iid):
    """`iid` 是不是「卷」/「礼包」/「商城件」/「合体武学宝箱」/「测试礼包」/「特权」/「服务型」；是就回 (name, price, icon)。"""
    _lp = limit_packages()
    if iid in _lp:
        _nm, _ic = _limit_shelf_meta(iid)
        return (_nm, _int(_lp[iid].get('price'), 0), _ic)
    # ★ 只在"两个常规键空间都查不到"时才用料架兜底 ——
    #   否则会把 `xiyanshui` 这类本来能走 `_goods_payload` 的件降级成简化结构。
    if not (iid in goods() or iid in store_items() or iid in _by_item_id()):
        _sh = official_shelf_index().get(iid)
        if _sh:
            return (_s(_sh.get('name')) or iid, _int(_sh.get('price'), 0),
                    _s(_sh.get('icon')) or 'Image/UI/StoreUI/xiangzi.png')
    if iid in TEST_PACKS:
        nm, price = TEST_PACKS[iid]
        return (nm, price, PACK_ICON)
    if iid in PRIVILEGE_GOODS:
        _p = PRIVILEGE_GOODS[iid]
        return (_p['name'], _p['price'], _p['icon'])
    if iid in VOLUME_PRICE:
        nm, price, _maps = VOLUME_PRICE[iid]
        return (_volume_label(nm), price, VOLUME_ICON)
    if iid in SERVICE_GOODS:
        _sv = SERVICE_GOODS[iid]
        return (_sv['name'], _sv['price'], _sv['icon'])
    if is_visit_goods(iid):
        _vg = visit_goods()[_s(iid)]
        return (_vg['name'], _vg['price'], _VISIT_ICON)
    if iid in REMAKE_GOODS:
        _rg = REMAKE_GOODS[iid]
        return (_rg['name'], _rg['price'], _rg['icon'])
    if iid in LIMIT_PACKS:
        nm, price = LIMIT_PACKS[iid]
        return (nm, price, PACK_ICON)
    try:
        import fz_api.combo_box as _cb
        if _cb.is_combo_box(iid):
            return (_cb.COMBO_BOXES[iid]['name'], _cb.COMBO_PRICE, _cb.COMBO_ICON)
    except Exception:                             # noqa: BLE001
        pass
    if iid in MALL_PRICE:
        # 商城那 11 件全部走这里：实体件也算"钦定清单"，
        # 因为它们的价来自老板截图（服务端权威），不是表里的 buyPrice。
        _g = mall_goods_info(iid)
        if _g:
            return (_g[0], _g[1], _g[5])
    return None


def _extra_payload(ctx, iid):
    """卷 / 礼包 / 商城商品 的信息（`get_goods` / `get_goods_2` 共用）。

    ★★ 三类的**字段必须给全**（尤其 `dsc1`/`dsc2`/`share`/`discount`）。
      老板实机发现"**限时礼包弹窗显示的是遁地符的描述和图标**"——
      根因就是这里礼包分支只填了 `dsc`，没填 `dsc1`/`dsc2`：
      客户端 `YuanBaoPayLayer.lua:96` 读的是 `data.dsc1`/`data.dsc2`，
      拿到 nil 就落回 UI 上次的文本（`YuanBaoPayUI.lua:98` 的默认值也是"没有描述"）。
      ⇒ 打开过的上一个商品（遁地符）的文字就"粘"在了礼包弹窗上。
      `StoreLayer.lua:431` 读 `storeItem.price`、`:427` 读 `icon`，同样都要给。
    """
    nm, price, icon = _extra_goods(None, iid)
    st = _st(ctx)
    # ★ 服务型商品（2026-10-24）：神兵加工/改名、快速结束挑战、江湖狂欢。
    #   虚拟商品（`itype=13`）—— 客户端只弹"购买成功"、不进背包；
    #   真正生效在各自的业务接口里（加工/改名由客户端本地完成并上传存档）。
    #   字段必须给全：`dsc1`/`dsc2` 缺了会"粘"上一个商品的文案（见本函数注释）。
    if iid in SERVICE_GOODS:
        _sv = SERVICE_GOODS[iid]
        return {
            'id': iid, 'itemId': iid, 'name': _sv['name'], 'dsc': _sv['dsc1'],
            'dsc1': _sv['dsc1'], 'dsc2': _sv.get('dsc2', ''), 'icon': _sv['icon'],
            'price': _sv['price'], 'priceUnit': 'yuanbao', 'number': 1,
            'itype': 13, 'type': 13, 'unit': '次',
            'share': '', 'discount': 1, 'isBuy': 0,
        }
    if iid in REMAKE_GOODS:
        _rg = REMAKE_GOODS[iid]
        return {
            'id': iid, 'itemId': iid, 'name': _rg['name'], 'dsc': _rg['dsc1'],
            'dsc1': _rg['dsc1'], 'dsc2': _rg['dsc2'], 'icon': _rg['icon'],
            'price': _rg['price'], 'priceUnit': 'yuanbao', 'number': 1,
            'itype': 13, 'type': 13, 'unit': '次',
            'share': '', 'discount': 1, 'isBuy': 0,
        }
    # ★ 拜访商人的消费型商品（虚拟，itype=13）：元宝付法；奖励由客户端本地发放
    if is_visit_goods(iid):
        _vg = visit_goods()[_s(iid)]
        return {
            'id': iid, 'itemId': iid, 'name': _vg['name'], 'dsc': _vg['dsc1'],
            'dsc1': _vg['dsc1'], 'dsc2': _vg['dsc2'], 'icon': _VISIT_ICON,
            'price': _vg['price'], 'priceUnit': 'yuanbao', 'number': 1,
            'itype': 13, 'type': 13, 'unit': '件',
            'share': '', 'discount': 1, 'isBuy': 0,
        }
    # ★ 特权商品（虚拟，itype=13 —— 客户端只弹"购买成功"，不进背包）
    if iid in PRIVILEGE_GOODS:
        _p = PRIVILEGE_GOODS[iid]
        return {
            'id': iid, 'itemId': iid, 'name': _p['name'], 'dsc': _p['dsc'],
            'dsc1': _p['dsc'], 'dsc2': _p['dsc2'], 'icon': _p['icon'],
            'price': _p['price'], 'priceUnit': 'yuanbao', 'number': 1,
            'itype': 13, 'type': 13, 'unit': '个',
            'share': '', 'discount': 1, 'isBuy': 0,
        }
    # ★ 测试礼包（价 1 银两；买完真进背包，玩家自己点开）
    if iid in TEST_PACKS:
        _d = TEST_PACK_DSC.get(iid, '')
        return {
            'id': iid, 'itemId': iid, 'name': nm, 'dsc': _d,
            'dsc1': _d, 'dsc2': '购买后在背包里点「使用」开启。',
            'icon': PACK_ICON, 'price': price, 'priceUnit': TEST_PACK_UNIT,
            'number': 1, 'itype': 10, 'type': 10, 'unit': '个',
            'share': '', 'discount': 1, 'isBuy': 0,
        }
    # ★ 合体武学宝箱（`itype=10`：弹数量框 + 买完真进背包）
    try:
        import fz_api.combo_box as _cb
        if _cb.is_combo_box(iid):
            # ★ 描述必须用**原版物品自己的 `dsc`**（老板 2026-09-28 指出：
            #   之前三段「打开可获得…/江湖失传已久的神功…」是我编的，
            #   背包里显示的那段才是真描述）。`dsc2` 留空 = 与原版商城同形态。
            _d = _cb.vanilla_dsc(iid)
            return {
                'id': iid, 'itemId': iid, 'name': _cb.COMBO_BOXES[iid]['name'],
                'dsc': _d, 'dsc1': _d, 'dsc2': '',
                'icon': _cb.vanilla_icon(iid), 'price': _cb.COMBO_PRICE,
                'priceUnit': 'yuanbao', 'number': 1,
                'itype': 10, 'type': 10, 'unit': '个',
                'share': '', 'discount': 1, 'isBuy': 0,
            }
    except Exception:                             # noqa: BLE001
        pass
    if iid in VOLUME_PRICE:
        _n, _p, maps = VOLUME_PRICE[iid]
        dsc = '购买后可进入 %s 关卡探索。' % maps.replace(';', '、')
        itype = 11                      # ★ 同上：卷必须 11（客户端解锁分支）
    elif iid in LIMIT_PACKS:
        dsc = '这是一个古色古香的丝绸袋子，据说里面装着不少好东西。'
        itype = 1
    else:
        # 商城件：dsc1/dsc2 优先用**官方货架行**里给的真文字
        # （`get_store_list_4` 每件都带 `dsc1`/`dsc2`）；
        # 老的硬编码 11 件清单只作为没有内容层时的兜底。
        # ★ 2026-10-21：`yuhuiling`(八方游侠)/`shimenbuff1`(掌门令)/`deng` 等
        #   只在官方货架里的件，之前 `dsc1/dsc2` 都是空串 ⇒ 弹窗「介绍缺失」。
        _g = mall_goods_info(iid)
        _sh = official_shelf_index().get(iid) or {}
        if not isinstance(_sh, dict):
            _sh = {}
        itype = (_g[2] if _g else 0) or _int(_sh.get('itype'), 1)
        dsc1 = (_g[3] if _g else '') or _s(_sh.get('dsc1'))
        dsc2 = (_g[4] if _g else '') or _s(_sh.get('dsc2'))
        return {
            'id': iid, 'itemId': iid, 'name': nm, 'dsc': dsc1,
            'dsc1': dsc1, 'dsc2': dsc2, 'icon': icon,
            'price': price, 'priceUnit': 'yuanbao', 'number': 1,
            'itype': itype, 'type': itype, 'unit': '个',
            'share': '', 'discount': 1, 'isBuy': 0,
        }
    # 卷 / 礼包：同样给全字段
    return {
        'id': iid, 'itemId': iid, 'name': nm, 'dsc': dsc,
        'dsc1': dsc, 'dsc2': '购买后可在背包中开启。', 'icon': icon,
        'price': price, 'priceUnit': 'yuanbao', 'number': 1,
        'itype': itype, 'type': itype, 'unit': '卷' if itype == 11 else '个',
        'share': '', 'discount': 1,
        'isBuy': 1 if iid in (st.get('volumes') or {}) else 0,
    }


def _raise_home_level(ctx):
    """★ 一键提升地契/房契（2026-10-01 老板要）：把房契换成**顶级户型** + 地契记为已搬入。

    顶级户型（`familylist.房契模板` 里 level 最高那批）：
        yangzhou152 = 阳口悬钟，level 4 / huxing012 / 63 个房间
    换上去以后管家那边：招募仆人(lv≥3)、房屋改造(lv≥4)、户型图(huxing005~012) 全都会出现。

    ★★ 2026-10-01 修的三个坑：
      ① `dpId` 以前写成 `dp_yangzhou152` —— **是假的**（`房屋地皮` 里就叫 `yangzhou152`，
         没有 `dp_` 前缀）。假 dpId 会让 `HomelandRoomUtil:outDoorByDp` 认不出门外的地，
         玩家就觉得"这不像我家"。
      ② `on_land.mid` 没写 ⇒ `_sticky_home_mid()` 只能自己现算，和存档里的 mid 对不上
         ⇒ `BaseMap:isUserMap()` 为 false ⇒ 管家不认人。现在沿用存档里的 mid。
      ③ `Homeland.fq` 在存档里是**数组**，客户端要的是**表** ⇒ 这里也一并整成表。
    """
    fq_id = 'yangzhou152'
    # ---------- ① 玩家存档：读 mid + 顺手把房契升上去（客户端登录时拿到的就是新档） ----------
    save_p = None
    try:
        # ★ 2026-10-27：身份统一走 role_data；不再内联 md5(PRIVATE_UUID|783783)。
        import fz_api.role_data as _rd
        save_p = _rd.canonical_path()
    except Exception:                                                  # noqa: BLE001
        save_p = None
    mid = 0
    if save_p and os.path.isfile(save_p):
        try:
            with open(save_p, encoding='utf-8') as f:
                j = json.load(f)
            role = j[0] if isinstance(j, list) and j else j
            hl = role.get('Homeland') if isinstance(role, dict) else None
            if isinstance(hl, dict):
                _fq = hl.get('fq')
                if isinstance(_fq, list):
                    _merged = {}
                    for _it in _fq:
                        if isinstance(_it, dict):
                            _merged.update(_it)
                    _fq = _merged
                if not isinstance(_fq, dict):
                    _fq = {}
                try:
                    mid = int(_fq.get('mid') or 0)
                except (TypeError, ValueError):
                    mid = 0
                _fq['fqId'] = fq_id
                _fq['name'] = _fq.get('name') or '阳口悬钟'
                _fq.setdefault('id', 'fq100')
                _fq.setdefault('type', '房契')
                _fq['status'] = 1
                _fq['dpId'] = fq_id                     # ★ 真 dpId，别加 dp_ 前缀
                hl['fq'] = _fq
                hl['roomnum'] = 63
                for _k in ('dq', 'yq', 'plant', 'dinner'):
                    # ★ 换顶级户型 = 整屋重来 ⇒ 这些**主动清空**（田里的作物记的是旧
                    #   房间 id，留着就是脏数据）。注意这里与 `fz_boot_server._norm_homeland`
                    #   的"只补缺失、绝不覆盖"是**两种语义**，不要混用：
                    #   那边是每次登录都会跑的规范化，这边是一次性的重置动作。
                    hl[_k] = []
                for _k in ('prIdIndex', 'prnum'):
                    if not isinstance(hl.get(_k), int):
                        hl[_k] = 0
                # ★ 原子写（原来直接 open(save_p,'w') 写活存档）
                import fz_api.role_data as _rd
                _rd.write_json_atomic(save_p, j)
        except Exception as _e:                                        # noqa: BLE001
            ctx.log('[商城] 一键提升：改存档房契失败（继续改服务端账本）：%s' % _e)

    # ---------- ② 服务端房契账本 ----------
    st1 = ctx.load_json('homeland_state.json', {}) or {}
    if not isinstance(st1, dict):
        st1 = {}
    st1['fqId'] = fq_id
    ctx.save_json('homeland_state.json', st1)

    # ---------- ③ 地契账本：真 dpId + 沿用玩家 mid ----------
    st2 = ctx.load_json('homeland_land_state.json', {}) or {}
    if not isinstance(st2, dict):
        st2 = {}
    on = st2.get('on_land') or {}
    on['dpId'] = fq_id
    on.setdefault('location', '扬州城中心')
    if mid > 0:
        on['mid'] = mid
    on['moved_at'] = int(time.time())
    st2['on_land'] = on
    ctx.save_json('homeland_land_state.json', st2)

    # ---------- ④ mid → 房契 的登记（地图生成要用，且必须和客户端那个 mid 一致） ----------
    if mid > 0:
        try:
            import fz_homeland_map as _hm
            _hm.set_mid(mid, fq_id, ctx)
        except Exception:                                              # noqa: BLE001
            pass

    ctx.log('[商城] 一键提升：房契 → %s（阳口悬钟 level4/huxing012/63 房间）mid=%s dpId=%s'
            % (fq_id, mid or '(存档没记)', fq_id))
    return '★ 房契/地契已提升到顶级（阳口悬钟：level 4、户型 huxing012、63 个房间）'


#: 只能买一次的官方礼包（#19）。价 0、官方货架原样下发时没有 `limitCount`，
#: 客户端 `Store.lua:939-951` 只能靠这两个字段拦——服务端必须真记账。
GIFT_ONCE = ('xinshoulibao1', 'fangchenmigift1')


def _gift_bought(ctx, iid):
    try:
        import fz_api.store as _ST
        d = _ST.load_user(ctx, 'gift_once', {})
        return bool((d.get('bought') or {}).get(_s(iid)))
    except Exception:                              # noqa: BLE001
        return False


def _gift_mark(ctx, iid):
    try:
        import fz_api.store as _ST
        d = _ST.load_user(ctx, 'gift_once', {})
        b = d.setdefault('bought', {})
        b[_s(iid)] = int(time.time())
        _ST.save_user(ctx, 'gift_once', d, note='gift once %s' % iid)
    except Exception as _e:                        # noqa: BLE001
        ctx.log('[商城] 礼包限购记账失败 %s：%s' % (iid, _e))


def _extra_buy(ctx, st, iid):
    """买「卷」= 真解锁副本；买「礼包」= 真扣元宝 + 真把礼包塞进背包。"""
    nm, price, _icon = _extra_goods(None, iid)
    # 买多件：客户端弹数量框后 `storeItem.number = num`（`StoreLayer.lua:859`），
    # 再调 `buyStoreItem(..., num, ...)` ⇒ 服务端必须按数量结算，
    # 否则买 99 个只扣 1 个的钱、只进 1 件。
    num = 1
    # ★ `HttpManager:buyGoods` 上行的字段是 `quantity`（不是 number/num），
    #   原来漏了它 ⇒ 数量框买 99 个只按 1 个扣钱、只发 1 件。
    for _k in ('quantity', 'number', 'num', 'count'):
        _v = ctx.param(_k)
        try:
            _n = int(_v)
            if _n > 0:
                num = _n
                break
        except (TypeError, ValueError):
            continue
    num = max(1, min(num, 999))
    total = price * num

    # ★ 存档位（cundangwei）是账号级服务商品：扣元宝 -> account_archive 开位。
    #   客户端 ArchiveLayer 的「购买存档位」只发这个 itemId；没有这条分支会落到
    #   generic _grant，导致「商品数据错误 / 钱扣了位没开」。
    if iid == 'cundangwei':
        if num != 1:
            return ctx.fail('存档位一次只能购买 1 个',
                            '★ 买存档位：数量 %d 非法' % num)
        have_y = _cur(ctx, YUANBAO)
        if have_y < total:
            return ctx.fail('元宝不足', '★ 买存档位：需要 %d 元宝，只有 %d'
                            % (total, have_y))
        if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
            return ctx.fail('元宝不足', '★ 买存档位：扣减失败')
        try:
            import fz_api.account_archive as _AA
            slot_res, slot_err = _AA.purchase_slot(ctx)
        except Exception as _se:                    # noqa: BLE001
            slot_res, slot_err = None, '存档位状态读写失败：%s' % _se
        if not slot_res:
            # 扣款后开位失败：立即退款，绝不留下“钱没了、位没开”。
            try:
                _add_cur(ctx, YUANBAO, total, ref=_S('extra_refund_slot'))
            except Exception as _re:                # noqa: BLE001
                ctx.log('存档位退款失败：%s' % _re)
            return ctx.fail(slot_err or '存档位购买失败',
                            '★ 买存档位被拒（已尝试退款）：%s' % slot_err)
        _remember_tx(st, _s(ctx.param('client_trans_id') or ctx.param('trans_id')
                           or ctx.param('transId')),
                     special_reward={'slotIndex': slot_res.get('index')},
                     remove_yuanbao=total, activity={})
        _save(ctx, st)
        ctx.log('[商城] 买存档位 %d -%d 元宝（已开 %d 个位）'
                % (slot_res.get('index'), total, slot_res.get('slots_bought')))
        return ctx.ok({
            'special_reward': {'slotIndex': slot_res.get('index')},
            'total_yuanbao': _cur(ctx, YUANBAO),
            'remove_yuanbao': total,
            'activity': {},
        }, '★ 元宝购买存档位 %d（-%d 元宝，已开 %d 个位）'
           % (slot_res.get('index'), total, slot_res.get('slots_bought')))

    # ★★ 2026-10-28（老板反馈「购买的神功道具无法使用」）：
    #   官方「神功」页签的 4 件（神思/节源卷轴、弃定/重思之书）是 `itype=12`
    #   虚拟物品 —— 客户端买完只弹提示、**不进背包**。它们的真身是
    #   `selfCreatedSkill/propMap.lua` 的创作/改良道具，必须记进
    #   `inherit_skin_state.players[*].props`（自创面板 `getPropList` 的唯一来源）。
    try:
        _prop_info = _info(iid)
    except Exception:                          # noqa: BLE001
        _prop_info = {'itemId': iid}
    _prop_pid = _selfskill_prop_id(_prop_info, iid)
    if _prop_pid:
        _have_y = _cur(ctx, YUANBAO)
        if _have_y < total:
            return ctx.fail('元宝不足', '★ 买自创道具：%s 需要 %d 元宝，只有 %d'
                            % (nm, total, _have_y))
        if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
            return ctx.fail('元宝不足', '★ 买自创道具：扣减失败')
        try:
            import fz_api.inherit_skin as _ISP
            _got = _ISP.add_props(ctx, {_prop_pid: num})
            _left = _got.get(_prop_pid, 0)
        except Exception as _pe:                    # noqa: BLE001
            ctx.log('[商城] 自创道具入账失败 %s×%d：%s' % (_prop_pid, num, _pe))
            # 入账失败就退款，别让玩家"钱扣了、道具没到"。
            try:
                _add_cur(ctx, YUANBAO, total, ref=_S('extra_refund'))
            except Exception:                       # noqa: BLE001
                pass
            return ctx.fail('自创道具入账失败：%s' % _pe,
                            '★ 买自创道具入账失败（已退款）：%s' % _pe, errcode=1)
        ctx.log('[商城] 买自创道具 %s(%s) x%d -%d 元宝 ⇒ 道具池 %d'
                % (_prop_pid, nm, num, total, _left))
        return ctx.ok({'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                       'remove_yuanbao': total, 'activity': {}},
                      '★ 元宝购买《%s》×%d（-%d 元宝，已放入自创道具池，共 %d）'
                      % (nm, num, total, _left))

    # ★ 2026-10-23（#19）：新手礼包 / 实名认证礼包**各限购一次**。
    if iid in GIFT_ONCE:
        if _gift_bought(ctx, iid):
            return ctx.fail('此商品已达到限购条件，无法再次购买',
                            '★ 买 %s：已购买过（限购 1 次）' % iid)
        if num != 1:
            return ctx.fail('该礼包限购 1 个', '★ 买 %s：数量 %d 超过限购' % (iid, num))

    # ★ 特权商品：真扣元宝 + 名士/雅士到期时间 +30 天（存 `st['privileges']`，
    #   `fz_boot_server.get_store_list_4` 下发时读它）
    if iid in PRIVILEGE_GOODS:
        have_y = _cur(ctx, YUANBAO)
        if have_y < total:
            return ctx.fail('元宝不足', '★ 买特权：%s 需要 %d 元宝，只有 %d'
                            % (nm, total, have_y))
        if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
            return ctx.fail('元宝不足', '★ 买特权：扣减失败')
        _p = PRIVILEGE_GOODS[iid]
        skey = _p['state_key']
        days = _int(_p.get('days'), PRIVILEGE_DAYS) * num
        # ★★ 2026-11-08：统一写**账号特权账本** `data/users/<account>/privilege.json`。
        #   旧实现只写 `shop_store_state.privileges`（根混合账），而
        #   `privilege_expired` 优先读账号账本 ⇒ 账号文件存在时商城购买“不生效”。
        #   这里复用充值短路/名士申请的同一入口，两边永远同源。
        exp = _grant_privilege_days(ctx, skey, days)
        ctx.log('[商城] 买特权 %s(%s) x%d -%d 元宝，+%d 天，到期 %s'
                % (iid, nm, num, total, days,
                   time.strftime('%Y-%m-%d', time.localtime(exp))))
        return ctx.ok({'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                       'remove_yuanbao': total, 'activity': {}},
                      '★ 元宝买特权 %s（-%d 元宝，+%d 天）' % (nm, total, days))

    # ★ 拜访商人的消费型商品（bf*）：**只扣元宝**，奖励由客户端
    #   `VisitTask:ok("元宝") → getReward` 本地发放（潜能/经验/碎银/物品），
    #   与官方限时礼包同形态 —— 服务端不重复发货。
    if is_visit_goods(iid):
        _vg = visit_goods()[_s(iid)]
        _have = _cur(ctx, YUANBAO)
        if _have < total:
            return ctx.fail('元宝不足', '★ 买 %s：需要 %d 元宝，只有 %d'
                            % (nm, total, _have))
        if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
            return ctx.fail('元宝不足', '★ 买 %s：扣减失败' % nm)
        ctx.log('[商城] 买拜访商品 %s(%s) x%d -%d 元宝（奖励客户端本地发放）'
                % (iid, nm, num, total))
        return ctx.ok({'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                       'remove_yuanbao': total, 'activity': {}},
                      '★ 元宝买拜访商品 %s（-%d 元宝）' % (nm, total))

    # ★★ 官方限时礼包（`libao1441..1456`）：
    #   客户端 `NewXianShiLayer:setBuyButton` 买成功后**自己**给背包加物品
    #   （`User:getRole():addItemCount(v.itemId, v.count, ..., "限时购买")`），
    #   所以服务端**只扣元宝 + 记 buy_times**，不要重复发货（否则双倍）。
    #   `surplusCount = limit_num - buy_times` 由 `get_limit_package` 回给客户端。
    _lp = limit_packages()
    if iid in _lp:
        _pkg = _lp[iid]
        _lim = _int(_pkg.get('limit_num'), 0)
        _bought = limit_package_buy_times(ctx, iid)
        if _lim and _bought >= _lim:
            return ctx.fail('该礼包已达限购次数', '★ 限时礼包 %s 已买 %d/%d' % (iid, _bought, _lim))
        _have = _cur(ctx, YUANBAO)
        if _have < total:
            return ctx.fail('元宝不足', '★ 买限时礼包：%s 需要 %d 元宝，只有 %d'
                            % (nm, total, _have))
        if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
            return ctx.fail('元宝不足', '★ 买限时礼包：扣减失败')
        try:
            import fz_api.store as _ST
            _st = _ST.load_user(ctx, 'limit_package', {})
            _b = _st.setdefault('bought', {})
            _b[iid] = _int(_b.get(iid), 0) + num
            _ST.save_user(ctx, 'limit_package', _st, note='buy %s x%d' % (iid, num))
        except Exception as _e:                    # noqa: BLE001
            ctx.log('[商城] 记限时礼包购买次数失败：%s' % _e)
        ctx.log('[商城] 买限时礼包 %s(%s) x%d -%d 元宝（物品由客户端本地发放）'
                % (iid, nm, num, total))
        return ctx.ok({'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                       'remove_yuanbao': total, 'activity': {}},
                      '★ 元宝买限时礼包 %s（-%d 元宝）' % (nm, total))

    # ★★ 官方货架里的"其它"件：只出现在官方货架、不在 `shoplist`/`storeItem` 里。
    #   代表：`yuhuiling`(八方游侠) / `shimenbuff1`(掌门令) / `xinshoulibao1`(新手礼包) /
    #        `fangchenmigift1`(实名认证礼) / `drxiang02`(艾香) / `diligent`(大量勤建之志)。
    #   之前这些件点一下就 `get_goods_2 → errcode≠0` ⇒「获得商品数据出错」。
    #   现在：服务端**只扣元宝**（价 0 的免费），物品由客户端
    #   `aftreBuyGoodsSuccess` 按自己的 itype 分支本地发放 —— 不重复发货。
    _sh = official_shelf_index().get(iid)
    if _sh and not (iid in goods() or iid in store_items() or iid in _by_item_id()):
        if total > 0:
            _have = _cur(ctx, YUANBAO)
            if _have < total:
                return ctx.fail('元宝不足', '★ 买 %s：需要 %d 元宝，只有 %d'
                                % (nm, total, _have))
            if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
                return ctx.fail('元宝不足', '★ 买 %s：扣减失败' % nm)
        # ★ 限时特权类（八方游侠/掌门令/包月分身符）：服务端记到期时间。
        #   客户端买完走 `itype==1` 分支，**不会**把物品塞进背包，
        #   所以只能由我们记账，`check_goods_valid` 才答得出"有/没有"。
        _buff_exp = 0
        try:
            import fz_api.items_currency as _ic
            _d = _ic.BUFF_DAYS.get(iid)
            if _d:
                _buff_exp = _ic.grant_buff(ctx, iid, _d * num)
        except Exception as _be:                       # noqa: BLE001
            ctx.log('[商城] 记限时特权失败 %s：%s' % (iid, _be))
        ctx.log('[商城] 官方货架件 %s(%s) x%d price=%d 已结算%s'
                % (iid, nm, num, price,
                   ('，特权到期 ' + time.strftime('%Y-%m-%d', time.localtime(_buff_exp)))
                   if _buff_exp else '（物品由客户端发放）'))
        _resp = {'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                 'remove_yuanbao': total, 'activity': {}}
        if _buff_exp:
            _resp['expired_time'] = _buff_exp
        if iid in GIFT_ONCE:
            _gift_mark(ctx, iid)
        return ctx.ok(_resp, '★ 官方货架件 %s（-%d 元宝%s）'
                      % (nm, total,
                         '，+%s天' % _d if _buff_exp else ''))

    # ★ 测试礼包：按 **银两（money）** 结算，不限购、可重复买
    if iid in TEST_PACKS:
        have_m = _cur(ctx, TEST_PACK_UNIT)
        if have_m < total:
            return ctx.fail('银两不足', '★ 买测试礼包：%s 需要 %d 银两，只有 %d'
                            % (iid, total, have_m))
        if not _spend_cur(ctx, TEST_PACK_UNIT, total, ref=_S('testpack')):
            return ctx.fail('银两不足', '★ 买测试礼包：扣减失败')
        _grant(ctx, iid, num)
        ctx.log('[商城] 买测试礼包 %s(%s) x%d -%d 银两，已入背包' % (iid, nm, num, total))
        # ★ 2026-10-01 老板最终定的两颗丹药（**永久 100% 冲脉**）：
        #   效果一半在客户端（经脉冲脉的判定在客户端 `Meridian:getRandomEventState`）、
        #   一半在服务端（隐脉冲脉由服务端判 errcode）。
        #   这里负责把"永久标记"写进存档 ⇒ 跟着档走；再由 `_overlay_persisted_attrs()`
        #   随角色下发 ⇒ 不会出现"面板变了服务端没变"。
        _pill_effect = None
        try:
            import fz_api.meridian as _md
            if iid == 'testpill_break100':
                _pill_effect = _md.pill_break100(ctx)
            elif iid == 'testpill_hiddenbreak100':
                _pill_effect = _md.pill_hidden_break100(ctx)
        except Exception as _pe:                                      # noqa: BLE001
            ctx.log('冲脉丹生效失败：%s' % _pe)
        if iid == 'testpack_homelevel':
            try:
                _pill_effect = _raise_home_level(ctx)
            except Exception as _he:                                  # noqa: BLE001
                ctx.log('一键提升地契/房契失败：%s' % _he)
        # ★★ 2026-10-08 三梦境盒发货改**"打开即发货"**（老板实测"打开的礼包没有生效"）：
        #   买=只卖盒子（进背包），发货统一在**使用礼包**时走
        #   RoleUseItem_Special → getWebReward(rewardType=3) → dream_world._web_reward
        #   认盒分发（pendingSupplies 记账 + item2 实名牌展示）→ 下次入梦自动放进梦内背包。
        #   这里不再记账——保留会与"打开"双份发放。
        #   （配套：三盒 type=特殊+rewardid；RoleUseItem_Special 主世界 nil 守卫补丁。）
        if iid in ('testpack_dreamsupply', 'testpack_dreamtreasure', 'testpack_dreamlamp'):
            _pill_effect = '打开背包里的礼包即可获得，下次入梦自动随行'
        return ctx.ok({
            'special_reward': {'itemId': iid, 'num': num},
            'total_yuanbao': _cur(ctx, YUANBAO),
            'remove_yuanbao': 0,
            # ★ 增量（不是余额！）：客户端 `TransCheck:buyItem` 的成功回调会按它扣
            #   客户端存档里的 `money`，这样"1 银两"在背包界面上看得见。
            #   用余额会把老板真正的碎银覆盖成服务端钱袋的数（两本账），所以只回增量。
            'remove_money': total,
            'activity': {},
        }, '★ 买测试礼包 %s x%d（-%d 银两，已入背包）%s'
           % (nm, num, total, ('　' + _pill_effect) if _pill_effect else ''))

    if iid in VOLUME_PRICE:
        st.setdefault('volumes', {})
        if iid in st['volumes']:
            return ctx.fail('你已经拥有%s了' % nm, '★ 买卷：%s 已解锁，不重复扣' % iid)
    have = _cur(ctx, YUANBAO)
    if have < total:
        return ctx.fail('元宝不足', '★ 买%s：%s 需要 %d 元宝，只有 %d'
                        % ('卷' if iid in VOLUME_PRICE else '商品', iid, total, have))
    if not _spend_cur(ctx, YUANBAO, total, ref=_E('extra')):
        return ctx.fail('元宝不足', '★ 买%s：扣减失败' % iid)
    if iid in VOLUME_PRICE:
        _n, _p, maps = VOLUME_PRICE[iid]
        st['volumes'][iid] = {'name': nm, 'maps': maps.split(';'), 'at': int(time.time())}
        _save(ctx, st)
        ctx.log('[商城] 买卷 %s(%s) -%d 元宝，解锁 %d 个副本'
                % (iid, nm, price, len(maps.split(';'))))
        return ctx.ok({'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                       'remove_yuanbao': price, 'activity': {}},
                      '★ 元宝买卷 %s（-%d 元宝，已解锁 %d 个副本）'
                      % (nm, price, len(maps.split(';'))))
    if iid in MALL_VIRTUAL:
        # ★ 虚拟商品（`itype=13`）：`StoreLayer.lua:364-365` 只弹一句"成功购买"，
        #   客户端**不会**去背包里找 ⇒ 服务端只记账、不塞背包（塞了反而是凭空多出来的物品）。
        st.setdefault('virtualGoods', {})
        rec = st['virtualGoods'].setdefault(iid, {'name': nm, 'total': 0})
        rec['total'] = int(rec.get('total') or 0) + num
        rec['at'] = int(time.time())
        _save(ctx, st)
        ctx.log('[商城] 买虚拟商品 %s(%s) x%d -%d 元宝（不进背包）' % (iid, nm, num, total))
        return ctx.ok({'special_reward': {}, 'total_yuanbao': _cur(ctx, YUANBAO),
                       'remove_yuanbao': total, 'activity': {}},
                      '★ 元宝买虚拟商品 %s x%d（-%d 元宝，不占背包）' % (nm, num, total))
    # 实体商品 / 礼包：真进背包，按数量给
    _grant(ctx, iid, num)
    ctx.log('[商城] 买 %s(%s) x%d -%d 元宝，已入背包' % (iid, nm, num, total))
    return ctx.ok({'special_reward': {'itemId': iid, 'num': num},
                   'total_yuanbao': _cur(ctx, YUANBAO),
                   'remove_yuanbao': total, 'activity': {}},
                  '★ 元宝买 %s x%d（-%d 元宝，已入背包）' % (nm, num, total))


def _ep_get_goods(ctx, st):
    iid = _s(ctx.args[0]) if ctx.args else _s(ctx.param('itemId'))
    if not iid:
        return ctx.fail('缺少 itemId', '★ get_goods：URL 没给 itemId')
    if _extra_goods(None, iid):
        _g = _extra_goods(None, iid)
        return ctx.ok(_extra_payload(ctx, iid),
                      '★ 额外商品 %s（%d 元宝）' % (_g[0], _g[1]))
    key = _key_of(iid)
    # ★ 官方货有两个键空间（shoplist 键 / storeItem 键），见 `is_known_goods`。
    #   原先只认 shoplist ⇒ 官方 44 件里的 34 件被拒 ⇒ 客户端弹「获得商品数据出错」。
    if not is_known_goods(key):
        return ctx.fail('未找到商品信息 id : %s' % iid,
                        '★ get_goods：%s 既不在 shoplist["Sheet1"] 也不在 storeItem["shangchengwupin"]' % iid)
    return ctx.ok(_goods_payload(ctx, key),
                  '★ 商品信息 %s（shoplist + storeItem 真价）' % _info(key)['name'])


def _ep_get_goods_2(ctx, st):
    iid = _s(ctx.args[0]) if ctx.args else _s(ctx.param('itemId'))
    if not iid:
        return ctx.fail('缺少 itemId', '★ get_goods_2：URL 没给 itemId')
    if _extra_goods(None, iid):
        d = _extra_payload(ctx, iid)
        d['mark'] = ctx.param('mark') if isinstance(ctx.param('mark'), dict) else {}
        return ctx.ok(d, '★ 额外商品 %s（同 get_goods）' % _extra_goods(None, iid)[0])
    key = _key_of(iid)
    if not is_known_goods(key):
        return ctx.fail('未找到商品信息 id : %s' % iid,
                        '★ get_goods_2：%s 既不在 shoplist 也不在 storeItem' % iid)
    d = _goods_payload(ctx, key)
    # 上行 others 里有经脉印记折扣/免单标记时，价格按她客户端算好的来（这里只回原价）
    d['mark'] = ctx.param('mark') if isinstance(ctx.param('mark'), dict) else {}
    return ctx.ok(d, '★ 商品信息2 %s（同 get_goods；others 只做回显）' % _info(key)['name'])


def _selfskill_prop_id(info, key):
    """这件商品是不是自创武学的创作/改良道具；是就返回 propMap 的 id。

    ★ 2026-10-28（老板反馈「购买的神功道具无法使用」）：
      官方「神功」页签的 4 件（神思卷轴/节源卷轴/弃定之书/重思之书）是
      `itype=12` 的**虚拟物品** —— 客户端 `StoreLayer.lua:362` 买完只弹一句
      "成功购买"，**不会**进背包；原来服务端也只往 `items_state.bag` 塞了一条
      客户端永远读不到的记录 ⇒ 买了等于没买。
      它们的真身是 `selfCreatedSkill/propMap.lua` 的道具，必须记进
      `inherit_skin_state.players[*].props`（`get_propList` 的唯一数据源）。
    """
    cands = []
    if isinstance(info, dict):
        cands.extend([info.get('itemId'), info.get('key')])
    cands.append(key)
    for cand in cands:
        try:
            import fz_api.inherit_skin as IS
            cid = IS._key(cand)
            if cid and IS.is_creation_prop(cid):
                return cid
        except Exception:                          # noqa: BLE001
            continue
    return ''


def _ep_buy_goods_3(ctx, st):
    """`buy_goods_3/<itemId>` —— `TransCheck.lua:322-347` 读：
    `data.special_reward`（回给回调）/`data.total_yuanbao`（`role:setAttr("yuanbao",...)`）/
    `data.remove_yuanbao`（免单判断）/`data.activity`（对象，`pairs` 后 `..` 拼中文名）。

    钱走 `items_currency.add_currency(ctx,'yuanbao',-price)`，货走 `add_count`。

    ★ 「关卡」页签卖的是**卷**（`volume_2` 声震武林卷…），它不是 `shoplist` 里的商品
      ⇒ 走下面 `_volume_buy` 那条分支：真扣元宝 + 真记解锁。
    """
    iid = _s(ctx.args[0]) if ctx.args else _s(ctx.param('itemId'))
    if not iid:
        return ctx.fail('缺少 itemId', '★ buy_goods_3：URL 没给 itemId')
    trans_id = _s(ctx.param('client_trans_id') or ctx.param('trans_id')
                  or ctx.param('transId'))
    if trans_id and trans_id in st.setdefault('transactions', {}):
        old = st['transactions'][trans_id]
        return ctx.ok({
            'special_reward': old.get('special_reward') or {},
            'total_yuanbao': _cur(ctx, YUANBAO),
            'remove_yuanbao': old.get('remove_yuanbao', 0),
            'activity': old.get('activity') or {},
        }, '★ 重复交易 %s：回放上次成功结果，不重复扣款' % trans_id)
    if _extra_goods(None, iid):
        # ★ 2026-11-16：限时礼包成功回执按 client_trans_id 记住；旧实现只有
        #   主分支写 `transactions`，礼包丢响应重试会再扣一次。
        #   `_extra_buy` 返回的是 `ctx.ok(...)` 二元组，不能直接 `.get`；用
        #   限购次数变化判断是否真的成功（失败不记回执）。
        _lp_before = (limit_package_buy_times(ctx, iid)
                      if iid in limit_packages() else None)
        _res = _extra_buy(ctx, st, iid)
        if trans_id and _lp_before is not None:
            _lp_after = limit_package_buy_times(ctx, iid)
            if _lp_after > _lp_before:
                _remember_tx(st, trans_id, special_reward={}, remove_yuanbao=0,
                             activity={})
                _save(ctx, st)
        return _res
    key = _key_of(iid)
    if not is_known_goods(key):
        return ctx.fail('未找到商品信息 id : %s' % iid,
                        '★ buy_goods_3：%s 既不在 shoplist 也不在 storeItem' % iid)
    num = max(1, _int(ctx.param('quantity') or ctx.param('num'), 1))
    info = _info(key)
    price = info['buyPrice'] or price_of(key, 'trader')
    total = price * num
    have = _cur(ctx, YUANBAO)
    if have < total:
        return ctx.fail('元宝不足', '★ 买商品：需要 %d 元宝，只有 %d' % (total, have))
    if not _spend_cur(ctx, YUANBAO, total, ref=_E('goods3')):
        return ctx.fail('元宝不足', '★ 买商品：扣减失败')
    # ★ 自创武学道具是虚拟物品（客户端 itype=12 不进背包）⇒ 记进道具池真账本。
    pid = _selfskill_prop_id(info, key)
    if pid:
        try:
            import fz_api.inherit_skin as IS
            got = IS.add_props(ctx, {pid: num})
            left = got.get(pid, 0)
        except Exception as e:                      # noqa: BLE001
            ctx.log('[商城] 自创道具入账失败 %s×%d：%s' % (pid, num, e))
            try:
                _add_cur(ctx, YUANBAO, total, ref=_S('goods3_refund'))
            except Exception:                       # noqa: BLE001
                pass
            return ctx.fail('自创道具入账失败：%s' % e,
                            '★ 买自创道具入账失败（已退款）：%s' % e, errcode=1)
        ctx.log('[商城] 买自创道具 %s(%s) ×%d -%d 元宝 ⇒ 道具池 %d'
                % (pid, info['name'], num, total, left))
        _remember_tx(st, trans_id, special_reward={}, remove_yuanbao=total, activity={})
        _save(ctx, st)
        return ctx.ok({
            'special_reward': {},
            'total_yuanbao': _cur(ctx, YUANBAO),
            'remove_yuanbao': total,
            'activity': {},
        }, '★ 元宝购买《%s》×%d（-%d 元宝，已放入自创道具池，共 %d）'
           % (info['name'], num, total, left))
    _grant(ctx, key, num)
    _remember_tx(st, trans_id, special_reward={}, remove_yuanbao=total, activity={})
    _save(ctx, st)
    return ctx.ok({
        'special_reward': {},
        'total_yuanbao': _cur(ctx, YUANBAO),
        'remove_yuanbao': total,
        'activity': {},
    }, '★ 元宝购买 %s×%d（-%d 元宝，真发货）' % (info['name'], num, total))


def _ep_check_fail_transaction_2(ctx, st):
    """`check_fail_transaction_2/<transType>` —— `TransCheck.lua:246-268` 的 errcode 语义：
    -1 参数错误 / 0 无异常 / 1 不存在 trans_id / 3 不存在福利 trans_id / 7 非法 event_id
    … 其中 0/1/3/5/7/8 她都会把本地凭证删掉。这里没有官方 DB，按"凭证不存在"回 1，
    语义与她注释一致（她会 `updateTrans(FAILED)`，不会卡界面）。
    """
    typ = _s(ctx.args[0]) if ctx.args else '1'
    oid = _s(ctx.param('trans_id') or ctx.param('order_id'))
    if not oid:
        return ctx.fail('参数错误', '★ 校验交易：上行缺 trans_id', errcode=-1)
    if oid in st.get('transactions', {}):
        # 客户端交易号（TransCheck:setTrans 生成）已在 _ep_buy_goods_3 成功记录。
        # 必须回 0（无异常），否则客户端会把已完成交易判 FAILED、删本地凭证并重试。
        return ctx.ok({'trans_id': oid, 'transType': typ},
                      '★ 校验交易 %s：已完成（回放成功）' % oid)
    if oid in st.get('orders', {}):
        st['orders'].pop(oid, None)
        _save(ctx, st)
        return ctx.ok({'trans_id': oid, 'transType': typ},
                      '★ 校验交易 %s：服务端有此订单，已核销' % oid)
    return ctx.fail('不存在trans_id', '★ 校验交易 %s：服务端没有该订单记录（errcode=1 她会删本地凭证）'
                    % oid, errcode=1)


# ===========================================================================
# 江湖名士（月卡，`get_jhms_desc` / `get_jhms_reward`）
# ===========================================================================
# 江湖名士每日福利 —— 她客户端字段名与中文名来自
# `YueKaLayer.lua:246-339`（title_receive_per_day.yuanbao/money/exp/pot/yinpiao）
# 与 `Role.lua getCHAttrName`。这里的**数量**取自她表里真实存在的奖励道具，
# 不编造"官方数值"：每日元宝/碎银按她钱袋子的真实现值回读。
def _official_jhms_desc():
    """内容层里的**官方名士面板**（`data/content/privilege.json`）。

    官方 `get_jhms_desc` 实测给齐了 `YueKaLayer` 需要的全部字段：
      `title_name{title,desc}` / `title_receive_per_day{yuanbao,money,exp,pot,meiyu,yinpiao}`
      / `title_receive_once_prize{fuyuandan,jingli_max,desc}` / `title_extra_rights[12 条]`
      / `title_status{expired_time,price_desc,refresh_time,...}` / `product_id` / `canBuy`

    ★ 我们原来那份是手写的：每日福利全 0、特权只写了 4 条 —— 这就是「说明文本缺失数据」。
    """
    try:
        import fz_api.store as _ST
        d = _ST.get_content('privilege')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_jhms_desc')
        if ep:
            data = (ep.get('payload') or {}).get('data')
            if isinstance(data, dict) and data:
                return dict(data)
    except Exception:                              # noqa: BLE001
        pass
    return {}


def _ep_get_jhms_desc(ctx, st):
    """`get_jhms_desc` —— 名士面板。

    ★★ 2026-10-21：**官方内容层优先**（每日福利/特权/产品号全部来自官方抓包）；
      到期时间用**本账号的账本**覆盖（`privileges.yueka`，按 uuid 隔离）。

    ★ 关于「申请」按钮：官方那条路是 `checkPaySign → IosPurchase_SetCallback`，
      也就是**应用商店内购**。私服没有支付渠道，那条路物理上不可能通
      （回调永远不会触发，客户端会永远停在「正在充值,请稍后」）。
      所以这里诚实地把 `canBuy` 置 false，并把 `message` 改成指路文案——
      玩家仍然可以通过**商城用元宝买「江湖名士(30天)」**获得身份。
    """
    now = int(time.time())
    try:
        expired = int(privilege_expired(ctx).get('yueka_expired_time') or 0)
    except Exception:                              # noqa: BLE001
        expired = 0
    if expired <= now:
        expired = 0

    off = _official_jhms_desc()
    if off:
        off['title_status'] = dict(off.get('title_status') or {})
        off['title_status']['expired_time'] = expired
        # ★★ 2026-10-21 用户决策：**「申请」按钮要能用**。
        #   之前置 false 会让客户端直接弹一句"本私服用元宝开通…"，等于把入口堵死。
        #   现在置 true ⇒ 客户端照原版流程调 `check_pay_sign(product_id)`，
        #   而服务端已在 `check_pay_sign` 里**当场开通 +30 天并返回 errcode 0**
        #   （充值短路，见 `_ep_check_pay_sign`）—— 服务端状态立即生效，
        #   不依赖那次永远不来的 IAP 回调。
        off['canBuy'] = True
        off['message'] = ''
        off.setdefault('status', 'OPEN')
        off.setdefault('errmsg', '')
        return ctx.ok(off, '★ 江湖名士（官方内容层）：每日 元宝%s/碎银%s/经验%s/潜能%s，特权 %d 条，到期 %s'
                      % ((off.get('title_receive_per_day') or {}).get('yuanbao'),
                         (off.get('title_receive_per_day') or {}).get('money'),
                         (off.get('title_receive_per_day') or {}).get('exp'),
                         (off.get('title_receive_per_day') or {}).get('pot'),
                         len(off.get('title_extra_rights') or []),
                         time.strftime('%Y-%m-%d', time.localtime(expired)) if expired else '未拥有'))

    # —— 回退：没有官方内容层时的最小结构（保证面板不崩）——
    return ctx.ok({
        'eleven': False, 'status': 'OPEN', 'errmsg': '',
        'title_name': {'title': '江湖名士', 'desc': '武林中声名远播之人方可获此称号。'},
        'title_receive_per_day': {'yuanbao': 0, 'money': 0, 'exp': 0, 'pot': 0, 'yinpiao': 0},
        'title_receive_once_prize': {'fuyuandan': 0, 'desc': '开通即赠福缘丹'},
        'title_extra_rights': ['每日可领取名士福利', '专属称号「江湖名士」'],
        'title_status': {'expired_time': expired, 'refresh_time': '', 'price_desc': '',
                         'not_received_days': 0, 'notjia_received_days': 0,
                         'today_not_received_days': 0},
        'canBuy': False,
        'message': '本私服用元宝开通：商城 → 江湖名士(30天)。',
        'product_id': 'fzjh_yueka',
    }, '江湖名士：回退结构（未找到官方内容层）')


def _ep_get_jhms_reward(ctx, st):
    """`get_jhms_reward` —— `YueKaLayer.lua:562-607` 只看 errcode。"""
    oid = _s(ctx.param('trans_id'))
    days = max(1, _int(ctx.param('days'), 1))
    y = st.setdefault('yueka', {})
    if _int(y.get('expired_time'), 0) <= int(time.time()):
        return ctx.fail('尚未开通江湖名士', '★ 名士补领：未开通（她只 PopText，不崩）')
    return ctx.ok({'trans_id': oid, 'days': days}, '★ 名士补领 %d 天' % days)


# ===========================================================================
# 制作组（面具材料商人 / 制作组 NPC 副本）
# ===========================================================================
MASK_ITEMS = 5


def _ep_get_mask_list(ctx, st):
    """`get_mask_list` —— `ZhiZuoZu.lua:359-429` 读：
    `data.status`(串 "OPEN") / `data.points`(数，江湖美誉) / `data.yuanbao`(数，刷新价)。

    货架 = 她 `ZhiZuoZu.lua:177-207` 写死的 28 个 `cailiao200_XX` 里当天上架的
    （她本地也是按 `role:getDayFlag("制作组商人道具列表")` 抽的，见 `:435-457`）。
    """
    m = st.setdefault('mask', {})
    now = int(time.time())
    day = _game_day(now)
    if _int(m.get('day'), -1) != day or not m.get('keys'):
        m['day'] = day
        m['keys'] = _pick('mask-%d' % day, CAILIAO, MASK_ITEMS)
        _save(ctx, st)
    return ctx.ok({
        'status': 'OPEN',
        'points': _cur(ctx, MEIYU),
        'yuanbao': 50,
        'list': list(m.get('keys') or []),
    }, '★ 制作组商人：今日上架 %d 件材料（cailiao200_XX 她自己的 28 件表）'
       % len(m.get('keys') or []))


def _ep_refresh_mask_list(ctx, st):
    """`refresh_mask_list` —— `ZhiZuoZu.lua:407-419` 只看 errcode；刷新费 50 元宝。"""
    oid = _s(ctx.param('order_id'))
    price = 50
    if not _spend_cur(ctx, YUANBAO, price, ref=_S('mask_refresh')):
        return ctx.fail('元宝不足', '★ 刷新制作组商人：需要 %d 元宝' % price)
    m = st.setdefault('mask', {})
    m['seq'] = _int(m.get('seq'), 0) + 1
    m['keys'] = _pick('mask-%d-%d' % (_game_day(), m['seq']), CAILIAO, MASK_ITEMS)
    _save(ctx, st)
    return ctx.ok({'order_id': oid, 'list': list(m['keys'])},
                  '★ 刷新制作组商人（-%d 元宝）：%d 件' % (price, len(m['keys'])))


def _ep_get_npc_list(ctx, st):
    """`get_npc_list` —— `ZhiZuoZu.lua:240-252` 读 `data["data1"]` / `data["data2"]`。

    `data1` = npcId → 副本房间/茅房 id（`addRoleToMap` :278-286 读 `NpcList.maofang`
    与 `NpcList.npc_id_user`，还有 `ZhiZuoZuRoleList[npcId].fbId`）；
    `data2` = npcId → 累计任务次数（`addTaskTotalCount` :254-269 读 `tonumber(v)`）。
    NPC 清单 = 她 `ZhiZuoZu.lua:13-175` 写死的 20 个制作组成员。
    """
    z = st.setdefault('npc_records', {})
    # ★ 2026-12-09：`add_npc_record` 由 map_shop 接管（dispatch 顺序），它把
    #   当日 `sum` 与累计 `total` 写在 `map_shop_state.npc_record`；本函数
    #   以前读 shop_store 自己的 `npc_records` ⇒ 累计次数永远是 0。
    #   以 map_shop 的 total 为准，旧 state 仅作迁移兜底。
    try:
        _mz = ctx.load_json('map_shop_state.json', {}) or {}
        _mzmap = _mz.get('npc_record') if isinstance(_mz, dict) else {}
    except Exception:                             # noqa: BLE001
        _mzmap = {}
    if not isinstance(_mzmap, dict):
        _mzmap = {}
    npcs = _zhizuozu_npcs()
    data1 = {}
    data2 = {}
    for npc in npcs:
        data1[npc] = {
            'npcId': npc,
            'roomId': _ZNZ_ROOMS.get(npc, {}).get('roomId', ''),
            'fbId': _ZNZ_ROOMS.get(npc, {}).get('fbId', ''),
            'maofangId': _ZNZ_ROOMS.get(npc, {}).get('maofangId', ''),
        }
        rec = z.get(npc) if isinstance(z.get(npc), dict) else {}
        mzrec = _mzmap.get(npc) if isinstance(_mzmap.get(npc), dict) else {}
        data2[npc] = max(_int(mzrec.get('total'), 0), _int(rec.get('total'), 0))
    # ★ 2026-11-25（接口审计 SS-03）：客户端 `ZhiZuoZu.lua:278` 把
    #   `NpcList.maofang` 当 **npcId** 去查 `ZhiZuoZuRoleList[...]`，
    #   以前下发的是 maofangId（fb200r11_1）⇒ 索引 nil 后 .maofangId 抛错。
    #   找一个 maofangId 等于该房间的 npcId；没有就回标准空值。
    _maofang_npc = next(
        (n for n, v in _ZNZ_ROOMS.items()
         if _s(v.get('maofangId')) == _ZNZ_ROOMS_MAOFANG), 'npc_nil')
    data1['maofang'] = _maofang_npc
    npc_id_user = {n: 1 for n in npcs}
    data1['npc_id_user'] = npc_id_user
    return ctx.ok({'data1': data1, 'data2': data2},
                  '★ 制作组列表：%d 名成员（她 ZhiZuoZu.lua 写死的表）' % len(npcs))


def _ep_add_npc_record(ctx, st):
    """`add_npc_record/<npcId>` —— `SpecialModule.lua:68-71` 读 `data.npc_sum`（今日次数）。"""
    npc = _s(ctx.args[0]) if ctx.args else _s(ctx.param('npcId') or ctx.param('npc_id'))
    if not npc:
        return ctx.fail('缺少 npcId', '★ 制作组记录：URL 没给 npcId')
    z = st.setdefault('npc_records', {})
    rec = z.get(npc) if isinstance(z.get(npc), dict) else {}
    day = _game_day()
    if _int(rec.get('day'), -1) != day:
        rec = {'day': day, 'today': 0, 'total': _int(rec.get('total'), 0)}
    rec['today'] = _int(rec.get('today'), 0) + 1
    rec['total'] = _int(rec.get('total'), 0) + 1
    z[npc] = rec
    _save(ctx, st)
    return ctx.ok({'npc_sum': rec['today'], 'total': rec['total'], 'npcId': npc},
                  '★ 制作组 %s 今日第 %d 次（累计 %d）' % (npc, rec['today'], rec['total']))


# 她 `ZhiZuoZu.lua:13-175` 的 20 个制作组成员（npcId + 副本位）
_ZNZ_ROOMS = {
    'npc200_16': {'fbId': 'fb200r02_1', 'maofangId': 'fb200r11_1', 'roomId': 'fb200_02'},
    'npc200_17': {'fbId': 'fb200r02_2', 'maofangId': 'fb200r11_2', 'roomId': 'fb200_02'},
    'npc200_13': {'fbId': 'fb200r03_1', 'maofangId': 'fb200r11_3', 'roomId': 'fb200_03'},
    'npc200_14': {'fbId': 'fb200r03_2', 'maofangId': 'fb200r11_4', 'roomId': 'fb200_03'},
    'npc200_22': {'fbId': 'fb200r03_3', 'maofangId': 'fb200r11_5', 'roomId': 'fb200_03'},
    'npc200_06': {'fbId': 'fb200r04_1', 'maofangId': 'fb200r11_6', 'roomId': 'fb200_04'},
    'npc200_10': {'fbId': 'fb200r06_1', 'maofangId': 'fb200r11_7', 'roomId': 'fb200_06'},
    'npc200_15': {'fbId': 'fb200r06_2', 'maofangId': 'fb200r11_8', 'roomId': 'fb200_06'},
    'npc200_12': {'fbId': 'fb200r07_1', 'maofangId': 'fb200r11_9', 'roomId': 'fb200_07'},
    'npc200_25': {'fbId': 'fb200r08_1', 'maofangId': 'fb200r11_10', 'roomId': 'fb200_08'},
    'npc200_21': {'fbId': 'fb200r09_1', 'maofangId': 'fb200r11_11', 'roomId': 'fb200_09'},
    'npc200_03': {'fbId': 'fb200r12_1', 'maofangId': 'fb200r11_12', 'roomId': 'fb200_12'},
    'npc200_04': {'fbId': 'fb200r12_2', 'maofangId': 'fb200r11_13', 'roomId': 'fb200_12'},
    'npc200_05': {'fbId': 'fb200r13_1', 'maofangId': 'fb200r11_14', 'roomId': 'fb200_13'},
    'npc200_26': {'fbId': 'fb200r13_2', 'maofangId': 'fb200r11_15', 'roomId': 'fb200_13'},
    'npc200_18': {'fbId': 'fb200r14_1', 'maofangId': 'fb200r11_16', 'roomId': 'fb200_14'},
    'npc200_20': {'fbId': 'fb200r16_1', 'maofangId': 'fb200r11_17', 'roomId': 'fb200_16'},
    'npc200_23': {'fbId': 'fb200r16_2', 'maofangId': 'fb200r11_18', 'roomId': 'fb200_16'},
    'npc200_19': {'fbId': 'fb200r17_1', 'maofangId': 'fb200r11_19', 'roomId': 'fb200_17'},
    'npc200_24': {'fbId': 'fb200r18_1', 'maofangId': 'fb200r11_20', 'roomId': 'fb200_18'},
}
_ZNZ_ROOMS_MAOFANG = 'fb200r11_1'


def _zhizuozu_npcs():
    return sorted(_ZNZ_ROOMS.keys(), key=lambda x: _int(x.split('_')[-1], 0))


# ===========================================================================
# 贡献商人（师门 NPC / 游侠 NPC 交易，`SalesLayer`）
# ===========================================================================
DEVOTE_ITEMS = 9


_ITEM_TYPE_MAP = None


def _item_type_map():
    """`mapItemAttr/Items.lua` 的 itemId → type（客户端 `Role_Item` 入包路由用）。"""
    global _ITEM_TYPE_MAP
    if _ITEM_TYPE_MAP is not None:
        return _ITEM_TYPE_MAP
    out = {}
    try:
        t = _lua(os.path.join(RES_ROOT, 'map', 'mapItemAttr', 'Items.lua')) or {}
        if isinstance(t, dict) and isinstance(t.get('Sheet1'), dict):
            t = t['Sheet1']
        if isinstance(t, dict):
            for k, v in t.items():
                if not isinstance(v, dict):
                    continue
                iid = _s(v.get('id')) or _s(k)
                typ = _s(v.get('type'))
                if iid and typ:
                    out[iid] = typ
    except Exception:                              # noqa: BLE001
        pass
    _ITEM_TYPE_MAP = out
    return out


_DEVOTE_POOL = None


def _devote_pool():
    """贡献商人（SalesLayer）只卖**秘籍残页**。

    SalesLayer 的左栏是 `role.zhaoShuXiang`（招式书箱），`connectToUserData`
    会把整表写回书箱；非残页商品进去后任何界面都不显示。这里与客户端容器
    对齐：只抽 `Items.lua` 里 `type=秘籍残页` 且客户端认得的货。
    """
    global _DEVOTE_POOL
    if _DEVOTE_POOL is not None:
        return _DEVOTE_POOL
    types = _item_type_map()
    out = []
    for k in _cat(T_ITEM, T_SPECIAL, T_SERVER_ITEM):
        info = _info(k)
        iid = _s(info.get('itemId'))
        if types.get(iid) == '秘籍残页':
            out.append(k)
    _DEVOTE_POOL = out
    return out


def _devote_rows(ctx, st, typ, menpai):
    d = st.setdefault('devote', {})
    now = int(time.time())
    day = _game_day(now)
    sk = '%s|%s' % (typ, menpai)
    node = d.get(sk)
    if not isinstance(node, dict) or _int(node.get('day'), -1) != day:
        node = {'day': day,
                'keys': _pick('devote-%s-%d' % (sk, day), _devote_pool(), DEVOTE_ITEMS)}
        d[sk] = node
        _save(ctx, st)
    rows = []
    types = _item_type_map()
    sold = node.get('sold') if isinstance(node.get('sold'), dict) else {}
    for k in [x for x in (node.get('keys') or []) if x in goods()]:
        info = _info(k)
        price = price_of(k, 'trader')
        rows.append({
            'id': _int(k, 0),
            'itemId': info['itemId'],
            'name': info['name'],
            'dsc': info['dsc'],
            'unit': info['unit'],
            # `SalesLayer.lua:344-442` 读 name/dsc/buyPrice/salePrice；:608 读 status==0 才显示
            'buyPrice': price,
            'salePrice': max(1, price // 2),
            'priceUnit': info['priceUnit'] if info['buyPrice'] > 0 else MONEY,
            'type': types.get(info['itemId']) or '',
            # 当日已售出的货置 1（客户端只渲染 status==0），防止买完 refreshLayer 后无限重买。
            'status': 1 if sold.get(_s(k)) else 0,
            'count': 1,
        })
    return rows


def _ep_get_devote_list(ctx, st):
    """`get_devote_list` —— `SalesLayer.lua:631-651` 读 `data.list` + `data.yuanbao`。

    `type`：1=师门商人（`RoleObserveModel.lua:1220` TYPE_TEACHER）2=游侠/地图商人
    （`RoleObserveModel.lua:768` TYPE_MAP_SELLER）。货币默认贡献点（`SalesLayer.lua:75`）。
    """
    typ = _s(ctx.param('type') or ctx.param('dtype')) or '1'
    menpai = _s(ctx.param('menpai')) or _s(ctx.param('familyId')) or 'youxia'
    rows = _devote_rows(ctx, st, typ, menpai)
    # ★★ 2026-10-03 修「师门刷新要花全部元宝」真凶：这里原来把**玩家元宝余额**
    #   原样塞进 `yuanbao` 字段，而客户端 `SalesLayer:635 setTextDesc(data.yuanbao)`
    #   把它当**刷新价**显示 ⇒ 面板显示"或花费198089元宝"（198089=客户当时的余额）。
    #   老板定案：刷新 0 元宝（0 点自动刷新或 0 元宝）。
    return ctx.ok({'list': rows, 'yuanbao': 0},
                  '★ 贡献商人(type=%s, %s)：%d 件（shoplist 真道具，刷新 0 元宝）'
                  % (typ, menpai, len(rows)))


def _ep_get_devote_list_by_yuanbao(ctx, st):
    """`get_devote_list_by_yuanbao` —— `SalesLayer.lua:657-690` 元宝刷新后同样读
    `data.list` + `data.yuanbao`。"""
    typ = _s(ctx.param('type') or ctx.param('dtype')) or '1'
    menpai = _s(ctx.param('menpai')) or 'youxia'
    oid = _s(ctx.param('order_id'))
    # ★ 2026-10-03 老板定案：元宝刷新也改 **0 元宝**（原来扣 20）
    d = st.setdefault('devote', {})
    sk = '%s|%s' % (typ, menpai)
    _devote_rows(ctx, st, typ, menpai)
    previous = set((d.get(sk) or {}).get('keys') or [])
    # ★ 2026-10-26：以前 pop 掉节点后 `_devote_rows` 又用**当天固定 seed**
    #   重新抽，抽出来还是同一批 ⇒ 点「立即刷新」看起来没反应。
    #   这里用秒级 seed 直接换一批，再交给 `_devote_rows` 读。
    day = _game_day()
    seq = _int(d.get('refresh_seq'), 0) + 1
    d['refresh_seq'] = seq
    pool = _devote_pool()
    seed = 'devote-refresh-%s-%d-%d-%d' % (sk, day, seq, int(time.time()))
    keys = _pick(seed, pool, DEVOTE_ITEMS)
    if set(keys) == previous:
        alternatives = [key for key in pool if key not in previous]
        if keys and alternatives:
            keys[-1] = _pick(seed, alternatives, 1)[0]
    d[sk] = {'day': day, 'sold': {}, 'keys': keys}
    # ★ 2026-10-27：刷新结果必须落盘；以前只改内存，下一次 get_devote_list
    #   （买卖后必刷新 / 重开面板）会从磁盘读回旧货，表现为「刷新没生效」。
    _save(ctx, st)
    rows = _devote_rows(ctx, st, typ, menpai)
    return ctx.ok({'list': rows, 'yuanbao': 0, 'order_id': oid},
                  '★ 元宝刷新商人(type=%s, %s)：%d 件（0 元宝）' % (typ, menpai, len(rows)))


# ===========================================================================
# 路由
# ===========================================================================
_HANDLERS = {
    'black_market_store': _ep_black_market_store,
    'buy_black_goods': _ep_buy_black_goods,
    'get_mingbi_list': _ep_get_mingbi_list,
    'buy_mingbi_goods': _ep_buy_mingbi_goods,
    'get_merit_goods': _ep_get_merit_goods,
    'buy_merit_goods': _ep_buy_merit_goods,
    'get_sect_exchangeStore': _ep_get_sect_exchangeStore,
    'buy_sect_exchangeGoods': _ep_buy_sect_exchangeGoods,
    'get_sect_merit_store': _ep_get_sect_merit_store,
    'trader_store': _ep_trader_store,
    'buy_trader_goods': _ep_buy_trader_goods,
    'buy_matters': _ep_buy_matters,
    'matters_shop_info': _ep_matters_shop_info,
    'get_prestige_goods': _ep_get_prestige_goods,
    'buy_prestige_goods': _ep_buy_prestige_goods,
    'buy_npc_goods': _ep_buy_npc_goods,
    'del_buy_npc_time': _ep_del_buy_npc_time,
    'get_storage_box': _ep_get_storage_box,
    'buy_storage_box': _ep_buy_storage_box,
    'buy_mask_piece_2': _ep_buy_mask_piece_2,
    'get_ckitems_list': _ep_get_ckitems_list,
    'get_order_id': _ep_get_order_id,
    'rollback_order_status': _ep_rollback_order_status,
    'get_reward_2': _ep_get_reward_2,
    'get_applestore_list': _ep_applestore_list,
    'get_jhms_desc': _ep_get_jhms_desc,
    'get_jhms_reward': _ep_get_jhms_reward,
    'get_goods': _ep_get_goods,
    'get_goods_2': _ep_get_goods_2,
    'check_pay_sign': _ep_check_pay_sign,
    'buy_goods_3': _ep_buy_goods_3,
    'check_fail_transaction_2': _ep_check_fail_transaction_2,
    'get_buy_order_id': _ep_get_buy_order_id,
    'get_mask_list': _ep_get_mask_list,
    'refresh_mask_list': _ep_refresh_mask_list,
    'get_npc_list': _ep_get_npc_list,
    'add_npc_record': _ep_add_npc_record,
    'get_devote_list': _ep_get_devote_list,
    'get_devote_list_by_yuanbao': _ep_get_devote_list_by_yuanbao,
}


def handle(ctx):
    ep = ctx.endpoint
    fn = _HANDLERS.get(ep)
    if fn is None:
        return None
    st = _st(ctx)
    return fn(ctx, st)
