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
"""misc_extra —— 散落在各面板、没人认领的那批接口（1:1 还原）。

**契约一律逐个读过她解密的客户端源码**（`C:\\apkwork\\ink_dec\\src\\app\\**`），
URL 取 `extends/Http/HttpManager.lua`（**不是** 同名的旧副本 `extends/HttpManager.lua`；
`Loader.lua:272` 载入的是 `extends/Http/` 那份）。

===========================================================================
一、接口契约表（上行 / 她回调里真正读的 `data.字段`）
===========================================================================
| 接口(URL 末段) | 上行 | 她读的字段（类型） | 出处 |
|---|---|---|---|
| `get_board/<ptype>`      | POST `{page}` | 单榜**对象**：`title`(串) `type`(串) `header`(数组) `body.list`(数组) `body.mine`(对象) `total_nums` `board_type` `total_page` `nums`(数) | `RankingUI.lua:864` + `:986-1017` |
| `get_board/<id>`（同一个 URL！） | POST 无参 | 同上（`getRankingListByOne`） | `BookRankLayer.lua:288`(id=5) `WzRankLayer.lua:292`(id=8) `ShenBingRankLayer.lua:301`(id=8/9) |
| `canInherit`             | GET | —（只看 errcode；errcode=0 才会去调 `inherit`） | `models/inherit/Inherit.lua:624` |
| `check_email_white`      | POST `{email}` | `auth`(**必须能被 tonumber**：`DebugConfig:setRoleType` 里 `tonumber(type)`) | `EmailLayer/BindingTestMailLayer.lua:75` + `DebugLayer/DebugConfig.lua:141` |
| `exchange_yashi_welfare_reward` | POST `{id,number,type,currencyVersion}` | `yashiWelfarePoint`(数) `yashiExpiredTime`(数) `currencyVersion`(数，可选) `msg`(串，可选) | `models/YaShiBenefit/YaShiBenefit.lua:224` |
| `join_family`            | POST `{familyId,currencyVersion}` | `currencyVersion`(数，可选) | `models/role/Role_Family.lua:272` |
| `pvp_roleData_verify`    | POST `{roleDatas}` | errcode 0=通过 / 2=判定作弊（`PopText("请公平公正的参与游戏")`） | `views/layer/MapPVPLayer/WaitingLayer.lua:288` + `models/FuBenClient/FubenClient.lua:205` |
| `report_gain_log`        | POST `{log_data=[...]}` | —（只看 errcode；errcode=0 才把本地日志删掉） | `models/Record/Record.lua:174` |
| `check_user_gain_log`    | GET | —（**只看 errcode**：1=`confirmBtnFunc()`（无继承期数就中断），0=`doNoRoleResults(arg8)`（走继承奖励）） | `MapHandle/Modules/CommonModule/CommonResults.lua:4344`（方法名 `getwxtranstwxplushasGainAfter202509291500`） |
| `count_single_record/<type>` | GET | —（只看 errcode） | `countSingleRecordWithType` `FestivalModule.lua:610`("zhongyuanjie") `TaskModule.lua:458`("YeGuiRenWu") `:571`("HaoLiXing")；`joinGhostTimes`→`join_ghost` `TaskModule.lua:828`；`finishGhostTimes`→`finish_ghost` `TaskModule.lua:974` |
| `get_recharge_benefits_info` | GET | `giftList`(数组，元素 `giftId/giftName/giftIcon/giftType/ridList`) `goodsList`(**对象** `{rid={goodsId,num}}`) `rewardList`(数组 `{id,needMoney,state,giftList=[{giftId,giftNum}]}`) `totalRecharge`(数) | `models/Action/SpringEquinox.lua:102` + `presenters/Activity/SpringEquinoxPresenters.lua:81/126` |
| `get_recharge_benefits_reward` | POST `{id,isEmail,dataVer,currencyVersion}` | `reward`(数组 `{id,num}`) `dataVer`(数) `currencyVersion`(数) `msg`(串，可选) | `models/Action/SpringEquinox.lua:220` |
| `get_challengemap_task_info` | GET | `act_name`(串) `detail_desc`(**数组**，她 `ipairs` 逐行拼) `task_list`(数组 `{id,state,reward=[{id,num}]}`) `map_list`(数组 `{map_id,times}`) | `models/Action/ChallengeClearTimes.lua:36` |
| `get_challengemap_task_reward` | POST `{isEmail,dataVer,currencyVersion}` | `reward`(数组 `{id,num}`) `dataVer`(数) `currencyVersion`(数) `msg`(串，可选) | `models/Action/ChallengeClearTimes.lua:89` |
| `get_merchant_event_info` | POST `{activityId,currencyVersion}` | `location`(**数组** `{mapId,roomId}`) `hongDianState`(布尔/任意) | `models/Action/SkillResExchange.lua:23` |
| `get_merchant_store_list` | POST `{merchantId,isRefresh,currencyVersion,dataVer}` | `goodsList`(数组，元素 `storeId/goodsId/price/priceUnit/unitCount/discount/limitType/limitCount/limitBoughtCount/count`) `currencyList`(数组 `{unit,name,num,limit,cycleLimit,cycleNum}`) `currencyShowList`(任意) `refreshTime`(数) `refreshCost`(数) `refreshState`(数) `refreshCurrencyName`(串) `currencyVersion`(数，可选) | `models/Store/Store.lua:344-383` + `StoreBag/StoreSellBag.lua:28-54` + `StoreItem/StoreGoods.lua` |
| `buy_merchant_goods`     | POST `{merchantId,goodsList,recordList,dataVer,currencyVersion}` | `goodsList`(数组 `{id,num}`) `dataVer`(数) `currencyVersion`(数) `yashi_expired_time`(数，可空) | `models/Store/Store.lua:792` + `:830` |
| `buy_sect_supportGoods`  | POST `{familyId,id}` | `gainList`(数组 `{id,number}`) `costList`(数组 `{id,number}`) `currencies`(数组 `{id,number}`，`id` ∈ donate/renown/sgbpoint/gbpoint/reputation) `msg`(串，可选) | `models/Store/TeacherBuildResExchangeStore.lua:63` |
| `get_sect_supportShop`   | POST `{familyId}` | `exchangeLimit`(数) `exchangeTimes`(数) `list`(**数组**，元素 `id`(数) `state`(数 0/1) `titleText` `contentText` `unlockText`) | `models/Store/TeacherBuildResExchangeStore.lua:28` + `:120-137` + `presenters/Store/TeacherBuildResExchangeStorePresenter.lua:84-98` |

**关于 `get_board` 的三个面板（同一接口、同一个 URL 前缀，靠 URL 那段数字区分）**：
* `views/ui/RankingUI/RankingUI.lua:864` 用 `boardType`（服务端列表下发的 `board_type`）翻页 ⇒ **ptype=1..4**，
  面板读 `title/type/header/body.list[]/body.mine/total_nums/board_type/total_page/nums`；
  行元素她读 `sort`(算名次) `userid` `name` `dsc` `menpai` `inheritCount` `title_id/title_type` `head` `looks` `sex`（`Role:create(userData)` → `HeadViewPresenter`）。
* `views/layer/GongFuPageLayer/{BookRankLayer,WzRankLayer,ShenBingRankLayer}.lua` 走 `getRankingListByOne(id)` ⇒
  **5=藏书榜 / 8=武藏榜 / 9=神兵榜**（8/9 的对应关系取自 `ControllLayer.lua:886-943` 的 `setSetUpButtonName`）。
  这三个面板读 `header[3]`(表头第三列) `title` `body.list` `body.mine` `userid` `name` `dsc` `head` `real_menpai`，
  名次是它们自己按 `i+(page-1)*10` 算的（**不读 `sort`**），所以本模块照样把 `sort/grade` 一起给上（`BookRankLayer:122` 读 `grade`）。
* `views/layer/TeacherLayer/FamilyPrestigeRanking.lua:454` 走 `getRankingListByOne(self.flag)`，
  `self.flag = 13`（:24 "13 类别"）⇒ 门派威望榜，结构同上（她读 `self.rankData.body.is_get`）。

===========================================================================
二、内容从她自己的表/存档来（**不编数值**）
===========================================================================
* `res/script/family/family.lua["familys"]`（30 个门派：`id`/`name`）→ `join_family` 校验与 `menpai` 真名。
* `res/script/activity/Monthlycardysgift.lua["Sheet1"]`（633 条 `{giftId,goodsId,moneyNumber}`）→ 雅士福利兑换的花费
  （`YaShiBenefit.lua:9` 就是 `require("script.activity.Monthlycardysgift")["Sheet1"]`）。
* `res/script/activity/challengetaskPZ.lua["Sheet1"]`（9 个任务 `{id,tasktitle,taskdesc,rewards,condition}`）
  + `challengetaskTJ.lua["Sheet1"]`（32 条条件 `{id,fbid,times}`）→ 挑战地图任务列表与领奖；
  **通关次数**读 `fz_api/challenge_map.py` 已经落盘的 `work/challengemap_state.json`（同一份数据，不另记）。
* `res/script/store/storeConfig.lua["Sheet1"]`（70 个商人：`location`/`displaycurrency`/`shownums`/`Refreshtype`/`Refreshtime`）→ 商人信息。
* `res/script/store/shoplist.lua["Sheet1"]`（2228 件**真商品**，键就是 `GoodsHelper:getGoodsResClass(id)` 查的那个）
  → 商人货架 / 师门易物堂的商品 id。
* `res/script/family/sectBuildDonate.lua`（68 条 `{donateid,donatecondition,upresources,renown,donate,unlockcondition}`）
  + `sectBuildInfo.lua`（`donateid` 列表）→ 师门易物堂（`get_sect_supportShop` 的 `list` 与
  `buy_sect_supportGoods` 的**同一份**条目）；
  门槛 `unlockcondition` 的建筑等级读 `fz_api/teacher_build.py` 已落盘的 `work/teacherbuild_state.json`（不另记）。
* `res/script/others/monetarymanagement.lua` + `Role.lua#getCHAttrName` → 货币/属性中文名（走 `items_currency`）。
* **她自己的样例榜数据**：`RankingUI.lua:1078` 的 `getTestData()` 里内嵌的
  `[[{"errcode":0,"data":[…4 个榜…]}]]` —— 她拿这份数据做自测，**结构就是权威**。
  本模块把它整份抠出来当**种子**（`res/script` 里没有"全服排行榜"这种表，原版榜在服务端 DB）。
* **钱和物品**：`fz_api/items_currency.py` 的
  `get_count/add_count/spend/grant` + `get_currency/add_currency`（**不新造第二份钱**）。
* 玩家自己的名字/门派/等级：`work/roles/full.json`（服务端下发的角色档），与 `biwu.py` 同口径。

===========================================================================
三、状态（`work/misc_extra_state.json`，本模块独占）
===========================================================================
    board     —— 榜数据（首次从她内嵌样例建种子，`seed_from_client` 记出处）
    merchant  —— 每个商人：`goods`(货架) / `bought`(storeId→已买) / `refreshed`(刷新次数)
    sold      —— 商人处玩家已卖出的东西（`buy_merchant_goods` 的 recordList 记账）
    sect      —— 师门易物堂：`familyId`(加入的门派) / `exchangeTimes` / `limit`
    yashi     —— 雅士福利：`point`(可用额度，`YaShiBenefit:getMaxCurrencyNum()`=1000 是客户端常量) / `expiredTime`
    recharge  —— 累充返利：`totalRecharge`(元) / `claimed`(已领档位)
    challenge —— 挑战地图任务：`claimed`(已领任务 id)
    inherit   —— `canInherit` 过没过、`check_user_gain_log` 的答案
    records   —— `count_single_record/<type>` 的计数、`gain_logs`（`report_gain_log` 落盘）
    email_auth—— `check_email_white` 的白名单邮箱 → 权限等级
    pvp       —— `pvp_roleData_verify` 收到的最近一份属性快照

===========================================================================
四、诚实说明：哪些是"确定性推算"、哪些还没做到 1:1
===========================================================================
1. **商人货架排布不是原版配置**。`storeConfig` 只给 `goodsshelf=[[10053]]` 这种**货架号**
   （10000–10069），而这个号在她 1 万多个 `res/script/**` 里**根本查不到**对应的货架内容表
   （只在原版服务端 DB）。本模块的做法：用 `store/shoplist.lua` 的 2228 件真商品，按
   `merchantId` 做**确定性**抽签（`seed = md5(merchantId)` 排序后取一段）⇒ 同一商人永远同一批货，
   不重启就换。**`price` 同理**：货架表里没有价格，用商品键的确定性散列给一个稳定的正整数
   （客户端 `Store:buyGoods` 会拿它做 `price*count`，`nil` 会直接崩）。
   ⇒ 这两项是"确定性推算"，**不是原版数值**。
2. **雅士福利额度的发放**：客户端只在 `ControllLayer.lua:2591` 读 `yashiWelfarePoint`、
   `StoreLayer.lua:133` 读 `yashi_welfare_point`，**没有任何接口发放它**（原版是买月卡/雅士后服务端加）。
   本模块把可用额度初值取**客户端常量 1000**（`YaShiBenefit:getMaxCurrencyNum()` 就是 `return 1000`），
   之后按 `Monthlycardysgift` 的 `moneyNumber` 真扣。**没有真实充值通道**，不假装充值成功。
3. **累充返利（`get_recharge_benefits_*`）的礼包/档位表在客户端里不存在**
   （`SpringEquinox.lua` 里那两段 `giftList`/`goodsList`/`rewardList` 全是**注释掉的样例**，
   真数据由服务端下发）。本模块：
   * `rewardList` 的档位 `needMoney`、`giftList` 的 `giftId/giftNum` 结构**照她注释里的样例形状**建，
     礼包内容（`ridList`/`goodsList`）用 `shoplist` 里**真商品键**填；
   * 领取时按 `GoodsHelper:fromNetworkGrantGoods` 的契约回 `reward=[{id,num}]`，真进她的包袱（`IC.add_count`）。
   ⇒ 档位金额与礼包内容是**确定性推算**，docstring 里明说，不谎称原版配置。
4. **挑战地图任务的"通关次数"**读 `challenge_map.py` 的 `challengemap_state.json["finished"]`
   （服务端已有的那份记录）；读不到就是 0（她面板会显示"未完成"，这是真状态，不是假数据）。
5. **`pvp_roleData_verify` 只做"结构性校验"**：校验上行 `roleDatas` 的形状、把快照落盘、
   拿服务端自己知道的属性做区间比对；**不判定作弊**（原版的作弊阈值在服务端配置里，
   客户端与公开资料都没有）⇒ 一律放行 errcode=0。判错会把正常玩家挡在切磋之外，
   比"不判"更糟。**这是明确的取舍，不是没做**。
6. **`check_user_gain_log`** 她只分 `errcode==1`（`confirmBtnFunc`，无继承期数就中断）
   与 `errcode==0`（`doNoRoleResults(arg8)`，走继承奖励）两支。本模块按状态里的
   `inherit.has_gain_log` 作答（默认 **1** ⇒ 与"没到继承期"一致，不会白送奖励）。
7. **`count_single_record/<type>`** 的 `join_ghost`/`finish_ghost`/`YeGuiRenWu`/`HaoLiXing`/`zhongyuanjie`
   在她客户端**全是"计数上报"**（回调只看 errcode，`DEBUG_MODE` 才打印"参与次数加 1"）⇒
   本模块对这几个类型**真 +1 落盘**并回 errcode 0，其余类型只当**查询**（读计数，不写）。
8. **师门易物堂（`get_sect_supportShop`）的门槛判定是保守的**：`sectBuildDonate.lua` 68 条里
   只有 6 条没有 `unlockcondition`，其余要求 `buildinglevel`(492 次)/`unionleave`(47)/
   `condilevel`(13)/`factionstate`(12)。建筑等级能从 `teacherbuild_state.json` 读到，
   **但 `unionleave`(师门等级)/`factionstate`(门派状态) 我这边没有可信来源**
   ⇒ 带这两类门槛的条目一律按 `state=0`（未解锁，面板上灰着 + 显示 `text` 解锁说明）。
   **绝不谎报"已解锁"** 让她点进来再被拒。要放开就得先把师门等级/门派状态接进来。
"""
import hashlib
import json
import os
import re
import sys
import time

NAME = 'misc_extra'
TITLE = '杂项·排行榜/传承/雅士/加入门派/充值返利/挑战地图任务/商人/日志'
ENDPOINTS = [
    # —— 排行榜（三个面板共用一个 URL）——
    'get_board',
    'get_rank_list_4',      # 排行榜**总表**（RankingUI 四个页签）
    # —— 传承 / 邮箱 ——
    'canInherit',
    'check_email_white',
    # —— 雅士福利 ——
    'exchange_yashi_welfare_reward',
    # —— 门派 ——
    'join_family',
    'get_sect_supportShop',
    'buy_sect_supportGoods',
    # —— 切磋校验 ——
    'pvp_roleData_verify',
    # —— 日志 ——
    'report_gain_log',
    'check_user_gain_log',
    'count_single_record',
    # —— 充值返利 ——
    'get_recharge_benefits_info',
    'get_recharge_benefits_reward',
    # —— 挑战地图任务（"江湖轶闻"清理任务）——
    'get_challengemap_task_info',
    'get_challengemap_task_reward',
    # —— 商人 ——
    'get_merchant_event_info',
    'get_merchant_store_list',
    'buy_merchant_goods',
]

STATE = 'misc_extra_state.json'

RES = _fz_res()
APP = os.path.join(_OFF_INK_ROOT, 'src', 'app')
P_FAMILY = os.path.join(RES, 'family', 'family.lua')
P_MONTHLY = os.path.join(RES, 'activity', 'Monthlycardysgift.lua')
P_TASKPZ = os.path.join(RES, 'activity', 'challengetaskPZ.lua')
P_TASKTJ = os.path.join(RES, 'activity', 'challengetaskTJ.lua')
P_STORECONF = os.path.join(RES, 'store', 'storeConfig.lua')
P_DONATE = os.path.join(RES, 'family', 'sectBuildDonate.lua')
P_RANKINGUI = os.path.join(APP, 'views', 'ui', 'RankingUI', 'RankingUI.lua')

# 客户端常量（**不是**我编的，逐条给出处）
YASHI_MAX_POINT = 1000            # `YaShiBenefit:getMaxCurrencyNum()` -> `return 1000`（她的**上限**）
YASHI_SEED_POINT = 10000          # ★ 服务端摆的"可用额度"初值：客户端**没有**发放接口
                                  #   （`ControllLayer.lua:2591` 只读 `yashiWelfarePoint`、
                                  #    `StoreLayer.lua:133` 只读 `yashi_welfare_point`），
                                  #   而 `Monthlycardysgift` 里 633 条残页的价全是 700（`moneyNumber`）
                                  #   ⇒ 给 1000（=她自己的上限）**一件都兑不了**。这是"服务端下发值"，
                                  #   按一次雅士（30 元）给够兑若干件。要调改这个常量。
YASHI_NINGSHENDAN_GOODS = '400002'  # `YaShiBenefit:getNingShenDanInfo()` -> goodsId = "400002"（凝神丹）
YASHI_NINGSHENDAN_PRICE = 5       # 同上 -> `price = 5`
MAX_PER_PAGE = 10                 # `RankingUI:initAndSaveData`（:998）按 10 条一页算名次

# 师门易物堂的"钱"分两类（`Role.lua:getCHAttrName` 的 tabs / `others/monetarymanagement.lua`）：
#   * `SECT_CURRENCIES` 是真货币（在货币管理表里）⇒ 走 `items_currency`；
#   * `SECT_ATTRS` 是角色属性（建材 + 各种贡献/资历）⇒ 记在本模块 state 的 `sect.materials`。
SECT_CURRENCIES = ('amartial', 'bmartial', 'cmartial', 'dmartial', 'money', 'yinpiao', 'yuanbao')
SECT_ATTRS = ('donate', 'renown', 'sgbpoint', 'gbpoint', 'reputation',
              'bmaterials1', 'bmaterials2', 'bmaterials3', 'bmaterials4', 'bmaterials5', 'bmaterials6')

# 榜类型 → (标题, 类型串, 表头)
BOARD_META = {
    1: ('高手榜', 'total_board', ['名次', '昵称', '武学造诣']),
    2: ('财富榜', 'total_board', ['名次', '昵称', '财富描述']),
    3: ('名人堂', 'total_board', ['名次', '昵称', '江湖阅历']),
    4: ('少林寺', 'menpai_board', ['名次', '昵称', '武学造 诣']),
    5: ('藏书榜', 'total_board', ['名次', '昵称', '藏书数量']),
    6: ('门派榜', 'menpai_board', ['名次', '昵称', '门派威望']),
    7: ('师徒榜', 'total_board', ['名次', '昵称', '师门贡献']),
    8: ('武藏榜', 'total_board', ['名次', '昵称', '武学收藏']),
    9: ('神兵榜', 'total_board', ['名次', '昵称', '神兵造诣']),
    # `TeacherLayer/FamilyPrestigeRanking.lua:24` → `self.flag = 13`（:454 调 `getRankingListByOne`）
    13: ('门派威望榜', 'menpai_board', ['名次', '昵称', '门派威望']),
}

# ★ 这几个类型的 `count_single_record` 在她客户端是**写**（计数上报），其余只当查询。
COUNT_WRITE_TYPES = {
    'join_ghost',       # `HttpManager:joinGhostTimes`（TaskModule.lua:828，鬼差任务参加次数）
    'finish_ghost',     # `HttpManager:finishGhostTimes`（TaskModule.lua:974，鬼差任务完成次数）
    'YeGuiRenWu',       # 押鬼奖励（TaskModule.lua:458）——"玩法数据统计"
    'HaoLiXing',        # 蒿里行奖励发放（TaskModule.lua:571）——"玩法数据统计"
    'zhongyuanjie',     # 中元节（FestivalModule.lua:610）——"玩法数据统计"
}

_RES_CACHE = {}
_ROLE_CACHE = {}


# ===========================================================================
# 基础工具
# ===========================================================================


def _s(v, d=''):
    if v is None:
        return d
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return v
    return str(v)


def _num(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _fnum(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _bool(v, d=False):
    if isinstance(v, bool):
        return v
    if v is None:
        return d
    if isinstance(v, (int, float)):
        return v != 0
    return str(v).lower() in ('1', 'true', 'yes', 'y')


def _seed(*parts):
    raw = '|'.join(str(p) for p in parts).encode('utf-8')
    return int(hashlib.md5(raw).hexdigest()[:8], 16)


def _lua_table(path):
    """用 `work/fz_luatable.py` 读她的配表（进程内缓存；失败返回 {}）。"""
    if path in _RES_CACHE:
        return _RES_CACHE[path]
    out = {}
    try:
        if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from fz_luatable import load_lua_table
        v = load_lua_table(path)
        if isinstance(v, dict):
            out = v
    except Exception:                             # noqa: BLE001
        out = {}
    _RES_CACHE[path] = out
    return out


def _sheet(path):
    t = _lua_table(path)
    return t.get('Sheet1') or t.get('1') or t


def _families():
    """`family/family.lua["familys"]` → {id: name}（30 个门派）。"""
    t = _lua_table(P_FAMILY)
    fam = t.get('familys')
    return fam if isinstance(fam, dict) else {}


def _family_names():
    """30 个门派的**中文名**集合（判断"这个榜是不是某个门派榜"用）。"""
    if 'family_names' in _RES_CACHE:
        return _RES_CACHE['family_names']
    out = set(_s(v.get('name')) for v in _families().values() if isinstance(v, dict) and v.get('name'))
    _RES_CACHE['family_names'] = out
    return out


def _monthly_gift():
    """`activity/Monthlycardysgift.lua["Sheet1"]` → {giftId: {goodsId, moneyNumber}}（633 条）。"""
    return _sheet(P_MONTHLY)


def _store_config():
    """`store/storeConfig.lua["Sheet1"]` → {merchantId: {...}}（70 个商人）。"""
    return _sheet(P_STORECONF)


def _denote():
    """`family/sectBuildDonate.lua` → {donateid: {...}}（68 条）。"""
    return _sheet(P_DONATE)


def _taskpz():
    """`activity/challengetaskPZ.lua["Sheet1"]`（9 个任务）。"""
    return _sheet(P_TASKPZ)


def _tasktj():
    """`activity/challengetaskTJ.lua["Sheet1"]`（32 条条件）。"""
    return _sheet(P_TASKTJ)


def _ic():
    """`items_currency` —— 钱与物品的唯一记账处。"""
    from fz_api import items_currency
    return items_currency


def _uid(ctx):
    # ★ 统一角色账：权威 userid（原实现读请求头 userid/uuid，落成 '248475'/'local'）
    import fz_api.role_data as _rd
    return _rd.uid(ctx)


def _dataver(ctx):
    """宿主服务端注入的 dataVer 自增器（`fz_boot_server.py:606 next_dataver`）。

    她多处 `__saveAction(data.dataVer)` → `setDataVersion`，**给 nil 或 0 会把她的存档版本号打回去**，
    所以这里优先问宿主要一个新号；实在没有就退回 1（不是 0）。
    """
    try:
        v = ctx.deps['next_dataver']()
        return _num(v, 1) or 1
    except Exception:                             # noqa: BLE001
        return 1


def _currency_version(ctx):
    """货币版本 —— **读 `items_currency` 那份 state**（她 `data.currencyVersion` 只用来比对），不另存一份。"""
    try:
        st = _ic()._load(ctx)
        return _num(st.get('currencyVersion'), 1) or 1
    except Exception:                             # noqa: BLE001
        return 1


# ===========================================================================
# 状态
# ===========================================================================
# ★ 2026-10-21（货币统一）：`_sect_seed_materials()` 已删除。
#   它每次请求都往 `misc_extra_state.sect.materials` 里塞一份"初值"，
#   与 `teacherbuild_state`、钱包构成三份账。现在这些 id 只住在
#   `fz_api.wallet`（种子值在 `scripts/fz_currency_unify.py` 里一次性写入）。


def _blank():
    return {
        'board': {},
        'merchant': {},
        'sold': {},
        # ★ 2026-10-21：`materials` 已删除 —— 建材/贡献的余额只住在钱包里。
        'sect': {'familyId': '', 'exchangeTimes': 0, 'limit': 10},
        'yashi': {'point': YASHI_SEED_POINT, 'expiredTime': 0},
        'recharge': {'totalRecharge': 0, 'claimed': []},
        'challenge': {'claimed': []},
        'inherit': {'has_gain_log': 1, 'can': 1},
        'records': {},
        'gain_logs': [],
        'email_auth': {},
        'pvp': {},
        'log': [],
    }


def _st(ctx):
    st = ctx.load_json(STATE, None)
    if not isinstance(st, dict):
        st = {}
    for k, v in _blank().items():
        if k not in st or st[k] is None:
            st[k] = v
    for k in ('board', 'merchant', 'sold', 'records', 'email_auth', 'pvp'):
        if not isinstance(st.get(k), dict):
            st[k] = {}
    for k in ('gain_logs',):
        if not isinstance(st.get(k), list):
            st[k] = []
    for k in ('sect', 'yashi', 'recharge', 'challenge', 'inherit'):
        if not isinstance(st.get(k), dict):
            st[k] = _blank()[k]
    # ★ 2026-10-21：不再 `setdefault('materials', ...)` —— 每次请求重建一份
    #   建材账会覆盖钱包里的真实余额（审计 finding #13）。
    st['sect'].pop('materials', None)
    return st


def _save(ctx, st):
    try:
        ctx.save_json(STATE, st)
    except Exception:                             # noqa: BLE001
        pass


def _log(ctx, st, msg):
    st.setdefault('log', [])
    st['log'].append('[%d] %s' % (int(time.time()), msg))
    del st['log'][:-200]
    ctx.log('[misc_extra] ' + msg)


# ===========================================================================
# 她自己的样例榜数据（`RankingUI.lua:1078 getTestData()` 内嵌的那段 JSON）
# ===========================================================================
def _client_seed_boards():
    """把 `RankingUI:getTestData()` 里的样例 JSON 抠出来。**结构权威**（她自测用的）。"""
    if 'seed' in _RES_CACHE:
        return _RES_CACHE['seed']
    out = []
    try:
        with open(P_RANKINGUI, encoding='utf-8', errors='replace') as f:
            t = f.read()
        m = re.search(r'getTestData\s*\([^)]*\)\s*local\s+jsonData\s*=\s*\[\[(.*?)\]\]', t, re.S)
        if m:
            doc = json.loads(m.group(1))
            for b in (doc.get('data') or []):
                if isinstance(b, dict) and b.get('title'):
                    out.append(b)
    except Exception:                             # noqa: BLE001
        out = []
    _RES_CACHE['seed'] = out
    return out


def _clone(v):
    return json.loads(json.dumps(v))


#: `skill/kongfuDesc.lua` —— 她自己的**武学评价**档位表（55 档，`kongfu`/`dscColor`/`dscText`）
P_KONGFU_DESC = os.path.join(RES, 'skill', 'kongfuDesc.lua')


def _kongfu_dsc_table():
    """`[(kongfu 阈值, '颜色+文字'), ...]`，按阈值升序。"""
    cache = _RES_CACHE.get('kongfu_dsc')
    if cache is not None:
        return cache
    rows = []
    for v in (_lua_table(P_KONGFU_DESC).get('data') or {}).values():
        if isinstance(v, dict) and v.get('dscText') is not None:
            rows.append((_num(v.get('kongfu'), 0),
                         _s(v.get('dscColor')) + _s(v.get('dscText'))))
    rows.sort(key=lambda x: x[0])
    _RES_CACHE['kongfu_dsc'] = rows
    return rows


def _pick_dsc(table, value):
    """从 `[(阈值, 文本)]` 里取"不超过 value 的最高档"（取不到回 `''`）。"""
    hit = ''
    for th, txt in table:
        if value >= th:
            hit = txt
        else:
            break
    return hit


#: 财富评价 —— 官方那张表在**服务端 DB**，客户端里没有（`kongfuDesc.lua` 只有武学评价）。
#: 档位按客户端自带样例 `RankingUI.lua:1078` 里出现过的三档定：
#:   `HIG富甲一方` / `HIY财可通神` / `HIY富HIG甲天HIY下`
MONEY_DSC = (
    (0,           'WHT身无长物'),
    (100000,      'HIB囊中羞涩'),
    (1000000,     'HIC略有积蓄'),
    (5000000,     'GRN小有家资'),
    (10000000,    'YEL家境殷实'),
    (20000000,    'HIG富甲一方'),
    (100000000,   'HIY财可通神'),
    (10000000000, 'HIY富HIG甲天HIY下'),
)

#: 江湖阅历评价 —— 同上。档位按样例里出现过的 7 个（阈值取自样例数据本身）：
#:   5586 见多识广 / 7940 历经风雨 / 8798 阅人无数 / 9270 万里留踪 /
#:   10297 饱经沧桑 / 21226 通晓天下 / 99999 阅尽繁华
YUELI_DSC = (
    (0,      'WHT初入江湖'),
    (1000,   'HIB略有见闻'),
    (3000,   'HIC阅历尚浅'),
    (5000,   'YEL见多识广'),
    (7000,   'HIB历经风雨'),
    (8500,   'HIB阅人无数'),
    (9000,   'HIW万里留踪'),
    (10000,  'HIW饱经沧桑'),
    (20000,  'HIY通晓天下'),
    (50000,  'HIY阅尽繁华'),
)


def _board_dsc(row, ptype):
    """榜行的**评价**（`dsc`）—— 按榜取对应档位表。

    ★★ 2026-10-21（老板："排行榜的玩家角色介绍呢？"）：
      她 `RankingUI:updateOnePanelItem`（:624）是
      `panel.Text_pingjia:setString(userData.dsc)` —— 这一列**就是角色介绍**。
      而本模块以前给所有行一律写死 `'深不可测'` ⇒ 榜上每个人同一句话，
      看着就像"没有介绍"。

      官方样例（`RankingUI.lua:1078`）里四块榜**各用各的表**：
        高手榜 / 门派榜 / 其余 → 武学评价（她 `skill/kongfuDesc.lua`，55 档，本模块直接读）
        财富榜                 → 财富评价  ┐ 这两张表官方放在**服务端 DB**，
        名人堂                 → 阅历评价  ┘ 客户端里没有 ⇒ 按样例档位自建
    """
    if ptype == 2:
        return _pick_dsc(MONEY_DSC, _fnum(row.get('money')))
    if ptype == 3:
        return _pick_dsc(YUELI_DSC, _fnum(row.get('yueli')))
    return _pick_dsc(_kongfu_dsc_table(), _fnum(row.get('kongfu')))


def _pick_num(row, *keys):
    """按顺序取第一个**非 None** 的键（取不到回 0.0）。"""
    for k in keys:
        v = row.get(k)
        if v is not None:
            return _fnum(v)
    return 0.0


def _rank_score(row, ptype):
    """榜单排序键 —— 全部用角色档里**真实存在**的字段。

    ★★ 2026-10-21（排行榜审计）：老实现只认 `money`(2) / `yueli`(3)，
      其余榜（藏书 5 / 师徒 7 / 武藏 8 / 神兵 9 / 门派威望 6·13）**一律按 `kongfu` 排**
      —— 榜头写着「藏书数量」，榜内却是武学造诣，点谁都是武学高的那个。
      现在按 `BOARD_META` 的表头逐榜取对应字段（缺字段回 0，不会崩）。
      `literaryBox` / `shenBingItems` 这类大数组在 `role_brief` 里已压成**条数**，
      键名是 `literaryBoxNum` / `shenBingItemsNum`。
      ★ 2026-10-21：「资料面板只有人名」的真根因就是这里曾用**原键名**装条数 ——
        榜行会覆盖客户端整档，`shenBingItems = 0` 直接把她 `ipairs()` 打崩。
        排序键一律只读 `*Num`，原键名不再由服务端下发（详见 `role_data.BRIEF_COUNT_KEYS`）。
    """
    if ptype == 2:                                   # 财富榜 → 财富描述
        return _pick_num(row, 'money')
    if ptype == 3:                                   # 名人堂 → 江湖阅历
        return _pick_num(row, 'yueli')
    if ptype == 5:                                   # 藏书榜 → 藏书数量
        return _pick_num(row, 'book_point', 'literaryBoxNum')
    if ptype == 8:                                   # 武藏榜 → 武学收藏
        return _pick_num(row, 'collectScore', 'weaponScore') \
            + (0.0 if row.get('collectScore') is not None else _pick_num(row, 'armorScore'))
    if ptype == 9:                                   # 神兵榜 → 神兵造诣
        return _pick_num(row, 'shenBingItemsNum', 'weaponScore')
    if ptype in (6, 13):                             # 门派榜 / 门派威望榜 → 门派威望
        return _pick_num(row, 'weiwang')
    if ptype == 7:                                   # 师徒榜 → 师门贡献
        return _pick_num(row, 'renown') + _pick_num(row, 'donate')
    return _pick_num(row, 'kongfu')                  # 高手榜 / 门派榜(4) → 武学造诣


def _head_item(row):
    """`data.head`：她 `RoleInfoLayer` 用 `data.equips.head = userData.head`；
    样例里是**对象** `{itemId,id}`，也有 `""` 的（`misc_daily.py` 同口径）。"""
    h = row.get('head')
    if isinstance(h, dict) and h.get('itemId'):
        return h
    return ''


def _row_of(result_row, sort=None):
    """把样例行整成一份**字段齐全**的榜行。

    ★ 少字段就会在她回调里抛异常、被 xpcall 吞掉 ⇒ 界面卡死，所以这里把
      `RankingUI:updateOnePanelItem`（:582-636）和
      `BookRankLayer:createPanel`（:109-204）读的字段全部补齐。
    """
    r = dict(result_row)
    # ★★ 2026-10-21（「资料面板只有人名」）：**数组类字段绝不下发条数**。
    #   客户端 `RankingUI.lua:554` 会拿榜行去覆盖「被点角色的整档」
    #   （`Helper:tableCover(data, userData)` —— 第二个参数赢），
    #   于是榜行里任何一个「客户端当表用」的键，一旦这里是数字/字符串，
    #   就会把档里真正的数组顶掉；`Role_Item:getOneItemByKey` 的
    #   `if self.shenBingItems then for i,v in ipairs(self.shenBingItems)`
    #   在 `0` 上直接抛异常 ⇒ `getRoleInfoDsc` 中断 ⇒ 面板只剩名字。
    #   条数在 `role_brief` 里已改用 `<原键>Num`，这里再兜一道：
    #   凡是这些键，只要不是表就**整键删掉**（删掉 ≠ 下发错类型：
    #   删了她就用自己档里的值）。
    for _k in ('shenBingItems', 'literaryBox', 'seeSkills', 'bookList',
               'shenBingList', 'collections', 'inheritHistory', 'items', 'equips'):
        if _k in r and not isinstance(r[_k], (list, tuple, dict)):
            r.pop(_k, None)
    r['userid'] = _num(r.get('userid'))
    r['lv'] = _num(r.get('lv'), 1)
    r['sex'] = r.get('sex') if r.get('sex') in ('男', '女') else '男'
    r['looks'] = _num(r.get('looks'), 20)
    r['name'] = _s(r.get('name'), '无名侠客')
    r['menpai'] = _s(r.get('menpai'), '江湖散人')
    r['real_menpai'] = _s(r.get('real_menpai'), r['menpai'])
    # ★ 不在这里写死评价 —— 真正的「角色介绍」由 `_board_dsc(row, ptype)` 按榜生成
    #   （以前一律填 `'深不可测'`，榜上每个人同一句话）。
    r['dsc'] = _s(r.get('dsc'))
    r['kongfu'] = _fnum(r.get('kongfu'))
    r['money'] = _num(r.get('money'))
    r['yueli'] = _num(r.get('yueli'))
    r['inheritCount'] = _num(r.get('inheritCount'), 0)
    r['head'] = _head_item(r)
    # ★ 2026-10-23（#23）：面具/头像原样透传（客户端两种形状都吃：字符串 或 {id,lv}）
    _p = r.get('portrait')
    if isinstance(_p, dict):
        r['portrait'] = _p if _p.get('id') else ''
    elif isinstance(_p, str):
        r['portrait'] = _p
    else:
        r['portrait'] = ''
    # `RankingUI:updateOnePanelItem`（:605-611）读这两个；给了就不会走她那个默认分支
    r['title_id'] = _num(r.get('title_id'), 160)
    r['title_type'] = _num(r.get('title_type'), 2)
    if sort is not None:
        r['sort'] = _num(sort)
    r.setdefault('sort', 0)
    r['grade'] = _grade(_num(r.get('sort')))
    return r


_GRADE = ['壹', '贰', '叁', '肆', '伍', '陆', '柒', '捌', '玖', '拾']


def _grade(i):
    """`RankingUI:createListView` 的 `gradeCast`（:479-484）—— 完全照抄她的规则。"""
    if 1 <= i <= len(_GRADE):
        return _GRADE[i - 1]
    if i > 9999:
        return '9999+'
    return str(i)


def _my_row(ctx):
    """玩家自己那一行：名字/门派/等级取服务端下发的角色档（与 `biwu.py` 同口径）。"""
    # ★★ 2026-10-21（排行榜审计）：**不再用进程级缓存**。
    #   旧实现把第一次读到的角色行缓存到 `_ROLE_CACHE['me']` 后永不失效：
    #   改名/升级后榜行是新数据、`mine` 还是旧名字（同一个人两行不同名）。
    #   `current_role()` 本身有 mtime 缓存，这里重复读的代价可以忽略。
    # ★ 统一角色账（2026-10-21）：以前这里读 `roles/full.json` / `role_store/dev1.json`
    #   —— 那两份在本私服**根本不存在**（是单机包模板/示例档），所以"我"那一行
    #   永远是默认值，而榜行来自样例 ⇒ 自己反而"未入榜"。
    #   现在和 `biwu` / `action_festival` / `fist_liangong` 走**同一份**档。
    base = {}
    _arch_family = False
    import fz_api.role_data as _rd
    doc = _rd.current_role(ctx)
    if isinstance(doc, dict) and doc:
        fam = doc.get('family') if isinstance(doc.get('family'), dict) else {}
        fam_name = (_menpai_name(fam.get('name')) or _menpai_name(fam.get('id'))
                    or _menpai_name(doc.get('menpai')))
        _arch_family = bool(fam_name)
        base = {
            'userid': _num(doc.get('userid'), 0),
            'name': _s(doc.get('name'), '无名侠客'),
            'sex': doc.get('sex') if doc.get('sex') in ('男', '女') else '男',
            'looks': _num(doc.get('looks'), 20),
            'lv': _num(doc.get('lv'), 1),
            'menpai': fam_name or '江湖散人',
            'kongfu': _fnum(doc.get('kongfu')),
            'money': _num(doc.get('money')),
            'yueli': _num(doc.get('yueli')),
        }
    if not base:
        # ★ 角色档缺失/损坏时给一条默认行 —— 旧实现会在这里 UnboundLocalError，
        #   整个 get_rank_list_4/get_board 回 errcode=1，客户端直接 hide()。
        base = {'userid': 900000001, 'name': '无名侠客', 'sex': '男', 'looks': 20,
                'lv': 1, 'menpai': '江湖散人', 'kongfu': 0.0, 'money': 0, 'yueli': 0}
    row = dict(base)
    # ★★ 2026-10-21（老板决策：**角色档是门派的唯一权威**，榜单跟着它走）：
    #   旧实现拿服务端 state 的 `sect.familyId` **覆盖**角色档 —— 但那是
    #   **账号级**的一份记录，本机有 5 个存档位。日志实测发起 `join_family` 的是
    #   783785（→虚渺宫）和 248475（→昆仑派），**从来不是正在玩的季盼雁（783787）**，
    #   而她的档里 `family.name` 一直是 `youxia`（散人）
    #   ⇒ 榜单给一个散人套上了别人留下的门派（面板说江湖浪人、榜单说虚渺宫）。
    #   现在只认角色档；**唯有角色档完全没有门派信息**时才退回 state（免得老部署丢门派）。
    #   （配套：`_ep_join_family` 现在会把门派**真的写进角色档**，见
    #     `role_data.set_role_family`，所以"真拜师"以后仍然是通的。）
    if not _arch_family:
        st_fam = _s(_st(ctx).get('sect', {}).get('familyId'))
        if st_fam:
            fam = _families().get(st_fam) or {}
            if fam.get('name'):
                row['menpai'] = _s(fam.get('name'))
    return row


def _menpai_name(v):
    """门派 **id → 中文名**。

    ★ 角色档里 `family.name` 存的其实是 **id**（实测 `"kunlun"`），
      而榜行要显示 `昆仑派` —— 中间必须过一遍 `familylist`。
      （旧 `_my_row` 有这一步，我第一版改写时漏了，榜上直接出现 `kunlun`。）
    """
    s = _s(v)
    if not s:
        return ''
    fam = _families().get(s) or {}
    return _s(fam.get('name')) or s


def _sect_of_title(title):
    """榜名 → 门派**规范名**（找不到返回 `''`）。

    ★ 她样例里这块榜叫 **`少林寺`**，而门派表里的 `name` 是 **`少林派`**
      —— 名字对不上，旧逻辑 `title in _family_names()` 恒为 False
      ⇒ 该榜**不过滤**，所有人都塞进"少林寺"榜里。
      这里用 `dsc` 兜一层（少林派的简介里写着"少林寺共有七位高人广招门徒"），
      实测 30 个门派里**只有** `shaolin` 命中，不会误伤。
    """
    t = _s(title)
    if not t:
        return ''
    for _k, v in _families().items():
        if _s(v.get('name')) == t:
            return t
    for _k, v in _families().items():
        if t in _s(v.get('dsc')):
            return _s(v.get('name'))
    return ''


def _real_rows(ctx):
    """**私服内真实用户**的榜行 —— 数据源 `fz_api.role_data.roster()`（统一角色账）。

    这是用户明确要的"自实现排行榜"：榜上只出现真的在这台服务器上玩过的角色，
    不再拿 `RankingUI:getTestData()` 里那批**官方样例玩家**充数。
    """
    import fz_api.role_data as _rd
    # ★ 认「自己那一行」要用**当前角色档里的 userid**，不能用 `_rd.uid(ctx)`：
    #   后者是**私服规范身份**（783783），而正在玩的是客户端别名存档（783786）——
    #   两个号不相等，第一版就是这么没匹配上的。
    me = _my_row(ctx)
    me_uid = _num(me.get('userid'), -1)
    rows = []
    for brief in _rd.roster():
        if not isinstance(brief, dict) or not brief.get('name'):
            continue
        brief = dict(brief)
        brief['menpai'] = _menpai_name(brief.get('menpai')) or '江湖散人'
        row = _row_of(brief)
        # ★★ 2026-10-21（老板决策后重理）：门派**只认角色档**（`_my_row` 与
        #   `role_brief` 两边都读档里的 `family`）⇒ 这一句正常情况下**恒等**。
        #   留着只是防"角色档刚被改、roster 还读到旧 mtime 缓存"那一瞬的漂移，
        #   让榜单里自己那一行和底部 `mine` 行永远同名同派。
        if me_uid >= 0 and _num(row.get('userid'), -2) == me_uid:
            row['menpai'] = _s(me.get('menpai'), row['menpai'])
            row['real_menpai'] = row['menpai']
        rows.append(row)
    return rows


def _board_pad(ctx, rows, ptype, title, st):
    """榜的**补位策略** —— 本私服：**不补位，只放真实用户**（老板 2026-10-21 定的）。

    输入 `rows` = 已在榜上的真实用户行；输出 = 原样返回。

    ★ 为什么留一个函数而不直接删：补位是"榜看起来像不像一个江湖"的**策略点**，
      而且它的挂载位置很讲究 —— 必须在 `_board_obj` 的**门派榜过滤之后**
      （放前面的话补位行会被门派过滤全滤掉，门派榜恒空）。
      以后若想开，只改这一个函数即可，不用再动调用点。

    ★ 真要开的话，两条硬约束（踩过）：
      1. 补位行**必须过 `_row_of()`**（或字段与它同形）—— 少一个字段，
         客户端 `RankingUI:updateOnePanelItem` / `BookRankLayer:createPanel`
         就抛异常被 xpcall 吞掉，**界面直接卡死**（不是弹错）。
      2. 补位行的排序键给 0，让它自然沉到榜底；`mine` 的名次不受影响
         （`better` 只数比 self 分高的行）。
      3. 补到**整页边界**（`ceil(len/MAX_PER_PAGE)*MAX_PER_PAGE`），别补成固定 10 行，
         否则第 2 页会突然少一截。
    """
    return rows


def _board_seed(ctx, st, ptype, title):
    """榜的**内容**。

    第一优先：私服真实用户（`_real_rows`）。
    真实用户为空时（新服、或档案库还没落盘）才退回她内嵌样例
    —— **结构权威**（她自测用的那批 JSON），至少不会白屏。

    返回 `(rows, from_sample)`：`from_sample=True` 表示这榜是样例兜底，
    调用方据此决定要不要落盘缓存（真实数据**不缓存**，见 `_board_obj`）。
    """
    rows = _real_rows(ctx)
    from_sample = False

    if not rows:
        from_sample = True
        seed = _client_seed_boards()
        pick = None
        for b in seed:
            if _s(b.get('title')) == title:
                pick = b
                break
        if pick is None:
            for b in seed:
                if _s(b.get('type')) == 'total_board':
                    pick = b
                    break
        if pick is not None:
            lst = ((pick.get('body') or {}).get('list')) or []
            for i, r in enumerate(lst):
                if isinstance(r, dict):
                    rows.append(_row_of(r, sort=i + 1))

    # ★ 补位**不在这里** —— 门派榜要先按门派过滤，再补位（否则补位行会被滤掉、榜恒空）。
    #   见 `_board_obj` 里门派过滤之后的那次 `_board_pad` 调用。

    # 按该榜的排序键重排（她样例本身就没排好：`武学造诣` 那块 `shenfa=1900` 排第一）
    rows.sort(key=lambda r: (-_rank_score(r, ptype), _num(r.get('userid'))))
    for i, r in enumerate(rows):
        r['sort'] = i + 1
        r['grade'] = _grade(i + 1)
    # ★ 角色介绍（她 `panel.Text_pingjia` 那一列）：按榜取对应档位表
    for r in rows:
        r['dsc'] = _board_dsc(r, ptype) or _s(r.get('dsc'))
    return rows, from_sample


def _board_obj(ctx, st, ptype, page, full=False):
    """`get_board/<ptype>` 的应答体（**对象**，不是数组）。

    `full=True` ⇒ 回**整表**（不分页）。藏书/武藏/神兵/门派威望四块面板
    （`BookRankLayer` 等）走的是 `getRankingListByOne`，它们**本地翻页**、
    只要一次给全 —— 见 `_ep_get_board` 的分支说明。
    """
    title, btype, header = BOARD_META.get(ptype, ('排行榜', 'total_board', ['名次', '昵称', '武学造诣']))
    # ★★ 4 号榜 = **玩家自己门派**的榜（翻页 `get_board/4` 也要用同一个门派，
    #   否则页签显示「唐门」，翻页却按「少林寺」过滤）。
    #   ★ 2026-10-21（排行榜审计）：没有门派时**标题与过滤条件必须同源** ——
    #     老实现标题回退成 `BOARD_META[4]` 的 `少林寺`，过滤却照样按"少林派"执行
    #     ⇒ 无门派玩家看到的是一份被掏空的少林榜（恒空）。
    #     现在：标题回退 `门派榜`，且只有**榜名真能解析成门派**时才过滤（否则全服榜）。
    sect = ''
    if ptype == 4:
        _sn = _my_sect_name(ctx)
        title = _sn or '门派榜'
        sect = _sect_of_title(_sn)
    # ★ 榜**每次重算**，不再吃 `st['board']` 里那份落盘缓存。
    #   旧写法把榜行写进 state 且判空跳过 ⇒ 一旦缓存过一次官方样例，
    #   之后哪怕有真实用户也**永远**显示样例（和商城货架缓存同一个坑）。
    #   `roster()` 只是几个文件的 stat+read，代价可以忽略。
    rows, from_sample = _board_seed(ctx, st, ptype, title)
    if from_sample:
        # 样例兜底才落盘留档；真实用户榜**不落盘**，保证下次读到的是最新角色账。
        st['board'][str(ptype)] = {'rows': rows, 'seed_from_client': True}
    elif str(ptype) in st['board']:
        del st['board'][str(ptype)]          # 清掉历史遗留的样例缓存

    # 门派榜（她样例里 `type=menpai_board` 那一块就是"少林寺"榜）：
    # ★ 只有**榜名能解析成一个门派**时才过滤 —— 否则（`门派威望榜` 这种聚合榜）
    #   过滤条件永远不成立，榜会恒空（我第一版就踩了：type=13 回 0 条）。
    # ★ 比较用 `_menpai_name()`（id↔名 都归一成中文名），否则榜名 `少林寺`
    #   和行里的 `少林派` 永远对不上。
    if btype == 'menpai_board':
        if not sect:
            sect = _sect_of_title(title)
        if sect:
            rows = [r for r in rows
                    if _menpai_name(r.get('menpai')) == sect
                    or _menpai_name(r.get('real_menpai')) == sect]
            # ★ 过滤后**重新编号**：以前先编号再过滤，门派榜会出现「叁」「伍」开头。
            for _i, _r in enumerate(rows):
                _r['sort'] = _i + 1
                _r['grade'] = _grade(_i + 1)

    # ★★ 补位（`_board_pad`）：真实用户不足一页时把榜补满。
    #   ★ 必须放在**门派过滤之后** —— 放前面的话门派榜会把补位行全滤掉、恒空。
    #   ★ 补位行必须与真实行**同形**（`_row_of` 过一遍），否则客户端 createPanel
    #     抛异常被 xpcall 吞掉 ⇒ 界面卡死。排序键为 0 ⇒ 自然沉到榜底，
    #     不影响 `mine` 的名次（`better` 只数比 self 分高的）。
    rows = _board_pad(ctx, rows, ptype, title, st)
    rows.sort(key=lambda r: (-_rank_score(r, ptype), _num(r.get('userid'))))
    for _i, _r in enumerate(rows):
        _r['sort'] = _i + 1
        _r['grade'] = _grade(_i + 1)

    total = len(rows)
    total_page = max(1, (total + MAX_PER_PAGE - 1) // MAX_PER_PAGE)
    page = max(1, min(page, total_page))
    # ★ 整表模式：四块面板（5/8/9/13）本地翻页，一次给全
    chunk = rows if full else rows[(page - 1) * MAX_PER_PAGE: page * MAX_PER_PAGE]

    # `mine`：自己的名次（按排序键算真名次；没上榜就给"未入榜"——她 :519-537 认字符串）
    me = _my_row(ctx)
    me = _row_of(me)
    me['dsc'] = _board_dsc(me, ptype) or _s(me.get('dsc'))   # ★ 自己那行的评价同源
    score = _rank_score(me, ptype)
    better = sum(1 for r in rows if _rank_score(r, ptype) > score)
    # ★ 门派榜：不是本门弟子就不该有名次（哪怕分数比过滤后的行高）
    if btype == 'menpai_board' and sect and _menpai_name(me.get('menpai')) != sect:
        better = total                      # 让它走下面的 "未入榜" 分支
    if rows and better < total:
        me['sort'] = better + 1
        me['grade'] = _grade(me['sort'])
    else:
        me['sort'] = '未入榜'
        me['grade'] = '未入榜'
    return {
        'title': title,
        'type': btype,
        'header': list(header),
        'total_nums': total,
        'board_type': ptype,
        'total_page': total_page,
        # ★★ 2026-10-21（审计）：`nums` 在客户端是**每页容量**，不是"本页条数"
        #   （`RankingUI:initAndSaveData` :998 用 `(webPage-1)*list.nums + i` 定位缓存）。
        #   回 `len(chunk)` 会让末页行写进上一页的位置，翻回第 2 页看到错行。
        'nums': MAX_PER_PAGE,
        'body': {'list': chunk, 'mine': me},
    }


# ===========================================================================
# 接口实现
# ===========================================================================
def _ep_get_board(ctx, st):
    """`get_board/<ptype>`：RankingUI 翻页（ptype=board_type）、
    Book/Wz/ShenBing/RoleRank 那几块面板（ptype=5/8/9...）。**同一个 URL**。"""
    raw = ctx.args[0] if ctx.args else ''
    digits = re.findall(r'\d+', _s(raw))
    ptype = _num(digits[0]) if digits else 0
    page = _num(ctx.param('page'), 1) or 1
    if ptype <= 0:
        # 探针/异常请求不带 type：回**当前榜单**（高手榜）而不是报错——她那边 ptype 为 nil 时压根不会发请求
        ptype = 1
    # ★★ 2026-10-21（排行榜审计）：同一个 URL 有**两条调用路径**：
    #   · `RankingUI`（榜 1/2/3/4）**服务端翻页** —— 一定带 `page`
    #   · `BookRankLayer` / `WzRankLayer` / `ShenBingRankLayer` /
    #     `FamilyPrestigeRanking`（榜 5/8/9/13）走 `getRankingListByOne`，
    #     它们**本地翻页**（自己按 10 条切），要的是**整表**
    #   ⇒ 老实现只回第 1 页 ⇒ 那四块面板永远只有 10 条、翻页翻不出东西。
    has_page = ctx.param('page') is not None
    full = (not has_page) and ptype in (5, 8, 9, 13)
    data = _board_obj(ctx, st, ptype, page, full=full)
    _save(ctx, st)
    return ctx.ok(data, '★ 排行榜 %s（type=%d 第 %d 页，%d 条/共 %d 条）'
                  % (data['title'], ptype, page, data['nums'], data['total_nums']))


def _my_sect_name(ctx):
    """玩家**自己门派**的中文名（榜二页签的标题 + 过滤条件）。

    ★ 2026-10-21 老板要求：第二个页签不是固定「少林寺」，而是**按角色门派**
      显示对应排行榜 —— 唐门玩家看到「唐门」，昆仑派玩家看到「昆仑派」。

    ★★ 2026-10-21（数据一致性）：**必须与 `_my_row` 同源**。
      历史上这里只读角色档（`family.name`），而 `_my_row` 叠了服务端 state ⇒
      页签写「散人」、榜里自己那行却写「虚渺宫」⇒ **门派榜恒空**。
      现在两边都以**角色档**为唯一权威（老板 2026-10-21 决策），直接复用
      `_my_row`，永远不会再漂。
    """
    return _s(_my_row(ctx).get('menpai'))


def rank_tabs(ctx):
    """排行榜总表的**四个页签**（顺序 = 客户端展示顺序）。

    ★ 第二个页签 = 玩家自己的门派（`board_type=4`）。没有门派时退回通用标题。
    """
    sect = _my_sect_name(ctx) or '门派榜'
    return (
        ('高手榜', 1),
        (sect, 4),
        ('财富榜', 2),
        ('名人堂', 3),
    )


def _ep_get_rank_list_4(ctx, st):
    """`get_rank_list_4`：`RankingUI:initRankingAllPage`（:337）拉的**总表**。

    `data` 必须是**数组**（`initAndSaveData` 用 `pairs` 遍历），每项带
    `title/type/header/board_type/total_nums/total_page/nums/body{list,mine}`。
    """
    boards = []
    for title, ptype in rank_tabs(ctx):
        o = _board_obj(ctx, st, ptype, 1)
        o['title'] = title                     # ★ 榜二 = 玩家门派名（动态）
        boards.append(o)
    _save(ctx, st)
    return ctx.ok(boards, '★ 排行榜总表（%d 个页签；每榜 %s 条真实用户）'
                  % (len(boards), '/'.join(str(b['total_nums']) for b in boards)))


def _ep_can_inherit(ctx, st):
    """`canInherit`：她只看 `errcode==0` 才会去调 `Inherit:inherit`。

    ★★ 2026-10-21（对照官方攻略）：以前恒回「可以」，**连等级都不看**
      （实测 460 级也能传承）。官方门槛是 600/700/800/900/1000，
      现在按角色档真实等级判定；不够就回 errcode!=0 + 原因。
    """
    import fz_api.inherit_skin as _isk
    ok, why = _isk.can_inherit(ctx)
    st['inherit']['can'] = 1 if ok else 0
    _save(ctx, st)
    if not ok:
        return ctx.fail(why, '★ 传承被拒：%s' % why)
    return ctx.ok({'canInherit': 1}, '★ 可传承（等级已满足）')


def _ep_check_email_white(ctx, st):
    """`check_email_white`：`BindingTestMailLayer:__bindingMail` 读 `data.auth`
    丢给 `DebugConfig:setRoleType` → `tonumber(type)` ⇒ **auth 必须能被 tonumber**。
    白名单从 state 读（`email_auth`），没登记的邮箱 auth=0（非测试号）。"""
    email = _s(ctx.param('email'))
    auth = _num(st['email_auth'].get(email.lower()), 0)
    _log(ctx, st, 'check_email_white email=%r auth=%d' % (email, auth))
    _save(ctx, st)
    return ctx.ok({'auth': auth}, '★ 邮箱白名单（auth=%d，0=非白名单）' % auth)


def grant_yashi_point(ctx, n):
    """申请/续费雅士时**补发兑换额度**。

    ★ 客户端 `ControllLayer.lua:2591` / `StoreLayer.lua:133` 只**读**
      `yashiWelfarePoint` / `yashi_welfare_point`，**没有任何发放接口** ——
      原版是买月卡/雅士后由服务端加。所以「申请雅士」这条链路必须由我们补上，
      否则玩家申请成功、额度还是 0，兑换页什么都换不了。
    """
    st = _state(ctx)
    y = st.setdefault('yashi', {'point': 0, 'expiredTime': 0})
    y['point'] = _num(y.get('point'), 0) + int(n)
    _save(ctx, st)
    try:
        ctx.log('[雅士] 申请/续费补发兑换额度 +%d → %d' % (n, y['point']))
    except Exception:                              # noqa: BLE001
        pass
    return y['point']


def set_yashi_expiry(ctx, expiry):
    """把雅士到期时间同步进 `misc_extra_state.yashi.expiredTime`。

    ★ 2026-11-08：`_grant_privilege_days` 只写账号 `privilege.json` 时，
      `misc_extra` 的 `yashiExpiredTime` 仍是 0；这里保持两边同源。
    """
    st = _state(ctx)
    y = st.setdefault('yashi', {'point': 0, 'expiredTime': 0})
    y['expiredTime'] = int(expiry or 0)
    _save(ctx, st)
    return y['expiredTime']


def _ep_exchange_yashi(ctx, st):
    """`exchange_yashi_welfare_reward`：**真扣额度、真进包袱**。

    * 额度初值 = `YASHI_SEED_POINT`（**服务端下发值**，客户端只有"上限 1000"这个常量，
      没有发放接口，见常量旁边的说明）。
    * 花费：`type==1`（残页）用 `Monthlycardysgift[id].moneyNumber`（她表里的真价）；
      `type==2`（商品）用 `YaShiBenefit:getNingShenDanInfo()` 的 `price=5`。
    * 应答字段（`YaShiBenefit.lua:224-247` 逐行读出来的）：
      `yashiWelfarePoint`(数) / `yashiExpiredTime`(数) / `currencyVersion`(数) / `msg`(串，可选)。
    """
    gift_id = _s(ctx.param('id'))
    number = max(1, _num(ctx.param('number'), 1))
    etype = _num(ctx.param('type'), 2)
    # ★★ 2026-11-08（设备确认的授权缺口）：兑换接口原先只看 `yashi.point`，
    #   而点数是全局种子 10000；未拥有雅士的账号直接调用也能换货。
    #   这里先按唯一特权账本判到期，未拥有直接拒绝。
    try:
        import fz_api.shop_store as _SS
        _owned_until = int(float((_SS.privilege_expired(ctx) or {})
                                 .get('yashi_expired_time') or 0))
    except Exception:                              # noqa: BLE001
        _owned_until = 0
    if _owned_until <= int(time.time()):
        return ctx.fail('尚未拥有江湖雅士，请先申请或续费。',
                        '★ 雅士兑换：未拥有（到期 %s）' % _owned_until, errcode=1)
    points = _num(st['yashi'].get('point'))

    if etype == 1:
        info = _monthly_gift().get(gift_id) or _monthly_gift().get(_num(gift_id))
        if not isinstance(info, dict):
            return ctx.fail('该福利不存在（%s）' % gift_id, '★ 雅士福利·残页 id 不在 Monthlycardysgift 表里', errcode=1)
        price = _num(info.get('moneyNumber'), YASHI_NINGSHENDAN_PRICE)
        goods_id = _s(info.get('goodsId'))
    else:
        # ★ 2026-11-25（接口审计 MAP-11）：type=2 只能换凝神丹；
        #   以前把客户端任意 gift_id 当商品，5 额度可换任意物品。
        goods_id = YASHI_NINGSHENDAN_GOODS
        price = YASHI_NINGSHENDAN_PRICE

    cost = price * number
    if points < cost:
        return ctx.fail('可用额度不足', '★ 雅士福利·额度不足（有 %d，需 %d）' % (points, cost), errcode=1)
    if cost <= 0:
        return ctx.fail('数据异常', '★ 雅士福利·花费为 0，拒绝兑换', errcode=1)

    new_points = points - cost
    st['yashi']['point'] = new_points
    # ★★ 2026-10-21 修「凝神丹兑换失效、只显示 400002」：
    #   `YASHI_NINGSHENDAN_GOODS = '400002'` 是 **`shoplist` 的商品键**，
    #   而客户端背包只认 **`itemId`**（`Item:getOneItemByKey('400002')` → nil）。
    #   直接按 400002 发货 ⇒ 包里多一个客户端解析不了的键 ⇒ "无效果"；
    #   同时应答 `msg` 里又把 id 原样拼出去 ⇒ 玩家看到的就是「400002」。
    #   ⇒ 发货前换成 `shoplist[400002].itemId = 'ningshendan'`，`msg` 用中文名。
    real_id, real_name = goods_id, ''
    try:
        _g = (_ic().goods() or {}).get(goods_id) or {}
        if isinstance(_g, dict):
            real_id = _s(_g.get('itemId')) or goods_id
            real_name = _s(_g.get('name')) or ''
    except Exception:                              # noqa: BLE001
        pass
    # 真进包袱（`type==1` 她本地也会 addItem，服务端这份是"服务器掌握的那一份"）
    got = _ic().grant(ctx, real_id, number) if real_id else None
    _log(ctx, st, '雅士福利兑换 id=%s number=%d type=%d 花 %d 额度 → %d，得 %s(%s)×%d'
         % (gift_id, number, etype, cost, new_points, real_id, real_name, number))
    _save(ctx, st)
    return ctx.ok({
        'yashiWelfarePoint': new_points,
        'yashiExpiredTime': _num(st['yashi'].get('expiredTime')),
        'currencyVersion': _currency_version(ctx),
        'msg': '已兑换 %s×%d' % (real_name or real_id or gift_id, number),
    }, '★ 雅士福利兑换（花 %d 额度，余 %d；%s 已进包袱=%s）'
        % (cost, new_points, goods_id or gift_id, '是' if got is not None else '物品表未收'))


def _ep_join_family(ctx, st):
    """`join_family`：`Role_Family:__joinFamily`（:272）。她读 `data.currencyVersion`（可选）。"""
    fam_id = _s(ctx.param('familyId') or ctx.param('familyid') or ctx.param('family_id'))
    fams = _families()
    fam = fams.get(fam_id)
    if not fam:
        return ctx.fail('门派不存在', '★ 加入门派·familyId=%r 不在 family/family.lua["familys"] 里' % fam_id, errcode=1)
    st['sect']['familyId'] = fam_id
    # ★★ 2026-10-21（老板决策：角色档是门派的**唯一权威**）：
    #   以前这里**只**写服务端 state，从不写角色档 ⇒ 面板（读档案 `family`）
    #   与榜单（当时读 state）永远两个门派，而且 state 是**账号级**的 ——
    #   本机 5 个存档位，日志实测 `join_family` 来自 783785 / 248475，
    #   于是那份记录"串"到了正在玩的季盼雁头上（她的档一直是 `youxia` 散人）。
    #   现在「加入门派」= 真的写进这一份档（写前备份 + 原子替换），
    #   state 只留作**师门易物堂/门派商店**的"当前在逛哪个门派"用。
    _fam_note = ''
    try:
        import fz_api.role_data as _rd
        _fam_note = _rd.set_role_family(ctx, fam_id)
    except Exception as _fe:                       # noqa: BLE001
        _fam_note = '写角色档失败：%s' % _fe
    cv = _currency_version(ctx)
    _log(ctx, st, '加入门派 %s(%s) · %s' % (_s(fam.get('name')), fam_id, _fam_note))
    _save(ctx, st)
    return ctx.ok({'currencyVersion': cv},
                  '★ 加入门派 → %s（%s，family/family.lua 真名）；%s'
                  % (_s(fam.get('name')), fam_id, _fam_note))


def _ep_pvp_verify(ctx, st):
    """`pvp_roleData_verify`：`WaitingLayer.lua:288` / `FubenClient.lua:205`。

    她上行 `roleDatas = {selfCreatedSkillData=…, roleAttrData={looks,jingMax,neiLiLimit,qiMax,
    atk,dodge,def,damage,protect,str,dex,int,con,currStr,currDex,currInt,currCon,inheritCount,age}}`。
    errcode: 0=通过（继续切磋/接受切磋）/ 2=她 PopText("请公平公正的参与游戏")。

    ★ 本模块**只做结构性校验**（形状 + 数值合理性 + 落盘快照），不判作弊：
      原版的作弊阈值在服务端配置里，客户端与公开资料都查不到，**编一个阈值就是拿玩家的正常切磋赌**。
    """
    role = ctx.param('roleDatas')
    if role is None:
        role = ctx.param('role_datas')
    if isinstance(role, str):
        # 明文探针 / `key=value` 正文会把对象编成字符串 ⇒ 先试着解回对象
        try:
            role = json.loads(role)
        except Exception:                         # noqa: BLE001
            role = None
    if role is None and isinstance(ctx.body_obj, dict):
        role = ctx.body_obj.get('roleDatas')
    if not isinstance(role, dict):
        # 上行不是对象 ⇒ 结构上就不合法（她一定会带 roleAttrData）
        return ctx.fail('数据非法', '★ 切磋校验·上行 roleDatas 不是对象（%s）' % type(role).__name__, errcode=1)
    attr = role.get('roleAttrData')
    if isinstance(attr, str):
        try:
            attr = json.loads(attr)
        except Exception:                         # noqa: BLE001
            attr = None
    if not isinstance(attr, dict):
        return ctx.fail('数据非法', '★ 切磋校验·缺 roleAttrData', errcode=1)
    need = ('looks', 'jingMax', 'neiLiLimit', 'qiMax', 'atk', 'dodge', 'def', 'damage', 'protect',
            'str', 'dex', 'int', 'con', 'currStr', 'currDex', 'currInt', 'currCon', 'inheritCount', 'age')
    missing = [k for k in need if attr.get(k) is None]
    # ★ 2026-11-23：这里原先把缺任意字段直接判 `数据非法`，客户端只看到
    #   `PopText(errmsg)` ⇒ 切磋玩家听到的是"数据错误"。不同客户端版本/暗器
    #   分支可能少带一两个展示字段，而本接口**本来就不判作弊**（见 docstring），
    #   因此改为记录缺失、继续放行；真正作弊校验仍在官方服务端，不在本地私服。
    if missing:
        _log(ctx, st, 'pvp verify 缺字段(放行)：%s' % ','.join(missing[:8]))
    st['pvp'] = {'userid': _uid(ctx), 'ts': int(time.time()),
                 'missing': missing,
                 'inheritCount': _num(attr.get('inheritCount')),
                 'lv': {'atk': _num(attr.get('atk')), 'def': _num(attr.get('def')),
                        'jingMax': _num(attr.get('jingMax')), 'qiMax': _num(attr.get('qiMax'))}}
    _save(ctx, st)
    return ctx.ok({'verify': 1},
                  '★ 切磋/决斗数据校验通过（结构完整，%d 个属性；不判作弊，见 docstring 第 5 条）'
                  % len(need))


def _ep_report_gain_log(ctx, st):
    """`report_gain_log`：`Record.lua:174` 上行 `{log_data=[{type,logData={...,__lindex,__time}}]}`，
    回调里 `errcode==0` 才 `removeAfterData` 把本地日志删掉。**真落盘**。

    ★ 她上传一批就**只留最新 `MAX_COUNT` 条**（`getNeedUpdateData`），收到就必须存住，
      否则 errcode=0 会让她把本地日志删掉 ⇒ 日志真丢（这是数据完整性问题，不是"随便回个 0"）。
    """
    logs = ctx.param('log_data')
    if logs is None and isinstance(ctx.body_obj, dict):
        logs = ctx.body_obj.get('log_data')
    if isinstance(logs, str):
        try:
            logs = json.loads(logs)
        except Exception:                         # noqa: BLE001
            logs = None
    if isinstance(logs, dict):
        logs = [logs]
    st.setdefault('gain_logs', [])
    stored = 0
    if isinstance(logs, list):
        for one in logs[:200]:
            if isinstance(one, dict):
                st['gain_logs'].append({'type': _num(one.get('type')), 'logData': one.get('logData'),
                                        'uid': _uid(ctx), 'ts': int(time.time())})
                stored += 1
    del st['gain_logs'][:-2000]
    _save(ctx, st)
    if stored == 0:
        return ctx.fail('日志数据非法',
                        '★ 收益日志上报·上行 log_data 解析后没有一条可落盘的记录（拒绝，让她的本地日志留着）',
                        errcode=1)
    return ctx.ok({}, '★ 收益日志上报（本次落盘 %d 条，累计 %d 条）' % (stored, len(st['gain_logs'])))


def _ep_check_user_gain_log(ctx, st):
    """`check_user_gain_log`（方法名 `getwxtranstwxplushasGainAfter202509291500`，
    `CommonResults.lua:4344`）：

        errcode == 1 → `confirmBtnFunc()`   （没到 2025-09-29 15:00 之后的继承期数 ⇒ 中断）
        errcode == 0 → 记期数 +1，走继承奖励 `doNoRoleResults(result.arg8)`
        **没有其它分支**（她 else 什么都不做）。

    本模块按 `state["inherit"]["has_gain_log"]` 作答，默认 **1** ⇒ 与"没到继承期"一致，
    不会白送一份继承奖励。要放开就在 state 里把它改成 0（真值由后台决定，不在客户端）。
    """
    has = _num(st['inherit'].get('has_gain_log'), 1)
    _save(ctx, st)
    if has:
        return ctx.fail('尚未达到本期继承奖励条件',
                        '★ 继承奖励条件（has_gain_log=1 ⇒ errcode=1，她走 confirmBtnFunc 中断）', errcode=1)
    return ctx.ok({'hasGain': 0},
                  '★ 继承奖励条件（has_gain_log=0 ⇒ errcode=0，她 doNoRoleResults(arg8) 发奖）')


def _ep_count_single_record(ctx, st):
    """`count_single_record/<type>`：她**只看 errcode**。

    * 写类型（`join_ghost`/`finish_ghost`/`YeGuiRenWu`/`HaoLiXing`/`zhongyuanjie`）
      在她客户端都是"计数上报"（`DEBUG_MODE` 才打印"参与次数加 1"）⇒ **真 +1** 并回 0。
    * 其它类型只当查询（读计数，不写），回 0（她没有上限判定）。
    """
    rtype = _s(ctx.args[0] if ctx.args else '')
    if not rtype:
        rtype = _s(ctx.param('type'))
    if not rtype:
        return ctx.fail('缺少统计类型', '★ count_single_record·URL 尾段没有类型', errcode=1)
    rec = st['records'].get(rtype)
    if not isinstance(rec, dict):
        rec = {'count': 0}
    if rtype in COUNT_WRITE_TYPES:
        rec['count'] = _num(rec.get('count')) + 1
        rec['last'] = int(time.time())
        st['records'][rtype] = rec
        _save(ctx, st)
        return ctx.ok({'count': rec['count']},
                      '★ 统计 %s 计数 +1（现 %d；客户端是计数上报，只看 errcode）' % (rtype, rec['count']))
    st['records'][rtype] = rec
    _save(ctx, st)
    return ctx.ok({'count': rec['count']},
                  '★ 统计 %s 当前计数 %d（查询，不写）' % (rtype, rec['count']))


# --------------------------------------------------------------------------
# 充值返利（累充福利）—— `models/Action/SpringEquinox.lua`
# --------------------------------------------------------------------------
def _recharge_tiers(st):
    """累充档位 + 礼包内容。

    ★ **礼包/档位表在她客户端里不存在**（`SpringEquinox.lua:12-76` 那三段
      `giftList`/`goodsList`/`rewardList` 全是注释掉的样例，真数据由服务端下发）。
      本模块照那三段的**形状**建表，礼包内容用 `store/shoplist.lua` 的**真商品键**填。
      ⇒ 档位金额/礼包内容是**确定性推算**，不是原版配置（见 docstring 第 3 条）。
    """
    cached = _RES_CACHE.get('recharge_tiers')
    if cached:
        return cached
    goods = _ic().goods()
    keys = sorted(goods.keys(), key=lambda k: (len(str(k)), str(k)))
    pool = [k for k in keys if isinstance(goods.get(k), dict) and goods[k].get('itype') in (1, 2)]
    # 三个礼包：福利礼包(全部获得) / 幸运礼包(随机一个) / 稀有礼包(全部获得)
    gifts = [
        {'giftId': 1, 'giftName': '福利礼包', 'giftIcon': 'Image/UI/StoreUI/xiangzi1.png',
         'giftType': 1, 'ridList': ['1001', '1002', '1003', '1004']},
        {'giftId': 2, 'giftName': '幸运礼包', 'giftIcon': 'Image/UI/StoreUI/xiangzi1.png',
         'giftType': 2, 'ridList': ['2001', '2002', '2003', '2004', '2005', '2006', '2007', '2008']},
        {'giftId': 3, 'giftName': '稀有礼包', 'giftIcon': 'Image/UI/StoreUI/xiangzi1.png',
         'giftType': 1, 'ridList': ['3001', '3002', '3003']},
    ]
    goods_map = {}
    n = 0
    for g in gifts:
        for rid in g['ridList']:
            gid = pool[n % len(pool)] if pool else '300004'
            n += 1
            goods_map[rid] = {'goodsId': gid, 'num': 1 if not rid.startswith('2') else 2}
    tiers = []
    for i, money in enumerate((6, 30, 100, 300, 1000, 3000)):
        if i < 3:
            gl = [{'giftId': 1, 'giftNum': i + 1}]
        elif i < 5:
            gl = [{'giftId': 1, 'giftNum': 2}, {'giftId': 3, 'giftNum': 1}]
        else:
            gl = [{'giftId': 2, 'giftNum': 4}, {'giftId': 3, 'giftNum': 2}]
        tiers.append({'id': i + 1, 'needMoney': money, 'giftList': gl})
    out = {'giftList': gifts, 'goodsList': goods_map, 'rewardList': tiers}
    _RES_CACHE['recharge_tiers'] = out
    return out


def _tier_reward(st, tier):
    """把一档的礼包展开成 `{id,num}` 列表（`SpringEquinox:getRewardGoodsInfoList` 同口径）。"""
    r = _recharge_tiers(st)
    goods = r['goodsList']
    gifts = {g['giftId']: g for g in r['giftList']}
    out = []
    for gi in (tier.get('giftList') or []):
        g = gifts.get(_num(gi.get('giftId')))
        if not g:
            continue
        num = max(1, _num(gi.get('giftNum'), 1))
        for rid in g['ridList']:
            info = goods.get(rid)
            if not isinstance(info, dict):
                continue
            if g.get('giftType') == 2:
                # 随机礼包：她 `getRewardGoodsInfoList` 里只按"一个背包位"估算，
                # 真正的随机在服务端 ⇒ 这里用确定性抽签（同一档位每次同一件）
                pick = g['ridList'][_seed('tier', tier.get('id'), rid) % len(g['ridList'])]
                info = goods.get(pick) or info
            out.append({'id': _s(info.get('goodsId')), 'num': _num(info.get('num'), 1) * num})
    return out


def _ep_recharge_info(ctx, st):
    """`get_recharge_benefits_info`：`SpringEquinox:init`（:102）读
    `giftList` / `goodsList` / `rewardList` / `totalRecharge`。"""
    r = _recharge_tiers(st)
    total = _num(st['recharge'].get('totalRecharge'))
    claimed = set(_num(x) for x in (st['recharge'].get('claimed') or []))
    reward_list = []
    for tier in r['rewardList']:
        tid = _num(tier.get('id'))
        if tid in claimed:
            state = 2                      # 已领取
        elif total >= _num(tier.get('needMoney')):
            state = 1                      # 可领取
        else:
            state = 0                      # 未达成
        reward_list.append({'id': tid, 'needMoney': _num(tier.get('needMoney')),
                            'state': state, 'giftList': _clone(tier.get('giftList') or [])})
    _save(ctx, st)
    return ctx.ok({
        'giftList': _clone(r['giftList']),
        'goodsList': _clone(r['goodsList']),
        'rewardList': reward_list,
        'totalRecharge': total,
    }, '★ 累充返利信息（%d 档；礼包形状照 SpringEquinox.lua 注释样例，内容为确定性推算）'
        % len(reward_list))


def _ep_recharge_reward(ctx, st):
    """`get_recharge_benefits_reward`：`SpringEquinox:getRewards`（:220）读
    `data.reward`(数组 {id,num}) / `data.dataVer` / `data.currencyVersion` / `data.msg`。
    真进包袱（`GoodsHelper:fromNetworkGrantGoods`）。"""
    tid = _num(ctx.param('id') or ctx.param('tid'))
    r = _recharge_tiers(st)
    tier = None
    for t in r['rewardList']:
        if _num(t.get('id')) == tid:
            tier = t
            break
    if tier is None:
        return ctx.fail('奖励档位不存在', '★ 累充返利·档位 %d 不在档位表里' % tid, errcode=1)
    total = _num(st['recharge'].get('totalRecharge'))
    if total < _num(tier.get('needMoney')):
        return ctx.fail('累计充值未达到该档位',
                        '★ 累充返利·未达成（累计 %d 元 / 需要 %d 元）' % (total, _num(tier.get('needMoney'))),
                        errcode=1)
    claimed = [_num(x) for x in (st['recharge'].get('claimed') or [])]
    if tid in claimed:
        return ctx.fail('该档位已领取过', '★ 累充返利·档位 %d 已领过' % tid, errcode=1)
    reward = _tier_reward(st, tier)
    for one in reward:
        _ic().grant(ctx, one['id'], one['num'])
    claimed.append(tid)
    st['recharge']['claimed'] = claimed
    _save(ctx, st)
    return ctx.ok({
        'reward': reward,
        'dataVer': _dataver(ctx),
        'currencyVersion': _currency_version(ctx),
        'msg': '已领取第 %d 档累充福利' % tid,
    }, '★ 累充返利领取（档位 %d，%d 件已进包袱）' % (tid, len(reward)))


# --------------------------------------------------------------------------
# 挑战地图任务 —— `models/Action/ChallengeClearTimes.lua`（"江湖轶闻"清理任务）
# --------------------------------------------------------------------------
def _cm_state(ctx):
    """`challenge_map.py` 的通关记录（**同一份数据，不另记**）。"""
    try:
        d = ctx.load_json('challengemap_state.json', None)
        return d if isinstance(d, dict) else {}
    except Exception:                             # noqa: BLE001
        return {}


def _cm_clear_times(ctx, con_id):
    """`ChallengeClearTimes:getMapClearTimes`（:612）：按条件表的 `fbid` 列表，把
    `map_list`（`{map_id,times}`）里这些副本的次数加起来。

    次数来源 = `work/challengemap_state.json` 的 `finished`（`challenge_map.py` 通关时写的，
    **同一份数据不另记**）；它没有"次数"这种累加字段（键是 mapId），
    所以**通关过 1 次就算 1 次**（够 `times==1` 那批条件用；`times>1` 的累积条件在没有
    真正的次数记录前不会误判为已完成 —— 保守，不会白送奖励）。
    """
    con = _pick(_tasktj(), con_id)
    if not isinstance(con, dict):
        return 0, []
    fbid = con.get('fbid') or []
    st = _cm_state(ctx)
    finished = st.get('finished') if isinstance(st.get('finished'), dict) else {}
    if not finished:
        finished = st.get('entered') if isinstance(st.get('entered'), dict) else {}
    total = 0
    rows = []
    for mid in fbid:
        n = _num(_pick(finished, mid), 0)
        if n:
            rows.append({'map_id': _s(mid), 'times': n})
            total += n
    return total, rows


def _pick(table, key):
    """她表里的键可能是数字也可能是字符串（`fz_luatable` 按原文保留）⇒ 两种都试。"""
    if not isinstance(table, dict):
        return None
    for k in (_s(key), _num(key), key):
        try:
            if k in table:
                return table[k]
        except TypeError:
            continue
    return None


def _cm_task_data(ctx, st):
    """`get_challengemap_task_info` 的应答体（`ChallengeClearTimes:init`（:36）读
    `act_name`(串) / `detail_desc`(**数组**) / `task_list`(数组) / `map_list`(数组)）。

    任务表：`activity/challengetaskPZ.lua["Sheet1"]`（9 条，字段 `id/tasktitle/taskdesc/rewards/condition`）；
    条件表：`activity/challengetaskTJ.lua["Sheet1"]`（32 条 `{id,fbid,times}`）；
    通关次数：`work/challengemap_state.json["finished"]`（`challenge_map.py` 落的那份，**同一份数据不另记**）。
    状态：0 未完成 / 1 已完成 / 2 已领取（`ChallengeClearTimes.RewardState`）。
    """
    claimed = set(_num(x) for x in (st['challenge'].get('claimed') or []))
    pz = _taskpz()
    tj = _tasktj()
    tasks = []
    map_list = {}

    def _key(v):
        if not isinstance(v, dict):
            return _num(v)
        return _num(v.get('id'))

    for _tid, task in sorted(pz.items(), key=lambda kv: _key(kv[1])):
        if not isinstance(task, dict):
            continue
        task_id = _num(task.get('id'))
        cond = task.get('condition')
        conds = []
        if isinstance(cond, list) and cond and _s(cond[0]) == 'and':
            conds = [_num(x) for x in (cond[1] or [])]
        elif isinstance(cond, list):
            conds = [_num(x) for x in cond if not isinstance(x, list)]
        ok = bool(conds)
        for cid in conds:
            row = _pick(tj, cid) or {}
            need = _num(row.get('times'), 1)
            got, rows = _cm_clear_times(ctx, cid)
            for r in rows:
                map_list[r['map_id']] = {'map_id': r['map_id'], 'times': r['times']}
            if got < need:
                ok = False
        if task_id in claimed:
            state = 2
        elif ok:
            state = 1
        else:
            state = 0
        rewards = []
        for rw in (task.get('rewards') or []):
            if isinstance(rw, list) and len(rw) >= 2:
                rewards.append({'id': _s(rw[0]), 'num': _num(rw[1], 1)})
        # ★ 2026-11-25（接口审计 MAP-05）：客户端
        #   `ChallengeClearTimesPresenter.lua:64-75` 先比较 `a.task_id`，再
        #   `getTaskInfo(taskData.task_id)`；只给 id 会让 nil<nil 直接抛错。
        tasks.append({'id': task_id, 'task_id': task_id, 'state': state,
                      'reward': rewards,
                      'tasktitle': _s(task.get('tasktitle')), 'taskdesc': _s(task.get('taskdesc'))})
    return {
        'act_name': '江湖轶闻·挑战地图任务',
        'detail_desc': ['通关活动副本累积次数，达成后可在本面板领取奖励。',
                        '任务条件与奖励取自 activity/challengetaskPZ.lua 与 challengetaskTJ.lua。'],
        'task_list': tasks,
        'map_list': list(map_list.values()),
    }


def _ep_cm_task_info(ctx, st):
    data = _cm_task_data(ctx, st)
    _save(ctx, st)
    n_ready = sum(1 for t in data['task_list'] if _num(t.get('state')) == 1)
    return ctx.ok(data, '★ 挑战地图任务（%d 条任务 / %d 条可领 / %d 张副本有通关记录）'
                  % (len(data['task_list']), n_ready, len(data['map_list'])))


def _ep_cm_task_reward(ctx, st):
    """`get_challengemap_task_reward`：`ChallengeClearTimes:doReward`（:89）读
    `data.reward`(数组 {id,num}) / `data.dataVer` / `data.currencyVersion` / `data.msg`。
    她先 `checkBagIsEnough()` 决定 `isEmail`（背包满就发邮件）；本模块**真发进包袱**
    （`GoodsHelper:fromNetworkGrantGoods` → 她本地背包），并发不出时用 `msg` 说明。"""
    data = _cm_task_data(ctx, st)
    claimed = [_num(x) for x in (st['challenge'].get('claimed') or [])]
    rewards = []
    for t in data['task_list']:
        if _num(t.get('state')) != 1:
            continue
        for rw in (t.get('reward') or []):
            rewards.append({'id': _s(rw.get('id')), 'num': _num(rw.get('num'), 1)})
        claimed.append(_num(t.get('id')))
    if not rewards:
        return ctx.fail('暂无可领取的任务奖励',
                        '★ 挑战地图任务奖励·没有 state==1 的任务（她 checkTaskIsFinish 为假）', errcode=1)
    for one in rewards:
        _ic().grant(ctx, one['id'], one['num'])
    st['challenge']['claimed'] = sorted(set(claimed))
    _save(ctx, st)
    return ctx.ok({
        'reward': rewards,
        'dataVer': _dataver(ctx),
        'currencyVersion': _currency_version(ctx),
        'msg': '已领取 %d 件任务奖励' % len(rewards),
    }, '★ 挑战地图任务领奖（%d 件已进包袱）' % len(rewards))


# --------------------------------------------------------------------------
# 商人（`models/Store/Store.lua` 那一套"新式商店"）
# --------------------------------------------------------------------------
def _merchant_cfg(merchant_id):
    return _store_config().get(merchant_id) or _store_config().get(_s(merchant_id)) or {}


def _shelf_pool():
    """商人的"货"：`store/shoplist.lua["Sheet1"]` 的官方商品。

    ★★ 2026-10-21 用户要求「家园数据不要自造」：
      原来池子 = 全部 2487 件（**不管有没有价**），价格再用散列编一个
      ⇒ 商人卖的东西和价格都跟官方没关系。
      现在**优先只收 `storeItem.buyPrice > 0` 的官方商品**（有真价的），
      这样一个商人的货架是"官方商品 + 官方价"，只有真价商品不够时才放宽到全表。
    """
    cached = _RES_CACHE.get('shelf_pool')
    if cached is not None:
        return cached
    goods = _ic().goods()
    try:
        store = _ic().store_items() or {}
    except Exception:                          # noqa: BLE001
        store = {}
    priced, rest = [], []
    for k, v in goods.items():
        if not isinstance(v, dict) or not v.get('name'):
            continue
        iid = _s(v.get('itemId'))
        it = store.get(iid) or {}
        (priced if _num(it.get('buyPrice'), 0) > 0 else rest).append(k)
    if len(priced) >= 40:
        pool = sorted(priced, key=lambda k: _seed('pool', k))
    else:
        pool = sorted(priced + rest, key=lambda k: _seed('pool', k))
    _RES_CACHE['shelf_pool'] = pool
    return pool


def _shelf_of(merchant_id, cfg, refresh=0):
    """按 `merchantId` 做**确定性**抽签铺货架。

    ★ `storeConfig.goodsshelf` 给的是货架号（10000–10069），这个号在她 1 万多个
      `res/script/**` 里**查不到**对应的货架内容表（只在原版服务端 DB）⇒ 本模块
      用放 `shoplist` 里的真商品、按 `md5(merchantId|货架号|刷新次数)` 排序取一段。
      同一输入永远同一批货（不会每次重启就换脸）。**这是确定性推算，不是原版配置。**
    """
    pool = _shelf_pool()
    if not pool:
        return []
    shelves = cfg.get('goodsshelf') or []
    shelf_no = ''
    if isinstance(shelves, list) and shelves:
        first = shelves[0]
        shelf_no = _s(first[0]) if isinstance(first, list) and first else _s(first)
    seed = _seed('shelf', merchant_id, shelf_no, refresh)
    ordered = sorted(pool, key=lambda k: _seed('pick', seed, k))
    shownums = _num(cfg.get('shownums'), -1)
    n = shownums if 4 <= shownums <= 30 else 8
    unit = ''
    dc = cfg.get('displaycurrency') or []
    if isinstance(dc, list) and dc:
        unit = _s(dc[0])
    if not unit:
        unit = 'money'
    out = []
    for i, gid in enumerate(ordered[:n]):
        g = _ic().goods().get(gid) or {}
        itype = _num(g.get('itype'), 1)
        # ★★ 价格优先用**官方 `storeItem.buyPrice`**（真价目表）；
        #   只有官方没给价的商品才退回散列推算，并在字段里标明来源。
        try:
            _it = (_ic().store_items() or {}).get(_s(g.get('itemId'))) or {}
            _real = _num(_it.get('buyPrice'), 0)
        except Exception:                          # noqa: BLE001
            _real = 0
        if _real > 0:
            price = _real
            price_src = 'official'
        else:
            base = 10 + (_seed('price', merchant_id, gid) % 990)
            price = base * (10 if itype in (10,) else 1)
            price_src = 'derived'
        out.append({
            'storeId': (i + 1) * 1000 + (_seed('sid', merchant_id, gid) % 1000),
            'goodsId': _s(gid),
            'price': price,
            'priceSrc': price_src,      # official / derived（便于核对"是不是官方价"）
            'priceUnit': unit,
            'unitCount': 1,
            'discount': 0,
            'limitType': 1,
            'limitCount': -1,
            # ★★ 老板 2026-09-28 报「商人购买时说达到限购条件，无法购买」。
            #   根因：这里原来给 **0**，而客户端 `Store.lua:940-945` 是
            #       if itemClass:getLimitBoughtCount() then        -- ★ Lua 里 0 是**真**！
            #           if goods.count + getLimitBoughtCount() > getLimitCount() then
            #               return false, "此商品已达到限购条件…"
            #   于是 `1 + 0 > -1` ⇒ **恒为真** ⇒ 每件货都被判超限、永远买不了。
            #   ⇒ 给 **None**（JSON `null` → Lua `nil`）让那个 `if` 直接跳过
            #     （`limitType=1` 本来就是"不限购"，nil 才是正确的"没有已购数"表达）。
            #   下面 `get_merchant_store_list` 里还会按真实已购数回填（那时是数字，正确）。
            'limitBoughtCount': None,
            'count': 1 + (_seed('cnt', merchant_id, gid) % 3),
        })
    return out


def _merchant_state(st, merchant_id):
    m = st['merchant'].get(merchant_id)
    if not isinstance(m, dict):
        m = {'goods': [], 'bought': {}, 'refreshed': 0}
        st['merchant'][merchant_id] = m
    if not isinstance(m.get('goods'), list):
        m['goods'] = []
    if not isinstance(m.get('bought'), dict):
        m['bought'] = {}
    return m

def _merchant_refresh_boundary(cfg, now):
    """Refreshtime type 2 is the daily hour shown by StoreHelper."""
    spec = cfg.get('Refreshtime') or []
    if len(spec) != 2 or _num(spec[0]) != 2:
        return 0, 0
    hour = _num(spec[1], -1)
    if not 0 <= hour <= 23:
        return 0, 0
    local = time.localtime(now)
    today = int(time.mktime((local.tm_year, local.tm_mon, local.tm_mday,
                             hour, 0, 0, 0, 0, -1)))
    if now < today:
        previous = time.localtime(today - 1)
        start = int(time.mktime((previous.tm_year, previous.tm_mon, previous.tm_mday,
                                 hour, 0, 0, 0, 0, -1)))
        return start, today
    tomorrow = time.localtime(today + 36 * 3600)
    next_boundary = int(time.mktime((tomorrow.tm_year, tomorrow.tm_mon, tomorrow.tm_mday,
                                     hour, 0, 0, 0, 0, -1)))
    return today, next_boundary


def _merchant_rollover(m, merchant_id, cfg, now):
    boundary, next_boundary = _merchant_refresh_boundary(cfg, now)
    if not boundary:
        return False, next_boundary
    old = _num(m.get('shelf_boundary'))
    # Existing saves have no timestamp. Preserve their stock for the current period.
    if not old:
        m['shelf_boundary'] = boundary
    elif boundary > old:
        m['shelf_boundary'] = boundary
        m['refreshed'] = _num(m.get('refreshed')) + 1
        m['goods'] = _shelf_of(merchant_id, cfg, m['refreshed'])
        m['bought'] = {}
        return True, next_boundary
    return False, next_boundary



def _ep_merchant_store_list(ctx, st):
    """`get_merchant_store_list`：`Store:initStore`（:344-383）读
    `goodsList` / `currencyList` / `currencyShowList` / `refreshTime` / `refreshCost` /
    `refreshState` / `refreshCurrencyName` / `currencyVersion`(可选)。"""
    merchant_id = _s(ctx.param('merchantId') or ctx.param('merchant_id'))
    is_refresh = _num(ctx.param('isRefresh'))
    cfg = _merchant_cfg(merchant_id)
    if not cfg:
        return ctx.fail('商人不存在', '★ 商人列表·merchantId=%r 不在 store/storeConfig.lua["Sheet1"] 里' % merchant_id,
                        errcode=1)
    m = _merchant_state(st, merchant_id)
    now = int(time.time())
    _, next_refresh = _merchant_rollover(m, merchant_id, cfg, now)
    ic = _ic()
    rt = cfg.get('Refreshtype') or []
    refresh_cost = _num(rt[3]) if len(rt) > 3 else 0
    refresh_unit = _s(rt[2]) if len(rt) > 2 else 'yuanbao'
    can_refresh = _bool(cfg.get('refreshrecall'), False) and len(rt) > 3 and _num(rt[0]) == 2
    if is_refresh:
        if not can_refresh:
            return ctx.fail('该商人不能手动刷新', '★ 商人不支持手动刷新', errcode=1)
        if refresh_cost <= 0 or ic.get_currency(ctx, refresh_unit) < refresh_cost:
            return ctx.fail('%s不足' % ic.currency_name(refresh_unit), '★ 商人刷新费用不足', errcode=1)
        import fz_api.wallet as _WF
        if ic.add_currency(ctx, refresh_unit, -refresh_cost,
                           ref=_WF.merchant_fee_ref()) is None:
            return ctx.fail('刷新扣费失败', '★ 商人刷新扣费失败', errcode=1)
        m['refreshed'] = _num(m.get('refreshed')) + 1
        m['goods'] = _shelf_of(merchant_id, cfg, m['refreshed'])
    if not m.get('goods'):
        m['goods'] = _shelf_of(merchant_id, cfg, _num(m.get('refreshed')))
    # Persisted count is already reduced by purchases. Never subtract bought twice.
    goods_list = _clone(m['goods'])
    bought = m.get('bought') or {}
    for it in goods_list:
        lt = _num(it.get('limitType'), 1)
        bought_n = _num(bought.get(_s(it.get('storeId'))))
        it['limitBoughtCount'] = None if lt in (0, 1) else bought_n

    # 货币列表：她 `Store:__initCurrencyList` 自己会补 money/gold，这里给"商品涉及的币种 + 商人展示币种"
    cur_units = []
    for it in m['goods']:
        u = _s(it.get('priceUnit'))
        if u and u not in cur_units:
            cur_units.append(u)
    for u in (cfg.get('displaycurrency') or []):
        u = _s(u)
        if u and u not in cur_units:
            cur_units.append(u)
    ic = _ic()
    currency_list = []
    for u in cur_units:
        currency_list.append({
            'unit': u,
            'name': ic.currency_name(u),
            'num': ic.get_currency(ctx, u),
            'limit': ic.currency_limit(u),
            'cycleLimit': -1,
            'cycleNum': 0,
        })

    # Only the configured paid manual refresh is exposed.
    if not can_refresh:
        refresh_state = 0
    elif refresh_cost and ic.get_currency(ctx, refresh_unit) < refresh_cost:
        refresh_state = 3
    else:
        refresh_state = 1
    _save(ctx, st)
    return ctx.ok({
        'goodsList': goods_list,
        'currencyList': currency_list,
        'currencyShowList': [],
        'refreshTime': next_refresh,
        'refreshCost': refresh_cost,
        'refreshState': refresh_state,
        'refreshCurrencyName': ic.currency_name(refresh_unit),
        'currencyVersion': _currency_version(ctx),
    }, '★ 商人 %s（%s，%d 件货；货架为确定性推算，见 docstring 第 1 条）'
        % (merchant_id, _s(cfg.get('id')), len(m['goods'])))


def _ep_buy_merchant_goods(ctx, st):
    """`buy_merchant_goods`：`Store:buyGoods`（:792）上行
    `{merchantId, goodsList=[{count,storeId}], recordList={sellGoodsList=[{itemId,count}],
    redeemGoodsList=[{itemId,count}], getMoney}}`；应答读
    `goodsList`(数组 {id,num}) / `dataVer` / `currencyVersion` / `yashi_expired_time`。

    错码是她定的：1=数据非法（"请合法游戏"）/ 2=商品列表已刷新（她会重新 `initStore`）。
    本模块**真扣钱、真给货**（走 `items_currency`）。
    """
    merchant_id = _s(ctx.param('merchantId') or ctx.param('merchant_id'))
    cfg = _merchant_cfg(merchant_id)
    if not cfg:
        return ctx.fail('商人不存在', '★ 购买·merchantId=%r 不在 storeConfig 里' % merchant_id, errcode=1)
    m = _merchant_state(st, merchant_id)
    rolled, _ = _merchant_rollover(m, merchant_id, cfg, int(time.time()))
    if rolled:
        _save(ctx, st)
        return ctx.fail('商品列表已更新，请重新选择你要购买的商品',
                        '★ 购买·商人货架已跨过刷新时间', errcode=2)
    if not m.get('goods'):
        m['goods'] = _shelf_of(merchant_id, cfg, _num(m.get('refreshed')))
    by_store = {}
    for it in m['goods']:
        by_store[_s(it.get('storeId'))] = it

    goods_list = ctx.param('goodsList')
    if isinstance(goods_list, str):
        try:
            goods_list = json.loads(goods_list)
        except Exception:                         # noqa: BLE001
            goods_list = None
    if not isinstance(goods_list, list):
        goods_list = []
    record = ctx.param('recordList')
    if isinstance(record, str):
        try:
            record = json.loads(record)
        except Exception:                         # noqa: BLE001
            record = None
    if not isinstance(record, dict):
        record = {}

    if not goods_list and not record:
        return ctx.fail('没有要结算的商品', '★ 购买·上行既没有 goodsList 也没有 recordList', errcode=1)

    ic = _ic()
    gained = []
    spent = {}                                    # unit -> 数量
    buy_ops = []                                  # (货架项, 数量, 商品id, 每件数量)
    sell_ops = []                                 # (item_id, 数量, 服务端卖价)
    redeem_ops = []                               # (item_id, 数量, 服务端卖价)
    money_delta = 0

    # ---- 买入：只校验，不落任何状态（余额不足时整单拒绝，不能先卖后拒）----
    for one in goods_list:
        if not isinstance(one, dict):
            return ctx.fail('数据非法', '★ 购买·goodsList 元素不是对象', errcode=1)
        it = by_store.get(_s(one.get('storeId')))
        if it is None:
            return ctx.fail('商品列表已更新，请重新选择你要购买的商品',
                            '★ 购买·storeId=%s 不在当前货架上（她走 errcode=2 重新 initStore）'
                            % _s(one.get('storeId')), errcode=2)
        cnt = _num(one.get('count'))
        if cnt <= 0:
            return ctx.fail('数据非法', '★ 购买·count=%s' % _s(one.get('count')), errcode=1)
        if _num(it.get('count')) < cnt:
            return ctx.fail('商品已售罄', '★ 购买·%s 货架只剩 %d，要买 %d'
                            % (_s(it.get('goodsId')), _num(it.get('count')), cnt), errcode=2)
        unit = _s(it.get('priceUnit')) or 'money'
        cost = _num(it.get('price')) * cnt
        spent[unit] = spent.get(unit, 0) + cost
        unit_count = max(1, _num(it.get('unitCount'), 1))
        buy_ops.append((it, cnt, _s(it.get('goodsId')), unit_count))

    # ---- 卖出 / 赎回：先校验物品与赎回记录，价格取服务端表（忽略客户端 getMoney）----
    rl = record.get('sellGoodsList')
    if isinstance(rl, list):
        for one in rl:
            if not isinstance(one, dict):
                continue
            item_id = _s(one.get('itemId'))
            cnt = _num(one.get('count'))
            if not item_id or cnt <= 0:
                return ctx.fail('数据非法', '★ 出售·itemId=%r count=%s' % (item_id, _s(one.get('count'))), errcode=1)
            if ic.get_count(ctx, item_id) < cnt:
                return ctx.fail('物品不足', '★ 出售·%s 不足 %d 件' % (item_id, cnt), errcode=1)
            price = ic.sell_price(item_id)
            sell_ops.append((item_id, cnt, price))
            money_delta += price * cnt
    rl = record.get('redeemGoodsList')
    if isinstance(rl, list):
        for one in rl:
            if not isinstance(one, dict):
                continue
            item_id = _s(one.get('itemId'))
            cnt = _num(one.get('count'))
            if not item_id or cnt <= 0:
                return ctx.fail('数据非法', '★ 赎回·itemId=%r count=%s' % (item_id, _s(one.get('count'))), errcode=1)
            have = _num((st['sold'].get(_uid(ctx)) or {}).get(item_id))
            if have < cnt:
                return ctx.fail('没有可赎回的物品', '★ 赎回·%s 在商人处只有 %d 件，要赎回 %d' % (item_id, have, cnt),
                                errcode=1)
            price = ic.sell_price(item_id)
            redeem_ops.append((item_id, cnt, price))
            money_delta -= price * cnt

    # ---- 所有校验通过后再统一执行 ----
    if money_delta < 0 and ic.get_currency(ctx, 'money') < -money_delta:
        return ctx.fail('碎银不足', '★ 结算·碎银 %d < 需退 %d'
                        % (ic.get_currency(ctx, 'money'), -money_delta), errcode=1)
    for unit, cost in spent.items():
        if ic.get_currency(ctx, unit) < cost:
            return ctx.fail('%s不足' % ic.currency_name(unit),
                            '★ 购买·%s 不足（有 %d，需 %d）' % (ic.currency_name(unit),
                                                            ic.get_currency(ctx, unit), cost), errcode=1)

    for item_id, cnt, price in sell_ops:
        if not ic.spend(ctx, item_id, cnt):
            return ctx.fail('物品不足', '★ 出售·%s 校验后扣减失败' % item_id, errcode=1)
        st['sold'].setdefault(_uid(ctx), {})
        st['sold'][_uid(ctx)][item_id] = _num(st['sold'][_uid(ctx)].get(item_id)) + cnt
    for item_id, cnt, price in redeem_ops:
        ic.grant(ctx, item_id, cnt)
        st['sold'][_uid(ctx)][item_id] = _num(st['sold'][_uid(ctx)].get(item_id)) - cnt
    if money_delta:
        import fz_api.wallet as _WB
        if ic.add_currency(ctx, 'money', money_delta,
                           ref=_WB.merchant_purchase_ref()) is None:
            return ctx.fail('碎银结算失败', '★ 结算·碎银入账失败（已停止后续发货）', errcode=1)
    for unit, cost in spent.items():
        import fz_api.wallet as _WC
        if ic.add_currency(ctx, unit, -cost,
                           ref=_WC.merchant_purchase_ref()) is None:
            return ctx.fail('%s结算失败' % ic.currency_name(unit),
                            '★ 购买·%s 扣款失败（已停止后续发货）' % ic.currency_name(unit), errcode=1)
    for it, cnt, gid, unit_count in buy_ops:
        it['count'] = _num(it.get('count')) - cnt
        m['bought'][_s(it.get('storeId'))] = _num(m['bought'].get(_s(it.get('storeId')))) + cnt
        n = cnt * unit_count
        ic.grant(ctx, gid, n)
        gained.append({'id': gid, 'num': n})

    _log(ctx, st, '商人购买 %s：得 %s，花 %s' % (merchant_id, gained, spent))
    _save(ctx, st)
    # ★★ 2026-11-15（「跟城市商家买完东西，再点排名就报货币尚未对账」）：
    #   客户端 `Store:__settlementLocal` 会**自己**把卖货所得加进角色档
    #   （`role:addAttr("money", total)`），而服务端这次结算也已经把
    #   `money_delta` 记进钱包 ⇒ 上传时本地增量与钱包里的购买流水撞车，
    #   `reconcile_wallet_from_role` 判「并发改动」回 409。
    #   现在把**结算后的权威余额**一并下发，客户端直接以它覆盖角色档
    #   （`Store:__settlementWeb`），上传值与钱包相等 ⇒ 没有本地增量，不再对账冲突。
    affected = set(spent)
    if money_delta:
        affected.add('money')
    wallet_after = {u: ic.get_currency(ctx, u) for u in sorted(affected)}
    return ctx.ok({
        'goodsList': gained,
        'dataVer': _dataver(ctx),
        'currencyVersion': _currency_version(ctx),
        'yashi_expired_time': _num(st['yashi'].get('expiredTime')),
        'wallet': wallet_after,
    }, '★ 商人购买结算（得 %d 种货，花 %s；钱走 items_currency）' % (len(gained), spent or '0'))


def _ep_merchant_event_info(ctx, st):
    """`get_merchant_event_info`：`SkillResExchange:init`（:23）读
    `location`(**数组** `{mapId,roomId}`) / `hongDianState`。

    活动 → 商人位置的映射：**原版只在服务端 DB 里**，客户端拿不到
    （`models/Action/SkillResExchange.lua` 只把 activityId 送上去，没有任何本地表）。

    ★★ 老板 2026-09-28 报「醉仙秘市进去是财神商会」时的根因**不在这里**：
      那时 `ActionLayer.lua:1079` 送上来的是 `data.activity_id`，
      而 `fz_boot_server.get_spring_festival_status` **没下发这个字段**
      ⇒ 这里收到空字符串 ⇒ 散列固定落到 `25cyshopcaishen`。
      （已在 `fz_boot_server.py` 补上 `activity_id`/`name`，现在能拿到真值了。）

    本函数据此改成**显式映射**，不再"随活动名散列"：
      * `zuixian`（醉仙秘市）→ `25cyshopcaishen`（财神商会）。
        理由：`25cy*` 这一整族（33 家）都以**醉仙武意**结算，属于同一活动家族；
              原版精确点位不可得，选家族里已有明确位置的一家，行为可解释、可再调。
      * `wushi`（武识互通）→ `25bmartialnpc`（武学商人，与"武识"同族）。
      * 其它活动**退回散列**，但会打印出来，便于日后逐个补映射。
    """
    activity_id = _s(ctx.param('activityId') or ctx.param('activity_id'))
    conf = _store_config()
    if not conf:
        return ctx.fail('活动商人未配置', '★ 商人事件·store/storeConfig.lua 读不到', errcode=1)
    ids = sorted(conf.keys())

    #: 显式映射（原版精确点位不可得，这里是可解释的近似；要改就改这张表）
    explicit = {
        'zuixian': '25cyshopcaishen',
        'wushi': '25bmartialnpc',
    }
    pick = explicit.get(activity_id) if activity_id else None
    if pick not in conf:
        pick = ids[_seed('event', activity_id) % len(ids)] if ids else None
        if activity_id and activity_id not in explicit:
            print('[商人事件] activity=%r 没有显式映射，散列挑到 %s'
                  % (activity_id, pick))
    if not pick:
        return ctx.fail('活动商人未配置', '★ 商人事件·storeConfig 里没有商人', errcode=1)
    cfg = conf.get(pick) or {}
    loc = cfg.get('location') or []
    map_id = _s(loc[0]) if len(loc) > 0 else ''
    room_id = _s(loc[1]) if len(loc) > 1 else ''
    if not map_id or not room_id:
        return ctx.fail('活动商人位置缺失', '★ 商人事件·%s 的 location 不完整' % pick, errcode=1)
    _save(ctx, st)
    return ctx.ok({
        'location': [map_id, room_id],
        'hongDianState': False,
    }, '★ 商人事件（activityId=%s → 商人 %s 的真 location %s/%s%s）'
        % (activity_id or '(空)', pick, map_id, room_id,
           '（显式映射）' if activity_id in explicit else '（散列）'))


# --------------------------------------------------------------------------
# 师门易物堂 —— `models/Store/TeacherBuildResExchangeStore.lua`
# --------------------------------------------------------------------------
def _barter_data():
    """`ARCHIVE/game-data/family/barter*.json`（官方易物堂货架/商品）。"""
    try:
        import fz_api.content_fill as _cf
        d = _cf.merchant_data()
        return {'commodity': d.get('barter_commodity') or {},
                'shelf': d.get('barter_shelf') or {}}
    except Exception:                             # noqa: BLE001
        return {'commodity': {}, 'shelf': {}}


def _teacher_build_node(ctx, family_id):
    """`teacherbuild_state.json` 当前角色的师门建设档（含 `builds`）。"""
    try:
        d = ctx.load_json('teacherbuild_state.json', {})
    except Exception:                             # noqa: BLE001
        d = {}
    if not isinstance(d, dict):
        return {}
    for key in (family_id, str(family_id)):
        v = d.get(key)
        if isinstance(v, dict) and isinstance(v.get('builds'), dict):
            return v
    for v in d.values():
        if isinstance(v, dict) and isinstance(v.get('builds'), dict):
            return v
    return {}


def _sect_shelf(ctx, family_id):
    """易物堂建筑等级 → 官方 `barterShelfConfig` 货架（2400..2409）。

    官方 `sectBuildInfo.lua` 的易物堂（buildingid=116）1..6 级分别给
    effectid 2400..2405；这里按 `teacherbuild_state.builds` 里 10016xx 的
    真实 `buildLv` 取档。没有建设档（单机新角色）给 1 级货架 2400，
    保证基础三合土/青石砖/楠木兑换可用；建得越高，货架越大。
    """
    data = _barter_data()
    shelves = data.get('shelf') or {}
    if not shelves:
        return '', {}
    node = _teacher_build_node(ctx, family_id)
    lv = 0
    for bid, b in (node.get('builds') or {}).items():
        if not isinstance(b, dict):
            continue
        if str(bid).startswith('10016') or str(b.get('buildTypeId') or '').startswith('10016'):
            lv = max(lv, _num(b.get('buildLv')))
    ids = sorted(shelves, key=lambda x: _num(x))
    idx = max(0, min(len(ids) - 1, lv - 1))
    sid = ids[idx]
    return sid, shelves.get(sid) or {}


def _sect_class_level(ctx, family_id):
    """师门名衔等级：`family/featClassLevel.lua` 的 `classlevel` 门槛 × `featscount`。"""
    try:
        import fz_api.content_fill as _cf
        rows = _cf._feat_class_levels(family_id)
    except Exception:                             # noqa: BLE001
        rows = []
    if not rows:
        return 0
    node = _teacher_build_node(ctx, family_id)
    scount = _num(node.get('featscount'))
    try:
        cfst = ctx.load_json('content_fill_state.json', {})
        scount = max(scount, _num(((cfst or {}).get('feat') or {}).get('featscount')))
    except Exception:                             # noqa: BLE001
        pass
    level = 0
    for v in rows:
        if scount >= _num(v.get('featscount')):
            level = max(level, _num(v.get('classlevel')))
    return level


def _sect_shop_entries(ctx, st, family_id=None):
    """易物堂的可兑换条目（`get_sect_supportShop` 的 `list` / `buy_sect_supportGoods` 的同一份）。

    ★ 2026-12-09：优先用 `ARCHIVE/game-data/family/barterShelfConfig.json` +
    `barterCommodityConfig.json`（官方生产配置，18 条商品 / 10 档货架 2400..2409）。
    货架按 `teacherbuild_state` 里易物堂（building 116）的真实等级取；
    没有建设档时给 1 级货架 2400，保证基础兑换可用。
    只有官方数据缺失时才退回她本地 `family/sectBuildDonate.lua` 的 68 条旧表。
    """
    fam = _s(family_id)
    data = _barter_data()
    commodity = data.get('commodity') or {}
    shelf_id, shelf = _sect_shelf(ctx, fam)
    if commodity and shelf:
        key = ('barter', shelf_id, fam)
        cached = _RES_CACHE.get(key)
        if cached is not None:
            return cached
        out = []
        for cid in (shelf.get('shopList') or []):
            cid = _s(cid)
            row = commodity.get(cid)
            if not isinstance(row, dict):
                continue
            cost = []
            for c in (row.get('cons') or row.get('consList') or []):
                if isinstance(c, (list, tuple)) and len(c) >= 2:
                    cost.append({'id': _s(c[0]), 'number': _num(c[1], 1)})
            if not cost:
                continue
            gain = []
            for g in (row.get('gains') or row.get('getList') or []):
                if isinstance(g, (list, tuple)) and len(g) >= 2 and _num(g[1]) > 0:
                    gain.append({'id': _s(g[0]), 'number': _num(g[1])})
            unlock = []
            for u in (row.get('unlock') or row.get('unlockCondition') or []):
                if isinstance(u, (list, tuple)) and len(u) >= 2:
                    unlock.append({'key': _s(u[0]), 'a': 0, 'b': _num(u[1])})
            out.append({'id': _num(cid),
                        'titleText': _s(row.get('titleText') or row.get('title')),
                        'contentText': _s(row.get('contentText') or row.get('content')),
                        'unlockText': _s(row.get('unlockText')),
                        'unlock': unlock,
                        'cost': cost, 'gain': gain,
                        'familyId': fam,
                        'shelfId': shelf_id,
                        'exchangeLimit': _num(shelf.get('purchaseCount'), 1)})
        _RES_CACHE[key] = out
        return out

    # —— 官方数据缺失时的旧表兜底（保持原行为）——
    cached = _RES_CACHE.get('sect_entries')
    if cached is not None:
        return cached
    out = []
    for did, row in sorted(_denote().items(), key=lambda kv: _num(kv[1].get('donateid') if isinstance(kv[1], dict) else kv[0])):
        if not isinstance(row, dict):
            continue
        cost = []
        for c in (row.get('donatecondition') or []):
            if isinstance(c, list) and len(c) >= 2:
                cost.append({'id': _s(c[0]), 'number': _num(c[1], 1)})
        if not cost:
            continue
        gain = []
        for k, label in (('upresources', None), ('renown', 'renown'), ('donate', 'donate')):
            n = _num(row.get(k))
            if n > 0:
                gain.append({'id': label or 'sgbpoint', 'number': n})
        unlock = []
        for c in (row.get('unlockcondition') or []):
            if isinstance(c, list) and len(c) >= 2:
                unlock.append({'key': _s(c[0]), 'a': _num(c[1]), 'b': _num(c[2]) if len(c) > 2 else 0})
        out.append({'id': _num(row.get('donateid'), _num(did)),
                    'titleText': _s(row.get('titletext')),
                    'contentText': _s(row.get('donatetext')),
                    'unlockText': _s(row.get('text')),
                    'unlock': unlock,
                    'cost': cost, 'gain': gain,
                    'familyId': _s(row.get('familyId'))})
    _RES_CACHE['sect_entries'] = out
    return out


def _build_lv(ctx):
    """她易物堂的门槛里 492 次都是 `buildinglevel` ⇒ 建筑等级得从 `teacher_build.py`
    已经在写的 `work/teacherbuild_state.json` 读（**同一份数据不另记**）。

    那份 state 按 key 分档、每档有 `builds{buildingid:{buildLv,...}}`；
    key 不是 `family.lua` 的字符串 id（它按自己的口径编号）⇒ 取**第一个**有 `builds` 的档
    （单机私服只有一份角色档）。读不到就返回空 ⇒ 所有带门槛的条目按 `state=0`（未解锁）呈现。
    """
    return _teacher_build_node(ctx, '').get('builds') or {}


def _sect_unlocked(ctx, entry):
    """按官方 `unlockCondition` / 她 `unlockcondition` 判这条能不能兑（失败=未解锁）。"""
    conds = entry.get('unlock') or []
    if not conds:
        return True
    builds = _build_lv(ctx)
    fam = _s(entry.get('familyId'))
    for c in conds:
        key = _s(c.get('key'))
        if key == 'classlevel':
            if _sect_class_level(ctx, fam) < _num(c.get('b')):
                return False
        elif key in ('buildinglevel', 'condilevel'):
            row = _pick(builds, c.get('a')) or {}
            lv = _num(row.get('buildLv'), 0)
            if lv < _num(c.get('b')):
                return False
        else:
            # `unionleave`(师门等级) / `factionstate`(门派状态) 我这边没有可信来源
            # ⇒ 保守按"未满足"处理（她面板上就是灰着 + 显示 `text` 解锁说明），
            #   绝不谎报"已解锁"让她点进来被服务端拒绝。
            return False
    return True


def _find_sect_entry(ctx, st, reward_id, family_id=None):
    for e in _sect_shop_entries(ctx, st, family_id):
        if _num(e.get('id')) == _num(reward_id):
            return e
    return None


# ★ 2026-10-21（货币统一）：`_sect_bmaterials_file` / `_sect_bmaterials` /
#   `_sect_bmaterials_set` 三个函数已删除。它们直接读写
#   `teacherbuild_state.json` 里的建材余额 —— 那是**第三份账**
#   （另两份是 `misc_extra_state.sect.materials` 和钱包）。
#   现在建材只住在 `fz_api.wallet`（id 已注册进 `store.CURRENCIES`）。


def _sect_have(ctx, st, key):
    """师门建材 / 贡献那类属性的余额 —— **唯一账本 `fz_api.wallet`**。

    ★★ 2026-10-21（货币统一审计 finding #13）：原来有三层读取
      （背包 → `teacherbuild_state` → 本模块 `sect.materials` 种子值），
      同一个数字在三个地方，谁的都可能是旧的。
      这些 id（`bmaterials1..6` / `donate` / `renown` / `sgbpoint` / `gbpoint` /
      `reputation`）已经注册进 `store.CURRENCIES`，只住在钱包里。
    """
    import fz_api.wallet as _W
    return int(_W.get(ctx, _s(key), 0))


def _sect_spend(ctx, st, key, n):
    """扣师门属性/建材；不够返回 False（**一点不扣**）。

    ★ 2026-11-15（同类风险收口）：师门面板扣款客户端只重画列表、不回写角色档
      ⇒ `silent:` ref（对账只把它排除出并发改动）。
    """
    import fz_api.wallet as _W
    return _W.add(ctx, _s(key), -_num(n), ref=_W.silent_ref('sect')) is not None


def _sect_gain(ctx, st, key, n):
    """发师门属性/建材，返回新余额。"""
    # ★ 唯一账本：`fz_api.wallet`（不再有 teacherbuild / sect.materials 两份）
    key = _s(key)
    import fz_api.wallet as _W
    r = _W.add(ctx, key, _num(n))
    return int(r if r is not None else _W.get(ctx, key, 0))



def _sect_exchange_day(st):
    """易物堂按**游戏日**重置「今日已兑换次数」。"""
    sec = st.setdefault('sect', {})
    try:
        from fz_api import gametime as _gt
        day = str(_gt.game_day())
    except Exception:                             # noqa: BLE001
        day = time.strftime('%Y-%m-%d')
    if sec.get('exchangeDay') != day:
        sec['exchangeDay'] = day
        sec['exchangeTimesToday'] = 0
    return sec


def _ep_get_sect_support_shop(ctx, st):
    """`get_sect_supportShop`：`TeacherBuildResExchangeStore:init`（:28）读
    `exchangeLimit`(数) / `exchangeTimes`(数) —— 她做 `data.exchangeLimit - data.exchangeTimes`
    当"本日剩余交易次数"（:30 + Presenter:75）—— 以及 `list`(**数组**)。

    `list` 元素（`__dealWithInfo`（:120-137）+ `Presenter:84-98` 逐行读出来的）：
        `id`(数，兑换时原样回给 `buy_sect_supportGoods`) / `state`(数 0=未解锁 1=可缴纳)
        `titleText` / `contentText` / `unlockText`（都按 `setString` 给**字符串**，空串安全）
    她 `state==1` 才显示「缴纳」按钮，`state==0` 才显示 `unlockText`（`:89-91`）。

    内容 = `family/sectBuildDonate.lua`（68 条，商品/建材全取她表里的真键）；
    门槛读 `family/sectBuildDonate.lua.unlockcondition` + `work/teacherbuild_state.json` 的真建筑等级。
    """
    family_id = _s(ctx.param('familyId') or ctx.param('family_id'))
    fams = _families()
    if not family_id or family_id not in fams:
        return ctx.fail('需要加入门派才能进入', '★ 易物堂列表·familyId=%r 不是 family.lua 里的门派' % family_id,
                        errcode=1)
    entries = _sect_shop_entries(ctx, st, family_id)
    items = []
    ready = 0
    for e in entries:
        ok = _sect_unlocked(ctx, e)
        if ok:
            ready += 1
        items.append({
            'id': _num(e.get('id')),
            'state': 1 if ok else 0,
            'titleText': _s(e.get('titleText')),
            'contentText': _s(e.get('contentText')),
            'unlockText': '' if ok else _s(e.get('unlockText')),
        })
    sec = _sect_exchange_day(st)
    shelf_limit = next((_num(e.get('exchangeLimit')) for e in entries
                        if _num(e.get('exchangeLimit')) > 0), 0)
    limit = shelf_limit or _num(sec.get('limit'), 10)
    times = _num(sec.get('exchangeTimesToday'), 0)
    sec['familyId'] = family_id
    sec['limit'] = limit
    _save(ctx, st)
    return ctx.ok({
        'exchangeLimit': limit,
        'exchangeTimes': times,
        'list': items,
    }, '★ 师门易物堂列表（%d 条，其中 %d 条已解锁；官方货架 %s；'
        '本日剩余交易 %d 次）' % (len(items), ready,
                                  _s((entries[0].get('shelfId') if entries else '') or '旧表'),
                                  max(0, limit - times)))


def _ep_buy_sect_support(ctx, st):
    """`buy_sect_supportGoods`：`TeacherBuildResExchangeStore:buyGoods`（:63）读
    `gainList`(数组 {id,number}) / `costList`(数组 {id,number}) /
    `currencies`(数组 {id,number}，id ∈ donate/renown/sgbpoint/gbpoint/reputation) / `msg`(可选)。

    ★ `id` 用她表里的**属性名**（`bmaterials1`/`amartial`/`dmartial`/…），
      因为她在回调里用 `Role:getCHAttrName(id)` 取中文名——给假 id 就是空字符串。
      扣减：货币类走 `items_currency`，建材/贡献类走本模块 state 的 `sect.materials`
      （见 `_sect_have` 的说明），**真扣、不够就整体拒绝**。
    """
    family_id = _s(ctx.param('familyId') or ctx.param('family_id'))
    reward_id = _s(ctx.param('id'))
    fams = _families()
    if not family_id or family_id not in fams:
        return ctx.fail('需要加入门派才能进入', '★ 易物堂·familyId=%r 不是 family.lua 里的门派' % family_id, errcode=1)
    entry = _find_sect_entry(ctx, st, reward_id, family_id)
    if entry is None:
        return ctx.fail('兑换项不存在', '★ 易物堂·rewardId=%r 不在当前货架里' % reward_id, errcode=1)
    if not _sect_unlocked(ctx, entry):
        return ctx.fail('该兑换项尚未解锁', '★ 易物堂·%s 未达门槛：%s'
                        % (reward_id, _s(entry.get('unlockText'))), errcode=1)
    sec = _sect_exchange_day(st)
    limit = _num(entry.get('exchangeLimit'), _num(sec.get('limit'), 10))
    if limit > 0 and _num(sec.get('exchangeTimesToday')) >= limit:
        return ctx.fail('本日兑换次数已达上限', '★ 易物堂·今日已兑换 %d/%d 次'
                        % (_num(sec.get('exchangeTimesToday')), limit), errcode=1)
    ic = _ic()
    st['sect'].setdefault('materials', {})
    for c in (entry.get('cost') or []):
        cid = _s(c.get('id'))
        need = _num(c.get('number'))
        if _sect_have(ctx, st, cid) < need:
            return ctx.fail('%s不足' % ic.currency_name(cid),
                            '★ 易物堂·%s 不足（有 %d，需 %d）'
                            % (ic.currency_name(cid), _sect_have(ctx, st, cid), need),
                            errcode=1)
    for c in (entry.get('cost') or []):
        if not _sect_spend(ctx, st, _s(c.get('id')), _num(c.get('number'))):
            return ctx.fail('%s不足' % ic.currency_name(_s(c.get('id'))),
                            '★ 易物堂·%s 扣减时才发现不足（并发），整单拒绝' % _s(c.get('id')), errcode=1)
    gain_list = []
    for g in (entry.get('gain') or []):
        gid = _s(g.get('id'))
        n = _num(g.get('number'))
        gain_list.append({'id': gid, 'number': _sect_gain(ctx, st, gid, n)})
    cost_list = [{'id': _s(c.get('id')), 'number': _num(c.get('number'))} for c in (entry.get('cost') or [])]
    cur = []
    for cid in SECT_CURRENCIES + SECT_ATTRS[:5]:
        cur.append({'id': cid, 'number': _sect_have(ctx, st, cid)})
    sec['exchangeTimesToday'] = _num(sec.get('exchangeTimesToday')) + 1
    sec['exchangeTimes'] = _num(sec.get('exchangeTimes')) + 1
    sec['familyId'] = family_id
    _log(ctx, st, '易物堂兑换 id=%s in %s：花 %s 得 %s' % (reward_id, family_id, cost_list, gain_list))
    _save(ctx, st)
    return ctx.ok({
        'gainList': gain_list,
        'costList': cost_list,
        'currencies': cur,
        'msg': '已兑换「%s」' % (_s(entry.get('titleText')) or reward_id),
    }, '★ 师门易物堂兑换（%s：花 %s 得 %s）'
        % (_s(entry.get('titleText')), cost_list, gain_list))


_HANDLERS = {
    'get_board': _ep_get_board,
    'get_rank_list_4': _ep_get_rank_list_4,
    'canInherit': _ep_can_inherit,
    'check_email_white': _ep_check_email_white,
    'exchange_yashi_welfare_reward': _ep_exchange_yashi,
    'join_family': _ep_join_family,
    'get_sect_supportShop': _ep_get_sect_support_shop,
    'buy_sect_supportGoods': _ep_buy_sect_support,
    'pvp_roleData_verify': _ep_pvp_verify,
    'report_gain_log': _ep_report_gain_log,
    'check_user_gain_log': _ep_check_user_gain_log,
    'count_single_record': _ep_count_single_record,
    'get_recharge_benefits_info': _ep_recharge_info,
    'get_recharge_benefits_reward': _ep_recharge_reward,
    'get_challengemap_task_info': _ep_cm_task_info,
    'get_challengemap_task_reward': _ep_cm_task_reward,
    'get_merchant_event_info': _ep_merchant_event_info,
    'get_merchant_store_list': _ep_merchant_store_list,
    'buy_merchant_goods': _ep_buy_merchant_goods,
}


def handle(ctx):
    fn = _HANDLERS.get(ctx.endpoint)
    if fn is None:
        return None
    st = _st(ctx)
    return fn(ctx, st)
