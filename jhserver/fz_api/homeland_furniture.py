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
"""家园「家具 / 房间改造 / 事务 / 悬兵洞藏衣阁」模块 —— 1:1 还原她的接口契约。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
一、每个接口：上行参数 / 下行 `data.字段`（都从她 assets/src 里逐行读出来的）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

【putin_furniture】`HttpManager:putinFurniture(mid,roomId,furnitureId,extra,localVer)`
  上行 `{mid, fjId, jjId, extra, ver}`
  调用方 `FurnitureModel:palceUserMap`（FurnitureModel.lua:297-345）读：
    data.furn_info  → 对象。喂给 `FurnitureModel:initFurnitureForUserMap(map, data.furn_info)`
    data.furn_info.itype → **数字**。`map:addFurTypeCount(data.furn_info.itype, 1)`
                           → `BaseMap:addFurTypeCount` 里 `math.abs(furType)` ⇒ nil 会崩
    data.ver        → **数字**。写回 `sCk_ver["homeland"]`（下次上行的 ver）

【remove_furniture】`HttpManager:removeFurniture(mid,fid,localVer)`
  上行 `{mid, fid, ver}`
  调用方 `FurnitureModel:pickUpUserMap`（:105-175）/ `FurnitureModule["假人销毁"]`（:1063）
    data.ver → **数字**（同上写回 sCk_ver）

【upload_furniture_extra】`HttpManager:uploadFurnitureExtra(mid,attr)`
  上行 `{mid, attr}`，attr 是**数组**：`{ {fid=家具实例id, attr={...}}, ... }`
  调用方 `SkillXiuLianUtil.lua:314` / `XiangLuModel.lua:518,550` / `XiuLianSystem.lua:1000`
    只判 errcode，**不读 data**

【revamp_room_attr】`HttpManager:revampRoomAttr(fjId,mid,attr)`
  上行 `{fjId, mid, attr}`（attr 是对象，如 `{desc=...}`）
  调用方 `HomelandRoomUtil.lua:590,631`（书房 / 仓库描述）只判 errcode，**不读 data**

【transform_room】`HttpManager:transformRoom(fjId,mid,attr,point,upload)`
  上行 `{fjId, mid, attr, upload, point}`；attr 是**房间模板整行**（含 roomid / roomname /
   upgradecost / furniturelimit …），point 就是 `attr.upgradecost`
  调用方 `RoomUpgradeModel:upgradeRoom`（RoomUpgradeModel.lua:71-126）读：
    data.specialFurn → **数组**（`if data.specialFurn and not MapIsEmpty(...) then for k,furn in pairs(...)`）
                       数组元素 = 家具实例（下面 `map_furniture` 同结构），代码还会给它塞 `furn.fjId = fjId`
    data.remove_point → **数字**。`RichPrint("main","您花费了"..data.remove_point.."银票。")`

【update_home_attr】`HttpManager:updateHomeAttr(mid,fj_update,pr_update,jj_update,cost)`
  上行 `{mid, fj_update, pr_update, jj_update, cost}`
    fj_update:  `roomId  → {isdeleted="Y", up="", down="", ...}`（RoomRemoveModel:59-78）
    pr_update:  `rwId    → {fjId=新房间}`（RoomRemoveModel:110）
    jj_update:  `fid     → {isdeleted="Y"}`（家具 id 去掉 "f_" 前缀，RoomRemoveModel:113-118）
    cost:       `{value=num, unit="yinpiao"}`（TaiQingTaiModel:163-166 也走这个接口）
  调用方 `RoomRemoveModel:removeRoom`（:158-219）/ `TaiQingTaiModel:showTaiQingTai`（:181）
    只判 errcode，**不读 data**

【push_affair】`HttpManager:pushAffair(affairTb)` —— affairTb 就是整个正文
  上行 `{userid, affair_id, affair_val, biz_type, from_id, objId, [expired_time, count]}`
  来源 `HomelandRoomUtil:currRoomCanExtend`（:416-425）/ `AffairFactory`（:27-110）
    affair_id: 1房屋升级 2地税 3仆人发薪 4门客发薪 5求购 6拜访 7闯门 8邀请函 9仆人离开
               10土地回收 11土地转让 12异常离开 13登门拜年 14安闲而游（Affair.lua:79-114）
  调用方只判 errcode，**不读 data**

【process_affair】`HttpManager:processRoomAffair(aid,deal_type,process_type)`
  上行 `{aid, deal_type, process_type}`；deal_type = "read" | "process"
  调用方 `Affair:processEvent`（Affair.lua:221-246）：回调 **只判 errcode**，data 可选

【process_pay_affairs】`HttpManager:processPayAffairs(aids)` —— aids 是**数组**
  调用方 `RoomAffairLayer:initRegisterTextAndButtonComfirm`（:202-235）
    只判 errcode，**不读 data**

【get_affair_list】URL 是 `get_affair_list/<limit>`（HttpManager.lua:2527）
  上行 `{biz_type, mid}`；`ctx.args[0]` = limit
  调用方 `GuanJiaModule["房屋事务"]`（:283-318，biz_type=1，limit=10）→ `RoomAffairLayer:showLayer(data)`
        `HomelandModule:getPostmanAffair`（:880）/ `["信差事务"]`（:210，biz_type=3，limit=5）
    ★ data **必须是数组**：`RoomAffairLayer:initAffairList` 里
      `table.sort(server_data, ...)` + `ipairs`，给对象直接崩
    ★ 每条元素的字段（`Affair:create` → `Affair:init` → `initByConf` 全量读）：
      id(**数字**, `processRoomAffair(self.id,...)`) / affair_id(**数字**,决定文案与类型)
      biz_type(**数字**,`a.biz_type == 1` 比较的是数字) / from_id(**字符串**,
        `affair.from_id == tostring(User:getUserId())`) / affair_val(**对象**) /
      is_read(**数字** 0/1) / is_handle(**数字**) / is_local(**数字**) / create_time(**字符串**,排序比大小)
      另有按 affair_id 分支要的：
        affair_id=2 地税: affair_val.pay_time(数字) / pay_unit("yinpiao"/"yuanbao") / pay_base(数字)
        affair_id=3,4 发薪: affair_val.pay_time / pay_base / pay_unit / rwId / name
        affair_id=5 求购: affair_val.dpId / from_name / number；from_id==自己时还要 state(0/1/2)
        affair_id=12 异常离开: affair_val.number(数字) / unit / name
        affair_id=13 拜年: affair_val.visit_time(数字) / gift_type(数字) / from_name
        affair_id=14 安闲而游: affair_val.rwId / name / rest_time(数字)
        其余(6,7,8,9,10,11): affair_val.from_name / name / jobType / location

【restore_user_map】`HttpManager:restoreUserMap(mid)` 上行 `{mid}`
  调用方 `RoomRenovationLayer:setRestoreButton`（:343-356）只判 errcode，**不读 data**

【upload_map_extra】`HttpManager:uploadMapExtra(mid,attr,point)` 上行 `{mid, attr, point}`
  调用方 `DuiLianLayer:setChangeButton`（:198-219，attr={couplet=对联id}）
        `DamenRenovationLayer:setChangeButton`（:271-291，attr={doorId=大门id}）
    data.remove_point → **数字**。`self._currYinPiao - data.remove_point`

【use_homebw】`HttpManager:useHomeBw(zc_val,prId,mid,bwid)` 上行 `{zc_val,prId,mid,bwid}`
  调用方 `ServantRewardLayer.lua:239-282`（宝物赏赐）读：
    data.defaultZhongCheng → **数字**（`HomelandRoleUtil:updateFidelity`）
    data.trait             → **对象**（`DeblockRoleTrait` 里 `for k,v in pairs(traits) do role[k]=v`）
    data.activity          → **对象**（`for k,v in pairs(data.activity)`，值是数字）

【get_client_data】`HttpManager:getClientData(tb)` 上行 `{type, offset, count}`
  调用方 `FurnitureModule["查看悬兵洞"/"查看藏衣阁"]`（:172,245）
        `NewShenBingLayer:ButtonXuanbing/ButtonCangyi`（:238,272）读：
    data.flag → **数字**（1=新版界面，非 1 走 `XuanBingDongOld:show(data.item)`）
    data.item → `XuanBingDongOld:setRightList` 里 `for k,v in pairs(items)` 读 `v.itemId`/`v.info`
                ⇒ 给**对象**（key=服务器物品id，value=`{itemId, info}`），不是数组

【get_ckitems_list_by_uid】`HttpManager:getCkItemsListByUid(uid,ckname)`
  上行 `{uid, ckname}`（ckname = "xuanbingdong" | "cangyige"）
  调用方 `FurnitureModule["查看悬兵洞"/"查看藏衣阁"]`（:213,293）：
    `XuanBingDong:showLayer(data.list, collectScore)` / `UserArmorItemLayer:showLayer(data.list, ...)`
    data.list → **数组**；`UserEquipItemLayer:initList` 读 `v.total`/`v.itemId`/`v.update_time`

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
二、内容来自她哪张表（**没有一处是我编的**）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
* `res/script/others/familylist.lua`
    ["家具"]      450 件：`jjId`(真键) `name` `dsc` `itype` `grade` `price` `shouqi`
                  `usepossible` `useName` `usedsc` `shouqitext` `fangzhitext` `takelimit`(可放房间)
    ["普通房间"]  42 条：`roomid`(ptfangjianNNN) `name` `desc` `furniturelimit` `upgradecost`
    ["特殊房屋"]  26 条：`roomid`(tsfangjianNNN) `roomname` `roomtype` `roomdsc` `furniturelimit`
                  `upgradecost` `upgrade1/2` `neizhiitem`(改造后内置家具) `flimit`(家具类型白名单)
    ["特殊房间类型"] `roomtype` 中文 → `admit`（建造上限）。★ 表键从 22 起**不等于**房型号；
                  房型号的唯一权威是 `特殊房屋[].roomid`（见 `_room_type_of`）。
    ["对联"]      23 条：`id` `dsc` `cost` `roomdsc` `doordsc`
    ["大门信息"]  31 条：`doorid` `doorname` `doorcost` `doordsc` `doorroomdsc`
* `res/script/map/mapItemAttr/homeland.lua` 484 条：`id`(==jjId) `name` `dsc` `type="家具"`
  （`Item:initOneItem` 的 `itemList["homeland"]`，她客户端就是靠它把 jjId 变成物品的）

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
三、★ `map_furniture(ctx, mid)` —— 接到 `get_user_map` 的 `roomfurniture`
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
她客户端路径：`UserMap:initFurniture(map, mapInfo.roomfurniture)`
            → `FurnitureModel:initFurnitureForUserMap(map, furnitrue)`
            → `FurnitureModel:initFurnitureData(map, furniture)`

`initFurnitureData` **真正读到的**（漏一个就 `error()`，而错在应答回调里会被 xpcall
吞掉 ⇒ **客户端 UI 整体卡死**，不是弹错）：
    furniture.jjId   —— 必须是她表里的**真键**。
                        `Item:getOneItemByKey(jjId)`；为空只 print，
                        但下面 `FurnitureModel:initItemData` 里
                        `if not res_data then assert(false, "家具表中不存在"..id) end` ⇒ **硬崩**
    furniture.fjId   —— 必须非 nil 且**是 maproom 里真存在的 fjId**
                        （`UserMap.lua:214` 若 `map.room[fjId]==nil` ⇒ `error("数据错误, 房间ID…不在副本内")`）
    furniture.fid    —— 拼 `id = "f_" .. furniture.fid`，并 `table.insert(room.roleList, "f_"..fid)`
                        ⇒ 同一房间内 **fid 必须唯一**，否则 `map.roles` 互相覆盖
    furniture.itype  —— 数字（`map:addFurTypeCount(itemInfo.itype,1)` → `math.abs()`）
    furniture.extra  —— 对象（`initChuWuXiang` 读 `item.extra.itemId`；`initRoleItem` 读
                        `item.extra.durable`）⇒ 给 `{}`，别给 nil / 字符串
    furniture.conditionAndResults —— 她那边 `if not furnitrue.conditionAndResults then ... = {}` 会补，
                        但我们照样给 `{}`，省一次判断
    其余字段（name/dsc/itype/iType/grade/shouqi/usepossible/useName/fangzhitext…）她那边
    全部用 `Item:getOneItemByKey(jjId)` + `familylist["家具"][jjId]` 自己覆盖，
    我们多给无害（`Helper:tableCover` 不覆盖已有值）、少给不崩 —— 所以这里**按她表原样给全**。

返回：`roomfurniture` 数组（**数组！**她 `for k,itemInfo in pairs(...)` 也吃对象，但数组更稳）。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
四、状态（**我自己的文件名，绝不和 homeland_person.py / 服务端抢键**）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`work/homeland_home_state.json`：
    {
      "ver": 3,                        # 版本号（她 sCk_ver["homeland"] 要的数字）
      "homes": {
        "<mid>": {
          "furniture": [ {fid, jjId, fjId, itype, extra, ...} ],   # 已摆放
          "rooms":     { "<fjId>": {roomType, desc, ...} },          # 改造过的房间
          "map_extra": { doorId, couplet },                          # 大门 / 对联
          "affairs":   [ {id, affair_id, biz_type, ...} ],           # 事务
          "special":   [ "<jjId>" ],                                 # 已由房间改造内置的家具
          "homebw":    [ {prId, bwid, zc_val} ]                      # 已赏赐的家园宝物
        }
      }
    }
`homes` 里的键是 mid ⇒ 每个家园各自记账，`map_furniture` 能精确按 mid 取。
"""

import json
import os
import sys
import time

NAME = 'homeland_furniture'
TITLE = '家园·家具/房间改造/事务'
ENDPOINTS = [
    'putin_furniture', 'remove_furniture', 'upload_furniture_extra',
    'revamp_room_attr', 'transform_room', 'update_home_attr',
    'push_affair', 'process_affair', 'process_pay_affairs',
    'get_affair_list', 'restore_user_map', 'upload_map_extra',
    # ★ `use_homebw`（珍宝赏赐）**已让给 `homeland_person`**：
    #   它的语义是"给某个仆人加忠诚度"，账本（`defaultZhongCheng` / 每日次数 /
    #   特性解锁）全在 `homeland_person_state.json`，放在这边只能自己再存一份假账。
    #   原来这里回的是 `{'defaultZhongCheng': 累计增量}`，没有上限、没有日限、
    #   没有 errcode 1/2/3 —— 客户端那三条分支（需拥有珍宝 / 已达上限 / 今日够多）
    #   永远走不到。见 `homeland_person._use_homebw`。
    'get_client_data', 'get_ckitems_list_by_uid',
    # ★★ 2026-10-21：玄兵洞 / 藏艺阁「存兵」的上行口（`upload_client_data`）。
    #   以前全仓库没有实现 ⇒ 落 `_PERMISSIVE_ACTIONS` 的宽容兜底回 errcode=1
    #   ⇒ 客户端 `XuanBingDongOld.lua:205` / `CangYiGeOld.lua:174` 恒走
    #   `PopText(errmsg)` 分支，**神兵/藏品根本存不进洞**（只读的
    #   `get_ckitems_list_by_uid` 反而早写好了，没有写入方）。
    'upload_client_data',
]

# ★ 自己的状态文件（不带中文值以外的花活，纯 ASCII 结构 + 中文 name 字段）
STATE = 'homeland_home_state.json'

# 资源根（她自己的表）
_RES = _fz_res()
_FAMILYLIST = os.path.join(_RES, 'others', 'familylist.lua')
_HOMELAND_ITEMS = os.path.join(_RES, 'map', 'mapItemAttr', 'homeland.lua')

# 她 `familylist["家具"]` 的 itype → 中文（`FurnitureModel:getItypeCN`，FurnitureModel.lua:448-485）
ITYPE_CN = {
    0: '普通家具', 1: '床', 2: '书案', 3: '药炉', 4: '蒲团', 5: '熔炼炉',
    6: '储物箱', 7: '土地', 8: '背包木人', 9: '副本木人', 10: '永久木人',
    11: '灶台', 12: '门', 13: '饰品箱', 14: '茶案', 15: '井', 16: '饭桌',
    17: '庭院', 18: '锻造炉', 19: '墙壁', 20: '衣柜', 21: '晶台', 22: '书柜',
    23: '香炉', 24: '假人', 25: '梦境香炉', 26: '神功书案', 27: '神功书架',
}

# 装饰用的普通家具（itype=0 共 326 件）—— 给新家园铺一批**真书桌/真挂画**，
# 免得一进屋四面墙。全是 `familylist["家具"]` 里的真键。
_FILLER_JJID = [
    'zhuozi001', 'zhuozi004', 'zhuozi010', 'zihua030', 'zihua031',
    'zhuozi002', 'zhuozi006', 'zhuozi014', 'zihua032', 'zihua033',
]

# 房间内置家居只认官方 `特殊房屋.neizhiitem`（#2）。
#   以前这里还有一份 `_ROOM_FALLBACK`：其中 7 类与官方 neizhiitem 重复，
#   另外 3 类（客房 tsfangjian012 / 仓库 tsfangjian005 / 练功房 tsfangjian009）
#   官方**本来就没有**内置家具 —— 补它们属于私服自造行为，已删除。
_PAY_UNIT_CN = {'yinpiao': '银票', 'yuanbao': '元宝'}

# ★ 2026-10-26（玩家反馈「香炉放下后变成固定建筑无法回收」）：
#   `familylist["家具"]` 里有 20 件 `shouqi=0` 的固定设施；官方**没有售卖入口**，
#   但私服隐居地家具商鲁班余把家具表全量上架，玩家买到了香炉却收不回来。
#   下面这三类在客户端有专门的「收起」语义（香炉 / 梦境香炉 / 神功书案），
#   服务端放行；其余 shouqi=0 仍按固定设施拒绝。
_FIXED_COLLECTIBLE_ITYPES = frozenset((23, 25, 26))




def _payload(ctx, data, note):
    """`ctx.ok` 的**数组安全**包装。

    ★ 坑（实测）：`fz_api.Ctx.ok`（`__init__.py:106-108`）里有
        `if 'dataVer' not in data: data = dict(data); data['dataVer'] = ...`
      给 `list` 就直接
        `ValueError: dictionary update sequence element #0 has length 13; 2 is required`
      ⇒ 整个接口 500。而 `get_affair_list` 的 `data` **必须是数组**
      （`RoomAffairLayer:initAffairList` 里 `table.sort(server_data,…)` + `ipairs`）。
      所以数组这里**照抄 `Ctx.ok` 的逻辑**自己做应答（`errcode:0` + 原样数组 + `dataVer`），
      避开那个 `dict()`。服务端 `fz_boot_server.py:140-152` 的 `enc_session` 直接
      `json.dumps(obj)`，数组能正常编码。
      万一 deps 里没有 `enc_session`（单测环境），退回 dict（客户端 `MapIsEmpty` 判空，
      不会崩，只是面板空 —— 总比 500 好）。
    """
    if isinstance(data, list):
        deps = getattr(ctx, 'deps', None) or {}
        enc = deps.get('enc_session')
        ndv = deps.get('next_dataver')
        if callable(enc) and callable(ndv):
            return enc({'errcode': 0, 'data': data, 'rand_t': time.time()}), note
        return ctx.ok({'list': data}, note)
    return ctx.ok(data, note)


# ===========================================================================
# 一、她自己的表
# ===========================================================================
def _lua(path):
    """用 `fz_luatable` 解她的表；任何异常都不让接口挂掉。"""
    try:
        import fz_luatable
        return fz_luatable.load_lua_table(path) or {}
    except Exception:                          # noqa: BLE001
        return {}


def _tables():
    """一次性把用得到的表都读进来（进程内缓存）。"""
    t = _tables.__dict__.get('_c')
    if t:
        return t
    fam = _lua(_FAMILYLIST)
    t = {
        'furniture': fam.get('家具') or {},          # jjId → 家具行
        'normal_room': fam.get('普通房间') or {},     # ptfangjianNNN → 行
        'special_room': fam.get('特殊房屋') or {},    # 数字键 → 行（roomid=tsfangjianNNN）
        'room_kind': fam.get('特殊房间类型') or {},   # 数字键 → {roomtype,admit}
        'duilian': fam.get('对联') or {},
        'door': fam.get('大门信息') or {},
        'item': _lua(_HOMELAND_ITEMS),               # jjId → 物品行（Item:initOneItem 用的那张）
    }
    _tables._c = t
    return t


def furniture_templates():
    """她 `familylist["家具"]` 的全部 450 件（附上 `mapItemAttr/homeland.lua` 的行）。"""
    t = _tables()
    out = []
    for key, row in t['furniture'].items():
        if not isinstance(row, dict):
            continue
        r = dict(row)
        r.setdefault('jjId', r.get('id') or key)
        it = t['item'].get(r['jjId'])
        if isinstance(it, dict):
            for k, v in it.items():              # 物品行只补缺，不覆盖家具行
                r.setdefault(k, v)
        r.setdefault('type', '家具')
        r['iType'] = ITYPE_CN.get(_int(r.get('itype'), 0), '普通家具')
        out.append(r)
    return out


def furniture_by_jjid():
    d = furniture_by_jjid.__dict__.get('_c')
    if d is None:
        d = {}
        for r in furniture_templates():
            d[str(r.get('jjId'))] = r
        furniture_by_jjid._c = d
    return d


def _deco_pool(roomtype):
    """能给这间房摆的**装饰家具**（itype=0 的普通家具）。

    ★ 必须先按房间 `takelimit` + `flimit` 过滤：她 `familylist["家具"]` 里
      `zhuozi001`（书桌）的 takelimit 只有书房/客房那些，**摆不进长廊**；
      而 `zhuozi004`（八仙桌）就含 `ptfangjian001`。所以不能拿一个固定清单硬塞。
    """
    key = 'deco_' + _s(roomtype)
    c = _deco_pool.__dict__.get(key)
    if c is not None:
        return c
    pref, rest = [], []
    # ① 手挑的装饰（书桌 / 挂画 / 翘头案）
    for k in _FILLER_JJID:
        r = furniture_by_jjid().get(k)
        if r is not None and _placeable(roomtype, r):
            pref.append(r)
    # ② 她表里**其余 itype=0 的家具**里挑最像摆设的：
    #     - 优先有 `dsc` 的（陈设/字画/摆件一般都有描述，兵器类 `bingqiNNN` 多半没有）
    #     - 其次按 `price` 降序（贵的更像摆设）、`jjId` 升序保证稳定
    cand = []
    for r in furniture_templates():
        if _int(r.get('itype'), 0) != 0:
            continue
        if not _placeable(roomtype, r):
            continue
        cand.append(r)
    cand.sort(key=lambda r: (0 if _s(r.get('dsc')) else 1,
                             -_int(r.get('price'), 0), _s(r.get('jjId'))))
    # 手挑的以后不再重复
    pref_ids = {_s(r.get('jjId')) for r in pref}
    rest = [r for r in cand if _s(r.get('jjId')) not in pref_ids]
    out = pref + rest
    _deco_pool.__dict__[key] = out
    return out


def _room_rows():
    """全部房间模板：roomid → 行（普通 + 特殊各补上自己的键名）。"""
    t = _tables()
    out = {}
    for _, row in t['normal_room'].items():
        if isinstance(row, dict) and row.get('roomid'):
            r = dict(row)
            r['roomdsc'] = r.get('roomdsc') or r.get('desc') or ''
            out[r['roomid']] = r
    for _, row in t['special_room'].items():
        if isinstance(row, dict) and row.get('roomid'):
            r = dict(row)
            r['name'] = r.get('name') or r.get('roomname') or ''
            out[r['roomid']] = r
    return out


def _room_type_of(roomid):
    """`tsfangjianNNN` ←→ `特殊房屋` 的中文 roomname（familytype 的 roomId 就是 roomid）。

    ★★ 2026-11-15：以前按 `特殊房间类型` 的**表键**取
      （`tsfangjian%03d' % number`），但那张表的键从 22 起就和房型号错位
      （键 22=玉露泉 实为 `tsfangjian023`，键 26=昭阳轩 实为 `tsfangjian027`）。
      昭阳轩因此被当成翠微湖，内置家具变湖心亭。现在直接读 `特殊房屋`
      的 roomid → roomname（客户端按的也是这张表）。
    """
    if not isinstance(roomid, str) or not roomid.startswith('tsfangjian'):
        return ''
    row = _room_rows().get(roomid) or {}
    return (row.get('roomname') or row.get('name') or '')


def _door_list():
    t = _tables()
    out = [dict(v) for v in t['door'].values() if isinstance(v, dict)]
    out.sort(key=lambda d: _int(d.get('doorcost'), 0))
    return out


def _duilian_list():
    t = _tables()
    out = [dict(v) for v in t['duilian'].values() if isinstance(v, dict)]
    out.sort(key=lambda d: _int(d.get('cost'), 0))
    return out


def _int(v, default=0):
    """她那一堆 `a+1` / `a<b` 的地方，给字符串会崩 ⇒ 一律转数字。"""
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _s(v, default=''):
    if v is None:
        return default
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return '1' if v else '0'
    if isinstance(v, (int, float)):
        return '%d' % v if float(v).is_integer() else str(v)
    return default


def _num_list(v):
    """`aids` / `fids` 之类的数组参数。

    ★ 除了真数组和 `1,2,3`，还要吃 **JSON 数组字符串** `'[2,3]'`：
      真实上行是 JSON（`aids=[2,3]`），但探针/手搓请求会把整段 JSON 当字符串塞进来，
      老写法按逗号切会得到 `['[2', '3]']` ⇒ 全部转成 -1 ⇒ **一条都不匹配**（已实测）。
    """
    if isinstance(v, (list, tuple)):
        return [_int(x, -1) for x in v]
    if isinstance(v, str):
        s = v.strip()
        if s.startswith('['):
            import json
            try:
                o = json.loads(s)
                if isinstance(o, list):
                    return [_int(x, -1) for x in o]
            except Exception:                  # noqa: BLE001
                pass
            s = s.strip('[]')
        return [_int(x, -1) for x in s.replace('，', ',').split(',') if x.strip() != '']
    if v is None:
        return []
    return [_int(v, -1)]


def _dict(v):
    """给对象的字段一律保证是 dict（给字符串会 `attempt to index`）。"""
    if isinstance(v, dict):
        return v
    if isinstance(v, str):
        import json
        try:
            o = json.loads(v)
            return o if isinstance(o, dict) else {}
        except Exception:                      # noqa: BLE001
            return {}
    return {}


def _obj_list(v):
    """给数组的字段一律保证是 list。"""
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        # 她有的地方传 `{[roomId]={...}}` 的字典，转成带 key 的数组
        return [dict(x, roomId=k) if isinstance(x, dict) else {'roomId': k, 'value': x}
                for k, x in v.items()]
    return []


# ===========================================================================
# 二、状态
# ===========================================================================
def _state(ctx):
    st = ctx.load_json(STATE, None)
    if not isinstance(st, dict):
        st = {}
    st.setdefault('ver', 1)
    if not isinstance(st.get('homes'), dict):
        st['homes'] = {}
    return st


def _home(st, mid):
    """取（必要时新建）某个家园的账本。"""
    if not isinstance(st.get('homes'), dict):
        st['homes'] = {}
    key = _s(mid) or '0'
    h = st['homes'].get(key)
    if not isinstance(h, dict):
        h = {}
        st['homes'][key] = h
    h.setdefault('furniture', [])
    h.setdefault('rooms', {})
    h.setdefault('affairs', [])
    h.setdefault('special', [])
    h.setdefault('homebw', [])
    h.setdefault('map_extra', {})
    # 内置件标记 / 已付款标记 / 已收起内置件计数。`_ensure_builtin` 与
    # `remove_furniture` 都依赖它们，老档缺键时在这里补齐。
    h.setdefault('furn_builtin', {})
    h.setdefault('furn_paid', {})
    h.setdefault('builtin_removed', {})
    if not isinstance(h['furniture'], list):
        h['furniture'] = []
    if not isinstance(h['rooms'], dict):
        h['rooms'] = {}
    if not isinstance(h['affairs'], list):
        h['affairs'] = []
    if not isinstance(h['furn_builtin'], dict):
        h['furn_builtin'] = {}
    if not isinstance(h['furn_paid'], dict):
        h['furn_paid'] = {}
    if not isinstance(h['builtin_removed'], dict):
        h['builtin_removed'] = {}
    return h


def _bump_ver(st):
    st['ver'] = _int(st.get('ver'), 1) + 1
    return st['ver']


def _affair_id(h):
    """给她一条事务分配 id（`processRoomAffair(self.id, ...)` 要数字）。"""
    mx = 0
    for a in h['affairs']:
        if isinstance(a, dict):
            mx = max(mx, _int(a.get('id'), 0))
    return mx + 1


# ===========================================================================
# 三、地图房间（从 `fz_homeland_map` 拿，保证 fjId 在 maproom 里真的存在）
# ===========================================================================
def _map_rooms(ctx, mid):
    """返回 [ {fjId, name, roomType, link{...}} ] —— 就是 `get_user_map` 下发的房间。

    ★ 必须用**同一个生成器**：`UserMap.lua:214` 一旦发现 `map.room[fjId] == nil`
      就 `error("数据错误, 房间ID…不在副本内")` ⇒ 应答回调里被 xpcall 吞掉 ⇒ 客户端卡死。
    """
    try:
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if here not in sys.path:
            sys.path.insert(0, here)
        import fz_homeland_map as H
        data = H.build_user_map(mid, ctx=ctx)
        rooms = []
        for r in data.get('maproom') or []:
            if isinstance(r, dict) and r.get('fjId'):
                rooms.append(r)
        if rooms:
            # ★★ 2026-10-21：**扩建**出来的房间不在房契户型里（`build_user_map` 不知道它们）
            #   ⇒ 这里追加，否则家具摆不进扩建房（"房间找不到"）。
            # ★★ 2026-10-25（「拆房又建到别处就进不去」）：光追加不够 ——
            #   `patch_maproom` 还会**剔除已拆房间**并把悬空连接摘掉。这里原来只追加、
            #   不剔除 ⇒ 家具/家具判定仍把"已拆房间"当合法 ⇒ 家具继续挂在那间房上
            #   ⇒ 客户端 `initFurniture` → `addRoomRole(fjId)` 拿不到房间 ⇒ nil 索引。
            #   统一走 `patch_maproom(persist=False)`：与客户端下发**同一套**裁剪规则。
            try:
                patch_maproom(ctx, mid, rooms, persist=False)
            except Exception as _e:             # noqa: BLE001
                try:
                    ctx.log('家园家具：房间裁剪失败（按原始户型）%s' % _e)
                except Exception:               # noqa: BLE001
                    pass
            return rooms
            return rooms
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('家园家具：地图生成器取房间失败（%s），退回 familylist 顺序' % e)
        except Exception:                      # noqa: BLE001
            pass
    # 兜底：按 familytype 的读序手搓房间 id / 类型（houseId 名字近似，够用）
    t = _tables()
    rows = _room_rows()
    out = []
    for i, rid in enumerate(['fb320_%02d' % n for n in range(1, 10)]):
        rows_i = list(rows.keys())
        rt = rows_i[i % len(rows_i)] if rows_i else ''
        out.append({'fjId': rid, 'name': t['special_room'].get(str(i + 1), {}).get('roomname', '房间'),
                    'roomType': rt, 'link': {}})
    return out


def _entry_room(ctx, mid):
    """入口房间 = `specialid==1` 那间（房契户型里就是「屋外」），拿不到就用第一个。"""
    rooms = _map_rooms(ctx, mid)
    if not rooms:
        return ''
    # build_user_map 已经把「屋外」排在读序首位（specialid=1 起点）
    for r in rooms:
        if _room_type_of(r.get('roomType') or '') in ('屋外',):
            return r['fjId']
    return rooms[0]['fjId']


def _room_tpl(roomtype):
    """roomType(tsfangjianNNN) → 房间模板行。"""
    return _room_rows().get(roomtype or '') or {}


def _eff_room_type(h, room):
    """这个房间**现在**是什么房型（改造过的以我们记的为准）。

    ★ 为什么需要：`get_user_map` 每次都拿 `fz_homeland_map.build_user_map(mid)` 按房契户型
      **重新生成** `maproom`（那是服务端的活，不在本模块），它不认识我们记的改造结果。
      所以「改造过的房型」只存在本模块状态里 ⇒ 摆放校验 / 家具上限都要叠一层。
      读的键是 `roomType`（客户端 `map.room[fjId].roomType` 用的是它；
      `transform_room` 上行给的却是 `roomid`，两个都认）。
    """
    rid = _s(room.get('fjId'))
    rec = (h.get('rooms') or {}).get(rid) or {}
    if _s(rec.get('isdeleted')).upper() == 'Y':
        return ''
    return _s(rec.get('roomType') or rec.get('roomid')) or _s(room.get('roomType'))


def _furn_limit(roomtype):
    """`HomelandRoomUtil:getRoomFurnitureLimit` —— 房间能放几件家具。"""
    return _int(_room_tpl(roomtype).get('furniturelimit'), 4)


def _can_place_type(roomtype, itype):
    """`HomelandRoomUtil:checkCanPlaceFurnitureType` —— 特殊房间的 flimit 白名单。"""
    tpl = _room_tpl(roomtype)
    flimit = tpl.get('flimit')
    if not flimit or not isinstance(flimit, str):
        return True
    return str(_int(itype)) in [x.strip() for x in flimit.split(';') if x.strip() != '']


def _builtin_jjid(roomtype):
    """房间改造后自带的家具（`特殊房屋.neizhiitem`，可能是 `a;b;c`）。

    ★ 只认官方表；`neizhiitem` 为空 ⇒ 该房间官方就没有内置家具。
    """
    tpl = _room_tpl(roomtype)
    v = tpl.get('neizhiitem')
    return v if isinstance(v, str) and v else ''


def _builtin_list(roomtype):
    """把 `neizhiitem` 拆成家具 id 列表（田圃 `tudi01;tudi01;tudi01` 要摆 3 件）。"""
    raw = _builtin_jjid(roomtype)
    return [x.strip() for x in raw.split(';') if x.strip()]


def _placeable(roomtype, jj):
    """她那两条校验：`takelimit`（家具能进哪些房间）+ 房间 `flimit`（白名单）。"""
    if not isinstance(jj, dict):
        return False
    take = jj.get('takelimit')
    if isinstance(take, str) and take.strip():
        if (roomtype or '') not in [x.strip() for x in take.split(';') if x.strip() != '']:
            return False
    if not _can_place_type(roomtype, jj.get('itype')):
        return False
    return True


# ===========================================================================
# 四、`map_furniture` —— 摆过的家具真出现在家里
# ===========================================================================
def _furn_record(fid, jj, fjid, extra=None, **more):
    """一条 `roomfurniture` 元素。

    ★ 她 `initFurnitureData` 真读的四个字段（jjId / fjId / fid / itype）+ 一个对象
      `extra`（`initChuWuXiang` / `initRoleItem` 读），**类型全对**：
        jjId 字符串、fjId 字符串、fid 字符串、itype 数字、extra 对象。
      其余按她 `familylist["家具"]` 原样带上（她那边 `Helper:tableCover` 会用物品行覆盖）。
    """
    jj = jj or {}
    out = {
        'fid': _s(fid),
        'jjId': _s(jj.get('jjId')),
        'fjId': _s(fjid),
        'itype': _int(jj.get('itype'), 0),
        'iType': ITYPE_CN.get(_int(jj.get('itype'), 0), '普通家具'),
        'name': _s(jj.get('name'), '家具'),
        'dsc': _s(jj.get('dsc')),
        'usedsc': _s(jj.get('usedsc'), '无'),
        'useName': _s(jj.get('useName')),
        'shouqi': _int(jj.get('shouqi'), 0),
        'shouqitext': _s(jj.get('shouqitext')),
        'fangzhitext': _s(jj.get('fangzhitext')),
        'usepossible': _int(jj.get('usepossible'), 0),
        'grade': _int(jj.get('grade'), 0),
        'value': _s(jj.get('value'), ''),
        'special': _s(jj.get('special'), 'N'),
        'takelimit': _s(jj.get('takelimit')),
        'price': _int(jj.get('price'), 0),
        'type': 'item',
        'subType': '家具',
        'extra': _dict(extra),
        'conditionAndResults': {},
        # paid 表示服务端账本扣过；collectible 表示玩家放置而非内置。
        'paid': False,
        'collectible': False,
    }
    out.update(more)
    return out


def _new_fid(h):
    """她那边 `id = "f_" .. fid` ⇒ fid 在**整个副本内**唯一（否则 map.roles 互相覆盖）。"""
    used = set()
    for f in h['furniture']:
        if isinstance(f, dict):
            used.add(_s(f.get('fid')))
    # ★ 2026-10-26：`furn_paid` 里可能还有已删除家具的残留键。fid 复用会让
    #   新内置件继承旧的「已付款」标记 ⇒ 收一次凭空多一件。把残留键也算占用。
    for k in (h.get('furn_paid') or {}):
        used.add(_s(k))
    for k in (h.get('furn_builtin') or {}):
        used.add(_s(k))
    n = 1
    while str(n) in used:
        n += 1
    return str(n)


def _refund_furniture(ctx, h, records):
    """删除家具前，把「摆放时真从背包扣过」的件退回；返回退还件数。

    只认 `furn_paid`；内置件（`furn_builtin`）绝不退。调用方随后自行删记录。
    """
    paid = h.get('furn_paid') if isinstance(h.get('furn_paid'), dict) else {}
    builtin = h.get('furn_builtin') if isinstance(h.get('furn_builtin'), dict) else {}
    icm = _ic()
    n = 0
    for f in records:
        if not isinstance(f, dict):
            continue
        fid = _s(f.get('fid'))
        jjid = _s(f.get('jjId'))
        if not fid:
            continue
        if paid.pop(fid, False) and jjid and not builtin.get(fid):
            if icm is not None:
                try:
                    icm.add_count(ctx, jjid, 1)
                    n += 1
                except Exception:              # noqa: BLE001
                    pass
        builtin.pop(fid, None)
    return n


def _starter_furniture(ctx, mid, h):
    """首次进屋：只铺**官方 `neizhiitem`** 自带的家具（#2）。

    以前这里还会用 `_deco_pool` 把书桌/挂画/盆栽塞满每间房 —— 那是私服自造，
    官方只给 `neizhiitem`。现已删除，改为 `_ensure_builtin()`（幂等、可修复老档）。
    """
    _ensure_builtin(ctx, mid, h)


def _ensure_builtin(ctx, mid, h):
    """幂等补齐每间房**官方自带**的家具（不删玩家已摆的，不铺任何装饰）。

    * `neizhiitem` 支持 `a;b;c`（田圃 3 块地、调息室香炉+蒲团）；
    * 按 `takelimit` + `furniturelimit` 校验，摆不进去的跳过（官方数据本身有冲突时
      也不制造"客户端点不动的家具"）；
    * 老存档缺件时自动补 —— 这是"家里有饰品房却打不开装饰箱"的根因修复（#18）。
    """
    rooms = _map_rooms(ctx, mid)
    if not rooms:
        return False
    by = furniture_by_jjid()
    changed = False
    for room in rooms:
        rid = room['fjId']
        rtype = _eff_room_type(h, room)
        limit = _furn_limit(rtype)
        if limit <= 0:
            continue                      # 屋外/大门：官方 furniturelimit=0
        need = _builtin_list(rtype)
        if not need:
            continue
        # 这间房现有家具（按 jjId 计数）
        have = {}
        used = 0
        for f in h['furniture']:
            if (isinstance(f, dict) and _s(f.get('fjId')) == rid
                    and _placeable(rtype, by.get(_s(f.get('jjId'))))):
                used += 1
                have[_s(f.get('jjId'))] = have.get(_s(f.get('jjId')), 0) + 1
        for jjid in need:
            jj = by.get(jjid)
            if not jj or not _placeable(rtype, jj):
                continue
            want = need.count(jjid)
            # ★ 2026-11-23：玩家收起过的内置件记在 `builtin_removed`，
            #   补内置件时扣除，避免"收了又自动摆回来"。
            suppressed = _int(h['builtin_removed'].get('%s|%s' % (rid, jjid)), 0)
            base = have.get(jjid, 0) + suppressed
            while base < want and used < limit:
                fid = _new_fid(h)
                h['furniture'].append(_furn_record(fid, jj, rid))
                # 服务端独占标记：与玩家自己摆的同 jjId 家具区分（客户端不可写）。
                h.setdefault('furn_builtin', {})[_s(fid)] = True
                base += 1
                have[jjid] = max(0, base - suppressed)
                used += 1
                changed = True
                if jjid not in h['special']:
                    h['special'].append(jjid)
    return changed


#: 房间的 8 个方向键 —— 她 `UserMap:submitEnlargeRoomInfo` 里的 `transform`
#: 就是这 8 个的互逆对（up↔down / left↔right / leftUp↔rightDown / leftDown↔rightUp）。
ROOM_DIRS = ('up', 'down', 'left', 'right', 'leftUp', 'leftDown', 'rightDown', 'rightUp')
#: 方向的互逆对（她 `UserMap.lua` 里的 `transform`）—— 补"父房指向新房"时要用反向那个
ROOM_DIR_INV = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left',
                'leftUp': 'rightDown', 'rightDown': 'leftUp',
                'leftDown': 'rightUp', 'rightUp': 'leftDown'}
#: 房间扩建单价（银票/间）—— 她 `UserMap.lua:14 UserMapConstans.enlargeRoomPrice = 800`
ENLARGE_ROOM_PRICE = 800


def current_overview(ctx, mid):
    import fz_homeland_map as H
    data = H.build_user_map(mid, ctx=ctx)
    rooms = data['maproom']
    patch_maproom(ctx, mid, rooms, persist=False)
    appearance, index, entry = H.rebuild_overview(rooms, data['usermap'].get('entryRoom', ''))
    return {'mapAppearance': appearance, 'mapAppearanceIndex': index, 'entryRoom': entry}


def validate_extension(ctx, mid, attr, upload):
    rooms = _map_rooms(ctx, mid)
    by_id = {_s(r.get('fjId')): r for r in rooms}
    recs = _home(_state(ctx), mid).get('rooms') or {}
    if not isinstance(attr, list) or not isinstance(upload, list) or not upload:
        return '扩建房间数据不完整。'
    new = {_s(r.get('fjId')): r for r in attr if isinstance(r, dict) and _s(r.get('fjId'))}
    if len(new) != len(attr) or len(new) != len(upload) or set(new) & set(by_id):
        return '扩建房间编号无效或重复。'
    used = set()
    children = set()
    for row in upload:
        if not isinstance(row, (list, tuple)) or len(row) < 3:
            return '扩建连接数据不完整。'
        parent, direction, child = map(_s, row[:3])
        if parent not in by_id or direction not in ROOM_DIRS or child not in new or child in children:
            return '扩建连接无效。'
        stored = recs.get(parent) if isinstance(recs.get(parent), dict) else {}
        links = stored.get('link') if isinstance(stored.get('link'), dict) else {}
        if (parent, direction) in used or _s(by_id[parent].get(direction)) or _s(links.get(direction)):
            return '该方向已有房间，请重新选择扩建位置。'
        if _s(new[child].get(ROOM_DIR_INV[direction])) != parent:
            return '扩建房间的连接不一致。'
        used.add((parent, direction))
        children.add(child)
    return ''


def apply_extension(ctx, mid, attr, upload):
    """`extension_room` 落盘：把**扩建出来的房间**记进本模块账本。

    ★★ 2026-10-21（审计）：`map_shop.extension_room` 原来只把上行塞进
      `map_shop_state.json` 的 `room_upload` / `room_attr`，**全仓库没有任何读取方**
      ⇒ 扩建出来的房间只在客户端本地存在，**重进家园就消失**（而且一分钱不扣）。
    她 `UserMap:submitEnlargeRoomInfo`（`UserMap.lua:495-612`）上行：
      `upload = [[父房id, 方向, 新房id], ...]`
      `attr   = [ 房间模板行 + {fjId=新房id, [transform[方向]]=父房id}, ... ]`
      `point  = 间数 × 800`（银票，对话框原话「你确定要花费N银票扩建吗？」）

    这里把每间新房记进 `h['rooms'][fjId]`（带 `ext=1`），并给**父房**补
    `link[方向] = 新房`；下发时由 `patch_maproom` **追加**进 `maproom`。
    返回记录的房间数。
    """
    rooms = []
    if isinstance(attr, list):
        for r in attr:
            if isinstance(r, dict) and _s(r.get('fjId')):
                rooms.append(r)
    links = []
    if isinstance(upload, list):
        for u in upload:
            if isinstance(u, (list, tuple)) and len(u) >= 3:
                links.append((_s(u[0]), _s(u[1]), _s(u[2])))
    if not rooms and not links:
        return 0
    error = validate_extension(ctx, mid, attr, upload)
    if error:
        raise ValueError(error)
    st = _state(ctx)
    h = _home(st, mid)
    recs = h.setdefault('rooms', {})
    n = 0
    for r in rooms:
        rid = _s(r.get('fjId'))
        rec = recs.get(rid) if isinstance(recs.get(rid), dict) else {}
        rec.update({k: v for k, v in r.items() if k != 'fjId'})
        rec['fjId'] = rid
        rec['ext'] = 1                       # ★ 标记：这间是**扩建**出来的（不是房契户型）
        rec['_t'] = time.time()              # ★ 合并同房契多 mid 时用“较新的一份”
        rec['mid'] = _s(mid)
        rec.setdefault('roomType', _s(r.get('roomid') or r.get('roomType')))
        rec['roomname'] = _s(r.get('name') or r.get('roomname') or '新房间')
        rec['roomdsc'] = _s(r.get('roomdsc') or r.get('desc') or r.get('dsc'))
        rec['furniturelimit'] = _int(r.get('furniturelimit'), 4)
        recs[rid] = rec
        n += 1
    for parent, direction, child in links:
        if not parent or not child:
            continue
        prec = recs.get(parent) if isinstance(recs.get(parent), dict) else {}
        link = prec.get('link') if isinstance(prec.get('link'), dict) else {}
        # ★ 2026-10-30：父房这个方向已经有别的房间时**不许覆盖**。客户端正常情况下
        #   只让扩到空方向，但旧账/房契切换/并发重放可能带脏连接；覆盖会切断原来的
        #   通路（严重时把进宅路线打断，玩家看到的就是"某间房变成出入口"）。
        cur = _s(link.get(direction))
        if cur and cur != child:
            ctx.log('家园房间扩建：忽略覆盖连接 %s.%s=%s（已是 %s）'
                    % (parent, direction, child, cur))
            continue
        link[direction] = child
        prec['link'] = link
        recs[parent] = prec
    _bump_ver(st)
    ctx.save_json(STATE, st)
    return n


def _ext_room_rows(recs, have):
    """把 `ext=1`（扩建出来）的房间整成 `build_user_map` 那种 room 形状。

    `have` = 已经在 `maproom` 里的 fjId 集合（不重复下发）。
    纯函数：不改状态、不写盘（`_map_rooms` 也用它，那条路不该有副作用）。
    """
    out = []
    if not isinstance(recs, dict):
        return out
    for rid, rec in recs.items():
        if not isinstance(rec, dict) or not _int(rec.get('ext'), 0):
            continue
        if _s(rec.get('isdeleted')).upper() == 'Y' or _s(rid) in (have or ()):
            continue
        room = {
            'fjId': _s(rid),
            'name': _s(rec.get('roomname') or '新房间'),
            'roomType': _s(rec.get('roomType') or rec.get('roomid') or 'tsfangjian001'),
            'desc': _s(rec.get('roomdsc') or rec.get('desc') or rec.get('dsc')),
            'stepMusic': _s(rec.get('stepMusic')) or 'jiaobu',
            'dirIndex': 0, 'connectPoint': 0,
            'permission': 0, 'enterable': 1, 'visible': 1, 'canLeave': 1,
            'mapHide': 0, 'operations': {},
        }
        for d in ROOM_DIRS:
            tgt = _s(rec.get(d))
            if tgt:
                room[d] = tgt
        link = rec.get('link')
        if isinstance(link, dict):
            for d, tgt in link.items():
                if d in ROOM_DIRS and _s(tgt):
                    room[d] = _s(tgt)
        out.append(room)
    return out


def patch_maproom(ctx, mid, maproom, persist=True):
    """把**房间改造 / 拆房 / 扩建**的结果盖到服务端刚生成的 `maproom` 上。

    ★ 为什么需要：`maproom` 是 `fz_homeland_map.build_user_map(mid)` 按**房契户型**
      每次重新生成的，它不认识我们在 `homeland_home_state.json["homes"][mid]["rooms"]`
      里记的改造结果 ⇒ 改完房间再进家，看到的还是老户型（点了「改造」像是没生效）。
      这里就地改 `maproom` 的 `roomType` / `name` / `desc`，删掉已拆的房间，
      并把**扩建**出来的房间追加进去（`ext=1` 那批，见 `apply_extension`）。
    返回改了几间，方便日志。

    ★★ 2026-10-25（第 18 轮补）：新增 `persist` 开关。
      本函数除了改 `maproom`，在「反向补齐连接」时还会**写回账本并落盘**。
      而第 18 轮把 `homeland_person._rooms()` 也接上了本函数（为了让"给仆人挑房间"
      与客户端看到的地图同源）—— 那条路是**只读查询**，不该有写盘副作用，
      否则每次 `get_user_map` 会多写一次 `homeland_home_state.json`。
      `persist=False` 时：照常裁剪/追加/补连接（结果一致），但不落盘、不重复打日志。
    """
    st = _state(ctx)
    h = _home(st, mid)
    recs = h.get('rooms') or {}
    if not isinstance(recs, dict) or not isinstance(maproom, list):
        return 0
    changed = 0
    keep = []
    have = set()
    for room in maproom:
        if not isinstance(room, dict):
            continue
        rid = _s(room.get('fjId'))
        rec = recs.get(rid) if isinstance(recs.get(rid), dict) else None
        if rec and _s(rec.get('isdeleted')).upper() == 'Y':
            changed += 1
            continue                        # 已拆：不再下发这间房
        if rec:
            new_type = _s(rec.get('roomType') or rec.get('roomid'))
            if new_type and new_type != _s(room.get('roomType')):
                room['roomType'] = new_type
                changed += 1
            nm = _s(rec.get('roomname'))
            if nm:
                room['name'] = nm
            dsc = _s(rec.get('roomdsc') or rec.get('desc') or rec.get('dsc'))
            if dsc:
                room['desc'] = dsc
            # ★ 扩建出来的连接（父房 → 新房）也要盖上，否则走不过去
            link = rec.get('link')
            if isinstance(link, dict):
                for d, tgt in link.items():
                    if d in ROOM_DIRS and _s(tgt) and not _s(room.get(d)):
                        room[d] = _s(tgt)
                        changed += 1
        if rid:
            have.add(rid)
        keep.append(room)
    # ★★ 追加**扩建**出来的房间（`build_user_map` 只认识房契户型，不认识它们）
    #   ★ 追加本身是**派生数据**（每次都由账本重算），不算"需要落盘的改动"——
    #     否则每次进家园都会写一次 `homeland_home_state.json`。
    by_id = {_s(r.get('fjId')): r for r in keep if isinstance(r, dict)}
    appended = 0
    for room in _ext_room_rows(recs, have):
        keep.append(room)
        by_id[_s(room.get('fjId'))] = room
        appended += 1
    # 反向补齐：新房记了「父房在哪个方向」，也要让父房指向新房。
    # ★ 写回**账本**（不是只改派生 dict）——否则每次进家园都要重算一遍、还会误判成"有改动"。
    for rid, rec in recs.items():
        if not isinstance(rec, dict):
            continue
        # 两个来源都要看：`link[方向]`（本模块记的）与**直接方向键**（她 attr 行给的回链）
        pairs = []
        link = rec.get('link')
        if isinstance(link, dict):
            pairs.extend(link.items())
        pairs.extend((d, rec.get(d)) for d in ROOM_DIRS if _s(rec.get(d)))
        for d, tgt in pairs:
            if d not in ROOM_DIRS or not _s(tgt):
                continue
            inv = ROOM_DIR_INV.get(d)
            prec = recs.get(_s(tgt))
            if not inv or not isinstance(prec, dict):
                continue
            plink = prec.get('link') if isinstance(prec.get('link'), dict) else {}
            existing = _s(plink.get(inv))
            if existing == rid:
                continue                    # 已经补过
            # ★ 2026-10-30：这个方向已经被**别的**房间占了 ⇒ 不许覆盖。
            #   旧实现无条件写 ⇒ 扩建/脏账会把原来的通路（常常是屋外→门前→大门
            #   这条进宅链）截断，客户端看到的就是"某间房变成了出入口"。
            t = by_id.get(_s(tgt))
            if (existing and existing != rid) or (
                    isinstance(t, dict) and _s(t.get(inv))
                    and _s(t.get(inv)) != rid):
                continue
            plink[inv] = rid
            prec['link'] = plink
            recs[_s(tgt)] = prec
            if isinstance(t, dict):
                t[inv] = rid
            changed += 1
    if changed or appended:
        maproom[:] = keep
    # ★★ 2026-10-25（第 18 轮补，「拆房又建到别处就进不去」）：
    #   拆房只把房间从列表里删掉，**没有清理别的房间指向它的连接**；
    #   扩建房的连接也可能指向一个**已经不存在**的房间（父房被拆、或房契换过户型
    #   ——账本里的 rid 是按旧户型记的，`fb319_*` 与 `fb311_*` 命名空间完全不重叠）。
    #   悬空连接下发到客户端后，走到那个方向 `map.room[目标]` 是 nil ⇒ nil 索引。
    #   ⇒ 统一收口：**只保留目标确实在本次下发集合里的方向键**。
    ids = {_s(r.get('fjId')) for r in keep if isinstance(r, dict) and _s(r.get('fjId'))}
    pruned = 0
    for room in keep:
        if not isinstance(room, dict):
            continue
        for d in ROOM_DIRS:
            tgt = room.get(d)
            if _s(tgt) and _s(tgt) not in ids:
                room.pop(d, None)
                pruned += 1
    if pruned:
        changed += pruned
        ctx.log('家园房间连接清理：%d 条指向已不存在房间的连接已摘除（mid=%s）'
                % (pruned, mid))
    if changed and persist:
        # ★ 只有**真改了账本认识的东西**（改造/拆房/新补的连接）才落盘
        ctx.save_json(STATE, st)
        ctx.log('家园房间改造已生效：%d 处（mid=%s，下发 %d 间，其中扩建 %d 间）'
                % (changed, mid, len(maproom), appended))
    return changed + appended


def map_extra_for(ctx, mid):
    """`get_user_map` 应答里 `usermap.extra` 的内容（大门 doorId / 对联 couplet）。

    ★★ 2026-10-24：`upload_map_extra` 存的 `homes[mid].map_extra` 以前**没有任何
      下发通道** —— `build_user_map` 不认识它 ⇒ 改造完一重登，`usermap.extra` 为空，
      大门变回默认木门、对联消失。客户端 `UserMap:initUserMap` 正是从
      `usermap.extra` 读的（`map = tableCover(BaseMap, usermap)`）。
      boot server 的 `get_user_map` 组装处调用本函数塞回去。只读，不落盘。
    """
    try:
        st = _state(ctx)
        h = (st.get('homes') or {}).get(_s(mid) or '0')
        if isinstance(h, dict) and isinstance(h.get('map_extra'), dict):
            return dict(h['map_extra'])
    except Exception:                              # noqa: BLE001
        pass
    return {}


def map_furniture(ctx, mid):
    """`get_user_map` 应答里的 `roomfurniture` 数组。
    ★ 签名/返回被服务端 `fz_boot_server.py:1397` 这样用：
        `_lst = _f(ctx, _mid) or []`  →  `_data['roomfurniture'] = _lst`
    所以**必须**返回数组，元素字段见模块 docstring 第三节。
    """
    st = _state(ctx)
    h = _home(st, mid)
    rooms = _map_rooms(ctx, mid)
    room_ids = [r['fjId'] for r in rooms]
    room_map = {r['fjId']: r for r in rooms}
    by = furniture_by_jjid()

    # ★★ 2026-10-24（大门/对联）：大门房（`特殊房屋` roomid=tsfangjian004，
    #   `neizhiitem="door001"`）里的那扇门必须**常驻** —— 官方语义"每个家有大门"。
    #   旧实现只在「房间改造」动作里铺内置家具 ⇒ 房契模板**自带**大门房的房子
    #   （yangzhou151 湖光水色的 roomid 第 3 位就是 tsfangjian004）从建家起就没有
    #   那扇门 ⇒ 没东西可点，大门/对联改造无入口（老板："大门没法改造"）。
    #   这里补齐：缺就自动挂上一扇（幂等，不重复）。行走 `_furn_record`，
    #   `iType='门'` 让客户端 `templateByType["门"]` 命中改造按钮。
    _door_changed = False
    for r in rooms:
        if _s(r.get('roomType')) != 'tsfangjian004':
            continue
        rid = _s(r.get('fjId'))
        if not rid:
            continue
        _has = any(isinstance(f, dict) and _s(f.get('jjId')) == 'door001'
                   and _s(f.get('fjId')) == rid for f in h['furniture'])
        if _has:
            continue
        fid = _new_fid(h)
        h['furniture'].append(_furn_record(fid, by.get('door001'), rid))
        h.setdefault('furn_builtin', {})[_s(fid)] = True
        if 'door001' not in h['special']:
            h['special'].append('door001')
        _door_changed = True
        try:
            ctx.log('家园大门：自动补挂门家具（mid=%s，房 %s）' % (mid, rid))
        except Exception:                          # noqa: BLE001
            pass
    if _door_changed:
        ctx.save_json(STATE, st)

    # 旧房的家具只搬进新房允许摆放的位置。暂时没有合适房间时保留原始记录，
    # 不下发给客户端；以后有合适房间时再次尝试，避免把家具堆到屋外或丢失。
    dirty = False
    for f in list(h['furniture']):
        if not isinstance(f, dict):
            h['furniture'].remove(f)
            dirty = True
            continue
        jj = by.get(_s(f.get('jjId')))
        if jj is None:
            # jjId 丢了就按 name 反查她表里同名那件（旧实现只存了 name）
            nm = _s(f.get('name'))
            cand = None
            if nm:
                for r in furniture_templates():
                    if _s(r.get('name')) == nm:
                        cand = r
                        break
            if cand is None:
                continue  # 保留无法识别的旧记录，等待资源恢复
            f['jjId'] = cand['jjId']
            dirty = True
        # 房型变化后尽量搬到可放置的房间；没有位置时保留原记录。
        eff = _eff_room_type(h, room_map.get(_s(f.get('fjId')), {}))
        if not eff or not _placeable(eff, by.get(_s(f.get('jjId')))):
            moved = ''
            fid = _s(f.get('fid'))
            builtin = (bool((h.get('furn_builtin') or {}).get(fid))
                       and fid not in (h.get('furn_paid') or {}))
            for r in rooms:
                nrt = _eff_room_type(h, r)
                if not nrt or not _placeable(nrt, by.get(_s(f.get('jjId')))):
                    continue
                used = sum(1 for x in h['furniture']
                           if isinstance(x, dict) and _s(x.get('fjId')) == r['fjId']
                           and _placeable(nrt, by.get(_s(x.get('jjId')))))
                if builtin:
                    jjid = _s(f.get('jjId'))
                    required = _builtin_list(nrt).count(jjid)
                    existing = sum(1 for x in h['furniture']
                                   if isinstance(x, dict) and _s(x.get('fjId')) == r['fjId']
                                   and _s(x.get('jjId')) == jjid)
                    if not required or existing >= required:
                        continue
                if used < _furn_limit(nrt) or (builtin and _furn_limit(nrt) == 0):
                    moved = r['fjId']
                    break
            if moved:
                f['fjId'] = moved
                dirty = True
        if not _s(f.get('fid')):
            f['fid'] = _new_fid(h)
            dirty = True
        f['itype'] = _int((by.get(_s(f.get('jjId'))) or {}).get('itype'), 0)
        if not isinstance(f.get('extra'), dict):
            f['extra'] = {}
            dirty = True

    # 2) 每次进家都做一次**幂等**内置家具补齐（老档缺件也修；不铺装饰）
    if room_ids and _ensure_builtin(ctx, mid, h):
        dirty = True

    # ★ 2026-10-27：一次性回填历史香炉的归属（furn_paid 机制上线前摆的件
    #   没有 paid 键，客户端不显示「收起」）。判据用记录形态：
    #   · `_furn_record` 全字段（有 name/iType）⇒ 旧内置件，标 builtin，保守不收；
    #   · putin 的最小 dict（只有 fid/jjId/fjId/itype/extra）⇒ 玩家自己摆的，补 paid。
    #   已有的 paid/builtin 标记一律不动；每间家只跑一次。
    if room_ids and not h.get('furn_backfill_v1'):
        _paid_map = h.setdefault('furn_paid', {})
        _builtin_map = h.setdefault('furn_builtin', {})
        for _f in h.get('furniture') or []:
            if not isinstance(_f, dict) or _s(_f.get('jjId')) != 'xianglu001':
                continue
            _fid = _s(_f.get('fid'))
            if not _fid or _fid in _paid_map or _fid in _builtin_map:
                continue
            if 'name' in _f or 'iType' in _f:
                _builtin_map[_fid] = True
            else:
                _paid_map[_fid] = True
        h['furn_backfill_v1'] = True
        dirty = True

    if dirty:
        ctx.save_json(STATE, st)

    # 3) 输出（★ 房间必须是 maproom 里真存在的，fid 必须唯一）
    out = []
    seen_fid = set()
    for f in h['furniture']:
        if not isinstance(f, dict):
            continue
        jj = by.get(_s(f.get('jjId')))
        if jj is None:
            continue
        rid = _s(f.get('fjId'))
        if rid not in room_map:
            continue
        if not _placeable(_eff_room_type(h, room_map[rid]), jj):
            continue
        # 已拆掉的房间不再下发家具（她拆房时会把 `type=="item"` 的全清掉）
        if _s((h['rooms'].get(rid) or {}).get('isdeleted')).upper() == 'Y':
            continue
        fid = _s(f.get('fid'))
        if not fid or fid in seen_fid:
            fid = _new_fid(h)
            f['fid'] = fid
        seen_fid.add(fid)
        _owned = fid in (h.get('furn_paid') or {})
        _builtin = bool((h.get('furn_builtin') or {}).get(fid))
        if not _owned and not _builtin:
            # 老档可能没有 furn_builtin 标记：同房型 neizhiitem 含该 jjId 就是内置件。
            _builtin = _s(f.get('jjId')) in _builtin_list(
                _eff_room_type(h, room_map.get(rid, {})))
        rec = _furn_record(fid, jj, rid, f.get('extra'),
                           paid=bool((h.get('furn_paid') or {}).get(fid)),
                           # ★ 2026-11-23：shouqi=1 的内置件（木板床/草垫）也可收起，
                           #   收起后不再自动补回；固定设施（香炉/土地/门）仍不可收。
                           collectible=(_owned or (_builtin and _int(jj.get('shouqi'), 1) == 1)))
        # 状态里可能还有她下发过的额外字段（durable / itemId / 香炉的火 …），一并带上
        for k in ('itemId', 'durable', 'xiangId'):
            if f.get(k) is not None:
                rec[k] = f[k]
        for k, v in (f.get('extra') or {}).items():
            rec.setdefault(k, v)
        out.append(rec)
    return out


# ===========================================================================
# 五、事务（`Affair` 那条链路）
# ===========================================================================
def _days_since(t):
    """`Helper:getDaysBetweenTwoDate2` 的近似（她拿它算欠了几天薪 / 地税）。"""
    t = _int(t, 0)
    if t <= 0:
        return 0
    return max(int((time.time() - t) // 86400), 0)


def _affair_text(a):
    """`Affair:initByConf` 里各分支要的文案（照她 Lua 的原话拼，变量用真值）。"""
    av = _dict(a.get('affair_val'))
    if a.get('affair_id') == 1:
        return '管家：#ch#，我们的房屋已经可以进行扩建了，不知您意下如何？'
    if a.get('affair_id') == 2:
        d = _days_since(av.get('pay_time'))
        unit = _PAY_UNIT_CN.get(_s(av.get('pay_unit')), '银票')
        return ('管家：#ch#，咱这已是%d天未缴地税了，如今已是欠下了%d%s，'
                '若是连续15日未缴地税，这土地只怕要被收回了。'
                % (d, _int(av.get('pay_base'), 0) * d, unit))
    if a.get('affair_id') in (3, 4):
        d = _days_since(av.get('pay_time'))
        cost = _int(av.get('pay_base'), 0)
        unit = _PAY_UNIT_CN.get(_s(av.get('pay_unit')), '银票')
        mx = min(d, 30)
        return ('管家：#ch#，%s入住我们家已有%d日了，薪资尚未发放，是否现在就发薪？'
                '现在发的话，需要发薪%d%s（欠薪太多，会导致仆人闹事甚至离开）'
                % (_s(av.get('name'), '仆人'), d, cost * mx, unit))
    if a.get('affair_id') == 5:
        return ('管家：#ch#，%s出%d银票想要购买咱这块土地，您看，要不要答应？'
                % (_s(av.get('from_name'), '有人'), _int(av.get('number'), 0)))
    if a.get('affair_id') == 6:
        return '管家：#ch#，今日%s携邀请函来拜访了您。' % _s(av.get('from_name'), '有人')
    if a.get('affair_id') == 7:
        return '管家：#ch#，您不在家的时候，%s来闯门了。' % _s(av.get('from_name'), '有人')
    if a.get('affair_id') == 8:
        return '这是%s给你发的一份邀请函。' % _s(av.get('from_name'), '有人')
    if a.get('affair_id') == 9:
        return ('管家：#ch#，您的%s，因为您未及时发放薪水，已经离开了。'
                % _s(av.get('name'), '仆人'))
    if a.get('affair_id') == 10:
        return ('管家：#ch#，由于您已15天未缴纳地税，您的土地已被官府收回了，'
                '我们搬至了%s。' % _s(av.get('location'), '别处'))
    if a.get('affair_id') == 11:
        return ('管家：#ch#，您已经答应了%s的%d银票出价请求，如今这块土地已经转让给%s了。'
                % (_s(av.get('from_name'), '对方'), _int(av.get('number'), 0),
                   _s(av.get('from_name'), '对方')))
    if a.get('affair_id') == 12:
        n = _int(av.get('number'), 0)
        if n == 0:
            return '管家：您的门客%s因不耐寂寞，已是独自一人云游四方去了。' % _s(av.get('name'), '门客')
        return ('管家：您的门客%s因不耐寂寞，已是独自一人云游四方去了，'
                '临走之际将%d/%s的薪资退还给了您。'
                % (_s(av.get('name'), '门客'), n, _PAY_UNIT_CN.get(_s(av.get('unit')), '银票')))
    if a.get('affair_id') == 13:
        return ('管家：#ch#，%s特意前来登门拜年，并留下一份厚礼。'
                % _s(av.get('from_name'), '有人'))
    if a.get('affair_id') == 14:
        d = _days_since(av.get('rest_time'))
        nm = _s(av.get('name'), '门客')
        return ('管家：#ch#，%s入住宅府已有%d日，但近些时日%s似乎无事可做，'
                '此刻是否派遣%s去做一些事情？若是这般悠闲下去，%s恐怕会耐不住闲散，云游而去。'
                % (nm, d, nm, nm, nm))
    return _s(a.get('text'), '管家：#ch#，府中有一件事需要您定夺。')


def _affair_row(a, idx):
    """把状态里的一条事务补成她 `Affair:create` 能整条读完的对象（**类型全对**）。"""
    av = _dict(a.get('affair_val'))
    aid = _int(a.get('affair_id'), 1)
    btype = _int(a.get('biz_type'), 1)
    row = {
        'id': _int(a.get('id'), idx + 1),
        'affair_id': aid,
        'biz_type': btype,
        'from_id': _s(a.get('from_id')),
        'affair_val': av,
        'is_read': _int(a.get('is_read'), 0),
        'is_handle': _int(a.get('is_handle'), 0),
        'is_local': _int(a.get('is_local'), 0),
        'create_time': _s(a.get('create_time') or time.strftime('%Y-%m-%d %H:%M:%S')),
        'expired_time': _s(a.get('expired_time') or time.strftime('%Y-%m-%d %H:%M:%S',
                                                                  time.localtime(time.time() + 172800))),
        'count': _s(a.get('count'), ''),
        'objId': _s(a.get('objId')),
        'text': _affair_text(a),
    }
    # 求购（5）时她读 `self.state`
    if aid == 5:
        row['state'] = _int(a.get('state'), 0)
    # 发薪 / 门客 这些她读 `self.affair_val.rwId`
    if aid in (3, 4, 14):
        av.setdefault('rwId', _s(a.get('rwId')))
    return row


def _employees(ctx, mid):
    """府上**已雇的人**（读 `homeland_person` 的账本，只读不改）。

    ★ 为什么要读别人的状态：发薪事务是**服务端生成**的（`Affair:paySalaryForPuRen`
      整条从 `affair_val` 读），而人名册在 `homeland_person_state.json`。
      两个模块各写各的文件，这里只**读**，写还是写自己的。
    ★★ 2026-11-08：必须走 `ctx.load_json`（角色作用域）。角色迁移后真名册在
      `roles/<role>/state/`，包根只剩迁移前旧副本；直读包根会拿旧名册
      ⇒ `_sync_salary_affairs` 会清掉角色账里真实的发薪事务。
    """
    st = ctx.load_json('homeland_person_state.json', {}) or {}
    if not isinstance(st, dict):
        return []
    out = []
    want = _s(mid)
    for e in (st.get('employees') or []):
        if not isinstance(e, dict):
            continue
        if want and want != '0' and _s(e.get('mid')) not in ('', want):
            continue
        out.append(e)
    return out


def _daily_wage(emp):
    """日薪 = **雇佣价 / 14**。

    ★ 这是她自己的规矩，不是我编的：
      `PuRenModel.lua:606`「雇佣%s首次需支付…，之后每7天需要发一次薪，%s的日薪是(price/14)」。
      `HomelandRoleUtil.lua:1094-1100` 也是先看 `role.pay_base.val/unit`，没有才用 `price/14`。
    """
    price = _int(emp.get('price'), 0)
    unit = _s(emp.get('price_unit')) or 'yinpiao'
    if unit not in ('yinpiao', 'yuanbao'):
        unit = 'yinpiao'
    if _s(emp.get('jobType')) == 'guanjia001':
        return 0, unit                       # 管家不管自己发薪（她客户端也不给管家算）
    return max(1, price // 14), unit


def _sync_salary_affairs(ctx, mid, h):
    """按**真雇员名册**对齐发薪事务（她自己的规矩：每 7 天发一次薪）。

    * 名册里没有事务的人补一条；发过薪的（`h['paid'][rwId]` 记着日子）
      要等满 7 天才再生成 —— 不然「欠薪名册」会刚发完薪又冒出来。
    * 已经不在名册上的（被辞退/离开）事务一并清掉，免得点发薪发到空气上。
    """
    emps = _employees(ctx, mid)
    h.setdefault('paid', {})
    now = time.time()
    alive = set()
    for e in emps:
        wage, unit = _daily_wage(e)
        if wage > 0:
            alive.add(_s(e.get('rwId')))
    keep, dropped = [], 0
    for a in h['affairs']:
        if not isinstance(a, dict) or _int(a.get('affair_id'), 0) not in (3, 4):
            keep.append(a)
            continue
        rw = _s(_dict(a.get('affair_val')).get('rwId'))
        if rw in alive:
            keep.append(a)
        else:
            dropped += 1
    h['affairs'] = keep
    have = {_s(_dict(a.get('affair_val')).get('rwId'))
            for a in h['affairs'] if isinstance(a, dict)
            and _int(a.get('affair_id'), 0) in (3, 4)}
    added = 0
    for e in emps:
        wage, unit = _daily_wage(e)
        if wage <= 0:
            continue
        rw = _s(e.get('rwId'))
        if rw in have:
            continue
        last = _int(h['paid'].get(rw), 0) or (int(now) - 7 * 86400)
        if now - last < 7 * 86400:
            continue
        aid = 4 if _s(e.get('jobType')) == 'menke001' else 3
        h['affairs'].append({
            'id': _affair_id(h),
            'affair_id': aid, 'biz_type': 1, 'from_id': '', 'is_read': 0,
            'is_handle': 0, 'is_local': 0,
            'affair_val': {
                'rwId': rw, 'name': _s(e.get('name')),
                'pay_base': wage, 'pay_unit': unit, 'pay_time': last,
            },
            'objId': _s(mid),
        })
        added += 1
    if added or dropped:
        ctx.log('家园发薪事务对齐：新增 %d 条 / 清掉 %d 条（名册 %d 人）'
                % (added, dropped, len(alive)))
    return added


def _wallet_add(ctx, unit, amount):
    """往共用钱袋子加钱（退款/转让收款用）。加不动返回 None。"""
    if amount <= 0:
        return True
    ic = _ic()
    if ic is None:
        return None
    try:
        return ic.add_currency(ctx, unit, int(amount))
    except Exception:                          # noqa: BLE001
        return None


# ===========================================================================
# ★★ 求购（affair_id=5）—— 真托管 / 真开奖 / 真地契（2026-10-21 补）
# ---------------------------------------------------------------------------
# 她 `AskToBuyLayer:saveUserInfo`（`views/layer/HomelandLayer/AskToBuyLayer.lua:155-176`）
# 把**整条**丢给 `pushAffair`：
#   {userid=<房主uid>, affair_id=5,
#    affair_val={from_name, currency="yinpiao", number, dpId, location},
#    mid=<自己的房屋>, affair_count=number, biz_type=1,
#    from_id=<自己的 uid>, expired_time=GetTime()+7天, objId=dpId}
#
# 她 `Affair:askToBuy`（`models/HomelandModel/AffairModel/Affair.lua:408-459`）
# 按 `from_id == tostring(User:getUserId())` 分两边显示，**两边都读 `self.state` 或
# `affair_val`**：
#   · 求购者（from_id==自己）读 `self.state`：
#       0 = 还没回应（按钮「取消」）
#       1 = 求购成功（按钮「领取地契」→ `DiQiModel:getDiQi` 本地发 `dq_<dpId>`）
#       2 = 被拒（按钮「领取银票」→ 退款）
#   · 房主（from_id~=自己）读 `affair_val.from_name` + `affair_val.number`（按钮「接受/拒绝」）
# 按钮都走 `affair:processEvent()` → `process_affair(process_type)`：
#   求购者 0=取消(退钱) / 1=领地契 / 2=领退款；房主 1=接受(先缴清地税) / 2=拒绝
#
# ★ 单机里「别人家的地」没有真人房主 ⇒ 本模块**模拟一位乡绅房主**开奖：
#     `number >= 2 × startprice` 才答应（官方「求购需高于起价两倍」），否则拒绝退款。
#   开奖窗口 `ASK_WINDOW` 秒 —— 同 `BID_WINDOW`（单机没人真等 7 天，但她面板上
#   仍按她自己的文案显示「目前还没有回应」）。
#
# ★ 记账：**钱在推送时就真扣**（托管），`process_type` 0/2 才真退；
#   接受时钱归「乡绅」⇒ 与竞价一样是**货币回收口**，不凭空生钱。
ASK_WINDOW = 60                 # 求购开奖窗口（秒）
ASK_MIN_MULT = 2                # 乡绅答应求购的最低价倍数（× startprice）


def _land_state_path(ctx=None):
    """地皮账路径 —— 传 ctx 时走角色作用域（迁移后包根只剩旧副本）。"""
    if ctx is not None:
        try:
            import fz_api.scopes as _S
            return _S.path(ctx, 'homeland_land_state.json')
        except Exception:                      # noqa: BLE001
            pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                        'homeland_land_state.json')


def _land_info(dp_id):
    """从 `familylist["房屋地皮"]` 取一块地的 `name/startprice/place/fbId`（只读）。"""
    cache = getattr(_land_info, '_cache', None)
    if cache is None:
        cache = {}
        try:
            import fz_luatable
            t = fz_luatable.load_lua_table(_FAMILYLIST) or {}
            for v in (t.get('房屋地皮') or {}).values():
                if isinstance(v, dict) and v.get('dpId'):
                    cache[str(v['dpId'])] = v
        except Exception:                      # noqa: BLE001
            cache = {}
        _land_info._cache = cache
    return cache.get(_s(dp_id)) or {}


def _my_land(ctx):
    """玩家**当前所在地皮**（`homeland_land_state.json.on_land`）。"""
    try:
        with open(_land_state_path(ctx), encoding='utf-8') as f:
            st = json.load(f) or {}
    except Exception:                          # noqa: BLE001
        return {}
    on = st.get('on_land')
    return on if isinstance(on, dict) else {}


def _my_owned_lands(ctx):
    """玩家**已领到地契但还没搬入**的地皮 dpId 集合。"""
    try:
        with open(_land_state_path(ctx), encoding='utf-8') as f:
            st = json.load(f) or {}
    except Exception:                          # noqa: BLE001
        return set()
    return {_s(d) for d in (st.get('owned') or [])}


def _ask_owner_name(dp_id):
    """乡绅房主名 —— 由 dpId 稳定派生（同一块地永远同一个房主，重启不变）。"""
    dp = _land_info(dp_id)
    place = _s(dp.get('place')) or '本地'
    return '%s乡绅' % place


def _push_ask(ctx, st, mid, h, src):
    """求购上行 → 真托管 + 买家镜像事务（state=0）。

    返回 `(ok, note_or_errmsg)`。
    """
    av = _dict(src.get('affair_val'))
    dp_id = _s(av.get('dpId') or src.get('objId'))
    number = _int(av.get('number'), 0)
    unit = _s(av.get('currency')) or 'yinpiao'
    if unit not in ('yinpiao', 'yuanbao'):
        unit = 'yinpiao'
    if not dp_id:
        return False, '没有指定要购买的地皮。'
    dp = _land_info(dp_id)
    if not dp:
        return False, '没有这块地皮的信息。'
    # 自己已经拥有的地（正在住的 / 已领地契未搬入的）不能求购
    if _s((_my_land(ctx) or {}).get('dpId')) == dp_id:
        return False, '这块地就是您自己住的，无需求购。'
    if dp_id in _my_owned_lands(ctx):
        return False, '您已经持有这块地的地契了。'
    start = _int(dp.get('startprice'), 0)
    floor = start * ASK_MIN_MULT
    if number < floor:
        return False, '求购价至少要出到起价的 %d 倍（%d 银票）。' % (ASK_MIN_MULT, floor)
    if not _wallet_spend(ctx, unit, number):
        return False, '您的%s不足，求购需要 %d。' % (unit, number)
    now = int(time.time())
    buyer = ''
    try:
        import fz_api.role_data as _rd
        _r = _rd.current_role(ctx) or {}
        buyer = _s(_r.get('userid'))
    except Exception:                          # noqa: BLE001
        buyer = ''
    buyer = buyer or _s(src.get('from_id'))
    h.setdefault('asks', {})
    aid = _affair_id(h)
    h['affairs'].append({
        'id': aid, 'affair_id': 5, 'biz_type': _int(src.get('biz_type'), 1),
        'from_id': buyer, 'is_read': 0, 'is_handle': 0, 'is_local': 0,
        'state': 0,
        'affair_val': {
            'dpId': dp_id, 'location': _s(av.get('location')),
            'number': number, 'currency': unit,
            'from_name': _s(av.get('from_name')),
            'name': _ask_owner_name(dp_id),
        },
        'objId': dp_id,
        'create_time': time.strftime('%Y-%m-%d %H:%M:%S'),
        'expired_time': _s(src.get('expired_time')) or time.strftime(
            '%Y-%m-%d %H:%M:%S', time.localtime(now + ASK_WINDOW)),
    })
    h['asks'][dp_id] = {
        'dpId': dp_id, 'number': number, 'unit': unit, 'aid': aid,
        'from_id': buyer, 'from_name': _s(av.get('from_name')),
        'location': _s(av.get('location')), 'owner': _ask_owner_name(dp_id),
        'create_time': now, 'deadline': now + ASK_WINDOW,
        'state': 0, 'settled': False,
    }
    _bump_ver(st)
    ctx.save_json(STATE, st)
    ctx.log('家园求购：%s 出 %d %s 求购 %s（托管已扣，%d 秒后开奖，aid=%d）'
            % (buyer or '?', number, unit, dp_id, ASK_WINDOW, aid))
    return True, '已向%s发出求购（%d %s 已托管）' % (_ask_owner_name(dp_id), number, unit)


def _settle_asks(ctx, st, h):
    """求购开奖 —— 到点的求购出结果（乡绅按价格倍数答应/拒绝）。"""
    asks = h.get('asks')
    if not isinstance(asks, dict) or not asks:
        return 0
    now = int(time.time())
    n = 0
    for dp_id, a in list(asks.items()):
        if not isinstance(a, dict) or a.get('settled'):
            continue
        if _int(a.get('deadline'), 0) > now:
            continue
        start = _int(_land_info(dp_id).get('startprice'), 0)
        accept = _int(a.get('number'), 0) >= start * ASK_MIN_MULT
        a['settled'] = True
        a['state'] = 1 if accept else 2
        for aff in h['affairs']:
            if isinstance(aff, dict) and _int(aff.get('id'), -1) == _int(a.get('aid'), -2):
                aff['state'] = a['state']
                aff['is_read'] = 0
                break
        ctx.log('家园求购开奖：%s ← %s（%s）'
                % (dp_id, a.get('number'), '答应' if accept else '拒绝退款'))
        n += 1
    if n:
        _bump_ver(st)
        ctx.save_json(STATE, st)
    return n


def _claim_ask_deed(ctx, st, h, a, aff):
    """求购成功 → 领地契：把地记进 `owned`、清掉求购、推一条「转让成功」(affair 11)。

    她 `AffairEvent:askToBuy` 的 state==1 分支只做
    `DiQiModel:getDiQi({dpId})`（**本地**往背包塞 `dq_<dpId>`，不发请求），
    所以服务端只要把「这块地归你了」记下来，`move_home_land` 才放行。
    """
    dp_id = _s(a.get('dpId'))
    try:
        with open(_land_state_path(ctx), encoding='utf-8') as f:
            ls = json.load(f) or {}
    except Exception:                          # noqa: BLE001
        ls = {}
    if not isinstance(ls, dict):
        ls = {}
    owned = ls.get('owned')
    if not isinstance(owned, list):
        owned = []
    if dp_id and dp_id not in owned:
        owned.append(dp_id)
    ls['owned'] = owned
    ls.setdefault('events', []).append(
        {'t': int(time.time()), 'dpId': dp_id, 'by': 'ask',
         'price': _int(a.get('number'), 0), 'uid': _s(a.get('from_id'))})
    ls['events'] = ls['events'][-40:]
    try:
        with open(_land_state_path(ctx), 'w', encoding='utf-8') as f:
            json.dump(ls, f, ensure_ascii=False)
    except Exception as e:                     # noqa: BLE001
        ctx.log('家园求购：写地皮账本失败：%s' % e)
    # 房主侧的「转让成功」通知（她 `Affair:transferLand` 读 from_name/number/dpId）
    h['affairs'].append({
        'id': _affair_id(h), 'affair_id': 11, 'biz_type': 1, 'from_id': '',
        'is_read': 0, 'is_handle': 0, 'is_local': 0,
        'affair_val': {'dpId': dp_id, 'number': _int(a.get('number'), 0),
                       'from_name': _s(a.get('from_name')),
                       'name': _ask_owner_name(dp_id)},
        'objId': dp_id,
        'create_time': time.strftime('%Y-%m-%d %H:%M:%S'),
    })
    h['affairs'] = [x for x in h['affairs'] if x is not aff]
    h.get('asks', {}).pop(dp_id, None)
    ctx.log('家园求购成交：%s 归 %s（%d %s），已记入 owned'
            % (dp_id, _s(a.get('from_name')), _int(a.get('number'), 0), _s(a.get('unit'))))


def _prune_rooms_for_new_layout(ctx, st, mid):
    """换房后：把 `homes[mid].rooms` 里**新房型认不出**的记录删掉。

    ★ 必须传**内存里的 `st`**（调用方刚把 `homes[new_k]` 拷进去、还没落盘）。
      第一版按 mid 重新 `_state(ctx)` 读盘 ⇒ 读到的是旧文件、根本没有 new_k
      ⇒ 静默返回 0，一条都没清（而且连带把落盘漏掉了）。已修。

    判据：新房型的 base 房间 id 集合（`build_user_map`）+ 本次保留下来的扩建房 id。
    - base 房间的改造/拆房记录：rid 必须在 base 集合里，否则丢弃
    - `ext=1` 扩建房：保留，但要求它的连接目标至少有一个落在 base 或其它保留下来的扩建房里；
      否则这间房是"孤儿"（父房在新户型里不存在）⇒ 一并丢弃

    返回 `(保留条数, 丢弃条数)`；直接在 `homes[mid]['rooms']` 上就地改（**不落盘**，由调用方存）。
    """
    h = ((st.get('homes') or {}).get(_s(mid) or '0')) if isinstance(st, dict) else None
    if not isinstance(h, dict):
        return 0, 0
    recs = h.get('rooms')
    if not isinstance(recs, dict) or not recs:
        return 0, 0
    try:
        import fz_homeland_map as _HM
        base = {_s(r.get('fjId')) for r in (_HM.build_user_map(mid, ctx=ctx).get('maproom') or [])
                if isinstance(r, dict) and _s(r.get('fjId'))}
    except Exception:                          # noqa: BLE001
        return len(recs), 0                    # 拿不到房型就不动，别误删
    if not base:
        return len(recs), 0

    def _targets(rec):
        out = [_s(rec.get(d)) for d in ROOM_DIRS if _s(rec.get(d))]
        link = rec.get('link')
        if isinstance(link, dict):
            out.extend(_s(v) for k, v in link.items() if k in ROOM_DIRS and _s(v))
        return [x for x in out if x]

    keep = {}
    for rid, rec in recs.items():
        if not isinstance(rec, dict):
            continue
        if _s(rid) in base:
            keep[rid] = rec
        elif _int(rec.get('ext'), 0):
            # 扩建房：先留着，等下一轮判断"孤儿"
            keep[rid] = rec
        # 既不 base 又不是扩建 ⇒ 旧户型的残留，丢
    # 孤儿扩建房：连接全指向不存在的东西（且它自己也没被任何 base 房指到）
    changed = True
    while changed:
        changed = False
        ids = set(keep) | base
        for rid, rec in list(keep.items()):
            if _s(rid) in base:
                continue
            tg = _targets(rec)
            inbound = any(rid in _targets(r) for k, r in keep.items()
                          if k != rid and _s(k) in base)
            if not tg or not (any(t in ids for t in tg) or inbound):
                keep.pop(rid, None)
                changed = True
    dropped = len(recs) - len(keep)
    h['rooms'] = keep
    st.setdefault('homes', {})[_s(mid)] = h
    return len(keep), dropped


def _home_fq_of(ctx, mid):
    """这个 mid 登记的是哪张房契（`homeland.json` 的 mid→fqId）。"""
    try:
        d = ctx.load_json('homeland.json', {}) or {}
        if isinstance(d, dict):
            fq = _s(d.get(_s(mid)) or d.get('default'))
            if fq:
                return fq
    except Exception:                          # noqa: BLE001
        pass
    try:
        import fz_homeland_map as _HM
        return _s(_HM.fq_by_mid(mid, ctx))
    except Exception:                          # noqa: BLE001
        return ''


def merge_home_state(ctx, target_mid, source_mid):
    """同一张房契下出现**两个 mid** 时，把两边记录并到一起（幂等）。

    ★★ 2026-12-09（玩家反馈：扩建/改造后的房间重进会消失）：
      买房时服务端按 fqId 派生一个新 mid（例：654），而客户端在“前往房屋/刷新地图”
      时仍拿旧的 map.mid（例：35）请求 `get_user_map`；服务端会把 35 也登记成
      同一张房契并下发 → 玩家在 35 号图里扩建/改造，记录写在 `homes["35"]`。
      下次登录客户端用存档里的新 `fq.mid=654` 请求地图，服务端只读
      `homes["654"]`（买房时那份旧拷贝）⇒ 新房间/改造全部“消失”。

      这里把 `source_mid` 的房间/家具/事务并进 `target_mid`：
        · 两边都有的房间：有 `_t` 时间戳按新的；没有时间戳时，房型与**基础户型**
          不同的那条优先（即改造过的记录不会被未改造的旧拷贝盖掉）；
        · 扩建房（`ext=1`）按 fjId 直接补齐；
        · 家具按 fid、事务按 aid 去重；大门/对联等 map_extra 只补缺键。
      只合并**同一张房契**的记录；不同房契（换房前后）不并，避免旧户型房号污染新家。
    """
    t_key, s_key = _s(target_mid), _s(source_mid)
    if not t_key or not s_key or t_key == s_key:
        return 0

    fq_t, fq_s = _home_fq_of(ctx, t_key), _home_fq_of(ctx, s_key)
    if fq_t and fq_s and fq_t != fq_s:
        return 0

    import copy as _copy

    st = _state(ctx)
    homes = st.get('homes')
    if not isinstance(homes, dict):
        return 0
    src = homes.get(s_key)
    if not isinstance(src, dict) or not src:
        return 0

    changed = 0
    dst = homes.get(t_key)
    if not isinstance(dst, dict):
        homes[t_key] = _copy.deepcopy(src)
        st['homes'] = homes
        _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园 mid 记录合并：%s → %s（整份复制）' % (s_key, t_key))
        return 1

    # 基础户型的房型（判断“这条记录是不是改造过”）
    base_types = {}
    try:
        import fz_homeland_map as _HM
        base_types = {
            _s(r.get('fjId')): _s(r.get('roomType'))
            for r in (_HM.build_user_map(t_key, ctx=ctx).get('maproom') or [])
            if isinstance(r, dict) and _s(r.get('fjId'))
        }
    except Exception:                          # noqa: BLE001
        base_types = {}

    s_rooms = src.get('rooms') if isinstance(src.get('rooms'), dict) else {}
    d_rooms = dst.get('rooms')
    if not isinstance(d_rooms, dict):
        d_rooms = {}
        dst['rooms'] = d_rooms

    for rid, s_rec in s_rooms.items():
        if not isinstance(s_rec, dict):
            continue
        rid = _s(rid)
        d_rec = d_rooms.get(rid)
        if not isinstance(d_rec, dict):
            d_rooms[rid] = _copy.deepcopy(s_rec)
            changed += 1
            continue

        s_t = _int(s_rec.get('_t'), 0)
        d_t = _int(d_rec.get('_t'), 0)
        if s_t > d_t:
            d_rooms[rid] = _copy.deepcopy(s_rec)
            changed += 1
            continue
        if s_t < d_t:
            # 目标更新：只补缺键，别把新状态盖回旧值
            for k, v in s_rec.items():
                if k not in d_rec or d_rec[k] in (None, '', [], {}):
                    d_rec[k] = _copy.deepcopy(v)
                    changed += 1
            continue

        # 都没有时间戳（历史记录）：房型与基础户型不同的那份是改造后的，优先
        base = base_types.get(rid)
        s_type = _s(s_rec.get('roomType') or s_rec.get('roomid'))
        d_type = _s(d_rec.get('roomType') or d_rec.get('roomid'))
        if base and s_type and d_type and s_type != d_type:
            if s_type != base and d_type == base:
                d_rooms[rid] = _copy.deepcopy(s_rec)
                changed += 1
                continue
            if d_type != base and s_type == base:
                pass
            else:
                # 两边都改过/都不是基础房型：同房契下视为来源更近
                d_rooms[rid] = _copy.deepcopy(s_rec)
                changed += 1
                continue

        for k, v in s_rec.items():
            if k not in d_rec or d_rec[k] in (None, '', [], {}):
                d_rec[k] = _copy.deepcopy(v)
                changed += 1
        s_link = s_rec.get('link')
        if isinstance(s_link, dict):
            d_link = d_rec.get('link')
            if not isinstance(d_link, dict):
                d_link = {}
                d_rec['link'] = d_link
            for direction, target in s_link.items():
                if direction in ROOM_DIRS and _s(target) and not _s(d_link.get(direction)):
                    d_link[direction] = target
                    changed += 1

    # 家具：按 fid 去重
    d_furn = dst.get('furniture')
    if not isinstance(d_furn, list):
        d_furn = []
        dst['furniture'] = d_furn
    have_fid = {_s(f.get('fid')) for f in d_furn if isinstance(f, dict)}
    for f in (src.get('furniture') or []):
        if isinstance(f, dict) and _s(f.get('fid')) not in have_fid:
            d_furn.append(_copy.deepcopy(f))
            have_fid.add(_s(f.get('fid')))
            changed += 1

    # 事务：按 aid 去重
    d_aff = dst.get('affairs')
    if not isinstance(d_aff, list):
        d_aff = []
        dst['affairs'] = d_aff
    have_aid = {_s(a.get('id') or a.get('aid')) for a in d_aff if isinstance(a, dict)}
    for a in (src.get('affairs') or []):
        if isinstance(a, dict):
            aid = _s(a.get('id') or a.get('aid'))
            if aid and aid not in have_aid:
                d_aff.append(_copy.deepcopy(a))
                have_aid.add(aid)
                changed += 1

    # 大门/对联：只补缺键
    s_extra = src.get('map_extra')
    if isinstance(s_extra, dict):
        d_extra = dst.get('map_extra')
        if not isinstance(d_extra, dict):
            d_extra = {}
            dst['map_extra'] = d_extra
        for k, v in s_extra.items():
            if k not in d_extra or d_extra[k] in (None, '', [], {}):
                d_extra[k] = _copy.deepcopy(v)
                changed += 1

    # 内置家具“已收起”计数：取两边较大值
    s_removed = src.get('builtin_removed')
    if isinstance(s_removed, dict):
        d_removed = dst.get('builtin_removed')
        if not isinstance(d_removed, dict):
            d_removed = {}
            dst['builtin_removed'] = d_removed
        for k, v in s_removed.items():
            if _int(v) > _int(d_removed.get(k)):
                d_removed[k] = _int(v)
                changed += 1

    # 特殊家具列表：并集
    s_special = src.get('special')
    if isinstance(s_special, list):
        d_special = dst.get('special')
        if not isinstance(d_special, list):
            d_special = []
            dst['special'] = d_special
        for v in s_special:
            if v not in d_special:
                d_special.append(v)
                changed += 1

    if changed:
        st['homes'] = homes
        _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园 mid 记录合并：%s → %s（%d 处，房契 %s）'
                % (s_key, t_key, changed, fq_t or fq_s))
    return changed


def migrate_home(ctx, old_mid, new_mid):
    """换房：把旧 mid 的家园数据**整体搬到**新 mid。

    ★★ 2026-10-21（对照官方）：她购房确认框原话
      「购买新的房屋将会替换你之前的房屋…**仆人、门客、管家家具将会保留**」
      （`BuyHouseLayer:initRightList`）。但家园的一切（家具/改造过的房间/事务/
      宝物/大门对联）都挂在 `homes[<mid>]` 上，换房后 mid 变了 ⇒ 新家是空的，
      旧家那堆东西**永远看不到也拿不回来**。

    返回搬过去的键数（0 表示没搬，比如新 mid 已经有数据）。
    """
    old_k, new_k = _s(old_mid), _s(new_mid)
    if not old_k or not new_k or old_k == new_k:
        return 0
    try:
        st = _state(ctx)
        homes = st.setdefault('homes', {})
        src = homes.get(old_k)
        if not isinstance(src, dict) or not src:
            return 0
        dst = homes.get(new_k)
        if isinstance(dst, dict) and dst:
            # 新家已经有数据（换过一次又换回来）⇒ 不覆盖，免得把新的抹了
            ctx.log('换房迁移：新家 %s 已有数据，跳过（旧家 %s 保留）' % (new_k, old_k))
            return 0
        import copy as _copy
        homes[new_k] = _copy.deepcopy(src)
        # ★★ 2026-10-25（「家园设置和初始地契硬绑定」——老板原话）：
        #   `rooms` 里每一条改造/拆房/扩建记录都是按**旧房契户型**的房间 id 记的
        #   （`huxing001 = fb319_*` 5 间 / `huxing005 = fb311_*` 62 间，命名空间完全不重叠）。
        #   原样搬到新家 = 一堆**打不中任何房间**的补丁 + 指向不存在父房的扩建房
        #   ⇒ 客户端地图出现悬空连接 / 拆房"复活" / 进家异常。
        #   换房时按**新房型的真实房间集合**过滤：只保留认得上的记录。
        _kept, _dropped = _prune_rooms_for_new_layout(ctx, st, new_k)
        if _dropped:
            ctx.log('换房迁移：丢弃 %d 条属于旧户型的房间记录（新家认不出这些房间 id）'
                    % _dropped)
        _bump_ver(st)
        ctx.save_json(STATE, st)
        n = len(homes[new_k].get('furniture') or [])
        ctx.log('换房迁移：家园数据 %s → %s（家具 %d 件 / 房间 %d 间 / 事务 %d 条）'
                % (old_k, new_k, n, len(homes[new_k].get('rooms') or {}),
                   len(homes[new_k].get('affairs') or [])))
        return len(homes[new_k])
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('换房迁移失败：%s' % e)
        except Exception:                      # noqa: BLE001
            pass
        return 0


def push_system_affair(ctx, mid, affair_id, affair_val, obj_id=''):
    """给**某个家**塞一条服务端生成的系统事务（别的模块用，如地皮回收）。

    返回 `(aid, ver)`；写盘失败返回 `(None, None)`。
    """
    try:
        st = _state(ctx)
        m = _s(mid) or _resolve_mid(ctx, st)
        h = _home(st, m)
        aid = _affair_id(h)
        h['affairs'].append({
            'id': aid, 'affair_id': _int(affair_id, 1), 'biz_type': 1,
            'from_id': '', 'is_read': 0, 'is_handle': 0, 'is_local': 0,
            'affair_val': _dict(affair_val), 'objId': _s(obj_id),
            'create_time': time.strftime('%Y-%m-%d %H:%M:%S'),
        })
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园系统事务：mid=%s affair_id=%s（aid=%s，ver=%s）'
                % (m, affair_id, aid, ver))
        return aid, ver
    except Exception as e:                     # noqa: BLE001
        try:
            ctx.log('家园系统事务：写入失败：%s' % e)
        except Exception:                      # noqa: BLE001
            pass
        return None, None


def _push_default_affairs(ctx, mid, h):
    """把「欠薪名册 / 府务定夺」两张面板填成**真数据**。

    * 每个仆人/门客一条发薪事务（`affair_id` 3=仆人、4=门客），
      `affair_val`：`pay_base`=**日薪**（雇佣价/14）、`pay_unit`、`pay_time`=上次发薪日、
      `name`、`rwId`。她客户端读的正是这几个字段，欠薪额 = `pay_base * min(今天-pay_time,30)`。
      **`pay_base` 是日薪不是月薪** —— 给错数额面板就会显示成 14 倍。
    * 一条地税事务（`affair_id=2`）：`pay_base` 取她 `房屋地皮` 的 `cost`（元宝/天），
      单位是**元宝**（她面板写的是「需缴地税：X元宝/天」）。
    """
    now = time.time()
    # 地税事务：没有就补一条（房契开销面板读的就是它）
    _tax = [a for a in h['affairs']
            if isinstance(a, dict) and _int(a.get('affair_id'), 0) == 2]
    # ★ 2026-10-01：已经"处理过"的那条（老逻辑只置 is_handle=1）要**救回来** ——
    #   客户端只显示未处理的事务，置了 1 就等于从面板上消失（老板："没有缴纳地税的事项了"）。
    #   它既然是"处理过"的，说明当时缴过了 ⇒ 把 pay_time 推到今天（欠款归零）再挂回面板。
    for _a in _tax:
        if _int(_a.get('is_handle'), 0) == 1:
            _av = _dict(_a.get('affair_val'))
            _av['pay_time'] = int(now)
            _a['affair_val'] = _av
            _a['is_handle'] = 0
    # ★★ 2026-10-24（地税修复）：已有事务的 **pay_base 跟随所住地块**、pay_unit
    #   统一为 **银票**。旧代码建了事务就再也不改 ⇒ 搬到便宜地还按 150/天扣；
    #   且 pay_unit='yuanbao' ⇒ 玩家元宝普遍为 0，缴税必然失败、15 天后地被收回。
    #   （本服家园货币统一银票：竞价/储物箱/大门/对联都是银票。）
    if _tax:
        _cur_cost = 0
        try:
            _dp_id = _s((_my_land(ctx) or {}).get('dpId'))
            if _dp_id:
                fam = _lua(_FAMILYLIST)
                for _v in (fam.get('房屋地皮') or {}).values():
                    if isinstance(_v, dict) and _s(_v.get('dpId')) == _dp_id:
                        _cur_cost = _int(_v.get('cost'), 0)
                        break
        except Exception:                      # noqa: BLE001
            _cur_cost = 0
        for _a in _tax:
            _av = _dict(_a.get('affair_val'))
            if _cur_cost > 0:
                _av['pay_base'] = _cur_cost
            _av['pay_unit'] = 'yinpiao'
            _a['affair_val'] = _av
    if not _tax:
        tax = 0
        try:
            fam = _lua(_FAMILYLIST)
            _dp = fam.get('房屋地皮') or {}
            # ★★ 2026-10-21（对照官方攻略）：日税要取**玩家当前那块地**的 cost。
            #   以前一律取表里第一条 cost>0 的记录（yangzhou001 = 150 元宝/天），
            #   街道宅院（25/40/50/90 元宝/天）会被按最多 6 倍扣。
            _dp_id = _s((_my_land(ctx) or {}).get('dpId'))
            # ★★ 2026-10-24：`房屋地皮` 的键是**行号**（1/10/100…）不是 dpId ——
            #   旧代码 `_dp.get(_dp_id)` 永远查空 ⇒ 恒回落第一条 150。
            #   现在按 dpId 扫行。
            _dp_row = None
            if _dp_id:
                for _v in _dp.values():
                    if isinstance(_v, dict) and _s(_v.get('dpId')) == _dp_id:
                        _dp_row = _v
                        break
            if _dp_row is not None:
                tax = _int(_dp_row.get('cost'), 0)
            if tax <= 0:
                for _, v in _dp.items():
                    if isinstance(v, dict) and _int(v.get('cost'), 0) > 0:
                        tax = _int(v.get('cost'), 0)
                        break
        except Exception:                      # noqa: BLE001
            tax = 0
        h['affairs'].append({
            'id': _affair_id(h),
            'affair_id': 2, 'biz_type': 1, 'from_id': '', 'is_read': 0,
            'is_handle': 0, 'is_local': 0,
            'affair_val': {
                'pay_base': tax or 150, 'pay_unit': 'yinpiao',
                'pay_time': int(now) - 86400 * 2,
            },
            'objId': _s(mid),
        })
    _sync_salary_affairs(ctx, mid, h)




# ===========================================================================
# 六、接口
# ===========================================================================
def _find_furniture(h, fid):
    for f in h['furniture']:
        if isinstance(f, dict) and _s(f.get('fid')) == _s(fid):
            return f
    return None


def _storage_list(ctx, ckname):
    """悬兵洞 / 藏衣阁的**真实**存物。

    ★ 服务端不掌握背包（背包在她客户端存档里，由 `get_game_user_info_2` 下发），
      所以这里只回我们已经收下过的东西（`use_homebw` / 别的模块写进来的），
      没有就回空 —— 宁可空着，也不编假装备。
    """
    st = _state(ctx)
    box = st.get('storage')
    if not isinstance(box, dict):
        return []
    lst = box.get(ckname)
    return lst if isinstance(lst, list) else []


def _ic():
    """共用钱袋子/物品账本（`items_currency` 模块）。拿不到就回 None。"""
    try:
        from fz_api import items_currency as _m
        return _m
    except Exception:                          # noqa: BLE001
        return None


def _wallet_all(ctx):
    ic = _ic()
    if ic is None:
        return {}
    try:
        return {k: ic.get_currency(ctx, k)
                for k in ('yinpiao', 'yuanbao', 'money')}
    except Exception:                          # noqa: BLE001
        return {}


def _wallet_spend(ctx, unit, amount):
    """从**共用钱袋子**扣钱（真正的唯一账本）。不够返回 False，且不改盘。"""
    if amount <= 0:
        return True
    ic = _ic()
    if ic is None:
        return True                            # 模块不在位就不拦（宁可放行也别卡死面板）
    try:
        import fz_api.wallet as _WFB
        # ★ 2026-11-15：家园面板扣款（地税/发薪/扩建）客户端不回写余额 ⇒ silent。
        return ic.add_currency(ctx, unit, -int(amount),
                               ref=_WFB.silent_ref('home')) is not None
    except Exception as e:                     # noqa: BLE001
        # ★ fail-closed：异常时**不能**当成"扣款成功"，否则就是免费。
        try:
            ctx.log('[家园] 扣款异常（按失败处理）：%s' % e)
        except Exception:                      # noqa: BLE001
            pass
        return False


def _resolve_mid(ctx, st):
    """★ 定"这是哪个家"。

    ★★ 2026-10-01 关键修复（老板：师门建筑好了，但**缴纳地税弹"没有这项事务"**）：
      客户端很多家园接口**根本不带 mid**（`process_affair` 只发
      `{aid, deal_type, process_type}`，见 `HttpManager.lua:2525`；
      `process_pay_affairs` 只发 `aids`；`restore_user_map` 更是什么都不发）。
      老代码这里一律落到 `'0'` 号房 ⇒ 账本里当然找不到那条事务
      ⇒ 日志 `★ 处理事务：aid=1 不在账本里` ⇒ 客户端弹"没有这项事务"。
      现在：没带 mid 就回**玩家真正的家**（与 `get_user_map` / 房契同一个 mid），
      再退到账本里已经存在的那个家。
    """
    mid = _s(ctx.param('mid') or ctx.headers.get('houseid') or '')
    if mid and mid != '0':
        return mid
    try:
        _hm = (ctx.deps or {}).get('home_mid')
        if callable(_hm):
            mid = _s(_hm())
    except Exception:                                                  # noqa: BLE001
        mid = ''
    if mid and mid != '0':
        return mid
    homes = st.get('homes') if isinstance(st, dict) else None
    if isinstance(homes, dict):
        cand = [k for k in homes if k not in ('0', '')]
        if cand:
            # 多个家就挑"东西最多的那个"（事务/家具/房间），至少保证不是空壳
            cand.sort(key=lambda k: len((homes.get(k) or {}).get('affairs') or [])
                      + len((homes.get(k) or {}).get('furniture') or []), reverse=True)
            return _s(cand[0])
    return '0'


def handle(ctx):
    ep = ctx.endpoint
    st = _state(ctx)
    mid = _resolve_mid(ctx, st)
    h = _home(st, mid)
    by = furniture_by_jjid()

    # ---------------------------------------------------------------- 摆家具
    if ep == 'putin_furniture':
        jjid = _s(ctx.param('jjId') or ctx.param('furnitureId') or '')
        jj = by.get(jjid)
        if jj is None:
            return ctx.fail('没有这种家具：%s' % (jjid or '?'), '★ 摆放家具：jjId 不在她的表里')
        rooms = _map_rooms(ctx, mid)
        room_map = {r['fjId']: r for r in rooms}
        rid = _s(ctx.param('fjId') or ctx.param('roomId') or '')
        if rid not in room_map:
            rid = _entry_room(ctx, mid)
        if rid not in room_map:
            return ctx.fail('找不到要放置的房间', '★ 摆放家具：副本里没有这个房间')
        # ★ 用**有效房型**（改造过的以我们记的为准；`get_user_map` 不认改造结果）
        rtype = _eff_room_type(h, room_map[rid])
        if not rtype:
            return ctx.fail('该房间已被拆除', '★ 摆放家具：房间已拆')
        # 她那两条前置校验（她客户端也做，服务端再兜一次，避免脏状态）
        if not _placeable(rtype, jj):
            return ctx.fail('该房间不可放置该类型家具。', '★ 摆放家具：房间类型不允许')
        cnt = sum(1 for f in h['furniture']
                  if isinstance(f, dict) and _s(f.get('fjId')) == rid)
        if cnt >= _furn_limit(rtype):
            return ctx.fail('当前房间家具放置已达上限，不可放入。', '★ 摆放家具：房间已满')

        extra = _dict(ctx.param('extra') if isinstance(ctx.param('extra'), dict) else {})
        bo = ctx.body_obj.get('extra') if isinstance(ctx.body_obj, dict) else None
        if isinstance(bo, dict):
            extra = bo
        # ★★ 2026-10-21（对照官方）：摆放要**真消耗**这件家具。
        #   她 `FurnitureModel.lua:111` 摆放前 `checkCanBuyTwoOrMoreThings({jjId=1})`、
        #   :323 成功后 `addItemCount(jjId, -1, ..., '家具放下')`；收起时 :150 `+1`。
        #   老实现两边都不碰背包 ⇒ 家具无限复制（摆完收、收完再摆）。
        #   走 `take_item`（不是 `spend`）：服务端**没登记**的家具放行，
        #   只有"真掌握且真的不够"才拦（否则会把本地背包里的家具误锁死）。
        _icm = _ic()
        _paid = False
        if _icm is not None:
            try:
                _ok, _src = _icm.take_item(ctx, jjid, 1)
            except Exception:                  # noqa: BLE001
                _ok, _src = True, 'local'
            if not _ok:
                return ctx.fail('你没有这件家具。', '★ 摆放家具：背包里没有 %s' % jjid)
            _paid = _src != 'local'
        fid = _new_fid(h)
        rec = _furn_record(fid, jj, rid, extra)
        rec['paid'] = bool(_paid)
        rec['collectible'] = True
        h['furniture'].append({
            'fid': fid, 'jjId': jjid, 'fjId': rid, 'itype': _int(jj.get('itype'), 0),
            'extra': extra,
        })
        # 记「这件是从背包真扣的」⇒ 收起时才归还（`local` 的不能加，否则凭空造物）
        h.setdefault('furn_paid', {})[fid] = bool(_paid)
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园摆家具：%s(%s) → 房间 %s(%s)，现共 %d 件（ver=%d）'
                % (jj.get('name'), jjid, rid, rtype, len(h['furniture']), ver))
        # ★ 她读 `data.furn_info`（对象）+ `data.furn_info.itype`（数字）+ `data.ver`（数字）
        return ctx.ok({'furn_info': rec, 'ver': ver},
                      '★ 摆放家具（%s → %s）' % (_s(jj.get('name')), rid))

    # ---------------------------------------------------------------- 收家具
    if ep == 'remove_furniture':
        fid = _s(ctx.param('fid') or '')
        target = _find_furniture(h, fid)
        if target is None:
            return ctx.fail('这件家具不在屋里', '★ 收起家具：fid=%s 没找到' % fid)
        # ★★ 2026-10-21（官方：固定设施不可收起）：
        #   储物箱/土地/灶台/门/饰品箱/茶案/玉露天井/四海八极桌/湖心亭/锻造炉/
        #   墙壁/衣柜/晶台/书柜/香炉 在表里是 `shouqi=0`（5000 银票的固定件）。
        #   客户端只对 `shouqi==1` 给"收起"操作，服务端以前照单全收。
        _jj = by.get(_s(target.get('jjId'))) or {}
        _itype = _int(_jj.get('itype'), _int(target.get('itype'), 0))
        _paid = bool((h.get('furn_paid') or {}).get(fid))
        if _int(_jj.get('shouqi'), 1) == 0 and _itype not in _FIXED_COLLECTIBLE_ITYPES:
            return ctx.fail('这件是固定设施，无法收起。',
                            '★ 收起家具：%s 不可收起（shouqi=0）' % _s(_jj.get('name')))
        # ★ 2026-11-23：内置件（neizhiitem 铺下的）允许收起。收起后写入
        #   `builtin_removed` 计数，`_ensure_builtin` 不再把它补回来，
        #   解决「收起后重复刷新 / 无法收起」。旧档没有标记时按房型反查。
        _jjid = _s(target.get('jjId'))
        builtin = bool((h.get('furn_builtin') or {}).get(fid))
        if not builtin and fid not in (h.get('furn_paid') or {}):
            _rid = _s(target.get('fjId'))
            _room = next((r for r in _map_rooms(ctx, mid)
                          if _s(r.get('fjId')) == _rid), None)
            _rtype = _eff_room_type(h, _room or {})
            if _jjid in _builtin_list(_rtype):
                builtin = True
        if _itype == 23 and builtin:
            return ctx.fail('这是调息室自带的香炉，无法收起。',
                            '★ 收起家具：内置香炉不是已登记的玩家家具（fid=%s）' % fid)
        _refund = False
        if builtin:
            _sup = h.setdefault('builtin_removed', {})
            _sup['%s|%s' % (_s(target.get('fjId')), _jjid)] = _int(_sup.get('%s|%s' % (_s(target.get('fjId')), _jjid)), 0) + 1
            if _int(_jj.get('shouqi'), 1) == 1 and _jjid:
                _refund = True
        else:
            _refund = _paid
        if _refund:
            _icm = _ic()
            if _icm is None:
                return ctx.fail('无法归还家具，请稍后重试。', '★ 收起家具：物品账本不可用')
            try:
                if _icm.add_count(ctx, _jjid, 1) is None:
                    return ctx.fail('无法归还家具，请稍后重试。', '★ 收起家具：归还失败')
            except Exception:
                return ctx.fail('无法归还家具，请稍后重试。', '★ 收起家具：归还失败')
        h['furniture'] = [f for f in h['furniture'] if _s(f.get('fid')) != fid]
        h.get('furn_paid', {}).pop(fid, None)
        h.get('furn_builtin', {}).pop(fid, None)
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园收家具：fid=%s(%s)，内置=%s，剩 %d 件（ver=%d）'
                % (fid, target.get('name') or by.get(_s(target.get('jjId')), {}).get('name'),
                   builtin, len(h['furniture']), ver))
        # ★ 她读 `data.ver`（数字）
        return ctx.ok({'ver': ver, 'fid': fid}, '★ 收起家具（fid=%s）' % fid)

    # ------------------------------------------------- 家具附加数据（香炉的火…）
    if ep == 'upload_furniture_extra':
        attr = ctx.body_obj.get('attr') if isinstance(ctx.body_obj, dict) else None
        attr = _obj_list(attr)
        n = 0
        for item in attr:
            if not isinstance(item, dict):
                continue
            f = _find_furniture(h, item.get('fid'))
            if f is None:
                continue
            a = item.get('attr')
            # ★ 2026-10-27：只存 `extra`，不再把客户端键提升为家具结构字段。
            #   以前客户端可用 upload_furniture_extra 覆盖 jjId/fid/itype，
            #   再把便宜家具改成 xianglu001 骗服务端退还。map_furniture 输出时
            #   会把 extra 逐键并回 rec，功能不受影响。
            f['extra'] = _dict(a)
            n += 1
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园家具附加数据：更新 %d 件（ver=%d）' % (n, ver))
        return ctx.ok({'ver': ver}, '★ 家具附加数据（%d 件）' % n)

    # ---------------------------------------------------------------- 房间改造
    if ep == 'revamp_room_attr':
        rid = _s(ctx.param('fjId') or ctx.param('roomId') or ctx.param('id') or '')
        attr = _dict(ctx.body_obj.get('attr')) if isinstance(ctx.body_obj, dict) else {}
        if not attr:
            attr = {'desc': _s(ctx.param('desc'))} if ctx.param('desc') else {}
        # ★ 必须有房间 id：她两处调用都是 `revampRoomAttr(room.id, map.mid, {desc=...})`
        #   （HomelandRoomUtil.lua:590,631）。没 id 就写进 `rooms[""]` 是脏数据。
        if not rid:
            return ctx.fail('缺少房间 id', '★ 房间属性变更：没有 fjId')
        # 房间必须在副本里（否则她 `map.room[fjId]` 是 nil，描述改了也看不到）
        if rid not in {r['fjId'] for r in _map_rooms(ctx, mid)}:
            return ctx.fail('副本里没有这个房间：%s' % rid, '★ 房间属性变更：fjId 不在副本内')
        if not attr:
            return ctx.fail('没有要修改的房间属性', '★ 房间属性变更：attr 为空')
        room = h['rooms'].setdefault(rid, {})
        room.update(attr)
        room['desc'] = _s(room.get('desc'))
        room['dsc'] = room['desc']
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园房间属性变更：%s ← %s（ver=%d）' % (rid, list(attr.keys()), ver))
        return ctx.ok({'ver': ver, 'fjId': rid, 'attr': room},
                      '★ 房间属性变更（%s）' % rid)

    if ep == 'transform_room':
        rid = _s(ctx.param('fjId') or ctx.param('roomId') or '')
        attr = _dict(ctx.body_obj.get('attr')) if isinstance(ctx.body_obj, dict) else {}
        new_type = _s(attr.get('roomid') or attr.get('roomType'))
        if not rid:
            rooms = _map_rooms(ctx, mid)
            rid = rooms[0]['fjId'] if rooms else ''
        if not rid:
            return ctx.fail('缺少房间 id', '★ 房间改造：没有 fjId')
        if not new_type:
            return ctx.fail('缺少目标房间类型', '★ 房间改造：attr.roomid 为空')
        tpl = _room_tpl(new_type)
        if not tpl:
            return ctx.fail('没有这种房间：%s' % new_type, '★ 房间改造：不在她的房间里表')
        # ★★ 2026-10-21（对照官方）：改造要过两道门槛，老实现一道都没有 ——
        #   可以把任意房间改成「仓库/卧室」这类不该能改的房型，也能超上限造好几个练功房。
        #   (a) `upgrade2` 白名单：她 `RoomRenovationLayer.lua:138` 只把 `upgrade2 == 1`
        #       的特殊房列进可选表（空房/屋外/门前/大门/仓库/卧室/筑心舫/聚义厅/
        #       玉露泉/水云间/太清台/翠微湖/昭阳轩 都是 0），并额外排除 005/011。
        #   (b) `admit` 建造上限：`['特殊房间类型']` 每类有上限（练功房 2、客房 4、
        #       田圃 2、下房 4、仓库 1…），她 `RoomRenovationLayer.lua:85` 用
        #       `HomelandRoomUtil:roomIsLimit` 挡下超限。
        _cn_new = _room_type_of(new_type)
        if _cn_new:
            # ★★ 2026-10-25（老板要求）：**允许把「空房」改造成豪宅专属的特殊房间**。
            #   她的 `特殊房屋` 表里这 7 种是 `upgrade2=0`（正常途径拿不到，只有豪宅自带）：
            #     筑心舫/聚义厅/玉露泉/水云间/太清台/翠微湖/昭阳轩
            #   本节（第 18 轮）之前服务端也硬拦着；现在放行，但**仍然排除**：
            #     结构件 屋外(002)/门前(003)/大门(004)、以及 仓库(005)/卧室(011)
            #     （后两个是房契预置的，改出来会跟"储物/睡觉"逻辑打架）。
            #   建造上限照旧走 `admit`（这 7 种都是 1，即每种最多一间）。
            _MANSION_SPECIAL = {
                'tsfangjian020', 'tsfangjian021', 'tsfangjian023', 'tsfangjian024',
                'tsfangjian025', 'tsfangjian026', 'tsfangjian027',
            }
            if ((_int(tpl.get('upgrade2'), 0) != 1 and new_type not in _MANSION_SPECIAL)
                    or new_type in ('tsfangjian005', 'tsfangjian011')):
                return ctx.fail('该房间无法改造成此类型。',
                                '★ 房间改造：%s 不在 upgrade2 白名单（upgrade2=%s）'
                                % (new_type, tpl.get('upgrade2')))
            _admit = 0
            for _v in _tables()['room_kind'].values():
                if isinstance(_v, dict) and _s(_v.get('roomtype')) == _cn_new:
                    _admit = _int(_v.get('admit'), 0)
                    break
            # 她 `HomelandRoomUtil:getExtraRoomLimitNum`：家里有「聚义厅」⇒ 客房上限 +2
            _rooms_now = _map_rooms(ctx, mid)
            if _cn_new == '客房' and any(
                    _s(_eff_room_type(h, _r)) == 'tsfangjian021' for _r in _rooms_now):
                _admit += 2
            if _admit > 0:
                _cnt = sum(1 for _r in _rooms_now
                           if _s(_r.get('fjId')) != rid
                           and _room_type_of(_eff_room_type(h, _r)) == _cn_new)
                if _cnt >= _admit:
                    return ctx.fail('该类型房间已达到建造上限。',
                                    '★ 房间改造：%s 已有 %d 间（admit=%d）'
                                    % (_cn_new, _cnt, _admit))
        # 玩家家具必须先由玩家收起，避免改造时丢失本地背包资产。
        if any(isinstance(f, dict) and _s(f.get('fjId')) == rid
               and not (h.get('furn_builtin') or {}).get(_s(f.get('fid')))
               for f in h['furniture']):
            return ctx.fail('请先收起房间里的玩家家具。', '★ 房间改造：房间内还有玩家家具')
        # ★★ 2026-10-21（对照官方攻略）：房间改造要**真扣银票**。
        #   官方成本表：空房1500/仓库2500/书房5000/藏剑室4000/藏衣室4000/练功房8000/
        #   饰品房4500/卧室3000/客房4000/田圃4000/厨房4000/调息室5000/炼器房8000/
        #   炼药房7500/闭关室6000/下房2000（客户端 `attr.upgradecost` 就是这张表的值）。
        #   以前只把它当 `remove_point` 回显，一分不扣。
        cost = _int(attr.get('upgradecost'), _int(ctx.param('point'), 0))
        if cost <= 0:
            cost = _int(tpl.get('upgradecost'), 0)      # 客户端没给就按她的房间表
        if cost > 0:
            if not _wallet_spend(ctx, 'yinpiao', cost):
                return ctx.fail('银票不足，改造需要%d银票。' % cost,
                                '★ 房间改造：银票不足（需 %d）' % cost)
        # 记下改造：房型 + 她整行模板（她拿它 tableCover 覆盖本地房间，并读 roomdsc）
        room = h['rooms'].setdefault(rid, {})
        room.update({
            '_t': time.time(),
            'roomType': new_type,
            'roomid': new_type,
            'roomname': _s(tpl.get('name') or tpl.get('roomname')),
            'roomdsc': _s(tpl.get('roomdsc') or tpl.get('desc')),
            'desc': _s(tpl.get('roomdsc') or tpl.get('desc')),
            'dsc': _s(tpl.get('roomdsc') or tpl.get('desc')),
            'furniturelimit': _int(tpl.get('furniturelimit'), 4),
        })
        # 房间里的旧家具：她 `processPrUpdateData` 会把 `type=="item"` 的全清掉 ⇒ 我们也撤走。
        # 已付款的件要先退回背包，不能改造一次就静默吞掉。
        _gone = [f for f in h['furniture']
                 if isinstance(f, dict) and _s(f.get('fjId')) == rid]
        _refund_furniture(ctx, h, _gone)
        h['furniture'] = [f for f in h['furniture']
                          if not (isinstance(f, dict) and _s(f.get('fjId')) == rid)]
        # ★ 改造后内置家具（她 `data.specialFurn` → `initFurnitureForUserMap`）
        #   `neizhiitem` 可能是 `a;b;c`（田圃 3 块地），逐件铺并受 furniturelimit 约束
        special = []
        _lim = _furn_limit(new_type)
        # ★ 2026-11-23（链路复核）：玩家收起过的内置件记在 `builtin_removed`。
        #   改造房间时旧实现直接按 neizhiitem 重铺，会无视这份记录，把木板床/
        #   草垫又摆回来（“收了又刷新”）。逐件消耗本房型该 jjId 的收起计数。
        _suppressed = {jjid: _int(h['builtin_removed'].get('%s|%s' % (rid, jjid)), 0)
                       for jjid in set(_builtin_list(new_type))}
        for jjid in _builtin_list(new_type):
            if len(special) >= _lim:
                break
            if _suppressed.get(jjid, 0) > 0:
                _suppressed[jjid] -= 1
                continue
            jj = by.get(jjid)
            if jj is None or not _placeable(new_type, jj):
                continue
            fid = _new_fid(h)
            h['furniture'].append({
                'fid': fid, 'jjId': jjid, 'fjId': rid,
                'itype': _int(jj.get('itype'), 0), 'extra': {},
            })
            h.setdefault('furn_builtin', {})[_s(fid)] = True
            if jjid not in h['special']:
                h['special'].append(jjid)
            rec = _furn_record(fid, jj, rid)
            rec.pop('fjId', None)          # 她那边会自己塞 `furn.fjId = fjId`
            special.append(rec)
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园房间改造：%s → %s(%s)，内置家具 %d 件，花费 %d 银票（ver=%d）'
                % (rid, _s(tpl.get('name') or tpl.get('roomname')), new_type,
                   len(special), cost, ver))
        # ★ 她读 `data.specialFurn`（数组）+ `data.remove_point`（数字）
        result = {'specialFurn': special, 'remove_point': cost,
                  'roomType': new_type, 'fjId': rid, 'ver': ver}
        result.update(current_overview(ctx, mid))
        return ctx.ok(result,
                      '★ 房间改造（%s → %s）' % (rid, _s(tpl.get('name') or tpl.get('roomname'))))

    # -------------------------------------- 房屋属性批量变更（拆房 / 设宴忠诚度）
    if ep == 'update_home_attr':
        fj_update = _dict(ctx.body_obj.get('fj_update')) if isinstance(ctx.body_obj, dict) else {}
        pr_update = _dict(ctx.body_obj.get('pr_update')) if isinstance(ctx.body_obj, dict) else {}
        jj_update = _dict(ctx.body_obj.get('jj_update')) if isinstance(ctx.body_obj, dict) else {}
        cost = _dict(ctx.body_obj.get('cost')) if isinstance(ctx.body_obj, dict) else {}

        # 1) 拆房间：`{roomId: {isdeleted="Y", ...}}`
        gone_rooms = []
        for rid, upd in fj_update.items():
            u = _dict(upd)
            if _s(u.get('isdeleted')).upper() == 'Y':
                gone_rooms.append(rid)
                room = h['rooms'].setdefault(rid, {})
                room['isdeleted'] = 'Y'
                # 她 `initNpcAndFurUpdateData` 会把房间里的家具写进 jj_update。
                # 拆房前先把已付款家具退回背包。
                _gone = [f for f in h['furniture']
                         if isinstance(f, dict) and _s(f.get('fjId')) == rid]
                _refund_furniture(ctx, h, _gone)
                h['furniture'] = [f for f in h['furniture']
                                  if not (isinstance(f, dict) and _s(f.get('fjId')) == rid)]
            else:
                room = h['rooms'].setdefault(rid, {})
                for k, v in u.items():
                    if k != 'isdeleted':
                        room[k] = _s(v)
        # 2) 家具删除：`{fid: {isdeleted="Y"}}`（她的键是去掉 "f_" 的 fid）
        for fid, upd in jj_update.items():
            if _s(_dict(upd).get('isdeleted')).upper() == 'Y':
                _target = _find_furniture(h, _s(fid))
                if isinstance(_target, dict):
                    _refund_furniture(ctx, h, [_target])
                h['furniture'] = [f for f in h['furniture']
                                  if _s(f.get('fid')) != _s(fid)]
        # 3) 仆人搬房间：`{rwId: {fjId: 新房间}}`（人员账本在 homeland_person，那边自己用）
        h.setdefault('pr_update', {})
        for rwid, upd in pr_update.items():
            h['pr_update'][_s(rwid)] = _s(_dict(upd).get('fjId'))

        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园属性批量变更：拆 %d 间 / 删 %d 家具 / 搬 %d 人，花费 %s%s（ver=%d）'
                % (len(gone_rooms), len(jj_update), len(pr_update),
                   _int(cost.get('value'), 0), _s(cost.get('unit'), 'yinpiao'), ver))
        # ★ 她只判 errcode，**不读 data**
        return ctx.ok({'ver': ver}, '★ 房屋属性变更（拆 %d 间 / 删 %d 件家具）'
                      % (len(gone_rooms), len(jj_update)))

    # ---------------------------------------------------------------- 插入事务
    if ep == 'push_affair':
        src = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
        if isinstance(src.get('data'), dict):
            src = src['data']
        aid = _int(src.get('affair_id'), _int(ctx.param('affair_id'), 1))
        # ★ 求购（5）：不是「往自己家塞一条」就完事 —— 要真托管钱、真开奖、真给地契
        if aid == 5:
            ok, msg = _push_ask(ctx, st, mid, h, src)
            if not ok:
                return ctx.fail(msg, '★ 求购被拒：%s' % msg)
            return ctx.ok({'ver': st.get('ver'), 'id': h['affairs'][-1]['id']},
                          '★ %s' % msg)
        row = {
            'id': _affair_id(h),
            'affair_id': aid,
            'biz_type': _int(src.get('biz_type'), 1),
            'from_id': _s(src.get('from_id')),
            'affair_val': _dict(src.get('affair_val')),
            'objId': _s(src.get('objId')),
            'userid': _s(src.get('userid') or ctx.headers.get('userid')),
            'is_read': 0, 'is_handle': 0,
            'is_local': _int(src.get('is_local'), 0),
            'state': _int(src.get('state'), 0),
            'create_time': time.strftime('%Y-%m-%d %H:%M:%S'),
        }
        if src.get('expired_time'):
            row['expired_time'] = _s(src.get('expired_time'))
        h['affairs'].append(row)
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园插入事务：id=%s affair_id=%s biz_type=%s（现 %d 条，ver=%d）'
                % (row['id'], aid, row['biz_type'], len(h['affairs']), ver))
        # ★ 她只判 errcode
        return ctx.ok({'id': row['id'], 'ver': ver},
                      '★ 插入事务（affair_id=%s，现 %d 条）' % (aid, len(h['affairs'])))

    # ---------------------------------------------------------------- 处理事务
    if ep == 'process_affair':
        aid = _int(ctx.param('aid'), -1)
        deal = _s(ctx.param('deal_type'), 'process')
        ptype = ctx.param('process_type')
        hit = None
        for a in h['affairs']:
            if isinstance(a, dict) and _int(a.get('id'), -1) == aid:
                hit = a
                break
        if hit is None:
            return ctx.fail('没有这条事务', '★ 处理事务：aid=%s 不在账本里' % aid)
        if deal == 'read':
            hit['is_read'] = 1
        elif _int(hit.get('affair_id'), 0) == 5:
            # ★ 求购：process_type 的语义**两边不同**（`AffairEvent:askToBuy`）。
            #   求购者：0=取消(退托管) / 1=领取地契 / 2=领取退款
            #   房主：  1=接受(成交)    / 2=拒绝
            #   单机的房主是模拟乡绅（不开面板），所以实际只走求购者那三条。
            _settle_asks(ctx, st, h)
            av = _dict(hit.get('affair_val'))
            dp_id = _s(av.get('dpId'))
            a = _dict((h.get('asks') or {}).get(dp_id))
            try:
                import fz_api.role_data as _rd
                me = _s((_rd.current_role(ctx) or {}).get('userid'))
            except Exception:                  # noqa: BLE001
                me = ''
            me = me or _s(ctx.headers.get('userid'))
            mine = _s(hit.get('from_id')) == me and bool(me)
            pt = _int(ptype, -1)
            state = _int(hit.get('state'), 0)
            if mine and pt == 1 and state == 1:
                _claim_ask_deed(ctx, st, h, a or {'dpId': dp_id,
                                                 'number': _int(av.get('number'), 0),
                                                 'unit': _s(av.get('currency')) or 'yinpiao',
                                                 'from_name': _s(av.get('from_name'))}, hit)
                ver = _bump_ver(st)
                ctx.save_json(STATE, st)
                ctx.log('家园求购：领取地契 %s（ver=%d）' % (dp_id, ver))
                return ctx.ok({'ver': ver, 'id': aid, 'dpId': dp_id},
                              '★ 求购成交·领取地契（%s）' % dp_id)
            if mine and pt in (0, 2):
                back = _int(av.get('number'), 0)
                unit = _s(av.get('currency')) or 'yinpiao'
                if back > 0:
                    _wallet_add(ctx, unit, back)
                h['affairs'] = [x for x in h['affairs'] if x is not hit]
                h.get('asks', {}).pop(dp_id, None)
                ver = _bump_ver(st)
                ctx.save_json(STATE, st)
                ctx.log('家园求购：%s %s，退回 %d %s（ver=%d）'
                        % (dp_id, '取消' if pt == 0 else '被拒领退款', back, unit, ver))
                return ctx.ok({'ver': ver, 'id': aid, 'number': back, 'unit': unit,
                               'currency': _wallet_all(ctx)},
                              '★ 求购退回 %d %s' % (back, unit))
            if not mine and pt == 1:
                # 房主接受（单机不会走到，留着以防将来有真人邻居）
                _claim_ask_deed(ctx, st, h, a or {'dpId': dp_id,
                                                 'number': _int(av.get('number'), 0),
                                                 'unit': _s(av.get('currency')) or 'yinpiao',
                                                 'from_name': _s(av.get('from_name'))}, hit)
                if _int((a or {}).get('number'), 0) > 0:
                    _wallet_add(ctx, _s((a or {}).get('unit')) or 'yinpiao',
                                _int((a or {}).get('number'), 0))
                ver = _bump_ver(st)
                ctx.save_json(STATE, st)
                return ctx.ok({'ver': ver, 'id': aid, 'dpId': dp_id},
                              '★ 求购：接受并转让 %s' % dp_id)
            # 其余（比如 state 0 时房主乱点）→ 只标已读，不删
            hit['is_read'] = 1
            ver = _bump_ver(st)
            ctx.save_json(STATE, st)
            return ctx.ok({'ver': ver, 'id': aid, 'state': state},
                          '★ 求购事务（%s，state=%s，ptype=%s）' % (dp_id, state, pt))
        else:
            # ★★ 2026-10-01：**缴纳地税要真的结清**（老板："房屋事务里没有缴纳地税的事项了"）。
            #   `AffairEvent:payLandTax`（`AffairEvent.lua:36-65`）→ `affair:processEvent()`
            #   → 就是我们这里。以前一律只把 `is_handle` 置 1 ⇒ 客户端只显示**未处理**的事务
            #   ⇒ 缴完那条就从面板上消失了（看起来像"事务没了"）。
            #   现在：按「日税 × 欠的天数」扣元宝，`pay_time` 推到今天（欠款归零），
            #   并且**保持 `is_handle = 0`** —— 事务留在面板上，欠款显示 0。
            if _int(hit.get('affair_id'), 0) == 2:
                av = _dict(hit.get('affair_val'))
                unit = _s(av.get('pay_unit')) or 'yuanbao'
                # ★★ 2026-10-25（老板拍板）：地税**只展示不扣费** ——
                #   欠多少天/多少钱照常算、照常显示（满足"看到要花多少钱"），
                #   点缴纳也照常"成功"并归零计时，但**一分钱不扣**；
                #   且 15 天官府收地已整体关闭（`homeland_land.TAX_RECLAIM_ENABLED=False`）
                #   —— 玩家多久不上线都不会丢地。旧实现按 `pay_base × 天数` 真扣，
                #   元宝/银票不够还会拒缴。
                days = min(_days_since(av.get('pay_time')), 30)
                cost = _int(av.get('pay_base'), 0) * days
                av['pay_time'] = int(time.time())
                hit['affair_val'] = av
                hit['is_handle'] = 0          # ★ 留在面板上（不要让它消失）
                hit['is_read'] = 1
                ver = _bump_ver(st)
                ctx.save_json(STATE, st)
                ctx.log('家园缴纳地税（展示制，不扣费）：aid=%s 欠 %d 天 应 %d %s，pay_time 归零（ver=%d）'
                        % (aid, days, cost, unit, ver))
                return ctx.ok({'ver': ver, 'id': aid, 'is_handle': 0, 'is_read': 1,
                               'cost': cost, 'pay_unit': unit,
                               'currency': _wallet_all(ctx)},
                              '★ 缴纳地税（%d 天 / %d %s，展示制不扣费）' % (days, cost, unit))
            hit['is_handle'] = 1
            hit['is_read'] = 1
            if ptype is not None:
                hit['process_type'] = _int(ptype, 0)
            # 求购 / 邀请函这类「处理完就消失」
            if _int(hit.get('affair_id'), 1) in (5, 6, 7, 8, 9, 10, 11, 12, 13):
                h['affairs'] = [a for a in h['affairs'] if a is not hit]
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园处理事务：aid=%s deal_type=%s process_type=%s ⇒ %s（ver=%d）'
                % (aid, deal, ptype, deal, ver))
        return ctx.ok({'ver': ver, 'id': aid, 'is_handle': _int(hit.get('is_handle'), 0),
                       'is_read': _int(hit.get('is_read'), 0)},
                      '★ 处理事务（aid=%s %s）' % (aid, deal))

    if ep == 'process_pay_affairs':
        ids = _num_list(ctx.body_obj.get('aids') if isinstance(ctx.body_obj, dict)
                        else ctx.param('aids'))
        # 排障用：只打解析出来的 aids 与账本 id（**不打上行原文**，正文里有她的存档字段）
        ctx.log('家园发薪上行：aids=%r 账本 id=%r'
                % (ids, [_int(a.get('id'), -1) for a in h['affairs'] if isinstance(a, dict)]))
        done, by_unit, short = [], {}, []
        keep = []
        h.setdefault('paid', {})
        now = int(time.time())
        for a in h['affairs']:
            if not isinstance(a, dict):
                continue
            if _int(a.get('id'), -1) in ids and _int(a.get('affair_id'), 0) in (3, 4):
                av = _dict(a.get('affair_val'))
                unit = _s(av.get('pay_unit')) or 'yinpiao'
                if unit not in ('yinpiao', 'yuanbao'):
                    unit = 'yinpiao'
                cost = _int(av.get('pay_base'), 0) * min(_days_since(av.get('pay_time')), 30)
                # ★★ 2026-10-25（老板拍板）：仆人/门客**发薪只展示不扣费** ——
                #   欠薪多少照常算、照常显示（"欠薪X银票"的爽感保留），
                #   点发薪照常"成功"并重置发薪日，但**一分钱不扣**：
                #   玩家长期不上线也不会欠薪爆炸、仆人不会离开。
                #   （旧实现按 `pay_unit` 真扣对应币种，钱不够整单拒绝。）
                # if cost > 0 and not _wallet_spend(ctx, unit, cost):
                #     short.append(_s(av.get('name')) or _s(av.get('rwId')))
                #     keep.append(a)
                #     continue
                by_unit[unit] = by_unit.get(unit, 0) + cost
                # ★ 发完薪把「上次发薪日」记到今天：她自己的规矩是**每 7 天发一次薪**，
                #   下次 `_sync_salary_affairs` 满 7 天才再生成事务（否则欠薪名册
                #   会刚发完又冒出来，且仆役薪资面板永久为空）。
                rw = _s(av.get('rwId'))
                if rw:
                    h['paid'][rw] = now
                done.append(_int(a.get('id'), -1))
            else:
                keep.append(a)
        h['affairs'] = keep
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园发薪：处理 %d 条 %s，钱袋子 %s（ver=%d）'
                % (len(done), by_unit or '{}', _wallet_all(ctx), ver))
        if short and not done:
            return ctx.fail('%s的薪水暂时发不出（钱不够）。' % '、'.join(short),
                            '★ 家园发薪：%s 余额不足' % '、'.join(short))
        # ★ 她只判 errcode
        return ctx.ok({'ver': ver, 'aids': done, 'by_unit': by_unit,
                       'paid': sum(by_unit.values()),
                       'currency': _wallet_all(ctx)},
                      '★ 批量发薪（%d 条 / %s）'
                      % (len(done), by_unit or '{}'))

    if ep == 'get_affair_list':
        _settle_asks(ctx, st, h)
        _push_default_affairs(ctx, mid, h)
        btype = _int(ctx.body_obj.get('biz_type') if isinstance(ctx.body_obj, dict)
                     else ctx.param('biz_type'), -1)
        # ★ 她两个调用点一定带 biz_type（管家=1、信差=3）；万一没带，按「房屋事务」给，
        #   免得面板一片空白（`RoomAffairLayer:initAffairList` 空表会走 Panel_none）。
        if btype in (-1, None):
            btype = 1
        limit = _int(ctx.args[0] if ctx.args else ctx.param('limit'), 0)
        if limit <= 0:
            limit = 20
        rows = []
        for a in h['affairs']:
            if not isinstance(a, dict):
                continue
            if btype not in (-1, None) and _int(a.get('biz_type'), 1) != btype:
                continue
            rows.append(a)
        rows.sort(key=lambda a: (_int(a.get('affair_id'), 0), _s(a.get('create_time'))))
        rows = rows[:limit]
        # ★ data 必须是**数组**（`table.sort` + `ipairs`）—— 见 `_payload`
        out = [_affair_row(a, i) for i, a in enumerate(rows)]
        ctx.save_json(STATE, st)
        return _payload(ctx, out, '★ 事务列表（biz_type=%s，%d 条）' % (btype, len(out)))

    # ---------------------------------------------------------------- 房屋还原
    if ep == 'restore_user_map':
        # ★ 官方：房间还原要花 **10000 银票**（且管家忠诚 ≥6，客户端已按忠诚开按钮）。
        if not _wallet_spend(ctx, 'yinpiao', 10000):
            return ctx.fail('银票不足，房间还原需要10000银票。',
                            '★ 房间还原：银票不足（需 10000）')
        n = len(h['furniture'])
        # 还原前把已付款家具退回背包；内置件不退。
        _refund_furniture(ctx, h, h['furniture'])
        h['furniture'] = []
        h['rooms'] = {}
        h['special'] = []
        h['furn_paid'] = {}
        h['furn_builtin'] = {}
        h['map_extra'] = {}
        h['affairs'] = []
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园还原：撤销 %d 件家具 / 全部改造（mid=%s，ver=%d）' % (n, mid, ver))
        # ★ 她只判 errcode
        return ctx.ok({'ver': ver, 'removed': n}, '★ 房屋还原（撤销 %d 件家具）' % n)

    # ------------------------------------------------------- 大门 / 对联（地图附加）
    if ep == 'upload_map_extra':
        attr = _dict(ctx.body_obj.get('attr')) if isinstance(ctx.body_obj, dict) else {}
        point = _int(ctx.param('point'), 0)
        extra = h.setdefault('map_extra', {})
        # ★★ 2026-10-24（大门/对联）：**价格由服务端按她的表定**，不信上行的 point。
        #   客户端 `DamenRenovationLayer`/`DuiLianLayer` 上行的 point 就是表价，
        #   但抓包改 0 就是 0 价购买；且旧实现 `point = min(point, remain)` 在
        #   银票不足时把余额扣光然后**成功** ⇒ 0 银票也能换大门。现在：
        #   `doorId` ⇒ `familylist["大门信息"].doorcost`，`couplet` ⇒ `["对联"].cost`；
        #   余额不足**明确拒绝**（她本地没有预检，全信服务端）。
        _price = 0
        _price_what = ''
        if 'doorId' in attr:
            door_id = _s(attr.get('doorId'))
            _door = next((d for d in _door_list() if _s(d.get('doorid')) == door_id), None)
            if door_id and _door is None:
                return ctx.fail('没有这种大门：%s' % door_id, '★ 大门改造：doorId 不在她的表里')
            if door_id and _door is not None:
                _price = max(0, _int(_door.get('doorcost'), 0))
                _price_what = _s(_door.get('doorname')) or door_id
            extra['doorId'] = door_id
            extra['doorName'] = _s((_door or {}).get('doorname')) or ''
        if 'couplet' in attr:
            dl_id = _s(attr.get('couplet'))
            _dl = next((d for d in _duilian_list() if _s(d.get('id')) == dl_id), None)
            if dl_id and _dl is None:
                return ctx.fail('没有这副对联：%s' % dl_id, '★ 对联改造：id 不在她的表里')
            if dl_id and _dl is not None:
                _price += max(0, _int(_dl.get('cost'), 0))
                _price_what = (_price_what + ' + ' if _price_what else '') + dl_id
            extra['couplet'] = dl_id
            extra['coupletDsc'] = _s((_dl or {}).get('dsc')) or ''
        for k, v in attr.items():
            if k not in ('doorId', 'couplet'):
                extra[_s(k)] = v
        # 真扣银票 —— 唯一账本 `fz_api.wallet`（不再在 STATE 里留 currency 副本）。
        # ★ 2026-10-24：改按**表价**扣，不足拒绝（原来是 min(point, remain) ⇒ 免费）。
        ic = _ic()
        remain = ic.get_currency(ctx, 'yinpiao') if ic else 0
        if _price > 0:
            if remain < _price:
                return ctx.fail('银票不足，需要%d银票，当前只有%d银票。' % (_price, remain),
                                '★ 大门/对联改造：银票不足（%s 需 %d，余 %d）'
                                % (_price_what, _price, remain))
            if not (ic and ic.add_currency(ctx, 'yinpiao', -_price) is not None):
                return ctx.fail('银票不足，需要%d银票。' % _price,
                                '★ 大门/对联改造：扣款失败（%d）' % _price)
            point = _price
        st.pop('currency', None)
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        left = ic.get_currency(ctx, 'yinpiao') if ic else 0
        ctx.log('家园地图附加：%s，扣 %d 银票（余 %s，ver=%d）'
                % (list(attr.keys()), point, left, ver))
        # ★ 她读 `data.remove_point`（数字）
        return ctx.ok({'remove_point': point, 'ver': ver, 'extra': extra,
                       'yinpiao': left},
                      '★ 大门/对联改造 %s（扣 %d 银票）' % (_price_what or '-', point))

    # ---------------------------------------------------------------- 家园宝物
    # ★ `use_homebw` 已迁到 `homeland_person`（那边才有仆人账本、每日次数、特性表）。
    #   这里保留一小段说明，防止以后又被"顺手补回来"。
    if ep == 'use_homebw':
        return None                                    # 交给 homeland_person

    # ------------------------------------------------- 悬兵洞 / 藏衣阁（客户端数据）
    if ep == 'get_client_data':
        ctype = _s(ctx.param('type') or '')
        listed = _storage_list(ctx, ctype)
        # ★ 她读 `data.flag`（数字）+ `data.item`（对象：key→{itemId, info}）
        items = {}
        for i, it in enumerate(listed):
            if isinstance(it, dict) and it.get('itemId'):
                items[_s(it.get('web_id') or (i + 1))] = {
                    'itemId': _s(it.get('itemId')),
                    'info': _dict(it.get('info')) or None,
                }
        return ctx.ok({'flag': 1, 'item': items, 'type': ctype,
                       'count': len(items), 'offset': _int(ctx.param('offset'), 0)},
                      '★ %s 客户端数据（%d 件）' % (ctype or '?', len(items)))

    if ep == 'upload_client_data':
        # ★★ 2026-10-21 补：玄兵洞 / 藏艺阁「存兵」。
        #   她 `HttpManager:uploadClientData(type, data)`（`HttpManager.lua:2011`）
        #   上行 `{type, data}`；调用点两处：
        #     `XuanBingDongOld.lua:205`  type="xuanbingdong", data={itemId, info?}
        #     `CangYiGeOld.lua:174`      type="cangyige",     data={itemId}
        #   回调成功（errcode==0）后读 **`data.id`**，存进本地 `rightList[itemId]`
        #   （取回时 `{id = rightList[itemId], state = "1"}` 再打回来）。
        #   ⇒ 服务端只要把这条登记进本模块的 `storage[<type>]`（读的一侧
        #   `get_client_data` / `get_ckitems_list_by_uid` 早就在读它了），
        #   并把同一个 `web_id` 当 `data.id` 回下去，取回时就能对上号。
        ctype = _s(ctx.param('type'))
        _bo = ctx.body_obj if isinstance(ctx.body_obj, dict) else {}
        data = _dict(_bo.get('data') if _bo.get('data') is not None else ctx.param('data'))
        iid = _s(data.get('itemId'))
        if ctype not in ('xuanbingdong', 'cangyige'):
            return ctx.fail('暂时无法存入这里。', '★ 存物：未知 type=%s' % (ctype or '?'))
        if not iid:
            return ctx.fail('没有要存入的物品。', '★ 存物：data.itemId 为空')
        box = st.get('storage')
        if not isinstance(box, dict):
            box = st['storage'] = {}
        lst = box.get(ctype)
        if not isinstance(lst, list):
            lst = box[ctype] = []
        # 全局自增 web_id（两个储物箱共用一个序列 ⇒ 取回时 id 不会串箱）
        wid = str(_int(st.get('storage_seq'), 0) + 1)
        st['storage_seq'] = _int(wid, 1)
        lst.append({
            'web_id': wid, 'itemId': iid, 'total': 1,
            'update_time': int(time.time()),
            'info': _dict(data.get('info')),
        })
        ver = _bump_ver(st)
        ctx.save_json(STATE, st)
        ctx.log('家园存物：%s ← %s（web_id=%s，现 %d 件）' % (ctype, iid, wid, len(lst)))
        return ctx.ok({'id': wid, 'itemId': iid, 'ver': ver},
                      '★ 存入%s《%s》' % (ctype, iid))

    if ep == 'get_ckitems_list_by_uid':
        uid = _s(ctx.param('uid') or '')
        ckname = _s(ctx.param('ckname') or '')
        listed = _storage_list(ctx, ckname)
        # ★ 她读 data.list（数组，元素 `{itemId, total, update_time}`）
        out = []
        for it in listed:
            if not isinstance(it, dict) or not it.get('itemId'):
                continue
            out.append({
                'itemId': _s(it.get('itemId')),
                'total': _int(it.get('total'), 1),
                'update_time': _int(it.get('update_time'), int(time.time())),
                'uid': uid,
            })
        return ctx.ok({'list': out, 'uid': uid, 'ckname': ckname},
                      '★ %s 物品列表（uid=%s，%d 件）' % (ckname or '?', uid, len(out)))

    return None
