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
"""物品 / 背包 / 货币 —— 服务端物品表、背包与仓库存取、货币增减、使用/兑换/合成、扩容。

**为什么要有这个模块**：经脉（养真丹/行功散）、师门建设（建材）、家园（银票/家具道具）、
商店/礼盒…… 全都得"真扣东西"。这里把**物品与货币的账**集中到一处，并导出函数给别的模块调用，
把以前的"只记账不校验"换成真校验、真扣减。

===========================================================================
一、契约（逐个读过她客户端源码 + `HttpManager.lua` 的 URL，不是猜的）
===========================================================================
| 接口(URL 末段) | 上行 | 她读的 `data.字段`（类型） | 出处 |
|---|---|---|---|
| `useItem`                    | POST `{dataVer,codeVer,itemId}` | —（`__saveAction(data.dataVer)` ⇒ **dataVer 必须是数字**，否则 `setDataVersion` 里 `error()` 打断协程 ⇒ 面板卡死） | `ServerActionSystem.lua:438` / `XinShenSystem.lua:167` / `XinShenRecoveryPresenter.lua:142` |
| `use_shop_goods`             | GET `/use_shop_goods/<itemId>` | —（只看 errcode/errmsg） | `HttpManager.lua:471` / `MapAddNpcAndItem.lua:444` |
| `view_currency_by_type`      | POST `{currency_type,currencyVersion}` | `number`(数) `limitNumber`(数，`data.number.."/"..data.limitNumber` ⇒ **给 nil 会 attempt to concatenate**) `costYb`(数，`if costYb == nil then return end` ⇒ 给 nil 兑换弹窗直接不显示) | `RoomUpgradeLayer.lua:87` `TaiQingTaiLayer.lua:76` `DecorativeBoxLayer.lua:666` `HomelandModule.lua:290` |
| `update_currency_by_type`    | POST `{action,currency={cType=count},addType}` | `zjjifen`(数；`Helper:getDef(data.zjjifen,0)==0` ⇒ 0 会提示"今日所得功绩已达上限") | `BaseResults.lua:760`；`MingBiRecycleLayer.lua:352`(冥币回收) `ServantModule.lua:381`(spcl) 等 20 处只看 errcode |
| `add_currency_by_type`       | POST `{currency={mingbi=num}}` | —（只看 errcode） | `HttpManager.lua:1946` |
| `add_currency_number`        | POST `{currency,addType,params}` | `currency`(**对象** `{币种={value=数,count=数,desc=串}}`；`for c,v in pairs(data.currency)` 且读 `v.value` `v.count` `v.desc`) | `FestivalModule.lua:2777` `TaskModule.lua:959` `JiangHuGuaiKeModel.lua:65` 等 9 处 |
| `exchange_yinpiao`           | POST `{number,type}` | `get_yinpiao`(数) `next_yuanbao`(数，仅 `type=="yuanbao"` 分支读) | `HomelandModule.lua:249`(cheque) / `:312`(yuanbao) |
| `getItemCount`               | POST `{dataVer,codeVer,itemId}` | 回 `{count=数, limit=数}`；**`limit` 给 nil 会 `error("该心神道具未设置上限")`** | `RoleUseItem_XinShenLiHe.lua:55` |
| `getItemMap`                 | POST `{}` | `itemMap`(**对象** `{itemId={count=数,limit=数}}`) | `LianGongPresenter.lua:817` / `XinShenPresenter.lua:256` |
| `addItemCount`               | POST `{itemId,count,dataVer,codeVer}` | `dataVer`(数) | `ServerActionSystem.lua:419` |
| `refreshItemMapCache`        | POST `{dataVer,codeVer}` | `dataVer`(数) | `ControllLayer.lua:2831` |
| `check_goods_valid`          | POST `{itemIds=[...]}` | `data` 本身是**数组**，元素 `{itemId=串, number=数}`（`pairs`/`ipairs` 两种读法都有） | `BaseItem.lua:630` `FestivalModule.lua:680` `QiXiFestival.lua:174` |
| `consume_special_props`      | POST `{itemId,number,currencyVersion}` | `rewards`(**数组**，元素 `{id=串, num=数}`)；`id` 必须能被她 `SkillBreakThroughResManager:getBreakThroughItem(id)` 查到，否则 `.name` 抛错 | `RoleUseItem_XuJuanLiHe.lua:16` |
| `special_item_exchange`      | POST `{exchangeItems,targetItems}` | `targetItems`(**数组** `{id,num}`)；errcode 1=非法 2=达到上限 | `CommonResults.lua:3717` |
| `upgrade_user_bag`           | POST `{type,level}` | `count`(数) `currency`(数；`data.currency==1` ⇒ 碎银) | `Bag.lua:41` / `WareHouse.lua:43` |
| `beput_ckitems`              | POST `{itemId,total,info,ckname,ver}` | `ver`(数) `update_time`(数) | `CangYiGeModel.lua:284` `ShenBingRepair.lua:325` |
| `outgoing_ckitems`           | POST `{itemId,count,ckname,ver}` | `ver`(数) `itemId`(串) `total`(数) | `CangYiGeModel.lua:217` `XuanBingDongModel.lua:316` |
| `del_ckitems`                | POST `{ckname}` | — | `TestLayer.lua:9764` |
| `get_server_resource_count`  | POST `{itemList,dataVer,currencyVersion}` | `countData`(**数组** `{id,type,count}`)；少一条她就 `error("商品资源id异常…")` | `DuplicatePurchaseCheck701.lua:50` |

**没有 `sellItem` 这个接口**：她客户端里"卖东西"没有独立 URL（`RecycleDeadCurrencyGoods` 在
`MingBiRecycleLayer.lua:369` 已被注释掉，冥币回收改走 `update_currency_by_type`；卖给 NPC 是
`buy_npc_goods` 的反向流程，背包扣减在客户端本地做）。所以本模块把"卖"做成**导出函数**
`sell_price()/sell_item()`（价格取她表里的 `salePrice`），供别的模块直接调用。

===========================================================================
二、内容全从她自己的表来
===========================================================================
* `res/script/store/shoplist.lua` → `["Sheet1"]`（**2228 件**）
  键就是她 `GoodsHelper:getGoodsResClass(id)` 查的那个 id（形如 `"300002"`），
  字段 `id/itemId/itype/name/dsc/icon/viewtype/extra/searchcondition`。
  `GoodsHelper.lua:34` 明确 `index = tostring(id)` → `shoplistRes[index]`，找不到就 `error`。
  例：`300002`=流云甘露(liuyunganlu)、`300005`=行功散(xinggongsan)、`400039`=养真丹(ygpill)。
* `res/script/store/storeItem.lua` → `["shangchengwupin"]`：按 **itemId** 索引的商城物品
  （`xinggongsan/liuyunganlu/jingxinwan/yinpiao1…`，带 `buyPrice/salePrice/att/value`）。
* `res/script/map/mapItemAttr/Items.lua`：按 **itemId** 索引的任务/师门物品（`shimenwupin29…`）。
  这文件 2.2MB 且带 `[=[ ]=]` 长串，全量解析要 20s ⇒ 本模块**只建索引、按需切一条**解析。
* `res/script/others/monetarymanagement.lua` → `["Sheet1"]`：货币管理表
  （`currencyId/name/desc/icon/totalLimit`，`CurrencyUtil.lua:3` 用的就是它）
  ⇒ `limitNumber` 用它；`zongheng`(雪矾) `totalLimit=144`。
* `res/script/others/bagUpgrade.lua["背包"]` / `wareHouseUpgrade.lua["仓库"]`
  → `{id=等级, bagcount=格数, count=花费, currency=货币(1碎银/2元宝)}`（各 31 档，1000~1030）。
* `res/script/map/mapItemAttr/homeland.lua`：**家具道具**（484 件，按 `jjId` 索引，
  带 `name/dsc/buyPrice`）—— 家园"摆家具"消耗的那类东西。
* `res/script/skill/mindRecoverItems.lua["心神回复道具"]` → `minditem1..4`（清心散…）。
* `res/script/skill/breakThroughItems.lua["Items"]` → `consume_special_props` 发的续卷。
* `app/models/role/Role.lua:1885-1991` 的 `getCHAttrName` 表 → 币种中文名兜底。

===========================================================================
三、状态（真写盘）
===========================================================================
* `work/items_state.json`（本模块独占）：
  `bag`   —— 她的包袱（**键 = shoplist Sheet1 的数字键**，没有商品号的物品才用 itemId）
  `serverItems` —— 服务端物品表 `{itemId:{count,limit}}`（`getItemMap/useItem/addItemCount` 用的就是它）
  `localItems` —— 服务端不掌握、按"她客户端已校验"放行的物品名（见第五节 2）
  `warehouse` / `ck`（入库仓：cangyige/xuanbingdong… 带 `ver`）
  `bagLevel` / `warehouseLevel` / `log`
  ※ 同一件东西**只记一处**：`itemId` 进了 `serverItems` 就从 `bag` 里去掉，
    否则 `get_count("400039")`（养真丹商品键）和 `get_count("ygpill")` 会给出两个数。
* `work/homeland_state.json` → `currency`：**钱袋子与 `fz_boot_server.py:405` 和
  `homeland_life.py` 共用同一份**（她的 `view_currency_by_type` 本来就只该有一个数），
  本模块读改写回，不新造第二份钱。

===========================================================================
四、导出的函数（别的模块直接 `from fz_api import items_currency as IC` 用）
===========================================================================
    IC.get_count(ctx, item_id) -> int          # item_id 收 "300002" 也收 "liuyunganlu"
    IC.add_count(ctx, item_id, n) -> int|None  # n<0 是消耗；不够返回 None（不改盘）
    IC.spend(ctx, item_id, n) -> bool          # add_count 的布尔包装
    IC.grant(ctx, item_id, n) -> int           # = add_count(ctx, id, +n)
    IC.get_currency(ctx, kind) -> int          # kind: 'yuanbao'/'yinpiao'/'money'/…
    IC.add_currency(ctx, kind, n) -> int|None  # 不够返回 None
    IC.set_currency(ctx, kind, v) -> int
    IC.item_info(item_id) -> dict              # {id,itemId,name,icon,itype,dsc,unit,type,src}
    IC.bag_items(ctx) -> dict                  # {键: 数量}（商品真键 / 家具 jjId）
    IC.server_items(ctx) -> dict               # {itemId: {count, limit}}（服务端物品表）
    IC.sell_price(item_id) -> int              # 她表里的 salePrice
    IC.sell_item(ctx, item_id, n, unit='money') -> int|None   # 卖 n 件换碎银

===========================================================================
五、已知的取舍 / 还没做
===========================================================================
1. **路由重叠**：`exchange_yinpiao` / `add_currency_number` / `update_currency_by_type`
   这三个**由本模块生效**（`homeland_life.py` 的同名实现是未注册的备用代码——它的
   ENDPOINTS 只挂了 `test_homeland`，文件头注释里"由 homeland_life 声明并生效"的
   说法已过时，2026-10-02 核对 ENDPOINTS 后更正）。两边写的是**同一份钱袋子**
   （`work/homeland_state.json["currency"]`），所以不管谁生效，数字都是一致的。
2. `useItem`/`use_shop_goods`：她客户端在调用前**已经**用本地背包校验过（`RoleItemSystem:useItem`
   会 `assert(item ~= nil)`），而服务端不掌握她的本地背包 ⇒ 服务端**没有**这一件时按
   "她客户端已校验"放行，并把 id 记进 `localItems` 名单（之后一直放行）；服务端**有**这一件时
   才真判"不足"。这样既真扣，又不会把能用的按钮点死。
   上行**没带 itemId** 时用 `DEFAULT_ITEM`(清心散) / `DEFAULT_REEL`(江湖礼盒) 兜底，
   `upgrade_user_bag` 没带 level / level 与当前档相同时只回信息不重复收费 —— 空请求也回 errcode 0。
3. 心神道具（`minditem*`）的**上限**她表里没写（`RoleUseItem_XinShenLiHe.lua:63` 只要求 `limit` 非 nil）
   ⇒ 用 `DEFAULT_LIMIT=99`，要调改常量。
4. 元宝→银票比例她客户端不下发（服务端下发 `costYb`）⇒ 与 `homeland_life` 同口径
   `YINPIAO_PER_YUANBAO = 10`（50 银票 = 5 元宝）。
5. 背包/仓库**物品明细**没有专门接口：她的包袱在她客户端存档里（`download_user_file_2` 下发），
   服务端只掌握 `serverItems` + `bag`。`beput/outgoing_ckitems` 存的是神兵仓库（藏衣阁/玄兵洞），
   `get_ckitems_list_by_uid`（`homeland_furniture.py`）读的是它自己的 `homeland_home_state.json`，
   与这里的 `ck` 不是同一份 ⇒ 入库后"看别人的仓库"列表暂时不会同步。
6. **还没被别的模块接上**：`meridian.py` 自己的 `meridian_state.json` 里另有一份 `ygpill`
   （养真丹）和 `spent` 记账；`teacher_build.py` 的建材、`homeland_furniture.py` 的家具道具
   同样只记账。它们改成 `IC.get_count / IC.spend / IC.add_count` 之后才是真扣
   —— 本模块已把这套 API 摆好了，但**没有去改别人的文件**（见任务约束）。
"""
import json
import os
import re
import sys
import threading
import time

NAME = 'items_currency'
TITLE = '物品/背包/货币'
ENDPOINTS = [
    # —— 使用 ——
    'useItem',
    'use_shop_goods',
    # —— 货币 ——
    'view_currency_by_type',
    'add_currency_by_type',
    # —— 服务端物品表（她的"服务器物品"） ——
    'getItemCount',
    'getItemMap',
    'addItemCount',
    'refreshItemMapCache',
    'check_goods_valid',
    'get_server_resource_count',
    # —— 兑换 / 合成 / 礼盒 ——
    'special_item_exchange',
    'consume_special_props',
    # —— 背包 / 仓库 ——
    'upgrade_user_bag',
    'beput_ckitems',
    'outgoing_ckitems',
    'del_ckitems',
    'exchange_yinpiao',
    'add_currency_number',
    'update_currency_by_type',
]

STATE = 'items_state.json'
# 热加载时保留锁，避免旧请求和新请求同时修改同一份仓库。
try:
    _ITEMS_LOCK
except NameError:
    _ITEMS_LOCK = threading.RLock()


class _PinnedItemsContext:
    """仓库操作在开始时固定角色文件，避免角色切换时读写落到不同角色。"""
    def __init__(self, ctx):
        self._ctx = ctx
        from fz_api import role_data, wallet
        with wallet._wallet_lock(ctx):
            self._items_path = ctx.data_file(STATE)
            self._role_path = role_data.canonical_path(ctx)

    def __getattr__(self, name):
        return getattr(self._ctx, name)

    def load_json(self, name, default=None):
        if name != STATE:
            return self._ctx.load_json(name, default)
        from fz_api import scopes
        return scopes._read(self._items_path, default)

    def save_json(self, name, obj):
        if name != STATE:
            return self._ctx.save_json(name, obj)
        from fz_api import scopes
        scopes._write(self._items_path, obj)
        return obj
HOME = 'homeland_state.json'          # ★ 与 fz_boot_server.py / homeland_life.py 共用的钱袋子

# ===========================================================================
# 常量
# ===========================================================================
DEFAULT_LIMIT = 99                    # 她表里没写上限的心神道具（只要求 limit 非 nil）
DEFAULT_ITEM = 'minditem1'            # 上行没带 itemId 时的兜底（清心散，她表里真实存在的服务端物品）
DEFAULT_REEL = '22jianghureelbox'     # 上行没带 itemId 时的兜底礼盒（`RoleUseItem_XuJuanLiHe` 的三个之一）
YINPIAO_PER_YUANBAO = 10              # 元宝→银票比例（与 homeland_life 同口径）
YINPIAO_DIALOG_NUM = 50               # `HomelandModule[元宝兑换银票]` 弹窗里固定的 50 银票
# 开局钱袋子。前三个是老三样；**武学四币（要领/心得/至极/…）必须有**——
# `amartial` 这一族是 `skill/skillBreakThrough.lua["武学突破"]` 的 `resource`，
# 也是师门/藏经阁的通用货币。以前这里没有它们 ⇒ 新号点 2 档以上武学突破
# 只能拿到「武学要领不足」，功能等于没开（子代理实测）。
# 键与中文名都取自她自己的 `others/monetarymanagement.lua["Sheet1"]`
# （amartial=武学要领 / bmartial=武学心得 / cmartial=武学至极 / dmartial=武学真解），
# 数值是**开发服发放量**，与既有的 200000 银票同一性质（不是原版初始值，原版靠玩法产出）。
CURRENCY_INIT = {
    'yinpiao': 200000, 'yuanbao': 99999, 'money': 200000,
    'amartial': 5000, 'bmartial': 5000, 'cmartial': 5000, 'dmartial': 5000,
    # ★ 醉仙武意（`canyechoice`）—— 老板 2026-09-28 问「醉武酒意在哪获得」。
    #   查实：它**只作为消耗币存在** ——
    #     · 4 家商人（`25cyshopzhenyushan` / `bairi` / `emei` / `fulongshan`）
    #       拿它当 `displaycurrency`（买他们的货要它）
    #     · 丹青阁拿它当兑换币
    #   而**客户端没有任何产出它的地方**（`res/script` + `src/app` 全搜过，
    #   只有币种表 `monetarymanagement.lua` + 商人配置 + 丹青阁引用），
    #   产出在原版服务端 DB 里、不下发 ⇒ 单机私服里玩家永远拿不到，功能等于没开。
    #   她的币种描述写「**杯盏交错之际**，灵台清明…或可与人换些武学残页」，
    #   语义上挂在醉仙楼 ⇒ 本模块另在醉仙楼喝酒时真发（见 `activities.py` 的
    #   `toast_qian`），这里再给一份**开发服发放量**做启动资金
    #   （与上面武学四币 5000 同一性质，不是原版初始值）。
    'canyechoice': 3000,
    # ★ 师门贡献点（`gongxiandian`）：她没有独立的货币表项，
    #   键名取自她客户端 `TeacherTaskSalesLayer.lua:48 self.currency="gongxian"` 对应的
    #   服务端币种名（`map_shop.py:770/794` 的声望商人用的是同一个键）。
    #   初始 0：原版靠玩法产出（请安/师门任务/飞贼），由 `add_devote_point` 真发。
    'gongxiandian': 0,
}
CK_NAMES = ('cangyige', 'xuanbingdong', 'shenbing', 'cangku')

_RES = _fz_res()
_SHOPLIST = os.path.join(_RES, 'store', 'shoplist.lua')
_STOREITEM = os.path.join(_RES, 'store', 'storeItem.lua')
_MINDITEM = os.path.join(_RES, 'skill', 'mindRecoverItems.lua')
_BREAKITEM = os.path.join(_RES, 'skill', 'breakThroughItems.lua')
_MONEY = os.path.join(_RES, 'others', 'monetarymanagement.lua')
_BAGUP = os.path.join(_RES, 'others', 'bagUpgrade.lua')
_WHUP = os.path.join(_RES, 'others', 'wareHouseUpgrade.lua')
# ★ 2026-10-24：神兵两个上限也是走 `upgrade_user_bag` 的（type=3 / type=5），
#   各自的表与背包/仓库**完全不同**（档位 1..6 / 1..11，元宝计价）：
#     type=3 → `ShenBingWareHouse:upgrade` → `godweaponCarry.lua["Sheet1"]`
#              → 写 `bagShenBingNumLimit`（背包携带神兵上限，1..6 把）
#     type=5 → `ShenBingDuanZao:upgradeShenBingLimit` → `godweaponhold.lua["Sheet1"]`
#              → 写 `shenBingNumLimit`（可拥有神兵上限，10..20 把）
#   以前服务端只认 1/2，3 和 5 全落进**背包表**里找档位 ——
#   level=2 在背包表（1000..1094）里不存在 ⇒ 一律回「仓库已达最高等级」。
_GODCARRY = os.path.join(_RES, 'others', 'godweaponCarry.lua')
_GODHOLD = os.path.join(_RES, 'others', 'godweaponhold.lua')
_HOMELAND = os.path.join(_RES, 'map', 'mapItemAttr', 'homeland.lua')
_ITEMS = os.path.join(_RES, 'map', 'mapItemAttr', 'Items.lua')

_ROLE_LUA = os.path.join(_OFF_FZ_ROOT, 'src', 'app', 'models', 'role', 'Role.lua')
if not os.path.isdir(_ROLE_LUA):   # 设备上用包内 client_fz 副本（2026-10-04）
    _ROLE_LUA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'client_fz', 'src', 'app', 'models', 'role', 'Role.lua')

# 首包（第一次跑起来时给的真物品：键 = 她 shoplist Sheet1 的真键）
SEED_BAG = (
    ('400039', 30),      # 养真丹 ygpill      —— 经脉加速要用
    ('300005', 30),      # 行功散 xinggongsan —— 经脉/练功要用
    ('300002', 20),      # 流云甘露 liuyunganlu
    ('300022', 10),      # 静心丸 jingxinwan
    ('400009', 10),      # 清心散 minditem1
    ('300621', 5),       # 银票票据(200) homemoney200 —— 家园银票兑换
    ('300138', 3),       # 干草人偶 jiaren001 —— 家具道具
    ('300004', 5),       # 潜能丹 qiannengdan
    ('400001', 5),       # 笃志 duzhijiasu
    ('400002', 5),       # 凝神丹 ningshendan
)

# 服务端物品表首包（`getItemMap`/`useItem`/`check_goods_valid` 认的是 **itemId**）
SEED_SERVER_ITEMS = {
    'minditem1': 5, 'minditem2': 3, 'minditem3': 2, 'minditem4': 1,
    'ygpill': 30, 'xinggongsan': 30, 'liuyunganlu': 20, 'jingxinwan': 10,
    'shimenwupin29': 5, 'shimenwupin30': 5, 'shimenwupin31': 5, 'shimenwupin32': 5,
    'shimenwupin33': 5, 'shimenwupin34': 5, 'shimenwupin35': 5, 'shimenwupin36': 5,
    'yuhuiling': 1, 'byfenshenfu': 1, 'shimenbuff1': 1, 'shimenbuff2': 1,
}

_TABLES = {}
_BY_IID = None
_ITEM_IDX = None
_ITEM_TXT = None
_ROLE_NAMES = None

_COLOR_TAG = re.compile(r'(?:HI[A-Z]|NOR|YEL|RED|CYN|BLU|GRE|PUR)')


# ===========================================================================
# 她自己的资源表
# ===========================================================================


def _lua(path):
    """用 `work/fz_luatable.py` 解析她的数据表；失败返回 {}（绝不抛）。"""
    if path in _TABLES:
        return _TABLES[path]
    val = {}
    try:
        try:
            import fz_luatable
        except ImportError:
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            import fz_luatable
        val = fz_luatable.load_lua_table(path) or {}
        if not isinstance(val, dict):
            val = {}
    except Exception:                          # noqa: BLE001
        val = {}
    _TABLES[path] = val
    return val


def _clean(text):
    """去掉她文本里的颜色标记（`HIB幼蛇NOR` → `幼蛇`）。"""
    if not isinstance(text, str):
        return ''
    return _COLOR_TAG.sub('', text).strip()


def goods():
    """`store/shoplist.lua["Sheet1"]` → {商品键: 商品}（键就是 GoodsHelper 查的那个 id）。"""
    t = _lua(_SHOPLIST)
    return t.get('Sheet1') or {}


def by_item_id():
    """{itemId: 商品键} —— 她的商品表里 `itemId` 才是真正进背包的物品号。"""
    global _BY_IID
    if _BY_IID is None:
        m = {}
        for gid, g in goods().items():
            if not isinstance(g, dict):
                continue
            iid = _s(g.get('itemId'))
            if iid and iid not in m:
                m[iid] = str(gid)
        _BY_IID = m
    return _BY_IID


def _store_items():
    """`store/storeItem.lua["shangchengwupin"]`（按 itemId 索引）。"""
    return _lua(_STOREITEM).get('shangchengwupin') or {}


def _mind_items():
    return _lua(_MINDITEM).get('心神回复道具') or {}


def break_through_items():
    """`skill/breakThroughItems.lua["Items"]`（24 个续卷，`consume_special_props` 发这些）。"""
    return _lua(_BREAKITEM).get('Items') or {}


def currencies():
    """`others/monetarymanagement.lua["Sheet1"]`（她 `CurrencyUtil.lua:3` 用的货币管理表）。"""
    return _lua(_MONEY).get('Sheet1') or {}


def _attr_names():
    """`Role.lua` 的 `getCHAttrName` 表（币种中文名兜底，她代码里那张 `tabs`）。"""
    global _ROLE_NAMES
    if _ROLE_NAMES is not None:
        return _ROLE_NAMES
    out = {}
    try:
        with open(_ROLE_LUA, encoding='utf-8', errors='replace') as f:
            txt = f.read()
        m = re.search(r'local\s+tabs\s*=\s*\{', txt)
        if m:
            blk = _slice_table(txt, m.end() - 1)
            blk = re.sub(r'--[^\n]*', '', blk)       # 她表里带 Lua 注释，fz_luatable 不吃
            try:
                import fz_luatable
                p = fz_luatable.LuaParser('return ' + blk)
                p.i = 7
                out = p.parse_table() or {}
            except Exception:                  # noqa: BLE001
                out = {}
            if not isinstance(out, dict):
                out = {}
    except OSError:
        out = {}
    _ROLE_NAMES = out
    return out


def currency_name(kind):
    k = _s(kind)
    c = currencies().get(k)
    if isinstance(c, dict) and c.get('name'):
        return _clean(c['name'])
    n = _attr_names().get(k)
    return _clean(n) if n else k


def currency_limit(kind):
    """`limitNumber` —— 她客户端 `data.number.."/"..data.limitNumber` 直接拼接（缺了会崩）。"""
    c = currencies().get(_s(kind))
    if isinstance(c, dict):
        v = _num(c.get('totalLimit'), -1)
        if v > 0:
            return v
    return -1


# ---------------------------------------------------------------------------
# `mapItemAttr/Items.lua`：2.2MB + `[=[ ]=]`，只建索引、按需切一条（全量解析要 20s）
# ---------------------------------------------------------------------------
def _slice_table(txt, start):
    """从 `{` 开始按花括号配对切出一张 Lua 表（跳过 `[[...]]` / `[=[...]=]` / 字符串）。"""
    i, depth, n = start, 0, len(txt)
    while i < n:
        c = txt[i]
        if c == '[':
            m = re.match(r'\[(=*)\[', txt[i:])
            if m:
                close = ']' + m.group(1) + ']'
                j = txt.find(close, i + len(m.group(0)))
                i = (j + len(close)) if j > 0 else n
                continue
        if c == '"' or c == "'":
            j = i + 1
            while j < n and txt[j] != c:
                j += 2 if txt[j] == '\\' else 1
            i = j + 1
            continue
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return txt[start:i + 1]
        i += 1
    return txt[start:start + 4000]


def _item_index():
    global _ITEM_IDX, _ITEM_TXT
    if _ITEM_IDX is not None:
        return _ITEM_IDX
    idx = {}
    try:
        with open(_ITEMS, encoding='utf-8', errors='replace') as f:
            _ITEM_TXT = f.read()
        for m in re.finditer(r'\["([A-Za-z0-9_\-]+)"\]\s*=\s*\{', _ITEM_TXT):
            idx.setdefault(m.group(1), m.end() - 1)
    except OSError:
        _ITEM_TXT = ''
    _ITEM_IDX = idx
    return idx


def _lua_item(item_id):
    """从 `Items.lua` 里单取一条（`shimenwupin29` 这类没进商品表的物品）。"""
    i = _item_index().get(_s(item_id))
    if i is None or not _ITEM_TXT:
        return {}
    blk = _slice_table(_ITEM_TXT, i)
    blk = re.sub(r'\[=*\[', '[[', blk)
    blk = re.sub(r'\]=*\]', ']]', blk)
    try:
        import fz_luatable
        p = fz_luatable.LuaParser('return ' + blk)
        p.i = 7
        v = p.parse_table()
        return v if isinstance(v, dict) else {}
    except Exception:                          # noqa: BLE001
        return {}


# ---------------------------------------------------------------------------
# 物品信息 / 别名
# ---------------------------------------------------------------------------
def _s(v):
    if v is None:
        return ''
    if isinstance(v, str):
        return v.strip()
    return str(v)


def _num(v, d=0):
    try:
        if v is None or v == '':
            return d
        return int(float(v))
    except (TypeError, ValueError):
        return d


def item_info(item_id):
    """任意物品标识 → 她表里的真资料。优先商品表（键/`itemId`），再退到 Items.lua。"""
    s = _s(item_id)
    if not s:
        return {}
    g = goods().get(s)
    src = 'shoplist'
    if not isinstance(g, dict):
        gid = by_item_id().get(s)
        g = goods().get(gid) if gid else None
        src = 'shoplist'
    if isinstance(g, dict):
        return {'id': str(g.get('id') or s), 'itemId': _s(g.get('itemId')),
                'name': _clean(g.get('name')), 'icon': _s(g.get('icon')),
                'itype': g.get('itype'), 'dsc': _clean(g.get('dsc')),
                'unit': _clean(g.get('unit')), 'type': _clean(g.get('itype')),
                'viewtype': g.get('viewtype'), 'extra': g.get('extra'),
                'salePrice': _num(g.get('salePrice')), 'src': src}
    it = _store_items().get(s)
    if isinstance(it, dict):
        return {'id': s, 'itemId': s, 'name': _clean(it.get('name')),
                'icon': _s(it.get('icon')), 'itype': _clean(it.get('itype')),
                'dsc': _clean(it.get('dsc')), 'unit': _clean(it.get('unit')),
                'type': _clean(it.get('itype')), 'extra': {},
                'salePrice': _num(it.get('salePrice')), 'src': 'storeItem'}
    mi = _mind_items().get(s)
    if isinstance(mi, dict):
        return {'id': s, 'itemId': s, 'name': _clean(mi.get('name')),
                'icon': _s(mi.get('image')), 'itype': '心神回复道具',
                'dsc': _clean(mi.get('des') or mi.get('text')), 'unit': '个',
                'type': '心神回复道具', 'extra': {}, 'salePrice': 0,
                'src': 'mindRecoverItems'}
    raw = _lua_item(s)
    if raw:
        return {'id': s, 'itemId': s, 'name': _clean(raw.get('name')),
                'icon': _s(raw.get('icon')), 'itype': _clean(raw.get('type')),
                'dsc': _clean(raw.get('dsc')), 'unit': _clean(raw.get('unit')),
                'type': _clean(raw.get('type')), 'extra': {},
                'salePrice': _num(raw.get('salePrice')), 'src': 'Items.lua'}
    return {}


def canon(item_id):
    """规范化成我们包里的键：有商品号的用商品键（她的 `Sheet1` 键），否则用 itemId。"""
    s = _s(item_id)
    if not s:
        return ''
    if s in goods():
        return s
    gid = by_item_id().get(s)
    if gid:
        return gid
    return s


def aliases(item_id):
    """同一个物品的所有等价键（商品键 / itemId），用来在包里找已有的那一堆。"""
    s = _s(item_id)
    if not s:
        return []
    out = [s]
    g = goods().get(s)
    if isinstance(g, dict):
        iid = _s(g.get('itemId'))
        if iid:
            out.append(iid)
    gid = by_item_id().get(s)
    if gid:
        out.append(gid)
        gg = goods().get(gid)
        if isinstance(gg, dict) and _s(gg.get('itemId')):
            out.append(_s(gg.get('itemId')))
    seen, res = set(), []
    for k in out:
        if k and k not in seen:
            seen.add(k)
            res.append(k)
    return res


def true_item_id(item_id):
    """把 `shoplist` 商品键归一成客户端 `Item` 表认得的**真 itemId**。

    ★ 2026-11-25（接口审计 NS-01）：仓库入库时 `canon()` 会把真 itemId 换成
      300xxx 商品键；列表接口会换回来，但出库/邮件/发货等出口以前把商品键
      当 itemId 下发 ⇒ 客户端 `getOneItemByKey('300285')` 查无、`addItemCount`
      静默失败。所有出口统一过这里；不是商品键的原样返回。
    """
    s = _s(item_id)
    if not s:
        return ''
    key = canon(s)
    g = goods().get(key)
    if isinstance(g, dict):
        iid = _s(g.get('itemId'))
        if iid:
            return iid
    return s


# ===========================================================================
# 状态（物品）
# ===========================================================================
def _seed_bag():
    bag = {}
    for gid, n in SEED_BAG:
        if gid in goods() or not goods():        # 表读不到就先按原样种下去
            bag[gid] = n
    # 再种几件她表里真实的**家具道具**（`mapItemAttr/homeland.lua`，家园摆家具要用）
    try:
        got = 0
        for jjid, r in _lua(_HOMELAND).items():
            if got >= 6:
                break
            if isinstance(r, dict) and r.get('name') and jjid not in bag:
                bag[str(jjid)] = 2
                got += 1
    except Exception:                            # noqa: BLE001
        pass
    return bag


def _seed_server():
    out = {}
    for iid, c in SEED_SERVER_ITEMS.items():
        out[iid] = {'count': c, 'limit': DEFAULT_LIMIT}
    for iid in _mind_items():
        out.setdefault(iid, {'count': 0, 'limit': DEFAULT_LIMIT})
    return out


def _blank():
    return {
        'bag': _seed_bag(),
        'serverItems': _seed_server(),
        'localItems': {},        # 服务端不掌握的"她本地背包物品"（放行名单，见 `_take_any`）
        'warehouse': {},
        'ck': {},
        'ckAcks': {},            # onlyid → 最近一次入库应答（断线重试幂等）
        'bagLevel': 1000,
        'warehouseLevel': 1000,
        'currencyVersion': 1,
        'log': [],
    }


def _load(ctx):
    # shop_store 的仓库清单也通过此入口读取，必须与仓库存取共用锁。
    with _ITEMS_LOCK:
        return _load_unlocked(ctx)


def _load_unlocked(ctx):
    st = ctx.load_json(STATE, None)
    if not isinstance(st, dict):
        st = {}
    base = _blank()
    for k, v in base.items():
        if k not in st or st[k] is None:
            st[k] = v
    for k in ('bag', 'serverItems', 'warehouse', 'ck', 'ckAcks', 'localItems'):
        if not isinstance(st.get(k), dict):
            st[k] = base[k]
    for iid in _mind_items():
        st['serverItems'].setdefault(iid, {'count': 0, 'limit': DEFAULT_LIMIT})
    for iid, v in list(st['serverItems'].items()):
        if not isinstance(v, dict):
            st['serverItems'][iid] = {'count': _num(v), 'limit': DEFAULT_LIMIT}
        else:
            v['count'] = _num(v.get('count'))
            if v.get('limit') is None:
                v['limit'] = DEFAULT_LIMIT
    # ★ 同一件东西**只能记一处**：`itemId` 已经在服务端物品表里（`minditem1`/`ygpill`…），
    #   就别在包袱里按商品键再记一份 —— 否则 `get_count('400039')`（养真丹商品键）和
    #   `get_count('ygpill')` 会给出两个不同的数。合并时取大的那个（种子本来就是同一堆货）。
    for bk in list(st['bag']):
        tgt = None
        for k in aliases(bk):
            if isinstance(st['serverItems'].get(k), dict):
                tgt = k
                break
        if tgt is None or tgt == bk:
            continue
        merged = max(_num(st['serverItems'][tgt].get('count')), _num(st['bag'].get(bk)))
        st['serverItems'][tgt]['count'] = merged
        del st['bag'][bk]
    if not isinstance(st.get('log'), list):
        st['log'] = []
    return st


def _save(ctx, st):
    st['log'] = st.get('log', [])[-100:]
    st['userid'] = _uid(ctx)
    st['updated'] = int(time.time())
    ctx.save_json(STATE, st)
    return st


def _mark(st, who, msg):
    st.setdefault('log', []).append('%d %s %s' % (int(time.time()), who, msg))


def _uid(ctx):
    # ★ 统一角色账：权威 userid（原实现读请求头 userid/uuid，落成 '248475'/'local'）
    import fz_api.role_data as _rd
    return _rd.uid(ctx)


# ★★ 2026-10-21（货币统一）：`_purse()` 已删除。
#   它读的是旧全局账 `homeland_state.json["currency"]` 并 `setdefault` 默认值
#   （yinpiao 200000 / yuanbao 99999 / money 200000）—— 既制造第二份账，
#   又会在每次读取时把"没钱的账号"顶成有钱。
#   现在唯一入口是 `fz_api.wallet`（`data/users/<key>/wallet.json`）。


# ===========================================================================
# ★ 导出给别的模块用的 API
# ===========================================================================
def get_count(ctx, item_id):
    """查某个物品还有几个。`item_id` 收商品键（"300002"）也收 `itemId`（"liuyunganlu"）。"""
    st = _load(ctx)
    # 养真丹消耗和 GM 写入都使用随身账本，仓库是独立库存。
    if 'ygpill' in aliases(item_id):
        sk, sv = _server_entry(st, item_id)
        if sk is not None:
            return _num(sv.get('count'))
        bk = _find_bag_key(st, item_id)
        return _num(st['bag'].get(bk)) if bk is not None else 0
    for k in aliases(item_id):
        if k in st['bag']:
            return _num(st['bag'].get(k))
        if k in st['warehouse']:
            return _num(st['warehouse'].get(k))
        v = st['serverItems'].get(k)
        if isinstance(v, dict):
            return _num(v.get('count'))
    return 0


def _server_entry(st, item_id):
    """在 `serverItems` 里找这一件（认别名）。"""
    for k in aliases(item_id):
        v = st['serverItems'].get(k)
        if isinstance(v, dict):
            return k, v
    return None, None


def _find_bag_key(st, item_id):
    for k in aliases(item_id):
        if k in st['bag']:
            return k
    return None


def add_count(ctx, item_id, n):
    with _ITEMS_LOCK:
        return _add_count(ctx, item_id, n)


def _add_count(ctx, item_id, n):
    """增减物品，**真写盘**。n<0 是消耗：不够返回 `None`（且一点都不改）。

    返回新数量。
    """
    s = _s(item_id)
    if not s:
        return None
    n = _num(n)
    st = _load(ctx)
    # 优先改服务端物品表里已有的一堆（`serverItems` 是她"服务器物品"的正主）
    sk, sv = _server_entry(st, s)
    bk = _find_bag_key(st, s)
    if sk is not None and (bk is None or n > 0):
        cur = _num(sv.get('count'))
        if n < 0 and cur + n < 0:
            return None
        sv['count'] = cur + n
        _mark(st, 'add_count', '%s %+d → %d（serverItems）' % (sk, n, sv['count']))
        _save(ctx, st)
        return sv['count']
    if bk is not None:
        cur = _num(st['bag'].get(bk))
        if n < 0 and cur + n < 0:
            return None
        st['bag'][bk] = cur + n
        if st['bag'][bk] <= 0:
            del st['bag'][bk]
            new = 0
        else:
            new = st['bag'][bk]
        _mark(st, 'add_count', '%s %+d → %d（bag）' % (bk, n, new))
        _save(ctx, st)
        return new
    # 全新的一件：放到她商品表的真键上（没有商品号才用 itemId）
    key = canon(s) or s
    if n < 0:
        return None
    st['bag'][key] = n
    _mark(st, 'add_count', '新增 %s ×%d（bag）' % (key, n))
    _save(ctx, st)
    return n


def spend(ctx, item_id, n):
    """消耗 `n` 件；足够才扣，返回 True/False。"""
    n = abs(_num(n))
    if n <= 0:
        return True
    return add_count(ctx, item_id, -n) is not None


def grant(ctx, item_id, n):
    """发 `n` 件（= `add_count(+n)`），返回新数量。"""
    return add_count(ctx, item_id, abs(_num(n)))


def take_item(ctx, item_id, n=1):
    with _ITEMS_LOCK:
        return _take_item(ctx, item_id, n)


def _take_item(ctx, item_id, n=1):
    """消耗 `n` 件，返回 `(ok, source)`。**摆放家具 / 收回家具必须用这个**。

    ★ 为什么不能直接用 `spend()`：`spend()` 走 `add_count(-n)`，而对**服务端没登记**
      的物品 `add_count` 一律回 `None`（= 失败）⇒ 会把「她本地背包里的家具」
      误判成"你没有这件家具"，摆放按钮直接点死（而且她客户端**已经**校验过一次）。
      这里走 `_take_any`：没掌握这一件就**放行**并记进 `localItems`（之后一直放行），
      只有服务端**真掌握、且真的不够**才回 `ok=False`。

    `source` 为 `'local'` 表示"服务端不掌握这一件" ⇒ 调用方**不要**在归还时加数量
    （否则等于凭空造物）。
    """
    n = abs(_num(n)) or 1
    st = _load(ctx)
    ok, _left, src = _take_any(ctx, st, _s(item_id), n)
    if ok:
        _mark(st, 'take_item', '%s -%d（%s）' % (_s(item_id), n, src))
    _save(ctx, st)
    return ok, src


def get_currency(ctx, kind):
    """查货币。`kind`: 'yuanbao' / 'yinpiao' / 'money' / 'mingbi' / …

    ★ 2026-10-21：改读**统一钱包**（`data/users/<uuid>/wallet.json`）。
    """
    # ★ 唯一账本：`fz_api.wallet`。**不再**回退旧钱袋 —— 回退会让同一次读
    #   在钱包异常时返回另一个数字，正是"服务器读取不同版本数据"。
    import fz_api.wallet as _W
    return int(_W.get(ctx, _s(kind), 0))


# ★ 单次货币变动的**合理上限**。超过就大声明地记一条日志。
#   为什么要有：老板报过「商城买东西后元宝数量异常变动」，查下来一方面是三处各报各的数
#   （已在 `fz_boot_server.py` 修），另一方面**真钱袋被某次自检顶到了 6 千万**
#   （元宝 5409 万 / 银票 6320 万）。这条护栏不拦操作，只保证"钱包被灌水"这件事
#   在 `boot_log.txt` 里一眼能看见，而不是等老板发现。
BIG_DELTA = 1000000


def add_currency(ctx, kind, n, ref=''):
    """增减货币，真写盘。n<0 且不够返回 `None`。返回新数量。

    ★ 2026-10-21：写**统一钱包**（按账号隔离、带流水、不透支）。
      `homeland_state.json["currency"]` 不再是真源。
    ★ 2026-11-15：`ref` 原样写进钱包流水（`wallet.add(ref=...)`）。NPC 商人购买
      用它把"服务端已扣"的那笔标成可识别的收据，对账时不再算并发改动。
    """
    k = _s(kind)
    if not k:
        return None
    # ★ 唯一账本：`fz_api.wallet`。**不再**回退旧钱袋 —— 回退会造成
    #   "钱包扣了、旧账还在"或者"钱包坏了就写另一个文件"的双账。
    #   失败（币种未注册 / 余额不足 / 写盘失败）一律返回 None，由调用方拒绝操作。
    import fz_api.wallet as _W
    return _W.add(ctx, k, _num(n), ref=ref)


def set_currency(ctx, kind, v):
    """直接设定货币数量（`view/update` 用）。返回新数量。"""
    k = _s(kind)
    if not k:
        return 0
    # ★ 唯一账本：`fz_api.wallet`（无回退）
    import fz_api.wallet as _W
    return int(_W.set_(ctx, k, v))


def bag_items(ctx):
    """她的包袱 `{键: 数量}`（键是 shoplist 真键，家具道具是 `jjId`）。"""
    return dict(_load(ctx)['bag'])


def server_items(ctx):
    """服务端物品表 `{itemId: {count, limit}}`（`getItemMap` 回给她的那一份）。"""
    st = _load(ctx)
    return {k: {'count': _num(v.get('count')), 'limit': _num(v.get('limit'), DEFAULT_LIMIT)}
            for k, v in st['serverItems'].items() if isinstance(v, dict)}


def sell_price(item_id):
    """卖价：取她表里的 `salePrice`（没有就退 `buyPrice/2`）。

    查表顺序：商品表（按商品键）→ 商城物品表（按 `itemId`）→ `Items.lua`（按 `itemId`）。
    """
    info = item_info(item_id)
    p = _num(info.get('salePrice'))
    if p > 0:
        return p
    for key in (_s(item_id), _s(info.get('itemId'))):
        if not key:
            continue
        raw = _store_items().get(key)
        if isinstance(raw, dict):
            p = _num(raw.get('salePrice'))
            if p > 0:
                return p
            if _num(raw.get('buyPrice')) > 0:
                return _num(raw.get('buyPrice')) // 2
        raw = _lua_item(key)
        if raw:
            p = _num(raw.get('salePrice'))
            if p > 0:
                return p
            if _num(raw.get('buyPrice')) > 0:
                return _num(raw.get('buyPrice')) // 2
    return 0


def sell_item(ctx, item_id, n=1, unit='money'):
    """卖 `n` 件换钱（默认碎银）。不够返回 `None`，成功返回到手金额。"""
    n = abs(_num(n)) or 1
    if not spend(ctx, item_id, n):
        return None
    gain = sell_price(item_id) * n
    if unit:
        add_currency(ctx, unit, gain)
    return gain


def all_items():
    """她商品表全量 `{键: 商品}`（2228 件）。"""
    return goods()


# ===========================================================================
# 接口实现
# ===========================================================================
def _take_any(ctx, st, item_id, n):
    """从服务端物品表 / 包袱里扣 `n` 件。

    返回 `(ok, left, source)`；`ok=False` 表示**服务端真掌握这一件、而且真的不够**。
    服务端不掌握的（她的本地背包物品，像各种礼盒/银票票据）按"她客户端已经校验过"处理：
    放行并记进 `localItems`，之后一直放行 —— 免得把能用的按钮点死。

    ★ 2026-10-27：判定顺序改为**真账本优先**。以前 localItems 一旦命中就短路，
      即使后来真买进 serverItems/bag 也永远返回 local（家具 paid=false、不扣背包）。
      同时不再在 local 分支把 serverItems 的同名数量写成 0（旧实现会制造
      “0 件 ⇒ 你没有这件”的死按钮）。
    """
    n = abs(_num(n)) or 1
    local = st.get('localItems')
    if not isinstance(local, dict):
        local = st['localItems'] = {}
    al = aliases(item_id)
    sk, sv = _server_entry(st, item_id)
    bk = _find_bag_key(st, item_id)

    # 旧 bug 留下的“0 件”影子条目：如果同一件在 localItems 里，清掉影子。
    if sk is not None and _num(sv.get('count')) <= 0 and any(k in local for k in al):
        st['serverItems'].pop(sk, None)
        sk, sv = None, None

    if sk is not None and _num(sv.get('count')) > 0:
        if _num(sv.get('count')) >= n:
            sv['count'] = _num(sv.get('count')) - n
            for k in al:
                local.pop(k, None)          # 真账本命中 ⇒ 摘掉历史污点
            return True, sv['count'], 'serverItems'
        return False, _num(sv.get('count')), 'serverItems'
    if bk is not None and _num(st['bag'].get(bk)) > 0:
        if _num(st['bag'].get(bk)) >= n:
            st['bag'][bk] = _num(st['bag'].get(bk)) - n
            if st['bag'][bk] <= 0:
                del st['bag'][bk]
            for k in al:
                local.pop(k, None)
            return True, _num(st['bag'].get(bk)), 'bag'
        return False, _num(st['bag'].get(bk)), 'bag'
    # 两个真账本都没有：按“她本地背包”放行，只记 localItems，不写零值 serverItems。
    for k in al:
        local.setdefault(k, 0)
    return True, 0, 'local'


def _give(st, item_id, n):
    """往服务端物品表里发（内部用，不落盘）。"""
    key, v = _server_entry(st, item_id)
    if key is None:
        key = canon(item_id) or _s(item_id)
        st['serverItems'][key] = {'count': 0, 'limit': DEFAULT_LIMIT}
        v = st['serverItems'][key]
    v['count'] = _num(v.get('count')) + _num(n)


def _currency_body(st, ctype, value, count):
    """`add_currency_number` 要的对象：`{币种 = {value, count, desc}}`（缺 value 会崩）。"""
    return {ctype: {'value': _num(value), 'count': _num(count), 'desc': ''}}


def _ep_use_item(ctx, st):
    iid = _s(ctx.param('itemId') or ctx.param('id')) or DEFAULT_ITEM
    ok, left, src = _take_any(ctx, st, iid, 1)
    if not ok:
        return ctx.fail('物品不足，无法使用', '★ useItem：%s 只有 %d 件' % (iid, left))
    info = item_info(iid)
    _mark(st, 'useItem', '使用 %s(%s)×1 → 余 %d（%s）'
          % (iid, info.get('name') or '?', left, src))
    _save(ctx, st)
    # `__saveAction(data.dataVer)`：dataVer 由 ctx.ok 补上，必须是数字
    return ctx.ok({'itemId': iid, 'count': left}, '★ 使用物品 %s×1（余 %d）' % (iid, left))


def _ep_use_shop_goods(ctx, st):
    iid = _s(ctx.args[0] if ctx.args else '') or _s(ctx.param('itemId')) or DEFAULT_ITEM
    ok, left, src = _take_any(ctx, st, iid, 1)
    if not ok:
        return ctx.fail('物品不足，无法使用', '★ use_shop_goods：%s 只有 %d 件' % (iid, left))
    info = item_info(iid)
    _mark(st, 'use_shop_goods', '使用商城物品 %s(%s)×1 → 余 %d（%s）'
          % (iid, info.get('name') or '?', left, src))
    _save(ctx, st)
    return ctx.ok({'itemId': iid, 'count': left},
                  '★ 使用商城物品 %s×1（余 %d）' % (iid, left))


def _ep_view_currency(ctx, st):
    kind = _s(ctx.param('currency_type') or 'yinpiao')
    n = get_currency(ctx, kind)
    cost_yb = int((YINPIAO_DIALOG_NUM + YINPIAO_PER_YUANBAO - 1) // YINPIAO_PER_YUANBAO)
    cv = _num(st.get('currencyVersion'), 1)
    _mark(st, 'view_currency_by_type', '%s = %d' % (kind, n))
    # `number` `limitNumber` `costYb` 都必须是数字：前两个会被 `..` 拼接，后者 nil 会让兑换弹窗直接 return
    return ctx.ok({'number': n, 'currency_type': kind, 'limitNumber': currency_limit(kind),
                   'costYb': cost_yb, 'yuanbao': get_currency(ctx, 'yuanbao'),
                   'currencyVersion': cv},
                  '★ 查货币 %s(%s) = %d' % (kind, currency_name(kind), n))


def _currency_req(ctx):
    """上行 `currency` 兼容三种写法：`{cType=count}` / `[{id,count}]` / `[[id,count]]`。"""
    obj = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
    cur = obj.get('currency')
    out = []
    if isinstance(cur, dict):
        for k, v in cur.items():
            if isinstance(v, dict):
                out.append((_s(k), _num(v.get('value') if v.get('value') is not None else v.get('count'))))
            else:
                out.append((_s(k), _num(v)))
    elif isinstance(cur, list):
        for it in cur:
            if isinstance(it, dict):
                out.append((_s(it.get('id') or it.get('currencyId')), _num(it.get('count') or it.get('num'))))
            elif isinstance(it, (list, tuple)) and len(it) >= 2:
                out.append((_s(it[0]), _num(it[1])))
    if not out:
        for k in ('currency_type', 'type', 'name', 'cType'):
            v = ctx.param(k)
            if v:
                out.append((_s(v), ctx.int_param('count') or ctx.int_param('number')))
                break
    return [x for x in out if x[0]]


#: 活动代币的**旧键名 → 钱包键名**。
#: ★★ 2026-10-21（活动代币统一审计）：以前 `_route_activity_token` 把这几种代币
#:   写进**各活动自己的 state**（`activities_state.nian.bianpao` / `.sachet.currency` /
#:   `.toast.baiduo` / `action_festival_state.lucky.total`），而读的那一侧
#:   （`activities._tok` / `action_festival._W.get`）早就改读钱包了 ⇒
#:   **同一个代币两处落库**，且键名还对不上（写 `nian_bianpao`、读 `bianpao`）
#:   ⇒ 表现就是"发的代币不能用"。
#:   现在统一成**别名归一**：旧键名一律映射到钱包键，余额只住 `fz_api.wallet`。
TOKEN_ALIAS = {
    'nian_bianpao': ('bianpao', '鞭炮'),
    'sachet_key': ('xiangnang', '香囊钥匙'),
    'lucky_coin': ('haoyuntongbao', '好运通宝'),
    'baiduo': ('baiduo', '佳酿'),
    'mingbi': ('mingbi', '冥币'),
}


def _route_activity_token(ctx, kind, n):
    """活动代币 → **统一钱包**（`fz_api.wallet`）。返回 `(显示名, 新数量)`。

    不是代币返回 `None`（调用方继续走正常钱袋流程）。

    ★ 别名归一后**仍然由本函数写钱包**（而不是返回 None 让调用方写原键名）——
      因为调用方拿的是**旧键名**（`nian_bianpao` 等），直接交给钱包会落到
      一个谁也不读的键上。这里替它换成真键。
    """
    k = _s(kind)
    if n == 0:
        return None
    hit = TOKEN_ALIAS.get(k)
    if not hit:
        return None
    wkey, cname = hit
    left = add_currency(ctx, wkey, n)
    if left is None:
        return None
    return cname, left


#: 派遣奖励的幂等键形态 —— 她 `DispatchTaskUtils.lua:984-996` 把 `taskId` 当
#: `updateCurrencyByType` 的第 4 个参数（= `addType`）传上来。只有这个形态才做幂等，
#: 免得误伤 TaskModule / ServantModule 等同样带 `addType` 但语义不同的调用。
DISPATCH_ADD_TYPE_RE = re.compile(r'^task\d+(_y)?$')

#: 同一 `addType` 的**重试窗口**。客户端 HTTP 层丢响应后会原样重发同一 body，
#: 重试通常在数秒内；而同一派遣任务的下一次合法结算至少间隔一个任务周期。
#: 不能用“永久占键”：客户端上行的 `taskId` 是任务模板 id，不是领取单号，
#: 永久去重会把第 2..cCount 次、次日、与每日任务同名的奖励全部吃掉。
DISPATCH_DUP_WINDOW = 120


def _dispatch_dup(ctx, st, add_type, sign):
    """派遣奖励**重试幂等**：同一 `addType` 在 `DISPATCH_DUP_WINDOW` 秒内只发一次。

    她 `DispatchTaskUtils.lua:991-996`：`errcode == 0` 弹「银票+N」、
    `errcode == 2` 是**「银票已经领取，不打断流程」**（她明确认这个码）。
    老实现每次都真加钱 ⇒ 反复点派遣结算就能无限刷银票；后来改成永久占键，
    又把合法的第二次结算永久吃掉。这里只挡短时间重试。
    返回 `True` 表示"这条刚发过，调用方应回 errcode=2"。
    """
    if sign <= 0:
        return False
    at = _s(add_type)
    if not at or not DISPATCH_ADD_TYPE_RE.match(at):
        return False
    import fz_api.role_data as _rd
    uid = _s(_rd.uid(ctx)) or 'me'
    book = st.setdefault('grantedAddTypes', {})
    if not isinstance(book, dict):
        book = st['grantedAddTypes'] = {}
    mine = book.setdefault(uid, {})
    if not isinstance(mine, dict):
        mine = book[uid] = {}
    try:
        last = int(mine.get(at) or 0)
    except (TypeError, ValueError):
        last = 0
    return bool(last) and (time.time() - last) <= DISPATCH_DUP_WINDOW


def _dispatch_mark(ctx, st, add_type):
    """记下这条派遣奖励已发（幂等键）。"""
    at = _s(add_type)
    if not at or not DISPATCH_ADD_TYPE_RE.match(at):
        return
    import fz_api.role_data as _rd
    uid = _s(_rd.uid(ctx)) or 'me'
    book = st.setdefault('grantedAddTypes', {})
    if not isinstance(book, dict):
        book = st['grantedAddTypes'] = {}
    mine = book.setdefault(uid, {})
    if not isinstance(mine, dict):
        mine = book[uid] = {}
    mine[at] = int(time.time())


def _ep_update_currency(ctx, st):
    action = _s(ctx.param('action') or 'add').lower()
    req = _currency_req(ctx)
    if not req:
        return ctx.fail('货币参数为空', '★ update_currency_by_type：上行没有 currency')
    sign = -1 if action in ('remove', 'sub', 'cost', 'reduce') else 1
    # ★★ 2026-10-21（审计）：派遣奖励按 `addType`(=taskId) 幂等，重复领取回 errcode=2
    _at = ctx.param('addType')
    if not _at and isinstance(ctx.body_obj, dict):
        _at = ctx.body_obj.get('addType')
    if _dispatch_dup(ctx, st, _at, sign):
        return ctx.fail('银票已经领取', '★ 派遣奖励重复领取（addType=%s）' % _s(_at), errcode=2)
    granted = 0
    changed = {}
    for kind, cnt in req:
        # ★ 先过活动代币路由（香囊钥匙/鞭炮/佳酿/好运通宝/冥币），不是代币才进钱袋
        routed = _route_activity_token(ctx, kind, sign * cnt)
        if routed is not None:
            changed[kind] = routed[1]
            continue
        # 她 `BaseResults.lua:760` 读 `data.zjjifen`（当前战绩积分），0 会被当成"已达今日上限"
        left = add_currency(ctx, kind, sign * cnt)
        if left is None:
            left = get_currency(ctx, kind)
            if sign < 0:
                # 不够就按她客户端的"不给就提示"走：errcode 1 ⇒ PopText(errmsg)
                return ctx.fail('%s不足' % currency_name(kind),
                                '★ 扣 %s 失败（只有 %d，需要 %d）' % (kind, left, cnt))
            # ★ 2026-11-25（接口审计 wallet-items-01）：加钱失败不能静默成功。
            return ctx.fail('货币 %s 未注册或写入失败' % kind,
                            '★ 加 %s 失败（不在钱包注册表或写入失败，未回显假数值）' % kind)
        changed[kind] = left
        if kind == 'zjjifen' and sign > 0:
            # 客户端把 0 当“今日功绩已达上限”；回真实余额而不是请求增量。
            granted = _num(left, 0)
    st['currencyVersion'] = _num(st.get('currencyVersion'), 1) + 1
    # ★ 发放成功后才落幂等键（失败/被拒的不记，免得奖励被"吃掉"）
    _dispatch_mark(ctx, st, _at)
    _mark(st, 'update_currency_by_type', '%s %s → %s'
          % (action, ','.join('%s %+d' % (k, sign * c) for k, c in req), changed))
    _save(ctx, st)
    first = req[0][0]
    _resp = {'zjjifen': granted, 'number': changed.get(first, 0),
             'currency_type': first, 'currency': changed,
             'currencyVersion': st['currencyVersion']}
    # ★ 2026-10-23（#18）：绣女分解读 `data.spcl`（`ServantModule.lua:404`），
    #   以前应答里没有这个键 ⇒ `math.floor(nil*0.8)` 抛错，材料与忠诚都不加。
    if any(k == 'spcl' for k, _ in req) or 'spcl' in changed:
        _resp['spcl'] = _num(changed.get('spcl', get_currency(ctx, 'spcl')))
    return ctx.ok(_resp,
                  '★ 货币 %s：%s' % (action, ','.join('%s=%d' % (k, v) for k, v in changed.items())))


def _ep_add_currency_by_type(ctx, st):
    req = _currency_req(ctx)
    if not req:
        req = [('mingbi', ctx.int_param('num') or ctx.int_param('count') or 1)]
    out = {}
    for kind, cnt in req:
        left = add_currency(ctx, kind, abs(cnt) or 1)
        out[kind] = _num(left)
    _mark(st, 'add_currency_by_type', ','.join('%s+%d' % (k, abs(c) or 1) for k, c in req))
    _save(ctx, st)
    cur = {}
    for k, v in out.items():
        cur.update(_currency_body(st, k, 0, v))
    return ctx.ok({'currency': cur},
                  '★ 加货币 %s' % ','.join('%s=%d' % (k, v) for k, v in out.items()))


GUJI_REWARD_KEYS = ('prestige', 'yinpiao', 'gongxiandian')
GUJI_REWARD_MAX = {'prestige': 5000, 'yinpiao': 1000000, 'gongxiandian': 4000}


def _guaji_reward(ctx, st, req, record_id):
    """师门挂机任务奖励：服务端真实入账（钱包 + 师门贡献日账）。

    客户端 `TeacherGuaJiTaskUtil:getReward` 只上报 net_attr
    (`prestige/yinpiao/gongxiandian`)；服务端按白名单和上限核算，不再把
    客户端给的值原样当成功。贡献点与普通师门任务共用 `teacher_awards.today`
    4000/日上限，prestige 仍吃掌门令 +10%。
    """
    import fz_api.content_fill as _CF
    import fz_api.wallet as _W

    with _W._wallet_lock(ctx):
        w = _W._migrate_once(ctx)
        ledger = _CF._teacher_ledger(ctx, w, st)
        awards = ledger.setdefault('guajiAwards', {})
        if not isinstance(awards, dict):
            awards = ledger['guajiAwards'] = {}
        if record_id:
            prev = awards.get(record_id)
            if isinstance(prev, dict):
                ret = dict(prev)
                ret['today_point'] = _num(ledger.get('today'))
                ret['daily_cap'] = _CF.DEVOTE_DAILY_CAP
                return ctx.ok(ret, '★ 挂机任务奖励重试：%s（不重复入账）' % record_id)

        buff = {}
        out = {}
        now = int(time.time())
        for kind, cnt in req:
            if kind not in GUJI_REWARD_KEYS:
                return ctx.fail('师门任务奖励类型异常：%s' % kind,
                                '★ guajiTask 拒绝未知奖励币种 %s' % kind)
            cnt = int(_num(cnt))
            if cnt < 0:
                return ctx.fail('师门任务奖励数值异常', '★ guajiTask 拒绝负数 %s=%d' % (kind, cnt))
            cnt = min(cnt, GUJI_REWARD_MAX[kind])
            if kind == 'prestige' and cnt > 0 and buff_expiry(ctx, 'shimenbuff1') > now:
                bonus = int(cnt * 0.10)
                if bonus > 0:
                    cnt += bonus
                    buff['shimenbuff1'] = bonus
            if kind == 'gongxiandian':
                remaining = max(0, _CF.DEVOTE_DAILY_CAP - _num(ledger.get('today')))
                cnt = min(cnt, remaining)
                ledger['today'] = _num(ledger.get('today')) + cnt
            bucket = _W._role_bucket(ctx, w, kind)
            before = int(_num(bucket.get(kind)))
            after = before + cnt
            if cnt:
                bucket[kind] = after
                _W._record_mutation(ctx, w, 'add', kind, cnt, after, record_id)
            out[kind] = {'value': cnt, 'count': after, 'desc': ''}

        payload = {'currency': out, 'addType': 'guajiTask', 'buff': buff,
                   'today_point': _num(ledger.get('today')),
                   'daily_cap': _CF.DEVOTE_DAILY_CAP}
        if record_id:
            awards[record_id] = payload
            if len(awards) > 300:
                for old in list(awards)[:-300]:
                    awards.pop(old, None)
        _W._save(ctx, w, 'guaji task reward %s' % (record_id or '-'))
        if record_id:
            mirror = st.setdefault('guajiAwards', {})
            if not isinstance(mirror, dict):
                mirror = st['guajiAwards'] = {}
            mirror[record_id] = payload
            if len(mirror) > 300:
                for old in list(mirror)[:-300]:
                    mirror.pop(old, None)
            _save(ctx, st)
        _mark(st, 'guajiTaskReward',
              '%s %s' % (record_id or '-', ','.join('%s%+d' % (k, v['value'])
                                                    for k, v in out.items())))
    return ctx.ok(payload, '★ 师门挂机任务奖励：%s'
                  % (','.join('%s%+d' % (k, v['value']) for k, v in out.items()) or '无'))


def _ep_add_currency_number(ctx, st):
    req = _currency_req(ctx)
    add_type = _s(ctx.param('addType'))
    obj = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
    params = obj.get('params')
    if isinstance(params, str):
        try:
            params = json.loads(params)
        except ValueError:
            params = {}
    record_id = ''
    if isinstance(params, dict):
        record_id = _s(params.get('record_id')).strip()
        if len(record_id) > 120:
            record_id = ''
    if add_type == 'guajiTask':
        return _guaji_reward(ctx, st, req, record_id)
    buff = {}
    out = {}
    for kind, cnt in req:
        if cnt < 0:
            left = add_currency(ctx, kind, cnt)
            if left is None:
                left = get_currency(ctx, kind)
        else:
            left = add_currency(ctx, kind, cnt)
            if left is None:
                # ★ 2026-11-25（接口审计 wallet-items-01）：以前 add 失败仍把
                #   客户端上报值原样回显成 value，形成“假获得、零落账”。
                #   未注册/写入失败必须明确失败，不能回 errcode=0。
                return ctx.fail('货币 %s 未注册或写入失败' % kind,
                                '★ add_currency_number：%s 不在钱包注册表（或写入失败）'
                                % kind)
        out[kind] = (_num(left), cnt)
    if not out:
        # 她那边可能只传 addType（挂机结算）：没有币种就回空对象，`MapIsEmpty` 会兜住
        out = {}
    _mark(st, 'add_currency_number',
          'addType=%s %s' % (add_type, ','.join('%s%+d' % (k, v[1]) for k, v in out.items())))
    body = {}
    for k, (cnt, val) in out.items():
        body.update(_currency_body(st, k, val, cnt))
    payload = {'currency': body, 'addType': add_type, 'buff': buff}
    _save(ctx, st)
    return ctx.ok(payload,
                  '★ 网络属性变更：%s' % (','.join('%s%+d' % (k, v[1]) for k, v in out.items()) or '无'))


def _ep_exchange_yinpiao(ctx, st):
    number = ctx.int_param('number')
    kind = _s(ctx.param('type')).lower()
    if kind in ('yuanbao', '2', '3', 'gold'):
        wallet = get_currency(ctx, 'yuanbao')
        cost = number if number > 0 else min(wallet, YINPIAO_DIALOG_NUM // YINPIAO_PER_YUANBAO)
        if wallet < cost:
            return ctx.fail('元宝不足，当前只有%d元宝。' % wallet, '★ 兑换银票：元宝不足')
        add = max(1, cost) * YINPIAO_PER_YUANBAO
        import fz_api.wallet as _WX
        left = add_currency(ctx, 'yuanbao', -cost, ref=_WX.silent_ref('exchange'))
        if left is None:
            return ctx.fail('元宝不足，当前只有%d元宝。' % wallet,
                            '★ 兑换银票：扣款失败（余额未变）')
        got = add_currency(ctx, 'yinpiao', add, ref=_WX.silent_ref('exchange'))
        if got is None:
            add_currency(ctx, 'yuanbao', cost, ref=_WX.silent_ref('exchange_refund'))      # 银票入账失败，原路退回元宝
            return ctx.fail('银票入账失败，请重试。',
                            '★ 兑换银票：银票入账失败，已退回元宝')
        _mark(st, 'exchange_yinpiao', '元宝兑换银票：-%d 元宝 / +%d 银票' % (cost, add))
        _save(ctx, st)
        # `HomelandModule.lua:312` 读 `data.get_yinpiao` + `data.next_yuanbao`
        return ctx.ok({'get_yinpiao': add, 'next_yuanbao': _num(left), 'costYb': cost},
                      '★ 元宝兑换银票（+%d 银票 / 余 %d 元宝）' % (add, _num(left)))
    # cheque：`result.arg2 - 1`（0..3）对应 homemoney200/1500/2500/5000
    order = ('homemoney200', 'homemoney1500', 'homemoney2500', 'homemoney5000')
    amounts = {'homemoney200': 200, 'homemoney1500': 1500,
               'homemoney2500': 2500, 'homemoney5000': 5000}
    idx = number if 0 <= number < len(order) else 0
    key = kind if kind in amounts else order[idx]
    add = amounts.get(key, 200)
    import fz_api.wallet as _WC
    add_currency(ctx, 'yinpiao', add, ref=_WC.silent_ref('cheque'))
    _mark(st, 'exchange_yinpiao', '票据兑换银票：%s → +%d' % (key, add))
    _save(ctx, st)
    return ctx.ok({'get_yinpiao': add, 'next_yuanbao': get_currency(ctx, 'yuanbao')},
                  '★ 票据兑换银票 +%d' % add)


def _ep_get_item_count(ctx, st):
    iid = _s(ctx.param('itemId')) or DEFAULT_ITEM
    key, v = _server_entry(st, iid)
    if v is None:
        return ctx.ok({'count': get_count(ctx, iid), 'limit': DEFAULT_LIMIT, 'itemId': iid},
                      '★ 物品数量 %s（不在服务端表里，按包袱算）' % iid)
    # 她 `RoleUseItem_XinShenLiHe.lua:63` 读 `itemData.limit`（nil 会 error）
    return ctx.ok({'count': _num(v.get('count')), 'limit': _num(v.get('limit'), DEFAULT_LIMIT),
                   'itemId': iid},
                  '★ 物品数量 %s = %d/%d' % (iid, _num(v.get('count')), _num(v.get('limit'), DEFAULT_LIMIT)))


def _ep_get_item_map(ctx, st):
    item_map = {}
    for k, v in st['serverItems'].items():
        if isinstance(v, dict):
            item_map[k] = {'count': _num(v.get('count')),
                           'limit': _num(v.get('limit'), DEFAULT_LIMIT)}
    # `LianGongPresenter.lua:817` / `XinShenPresenter.lua:256` 读 `data.itemMap`（对象！）
    return ctx.ok({'itemMap': item_map}, '★ 服务端物品表（%d 种）' % len(item_map))


def _ep_add_item_count(ctx, st):
    iid = _s(ctx.param('itemId')) or DEFAULT_ITEM
    n = ctx.int_param('count')
    # ★★ 2026-10-26：`accpoint` / `characterPoint` 是拳脚系统的**虚拟资源**，
    #   真账分别在 `fist_main_state.accpoint` 与
    #   `fist_liangong_state.characterPoint`；把它们写进 items_state.serverItems
    #   没有任何拳脚系统会读（GM「增加固身元气/特性见解」看起来成功但无效）。
    #   这里按真实账本转发，客户端按钮无需改包。
    if iid in ('accpoint', 'characterPoint'):
        try:
            if iid == 'accpoint':
                import fz_api.fist_main as _FM
                _fm = _FM._load(ctx)
                cur = _num(_fm.get('accpoint'))
                if n < 0 and cur + n < 0:
                    return ctx.fail('物品不足', '★ addItemCount：accpoint 只有 %d，要 %d' % (cur, n))
                _fm['accpoint'] = cur + n
                _FM._save(ctx, _fm)
                new = _fm['accpoint']
            else:
                import fz_api.fist_liangong as _FL
                _fl = _FL._load(ctx)
                cur = _num(_fl.get('characterPoint'))
                if n < 0 and cur + n < 0:
                    return ctx.fail('物品不足', '★ addItemCount：characterPoint 只有 %d，要 %d' % (cur, n))
                _fl['characterPoint'] = cur + n
                _FL._save(ctx, _fl)
                new = _fl['characterPoint']
            _mark(st, 'addItemCount', '%s %+d → %d（拳脚真账本）' % (iid, n, new))
            _save(ctx, st)
            return ctx.ok({'itemId': iid, 'count': new},
                          '★ %s 增减 %+d（现 %d，拳脚真账本）' % (iid, n, new))
        except Exception as e:                 # noqa: BLE001
            return ctx.fail('拳脚资源写入失败：%s' % e,
                            '★ addItemCount：%s 转发失败：%s' % (iid, e), errcode=1)
    key, v = _server_entry(st, iid)
    if v is None:
        key = canon(iid) or iid
        st['serverItems'][key] = {'count': 0, 'limit': DEFAULT_LIMIT}
        v = st['serverItems'][key]
    if n < 0 and _num(v.get('count')) + n < 0:
        return ctx.fail('物品不足', '★ addItemCount：%s 只有 %d，要 %d' % (iid, _num(v.get('count')), n))
    v['count'] = _num(v.get('count')) + n
    _mark(st, 'addItemCount', '%s %+d → %d' % (key, n, v['count']))
    _save(ctx, st)
    # `ServerActionSystem.lua:419` → `__saveAction(data.dataVer, ...)` ⇒ 必须有数字 dataVer
    return ctx.ok({'itemId': key, 'count': v['count']},
                  '★ 物品增减 %s %+d（现 %d）' % (key, n, v['count']))


def _ep_refresh_item_map_cache(ctx, st):
    for iid in _mind_items():
        st['serverItems'].setdefault(iid, {'count': 0, 'limit': DEFAULT_LIMIT})
    _mark(st, 'refreshItemMapCache', '刷新物品表缓存（%d 种）' % len(st['serverItems']))
    _save(ctx, st)
    return ctx.ok({'itemMap': {k: {'count': _num(v.get('count')),
                                   'limit': _num(v.get('limit'), DEFAULT_LIMIT)}
                               for k, v in st['serverItems'].items() if isinstance(v, dict)}},
                  '★ 刷新服务端物品表缓存')


def _ok_list(ctx, arr, note):
    """`data` **本身就是数组**的应答（`check_goods_valid`）。

    ★ 不能写 `ctx.ok(arr)`：`Ctx.ok` 缺 `dataVer` 时会 `dict(data)`，
    对**非空数组**会 `ValueError: dictionary update sequence element #0 has length 2; 2 is required`
    （空数组侥幸能过 ⇒ 探测不带参数时看不出来！）。她那边 `BaseHttp:createGetResponseFunction`
    把 `data` 原样透传，本来也不需要 `dataVer`。
    """
    return ctx.enc({'errcode': 0, 'data': arr, 'rand_t': time.time()}), note


# ===========================================================================
# ★★ 限时特权类商品（2026-10-21 抓包确定真实用途）
# ---------------------------------------------------------------------------
# 官方商城里这三件 `itype=1`，但**不是**普通背包物品 —— 它们买到后给一段时间的增益，
# 由客户端各处通过 `checkGoodsValid({itemId})` 判定是否生效：
#
#   `yuhuiling` 八方游侠（官方 dsc1 原文）：
#       「一块刻着"天御汇成"四字的金牌，可以加速获取游字令。使用后参与八方游历，
#         单次获得游字令增加10%，但上限不变。经验和潜能增加25%，且每日增加的最高
#         上限为2500。（限时14天）」
#   `shimenbuff1` 掌门令：一个月内完成师门任务时获得 10% 师门声望加成。
#   `byfenshenfu` 包月分身符：30 天内可同时打工/练功/打坐。
#
# ★ 客户端消费方式（`FestivalLanternRiddleRewardModel.lua:205-215` 等）：
#     HttpManagerEx:checkGoodsValid({"yuhuiling"}, function(..., data)
#         for k,v in pairs(data) do
#             if "yuhuiling" == v.itemId and v.number > 0 then isBuff = true end
#         end
# ★ 而购买后客户端走的是 `aftreBuyGoodsSuccess` 的 `itype==1` 分支
#   （`addAttr("guanqiaLimit", n)`），**根本不会**把它塞进背包 ⇒
#   如果 `check_goods_valid` 只查背包，`number` 永远是 0 ⇒ 增益永远不生效。
#   ⇒ 服务端必须自己记"这段特权什么时候到期"。
BUFF_DAYS = {
    'yuhuiling': 14,        # 八方游侠
    'shimenbuff1': 30,      # 掌门令
    'byfenshenfu': 30,      # 包月分身符
}
BUFF_STATE = 'buffs'


def buff_expiry(ctx, iid):
    """这件限时特权还要到什么时候（unix 秒，0=没有）。"""
    try:
        import fz_api.store as _ST
        d = _ST.load_user(ctx, BUFF_STATE, {})
        return int((d.get('expires') or {}).get(iid) or 0)
    except Exception:                              # noqa: BLE001
        return 0


def grant_buff(ctx, iid, days):
    """给当前账号续 N 天某件限时特权，返回新的到期时间。"""
    import fz_api.store as _ST
    d = _ST.load_user(ctx, BUFF_STATE, {})
    ex = d.setdefault('expires', {})
    now = int(time.time())
    ex[iid] = max(now, int(ex.get(iid) or 0)) + int(days) * 86400
    _ST.save_user(ctx, BUFF_STATE, d, note='buff %s +%dd' % (iid, days))
    return ex[iid]


def _ep_check_goods_valid(ctx, st):
    obj = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
    ids = obj.get('itemIds')
    if not isinstance(ids, list):
        ids = [ctx.param('itemIds')] if ctx.param('itemIds') else []
    out = []
    now = int(time.time())
    for it in ids:
        if isinstance(it, dict):
            it = it.get('id') or it.get('itemId')
        iid = _s(it)
        if not iid:
            continue
        # 她 `BaseItem.lua:630` / `FestivalModule.lua:680` 读 `v.itemId` 与 `v.number`
        n = get_count(ctx, iid)
        if n <= 0 and iid in BUFF_DAYS and buff_expiry(ctx, iid) > now:
            n = 1          # 限时特权生效中 ⇒ 报"有 1 个"，客户端据此开启增益
        out.append({'itemId': iid, 'number': n})
    return _ok_list(ctx, out, '★ 校验 %d 件物品（数组，元素带 itemId/number）' % len(out))


def _ep_server_resource_count(ctx, st):
    obj = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
    lst = obj.get('itemList')
    if not isinstance(lst, list):
        lst = []
    rows = []
    for it in lst:
        if not isinstance(it, dict):
            continue
        rid = _s(it.get('id'))
        rtype = _num(it.get('type'))
        if not rid:
            continue
        # type 10 = 货币管理表新货币 / 5 = 缓存数据货币 ⇒ 走钱袋子；4、6 = 服务器物品
        cnt = get_currency(ctx, rid) if rtype in (5, 10) else get_count(ctx, rid)
        # 她 `DuplicatePurchaseCheck701.lua:62` 少一条就 error（被吞 ⇒ 卡死）⇒ 必须每条都回
        rows.append({'id': rid, 'type': rtype, 'count': cnt})
    return ctx.ok({'countData': rows}, '★ 服务器资源数量（%d 条）' % len(rows))


def _ep_special_item_exchange(ctx, st):
    obj = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}

    def _pairs(v):
        out = []
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    out.append((_s(it.get('id')), _num(it.get('num') or it.get('count'))))
                elif isinstance(it, (list, tuple)) and len(it) >= 2:
                    out.append((_s(it[0]), _num(it[1])))
        elif isinstance(v, dict):
            for k, n in v.items():
                out.append((_s(k), _num(n)))
        return [(a, b) for a, b in out if a]

    exch = _pairs(obj.get('exchangeItems'))
    target = _pairs(obj.get('targetItems'))
    if not exch or not target:
        # 上行没给清单就是空动作（她客户端只有拿到 `result.arg2/arg3` 才会调）
        return ctx.ok({'targetItems': []}, '★ 特殊物品兑换：上行没有清单，空动作')
    for iid, n in exch:
        if get_count(ctx, iid) < n:
            # 她 `CommonResults.lua:3731`：errcode 1 = 非法
            return ctx.fail('物品不足，无法兑换', '★ 特殊物品兑换：%s 只有 %d，要 %d'
                            % (iid, get_count(ctx, iid), n), 1)
    for iid, n in exch:
        add_count(ctx, iid, -n)
    for iid, n in target:
        grant(ctx, iid, n)
    _mark(st, 'special_item_exchange', '%s → %s'
          % (','.join('%s×%d' % x for x in exch), ','.join('%s×%d' % x for x in target)))
    _save(ctx, st)
    return ctx.ok({'targetItems': [{'id': i, 'num': n} for i, n in target]},
                  '★ 特殊物品兑换：%s → %s'
                  % (','.join('%s×%d' % x for x in exch), ','.join('%s×%d' % x for x in target)))


def _reel_reward(item_id):
    """礼盒开出哪一卷（`breakThroughItems["Items"]` 里的真 id）。

    她 `RoleUseItem_XuJuanLiHe.lua:21` 会用 `info.id` 去查表并取 `.name`，
    查不到就抛错（被吞 ⇒ 卡面），所以**只能发她表里真实存在的 id**。
    """
    items = break_through_items()
    pref = {'22jianghureelbox': ('江湖',), '22menpaireelbox': ('门派',),
            '22quanreelbox': ('江湖', '门派')}.get(_s(item_id))
    keys = sorted(items.keys())
    if pref:
        for k in keys:
            nm = _clean((items.get(k) or {}).get('name'))
            if any(p in nm for p in pref):
                return k
    for k in keys:
        if '续卷' in _clean((items.get(k) or {}).get('name')):
            return k
    return keys[0] if keys else ''


def _ep_consume_special_props(ctx, st):
    iid = _s(ctx.param('itemId')) or DEFAULT_REEL
    n = max(1, ctx.int_param('number') or 1)
    ok, left, src = _take_any(ctx, st, iid, n)
    if not ok:
        return ctx.fail('物品不足', '★ consumeSpecialProps：%s 只有 %d，要 %d' % (iid, left, n))
    rid = _reel_reward(iid)
    rewards = []
    if rid:
        _give(st, rid, 1)
        rewards.append({'id': rid, 'num': 1})
    st['currencyVersion'] = _num(st.get('currencyVersion'), 1) + 1
    nm = _clean((break_through_items().get(rid) or {}).get('name')) or rid
    _mark(st, 'consume_special_props', '消耗 %s×%d → %s×1' % (iid, n, rid))
    _save(ctx, st)
    # `rewards` 必须是**数组**，元素带 id/num
    return ctx.ok({'rewards': rewards, 'currencyVersion': st['currencyVersion'],
                   'itemId': iid, 'count': left},
                  '★ 开启 %s：获得 %s×1' % (iid, nm))


#: `upgrade_user_bag` 的 type → 表 / 状态键 / 存档格数字段。
#: ★ 三类"格数"（背包、仓库、神兵上限）档位体系完全不同，**不能共用一个 state 键**，
#:   否则神兵上限会把 `warehouseLevel` 写成 1..6，仓库面板立刻错乱。
_UPGRADE_KINDS = {
    1: {'label': '背包', 'path': None, 'title': '背包',
        'state': 'bagLevel', 'space': ('weight',)},
    2: {'label': '仓库', 'path': None, 'title': '仓库',
        'state': 'warehouseLevel', 'space': ('baseCkLimit', 'ckLimit')},
    3: {'label': '神兵携带上限', 'path': 'godcarry', 'title': 'Sheet1',
        'state': 'arsenalLevel', 'space': ('bagShenBingNumLimit',)},
    5: {'label': '神兵拥有上限', 'path': 'godhold', 'title': 'Sheet1',
        'state': 'weaponholdLevel', 'space': ('shenBingNumLimit',)},
}


def _upgrade_table(kind):
    """`upgrade_user_bag` 的 type → {档位: 配置}。

    1 背包 / 2 仓库 / 3 神兵携带上限 / 5 神兵拥有上限。
    未知 type 落回仓库（保持旧行为）。
    """
    meta = _UPGRADE_KINDS.get(kind) or _UPGRADE_KINDS[2]
    if meta['path'] == 'godcarry':
        t = _lua(_GODCARRY)
    elif meta['path'] == 'godhold':
        t = _lua(_GODHOLD)
    elif kind == 2:
        t = _lua(_WHUP)
    else:
        t = _lua(_BAGUP)
    node = t.get(meta['title'])
    out = {}
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, dict):
                out[_num(v.get('id'), _num(k))] = v
    return out


def _space_to_level(cfg, space):
    """格数 → 配置档 id。

    精确命中优先；命中不了取**最接近**的一档（与客户端 `Bag:__getLevelByBagSpace`
    的容错一致，见 #8/#11）。cfg 为空或 space 非法时返回 None。
    """
    if not cfg:
        return None
    try:
        want = int(float(space))
    except (TypeError, ValueError):
        return None
    hit = []
    near = None
    near_diff = None
    for lid, row in cfg.items():
        if not isinstance(row, dict):
            continue
        try:
            c = int(float(row.get('bagcount')))
        except (TypeError, ValueError):
            continue
        if c == want:
            hit.append(lid)
        d = abs(c - want)
        if near_diff is None or d < near_diff:
            near, near_diff = lid, d
    if hit:
        return max(hit)
    return near


def _current_space(ctx, kind):
    """从**存档**取当前真实格数。字段随 type 不同，见 `_UPGRADE_KINDS`。"""
    meta = _UPGRADE_KINDS.get(kind) or _UPGRADE_KINDS[2]
    try:
        import fz_api.role_data as _rd
    except Exception:                              # noqa: BLE001
        return None
    try:
        return _rd.role_attr(ctx, *meta['space'])
    except Exception:                              # noqa: BLE001
        return None


def _ep_upgrade_user_bag(ctx, st):
    kind = ctx.int_param('type') or 1
    level = ctx.int_param('level')
    meta = _UPGRADE_KINDS.get(kind) or _UPGRADE_KINDS[2]
    cfg = _upgrade_table(kind)
    label = meta['label']
    cur_level = _num(st.get(meta['state']), 0)
    # ★★ 2026-10-24（背包升级失败）：**真实档位以存档格数为准**。
    #
    #   以前只信 state 里的 `bagLevel`（默认 1000）。而它和存档里的 `weight`/
    #   `baseCkLimit` 会漂移：GM 扩容过、存档回滚过、老账号从来没写过 bagLevel …
    #   于是客户端按 weight 显示 180 格，服务端却认为自己还在 1000 档（30 格），
    #   玩家点「升级」请求 1001 → 服务端判 `1001 > 1000` 成立 ⇒ **真的扣钱把背包
    #   改成 35 格**（降级），或者反过来把一个早已是 1012 档的号按 1000 档收费。
    #
    #   现在：能从存档格数反查出档位就以它为准（客户端也是按 weight 显示格数，
    #   两者必须同源）；反查不到（新号 / 存档没 weight）才退回 state，最后退回最低档。
    _real_level = _space_to_level(cfg, _current_space(ctx, kind))
    if _real_level is not None:
        cur_level = _real_level
    elif cur_level not in cfg:
        cur_level = min(cfg) if cfg else 1000
    st[meta['state']] = cur_level
    if level <= 0:
        # 上行没带等级（探测/异常请求）：回当前等级
        level = cur_level
    # ★ 先处理"不高于当前"，再判断档位是否存在。
    #   以前 `node is None` 在前 ⇒ 请求 999（比当前低、也不在表里）会报"已达最高等级"，
    #   玩家看到的是误导性提示。
    if level <= cur_level:
        cur_node = cfg.get(cur_level) or {}
        return ctx.ok({'count': 0, 'currency': _num(cur_node.get('currency')) or 1,
                       'level': cur_level, 'bagcount': _num(cur_node.get('bagcount')),
                       'type': kind},
                      '★ %s当前第 %d 档/%d 格（请求 %d 不高于当前，未扣费未回退）'
                      % (label, cur_level, _num(cur_node.get('bagcount')), level))
    node = cfg.get(level)
    if node is None:
        return ctx.fail('%s已达最高等级' % label,
                        '★ %s扩容：等级 %d 不在她的表里（当前 %d 档）'
                        % (label, level, cur_level))
    cost = _num(node.get('count'))
    cur = _num(node.get('currency'))
    space = _num(node.get('bagcount'))
    unit = {1: 'money', 2: 'yuanbao'}.get(cur)
    unit_name = {1: '碎银', 2: '元宝'}.get(cur, '碎银')
    if level == cur_level:
        # 已经在这一档了：只回信息，**不重复收费**（她客户端只会请求 `_BagLevel+1`）
        return ctx.ok({'count': cost, 'currency': cur if cur else 1, 'level': level,
                       'bagcount': space, 'type': kind},
                      '★ %s当前 %d 格（`%s` 第 %d 档，未扣费）' % (label, space, label, level))
    if cost > 0 and unit and get_currency(ctx, unit) < cost:
        return ctx.fail('%s不足，升级%s需要%d%s'
                        % (currency_name(unit), label, cost, currency_name(unit)),
                        '★ %s扩容：%s 不够（%d/%d）'
                        % (label, currency_name(unit), get_currency(ctx, unit), cost))
    if cost > 0 and unit:
        import fz_api.wallet as _WB
        add_currency(ctx, unit, -cost, ref=_WB.silent_ref('bagupgrade'))
    st[meta['state']] = level
    # `Bag.lua:8` 的 `CurrencyType`：1=碎银 2=元宝（`cur` 是**货币编码**，不是币种名）
    unit_name = {1: '碎银', 2: '元宝'}.get(cur, '碎银')
    _mark(st, 'upgrade_user_bag', '%s → %d 级/%d 格，花费 %d %s' % (label, level, space, cost, unit_name))
    _save(ctx, st)
    # `Bag.lua:46`：`if data.count then` + `CurrencyType[tostring(data.currency)]` ⇒ 两个都得是数字
    return ctx.ok({'count': cost, 'currency': cur if cur else 1, 'level': level,
                   'bagcount': space, 'type': kind},
                  '★ %s扩容到 %d 格（花 %d %s）' % (label, space, cost, unit_name))


def _ck(st, ckname):
    box = st['ck'].get(ckname)
    if not isinstance(box, dict):
        box = {'ver': 1, 'items': {}, 'update_time': int(time.time())}
        st['ck'][ckname] = box
    if not isinstance(box.get('items'), dict):
        box['items'] = {}
    box['ver'] = _num(box.get('ver'), 1)
    return box


def _ck_version_matches(ctx, box):
    # 客户端查询仓库后提交版本；同一请求断线重试不能再次扣货。
    ver = ctx.param('ver')
    try:
        return ver is not None and str(ver).strip() == str(box['ver'])
    except (TypeError, ValueError):
        return False


def _ck_conflict(ctx, box, ckname, action):
    """仓库版本冲突。

    ★ 2026-12-03：藏衣阁按官方 `200 + errcode=-1 + data.ver` 回
      （`ShenBingRepair.lua:319-322/348-351` 佐证该契约）；客户端补丁
      已把 `CangYiGeModel.putItem` 的 -1 分支移进 200 分支。
      悬兵洞/神兵修复仍回 errcode=1：那条链路在官方客户端里对 -1 会
      **递归重试后再 return false**，外层 RETRY 还会拿旧 ver 再发一次，
      在没有 onlyid 幂等的旧调用方上会重复入库。
    """
    if ckname == 'cangyige':
        return ctx.fail('仓库已更新，请重新查询', '★ %s：%s 版本冲突（当前 ver=%s）'
                        % (ckname, action, box.get('ver')),
                        errcode=-1, data={'ver': _num(box.get('ver'), 1),
                                          'ckname': ckname})
    return ctx.fail('仓库已更新，请重新查询', '★ %s：%s 版本冲突（当前 ver=%s）'
                    % (ckname, action, box.get('ver')))


def _ck_ack_key(ckname, onlyid, key, nonce=''):
    return '%s|%s|%s|%s' % (_s(ckname), _s(onlyid), _s(key), _s(nonce))


def _ck_ack_get(st, ckname, onlyid, key, box_ver=None, nonce=''):
    acks = st.get('ckAcks')
    if not isinstance(acks, dict) or not onlyid:
        return None
    ack = acks.get(_ck_ack_key(ckname, onlyid, key, nonce))
    if not isinstance(ack, dict):
        return None
    # ★ 2026-12-03：ack 必须与“入库当时的仓库版本”绑定。否则同一件衣服
    #   放入→取出→再放入（onlyid 相同）会命中旧 ack，回放成功却不写回仓库，
    #   客户端删了背包行、仓库却是空的（物品凭空消失）。
    if box_ver is not None and _num(ack.get('ver')) != _num(box_ver):
        return None
    return ack


def _ck_ack_clear(st, ckname, key):
    """出库/清空仓库后，丢弃该物品所有 onlyid 的入库 ack。"""
    acks = st.get('ckAcks')
    if not isinstance(acks, dict):
        return
    prefix = '%s|' % _s(ckname)
    middle = '|%s|' % _s(key)
    for k in list(acks.keys()):
        if str(k).startswith(prefix) and middle in str(k):
            acks.pop(k, None)


def _ck_ack_put(st, ckname, onlyid, key, ver, update_time, total, nonce=''):
    if not onlyid:
        return
    acks = st.get('ckAcks')
    if not isinstance(acks, dict):
        acks = st['ckAcks'] = {}
    acks[_ck_ack_key(ckname, onlyid, key, nonce)] = {
        'ver': _num(ver, 1), 'update_time': _num(update_time),
        'total': _num(total, 1),
    }
    # 只保留最近 500 条，避免仓库状态无限膨胀。
    if len(acks) > 500:
        for k in list(acks.keys())[:len(acks) - 500]:
            acks.pop(k, None)


def _saved_bag_claims(ctx, st, iid, onlyid=''):
    """未消费的已上传角色背包条目。

    ★ 2026-12-03：旧档/导入档里可能有 `id=0` 或没有唯一 id 的衣服行
      （`Role_Item:getItemOnlyId` 早期版本/手工修复没补），旧实现直接跳过
      ⇒ 客户端点“放入”永远得到“物品不足”，再被 HTTP 层当成网络错误重试。
      现在：有 `onlyid` 时优先精确定位那一行；没有唯一 id 的行用
      `noid:<itemId>:<行号>` 作为稳定 claim 键（同一次上传里行号不变，
      断线重发不会重复入库）。
    """
    from fz_api import scopes
    doc = scopes._read(ctx._role_path, None)
    role = doc[0] if isinstance(doc, list) and doc else doc
    rows = role.get('items') if isinstance(role, dict) else None
    if not isinstance(rows, list):
        return []
    claims = st.get('ckLocalClaims')
    if not isinstance(claims, dict):
        claims = {}
    exact, noid, seen = [], [], set()
    wanted = set(aliases(iid))
    onlyid = _s(onlyid)
    for pos, row in enumerate(rows):
        if not isinstance(row, dict) or _s(row.get('itemId')) not in wanted:
            continue
        rowid = _s(row.get('id'))
        has_unique = rowid.isdigit() and int(rowid) > 0
        if has_unique and onlyid and rowid != onlyid:
            continue
        unique_key = rowid if has_unique else 'noid:%s:%d' % (_s(row.get('itemId')), pos)
        if unique_key in seen:
            continue
        seen.add(unique_key)
        used = max(0, _num(claims.get(unique_key)))
        available = max(0, _num(row.get('count')) - used)
        if not available:
            continue
        # ★ 2026-12-03：指定了具体 onlyid 且能命中唯一 id 行时，只消费那一行；
        #   不能再把同 itemId 的 id=0 旧行排在前面先消费（否则新行明明在背包，
        #   却被旧行的 claim 卡成“物品不足”）。
        (exact if has_unique else noid).append((unique_key, available))
    if onlyid and exact:
        return exact
    return exact + noid


def _claim_saved_bag(st, rows, count):
    claims = st.setdefault('ckLocalClaims', {})
    if not isinstance(claims, dict):
        claims = st['ckLocalClaims'] = {}
    for rowid, available in rows:
        taken = min(count, available)
        claims[rowid] = max(0, _num(claims.get(rowid))) + taken
        count -= taken
        if not count:
            break


def _ep_beput_ckitems(ctx, st):
    ckname = _s(ctx.param('ckname') or ctx.param('ckName') or 'shenbing')
    iid = _s(ctx.param('itemId'))
    total = ctx.int_param('total')
    # ★ 2026-12-03：不能写 `ctx.param('onlyid') or ...` —— Python 里 0 是假值，
    #   旧档 id=0 会被吞成空串，导致 ack 不落、重试拿不到幂等回放。
    _onlyid_raw = ctx.param('onlyid')
    if _onlyid_raw is None:
        _onlyid_raw = ctx.param('only_id')
    onlyid = _s(_onlyid_raw)
    # 客户端每次“放入”生成的唯一请求号：HTTP 层重发会复用同一个 body，
    # 因此同 nonce 才是真正的重试；玩家重新点一次会换 nonce，不能误回放旧 ack。
    nonce = _s(ctx.param('nonce') or ctx.param('client_trans_id') or '')
    if not iid or total <= 0:
        return ctx.fail('物品或数量无效')
    box = _ck(st, ckname)
    key = canon(iid) or iid
    # 同一件装备（onlyid+nonce）的入库请求重试：服务端已扣过背包行并写进仓库，
    # 直接回放首次应答，不能再按 ver 冲突拒绝，也不能重复扣第二件。
    ack = _ck_ack_get(st, ckname, onlyid, key, box.get('ver'), nonce)
    if ack is not None:
        return ctx.ok({'ver': _num(box.get('ver'), 1),
                       'update_time': _num(ack.get('update_time')),
                       'itemId': true_item_id(key),
                       'total': _num(ack.get('total'), total),
                       'duplicate': True},
                      '★ %s 入库 %s×%d（onlyid=%s 重试，幂等回放）'
                      % (ckname, key, total, onlyid))
    if not _ck_version_matches(ctx, box):
        return _ck_conflict(ctx, box, ckname, 'beput_ckitems')
    # 藏衣阁规则：同种衣服只能收藏一件。以前只靠客户端本地计数，
    # 旧档 id=0 按行号 claim 时行序变化可把同一实物入库两次。
    if ckname == 'cangyige' and _num(box['items'].get(key)) > 0:
        return ctx.fail('同种衣服只能收藏一件',
                        '★ 藏衣阁：%s 已在仓库（%d）' % (key, _num(box['items'].get(key))))
    info = ctx.param('info')
    if isinstance(info, list) and not info:
        info = None
    if info is not None and not isinstance(info, dict):
        return ctx.fail('物品详情无效')
    item_info = box.get('itemInfo')
    if not isinstance(item_info, dict):
        item_info = {}
    old_info = item_info.get(key)
    if info and old_info and info != old_info:
        return ctx.fail('仓库中已有不同详情的同名物品')
    # 入库凭据可以是服务端账本，或当前角色已上传存档中的唯一背包行。
    # 存档行消费量与仓库同一次写盘，旧存档重放不会重复入库。
    saved = _saved_bag_claims(ctx, st, iid, onlyid)
    sk, sv = _server_entry(st, iid)
    bk = _find_bag_key(st, iid)
    if sk is not None and _num(sv.get('count')) > 0:
        left = _num(sv.get('count'))
        if left < total:
            return ctx.fail('物品不足，无法入库')
        sv['count'] = left - total
    elif bk is not None and _num(st['bag'].get(bk)) > 0:
        left = _num(st['bag'][bk])
        if left < total:
            return ctx.fail('物品不足，无法入库')
        st['bag'][bk] = left - total
        if not st['bag'][bk]:
            del st['bag'][bk]
    else:
        if sum(n for _, n in saved) < total:
            return ctx.fail('物品不足，无法入库')
    _claim_saved_bag(st, saved, min(total, sum(n for _, n in saved)))
    if info:
        box['itemInfo'] = item_info
        item_info[key] = info
    box['items'][key] = _num(box['items'].get(key)) + total
    box['ver'] = _num(box.get('ver'), 1) + 1
    box['update_time'] = int(time.time())
    _ck_ack_put(st, ckname, onlyid, key, box['ver'], box['update_time'], total, nonce)
    _mark(st, 'beput_ckitems', '%s 入库 %s×%d（ver=%d，onlyid=%s）'
          % (ckname, key, total, box['ver'], onlyid or '-'))
    _save(ctx, st)
    # `CangYiGeModel.lua:284` 读 `data.ver` 与 `data.update_time`；
    # itemId 统一回真 itemId（与列表/出库一致，见 wallet-items-03）。
    return ctx.ok({'ver': box['ver'], 'update_time': box['update_time'],
                   'itemId': true_item_id(key), 'total': total},
                  '★ %s 入库 %s×%d（回包 itemId=%s）'
                  % (ckname, key, total, true_item_id(key)))


def _ep_outgoing_ckitems(ctx, st):
    ckname = _s(ctx.param('ckname') or ctx.param('ckName') or 'shenbing')
    iid = _s(ctx.param('itemId'))
    cnt = ctx.int_param('count')
    if not iid or cnt <= 0:
        return ctx.fail('物品或数量无效')
    box = _ck(st, ckname)
    if not _ck_version_matches(ctx, box):
        return _ck_conflict(ctx, box, ckname, 'outgoing_ckitems')
    key = next((k for k in aliases(iid) if k in box['items']), None)
    have = _num(box['items'].get(key)) if key is not None else 0
    if have < cnt:
        return ctx.fail('仓库里没有这么多', '★ 出库：%s 只有 %d，要 %d' % (iid, have, cnt))
    box['items'][key] = have - cnt
    if box['items'][key] <= 0:
        del box['items'][key]
        if isinstance(box.get('itemInfo'), dict):
            box['itemInfo'].pop(key, None)
    _give(st, key, cnt)              # 出库 → 回到服务端物品表（她那边同时也会 addItemCount）
    _ck_ack_clear(st, ckname, key)   # 出库后同 onlyid 再入库不能命中旧 ack
    box['ver'] = _num(box.get('ver'), 1) + 1
    box['update_time'] = int(time.time())
    _mark(st, 'outgoing_ckitems', '%s 出库 %s×%d（ver=%d）' % (ckname, key, cnt, box['ver']))
    _save(ctx, st)
    # `CangYiGeModel.lua:217` 读 `data.ver` `data.itemId` `data.total`
    # ★ 2026-11-25（接口审计 wallet-items-03）：仓库内部存的是 shoplist 商品键，
    #   客户端 `addItemCount(data.itemId)` 只认真 itemId。出库必须换回 itemId，
    #   否则收藏装备会从仓库消失、背包里却“物品不存在”。
    return ctx.ok({'ver': box['ver'], 'itemId': true_item_id(key), 'total': cnt,
                   'update_time': box['update_time']},
                  '★ %s 出库 %s×%d（回包 itemId=%s）'
                  % (ckname, key, cnt, true_item_id(key)))


def _ep_del_ckitems(ctx, st):
    ckname = _s(ctx.param('ckname') or ctx.param('ckName') or 'shenbing')
    box = _ck(st, ckname)
    n = len(box['items'])
    box['items'] = {}
    box.pop('itemInfo', None)
    acks = st.get('ckAcks')
    if isinstance(acks, dict):
        for k in list(acks.keys()):
            if str(k).startswith('%s|' % ckname):
                acks.pop(k, None)
    box['ver'] = _num(box.get('ver'), 1) + 1
    box['update_time'] = int(time.time())
    _mark(st, 'del_ckitems', '清空 %s（%d 件）' % (ckname, n))
    _save(ctx, st)
    return ctx.ok({'ver': box['ver'], 'ckname': ckname}, '★ 清空仓库 %s（%d 件）' % (ckname, n))


_HANDLERS = {
    'useItem': _ep_use_item,
    'use_shop_goods': _ep_use_shop_goods,
    'view_currency_by_type': _ep_view_currency,
    'update_currency_by_type': _ep_update_currency,
    'add_currency_by_type': _ep_add_currency_by_type,
    'add_currency_number': _ep_add_currency_number,
    'exchange_yinpiao': _ep_exchange_yinpiao,
    'getItemCount': _ep_get_item_count,
    'getItemMap': _ep_get_item_map,
    'addItemCount': _ep_add_item_count,
    'refreshItemMapCache': _ep_refresh_item_map_cache,
    'check_goods_valid': _ep_check_goods_valid,
    'get_server_resource_count': _ep_server_resource_count,
    'special_item_exchange': _ep_special_item_exchange,
    'consume_special_props': _ep_consume_special_props,
    'upgrade_user_bag': _ep_upgrade_user_bag,
    'beput_ckitems': _ep_beput_ckitems,
    'outgoing_ckitems': _ep_outgoing_ckitems,
    'del_ckitems': _ep_del_ckitems,
}


def handle(ctx):
    ep = ctx.endpoint
    fn = _HANDLERS.get(ep)
    if fn is None:
        return None
    with _ITEMS_LOCK:
        if ep in ('beput_ckitems', 'outgoing_ckitems', 'del_ckitems'):
            ctx = _PinnedItemsContext(ctx)
        st = _load(ctx)
        return fn(ctx, st)
