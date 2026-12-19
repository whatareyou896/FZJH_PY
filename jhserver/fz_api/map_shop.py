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
"""地图内买卖与杂项 —— NPC/冥币/美誉/声望/游字令商人、弃兵土堆、龙舟、科举、七夕、
七日应缘、活动积分、行动点、房间扩建、副本重置。

**契约出处（逐个读过她的客户端代码，不是猜的；行号是这一版解密的 lua）**

| 接口(URL 末段) | 上行 | 她读的 `data.字段`（类型） | 出处 |
|---|---|---|---|
| `get_history_weapon` | GET，无参 | **自身是数组**，元素 `{type(数0/1), index(数), data(对象，里面 .data)}`；`for i,v in pairs(data)` + `v.type` + `v.data.data` | `MapLayer.lua:523` |
| `throw_weapon/<type>/<index>` | POST `{data,type,index}` | —（只看 errcode） | `MapAddNpcAndItem.lua:256`(弃兵) `:393`(销毁) |
| `buy_npc_goods` | POST `{client_trans_id,itemId,npc_id,couponsId}` | `remove_point`（**数**，`"你花费了"..data.remove_point..unitName` + `currency[unit].num - tonumber(...)` ⇒ 缺了必崩） | `NpcMapBagLayer.lua:1270` |
| `del_buy_npc_time` | POST `{npc_id,itemId}` | —（只看 errcode） | `MapBagLayer.lua:1865` |
| `buy_mingbi_goods` | POST `{order_id,id}` | —（只看 errcode） | `MapBagLayer.lua:2050` |
| `buy_mask_piece_2` | POST `{order_id,id}` | —（只看 errcode） | `MapBagLayer.lua:1959` |
| `buy_trader_goods` | POST `{npc_id,itemId,client_trans_id,voucher_num}` | —（只看 errcode） | `MapBagLayer.lua:1763` |
| `buy_prestige_goods` | POST `{itemId,client_trans_id,npc_id}` | —（只看 errcode） | `MapBagLayer.lua:2149` |
| `get_prestige_goods` | POST `{npc_id,is_refresh}` | `list`(数组，元素 `{itemId(串),price(数),needSw(数),unit(串)}`；`for k,v in pairs(items)` 后 `v.itemId/v.price/v.needSw/v.unit` 全读) `shengwang`(数) `title`(任意，`self.isHaveTitle = title or false`) `remove`(数) `next_yuanbao`(数) `point`(数) `unit`(串) | `MapBagLayer.lua:1506` / `Chapman.lua:470` |
| `add_currency` | POST `{number,shop_id,type}` | `number`(数) `total_points`(数) | `BaseResults.lua:789` / `FestivalModule.lua:1431` |
| `add_land_gift` | POST `{gifTypt,objId}`（她拼错成 gifTypt） | —（只看 errcode） | `NewYearChuanMenModule.lua:48` |
| `add_npc_record/<npcId>` | GET | `npc_sum`(数) `add_points`(数) | `SpecialModule.lua:68` |
| `check_can_play_boat` | GET | —（只看 errcode） | `SpecialModule.lua:331` |
| `check_whether_exam/<id>` | GET | `id`(数；id=2 殿试时读，喂 `Exam:getPalaceQuestion(id)` ⇒ **必须是 dianshitimu 的键**) | `ExamModule.lua:96` |
| `get_dream_reward_skill` | GET | **自身是数组**，元素是武学 id（`for k,skillId in pairs(data)` → `role:addSkillExp(skillId,1)` ⇒ 每个 id 必须能在 `script.skill.skill["skills"]` 里查到，否则 `Skill:getSkill` 返回 nil ⇒ `skill.name` 抛错被吞 ⇒ 卡死） | `CommonResults.lua:3350` |
| `get_equinox_times` | POST `{type}` | `remove`(数，`if data.remove > 0` 且被 `..` 拼) `num`(数) | `SpecialModule.lua:391` |
| `remove_equinox_point` | POST `{type}` | —（只看 errcode） | `SpecialModule.lua:425` |
| `get_exam_point/<id>` | GET | 省试(id=1)：`flag`(数) `cheat`(数0/1) `rightCount`(数) `time`(数) `rank`(数)；殿试(id=2)：`flag`(数) `point`(数) `time`(数) `rank`(数1~3)。`flag ~= nil` 才开面板 | `ExamModule.lua:74/115` + `ExamScoreLayer.lua:130-220` |
| `check_whether_exam` 见上 | | | |
| `get_qixi_record` | GET | **自身是二维数组**：`for day,day_info in ipairs(data)` → `for _,result_info in ipairs(day_info)` → 读 `result_info.day`(数) `.info`(**串** `"1;左npcId;右npcId;level;textIndex"`) `.ratio`(数)；`info` 里的 npcId 必须能在 `others/xiqi.lua["People"]` 查到（`getNpcInfo(...).name`） | `qixi_2018.lua:159` + `QiXiUtil.lua:902` |
| `get_seventh_reward/1` | GET | `daoju`(对象，可缺 ⇒ 缺了走"背包必够"分支) | `FestivalModule.lua:1030` |
| `get_seventh_reward/2` | GET | `first`(布尔 true 才发奖) `daoju`(对象 `{物品键=数量}`) `shuxing`(对象) `currency`(对象) | `FestivalModule.lua:1045` |
| `get_spend_info/<actionId>` | GET | 自身是**对象**：`data[tostring(档位)]`(数；`== 2` 表示该档可领/已领，`== 0` 可继续充值) | `FestivalModule.lua:2579` |
| `remove_config_point` | POST `{com_config,quantity}` | `yuanbao`(数，LadderLantern 分支 `self.currYuanBao = data.yuanbao`)；`remove`(数，字牌兑换分支 `"花费"..tostring(data.remove).."元宝"`) | `LadderLanternLayer.lua:108` / `FestivalModule.lua:2715` |
| `update_daily_point/<id>` | POST `{point}` | —（只看 errcode） | `CommonResults.lua:1506` |
| `update_user_prestige` | POST `{}` | —（只看 errcode，开本门声望榜） | `EMapResults.lua:1353` |
| `extension_room` | POST `{mid,attr,upload,point}` | —（回调体不读 data；她本地已按 `upload` 建好房间） | `UserMap.lua:610` |
| `refresh_fuben_by_yuanbao` | POST `{map_list}` | `remove_yuanbao`(数，`> 0` 才提示"元宝: -N") | `SelectMapModel.lua:425` |

**内容全从她自己的表来**
  * `res/script/store/shoplist.lua["Sheet1"]`（2228 条，键就是 `GoodsHelper:getGoodsResClass(id)`
    查的那个 id，形如 `"100001"`）—— 所有 `itemId` / `name` / `icon` 的唯一来源；
    买回来的东西一律用 `fz_api/items_currency.py` 的 `IC.add_count` 真进包袱。
  * `res/script/others/storechap.lua["Sheet1"]`（176 条）—— 谁是特殊商人（`npcId` + `isnew`）。
  * `res/script/store/storeConfig.lua["Sheet1"]`（70 个新式商铺：`goodsshelf`/`displaycurrency`/
    `location`/`sell`/`start_time`/`end_time`）—— 新式商店 NPC 与开关时间。
  * `res/script/roleTitle/shengwangtouxian.lua["Sheet1"]`（声望头衔表，`shengwang` 门槛）
  * `res/script/others/xiqi.lua["People"]`（68 个七夕人物，`name`/`day`）—— `get_qixi_record` 的配对。
  * `res/script/dreamworld/dreamskill.lua["武学"]`（324 个）∩ `res/script/skill/skill.lua["skills"]`
    —— `get_dream_reward_skill` 只回**两边都有**的 id（少一边就会在她 `skill.name` 那里炸）。
  * `res/script/newmap/mapReset/mapReset.lua`（10 张可重置副本的 `price`）—— `refresh_fuben_by_yuanbao` 的元宝价。
  * `res/script/exam/exam.lua["dianshitimu"]` / `["shengshi"]` —— 殿试题目 id 与省试榜。
  * **钱和物品**：`fz_api/items_currency.py` 导出的 `IC.get_currency / IC.add_currency /
    IC.get_count / IC.add_count / IC.item_info / IC.goods / IC.canon`。
    本模块**不新造第二份钱**（`IC._purse` 读写的是 `work/homeland_state.json["currency"]`）。

**状态（真写盘 `work/map_shop_state.json`，本模块独占）**
`currency`(活动积分/礼券等按 shop_id 记)、`spent`(action → 已用次数，`remove_config_point`
与 `get_config_times`/`get_spend_info` 共用)、`tang`/`shi`(科举成绩)、`equinox`(龙舟次数)、
`weapons`(剑冢/土堆)、`dead_goods`/`mask_piece`/`trader`/`prestige`(各商人的已购次数与刷新次数)、
`spend_tier`(累充档位领没领)、`qixi`(七夕结果)、`seventh`(七日应缘)、`fuben_reset`(副本章节重置)、
`room_upload`(房间扩建上传表)、`daily_point`。

**已知的取舍 / 还没做到 1:1 的地方（诚实说明，不是拿假数据糊）**
  1. **商店货架不在客户端包里**。她的 `storeConfig.goodsshelf` 是 10000..10069 这种"货架号"，
     在一万多个脚本里都查不到对应的货架内容表（只有服务端数据库有），
     `storechap.lua` 也只给 `{id,isnew,npcId}` 不给货。
     ⇒ `get_prestige_goods` 的 `list` 用了一个**确定性**规则：把 `shoplist` 的键排序后，
     用 `npc_id` 的哈希取一段（同一商人每次拿到的货一样，不会每次刷新变脸）。
     `price`/`needSw` 在她包里也确实没有（客户端只显示服务端给的值），
     本模块把它们取成 `0`（`get_prestige_goods` 返回后她只做展示，`price` 是数字就不崩）。
  2. `buy_*` 系列（冥币/美誉/游字令/声望/元宝商人）的**价格由她服务端数据库掌握**，
     客户端上送时只带 `itemId` 不带价 ⇒ 本模块**只校验物品真实存在 + 记购买次数**，
     金额不走 `IC` 扣（`buy_npc_goods` 例外：她读 `data.remove_point`，回 0 表示"本次没花钱"）。
  3. `get_history_weapon` 回的是**状态里存的土堆/剑冢**（初始为空数组 ⇒ 她面板上是空的），
     不凭空造神兵。`throw_weapon` 真把她上送的 `data.data` 存进去。
  4. `get_spend_info` 的**档位键**取自她 `ConsumeWingLayer` 的累充档位口径
     （10/30/60/100/200/500/1000/2000/5000 元），状态里可改；不接真实充值。
"""
import os
import sys
import time
import threading

NAME = 'map_shop'
TITLE = '地图·买卖/冥币/声望/密探/杂项'
ENDPOINTS = [
    # 剑冢 / 弃兵
    'get_history_weapon',
    'throw_weapon',
    # NPC 商人 / 冥币 / 美誉 / 游字令 / 声望商人
    'buy_npc_goods',
    'del_buy_npc_time',
    'buy_huashan_goods',
    'buy_mingbi_goods',
    'buy_mask_piece_2',
    'buy_trader_goods',
    'buy_prestige_goods',
    'get_prestige_goods',
    # 活动积分 / 家园礼品 / 制作组记录
    'add_currency',
    'add_land_gift',
    'add_npc_record',
    # 龙舟
    'check_can_play_boat',
    'get_equinox_times',
    'remove_equinox_point',
    # 科举
    'check_whether_exam',
    'get_exam_point',
    'upload_exam_point',
    # 梦境武学 / 七夕 / 七日应缘 / 累充档位
    'get_dream_reward_skill',
    # ★ `get_qixi_record` **让给 `social_family`**：两边都声明过（`dispatch` 按模块名
    #   排序取第一个 ⇒ `map_shop` 生效、`social_family` 那份变死代码）。
    #   它的消费端是 `models/Action/ChineseValentine/` 的 `QiXiUtil:createResultDataList`，
    #   `social_family` 那份逐字段对过这个契约（按天分页 + `info` 用 `;` 分隔的
    #   `[2]/[3]/[4]/[5]`），比本模块的简版更贴原版 ⇒ 主动撤掉，只留一处实现。
    'get_seventh_reward',
    'get_spend_info',
    # 行动点 / 声望榜 / 房间扩建 / 副本重置
    'remove_config_point',
    'update_daily_point',
    'update_user_prestige',
    'extension_room',
    'refresh_fuben_by_yuanbao',
]

STATE = 'map_shop_state.json'

RES = _fz_res()
P_SHOPLIST = os.path.join(RES, 'store', 'shoplist.lua')
P_STORECHAP = os.path.join(RES, 'others', 'storechap.lua')
P_STORECONF = os.path.join(RES, 'store', 'storeConfig.lua')
P_TOUXIAN = os.path.join(RES, 'roleTitle', 'shengwangtouxian.lua')
P_XIQI = os.path.join(RES, 'others', 'xiqi.lua')
P_DREAMSKILL = os.path.join(RES, 'dreamworld', 'dreamskill.lua')
P_SKILL = os.path.join(RES, 'skill', 'skill.lua')
P_MAPRESET = os.path.join(RES, 'newmap', 'mapReset', 'mapReset.lua')
P_EXAM = os.path.join(RES, 'exam', 'exam.lua')
P_HUASHAN_MAPROLE = os.path.join(RES, 'map', 'mapRole', 'fb05.lua')

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
# 行动点价的兜底（`get_config_times` 在 misc_systems.py 里用的也是这几个数；
# 真正扣钱在本模块的 `remove_config_point`，两边口径必须一致）
ACTION_COST = {
    'JingMaiChongZhu': 50,
    'refreshFuben': 30,
    'FishingGame': 20,
    'RiverLamp': 20,
    'LadderLantern': 20,
    'YinYangHuHuang': 100,
}
DEFAULT_ACTION_COST = 20

# 隐居地最终确认单次最多买 99 件（最多 99 个货号，每货号数量亦为 1..99）。
HUASHAN_MAX_ORDER_COUNT = 99
HUASHAN_NPCS = frozenset((
    'npc05_38', 'npc05_39',
    # ★ 2026-10-23（#20）：毒药 / 家具 / 毒药材料 / 锻造材料 / 淬炼材料 五位商人
    'npc05_41', 'npc05_42', 'npc05_43', 'npc05_44', 'npc05_45',
    # ★ 2026-10-25：铸剑谷干将（锻造材料+燃料）/ 莫邪（淬炼材料）——批量购买
    'fb18sbnpc_1', 'fb18sbnpc_2',
    # ★ 2026-10-25（第十六轮）：百宝斋多宝斋主（挂饰/面具/装备）/ 藏书楼书痴先生（书籍/武学书）
    'npc05_89', 'npc05_90',
))
HUASHAN_ITEM_SHEETS = ('Items', 'drItems', 'drequipment', 'mask', 'equipment',
                       'homeland', 'appearance', 'created', 'fondDrItems', 'fondDrequipment')
HUASHAN_PRICE_FALLBACKS = (
    ('挂饰', 30), ('戒指', 20), ('项链', 25), ('腰坠', 20), ('头帽', 30),
    ('上装', 30), ('下装', 30), ('腰带', 25), ('手部', 20), ('鞋子', 25),
    ('书匣', 40), ('书箱', 40), ('书籍', 30), ('毒术书籍', 30),
    ('锻造图谱', 30), ('书页', 10), ('笔记', 10), ('教具', 10), ('知识教具', 10),
    # 新增品类（表里没有 buyPrice 时兜底）
    ('毒药', 50), ('制药材料', 15), ('锻造材料', 20), ('淬炼材料', 20),
    ('家具', 40),
)
_HUASHAN_ORDER_LOCK = threading.RLock()
_EXAM_LOCK = threading.RLock()

# 龙舟：她客户端写死"每天最多参加 2 次"（`SpecialModule.lua:345 maxTimes = 2`）
BOAT_MAX_TIMES = 2
BOAT_COST_YUANBAO = 20          # 第 2 次起的元宝价（她服务端配置，包里没有）
BOAT_TYPE = 'sailongzhou'

# 声望商人刷新：她包里没有价，按她"每刷新一次涨一档"的语义给个递增价
PRESTIGE_REFRESH_BASE = 20

# 累充档位（她 `ConsumeWingLayer` 的累充口径；`get_spend_info` 的键就是这些）
SPEND_TIERS = ['10', '30', '60', '100', '200', '500', '1000', '2000', '5000']

# 声望商人每次摆几件货（没有货架表，用确定性规则取 shoplist 的一段）
PRESTIGE_SHELF = 8

# 七日应缘：一次给几门"梦境丢失的武学"
SEVENTH_SKILLS = 1

# 科举：乡试答对多少题算过（`ExamScoreLayer.lua:110` 用的就是 60 分）
EXAM_PASS_SCORE = 60

# 副本重置：第 1 次免费，之后按 mapReset 表累计收费
FUBEN_FREE_PER_DAY = 1

_CACHE = {}


# ===========================================================================
# 她自己的表
# ===========================================================================


def _lua(path, *keys):
    """读 `res/script/<...>`；顺着 key 一层层走，失败回空 dict（绝不抛）。"""
    ck = (path, keys)
    if ck in _CACHE:
        return _CACHE[ck]
    val = {}
    try:
        if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        work = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if work not in sys.path:
            sys.path.insert(0, work)
        import fz_luatable
        val = fz_luatable.load_lua_table(path)
        for k in keys:
            val = val.get(k) if isinstance(val, dict) else None
            if val is None:
                break
    except Exception:                          # noqa: BLE001
        val = {}
    if not isinstance(val, dict):
        val = {}
    _CACHE[ck] = val
    return val


def _IC():
    """`fz_api/items_currency.py` —— 物品与货币的唯一账本（不在本模块另存一份钱）。"""
    ck = '_IC'
    if ck not in _CACHE:
        try:
            from fz_api import items_currency as IC
        except Exception:                       # noqa: BLE001
            try:
                import importlib
                IC = importlib.import_module('items_currency')
            except Exception:                   # noqa: BLE001
                IC = None
        _CACHE[ck] = IC
    return _CACHE[ck]


def _shop():
    """`store/shoplist.lua["Sheet1"]`（2228 条，键 = 她 `getGoodsResClass` 查的 id）。"""
    ic = _IC()
    if ic is not None:
        try:
            g = ic.goods()
            if g:
                return g
        except Exception:                       # noqa: BLE001
            pass
    return _lua(P_SHOPLIST, 'Sheet1')


def _goods(gid):
    """商品键 **或** 裸 itemId → 商品记录（查不到返回 `{}`）。

    ★ 2026-10-22 老板选「甲：全放开」—— 兜底走 `_local_goods()`。
      `mapRole/<map>.lua` 的 `["saleList"]` 挂的是**裸 itemId**，官方自己就这么用
      （李麻子的 `chi106;chi107;chi108;jiezhi100` 四条全不在 `store/shoplist.lua`）。
      没这道兜底，李麻子**一件也卖不出去**（`del_buy_npc_time` 直接回「商人没有这件货」）。
      影响面：8 个调用点里 `_prestige_shelf`/`_npc_seller_list` 的键来自
      `_sorted_keys()`，必然命中 `_shop()`，**走不到兜底**；其余 6 个跟着放开。
    """
    g = _shop().get(str(gid))
    if g:
        return g
    return _local_goods(gid) or {}


# ===========================================================================
# 本地货架商品（非 shoplist）的合成记录 —— 2026-10-22 老板选「甲：全放开」
# ---------------------------------------------------------------------------
# 【为什么需要】
# `MapBagLayer` 的 NPC 货架（`mapRole/<map>.lua` 的 `["saleList"]`）挂的是**裸 itemId**，
# 不经过 shoplist —— 官方自己就这么用：李麻子的 `chi106;chi107;chi108;jiezhi100`
# 四条**全都不在** `store/shoplist.lua` 里。而下面两个结算点都先要一条 `g`：
#   · `del_buy_npc_time`（碎银，`:722-725`）—— 李麻子、小贩、老农走这条
#   · `buy_trader_goods`（游字令，`:795-798`）
# ⇒ 于是李麻子**今天一件也卖不出去**（既有 bug，不是我们引入的）。
# 隐居地两个商人要卖 836 件（饰品 346 + 装备饰品位 302 + 书匣 142 + 教具 46），
# 绝大多数没有 shoplist 键 —— 必须放开。
#
# 【判定「客户端认得」的现成工具】
# `fz_api/content_fill.py:406` 的 `_client_item_keys()` 就是这个集合（10 张
# mapItemAttr sheet ∪ `storeItem.shangchengwupin`，带缓存）。**直接复用，别重写。**
# 非筛不可的理由见 `content_fill.py:394-401` 原文：她认不出 ⇒ `Role_Item.lua:341-344`
# 静默 `return nil`，**货给了也进不了包袱**。名字/定价可顺带从
# `storeItem.shangchengwupin`（按 itemId 索引的真价表，`content_fill.py:374`）取。
#
# 【你的任务】
# 实现 `_local_goods(item)`：给定**裸 itemId**，返回一条与 shoplist 记录同形的 dict
# （至少含 `itemId`；`name` 会被 `_mark`/日志与响应文案用到），或 None。
#
# 【三个口径，选一个】
#   甲、全放开 —— `_client_item_keys()` 里有就放行。
#       好处：一个改动点同时修好李麻子/小贩及以后任何本地货架。
#       代价：所有走 `_goods()` 的路径都受影响（美誉/冥币商人等也吃这条）。
#   乙、只放白名单 NPC —— 加 `_YINSHI_NPCS` 集合，只在两个结算点短路。
#       好处：行为完全可控。代价：改两处，且李麻子仍然是坏的。
#   丙、按 type 放开 —— 只放 饰品/书籍 那几类（要多读一次 Items.lua 的 `type`）。
#       好处：面最窄。代价：判定最绕，以后加品类还要再改。
#
# 【约束】
# · 服务端跑在手机上，**不能 import `scripts/`**（那是 PC 侧工装）；
#   `content_fill` 是本包内模块，`from fz_api import content_fill` 可用。
# · **别执行 Lua** —— 复用 `content_fill` 里已有的 `_lua()` 解析器。
# · 这个函数每次 NPC 购买都会调，务必照 `_client_item_keys()` 的样子加缓存。
# · 调用点打算放在 `_goods()` 末尾（一处覆盖两个结算点）—— 若选乙，改放结算点里。
# ===========================================================================
def _strip_color(s):
    """去掉她表里的颜色码（`HIC百毒谱NOR` → `百毒谱`）。**两步走，缺一不可。**

    `mapItemAttr` 那 10 张 sheet 的 `name` 是**带码的**（真价表 `storeItem` 的反而是
    干净的），而我们这个名字只进日志与自述应答行，带码很难读。

    ★ 第 ① 步是权威闭集（与 `fz_boot_server._COLOR_TAG` 同一套）。**但它不全**：
      实测 8295 个物品名里还冒出 18 个后加的码 —— `HUB`(18 次)、`XGR`(17)、
      `XNS`(8)、`LQS`(8)、`ZHS`、`CLS`、`LZS`、`OGR`、`ALS`、`TEAL`、`NAVYBLUE`…
      （客户端 `RichTextEx.lua:59` 自己也只认 14 个色名，比这还少）。
    ★ 第 ② 步是形状兜底：她表的色码**永远写作「串首码 + …… + 串尾 NOR」**，
      所以只在**串首**剥一段大写、在**串尾**剥 `NOR`，别的位置一律不碰 ——
      这样正文里的大写词天然安全。
      反例（必须保住）：`HIY4399暑期VIP礼包NOR` → `4399暑期VIP礼包`，
      那个 `VIP` 是正文不是色码，任何「剥掉所有大写串」的做法都会把它写坏。

    注意两处**都不能用 `\\b`**：`HIY福缘丹` 里 `Y` 与 `福` 在 Python 的 Unicode
    语义下**都算词字符**，`\\b` 根本匹配不上，码就剥不掉（踩过一次）。
    同理第 ② 步用前后否定环视 `(?=[^A-Za-z]|$)` 而不是 `\\b`。
    """
    import re as _re
    t = str(s or '').strip()
    t = _re.sub(r'(HIY|NOR|HIW|HIG|HIR|HIB|HIC|CYN|YEL|PNK|HIM|GRN|ORA|PUR|RED)', '', t)
    t = _re.sub(r'^[A-Z]{2,12}(?=[^A-Za-z]|$)', '', t)
    t = _re.sub(r'NOR$', '', t)
    return t.strip()


def _local_item_name(item):
    """本地货架物品的显示名：10 张 `mapItemAttr` sheet，真价表 `storeItem` 覆盖之。

    只在 `_goods()` 的兜底路径上调用。表由 `content_fill._lua()` 解析并**按路径缓存**，
    所以首轮之后这里只是字典查找（照 `content_fill` 的「函数属性当缓存」写法）。
    """
    m = getattr(_local_item_name, '_cache', None)
    if m is None:
        m = {}
        try:
            import fz_api.content_fill as _cf
            for sheet in _cf._ITEM_SHEETS:
                for sub in ('map/mapItemAttr', 'selfCreatedSkill'):
                    p = os.path.join(_cf.RES, *sub.split('/'), sheet + '.lua')
                    if not os.path.exists(p):
                        continue
                    t = _cf._lua(p)
                    if isinstance(t, dict) and isinstance(t.get('Sheet1'), dict):
                        t = t['Sheet1']
                    if isinstance(t, dict):
                        for k, v in t.items():
                            if isinstance(v, dict) and k not in m:
                                m[k] = _s(v.get('name')) or _s(v.get('title'))
                    break                       # 同一张 sheet 只可能落在一处
            for k, v in (_cf.store_items() or {}).items():
                nm = _s(v.get('name')) if isinstance(v, dict) else ''
                if nm:
                    m[k] = nm                   # 真价表的名字更权威，覆盖 sheet 的
        except Exception:                       # noqa: BLE001
            pass
        _local_item_name._cache = m
    return _strip_color(m.get(_s(item)))


def _local_goods(item):
    """裸 itemId → 一条与真商品同形的记录；她客户端认不出则 None。

    判据只有「`content_fill._client_item_keys()` 里有没有它」—— 认不出的话
    `Role_Item.lua:341-344` 会静默 `return nil`，货给了也进不了包袱。
    """
    s = _s(item)
    if not s:
        return None
    try:
        import fz_api.content_fill as _cf
        if s not in _cf._client_item_keys():
            return None
    except Exception:                           # noqa: BLE001
        return None
    return {
        'id': s,                # 真商品这里是商品键；本地货架两者同值
        'itemId': s,
        'name': _local_item_name(s) or s,
        'itype': 1,
        'viewtype': 0,
    }


def _by_item_id():
    """`itemId` → 商品键（她买回来的东西 `role:addItemCount(itemData.id)` 用的是商品键）。"""
    ck = 'by_iid'
    if ck not in _CACHE:
        ic = _IC()
        if ic is not None:
            try:
                _CACHE[ck] = ic.by_item_id()
                return _CACHE[ck]
            except Exception:                   # noqa: BLE001
                pass
        m = {}
        for gid, g in _shop().items():
            if isinstance(g, dict) and g.get('itemId'):
                m.setdefault(str(g['itemId']), str(gid))
        _CACHE[ck] = m
    return _CACHE[ck]


def _canon(key):
    """任意物品标识 → 商品键（有商品号用商品键，否则原样）。"""
    s = _s(key)
    if not s:
        return ''
    if s in _shop():
        return s
    return _by_item_id().get(s, s)


def _sorted_keys():
    ck = 'shopkeys'
    if ck not in _CACHE:
        _CACHE[ck] = sorted(str(k) for k in _shop().keys())
    return _CACHE[ck]


def _storechap():
    return _lua(P_STORECHAP, 'Sheet1')


def _storeconf():
    return _lua(P_STORECONF, 'Sheet1')


def _is_chapman(npc_id):
    """她 `Chapman:checkIsChapman/ForNew` 用的是 storechap 的 `npcId`。"""
    n = _s(npc_id)
    if not n:
        return False
    for v in _storechap().values():
        if isinstance(v, dict) and _s(v.get('npcId')) == n:
            return True
    return n in _storeconf()


def _s(v):
    if v is None:
        return ''
    if isinstance(v, str):
        return v.strip()
    return str(v)


def _num(v, d=0):
    try:
        if v is None or v == '':
            return int(d)
        return int(float(v))
    except (TypeError, ValueError):
        return int(d)


def _bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.strip().lower() in ('1', 'true', 'yes', 'y', 't')
    return bool(v)


def _clip(v, maxlen):
    """她有些文本直接 `..` 拼进 C++ 字符串 —— 太长的中文串有崩的风险，截一刀。"""
    s = v if isinstance(v, str) else _s(v)
    return s[:maxlen] if len(s) > maxlen else s


# ===========================================================================
# 状态（`work/map_shop_state.json`）
# ===========================================================================
def _blank():
    return {
        'spent': {},            # action → 已用次数（与 misc_systems 的 get_config_times 同口径）
        'currency': {},         # shop_id(活动) → 已有积分/礼券
        'weapons': [],          # 剑冢/土堆：[{index,type,data}]
        'weapon_seq': 0,
        'thrown': {},           # weapon 序号 → 弃置方式
        'dead_goods': {},       # 冥币商人：itemId → 次数
        'mask_piece': {},       # 美誉商人：itemId → 次数
        'trader': {},           # 游字令商人：npc_id|itemId → 次数
        'npc_goods': {},        # 新式 NPC 商人：npc_id|itemId → 次数
        'npc_orders': {},       # 新式 NPC 商人：client_trans_id → 订单收据（钱包对账用）
        'npc_time': {},         # del_buy_npc_time 扣掉的购买次数
        'huashan_orders': {},    # 隐居地碎银购买：client_trans_id → 订单收据
        'prestige': {},         # npc_id → {items:[...], refresh:次数}
        'land_gift': {},        # 新春摆放礼品：giftType → 次数
        'npc_record': {},       # npcId → 今日完成次数
        'equinox': {},          # 龙舟 type → {day,n}
        'exam': {},             # '1'/'2' → 成绩 dict
        'qixi': [],             # 七夕结果（二维数组）
        'seventh': {'done': 0, 'day': ''},
        'spend_tier': {},       # 累充档位 → 0/1/2
        'fuben_reset': {'day': '', 'n': 0},
        'room_upload': [],
        'daily_point': {},
        'log': [],
    }


def _st(ctx):
    st = ctx.load_json(STATE, None)
    if not isinstance(st, dict):
        st = {}
    base = _blank()
    for k, v in base.items():
        if k not in st or st[k] is None:
            st[k] = v
    for k in ('spent', 'currency', 'thrown', 'dead_goods', 'mask_piece', 'trader',
              'npc_goods', 'npc_orders', 'npc_time', 'huashan_orders', 'prestige',
              'land_gift', 'npc_record', 'equinox', 'exam', 'spend_tier', 'daily_point'):
        if not isinstance(st.get(k), dict):
            st[k] = {}
    for k in ('weapons', 'qixi', 'room_upload'):
        if not isinstance(st.get(k), list):
            st[k] = []
    if not isinstance(st.get('seventh'), dict):
        st['seventh'] = {'done': 0, 'day': ''}
    if not isinstance(st.get('fuben_reset'), dict):
        st['fuben_reset'] = {'day': '', 'n': 0}
    if not isinstance(st.get('log'), list):
        st['log'] = []
    return st


def _save(ctx, st):
    st['log'] = (st.get('log') or [])[-100:]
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


def _today():
    return time.strftime('%Y%m%d')


def _purse_get(ctx, kind):
    ic = _IC()
    if ic is None:
        return 0
    try:
        return _num(ic.get_currency(ctx, kind))
    except Exception:                           # noqa: BLE001
        return 0


def _purse_add(ctx, kind, n):
    """真扣/真加（`None` = 不够，且一点都不改）。"""
    ic = _IC()
    if ic is None:
        return None
    try:
        return ic.add_currency(ctx, kind, int(n))
    except Exception:                           # noqa: BLE001
        return None


def _grant(ctx, key, n=1):
    """把物品真放进她的包袱（键用商品键）。"""
    ic = _IC()
    if ic is None:
        return None
    try:
        return ic.add_count(ctx, _canon(key) or key, abs(_num(n, 1)) or 1)
    except Exception:                           # noqa: BLE001
        return None


def _have(ctx, key):
    ic = _IC()
    if ic is None:
        return 10 ** 9                            # 没有物品模块就一律放行
    try:
        return _num(ic.get_count(ctx, _canon(key) or key))
    except Exception:                             # noqa: BLE001
        return 0


def _yes(v):
    return _s(v).upper() in ('Y', 'YES', '1', 'TRUE')


def _as_list(v):
    """把"应该是数组"的上行参数拉成 list。

    真客户端发的是 JSON 数组；但 `/__probe/` 那种 `?a=1&b=2` 的查询串会把它变成**字符串**
    （`upload=[[...]]` / `map_list=["fb48"]`）⇒ 这里顺手把 JSON 串解开，
    否则模块在探针里永远走"空数组"分支、验不到真路径。
    """
    if isinstance(v, (list, tuple)):
        return list(v)
    if isinstance(v, str) and v.strip().startswith('['):
        try:
            import json
            got = json.loads(v)
            if isinstance(got, list):
                return got
        except Exception:                       # noqa: BLE001
            pass
    return []


# ===========================================================================
# 她包里的派生清单
# ===========================================================================
def _shengwang_titles():
    """`roleTitle/shengwangtouxian.lua["Sheet1"]` —— 声望门槛（`shengwang` 字段）。"""
    return _lua(P_TOUXIAN, 'Sheet1')


def _xiqi_people():
    """`others/xiqi.lua["People"]`（68 个七夕人物）。"""
    return _lua(P_XIQI, 'People')


def _xiqi_final():
    """`others/xiqi.lua["final"]` —— `QiXiUtil:getResultDesc(level,textIndex)` 取的就是它。"""
    return _lua(P_XIQI, 'final')


def _dream_skills():
    """`dreamskill["武学"]` ∩ `skill["skills"]` —— **两边都有**的才算合法武学 id。"""
    ck = 'dreamsk'
    if ck not in _CACHE:
        dream = _lua(P_DREAMSKILL, '武学')
        skill = _lua(P_SKILL, 'skills')
        both = [str(k) for k in dream.keys() if k in skill]
        both.sort()
        _CACHE[ck] = both
    return _CACHE[ck]


def _map_reset():
    """`newmap/mapReset/mapReset.lua` —— 可重置副本的元宝价（顶层表，没有 sheet）。"""
    return _lua(P_MAPRESET)


def _palace_questions():
    """`exam.lua["dianshitimu"]`（8 道殿试题，键 1..8）。"""
    return _lua(P_EXAM, 'dianshitimu')


def _exam_period(timestamp=None):
    """客户端以中国时间周一零点重置科举成绩。"""
    if timestamp is None:
        timestamp = time.time()
    return (int(timestamp) + 8 * 3600 + 3 * 86400) // (7 * 86400)


def _exam_record_period(rec):
    if not isinstance(rec, dict):
        return None
    if rec.get('period') is not None:
        return _num(rec.get('period'), None)
    stamp = _num(rec.get('t'), 0)
    return _exam_period(stamp) if stamp > 0 else None


def _current_exam_record(rec):
    return rec if _exam_record_period(rec) == _exam_period() else {}


def _exam_answers():
    """`exam.lua["shengshi"]`（42 题省试，用来给省试榜一个真名次基数）。"""
    return _lua(P_EXAM, 'shengshi')


def _prestige_shelf(npc_id):
    """声望商人的货：没有货架表 ⇒ 用 npc_id 哈希在 shoplist 里取一段（同商人固定不变）。"""
    ck = ('shelf', npc_id)
    if ck in _CACHE:
        return _CACHE[ck]
    keys = _sorted_keys()
    out = []
    if keys:
        seed = 0
        for ch in _s(npc_id) or 'shengwang':
            seed = (seed * 131 + ord(ch)) & 0x7FFFFFFF
        start = seed % len(keys)
        for i in range(PRESTIGE_SHELF):
            k = keys[(start + i) % len(keys)]
            g = _goods(k)
            if not isinstance(g, dict) or not g.get('itemId'):
                continue
            out.append({
                'id': k,                      # 商品键（她 GoodsHelper 查的就是它）
                'itemId': _s(g.get('itemId')),
                'name': _clip(_s(g.get('name')), 20),
                'price': 0,                   # 她包里没有价（服务端数据库才有）⇒ 只做展示
                'needSw': 0,
                'unit': 'gongxiandian',       # `getPrestigeChapmanStoreList` 里写死贡献点
            })
    _CACHE[ck] = out
    return out


def _npc_seller_list(npc_id, ctx=None):
    """NPC 商人（`buy_npc_goods` 那一套）的货。

    ★★ 2026-10-21 修「拜访商人无法购买（元宝）」：
      这里原先**自己又造了一套货架**（另一种散列、且 `price` 硬写 0），
      而客户端真正看到的货架来自 `content_fill.get_npc_store_list`——**两套货**。
      ⇒ `buy_npc_goods` 拿 `itemId` 回来查价时查不到 ⇒ `remove_point` 恒 0
      ⇒ 客户端"本次没花钱"（甚至物品也对不上）。
      ⇒ **统一到 `content_fill` 那一份货架**（同货、同价、同币种）。
    """
    if ctx is not None:
        try:
            import fz_api.content_fill as _cf
            rows, _unit, _cfg = _cf._npc_rows(ctx, _cf._st(ctx), _s(npc_id))
            if rows:
                return rows
        except Exception as _e:                     # noqa: BLE001
            try:
                ctx.log('[地图买卖] 取市侩货架失败，退回本地：%s' % _e)
            except Exception:                       # noqa: BLE001
                pass
    ck = ('npcgoods', npc_id)
    if ck in _CACHE:
        return _CACHE[ck]
    keys = _sorted_keys()
    out = []
    if keys:
        seed = 7
        for ch in _s(npc_id) or 'npc':
            seed = (seed * 137 + ord(ch)) & 0x7FFFFFFF
        start = seed % len(keys)
        for i in range(PRESTIGE_SHELF):
            k = keys[(start + i) % len(keys)]
            g = _goods(k)
            if not isinstance(g, dict) or not g.get('itemId'):
                continue
            out.append({
                'id': k,
                'itemId': _s(g.get('itemId')),
                'name': _s(g.get('name')),
                'is_buy_time': 999,
                'is_buy': 'Y',
                'price': 0,
                'priceUnit': 'money',
                'unit': 'money',
            })
    _CACHE[ck] = out
    return out


#: 店主 → 所在地图的 mapRole 文件（隐居地 fb05 / 铸剑谷干将莫邪 fb18）
HUASHAN_SHELF_FILES = {
    'fb05': P_HUASHAN_MAPROLE,
    'fb18': os.path.join(RES, 'map', 'mapRole', 'fb18.lua'),
}


def _huashan_shelf(npc_id):
    """返回店主所在地图 mapRole 里该店的 saleList 白名单；资源缺失时拒绝购买。

    ★ 2026-10-25（干将/莫邪批量购买）：fb18sbnpc_1 干将（锻造材料+炉燃料）、
      fb18sbnpc_2 莫邪（淬炼材料）也走这套服务端结算货架。"""
    _file = None
    if npc_id.startswith('fb18sbnpc'):
        _file = HUASHAN_SHELF_FILES['fb18']
    elif npc_id in HUASHAN_NPCS:
        _file = P_HUASHAN_MAPROLE
    if not _file or not os.path.isfile(_file):
        return None
    roles = _lua(_file)
    if not roles:
        return None
    matches = [row for row in roles.values()
               if isinstance(row, dict) and _s(row.get('baseId')) == npc_id
               and row.get('canSale') in (1, True, '1')]
    if len(matches) != 1:
        return None
    raw = matches[0].get('saleList')
    if not isinstance(raw, str) or not raw.strip():
        return None
    items = set(part.strip() for part in raw.split(';') if part.strip())
    return items or None


def _huashan_item_data(item_id):
    """按客户端 Item:initOneItem 的资源顺序取一条可计价物品资料。"""
    ck = ('huashan-item', item_id)
    if ck in _CACHE:
        return _CACHE[ck]
    if not os.path.isdir(os.path.join(RES, 'map', 'mapItemAttr')):
        return None
    data = None
    for sheet in HUASHAN_ITEM_SHEETS:
        sheet_path = os.path.join(RES, 'map', 'mapItemAttr', sheet + '.lua')
        if not os.path.isfile(sheet_path):
            continue
        table = _lua(sheet_path)
        row = table.get(item_id) if isinstance(table, dict) else None
        if isinstance(row, dict):
            data = dict(row)  # 客户端循环命中后由后续 sheet 覆盖前一条
    if not data:
        _CACHE[ck] = None
        return None
    item_type = _s(data.get('type'))
    attrs = _lua(os.path.join(RES, 'map', 'mapItemAttr', 'TypeAndAttr.lua'))
    type_row = attrs.get(item_type) if isinstance(attrs, dict) and item_type else None
    if isinstance(type_row, dict):
        for key, value in type_row.items():
            if data.get(key) is None or data.get(key) is False or data.get(key) == '':
                data[key] = value
    _CACHE[ck] = data
    return data


def _huashan_item_price(item_id):
    """复刻隐居地客户端平价规则，价格只由 server side 资源推导。"""
    data = _huashan_item_data(item_id)
    if not isinstance(data, dict):
        return None
    buy_price = _num(data.get('buyPrice'))
    if buy_price > 0:
        return max(1, min(int(buy_price * 0.1), 50))
    item_type = _s(data.get('type'))
    item_name = _s(data.get('name'))
    for type_name, price in HUASHAN_PRICE_FALLBACKS:
        if item_type == type_name:
            return price
    for type_name, price in HUASHAN_PRICE_FALLBACKS:
        if type_name in item_type:
            return price
    if '书匣' in item_name:
        return 40
    if '书箱' in item_name:
        return 40
    return 20


def _strict_order_count(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 99 else None
    if isinstance(value, str) and value.isdigit():
        number = int(value)
        return number if 1 <= number <= 99 else None
    return None


def _huashan_item_count(ic, ctx, item_id):
    aliases = set(ic.aliases(item_id))
    bag = ic.bag_items(ctx)
    server = ic.server_items(ctx)
    bag_keys = [key for key in bag if key in aliases]
    server_keys = [key for key in server if key in aliases]
    if bag_keys and server_keys:
        raise ValueError('物品 %s 同时存在于背包与服务端物品表，无法安全补偿' % item_id)
    if len(bag_keys) > 1 or len(server_keys) > 1:
        raise ValueError('物品 %s 存在重复别名记录，无法安全补偿' % item_id)
    return ic.get_count(ctx, item_id)


def _rollback_huashan(ctx, ic, wallet_module, granted, total_price, before_money,
                      wallet_debited):
    """通过账本 API 逐项补偿本单变更，不用旧文件快照覆盖其他并发账本变化。"""
    errors = []
    for item_id, count, before_count in reversed(granted):
        try:
            now_count = ic.get_count(ctx, item_id)
            delta = min(count, max(0, now_count - before_count))
            if delta and ic.add_count(ctx, item_id, -delta) is None:
                raise RuntimeError('库存回退 add_count 失败')
            if ic.get_count(ctx, item_id) != before_count:
                raise RuntimeError('库存回退后数量不符')
        except Exception as exc:  # noqa: BLE001
            errors.append('%s: %s' % (item_id, exc))
    if wallet_debited:
        try:
            refunded = ic.add_currency(ctx, 'money', total_price)
            if refunded is None:
                raise RuntimeError('碎银退款未确认')
        except Exception as exc:  # noqa: BLE001
            errors.append('wallet money: %s' % exc)
    if errors:
        try:
            ctx.log('[隐居地购买] 补偿失败：%s' % '; '.join(errors))
        except Exception:  # noqa: BLE001
            pass
        return False
    return True


def _buy_huashan_goods(ctx, st):
    import json
    import fz_api.items_currency as _ic
    import fz_api.store as _store
    import fz_api.wallet as _wallet

    body = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
    npc_id = _s(body.get('npc_id'))
    trans_id = _s(body.get('client_trans_id'))
    if npc_id not in HUASHAN_NPCS:
        return ctx.fail('隐居地店主无效', '★ 隐居地购买拒绝：非法 npc_id=%s' % npc_id)
    if not trans_id or len(trans_id) > 128:
        return ctx.fail('交易编号无效', '★ 隐居地购买拒绝：client_trans_id 缺失或过长')
    raw_items = body.get('items')
    if isinstance(raw_items, str):
        try:
            raw_items = json.loads(raw_items)
        except (TypeError, ValueError):
            raw_items = None
    if not isinstance(raw_items, list) or not raw_items:
        return ctx.fail('购买清单为空或格式无效', '★ 隐居地购买拒绝：items 不是非空数组')

    # 合并重复 itemId 后做一次完整预验证，避免重复货号绕过单笔总数上限。
    counts = {}
    total_count = 0
    for row in raw_items:
        if not isinstance(row, dict):
            return ctx.fail('购买清单格式无效', '★ 隐居地购买拒绝：存在非对象货号')
        item_id = row.get('itemId')
        if not isinstance(item_id, str) or not item_id.strip() or len(item_id.strip()) > 128:
            return ctx.fail('物品编号无效', '★ 隐居地购买拒绝：itemId 无效')
        item_id = item_id.strip()
        count = _strict_order_count(row.get('count'))
        if count is None:
            return ctx.fail('购买数量须为 1 至 99 的整数',
                            '★ 隐居地购买拒绝：%s 数量无效' % item_id)
        counts[item_id] = counts.get(item_id, 0) + count
        total_count += count
        if counts[item_id] > 99 or total_count > HUASHAN_MAX_ORDER_COUNT:
            return ctx.fail('单笔购买总数量不能超过 99 件',
                            '★ 隐居地购买拒绝：总数量超限')
    if len(counts) > HUASHAN_MAX_ORDER_COUNT:
        return ctx.fail('购买清单货号过多', '★ 隐居地购买拒绝：货号数超限')

    shelf = _huashan_shelf(npc_id)
    if not shelf:
        return ctx.fail('隐居地店主货架尚未就绪',
                        '★ 隐居地购买拒绝：fb05.lua 缺少 %s saleList' % npc_id)
    checked = []
    total_price = 0
    for item_id in sorted(counts):
        if item_id not in shelf:
            return ctx.fail('该物品不在此店货架上',
                            '★ 隐居地购买拒绝：%s 不在 %s saleList' % (item_id, npc_id))
        price = _huashan_item_price(item_id)
        if price is None:
            return ctx.fail('物品资源无效，无法计价',
                            '★ 隐居地购买拒绝：%s 缺少客户端物品资源' % item_id)
        count = counts[item_id]
        line_total = price * count
        total_price += line_total
        checked.append({'itemId': item_id, 'count': count, 'price': price,
                        'total': line_total})
    if total_price <= 0:
        return ctx.fail('订单金额无效', '★ 隐居地购买拒绝：金额非正数')

    fingerprint = json.dumps({'npc_id': npc_id, 'items': checked},
                             ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    with _HUASHAN_ORDER_LOCK:
        st = _st(ctx)  # reload after lock acquisition so concurrent retries observe the latest receipt
        orders = st.setdefault('huashan_orders', {})
        previous = orders.get(trans_id)
        if isinstance(previous, dict):
            if previous.get('fingerprint') != fingerprint:
                return ctx.fail('交易编号已用于其他清单',
                                '★ 隐居地购买拒绝：trans_id payload mismatch')
            if previous.get('status') == 'completed':
                return ctx.ok(dict(previous.get('receipt') or {}),
                              '★ 隐居地订单重复确认 %s' % trans_id)
            if previous.get('status') == 'pending':
                # 进程若在两个账本更新之间退出，不能盲目恢复旧快照或再次购买；保留现场并拒绝重放。
                return ctx.fail('该交易仍在处理中，请联系管理员核对账本',
                                '★ 隐居地购买拒绝：订单 %s 留有 pending 标记' % trans_id, errcode=409)

        try:
            before_money = _wallet.get(ctx, 'money')
        except Exception as exc:  # noqa: BLE001
            return ctx.fail('读取钱包失败', '★ 隐居地购买拒绝：读取钱包失败：%s' % exc)
        if before_money < total_price:
            return ctx.fail('碎银不足，需要%d，当前%d' % (total_price, before_money),
                            '★ 隐居地购买拒绝：余额 %d < %d' % (before_money, total_price))

        pending = {'status': 'pending', 'fingerprint': fingerprint,
                   'npc_id': npc_id, 'total_price': total_price,
                   'before_money': before_money, 'created': int(time.time())}
        orders[trans_id] = pending
        _save(ctx, st)
        persisted = ctx.load_json(STATE, {})
        saved_order = (persisted.get('huashan_orders') or {}).get(trans_id)
        if not isinstance(saved_order, dict) or saved_order.get('status') != 'pending':
            return ctx.fail('订单暂存失败，请重试', '★ 隐居地购买拒绝：pending 订单未落盘')

        wallet_debited = False
        granted_items = []
        commit_attempted = False
        try:
            try:
                money = _wallet.add(ctx, 'money', -total_price,
                                    ref=_wallet.huashan_ref(trans_id))
            except Exception:
                # 写盘异常可能发生在提交之后，不能猜测是否扣款或声称已恢复。
                wallet_debited = None
                raise
            if money is not None:
                wallet_debited = True
            if money is None or _wallet.get(ctx, 'money') != before_money - total_price:
                raise RuntimeError('钱包扣款未确认')
            for row in checked:
                before_count = _ic.get_count(ctx, row['itemId'])
                # 成功的 add_count 是单件发货，但可能有部分持久化后返回异常；记录数量差用于补偿。
                granted_items.append((row['itemId'], row['count'], before_count))
                result = _grant(ctx, row['itemId'], row['count'])
                if result is None or _ic.get_count(ctx, row['itemId']) != before_count + row['count']:
                    raise RuntimeError('发放物品失败：%s' % row['itemId'])
            receipt = {'npc_id': npc_id, 'client_trans_id': trans_id,
                       'items': checked, 'total_price': total_price,
                       'money': before_money - total_price}
            orders[trans_id] = {'status': 'completed', 'fingerprint': fingerprint,
                                'receipt': receipt, 'completed': int(time.time())}
            _mark(st, 'buy_huashan_goods', '%s %s ×%d ￥%d'
                  % (npc_id, len(checked), total_count, total_price))
            commit_attempted = True
            _save(ctx, st)
            committed = ctx.load_json(STATE, {})
            committed_order = (committed.get('huashan_orders') or {}).get(trans_id)
            if not isinstance(committed_order, dict) or committed_order.get('status') != 'completed':
                raise RuntimeError('订单收据未持久化')
            ctx.log('[隐居地购买] %s 交易 %s：%d 件，扣碎银 %d，余 %d'
                    % (npc_id, trans_id, total_count, total_price, receipt['money']))
            return ctx.ok(receipt, '★ 隐居地购买完成（%d 件，扣碎银 %d）'
                          % (total_count, total_price))
        except Exception as exc:  # noqa: BLE001
            if commit_attempted:
                try:
                    saved = (ctx.load_json(STATE, {}).get('huashan_orders') or {}).get(trans_id)
                except Exception:  # noqa: BLE001
                    saved = None
                if isinstance(saved, dict) and saved.get('fingerprint') == fingerprint:
                    if saved.get('status') == 'completed':
                        return ctx.ok(dict(saved.get('receipt') or {}),
                                      '★ 隐居地订单已完成 %s' % trans_id)
                    if saved.get('status') != 'pending':
                        saved = None
                else:
                    saved = None
                if saved is None:
                    return ctx.fail('订单状态未确认，请联系管理员核对账本',
                                    '★ 隐居地购买：收据状态不明：%s' % exc, errcode=409)
            rolled_back = _rollback_huashan(ctx, _ic, _wallet, granted_items,
                                            total_price, before_money, wallet_debited)
            if wallet_debited is None:
                rolled_back = False
            if rolled_back:
                orders.pop(trans_id, None)
                _mark(st, 'buy_huashan_goods_fail', '%s %s rollback' % (npc_id, trans_id))
                _save(ctx, st)
                try:
                    ctx.log('[隐居地购买] %s 交易 %s 失败并已回滚：%s'
                            % (npc_id, trans_id, exc))
                except Exception:  # noqa: BLE001
                    pass
                return ctx.fail('购买失败，钱包和物品已恢复',
                                '★ 隐居地购买失败并回滚：%s' % exc)
            return ctx.fail('购买失败且自动回滚未完成，请联系管理员',
                            '★ 隐居地购买回滚失败：%s' % exc, errcode=409)


# ===========================================================================
# 处理
# ===========================================================================
def handle(ctx):
    if ctx.endpoint in ('upload_exam_point', 'check_whether_exam', 'get_exam_point'):
        with _EXAM_LOCK:
            return _handle(ctx)
    return _handle(ctx)


def _handle(ctx):
    ep = ctx.endpoint
    st = _st(ctx)

    # ------------------------------------------------------------------ 剑冢 / 弃兵
    if ep == 'get_history_weapon':
        # ★ 她 `for i,v in pairs(data)` 直接读数组自身（不是 data.list）
        arr = []
        for it in st.get('weapons') or []:
            if not isinstance(it, dict):
                continue
            arr.append({
                'index': _num(it.get('index'), 1),
                'type': _num(it.get('type')),          # 0 土堆 / 1 剑冢
                'data': {'data': it.get('data') or {}},
            })
        return ctx.ok(arr, '★ 剑冢土堆（%d 座）' % len(arr))

    if ep == 'throw_weapon':
        wtype = _num(ctx.args[0] if ctx.args else 1, 1)      # 1 埋 2 弃 3 销毁
        index = _num(ctx.args[1] if len(ctx.args) > 1 else 1, 1)
        body = ctx.body_obj or {}
        payload = body.get('data') or ctx.param('data') or {}
        st['weapon_seq'] = _num(st.get('weapon_seq')) + 1
        st.setdefault('weapons', []).append({
            'index': index,
            'type': 0 if wtype == 1 else 1,               # 埋 → 土堆(0)，弃/销毁 → 剑冢(1)
            'data': {'data': payload},
        })
        st.setdefault('thrown', {})[str(st['weapon_seq'])] = wtype
        _mark(st, 'throw_weapon', 'type=%s index=%s' % (wtype, index))
        _save(ctx, st)
        ctx.log('[地图买卖] 弃兵 type=%s index=%s' % (wtype, index))
        return ctx.ok({'msg': ''}, '★ 弃兵/埋剑（第 %d 座）' % st['weapon_seq'])

    # ------------------------------------------------------------------ NPC 商人（新式）
    if ep == 'buy_npc_goods':
        item = _s(ctx.param('itemId'))
        npc = _s(ctx.param('npc_id'))
        coupons = _s(ctx.param('couponsId'))
        trans_id = _s(ctx.param('client_trans_id'))
        key = _canon(item)
        g = _goods(key)
        if not isinstance(g, dict) or not g.get('itemId'):
            return ctx.fail('商人没有这件货', '★ NPC 商人：shoplist 里没有 itemId=%s' % item)
        # ★★ 2026-11-15（NPC 商人结算幂等 + 对账收据）：
        #   `NpcMapBagLayer:BuyAllItem` 带 `client_trans_id`（TransCheck 订单号）。
        #   同一单重试必须原样回放、**不能重复扣款/发货**；订单账本还要能被
        #   `reconcile_wallet_from_role` 认出来（见 `wallet.npc_ref`）。
        orders = st.setdefault('npc_orders', {})
        if not isinstance(orders, dict):
            orders = st['npc_orders'] = {}
        if trans_id:
            prev = orders.get(trans_id)
            if isinstance(prev, dict):
                if prev.get('status') == 'pending':
                    return ctx.fail('该交易仍在处理中，请稍后再试',
                                    '★ NPC 商人：订单 %s 仍是 pending' % trans_id,
                                    errcode=409)
                if prev.get('status') == 'completed':
                    receipt = prev.get('receipt') or {}
                    if not isinstance(receipt, dict):
                        receipt = {}
                    ctx.log('[地图买卖] NPC 商人订单 %s 回执回放' % trans_id)
                    wallet_now = dict(receipt.get('wallet') or {})
                    unit_prev = _s(receipt.get('unit'))
                    if unit_prev:
                        try:
                            from fz_api import items_currency as _icre
                            wallet_now[unit_prev] = _icre.get_currency(ctx, unit_prev)
                        except Exception:           # noqa: BLE001
                            pass
                    return ctx.ok({'remove_point': _num(receipt.get('price')),
                                   'itemId': _s(receipt.get('item_id')) or _s(g.get('itemId')),
                                   'wallet': wallet_now},
                                  '★ NPC 商人购买回执回放（%s）' % trans_id)
        # ★★ 2026-12-09（官方货架）：先按官方货架的库存/周期限购校验，再报价。
        #   不校验的话，限购 15 件的货能无限买；卖光后还会退回 shoplist 自算价。
        try:
            import fz_api.content_fill as _cfq
            _ok, _why = _cfq.npc_purchase_check(ctx, npc, item)
            if not _ok:
                return ctx.fail(_why, '★ NPC 商人：官方货架校验未过（%s）' % _why)
        except Exception as _qce:               # noqa: BLE001
            ctx.log('[地图买卖] 官方货架校验失败（按旧逻辑继续）：%s' % _qce)
        # 她读 `data.remove_point`（数字）拼进弹出文本并做减法 ⇒ 必须给数字
        cost = 0
        unit = 'money'
        # 官方 `purchasequantity`：一次购买给多少件（不是价格）
        qty = 1
        for row in _npc_seller_list(npc, ctx):
            if _s(row.get('itemId')) == _s(g.get('itemId')):
                cost = _num(row.get('price'))
                unit = _s(row.get('unit')) or 'money'
                qty = max(1, _num(row.get('num') or row.get('count'), 1))
                break
        # ★★ 2026-10-24（商人身份配货）：**服务端真扣费**。
        #   以前这里只回 `remove_point` 让客户端扣**面板显示数**，钱包（唯一账本）
        #   一分不动 ⇒ 重开面板余额就回满，银票/武学心得永远没有真实消耗。
        # ★★ 2026-11-15：只对**钱包注册过的币种**真扣；`gold` 这类不在
        #   `store.CURRENCIES` 的币种是角色档属性（客户端本地记账），服务端
        #   扣不了也不该把购买整单拒掉（那会让"用黄金买"永远失败）。
        import fz_api.store as _ST
        wallet_after = {}
        if cost > 0:
            from fz_api import items_currency as _icss
            if unit in _ST.CURRENCIES:
                import fz_api.wallet as _W
                ref = _W.npc_ref(trans_id) if trans_id else 'npc:noref'
                if trans_id:
                    # 先落 pending：进程若在"已扣款、收据未写"之间退出，重试会被拒而不是二次扣。
                    orders[trans_id] = {'status': 'pending', 'receipt': {},
                                        'time': int(time.time())}
                    _save(ctx, st)
                if _icss.add_currency(ctx, unit, -cost, ref=ref) is None:
                    if trans_id:
                        orders.pop(trans_id, None)
                        _save(ctx, st)
                    try:
                        from fz_api import shop_store as _ssn
                        _un = _ssn._cname(unit)
                    except Exception:                       # noqa: BLE001
                        _un = unit
                    return ctx.fail('您的%s不足' % _un,
                                    '★ NPC 商人：%s 不够（买《%s》需 %d）'
                                    % (_un, _s(g.get('name')), cost))
                wallet_after = {unit: _icss.get_currency(ctx, unit)}
            else:
                ctx.log('[地图买卖] NPC 商人《%s》用 %s 计价：该币种不在钱包注册表，'
                        '按客户端本地账处理（不扣服务端）' % (_s(g.get('name')), unit))
        mark = '%s|%s' % (npc, g.get('itemId'))
        st.setdefault('npc_goods', {})[mark] = _num(st['npc_goods'].get(mark)) + 1
        # 官方货架里有**卖货币**的货（如 10000 碎银 / 武学心得）；货币进钱包，不进背包
        _iid = _s(g.get('itemId'))
        _itype = _num(g.get('itype'), 0)
        import fz_api.store as _STC
        if _iid in _STC.CURRENCIES or _itype in (3, 10):
            from fz_api import items_currency as _icg
            try:
                import fz_api.wallet as _Wg
                _ref = _Wg.npc_ref(trans_id) if trans_id else 'npc:noref'
            except Exception:                   # noqa: BLE001
                _ref = 'npc:noref'
            _icg.add_currency(ctx, _iid, qty, ref=_ref)
        else:
            _grant(ctx, key, qty)
        try:
            import fz_api.content_fill as _cfq2
            _cfq2.record_npc_purchase(ctx, npc, item)
        except Exception as _rce:               # noqa: BLE001
            ctx.log('[地图买卖] 官方货架购买次数记账失败：%s' % _rce)
        if coupons:
            st.setdefault('npc_time', {})['coupon:' + coupons] = _num(
                st['npc_time'].get('coupon:' + coupons)) + 1
        if trans_id:
            orders[trans_id] = {
                'status': 'completed',
                'receipt': {'client_trans_id': trans_id, 'npc_id': npc,
                            'item_id': _s(g.get('itemId')), 'price': cost,
                            'unit': unit, 'wallet': wallet_after},
                'time': int(time.time())}
        _mark(st, 'buy_npc_goods', '%s ← %s(%s) cost=%s %s'
              % (npc, g.get('name'), key, cost, unit))
        _save(ctx, st)
        ctx.log('[地图买卖] NPC 商人 %s 买 %s（%s）' % (npc, g.get('name'), key))
        return ctx.ok({'remove_point': cost, 'itemId': _s(g.get('itemId')),
                       'wallet': wallet_after},
                      '★ NPC 商人购买《%s》' % _s(g.get('name')))

    if ep == 'buy_huashan_goods':
        return _buy_huashan_goods(ctx, st)

    if ep == 'del_buy_npc_time':
        # 她 `addChapmanItemCount(npcId,itemId)`：碎银购买走的就是这个（价格她本地算）
        item = _s(ctx.param('itemId'))
        npc = _s(ctx.param('npc_id'))
        # ★★ 2026-10-21（田圃开不了张的**真根因**）：
        #   她 `MapBagLayer.lua:638` 判 `priceUnit == "money" and is_buy_time ~= nil`
        #   ⇒ 碎银购买**不走** `buy_trader_goods`，而是 `addChapmanItemCount`
        #   （:1865）→ 就是本接口。而本接口原来只认 `shoplist`，
        #   老农卖的种子 `zhongzhi001..027` / 绿肥 `lvfei001` **只在家园物品表里**
        #   （`map/mapItemAttr/homeland.lua`，不在 shoplist）⇒ 一律回
        #   「商人没有这件货」⇒ 她 `errcode~=0` 就不把种子放进背包 ⇒ 田圃永远开不了张。
        #   ⇒ 老农短路：只发货，**不扣钱**（碎银她本地已经扣了，见 `MapBagLayer.lua:1879`）。
        try:
            from fz_api import shop_store as _ss
            if npc in _ss.FARMER_NPCS or npc.startswith('laonong'):
                _it = _ss.farmer_item(item)
                # ★ 2026-10-23（#1）：只要家园物品表里有这件货就发货 —— 货架档位
                #   （忠诚等级切档）只影响"客户端展示哪些"，不该把已展示的购买拒掉。
                if _it:
                    _grant(ctx, item, 1)
                    _mark(st, 'del_buy_npc_time', '老农 %s %s' % (npc, item))
                    _save(ctx, st)
                    return ctx.ok({'left': 0, 'itemId': _it['itemId']},
                                  '★ 老农碎银购买《%s》' % _it['name'])
                return ctx.fail('老农这里没有这件货。',
                                '★ 老农：%s 不在家园物品表里' % (item,))
        except Exception:                   # noqa: BLE001
            pass
        key = _canon(item)
        g = _goods(key)
        if not isinstance(g, dict) or not g.get('itemId'):
            return ctx.fail('商人没有这件货', '★ 扣购买次数：shoplist 里没有 itemId=%s' % item)
        mark = '%s|%s' % (npc, g.get('itemId'))
        st.setdefault('npc_time', {})[mark] = _num(st['npc_time'].get(mark)) + 1
        _grant(ctx, key, 1)
        _mark(st, 'del_buy_npc_time', '%s %s' % (npc, key))
        _save(ctx, st)
        return ctx.ok({'left': 0, 'itemId': _s(g.get('itemId'))},
                      '★ 商人碎银购买《%s》' % _s(g.get('name')))

    # ------------------------------------------------------------------ 冥币商人
    if ep == 'buy_mingbi_goods':
        item = _s(ctx.param('id') or ctx.param('itemId'))
        key = _canon(item)
        g = _goods(key)
        if not isinstance(g, dict) or not g.get('itemId'):
            return ctx.fail('冥币商人的货架上没有这件东西',
                            '★ 冥币商人：shoplist 里没有 id=%s' % item)
        ic = _IC()
        have = _num(ic.get_currency(ctx, 'mingbi')) if ic is not None else 0
        # ★ 2026-11-25（接口审计 MAP-08）：价格不再固定 1；按商店列表同一
        #   口径 `shop_store.price_of(key,'black')` 结算。
        need = 0
        try:
            import fz_api.shop_store as _ss
            need = int(_ss.price_of(key, 'black') or 0)
        except Exception:                          # noqa: BLE001
            need = 0
        if need <= 0:
            need = max(1, _num(g.get('buyPrice')) * 2)
        if have < need:
            return ctx.fail('冥币不足', '★ 冥币商人：冥币 %d < %d' % (have, need))
        if ic is not None:
            try:
                left = ic.add_currency(ctx, 'mingbi', -need)
                if left is None:
                    return ctx.fail('冥币不足', '★ 冥币商人：冥币不够')
            except Exception:                     # noqa: BLE001
                pass
        _grant(ctx, key, 1)
        st.setdefault('dead_goods', {})[_s(g.get('itemId'))] = _num(
            st['dead_goods'].get(_s(g.get('itemId')))) + 1
        _mark(st, 'buy_mingbi_goods', '%s -%d 冥币' % (key, need))
        _save(ctx, st)
        ctx.log('[地图买卖] 冥币购买《%s》' % _s(g.get('name')))
        return ctx.ok({'left_mingbi': _purse_get(ctx, 'mingbi')},
                      '★ 冥币购买《%s》' % _s(g.get('name')))

    # ------------------------------------------------------------------ 美誉商人（面具碎片）
    if ep == 'buy_mask_piece_2':
        item = _s(ctx.param('id') or ctx.param('itemId'))
        key = _canon(item)
        g = _goods(key)
        if not isinstance(g, dict) or not g.get('itemId'):
            return ctx.fail('美誉商人的货架上没有这件东西',
                            '★ 美誉商人：shoplist 里没有 id=%s' % item)
        ic = _IC()
        have = _num(ic.get_currency(ctx, 'meiyu')) if ic is not None else 0
        need = 1
        if have < need:
            return ctx.fail('江湖美誉不足', '★ 美誉商人：美誉 %d < %d' % (have, need))
        if ic is not None:
            try:
                if ic.add_currency(ctx, 'meiyu', -need) is None:
                    return ctx.fail('江湖美誉不足', '★ 美誉商人：美誉不够')
            except Exception:                     # noqa: BLE001
                pass
        _grant(ctx, key, 1)
        st.setdefault('mask_piece', {})[_s(g.get('itemId'))] = _num(
            st['mask_piece'].get(_s(g.get('itemId')))) + 1
        _mark(st, 'buy_mask_piece_2', '%s -%d 美誉' % (key, need))
        _save(ctx, st)
        return ctx.ok({'meiyu': _purse_get(ctx, 'meiyu')},
                      '★ 美誉购买《%s》' % _s(g.get('name')))

    # ------------------------------------------------------------------ 商人购买
    if ep == 'buy_trader_goods':
        item = _s(ctx.param('itemId') or ctx.param('id'))
        npc = _s(ctx.param('npc_id'))
        # `voucher_num` 是客户端算出的**折扣券张数**，不是价格（MapBagLayer:1908-1980）。
        voucher = abs(_num(ctx.param('voucher_num'), 0))
        key = _canon(item)
        g = _goods(key)
        if not isinstance(g, dict) or not g.get('itemId'):
            return ctx.fail('杂货商没有这件货', '★ 商人购买：shoplist 里没有 itemId=%s' % item)
        # ★ 2026-11-25（接口审计 MAP-01）：按服务端自己的商人货架取价/币种。
        #   以前把 voucher_num 当游字令扣款：无券时什么都不扣（免费），有券
        #   反而误扣游字令。货架由 shop_store._trader_rows 提供（与列表同源）。
        row = None
        try:
            import fz_api.shop_store as _ss
            _sst = _ss._load(ctx)
            _rows = _ss._trader_rows(ctx, _sst, npc)
            row = next((r for r in _rows
                        if _s(r.get('itemId')) == _s(g.get('itemId'))
                        or _s(r.get('id')) == _s(key)), None)
            if _rows and row is None:
                return ctx.fail('这件货不在该商人货架上',
                                '★ 商人购买：%s 不在 %s 当日货架' % (key, npc))
        except Exception as _e:                   # noqa: BLE001
            ctx.log('商人购买读货架失败（回退商品表价）：%s' % _e)
        unit = _s((row or {}).get('priceUnit')) or _s(g.get('priceUnit')) or 'yuanbao'
        price = _num((row or {}).get('price'))
        if price <= 0:
            price = _num(g.get('buyPrice')) or 1
        ic = _IC()
        if ic is None:
            return ctx.fail('商店结算不可用', '★ 商人购买：items_currency 未加载')
        have = _num(ic.get_currency(ctx, unit))
        if have < price:
            return ctx.fail('您的%s不足' % _cname(unit),
                            '★ 商人购买：需要 %d %s，当前 %d'
                            % (price, unit, have))
        if ic.add_currency(ctx, unit, -price) is None:
            return ctx.fail('您的%s不足' % _cname(unit),
                            '★ 商人购买：扣 %s 失败' % unit)
        _grant(ctx, key, 1)
        mark = '%s|%s' % (npc, g.get('itemId'))
        st.setdefault('trader', {})[mark] = _num(st['trader'].get(mark)) + 1
        _mark(st, 'buy_trader_goods', '%s ← %s 价 %d %s（券 %d）'
              % (npc, key, price, unit, voucher))
        _save(ctx, st)
        return ctx.ok({'itemId': g.get('itemId'), 'price': price,
                       'priceUnit': unit, 'voucher_num': voucher,
                       'npc_id': npc},
                      '★ 商人购买《%s》（-%d %s）'
                      % (_s(g.get('name')), price, _cname(unit)))

    # ------------------------------------------------------------------ 声望商人
    if ep == 'get_prestige_goods':
        npc = _s(ctx.param('npc_id'))
        is_refresh = _yes(ctx.param('is_refresh'))
        slot = st.setdefault('prestige', {}).get(npc)
        if not isinstance(slot, dict) or not slot.get('items') or is_refresh:
            items = _prestige_shelf(npc)
            slot = {'items': items, 'refresh': _num((slot or {}).get('refresh'))}
            if is_refresh:
                cost = PRESTIGE_REFRESH_BASE * (slot['refresh'] + 1)
                if _purse_get(ctx, 'yuanbao') < cost:
                    return ctx.fail('元宝不足', '★ 声望商人刷新：元宝 %d < %d'
                                    % (_purse_get(ctx, 'yuanbao'), cost))
                left = _purse_add(ctx, 'yuanbao', -cost)
                if left is None:
                    return ctx.fail('元宝不足', '★ 声望商人刷新：元宝不够')
                slot['refresh'] += 1
                _mark(st, 'prestige_refresh', '%s -%d 元宝' % (npc, cost))
            st['prestige'][npc] = slot
            _save(ctx, st)
        items = slot.get('items') or []
        next_yuanbao = PRESTIGE_REFRESH_BASE * (_num(slot.get('refresh')) + 1)
        # 声望：从她头衔表里按当前档位取一个真门槛（给面板显示"当前师门声望"）
        titles = _shengwang_titles()
        shengwang = 0
        for v in titles.values():
            if isinstance(v, dict):
                shengwang = max(shengwang, _num(v.get('shengwang')))
        data = {
            'list': items,                          # 数组，元素 {itemId,price,needSw,unit,...}
            'shengwang': shengwang,                 # 数字（她 setCurrPrestigeInfo 直接用）
            'title': '广结善缘',                     # 任意真值 ⇒ 走 7.5 折分支（她 `title or false`）
            'remove': PRESTIGE_REFRESH_BASE * _num(slot.get('refresh')),
            'next_yuanbao': next_yuanbao,
            'point': _purse_get(ctx, 'gongxiandian'),
            'unit': 'gongxiandian',
        }
        return ctx.ok(data, '★ 声望商人货架（%d 件，刷新 %d 次）' % (len(items), _num(slot.get('refresh'))))

    if ep == 'buy_prestige_goods':
        item = _s(ctx.param('itemId') or ctx.param('id'))
        npc = _s(ctx.param('npc_id'))
        key = _canon(item)
        g = _goods(key)
        if not isinstance(g, dict) or not g.get('itemId'):
            return ctx.fail('声望商人没有这件货',
                            '★ 声望购买：shoplist 里没有 itemId=%s' % item)
        slot = st.setdefault('prestige', {}).get(npc) or {}
        row = None
        for it in (slot.get('items') or []):
            if _s(it.get('itemId')) == _s(g.get('itemId')):
                row = it
                break
        if row is None and (slot.get('items')):
            return ctx.fail('声望商人今天没有摆这件货',
                            '★ 声望购买：%s 不在 %s 的货架上' % (g.get('itemId'), npc))
        need = _num((row or {}).get('price'))
        ic = _IC()
        have = _num(ic.get_currency(ctx, 'gongxiandian')) if ic is not None else 0
        if need > 0 and have < need:
            return ctx.fail('师门贡献点不足', '★ 声望购买：贡献点 %d < %d' % (have, need))
        if ic is not None and need > 0:
            try:
                if ic.add_currency(ctx, 'gongxiandian', -need) is None:
                    return ctx.fail('师门贡献点不足', '★ 声望购买：贡献点不够')
            except Exception:                     # noqa: BLE001
                pass
        _grant(ctx, key, 1)
        _mark(st, 'buy_prestige_goods', '%s ← %s' % (npc, key))
        _save(ctx, st)
        return ctx.ok({'point': _purse_get(ctx, 'gongxiandian')},
                      '★ 声望购买《%s》' % _s(g.get('name')))

    # ------------------------------------------------------------------ 活动积分 / 礼券
    if ep == 'add_currency':
        number = _num(ctx.param('number'), 0)
        shop_id = _s(ctx.param('shop_id')) or 'zhounianqin_jf'
        # ★ 2026-11-25（接口审计 MAP-07）：礼券/活动积分统一进钱包；
        #   以前写 `map_shop_state.currency`，`get_shop_info` 读另一本
        #   `action_festival_state.calendar.point`，两边永远对不上。
        try:
            import fz_api.store as _ST
            import fz_api.items_currency as _ic
            if shop_id in _ST.CURRENCIES:
                left = _ic.add_currency(ctx, shop_id, number)
                if left is None:
                    return ctx.fail('积分入账失败', '★ 活动积分 %s 写入钱包失败' % shop_id)
                total = int(left)
            else:
                ck = st.setdefault('currency', {})
                total = _num(ck.get(shop_id)) + number
                ck[shop_id] = total
        except Exception as _e:                  # noqa: BLE001
            ctx.log('活动积分写钱包失败（回退私有账）：%s' % _e)
            ck = st.setdefault('currency', {})
            total = _num(ck.get(shop_id)) + number
            ck[shop_id] = total
        _mark(st, 'add_currency', '%s %+d → %d' % (shop_id, number, total))
        _save(ctx, st)
        ctx.log('[地图买卖] 活动积分 %s %+d → %d' % (shop_id, number, total))
        # 她读 data.number（>0 才弹提示）与 data.total_points（`..` 拼串）
        return ctx.ok({'number': number, 'total_points': total, 'shop_id': shop_id},
                      '★ 活动积分 %s %+d（现有 %d）' % (shop_id, number, total))

    if ep == 'add_land_gift':
        gift = _num(ctx.param('gifTypt') or ctx.param('gift_type') or ctx.param('giftType'), 0)
        obj = _s(ctx.param('objId'))
        cost = {1: 280000, 2: 50}.get(gift)
        unit = {1: 'money', 2: 'yuanbao'}.get(gift)
        if cost and unit:
            left = _purse_add(ctx, unit, -cost)
            if left is None:
                return ctx.fail('碎银不足' if unit == 'money' else '元宝不足',
                                '★ 摆放礼品：%s 不够（要 %d）' % (unit, cost))
        st.setdefault('land_gift', {})[str(gift)] = _num(st['land_gift'].get(str(gift))) + 1
        _mark(st, 'add_land_gift', 'gift=%s obj=%s' % (gift, obj))
        _save(ctx, st)
        remaining = {1: 'money', 2: 'yuanbao'}.get(gift)
        return ctx.ok({'money': _purse_get(ctx, 'money'),
                       'yuanbao': _purse_get(ctx, 'yuanbao'),
                       'left': _purse_get(ctx, remaining) if remaining else 0},
                      '★ 摆放新春礼品（类型 %d）' % gift)

    if ep == 'add_npc_record':
        npc = _s(ctx.args[0] if ctx.args else ctx.param('npc_id'))
        day = st.setdefault('npc_record', {})
        rec = day.get(npc)
        if not isinstance(rec, dict):
            rec = {'day': _today(), 'sum': 0, 'total': 0}
        if rec.get('day') != _today():
            rec = {'day': _today(), 'sum': 0, 'total': _num(rec.get('total'))}
        rec['sum'] = _num(rec.get('sum')) + 1
        # ★ 2026-12-09：`get_npc_list.data2` 读累计任务次数；以前只记当日 sum，
        #   读取端（shop_store）又读另一份 state ⇒ 制作组累计次数永远是 0。
        rec['total'] = _num(rec.get('total')) + 1
        day[npc] = rec
        add_points = 0
        if rec['sum'] == 1:
            add_points = 10                     # 每日首次完成给江湖美誉（她 `data.add_points`）
            _purse_add(ctx, 'meiyu', add_points)
        _save(ctx, st)
        ctx.log('[地图买卖] 制作组副本 %s 今日第 %d 次' % (npc, rec['sum']))
        # 她读 data.npc_sum（==1 才发首胜奖励）与 data.add_points（>0 才弹提示）
        return ctx.ok({'npc_sum': rec['sum'], 'add_points': add_points, 'npc_id': npc},
                      '★ 制作组副本记录 %s 第 %d 次' % (npc, rec['sum']))

    # ------------------------------------------------------------------ 龙舟
    if ep == 'check_can_play_boat':
        rec = st.setdefault('equinox', {}).get(BOAT_TYPE) or {}
        n = _num(rec.get('n')) if rec.get('day') == _today() else 0
        ok = n < BOAT_MAX_TIMES
        return ctx.ok({'can_join': 1 if ok else 0,
                       'num': n,
                       'max': BOAT_MAX_TIMES,
                       'remove': 0 if n == 0 else BOAT_COST_YUANBAO},
                      '★ 赛龙舟资格（今日已 %d/%d 次，%s）'
                      % (n, BOAT_MAX_TIMES, '可参加' if ok else '次数已满'))

    if ep == 'get_equinox_times':
        typ = _s(ctx.param('type')) or BOAT_TYPE
        rec = st.setdefault('equinox', {}).get(typ) or {}
        n = _num(rec.get('n')) if rec.get('day') == _today() else 0
        # 她：`if data.remove > 0` 且 `..` 拼 ⇒ 必须是数字
        remove = 0 if n == 0 else BOAT_COST_YUANBAO
        return ctx.ok({'remove': remove, 'num': n, 'type': typ, 'max': BOAT_MAX_TIMES},
                      '★ 活动次数 %s（已 %d 次，本次 %d 元宝）' % (typ, n, remove))

    if ep == 'remove_equinox_point':
        typ = _s(ctx.param('type')) or BOAT_TYPE
        rec = st.setdefault('equinox', {}).get(typ)
        if not isinstance(rec, dict) or rec.get('day') != _today():
            rec = {'day': _today(), 'n': 0}
        if _num(rec.get('n')) >= BOAT_MAX_TIMES:
            return ctx.fail('今日次数已用完', '★ 消耗活动次数 %s：已 %d/%d'
                            % (typ, _num(rec.get('n')), BOAT_MAX_TIMES))
        cost = 0 if _num(rec.get('n')) == 0 else BOAT_COST_YUANBAO
        if cost:
            if _purse_add(ctx, 'yuanbao', -cost) is None:
                return ctx.fail('元宝不足', '★ 消耗活动次数 %s：元宝不够（要 %d）' % (typ, cost))
        rec['n'] = _num(rec.get('n')) + 1
        st['equinox'][typ] = rec
        _mark(st, 'remove_equinox_point', '%s 第 %d 次 -%d 元宝' % (typ, rec['n'], cost))
        _save(ctx, st)
        ctx.log('[地图买卖] %s 消耗一次机会（第 %d 次）' % (typ, rec['n']))
        return ctx.ok({'num': rec['n'], 'remove': cost, 'max': BOAT_MAX_TIMES,
                       'yuanbao': _purse_get(ctx, 'yuanbao')},
                      '★ 参加%s（今日第 %d 次）' % (typ, rec['n']))

    # ------------------------------------------------------------------ 科举
    if ep == 'upload_exam_point':
        # 客户端每答一题、进场、交卷都会上报；进场/中途带 0 分，
        # 所以所有成绩字段必须**只升不降**，作弊标记必须粘住。
        eid = _num(ctx.param('type'), 0)
        if eid not in (1, 2):
            return ctx.fail('考试类型错误', '★ upload_exam_point：type=%s' % eid)
        exams = st.setdefault('exam', {})
        if not isinstance(exams, dict):
            exams = st['exam'] = {}
        rec = exams.get(str(eid))
        if not isinstance(rec, dict):
            rec = {}
        if _exam_record_period(rec) != _exam_period():
            # 官职是角色长期状态；成绩、作弊与题目只属于当前周。
            guanzhi = _num(rec.get('guanzhi'), 0)
            rec = {'guanzhi': guanzhi} if guanzhi else {}
        rec['period'] = _exam_period()
        exams[str(eid)] = rec
        right = max(0, _num(ctx.param('rightCount'), 0))
        point = max(0, _num(ctx.param('point'), 0))
        tm = max(0, _num(ctx.param('time'), 0))
        cheat = 1 if _num(ctx.param('cheat'), 0) else 0
        rec['rightCount'] = max(_num(rec.get('rightCount'), 0), right)
        rec['point'] = max(_num(rec.get('point'), 0), point)
        if tm > 0:
            rec['time'] = tm
        rec['cheat'] = 1 if (cheat or _num(rec.get('cheat'), 0)) else 0
        rec['t'] = int(time.time())
        if eid == 1:
            rec['flag'] = 0 if rec['cheat'] else (
                1 if rec['rightCount'] * 5 >= 60 else 0)
        else:
            score = max(rec['point'], rec['rightCount'] * 5)
            if rec['cheat']:
                flag = 0
            elif score >= 90:
                flag = 1
            elif score >= 80:
                flag = 2
            elif score >= 70:
                flag = 3
            elif score >= 60:
                flag = 4
            elif score > 0:
                flag = 5
            else:
                flag = 0
            rec['flag'] = flag
            if flag:
                rec['guanzhi'] = 1 if flag <= 3 else (2 if flag == 4 else 3)
        rec['rank'] = 1 if _num(rec.get('flag'), 0) else 0
        _save(ctx, st)
        return ctx.ok({
            'type': eid,
            'rightCount': rec['rightCount'],
            'point': rec['point'],
            'time': _num(rec.get('time'), 0),
            'flag': _num(rec.get('flag'), 0),
            'rank': rec['rank'],
            'guanzhi': _num(rec.get('guanzhi'), 0),
        }, '★ 科举成绩 type=%d：right=%d point=%d cheat=%d flag=%d'
           % (eid, rec['rightCount'], rec['point'], rec['cheat'], rec['flag']))

    if ep == 'check_whether_exam':
        eid = _num(ctx.args[0] if ctx.args else ctx.param('id'), 0)
        exams = st.setdefault('exam', {})
        if not isinstance(exams, dict):
            exams = st['exam'] = {}
        rec = exams.get(str(eid))
        if not isinstance(rec, dict):
            rec = {}
        if _exam_record_period(rec) != _exam_period():
            guanzhi = _num(rec.get('guanzhi'), 0)
            rec = {'guanzhi': guanzhi} if guanzhi else {}
        rec['period'] = _exam_period()
        exams[str(eid)] = rec
        if eid == 2:
            qs = _palace_questions()
            if not _num(rec.get('subject'), 0):
                keys = sorted((_num(k) for k in qs.keys()), key=lambda x: x) if qs else [1]
                rec['subject'] = int(keys[int(time.time()) % len(keys)]) if keys else 1
                _save(ctx, st)
            qid = _num(rec.get('subject')) or (min(_num(k) for k in qs.keys()) if qs else 1)
            # 她 `data and data.id` → `PalaceExamEntranceLayer:showLayer(data.id)` →
            #   `Exam:getPalaceQuestion(id).question` ⇒ id 必须是 dianshitimu 的键
            return ctx.ok({'id': qid, 'can_exam': 1},
                          '★ 殿试资格（题目 id=%s）' % qid)
        # 乡试(0)/省试(1)：只判 errcode，她本地用 timeLimitFlag 判"本周考过没"
        return ctx.ok({'can_exam': 1, 'id': eid},
                      '★ 科举资格（第 %d 级）' % eid)

    if ep == 'get_exam_point':
        eid = _num(ctx.args[0] if ctx.args else ctx.param('id'), 0)
        rec = _current_exam_record((st.get('exam') or {}).get(str(eid)))
        if not isinstance(rec, dict) or ('rightCount' not in rec and 'point' not in rec):
            return ctx.fail('尚未放榜', '★ 科举成绩（第 %d 级：还没有成绩）' % eid)
        if eid == 1:
            data = {
                'flag': _num(rec.get('flag')),
                'cheat': _num(rec.get('cheat')),
                'rightCount': _num(rec.get('rightCount')),
                'time': _num(rec.get('time')),
                'rank': _num(rec.get('rank'), 1),
                'point': _num(rec.get('point')),
                'msg': _s(rec.get('msg')),
            }
        elif eid == 2:
            data = {
                'flag': _num(rec.get('flag')),
                'point': _num(rec.get('point')),
                'time': _num(rec.get('time')),
                'rank': _num(rec.get('rank'), 1),
                'cheat': _num(rec.get('cheat')),
                'guanzhi': _num(rec.get('guanzhi')),
                'msg': _s(rec.get('msg')),
            }
        else:
            return ctx.fail('考试类型错误', '★ 科举成绩：未知等级 %s' % eid)
        return ctx.ok(data, '★ 科举成绩（第 %d 级，名次 %s）' % (eid, data.get('rank')))

    # ------------------------------------------------------------------ 梦境丢失武学
    if ep == 'get_dream_reward_skill':
        # ★ 自身是数组；元素必须是 `skill.lua["skills"]` 里有的武学 id，否则她 `skill.name` 抛错
        pool = _dream_skills()
        arr = pool[:SEVENTH_SKILLS]
        return ctx.ok(arr, '★ 梦境丢失武学（%d 门）' % len(arr))

    # ------------------------------------------------------------------ 七夕结果
    if ep == 'get_qixi_record':
        people = _xiqi_people()
        final = _xiqi_final()
        # 状态里有就回状态里的（她 `createResultDataList` 认二维数组）
        rec = st.get('qixi')
        if not isinstance(rec, list) or not rec:
            rec = _build_qixi(people, final)
            st['qixi'] = rec
            _save(ctx, st)
        if not rec:
            return ctx.ok({}, '★ 七夕结果（还没有可查看的配对）')
        return ctx.ok(rec, '★ 七夕结果（%d 天）' % len(rec))

    # ------------------------------------------------------------------ 七日应缘
    if ep == 'get_seventh_reward':
        sub = ctx.args[0] if ctx.args else ''
        if str(sub) == '1':
            # 只是"背包够不够"的预检：她 `if data.daoju then checkCanBuyTwoOrMoreThings(data.daoju)`。
            # 给空对象 ⇒ `MapIsEmpty` 为真 ⇒ 直接放行（给个她背包装不下的货会让整个应缘卡住）。
            return ctx.ok({}, '★ 七日应缘预检（背包必够）')
        # /2 真发奖
        done = _num(st.get('seventh', {}).get('done')) if isinstance(st.get('seventh'), dict) else 0
        if done > 0:
            return ctx.fail('你还没有祈福七次，没有奖励可以领取',
                            '★ 七日应缘：已领过（%d）' % done)
        pool = _dream_skills()
        daoju = {}
        for k in pool[:SEVENTH_SKILLS]:
            daoju[_canon(k)] = 1
            _grant(ctx, k, 1)
        st['seventh'] = {'done': 1, 'day': _today()}
        _mark(st, 'seventh', '发奖 %s' % daoju)
        _save(ctx, st)
        # 她读 data.first（布尔；true 才进发奖分支）、data.daoju / data.shuxing / data.currency（对象）
        return ctx.ok({'first': True, 'daoju': daoju, 'shuxing': {}, 'currency': {},
                       'msg': ''},
                      '★ 七日应缘（%d 件）' % len(daoju))

    # ------------------------------------------------------------------ 累充档位
    if ep == 'get_spend_info':
        action = _s(ctx.args[0] if ctx.args else ctx.param('actionId')) or 'totalPay1'
        if action != 'totalPay1':
            # 别的档位（yuanbaoxiaohao / dailyPay2 …）她只用自己的面板，这里给空对象即安全
            return ctx.ok({}, '★ 累充档位 %s（本模块只管 totalPay1）' % action)
        tiers = st.setdefault('spend_tier', {})
        out = {}
        for t in SPEND_TIERS:
            v = tiers.get(t)
            out[t] = _num(v) if v is not None else 0
        return ctx.ok(out, '★ 累充档位（%d 档）' % len(out))

    # ------------------------------------------------------------------ 行动点（买次数/字牌）
    if ep == 'remove_config_point':
        action = _s(ctx.param('com_config') or ctx.param('action'))
        qty = abs(_num(ctx.param('quantity'), 1)) or 1
        if not action:
            return ctx.fail('参数不全', '★ 扣除行动点：没带 com_config')
        used = _num((st.get('spent') or {}).get(action))
        # 她 `submitAction` 是"**再买一次**"（`LadderLanternLayer:88-101` 已经确认过元宝够、
        # `FestivalModule:2715` 已经弹过"花费N元宝兑换X"）⇒ 每一次都按单价真扣，
        # 不像 `get_config_times` 那样第一次免费。
        unit_price = ACTION_COST.get(action, DEFAULT_ACTION_COST)
        total = unit_price * qty
        if total:
            left = _purse_add(ctx, 'yuanbao', -total)
            if left is None:
                return ctx.fail('元宝不足，我这不能赊账呢。',
                                '★ 扣除行动点 %s：元宝不够（要 %d）' % (action, total))
        st.setdefault('spent', {})[action] = used + qty
        _mark(st, 'remove_config_point', '%s ×%d -%d 元宝' % (action, qty, total))
        _save(ctx, st)
        ctx.log('[地图买卖] 扣除行动点 %s ×%d（%d 元宝）' % (action, qty, total))
        # LadderLantern 读 data.yuanbao；字牌兑换读 data.remove（>0 才提示）
        return ctx.ok({'yuanbao': _purse_get(ctx, 'yuanbao'),
                       'remove': unit_price,
                       'num': st['spent'][action],
                       'money': _purse_get(ctx, 'money')},
                      '★ %s ×%d（扣 %d 元宝）' % (action, qty, total))

    if ep == 'update_daily_point':
        pid = _s(ctx.args[0] if ctx.args else ctx.param('id')) or '0'
        point = _num(ctx.param('point'))
        dp = st.setdefault('daily_point', {})
        dp[pid] = _num(dp.get(pid)) + point
        _save(ctx, st)
        ctx.log('[地图买卖] 每日积分 %s %+d → %d' % (pid, point, dp[pid]))
        return ctx.ok({'point': dp[pid], 'id': pid},
                      '★ 每日积分 %s %+d' % (pid, point))

    # ------------------------------------------------------------------ 声望榜
    if ep == 'update_user_prestige':
        # 她只看 errcode，然后开 `FamilyPrestigeRanking`（榜单内容是别的模块/存档的事）
        pre = _purse_get(ctx, 'prestige')
        st['prestige_point'] = pre
        _save(ctx, st)
        return ctx.ok({'prestige': pre, 'shengwang': pre},
                      '★ 刷新本门声望榜（师门声望 %d）' % pre)

    # ------------------------------------------------------------------ 家园扩建
    if ep == 'extension_room':
        mid = _s(ctx.param('mid'))
        attr = _as_list(ctx.param('attr') or (ctx.body_obj or {}).get('attr'))
        upload = _as_list(ctx.param('upload') or (ctx.body_obj or {}).get('upload'))
        if not upload:
            return ctx.fail('没有任何改动！', '★ 房间扩建：上行 upload 是空的')
        if any(not isinstance(r, (list, tuple)) or len(r) < 3 for r in upload):
            return ctx.fail('房间数据格式错误', '★ 房间扩建：上行房间格式错误')
        rows = [[_s(r[0]), _s(r[1]), _s(r[2])] for r in upload]
        # ★ 2026-11-25（接口审计 MAP-12）：扩建费用按服务端房间数算，
        #   不再采信客户端上行的 point（可改小少付银票）。
        cost = len(rows) * 800
        _client_point = int(_num(ctx.param('point'), 0))
        if _client_point and _client_point != cost:
            ctx.log('房间扩建：客户端报价 %d ≠ 服务端 %d，按服务端'
                    % (_client_point, cost))
        if cost < 0:
            return ctx.fail('扩建费用无效', '★ 房间扩建：费用为负数')
        from fz_api import homeland_furniture as _hf
        import fz_api.wallet as _W
        with _HUASHAN_ORDER_LOCK:
            try:
                error = _hf.validate_extension(ctx, mid, attr, rows)
            except Exception as exc:  # noqa: BLE001
                return ctx.fail('扩建校验失败', '★ 房间扩建：校验异常 %s' % exc)
            if error:
                return ctx.fail(error, '★ 房间扩建：' + error)
            try:
                debited = _W.spend(ctx, 'yinpiao', cost, ref='extend rooms')
            except Exception as exc:  # noqa: BLE001
                return ctx.fail('扣款状态未确认，请联系管理员核对账本',
                                '★ 房间扩建：扣款异常 %s' % exc)
            if debited is None:
                return ctx.fail('银票不足，扩建需要%d银票。' % cost,
                                '★ 房间扩建被拒：银票不足（需 %d）' % cost)
            try:
                applied = _hf.apply_extension(ctx, mid, attr, rows)
                if applied != len(rows):
                    raise RuntimeError('新增房间数不符：%s' % applied)
            except Exception as exc:  # noqa: BLE001
                try:
                    refunded = _W.add(ctx, 'yinpiao', cost, ref='extend rooms refund')
                except Exception as refund_exc:  # noqa: BLE001
                    return ctx.fail('扩建失败且退款未确认，请联系管理员',
                                    '★ 房间扩建：%s；退款异常 %s' % (exc, refund_exc))
                if refunded is None:
                    return ctx.fail('扩建失败且退款未完成，请联系管理员',
                                    '★ 房间扩建：%s；退款失败' % exc)
                return ctx.fail('扩建失败，银票已退还', '★ 房间扩建：%s' % exc)
            try:
                overview = _hf.current_overview(ctx, mid)
            except Exception as exc:  # noqa: BLE001
                return ctx.fail('扩建已完成，但户型读取失败，请重新进入家园',
                                '★ 房间扩建：户型读取异常 %s' % exc)
            data = {'mid': mid, 'upload': rows, 'count': applied, 'remove_point': cost}
            data.update(overview)
            return ctx.ok(data, '★ 房间扩建（%d 间，扣 %d 银票）' % (applied, cost))

    # ------------------------------------------------------------------ 副本重置
    if ep == 'refresh_fuben_by_yuanbao':
        raw = _as_list(ctx.param('map_list') or (ctx.body_obj or {}).get('map_list'))
        maps = [_s(x) for x in raw if _s(x)]
        if not maps:
            return ctx.fail('当前副本章节无法重置。', '★ 副本重置：map_list 是空的')
        price = _map_reset()
        total = 0
        for mid in maps:
            row = price.get(mid)
            if isinstance(row, dict):
                total += _num(row.get('price'))
        fr = st.setdefault('fuben_reset', {})
        if fr.get('day') != _today():
            fr['day'] = _today()
            fr['n'] = 0
        if _num(fr.get('n')) < FUBEN_FREE_PER_DAY:
            total = 0
        if total:
            left = _purse_add(ctx, 'yuanbao', -total)
            if left is None:
                return ctx.fail('元宝不足', '★ 副本重置：元宝不够（要 %d）' % total)
        fr['n'] = _num(fr.get('n')) + 1
        _mark(st, 'refresh_fuben', '%s -%d 元宝' % (','.join(maps), total))
        _save(ctx, st)
        ctx.log('[地图买卖] 重置副本 %s（%d 元宝）' % (maps, total))
        # 她只在 `refreshData.remove_yuanbao > 0` 时改提示文本，缺了会 `attempt to index`
        return ctx.ok({'remove_yuanbao': total, 'map_list': maps,
                       'yuanbao': _purse_get(ctx, 'yuanbao')},
                      '★ 重置副本 %s（%d 元宝）' % (','.join(maps), total))

    return None


# ===========================================================================
# 七夕结果构造（用她 xiqi.lua 的真人物，保证 `getNpcInfo(...).name` 不炸）
# ===========================================================================
def _build_qixi(people, final):
    """按 `XiXiUtil:createResultDataList` 认的格式造：`[[{day,info,ratio},...],...]`。

    `info` = `"1;左npcId;右npcId;level;textIndex"`：
      * 左/右 npcId 必须都在 `xiqi.People` 里（她 `getNpcInfo(id).name`）；
      * `level` 必须能在 `xiqi.final` 找到（她 `getResultDesc(level,textIndex)`）；
      * `textIndex` 必须在该 level 的子表里存在。
    """
    if not people or not final:
        return []
    by_day = {}
    for pid, p in people.items():
        if not isinstance(p, dict):
            continue
        day = _num(p.get('day'), 1)
        by_day.setdefault(day, []).append((str(pid), _s(p.get('name'))))
    out = []
    for day in sorted(by_day.keys()):
        rows = []
        lst = by_day[day]
        for i in range(0, len(lst) - 1, 2):
            left = lst[i][0]
            right = lst[i + 1][0]
            level = str(((i // 2) % 5) + 1)
            sub = final.get(level)
            keys = [k for k in sub.keys() if k != 'id'] if isinstance(sub, dict) else []
            keys.sort()
            if not keys:
                continue
            text_index = keys[0]
            ratio = 1 + (i // 2) % 3
            rows.append({
                'day': day,
                'info': '%s;%s;%s;%s;%s' % (level, left, right, level, text_index),
                'ratio': ratio,
            })
        if rows:
            out.append(rows)
    return out
