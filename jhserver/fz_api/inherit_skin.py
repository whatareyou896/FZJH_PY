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
"""继承/转生/换皮/属性点洗点/自创武学补充/武学记录学习/地宫古迹任务 —— 1:1 还原她的接口。

契约出处（都在 `C:\\apkwork\\ink_dec\\src\\app` 里，逐个读过回调体）：

继承/转生（`views/layer/InheritLayer/`、`models/inherit/Inherit.lua`）
  * `createNextRoleTask`  ← `HttpManager:CreateHeir(heirName)`，上行 `{name}`
        `InheritSetNameLayer.lua:96-129` 回调读 `data.userid`(字符串) / `data.name`；
        **errcode==3 是"名字已存在"**，她那边照样读 `data.userid`+`data.name` 继续走。
  * `finishNextRoleTask`  ← `HttpManager:inherit(...)`，上行
        `{roleData={roleData}, dataVer=..., currencyVersion=...}` + 头 `userid`；
        `Inherit.lua:633-668` 回调**只认 errcode**：0=传承成功（Game:restart）、
        **6=已经传承过了**、其它 → PopText(errmsg)。
  * `get_chuanchen_user_info` ← `HttpManager:getInheritHistoryRoleAttr(data)`
        上行正文就是一个**字符串数组**（`Inherit.lua:177` 传 `{"zhengqi","xingzhen"}`）；
        回调读 `data[1].zhengqi`(数字) 与 `data[1].xingzhen.effectsCount.<effectId>`(数字)
        —— `effectsCount` 必须是**表**，她拿它 `pairs()` 再查 `script.others.zouxuejing` 的
        `effect[id].value`。`data` 直接用 `MapIsEmpty` 判空 ⇒ **回 `[]` 是合法"没数据"**。

学艺/请教（`InheritConsultLayer.lua:112,233`）
  * `get_other_skills` ← `HttpManager:getOtherSkills(inheritIndex)`，上行 `{inheritIndex}`
        回调读 `data.userid`(字符串，再当 `studyOtherSkill` 的入参) 与
        `data.list`(**表**：`for skillId, exp in pairs(data.list)` ⇒ 技能id→经验 的字典)。
  * `study_other_skill` ← `HttpManager:studyOtherSkill(userid, skillid)`，
        上行 `{userid, skill}`；回调**只认 errcode**（0 → 本地记经验）。

换皮（`models/ChangeHouseSkin/ChangeHouseSkin.lua:203,225`）
  * `buy_ui_theme`  ← `HttpManager:buyUiTheme(uiId)`，URL 尾段带参数 `buy_ui_theme/<uiId>`；
        回调读 **`data.remove`(数字)**：`self.__canghuangling = math.max(self.__canghuangling - data.remove, 0)`
        ⇒ 少这个字段直接 `attempt to perform arithmetic on a nil value`。
  * `use_ui_theme`  ← `HttpManager:useUiTheme(uiId)`，URL 尾段带参数 `use_ui_theme/<uiId>`；
        回调只认 errcode：**0=使用成功 / 2=皮肤已在使用中**，两者都走成功分支。
      皮肤清单本身在 `fz_boot_server.py:697` 的 `get_ui_theme_list` 里给出（7 套），
      皮肤 id 取自 `res/script/skin/UISkinlistConfig.lua` 的 `Sheet1`。

洗点（`models/AttrPointRemove/AttrPointRemove.lua:77,133`）
  * `get_attribute_times` / `remove_attribute_point` ← 无上行参数，POST。
        回调读 **`data.count` / `data.cooltime` / `data.num` / `data.remove`**，
        四个都过 `tonumber()`；`count`=上限、`num`=剩余、`cooltime`=冷却秒、`remove`=单次元宝价。
        冷却在客户端算：`self.__endTime = GetTime() + self.__removeCoolTime`。

自创武学补充（`models/SelfCreatedSkillSystem/SelfCreatedSkillPropSystem.lua:22`；
`presenters/selfCreatedSkill/zhaoImprovedPool/ZhaoCreatePropPresenter.lua:66-76`、
`ZhaoImprovedPoolPresenter.lua:82-92`）
  * `get_propList` ← `HttpManager:getPropList(propType)`，URL 尾段带参数
        `get_propList/<propType>`（1=创作道具 / 2=改良道具）。
        回调把 `data` **当数组 `ipairs`**，逐项读 `v.propId`(字符串) + `v.count`(数字)，
        再用 `SelfCreatedSkillManager:getPropMap(v.propId)` 去 `script.selfCreatedSkill.propMap["Sheet1"]`
        查名字/描述/类型 ⇒ **propId 必须是那张表里的键**，`count` 必须是数字。
        `propMap` 用 `functionType` 区分：1=创作道具 / 2=改良道具。

武学记录/学习（`models/recordAndLearnSKills/recordAndLearnSKills.lua:238,250,321,340`）
  * `record_skill` / `learn_skill` ← 上行 `{skill_id, skill_type}` / `{skill_id}`；回调只认 errcode。
  * `get_record_skills` ← 无上行参数，GET。两处回调读的字段并集：
        `data.record_skills`(数组，`ipairs` 逐项当技能id) —— 已记录的武学；
        `data.dream_skills`(数组) —— **`MapIsEmpty(data.dream_skills == false)` 是她自己的写法
        （把比较结果传进去了），所以这个 `ipairs` 一定会跑，**必须是数组**，给 nil 必崩**；
        `data.learn.currency_cost`(数字) + `data.learn.currency_type`(字符串)
        与 `data.record.currency_cost` + `data.record.currency_type`
        —— 她 `Role:getCHAttrName(currency_type)` 拿去查中文名，两种动作各一套。

地宫古迹任务（`models/SelfCreatedSkillSystem/SelfCreatedSkillTask/SelfCreatedSkillTaskModel.lua`；
`views/layer/ActionLayer/SelfCreatedTaskActionLayer.lua`；
`models/map/MapHandle/Modules/SelfCreatedSkillModule.lua:117-151`；
`models/map/MapHandle/Modules/BaseResults.lua:1097-1110`）
  * `accept_task` / `finish_task` / `reset_task` / `submit_task` / `get_task_info`
        ← 上行 `{task_id, extra}` / `{task_id}`（`task_id` 客户端写死 `"task22"`）。
        `__updateTaskInfo` 逐字段读：
            `state` / `start_time` / `end_time` / `dcount` / `zcount` /
            `extra.roleLv` / `extra.luck` / `extra.kongfu` / `extra.exp`
        其中一个为空她是 `assert(false, "task22 地宫古迹任务更新数据为空值")` ⇒ 全都要给。
        状态常量在她 `Definition.lua:208-216`：3空闲 / 4挂机 / 6已接 / 7待提交 / 9已完成。
        errcode 语义（`SelfCreatedTaskActionLayer.lua:68-152`、`BaseResults.lua:1100-1108`、
        `SelfCreatedSkillModule.lua:127-148`）：
            accept : 0成功 / 1已完成 / 2已接过 / 3当天次数上限
            finish : 0成功 / 2未接取 / 3已提交
            reset  : 0成功 / 1未接取 / 2无需重置 / 3本周已完成
            submit : 0成功 / 1已提交 / 2未接取 / 3尚未完成 / 5超过提交时间
        `submit_task` 成功时回调还读 **`data.task`**(任务对象) 与
            **`data.reward.client.attrs`**(字典：属性名→数值) 和
            **`data.reward.server.currency`**(字典：货币id→数值)、
            **`data.reward.server.selfCreatedItems`**(字典：propMap的id→数量)
            —— 只有 `errcode==0/5` 才读 `data.task`，所以 5 也要带 `task`。

内容全部取自她自己的资源表（`C:\\apkwork\\fangzhi_lua_dec\\assets\\res\\script`，
经 `work/fz_luatable.py`）：
  * `skin/UISkinlistConfig.lua` → `Sheet1`：7 套界面皮肤（default / uijiemian1..6）
  * `selfCreatedSkill/propMap.lua` → `Sheet1`：10 件创作/改良道具（`functionType` 分 1/2）
  * `skill/skill.lua` → `skills`：770 条武学（`id`/`name`/`methods`/`type`/`familyId`）
  * `zhishiSkills/zhishiSkillsParamsConf.lua` → `知识通用参数`：
        `transform_money`(洗点次数上限=5) / `strNeed,dexNeed,conNeed,intNeed`(=30)
  * `map/mapConditionAndResult/fb220.lua` → 地宫古迹（fb220）的
        `完成古迹任务` 里程碑（50/100/200/300/400 点）、
        `历练副本改良道具变化` (glczwanquanchongzhi001 ×1)、`副本无动画跳转` fb02_95
  * `others/monetarymanagement.lua` → `Sheet1`：货币 id→中文名
        （武学要领 amartial / 武学心得 bmartial）
  * `others/zouxuejing.lua` → `effect.<id>.value`：行针特效数值（论道要用）
  * 玩家真实存档 `work/role_store_dev1_raw.json` 的 `skills` / `inheritHistory` / `zhengqi`

持久状态：`work/inherit_skin_state.json`，按 `userid` 分玩家：
    players[<userid>] = {
        heir          : {userid, name, createdAt} | null   取好名的继承人（createNextRoleTask 建的）
        inheritCount  : 已传承次数
        nextRole      : {roleData, dataVer, currencyVersion, at} | null  最近一次交上来的新角色存档
        uiThemes      : [已购买的 uiId]
        usedUiId      : 当前使用的 uiId
        wash          : {count, num, lastTime}   剩余次数/上次洗点时间（冷却按 cooltime 推）
        props         : {propId: count}          自创武学的创作/改良道具
        propActive    : 最近一次使用的道具（记她 `setPropId` 那一步）
        recorded      : [已记录到先贤书案的技能id]
        learned       : [已从书案学会的技能id]
        studied       : [已向前辈请教过的技能id]
        task          : {state, start_time, finish_time, end_time, dcount, zcount,
                         gujiPoint, roleLv, luck, kongfu, exp, rewardTime}
    }

**与原版的已知差异 / 还没做**（诚实列出来，不拿假数据糊）：
  1. `finishNextRoleTask` 只做真实的"接档 + 计次"（把客户端 `role:getTrimData()` 上行的
     整份新角色存档按 `nextRole` 落盘、`inheritCount` +1、`heir` 清空），
     **没有**做原版服务端那一大套"新角色资质继承/门派生灭/背包转移"的换算 ——
     那套公式不在客户端里，公开资料也没有，**不编**。
  2. `study_other_skill` 的真实经验是客户端本地 `addSkillExp` 写的（`InheritConsultLayer:studySkill`），
     服务端只记"这条技能被请教过"；也不扣她的江湖阅历（阅历在存档里，本模块不碰）。
  3. `get_record_skills` 的 `currency_cost` 用 **1**（`record_skill`/`learn_skill` 各扣 1 个），
     因为 `武学要领(amartial)`/`武学心得(bmartial)` 这两张货币在 `monetarymanagement.lua` 里
     只有 id/名字、**没有单价字段**，原版单价在服务端配置里；这是唯一一个本模块自己定的常数。
  4. 地宫古迹的"完成线"用她 fb220 里真实存在的里程碑最大值 **400 点**（`rlt_digonglevel04`）；
     `accept_task` 没有做"当天次数上限"（errcode=3 那条），因为客户端与服务端配置里
     **都没有每日次数表**，不另造；只拦"本周已完成"与"状态不对"。
  5. `use_create_prop` / `use_improve_prop` 是**别人的接口**（`self_created_skill.py` 的 docstring
     里声明"不在本模块接口里"，但全仓 `fz_api/*.py` 里两个都没实现，仍是宽容占位），
     本模块按分工清单实现；若 `fz_api/__init__.py` 的撞车检测报重复，以模块名排序在前的为准。
  6. 本目录用到的 `canInherit`（`Inherit.lua:624` 的传承前置校验）与
     `upload_wash_attribute_record`（`AttrPointRemove.lua:232` 的上报）
     **不在我的 JSON 清单里**，没有实现，只在本条里报告给上级。
"""
import copy
import json
import os
import re
import shutil
import threading
import time
import traceback

NAME = 'inherit_skin'
TITLE = '继承/转生/换皮/属性点/自创武学补充/学艺'
ENDPOINTS = [
    # —— 继承 / 转生 ——
    'createNextRoleTask',
    'finishNextRoleTask',
    'get_chuanchen_user_info',
    # —— 学艺（向历代前辈请教）——
    'get_other_skills',
    'study_other_skill',
    # —— 换皮 ——
    'buy_ui_theme',
    'use_ui_theme',
    # —— 洗点 ——
    'get_attribute_times',
    'remove_attribute_point',
    'upload_wash_attribute_record',      # ★ 洗点/洗髓丹记录上报（客户端只判 errcode）
    # —— 自创武学补充（道具）——
    'get_propList',
    'use_create_prop',
    'use_improve_prop',
    # —— 武学记录 / 学习 ——
    'get_record_skills',
    'learn_skill',
    'record_skill',
    # —— 地宫古迹任务（自创武学任务）——
    'accept_task',
    'finish_task',
    'get_task_info',
    'reset_task',
    'submit_task',
]

STATE = 'inherit_skin_state.json'
ROLE_STATE = 'role_store_dev1_raw.json'          # 玩家真实存档（skills / inheritHistory / zhengqi）
RES_DIR = _fz_res()

# ---- 她 `Definition.lua:208-216` 的任务状态常量 ----
TASK_STATE_IDLE = 3
TASK_STATE_ACCEPT = 6
TASK_STATE_TO_SUBMIT = 7
TASK_STATE_COMPLETE = 9

TASK_ID = 'task22'                                # `SelfCreatedSkillTaskModel.lua:7`

# ---- 洗点：`AttrPointRemove.lua:25-31` 的客户端硬编码默认 ----
WASH_COOLTIME = 3600 * 12                         # 单次冷却 12 小时
WASH_PRICE = 300                                  # 单次 300 元宝
WASH_ATTR_NEED = {'str': 30, 'dex': 30, 'con': 30, 'int': 30}   # 兜底；真值读参数表

# 先贤书案的两种花费：`others/monetarymanagement.lua` 里真实存在的两种货币
RECORD_CURRENCY = 'amartial'                      # 武学要领（记录）
LEARN_CURRENCY = 'bmartial'                       # 武学心得（学习）
# ★ 唯一一个本模块自定的常数，原因见模块 docstring 第 3 条（她的货币表里没有单价）
SKILL_COST = 1

# 地宫古迹的完成线：她 fb220 `rlt_digonglevel00..04` 的真实里程碑
GUJI_MILESTONES = [50, 100, 200, 300, 400]
GUJI_FINISH = max(GUJI_MILESTONES)

# 她 fb220 里真实会掉的改良道具（`rlt_getitem02`）
GUJI_PROP_ID = 'glczwanquanchongzhi001'

# ---------------------------------------------------------------------------
# 资源表（懒加载 + 缓存；任何一张读不到都退化成 {}，绝不让接口抛异常）
# ---------------------------------------------------------------------------
_RES = {}
_RES_READY = False
_RES_LOCK = threading.Lock()

# `zhishiSkillsParamsConf.lua` 用了 `[=[...]=]` 长括号字符串，`fz_luatable` 解析不了
# （实测 `ValueError: 无法识别值 '[=[{...'`）⇒ 这里**只用正则抽 `["key"]={["content"]=...}`**，
# 不做整表解析，拿到的都是她表里的真实值。
_PARAM_RE = re.compile(
    r'\["((?:[^"\\]|\\.)*)"\]=\{?\["content"\]\s*=\s*'
    r'(?:\[\[(.*?)\]\]|\[=\[(.*?)\]=|(-?[0-9.]+))', re.S)




def _num(v, default=0):
    """她表里的数字可能是 int/float/数字字符串，统一成 int/float。"""
    if isinstance(v, bool) or v is None:
        return default
    if isinstance(v, (int, float)):
        return v
    try:
        f = float(str(v).strip())
    except (TypeError, ValueError):
        return default
    return int(f) if f.is_integer() else f


def _key(v):
    """表键统一成字符串（她 lua 表里既有 `["1"]` 也有 `[1]`）。"""
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _load_table(*rel):
    try:
        import fz_luatable
        t = fz_luatable.load_lua_table(os.path.join(RES_DIR, *rel))
        return t if isinstance(t, dict) else {}
    except Exception:                                  # noqa: BLE001
        return {}


def _load_zhi_shi_params():
    """读 `zhishiSkills/zhishiSkillsParamsConf.lua` 的 `知识通用参数`（长括号字符串用正则抽）。"""
    out = {}
    try:
        p = os.path.join(RES_DIR, 'zhishiSkills', 'zhishiSkillsParamsConf.lua')
        with open(p, encoding='utf-8', errors='replace') as f:
            txt = f.read()
    except OSError:
        return out
    for m in _PARAM_RE.finditer(txt):
        k = m.group(1)
        raw = m.group(2) if m.group(2) is not None else (
            m.group(3) if m.group(3) is not None else m.group(4))
        if raw is None:
            continue
        out[_key(k)] = raw.strip()
    return out


def _ensure_res():
    global _RES_READY
    if _RES_READY:
        return
    with _RES_LOCK:
        if _RES_READY:
            return
        # 皮肤：`skin/UISkinlistConfig.lua` → Sheet1（7 套）
        skin = _load_table('skin', 'UISkinlistConfig.lua')
        _RES['ui_skin'] = skin.get('Sheet1') or skin or {}
        # 自创武学道具：`selfCreatedSkill/propMap.lua` → Sheet1（10 件）
        pm = _load_table('selfCreatedSkill', 'propMap.lua')
        _RES['prop_map'] = {_key(k): v for k, v in (pm.get('Sheet1') or pm or {}).items()}
        # 武学：`skill/skill.lua` → skills（770 条）
        sk = _load_table('skill', 'skill.lua')
        _RES['skill'] = sk.get('skills') or {}
        # 知识通用参数
        _RES['param'] = _load_zhi_shi_params()
        # 行针特效数值：`others/zouxuejing.lua` → effect.<id>.value
        zx = _load_table('others', 'zouxuejing.lua')
        _RES['xingzhen'] = zx.get('effect') or {}
        _RES_READY = True


def _res(name, default=None):
    _ensure_res()
    v = _RES.get(name)
    return default if v is None else v


def _param(key, default=0):
    """从 `知识通用参数` 取一个值（数字就转数字，否则回原字符串）。"""
    v = _res('param', {}).get(_key(key))
    if v is None:
        return default
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        try:
            return float(str(v).strip())
        except (TypeError, ValueError):
            return v


def _wash_limit():
    """洗点次数上限：她 `TRANSFORM_MONEY = transform_money`（真值 5）。"""
    return int(_num(_param('transform_money', 5), 5)) or 5


def _attr_need():
    """四种属性的洗点下限：她 `strNeed/dexNeed/conNeed/intNeed`（真值都是 30）。"""
    out = dict(WASH_ATTR_NEED)
    for attr, key in (('str', 'strNeed'), ('dex', 'dexNeed'),
                      ('con', 'conNeed'), ('int', 'intNeed')):
        out[attr] = int(_num(_param(key, out[attr]), out[attr]))
    return out


# ---------------------------------------------------------------------------
# 状态
# ---------------------------------------------------------------------------
# Only the purchased/selected UI skin is shared by all roles.
_SKIN_KEYS = ('uiThemes', 'usedUiId')


def _ensure_role_players(ctx, st):
    """Split a legacy account-keyed player once, preserving its original role.

    A migration can record legacyRoleId before the player switches slots. Existing
    v2 files without that marker bind their legacy state to the then-active role.
    """
    import fz_api.identity as ID
    if not ID.is_migrated(ctx) or isinstance(st.get('rolePlayers'), dict):
        return False
    players = st.get('players') if isinstance(st.get('players'), dict) else {}

    def _lineage_score(rec):
        """越高越像是真正承载传承史的那一条。"""
        if not isinstance(rec, dict):
            return -1
        score = 0
        if int(_num(rec.get('inheritCount'), 0)) > 0:
            score += 100
        hist = rec.get('history')
        if isinstance(hist, list):
            score += len(hist)
        if isinstance(rec.get('task'), dict):
            score += 1
        if isinstance(rec.get('heir'), dict):
            score += 1
        return score

    acct_key = _uid(ctx)
    primary_key = None
    if isinstance(players.get(acct_key), dict) and _lineage_score(players[acct_key]) > 0:
        primary_key = acct_key
    if primary_key is None and players:
        primary_key = max(players, key=lambda k: _lineage_score(players.get(k)))
    old = players.get(primary_key) if primary_key is not None else {}
    old = old if isinstance(old, dict) else {}
    rid = str(st.get('legacyRoleId') or ID.active_role_id(ctx) or '')
    pending = old.get('nextRole')
    pending_rid = str(pending.get('roleId') or '') if isinstance(pending, dict) else ''
    if pending_rid and pending_rid == ID.active_role_id(ctx):
        rid = pending_rid
    role_data = {k: copy.deepcopy(v) for k, v in old.items() if k not in _SKIN_KEYS}
    if rid in ('', 'empty', 'legacy') and role_data:
        # No safe role owner yet: retain the legacy record until a role exists.
        return False
    # 皮肤可由账号共享；传承次数/历史只归属上面选出的 primary，绝不合并计数。
    skin = {}
    for rec in players.values():
        if isinstance(rec, dict):
            for k in _SKIN_KEYS:
                if k in rec and k not in skin:
                    skin[k] = copy.deepcopy(rec[k])
    for k in _SKIN_KEYS:
        if k in old:
            skin[k] = copy.deepcopy(old[k])
    # 保留其它别名键原样（不参与 rolePlayers、不并计数），避免旧档丢史。
    kept = {str(k): copy.deepcopy(v) for k, v in players.items()
            if str(k) != str(primary_key)}
    kept[acct_key] = skin
    st['players'] = kept
    role_players = dict(st.get('rolePlayers') or {})
    if role_data:
        role_players[rid] = role_data
    st['rolePlayers'] = role_players
    st['legacyRoleId'] = rid
    return True


def _load(ctx):
    st = ctx.load_json(STATE, {})
    if not isinstance(st, dict):
        st = {}
    if not isinstance(st.get('players'), dict):
        st['players'] = {}
    if _ensure_role_players(ctx, st):
        ctx.save_json(STATE, st)
    return st


def _uid(ctx):
    """玩家账本键 —— **统一角色账**的权威落盘键（`4c79e148a9097e0f`）。

    ★ 2026-10-21：原来从请求头 `userid`/`uuid` 取，头部缺失时落成字面量 `'default'`
      —— 实测 `inherit_skin_state.players` 就是用 `'default'` 存的，
      而规范档文件名是 `4c79e148a9097e0f`。同一个人的传承/皮肤账对不上人。
    """
    import fz_api.role_data as _rd
    return _rd.account_key(ctx)


def _role_state(ctx):
    """读玩家真实存档 —— 用于 `skills` / `inheritHistory` / `zhengqi`。

    ★★ 2026-10-21（用户："统一角色数据账，防止再次出现服务器读取不同版本数据"）：
      这里原来读 `work/role_store_dev1_raw.json` —— **第 4 份账，而且那份文件在本私服
      根本不存在**（实测 `os.path.exists` 为假）⇒ `_role_state()` 恒回 `{}`
      ⇒ 「先贤书案」的候选武学恒空、「历代传承角色属性」恒回空列表、
      「可请教武学」只能退回玩家自己学过的门派武学。

      现在统一走 `fz_api.role_data.current_role()`（与 biwu / action_festival /
      fist_liangong / misc_extra 同一份档）。旧文件若真存在则仍优先它，
      以免将来有人补上这份档反而被覆盖。
    """
    old = ctx.load_json(ROLE_STATE, None)
    if isinstance(old, dict) and old:
        return old
    import fz_api.role_data as _rd
    d = _rd.current_role(ctx)
    return d if isinstance(d, dict) else {}


def _me(ctx, st):
    uid = _uid(ctx)
    import fz_api.identity as ID
    if ID.is_migrated(ctx) and isinstance(st.get('rolePlayers'), dict):
        skin = st['players'].setdefault(uid, {})
        if not isinstance(skin, dict):
            skin = st['players'][uid] = {}
        roles = st.setdefault('rolePlayers', {})
        rid = ID.active_role_id(ctx)
        p = roles.setdefault(rid, {})
        if not isinstance(p, dict):
            p = roles[rid] = {}
        # Handlers see the usual combined view, but save skin fields to the
        # account record and all remaining fields to this role only.
        for k in _SKIN_KEYS:
            p[k] = copy.deepcopy(skin.get(k))
    else:
        p = st['players'].setdefault(uid, {})
        if not isinstance(p, dict):
            p = st['players'][uid] = {}
    if not isinstance(p.get('heir'), dict):
        p['heir'] = None
    p['inheritCount'] = int(_num(p.get('inheritCount'), 0))
    if not isinstance(p.get('uiThemes'), list):
        p['uiThemes'] = []
    if not isinstance(p.get('usedUiId'), str):
        p['usedUiId'] = 'default'
    w = p.get('wash')
    if not isinstance(w, dict):
        w = {}
    w['count'] = int(_num(w.get('count'), _wash_limit())) or _wash_limit()
    w['num'] = int(_num(w.get('num'), w['count']))
    w['lastTime'] = _num(w.get('lastTime'), 0)
    p['wash'] = w
    if not isinstance(p.get('props'), dict):
        p['props'] = {}
    for k in ('recorded', 'learned', 'studied'):
        if not isinstance(p.get(k), list):
            p[k] = []
    if not isinstance(p.get('task'), dict):
        p['task'] = None
    return p


# ---------------------------------------------------------------------------
# 换皮（皮肤）—— 清单与 `fz_boot_server.py:697` 的 get_ui_theme_list 保持同一套 id
# ---------------------------------------------------------------------------
_SKIN_NAMES = {'default': '默认界面'}

# ★★ 2026-09-28 修「苍黄翻复」bug：**皮肤"已购"必须只有一个口径**
#
# 症状（老板报）：设置 → 苍黄翻复 里 7 套皮肤都显示「使用」（列表回 `isBuy=1`），
#   但点「使用」弹「尚未拥有该皮肤」（本函数用 `p['uiThemes']` 判，而那本是**空的**）。
#
# 根因：**两个接口读两份账**
#   * `get_ui_theme_list` → 在 `fz_boot_server.py` 的浅实现里**写死 7 套 isBuy=1**
#   * `use_ui_theme`       → 在本模块，查 `inherit_skin_state.json` 的 `uiThemes`（实测 `[]`）
#   ⇒ 列表说"你有"，使用说"你没有"。老板第十一轮反复纠正的就是这个病（"三处各报各的数"）。
#
# 处理：本模块**只认服务端发的那份解锁清单**（`get_ui_theme_list` 的 `isBuy`），
#   把"已购"状态按需**落到账本**里（懒同步），而不是另立一份空账反过来否决列表。
#   哪天要改成"皮肤要真买"，把 `get_ui_theme_list` 的 isBuy 改成按账本出、并把这里
#   的懒同步关掉即可 —— **两处必须同时改，否则这个 bug 立刻复发。**
def _skin_is_unlocked(ui_id, p):
    """这件皮肤现在能不能"使用"。

    ★ 开发服档位：**全部解锁**（与 `fz_boot_server.py` 的 `get_ui_theme_list` 同口径，
      那 7 套的 `isBuy` 恒为 1）。所以这里**直接放行**，
      **不往 `uiThemes` 里写**（`uiThemes` 是"真买过"的账，不该被"全解锁"污染；
       否则账本会被当成发放清单，列表的 isBuy 会跟着乱）。

    哪天要改成"皮肤要真买"：把 `get_ui_theme_list` 的 `isBuy` 改成按这份账出，
    并把下面改成 `return ui_id in p['uiThemes']` —— **两处必须一起改。**
    """
    return True


def _skin_ids():
    """她 `skin/UISkinlistConfig.lua` 的 `Sheet1` 键（default / uijiemian1..6）。"""
    ids = [_key(k) for k in _res('ui_skin', {})]
    if not ids:
        ids = ['default'] + ['uijiemian%d' % i for i in range(1, 7)]
    return ids


def _skin_name(ui_id):
    if ui_id in _SKIN_NAMES:
        return _SKIN_NAMES[ui_id]
    m = re.match(r'^uijiemian(\d+)$', ui_id)
    if m:
        return '界面皮肤 %s' % m.group(1)
    return ui_id


def _skin_price(ui_id):
    """皮肤价钱：`UISkinlistConfig.lua` 里**没有价格字段**（只有 7 个 uiId 的开关映射），
    原版价钱在服务端 ⇒ 这里只认表里真有的 `yuanbao`（没有就是 0），不另造价目。"""
    rec = _res('ui_skin', {}).get(ui_id)
    if isinstance(rec, dict):
        return int(_num(rec.get('yuanbao'), 0))
    return 0


def _buy_ui_theme(ctx, p):
    ui_id = _key(ctx.args[0] if ctx.args else ctx.param('uiId'))
    if not ui_id:
        return ctx.fail('皮肤id为空', '★ 购买皮肤失败：没有 uiId'), False
    if ui_id not in _skin_ids():
        return ctx.fail('皮肤不存在', '★ 购买皮肤失败：%s 不在 UISkinlistConfig' % ui_id), False
    if ui_id in p['uiThemes']:
        # errcode=2 在她那边表示"已拥有"
        return ctx.fail('该皮肤已经拥有了', '★ 购买皮肤失败：已拥有 %s' % ui_id, errcode=2), False
    price = _skin_price(ui_id)
    p['uiThemes'].append(ui_id)
    ctx.log('[inherit_skin] 购买皮肤 %s（%s）扣 %d' % (ui_id, _skin_name(ui_id), price))
    # ★ 她 `ChangeHouseSkin:buyUI` 读 `data.remove` 做减法 ⇒ 这个字段必须有
    return ctx.ok({'remove': price, 'uiId': ui_id},
                  '★ 购买皮肤《%s》（-元宝 %d）' % (_skin_name(ui_id), price)), True


def _use_ui_theme(ctx, p):
    ui_id = _key(ctx.args[0] if ctx.args else ctx.param('uiId'))
    if not ui_id:
        return ctx.fail('皮肤id为空', '★ 使用皮肤失败：没有 uiId'), False
    if ui_id not in _skin_ids():
        return ctx.fail('皮肤不存在', '★ 使用皮肤失败：%s 不在 UISkinlistConfig' % ui_id), False
    if ui_id == p['usedUiId']:
        # 她 `ChangeHouseSkin:useUI` 里 errcode==2 也走成功分支（"皮肤已在使用中"）
        return ctx.fail('该皮肤已在使用中', '★ 使用皮肤：%s 已在用' % ui_id, errcode=2), False
    if ui_id != 'default' and not _skin_is_unlocked(ui_id, p):
        return ctx.fail('尚未拥有该皮肤', '★ 使用皮肤失败：未购买 %s' % ui_id), False
    p['usedUiId'] = ui_id
    return ctx.ok({'uiId': ui_id}, '★ 使用皮肤《%s》' % _skin_name(ui_id)), True


# ---------------------------------------------------------------------------
# 洗点
# ---------------------------------------------------------------------------
def _wash_payload(p):
    """★ 她读 `data.count` / `data.cooltime` / `data.num` / `data.remove`，四个都要数字。"""
    w = p['wash']
    return {
        'count': int(w['count']),
        'cooltime': WASH_COOLTIME,
        'num': int(w['num']),
        'remove': WASH_PRICE,
    }


def _get_attribute_times(ctx, p):
    return ctx.ok(_wash_payload(p),
                  '★ 洗点次数 %d/%d（冷却 %d 秒 / 单价 %d 元宝）'
                  % (p['wash']['num'], p['wash']['count'], WASH_COOLTIME, WASH_PRICE)), False


def _remove_attribute_point(ctx, p):
    w = p['wash']
    limit = _wash_limit()
    if w['count'] != limit:                 # 参数表被她改过时跟着走
        w['count'] = limit
        if w['num'] > limit:
            w['num'] = limit
    if w['num'] <= 0:
        return ctx.fail('洗点次数已用完', '★ 洗点失败：剩余次数为 0'), False
    left = time.time() - _num(w.get('lastTime'), 0)
    if w.get('lastTime') and left < WASH_COOLTIME:
        return ctx.fail('洗点冷却中，还需 %d 秒' % int(WASH_COOLTIME - left),
                        '★ 洗点失败：冷却中（剩 %d 秒）' % int(WASH_COOLTIME - left)), False
    w['num'] -= 1
    w['lastTime'] = time.time()
    ctx.log('[inherit_skin] 洗点一次，剩余 %d/%d' % (w['num'], w['count']))
    return ctx.ok(_wash_payload(p),
                  '★ 洗点成功（剩余 %d/%d 次，-元宝 %d）'
                  % (w['num'], w['count'], WASH_PRICE)), True


# ---------------------------------------------------------------------------
# 自创武学补充：道具池
# ---------------------------------------------------------------------------
def _prop_record(prop_id):
    return _res('prop_map', {}).get(_key(prop_id))


def _prop_function_type(prop_id):
    rec = _prop_record(prop_id)
    if isinstance(rec, dict):
        try:
            return int(_num(rec.get('functionType'), 0))
        except (TypeError, ValueError):
            return 0
    return 0


def _prop_matches_type(prop_id, ptype):
    """`getPropList/<propType>`：1=创作道具（卷轴）/ 2=改良道具（书卷）。

    她 `propMap` 里 `functionType`：1=创作卷轴（启发/灵感/神思/节源）、
    2=提升品质的书卷（精研/超群/跃兴）、3=重构同品质招式（复思之书）、
    4=重置词缀（弃定/重思）。后三类 `type` 都是"书卷"，在客户端是同一条
    `ZhaoImprovedPoolPresenter`（改良池）里用的 ⇒ 都算 propType 2。
    她表里将来新增的、这边认不出的 `functionType` **不静默丢掉**，两个池都列。
    """
    ft = _prop_function_type(prop_id)
    if ft == 0:
        return True                       # 认不出的，宁可多给也别让她面板空着
    return ft == 1 if ptype == 1 else ft != 1


def is_creation_prop(prop_id):
    """这个 id 是不是 `selfCreatedSkill/propMap.lua` 里的创作/改良道具。"""
    return isinstance(_prop_record(prop_id), dict)


def _save_me(ctx, st, p):
    """把 `_me(ctx, st)` 拿到的玩家档写回。

    ★ 角色作用域迁移后，皮肤类字段归**账号档**、其余归**当前角色** ——
      与 `handle()` 的落盘规则保持一致，避免道具数量写进 rolePlayers 后
      在账号档里看不到（或反之）。
    """
    try:
        import fz_api.identity as ID
        if ID.is_migrated(ctx) and isinstance(st.get('rolePlayers'), dict):
            skin = st['players'].setdefault(_uid(ctx), {})
            if not isinstance(skin, dict):
                skin = st['players'][_uid(ctx)] = {}
            for k in _SKIN_KEYS:
                skin[k] = copy.deepcopy(p.pop(k, None))
    except Exception:                          # noqa: BLE001
        pass
    ctx.save_json(STATE, st)


def add_props(ctx, items):
    """**唯一入口**：增减自创武学道具数量（`players[*].props`）。

    `items` 形如 `{'chuangzuodaoju003': 2}`；count 可正可负（负数扣，最低 0）。
    返回 `{propId: 新数量}`，未识别的 propId 不写、也不回。
    供 GM `add_prop` / 商城购买 / `test_exchange_goods` 共用。
    """
    st = _load(ctx)
    p = _me(ctx, st)
    out = {}
    changed = False
    for pid, cnt in (items or {}).items():
        pid = _key(pid)
        if not is_creation_prop(pid):
            continue
        cur = int(_num(p['props'].get(pid), 0))
        new = max(0, cur + int(_num(cnt, 0)))
        if new > 0:
            p['props'][pid] = new
        else:
            p['props'].pop(pid, None)
        out[pid] = new
        changed = True
    if changed:
        _save_me(ctx, st, p)
    return out


def _prop_list(ctx, p):
    # URL 尾段带参数：`get_propList/<propType>`（1创作道具 / 2改良道具）
    ptype = int(_num(ctx.args[0] if ctx.args else ctx.param('propType'), 1))
    out = []
    for pid, cnt in p['props'].items():
        if not isinstance(cnt, (int, float)) or cnt <= 0:
            continue
        if not isinstance(_prop_record(pid), dict):
            continue                  # 不在她 propMap 里的 id 一律不给她（她会 index nil）
        if not _prop_matches_type(pid, ptype):
            continue
        # ★ 她逐项读 `v.propId` + `v.count`，propId 拿去查 propMap
        out.append({'propId': _key(pid), 'count': int(cnt)})
    out.sort(key=lambda d: _key(d.get('propId')))
    return ctx.ok(out, '★ %s道具列表（%d 种）'
                  % ('创作' if ptype == 1 else '改良', len(out))), False


def _prop_param_id(ctx):
    """客户端上行统一叫 `prop`（`HttpManager.lua:3431/3437`），兼容其它写法。"""
    return (ctx.param('prop') or ctx.param('propId') or ctx.param('prop_id')
            or ctx.param('id'))


def _take_prop(p, pid):
    """扣 1 个道具；返回新数量（同时清掉 0 行）。"""
    have = int(_num(p['props'].get(pid), 0))
    left = have - 1
    if left > 0:
        p['props'][pid] = left
    else:
        p['props'].pop(pid, None)
    return max(0, left)


def _apply_creation_prop(ctx, p, prop_id, *, improve):
    pid = _key(prop_id)
    rec = _prop_record(pid)
    if not isinstance(rec, dict):
        return ctx.fail('道具不存在', '★ 使用道具失败：%s 不在 propMap' % pid), False
    ft = _prop_function_type(pid)
    if improve and ft == 1:
        return ctx.fail('这不是改良道具', '★ 使用道具失败：%s 是创作道具' % pid), False
    if not improve and ft != 1:
        return ctx.fail('这不是创作道具', '★ 使用道具失败：%s 是改良道具' % pid), False
    have = int(_num(p['props'].get(pid), 0))
    if have <= 0:
        return ctx.fail('你没有这个道具', '★ 使用道具失败：%s 数量为 0' % pid), False

    if not improve:
        # 「每次仅可使用一个卷轴」：同一次自创里已经有一条尚未消耗的创作卷轴。
        try:
            import fz_api.self_created_skill as SS
            cur = SS.active_prop(ctx)
        except Exception:                      # noqa: BLE001
            SS, cur = None, None
        skill_id = _key(ctx.param('skillId') or ctx.param('skill_id'))
        if isinstance(cur, dict):
            cur_sid = _key(cur.get('skillId'))
            if not skill_id or not cur_sid or _key(cur_sid) == _key(skill_id):
                return ctx.fail(
                    _key(rec.get('inconformityText')) or '你还有尚未进行自创的卷轴',
                    '★ 使用创作道具被拒：%s 已在本次创作中生效' % cur.get('propId')), False
        left = _take_prop(p, pid)
        # 效果记账本模块一份（审计），真生效在 self_created_skill 的下一招。
        p['propActive'] = {
            'propId': pid,
            'name': rec.get('name') or pid,
            'functionType': ft,
            'successRateAdd': _num(rec.get('successRateAdd'), 0),
            'costCutDown': _num(rec.get('costCutDown'), 0),
            'skillId': skill_id,
            'at': int(time.time()),
        }
        if SS is not None:
            SS.set_active_prop(ctx, pid, rec, skill_id)
        ctx.log('[inherit_skin] 使用创作道具 %s（%s），剩 %d'
                % (pid, rec.get('name'), left))
        return ctx.ok({
            'result': True,
            'propId': pid,
            'name': rec.get('name') or '',
            'count': left,
            'successRateAdd': _num(rec.get('successRateAdd'), 0),
            'costCutDown': _num(rec.get('costCutDown'), 0),
            'dsc': rec.get('dsc') or '',
            'useDsc': rec.get('useDsc') or '',
        }, '★ 使用创作道具《%s》（剩 %d）'
           % (rec.get('name') or pid, left)), True

    # ---- 改良道具：真改招式，必须把改完的整条招式回给客户端 ----
    skill_id = _key(ctx.param('skillId') or ctx.param('skill_id'))
    zhao_index = _num(ctx.param('zhaoIndex'), 0)
    lv = _num(ctx.param('lv'), 1)
    try:
        import fz_api.self_created_skill as SS
        zhao, err, errcode = SS.apply_improve_prop(
            ctx, pid, rec, skill_id, zhao_index, lv)
    except Exception as e:                     # noqa: BLE001
        return ctx.fail('改良失败：%s' % e, '★ 使用改良道具异常：%s' % e), False
    if zhao is None:
        return ctx.fail(err or '改良失败', '★ 使用改良道具失败：%s' % err,
                        errcode=errcode or 1), False
    left = _take_prop(p, pid)
    ctx.log('[inherit_skin] 使用改良道具 %s（%s），剩 %d'
            % (pid, rec.get('name'), left))
    return ctx.ok({
        'result': True,
        'propId': pid,
        'name': rec.get('name') or '',
        'count': left,
        'dsc': rec.get('dsc') or '',
        'useDsc': rec.get('useDsc') or '',
        'zhaos': zhao,
    }, '★ 使用改良道具《%s》（剩 %d，招式品质 %s）'
       % (rec.get('name') or pid, left, zhao.get('quality'))), True


def _use_create_prop(ctx, p):
    return _apply_creation_prop(ctx, p, _prop_param_id(ctx), improve=False)


def _use_improve_prop(ctx, p):
    return _apply_creation_prop(ctx, p, _prop_param_id(ctx), improve=True)


# ---------------------------------------------------------------------------
# 武学记录 / 学习（先贤书案）
# ---------------------------------------------------------------------------
def _skill_rec(sid):
    return _res('skill', {}).get(_key(sid))


def _skill_exists(sid):
    return isinstance(_skill_rec(sid), dict)


def _skill_name(sid):
    rec = _skill_rec(sid)
    if isinstance(rec, dict) and rec.get('name'):
        return str(rec['name'])
    return _key(sid)


def _is_jianghu_skill(sid):
    """江湖武学：她 `skill/skill.lua` 里没有 `familyId` 的那些（门派武学都带 familyId）。"""
    rec = _skill_rec(sid)
    if not isinstance(rec, dict):
        return False
    return not _key(rec.get('familyId'))


def _get_record_skills(ctx, p):
    """★ 她两处回调读的字段并集，`dream_skills` 那段必须给数组（见模块 docstring）。"""
    recorded = [_key(x) for x in p['recorded'] if _skill_exists(x)]
    # 可记录的：玩家真实存档里学过、且是江湖武学、且还没记到书案上的
    rs = _role_state(ctx)
    skills = rs.get('skills') if isinstance(rs.get('skills'), dict) else {}
    candidates = [s for s in (_key(k) for k in skills)
                  if _is_jianghu_skill(s) and s not in recorded]
    return ctx.ok({
        'record_skills': recorded,
        'dream_skills': [],                       # 梦境门派武学：她自己的写法令这个 ipairs 一定跑
        'record': {'currency_cost': SKILL_COST, 'currency_type': RECORD_CURRENCY},
        'learn': {'currency_cost': SKILL_COST, 'currency_type': LEARN_CURRENCY},
        # 额外给一份候选（她当前版本没读它，多给不会崩；方便以后接）
        'can_record_skills': candidates,
    }, '★ 先贤书案：已记录 %d 门 / 可记录 %d 门' % (len(recorded), len(candidates))), False


def _record_skill(ctx, p):
    sid = _key(ctx.param('skill_id') or ctx.param('skillId'))
    if not _skill_exists(sid):
        return ctx.fail('没有这门武学', '★ 记录失败：%s 不在她 skill.lua' % sid), False
    if sid in p['recorded']:
        return ctx.fail('%s 武学已记录到先贤书案中' % _skill_name(sid),
                        '★ 记录失败：%s 已记录' % sid, errcode=2), False
    p['recorded'].append(sid)
    ctx.log('[inherit_skin] 记录武学 %s（%s）' % (sid, _skill_name(sid)))
    return ctx.ok({'skill_id': sid,
                   'record': {'currency_cost': SKILL_COST,
                              'currency_type': RECORD_CURRENCY}},
                  '★ 记录武学《%s》' % _skill_name(sid)), True


def _learn_skill(ctx, p):
    sid = _key(ctx.param('skill_id') or ctx.param('skillId'))
    if not _skill_exists(sid):
        return ctx.fail('没有这门武学', '★ 学习失败：%s 不在她 skill.lua' % sid), False
    if sid not in p['recorded']:
        return ctx.fail('该武学尚未记录到先贤书案', '★ 学习失败：%s 未记录' % sid, errcode=2), False
    if sid not in p['learned']:
        p['learned'].append(sid)
    ctx.log('[inherit_skin] 从书案学会 %s（%s）' % (sid, _skill_name(sid)))
    return ctx.ok({'skill_id': sid,
                   'learn': {'currency_cost': SKILL_COST,
                             'currency_type': LEARN_CURRENCY}},
                  '★ 学会武学《%s》' % _skill_name(sid)), True


# ---------------------------------------------------------------------------
# 继承 / 转生 / 学艺
# ---------------------------------------------------------------------------
def _create_next_role_task(ctx, p):
    """`HttpManager:CreateHeir(heirName)` —— 上行 `{name}`，回调读 `data.userid`/`data.name`。"""
    name = str(ctx.param('name') or '').strip()
    if not name:
        return ctx.fail('名字不能为空', '★ 取继承人名字失败：空名字'), False
    old = p.get('heir')
    if isinstance(old, dict) and _key(old.get('name')) == name and old.get('userid'):
        # 重名：她那边 errcode==3 也照样读 data.userid + data.name 继续走流程
        return ctx.ok({'userid': _key(old.get('userid')), 'name': name},
                      '★ 名字已存在，复用继承人 %s' % old.get('userid')), False
    # ★ 2026-10-21：继承人 userid 必须是**数字** —— 客户端 `Role_Inherit.lua:156`
    #   对它做 `tonumber(userid)`，以前回 `heir_<account>_<ts>` 字符串 ⇒ nil。
    heir_uid = str(900000000 + int(time.time() * 1000) % 90000000)
    p['heir'] = {'userid': heir_uid, 'name': name, 'createdAt': int(time.time())}
    # ★ 2026-10-21：把名字**留住**。`_finish_next_role_task` 会把 `heir` 清空，
    #   而客户端的 `roleData` 里名字还是默认的「继承者」——
    #   所以交接时必须由服务端起名，否则玩家起的名字会丢。
    p['heirName'] = name
    ctx.log('[inherit_skin] 继承人取名为《%s》，userid=%s' % (name, heir_uid))
    return ctx.ok({'userid': heir_uid, 'name': name}, '★ 继承人取名《%s》' % name), True


#: 传承等级门槛（官方攻略：600/700/800/900/1000）
INHERIT_LV = (600, 700, 800, 900, 1000)


def need_lv(inherit_count) -> int:
    c = max(0, int(_num(inherit_count, 0)))
    return INHERIT_LV[min(c, len(INHERIT_LV) - 1)]


#: 官方攻略：全游戏最多传承 5 次
INHERIT_MAX = 5

#: 孩子要培养的四项属性（各 100 才能传承）
INHERIT_ATTRS = ('physique', 'noema', 'morality', 'temperament')
#: 孩子可传承的**亲密度**门槛（她 `InheritAttrLayer:checkCanInherit` 硬编码 37）
CHILD_INTIMACY_MIN = 37
#: 「传承请教」的**章节门槛**：必须先通关第 35 章
#: （她 `CommonResults.lua:1328-1343 ["传承请教"]`：
#:  `Map:getMapState("fb35") ~= MAP_STATE.COMPLETE` ⇒ 弹「你江湖阅历尚浅，还是再去历练一番吧」）
CONSULT_MAP_GATE = 'fb35'


def fb35_done(ctx=None) -> bool:
    """玩家是否已通关第 35 章（`_mapStates["fb35"].isCompleted`）。

    ★ 客户端**自己会先拦**（`CommonResults.lua:1331` 那段），服务端原来一道都不查 ——
      这里补上，是为了让"服务端也是权威"（改了客户端的请求同样过不去）。
    """
    role = _role_state(ctx) or {}
    ms = role.get('_mapStates')
    if not isinstance(ms, dict):
        return False
    st = ms.get(CONSULT_MAP_GATE)
    if not isinstance(st, dict):
        return False
    return bool(st.get('isCompleted'))


def consult_gate(ctx=None):
    """请教类接口的统一前置闸：`(ok, errmsg)`。"""
    if fb35_done(ctx):
        return True, ''
    return False, '你江湖阅历尚浅，还是再去历练一番吧。'


def can_inherit(ctx=None):
    """能不能传承 —— `(bool, 原因)`。官方口径：等级门槛 + 次数上限。

    ★ 以前这里恒回「可以」，连等级和次数都不看（实测 460 级也能传承）。
    """
    role = _role_state(ctx) or {}
    lv = int(_num(role.get('lv'), 0))
    cnt = int(_num(role.get('inheritCount'), 0))
    if cnt >= INHERIT_MAX:
        return False, '已经传承五次，无法继续传承'
    # ★★ 2026-10-21（对照官方）：**破境 / 冲脉中不能传承**。
    #   她 `Role_Inherit:canInherit`（`models/role/Role_Inherit.lua:509-523`）：
    #     `hiddenMeridianData.breakThroughState`     → 目前处于破境状态中，请取消破境状态后再进行传承
    #     `hiddenMeridianData.acupointActivateState` → 目前处于冲脉状态中，请取消冲脉状态后再进行传承
    #   服务端原来只查等级+次数 ⇒ 破境/冲脉中照样能传承。
    _hmd = role.get('hiddenMeridianData')
    if isinstance(_hmd, dict):
        if _hmd.get('breakThroughState'):
            return False, '目前处于破境状态中，请取消破境状态后再进行传承'
        if _hmd.get('acupointActivateState'):
            return False, '目前处于冲脉状态中，请取消冲脉状态后再进行传承'
    need = need_lv(cnt)
    if lv < need:
        return False, '需要达到%d级方可传承' % need
    return True, ''


def child_ready(role) -> tuple[bool, str]:
    """孩子是否可以传承 —— 官方：四项属性各 100。

    ★ 客户端从来没把 `inherit.isFinish` 置 true（全仓库只有赋值 false 的地方），
      所以只能按四项属性的实际值判定。
    """
    inh = (role or {}).get('inherit') if isinstance(role, dict) else {}
    if not isinstance(inh, dict):
        return False, '还没有领养孩子'
    missing = []
    for k in INHERIT_ATTRS:
        v = int(_num(inh.get(k), 0))
        mx = int(_num(inh.get(k + 'Max'), 100)) or 100
        if v < mx:
            missing.append(k)
    if missing:
        return False, '孩子还没培养好（%s 未满）' % '、'.join(missing)
    # ★★ 2026-10-21（对照官方）：**亲密度门槛 37**。
    #   她 `InheritAttrLayer:checkCanInherit` 硬编码 `if inherit.intimacy < 37 then`
    #   （`InheritConfirmLayer:checkCanInherit` 弹「亲近度不足，无法传承」）。
    #   服务端原来只查四项属性 ⇒ 亲密度 0 也能把孩子送走。
    _intimacy = int(_num(inh.get('intimacy'), 0))
    if _intimacy < CHILD_INTIMACY_MIN:
        return False, '亲近度不足，无法传承（%d/%d）' % (_intimacy, CHILD_INTIMACY_MIN)
    return True, ''


def _snapshot_history(ctx, p):
    """传承时把**当前（即将归隐的）角色**记进「前世」列表。

    ★ 为什么必须服务端记（2026-10-21 对照官方攻略）：
      官方规则里，传承后可以「向旧角色请教书页武学」「继承一半侠义正气」
      （攻略：通过第三十五章后找前世继承）。客户端 `Inherit:insertInheritHistory`
      里 `role:setAttr("inheritHistory", ...)` 那一行是**注释掉的**
      ⇒ 存档里 `inheritHistory` 永远是 `[]` ⇒ 我们所有读它的接口
      （`get_chuanchen_user_info` / `get_other_skills` / 请教池）全空。
      所以由服务端在这里快照一份。
    """
    try:
        import fz_api.role_data as _rd
        old = _rd.current_role(ctx) or {}
    except Exception:                              # noqa: BLE001
        old = {}
    if not isinstance(old, dict) or not old:
        return
    skills = old.get('skills') if isinstance(old.get('skills'), dict) else {}
    parent_skills = []
    for sid, rec in skills.items():
        if not isinstance(rec, dict):
            continue
        parent_skills.append({'id': _key(sid), 'exp': int(_num(rec.get('exp'), 0))})
    entry = {
        'userid': _key(old.get('userid')),
        'name': _key(old.get('name')),
        'inheritName': _key(old.get('name')),
        'lv': int(_num(old.get('lv'), 0)),
        'zhengqi': int(_num(old.get('zhengqi'), 0)),
        'xingzhen': old.get('xingzhen') if isinstance(old.get('xingzhen'), dict) else {},
        'parentSkills': parent_skills,
        'inheritCount': int(_num(p.get('inheritCount'), 0)),
        'at': int(time.time()),
    }
    hist = p.get('history')
    if not isinstance(hist, list):
        hist = []
    hist.append(entry)
    p['history'] = hist[-5:]                       # 最多 5 世
    # ★ 旧角色的完整存档没有别处留存（下一次 save_upload 会覆盖规范档），
    #   这里落一份快照，方便以后做「回访旧角色 / 论道」。
    try:
        import fz_api.role_data as _rd2
        _base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             'backups', 'heirs')
        os.makedirs(_base, exist_ok=True)
        _rd2.write_json_atomic(os.path.join(_base, '%s_%d.json' % (entry['userid'] or 'heir',
                                                                  entry['at'])),
                               old)
    except Exception:                              # noqa: BLE001
        pass
    ctx.log('[inherit_skin] 记录前世：%s（lv=%s，技能 %d 门，正气 %d）'
            % (entry['name'], entry['lv'], len(parent_skills), entry['zhengqi']))


def _history(ctx, p):
    """前世列表：优先服务端账本（`p['history']`），其次角色档的 `inheritHistory`。"""
    hist = p.get('history')
    if isinstance(hist, list) and hist:
        return hist
    rs = _role_state(ctx)
    rh = rs.get('inheritHistory')
    return rh if isinstance(rh, list) else []


def _sync_inherit_count(ctx, p):
    """把服务端账本的 `inheritCount` 与**角色档**对齐（角色档那份是权威）。

    ★★ 2026-10-21（数据一致性）：`inheritCount` 以前存在**两处**：
      · 角色档 `role['inheritCount']` —— `can_inherit` 的**等级门槛**读它；
      · 服务端账本 `p['inheritCount']` —— **5 次上限**与 `_snapshot_history` 读它。
      而 GM 面板「添加上一代传承角色(华山村)」走的是
      `Inherit:insertInheritHistory()`（`models/inherit/Inherit.lua:240-288`），
      它**只在客户端** `role:setAttr("inheritCount", +1)`（还带 `>= 5` 的自查），
      服务端那份永远不动 ⇒ 表现就是"我点了几次传承次数，服务端却当你没传承过"
      （等级门槛按 3 算、次数上限按 0 算，两边各说各话）。

      这里统一成：**以角色档为准**，服务端账本只做镜像（取两者较大，防存档读到半截）。
      返回对齐后的次数。
    """
    role = _role_state(ctx) or {}
    if role:
        n = int(_num(role.get('inheritCount'), 0))
        if n > int(_num(p.get('inheritCount'), 0)):
            p['inheritCount'] = n
    return int(_num(p.get('inheritCount'), 0))


#: 传承时“服务端有账、客户端白名单也保留”的 role state。
#: 其他角色级账不复制；练功账只复制拳脚技能相关字段。
HEIR_COPY_STATE = (
    # 客户端保留且服务端有独立账的角色数据。
    'items_state.json',
    'meridian_state.json',
    'fist_main_state.json',
    'shenbing_state.json',
    'homeland.json',
    'homeland_state.json',
    'homeland_home_state.json',
    'homeland_land_state.json',
    'homeland_life_state.json',
    'homeland_person_state.json',
)


def _prepare_heir_role(ctx, heir_userid):
    """为继承人创建**独立 role_id**，复制白名单 state，并把 active 指针切过去。

    ★ 2026-10-27：旧实现只把新档塞进 `nextRole`，active/存档位仍指向前世；
      客户端上传继承人时会把前世档覆盖掉。现在先建新 role、复制家园/神兵账，
      再让 download 下发继承人档、upload 落到新 role。
    """
    import fz_api.identity as ID
    account = ID.account_id(ctx)
    old_role = ID.active_role_id(ctx)
    slot_no = ID.active_slot(ctx)
    if old_role in ('', 'empty'):
        old_role = ''
    new_role = ID.new_role_id(account, heir_userid)
    src = ID.role_state_dir(ctx, old_role) if old_role else ''
    dst = ID.role_state_dir(ctx, new_role)
    os.makedirs(dst, exist_ok=True)
    copied = []
    for name in HEIR_COPY_STATE:
        p = os.path.join(src, name) if src else ''
        if p and os.path.isfile(p):
            try:
                shutil.copy2(p, os.path.join(dst, name))
                copied.append(name)
            except OSError:
                if name == 'fist_main_state.json':
                    raise
                pass
    # 练功账同时包含普通挂机、心神和精力，不能整文件继承。
    lp = os.path.join(src, 'fist_liangong_state.json') if src else ''
    if lp and os.path.isfile(lp):
        with open(lp, encoding='utf-8') as f:
            old_fist = json.load(f)
        if isinstance(old_fist, dict):
            # ★ 2026-12-03：连迁移版本一起复制。否则继承人首读会把
            #   `featureMigrateV` 当 0，对“charInUse 为空、charUnused 有值”
            #   的 GM/升级过滤状态误跑 v1 首次领悟恢复。
            keys = ('feelPoint', 'characterPoint', 'currPageIndex', 'talentPage',
                    'techLv', 'charInUse', 'charUnused', 'pageReset',
                    'featureMigrateV')
            new_fist = {k: copy.deepcopy(old_fist[k]) for k in keys if k in old_fist}
            ID.write_json_atomic(os.path.join(dst, 'fist_liangong_state.json'), new_fist)
            copied.append('fist_liangong_state.json')
    # 隐脉：客户端 `Role_Inherit` 保留了 hiddenMeridianData，但强制停止破境/冲脉；
    # 服务端 meridian_state 的进行中状态也要清，否则继承人一登录就是“破境中”。
    try:
        mp = os.path.join(dst, 'meridian_state.json')
        if os.path.isfile(mp):
            with open(mp, encoding='utf-8') as _mf:
                md = json.load(_mf) or {}
            md['breakThrough'] = {}
            md['acupoint'] = {}
            ID.write_json_atomic(mp, md)
    except Exception:                              # noqa: BLE001
        pass

    try:
        ID.write_json_atomic(ID.role_meta_path(ctx, new_role), {
            'roleId': new_role, 'accountId': account,
            'displayUserid': int(heir_userid or 0),
            'slot': int(slot_no or 0), 'createTime': int(time.time()),
            'source': 'inherit', 'fromRoleId': old_role,
        })
    except Exception:                              # noqa: BLE001
        pass

    # 把账号存档位指向新 role（account_archive_state 是账号级/根文件）
    try:
        st = ctx.load_json('account_archive_state.json', {}) or {}
        accs = st.get('accounts') if isinstance(st, dict) else {}
        a = accs.get(account) if isinstance(accs, dict) else None
        if not isinstance(a, dict) and isinstance(accs, dict) and len(accs) == 1:
            a = next(iter(accs.values()))
        if isinstance(a, dict):
            if not slot_no:
                slot_no = int(a.get('active') or 1)
            for s in a.get('slots') or []:
                if isinstance(s, dict) and int(s.get('index') or 0) == int(slot_no or 0):
                    s['roleId'] = new_role
                    s['file'] = new_role + '.json'
                    s['userid'] = int(heir_userid or 0)
                    # 传承接档是独立语义：不能占用 create_role 的 pendingUserid，
                    # 否则下一次建号重试会把刚复制好的继承人 role 当成“重置角色”复用。
                    s['inheritPendingRoleId'] = new_role
                    s['pendingUserid'] = 0
                    s.pop('stateResetFor', None)
                    s['createTime'] = int(time.time())
                    break
            a['userid'] = int(heir_userid or 0)
            a['active'] = int(slot_no or a.get('active') or 1)
            ctx.save_json('account_archive_state.json', st)
    except Exception as e:                         # noqa: BLE001
        try:
            ctx.log('[inherit] 更新存档位失败：%s' % e)
        except Exception:                          # noqa: BLE001
            pass

    # 切换身份和复制角色钱包必须是同一事务，避免并发上传写入新角色。
    import fz_api.wallet as _W
    with _W._wallet_lock(ctx):
        ID.set_active(ctx, role_id=new_role, slot=int(slot_no or 0),
                      userid=int(heir_userid or 0), save_file=new_role + '.json')
        # 元宝属于账号，其余角色货币继承上一世的角色桶。
        try:
            w = _W._load(ctx)
            roles = w.get('roles') if isinstance(w.get('roles'), dict) else {}
            old_b = roles.get(old_role) if old_role else {}
            new_b = roles.get(new_role) if isinstance(roles.get(new_role), dict) else {}
            if isinstance(old_b, dict) and isinstance(old_b.get('currencies'), dict):
                # ★ 2026-11-25：复制前修一次坏币值，避免 NaN/inf 带进新角色桶。
                #   元宝是账号级币种，不复制进角色桶（否则 snapshot 会把角色桶
                #   里的元宝覆盖到账号余额上）。
                new_b['currencies'] = {
                    _k: _W._repair_value(_v)[0]
                    for _k, _v in old_b['currencies'].items()
                    if _k not in _W.ACCOUNT_CURRENCIES}
            roles[new_role] = new_b
            w['roles'] = roles
            _W._save(ctx, w, 'inherit copy role wallet bucket')
        except Exception as _we:                       # noqa: BLE001
            try:
                ctx.log('[inherit] 角色钱包桶复制失败：%s' % _we)
            except Exception:                          # noqa: BLE001
                pass

    try:
        ctx.log('[inherit] 继承人 role=%s（前世 %s；复制 state=%s）'
                % (new_role, old_role or '-', copied))
    except Exception:                              # noqa: BLE001
        pass
    return new_role, copied


def _finish_next_role_task(ctx, p):
    """`HttpManager:inherit(...)` —— 回调只认 errcode：0 成功 / 6 已经传承过了 / 其它 PopText。

    ★★ 2026-10-21（GM「传承」按钮要真能用）：这里**只保留两类硬闸**，
      其余"养成进度"闸一律降级成日志 —— 因为 **GM 面板的传承走的就是同一个接口**：
        `Inherit:testInherit()`（`models/inherit/Inherit.lua:443-482`）本地
        `createInheritRole()` 造好新角色 → `HttpManagerEx:inherit(...)`
        → `POST finishNextRoleTask`。GM 按钮的语义本来就是"跳过门槛直接传承"，
        而端点、正文形状与正式传承**完全一致**（`doInherit` 也是这一套）
        ⇒ 服务端**无法**从请求里分辨"这是 GM 还是玩家"。

      **保留的硬闸**（这两条留着的理由与"养成快慢"无关）：
        · **5 次上限**：客户端 `InheritConsultLayer.lua:14` 的
          `consultNeedYueLi = {10000,15500,21000,26500,32000}` **只有 5 项**，
          第 6 次 `consultNeedYueLi[inheritCount]` 取到 nil ⇒ 请教界面
          `nil + ...` 直接崩。这是"崩不崩"，必须留。
        · **幂等**：90 秒内重复提交不重复计次（客户端 `inherit` 带 RETRY）。

      **降级成日志的**（正式传承那条路上，客户端**三层**已经在挡：
      `Role_Inherit:canInherit` :509 / `InheritAttrLayer:checkCanInherit` /
      `InheritConfirmLayer:checkCanInherit`）：
        等级门槛 600/700/… / 四属性满 / 亲密度 37 / 破境·冲脉。
      它们仍然由 `canInherit` 查询接口如实上报，所以**正常玩**看到的提示不变；
      只有 GM 按钮（客户端跳过 UI）能越过。
    """
    # ---- 先与角色档对齐次数（GM「添加上一代传承角色」只改客户端那份）----
    _sync_inherit_count(ctx, p)
    # ---- 硬闸 ①：5 次上限（崩不崩的问题，见上）----
    if int(_num(p.get('inheritCount'), 0)) >= INHERIT_MAX:
        return ctx.fail('已经传承五次，无法继续传承',
                        '★ 传承被拒：已达 %d 次上限' % INHERIT_MAX), False
    # ---- 硬闸 ②：**必须带着新角色档来** ----
    #   ★ 这条是"结构闸"，不是"进度闸"：`finishNextRoleTask` 的语义是
    #     "客户端本地已造好新角色，把它交上来存档"。没带 `roleData` 的请求
    #     （探针 / 半截包 / 乱点）**不是一次传承**，放行会让 `inheritCount`
    #     凭空 +1（实测：空正文打一下就 +1，而且下一次真传承会被
    #     `consultNeedYueLi` 的 5 项上限提前顶死）。
    #     GM 的 `Inherit:testInherit()` 永远带 `role:getTrimData()`，不受影响。
    _rd = ctx.param('roleData')
    # ★ 2026-11-25 复查：只要内层是 dict/list 就取内层（不再 `or _rd` 回退）。
    #   `{roleData:{}}` 会得到空 dict，被下面的结构闸拒绝，不能靠外层 wrapper
    #   的非空性穿透（否则会切到无存档角色/下发空壳继承人）。
    if isinstance(_rd, dict) and isinstance(_rd.get('roleData'), (dict, list)):
        _rd = _rd['roleData']                 # 客户端多包了一层 `{roleData=...}`
    _has_role = (isinstance(_rd, dict) and bool(_rd)) or \
                (isinstance(_rd, list) and bool(_rd) and isinstance(_rd[0], dict))
    if not _has_role:
        return ctx.fail('传承数据不完整', '★ 传承被拒：正文里没有 roleData'), False
    # ---- 养成进度闸：只记日志、不拦（GM 按钮要能跳过）----
    _ok, _why = can_inherit(ctx)
    if not _ok:
        ctx.log('[inherit_skin] 传承：进度闸未过（%s）—— 放行（GM/强制传承）' % _why)
    _ready, _rwhy = child_ready(_role_state(ctx))
    if not _ready:
        ctx.log('[inherit_skin] 传承：孩子未培养好（%s）—— 放行（GM/强制传承）' % _rwhy)
    # ★ 幂等：客户端 `inherit` 带 RETRY，响应丢了会重发。
    #   90 秒内重复提交视为同一次传承，只回成功、不再 +1（否则次数会凭空多 1，
    #   请教界面的 `consultNeedYueLi[inheritCount]` 会越界取到 nil）。
    _nr_old = p.get('nextRole')
    if isinstance(_nr_old, dict) and (time.time() - int(_num(_nr_old.get('at'), 0))) < 90:
        return ctx.ok({'inheritCount': int(_num(p.get('inheritCount'), 0)),
                       'userid': _uid(ctx)},
                      '★ 传承成功（重复提交，未重复计次）'), False
    role_data = ctx.param('roleData')
    # 客户端会多发一层 `{roleData:{...}}`；之前只用于校验、原样存进 nextRole，
    # 导致 save_download 把 wrapper 当角色对象（名字/userid 丢失）。这里统一拆开。
    if (isinstance(role_data, dict)
            and isinstance(role_data.get('roleData'), (dict, list))
            and role_data.get('roleData')):
        role_data = role_data['roleData']
    # ★ 2026-11-25（传承后重启「无法连接网络」）：上行继承人档先净化再入账。
    #   接档是唯一会把整份 roleData 原样回吐给客户端的路径；NaN/inf/超大数
    #   会让客户端 JSON4Lua 解码返回 nil（角色丢失），也会让钱包投影抛异常。
    try:
        import fz_api.role_data as _rd_san
        role_data, _rd_san_n = _rd_san.sanitize_numbers(role_data)
        if _rd_san_n:
            ctx.log('[inherit_skin] 继承人档净化 %d 个非有限/超上限数值' % _rd_san_n)
    except Exception as _san_err:              # noqa: BLE001
        ctx.log('[inherit_skin] 继承人档净化失败（按原值继续）：%s' % _san_err)
    data_ver = ctx.param('dataVer')
    cur_ver = ctx.param('currencyVersion')

    # ★ 2026-10-27：先快照前世，再为继承人建**独立 role_id** 并切 active。
    #   顺序不能反：_snapshot_history 读的是 old active 的角色档。
    _hu = 0
    try:
        _hu = int((p.get('heir') or {}).get('userid') or 0)
    except (TypeError, ValueError):
        _hu = 0
    if not _hu:
        try:
            import fz_api.identity as _IDH
            _hu = int(_IDH.active_userid(ctx) or 0)
        except Exception:                      # noqa: BLE001
            _hu = 0
    if not _hu:
        _hu = int(_num(_uid(ctx), 0))
    # save_download normally takes the second element (jingMaxRecord etc.) from
    # the *old* canonical save.  A backup taken before that download must carry
    # the same bytes, otherwise an imported heir silently loses those fields.
    _old_second = {}
    try:
        import fz_api.identity as _ID_OLD
        _old_path = _ID_OLD.role_save_path(ctx)
        with open(_old_path, encoding='utf-8') as _old_f:
            _old_doc = json.load(_old_f)
        if (isinstance(_old_doc, list) and len(_old_doc) > 1
                and isinstance(_old_doc[1], dict)):
            _old_second = copy.deepcopy(_old_doc[1])
            import fz_api.role_data as _rd_os
            _old_second, _ = _rd_os.sanitize_numbers(_old_second)
    except Exception as _old_err:              # noqa: BLE001
        ctx.log('[inherit_skin] 读取前世第二元素失败（使用客户端第二元素）：%s'
                % _old_err)
    _snapshot_history(ctx, p)
    try:
        _new_role, _copied = _prepare_heir_role(ctx, _hu)
    except Exception as e:                     # noqa: BLE001
        ctx.log('[inherit_skin] 继承人 role 准备失败：%s' % e)
        return ctx.fail('传承准备失败：%s' % e,
                        '★ 传承被拒：新 role 准备失败'), False

    _new_count = int(_num(p.get('inheritCount'), 0)) + 1
    _heir_name = str(p.get('heirName') or '').strip()
    _role_obj = None
    _role_second = {}
    if isinstance(role_data, list) and role_data and isinstance(role_data[0], dict):
        _role_obj = dict(role_data[0])
        if len(role_data) > 1 and isinstance(role_data[1], dict):
            _role_second = role_data[1]
    elif isinstance(role_data, dict):
        _role_obj = dict(role_data)
    if not _role_second and _old_second:
        _role_second = _old_second
    try:
        import fz_api.role_data as _rd_rs
        _role_second, _ = _rd_rs.sanitize_numbers(_role_second)
    except Exception:                          # noqa: BLE001
        pass
    if _role_obj is not None:
        if _hu:
            _role_obj['userid'] = _hu
            _role_obj['accountId'] = _hu
        if _heir_name:
            _role_obj['name'] = _heir_name
        _role_obj['inheritCount'] = _new_count
        _role_doc = [_role_obj, _role_second]
        # The client normally persists this during save_download. Persist it
        # here as well so a crash/backup between inherit and download cannot
        # leave an account slot pointing at a missing save.
        try:
            import fz_api.identity as _IDW
            # ★ 2026-11-25：先做严格 JSON 校验（拒绝 NaN/inf），再原子落盘。
            #   预落盘按显式 `_new_role` 定位，不依赖并发可变的 active 指针。
            json.dumps(_role_doc, ensure_ascii=False, allow_nan=False)
            _heir_save = _IDW.role_save_path(ctx, _new_role)
            _IDW.write_json_atomic(_heir_save, _role_doc)
            ctx.log('[inherit_skin] 继承人档已预落盘（role=%s，%d 字节）'
                    % (_new_role, os.path.getsize(_heir_save)))
        except Exception as _we:                 # noqa: BLE001
            ctx.log('[inherit_skin] 继承人档预落盘失败（download 仍会重写）：%s' % _we)
    p['nextRole'] = {
        'roleData': role_data,
        'roleSecond': _role_second,
        'dataVer': data_ver,
        'currencyVersion': cur_ver,
        'at': int(time.time()),
        'roleId': _new_role,
        'userid': _hu,
        'heirName': _heir_name,
        'copiedState': _copied,
    }
    p['inheritCount'] = _new_count
    p['heir'] = None
    ctx.log('[inherit_skin] 传承成功：第 %d 次（dataVer=%s currencyVersion=%s roleData=%s）'
            % (p['inheritCount'], data_ver, cur_ver,
               'yes' if isinstance(role_data, (dict, list)) else 'no'))
    return ctx.ok({'inheritCount': p['inheritCount'], 'userid': _uid(ctx)},
                  '★ 传承成功（第 %d 次）' % p['inheritCount']), True


def _get_chuanchen_user_info(ctx, p):
    """`getInheritHistoryRoleAttr(data)` —— `Inherit.lua:177` 上行是**字符串数组**，
    回调读 `data[1].zhengqi`(数字) 与 `data[1].xingzhen.effectsCount.<id>`(数字)。

    她问的是「历代传承角色」的属性 ⇒ 从玩家真实存档的 `inheritHistory` 取**最后一位**前辈：
      * 没有前辈（`inheritHistory` 为空）→ 回 `[]`，她 `MapIsEmpty(data)` 直接 return（合法"没数据"）；
      * 有前辈 → 回 `[{zhengqi, xingzhen:{effectsCount:{...}}}]`。
    ★ `effectsCount` 里的 effectId 必须能在她 `others/zouxuejing.lua` 的 `effect` 里查到，
      否则她 `effectData.value` 会 index nil（`Inherit.lua:208-217`）。
    """
    want = ctx.body_obj if isinstance(ctx.body_obj, list) else []
    if isinstance(ctx.body_obj, dict) and isinstance(ctx.body_obj.get('_value'), list):
        want = ctx.body_obj['_value']
    want = [_key(w) for w in want] or ['zhengqi', 'xingzhen']

    hist = _history(ctx, p)
    if not hist:
        return ctx.ok([], '★ 历代传承角色属性：还没有前辈（回空列表）'), False

    last = hist[-1] if isinstance(hist[-1], dict) else {}
    xingzhen = _res('xingzhen', {})
    effects = {}
    xz = last.get('xingzhen')
    if isinstance(xz, dict):
        ec = xz.get('effectsCount')
        if isinstance(ec, dict):
            # 存档里是 `{zhengqi: {effectId: count}}`；兼容早期扁平写法。
            inner = ec.get('zhengqi') if isinstance(ec.get('zhengqi'), dict) else ec
            for k, v in inner.items():
                if _key(k) in xingzhen:                  # 只给查得到的，防她 index nil
                    effects[_key(k)] = _num(v, 0)
        elif isinstance(ec, list):
            for item in ec:
                if isinstance(item, dict) and _key(item.get('id')) in xingzhen:
                    effects[_key(item.get('id'))] = _num(item.get('count'), 0)
    zhengqi = _num(last.get('zhengqi'), 0)

    row = {}
    for w in want:
        if w == 'zhengqi':
            row['zhengqi'] = zhengqi
        elif w == 'xingzhen':
            # ★ 2026-10-21（审计）：客户端读的是
            #   `data[1].xingzhen.effectsCount.zhengqi`，再 `pairs` 遍历
            #   ⇒ `effectsCount` 必须是 **{属性: {effectId: count}}** 的映射，
            #   直接给 `{effectId: count}` 会让 `effectsCount.zhengqi` 恒为 nil，
            #   行针加成永远不生效。
            row['xingzhen'] = {'effectsCount': {'zhengqi': effects}}
        else:
            # 她要什么就给什么，值从她的存档里原样取（取不到给 0，绝不给 nil）
            row[w] = last.get(w, 0)
    return ctx.ok([row], '★ 历代传承角色属性（%s）' % ','.join(want)), False


def _other_skill_pool(ctx, p, idx=None):
    """可请教的武学：**指定那一世**前辈遗产里真实存在的那些。

    ★ 官方攻略：书页武学「可向所有前世学习」（三转可找 0/1/2 转）。
      所以按 `inheritIndex` 取对应那一世，而不是永远取最后一世。
    """
    hist = _history(ctx, p)
    pool, seen = [], set()
    if hist:
        _i = int(_num(idx, 0) or 0)
        if 1 <= _i <= len(hist):
            last = hist[_i - 1] if isinstance(hist[_i - 1], dict) else {}
        else:
            last = hist[-1] if isinstance(hist[-1], dict) else {}
        for it in (last.get('parentSkills') or []):
            if isinstance(it, dict):
                sid = _key(it.get('id'))
                if sid and sid not in seen and _skill_exists(sid):
                    seen.add(sid)
                    pool.append({'id': sid, 'exp': _num(it.get('exp'), 0)})
    if not pool:
        # 没有遗产记录时退回"玩家自己学过、且不是门派武学"的那批（她
        # `Inherit:insertInheritHistory` 也是这么往 `parentSkills` 里塞的）
        rs = _role_state(ctx)
        skills = rs.get('skills') if isinstance(rs.get('skills'), dict) else {}
        for sid in skills:
            if _is_jianghu_skill(sid) and _key(sid) not in seen:
                seen.add(_key(sid))
                rec = skills[sid] if isinstance(skills.get(sid), dict) else {}
                pool.append({'id': _key(sid), 'exp': _num(rec.get('exp'), 0)})
    return pool


def _get_other_skills(ctx, p):
    """`getOtherSkills(inheritIndex)` —— 回调读 `data.userid`(字符串) + `data.list`(表: id→经验)。"""
    idx = int(_num(ctx.param('inheritIndex') or (ctx.args[0] if ctx.args else 1), 1)) or 1
    # ★ 同一个章节门槛：没通关第 35 章就不给"可请教武学"清单（她客户端也是先拦再开面板）
    _ok_gate, _why = consult_gate(ctx)
    if not _ok_gate:
        return ctx.fail(_why, '★ 请教清单被拒：未通关第 35 章', errcode=2), False
    hist = _history(ctx, p)
    # ★ `_uid()` 现在是**账本键**（`4c79e148…`）；这里要的是**玩家 userid**（`783783`）。
    #   两者不能混用：前者是服务端落盘键，后者是客户端认的数字身份。
    import fz_api.role_data as _rd
    parent_uid = _rd.uid(ctx)
    if isinstance(hist, list) and 1 <= idx <= len(hist):
        rec = hist[idx - 1] if isinstance(hist[idx - 1], dict) else {}
        parent_uid = _key(rec.get('userid')) or parent_uid
    lst = {}
    for it in _other_skill_pool(ctx, p, idx):
        lst[_key(it['id'])] = _num(it['exp'], 0)
    # ★ `data.list` 必须是表（她 `pairs`），`data.userid` 必须是字符串
    return ctx.ok({'userid': parent_uid, 'list': lst, 'inheritIndex': idx},
                  '★ 前辈可请教的武学 %d 门（前辈 userid=%s）' % (len(lst), parent_uid)), False


def _study_other_skill(ctx, p):
    """`studyOtherSkill(userid, skillid)` —— 上行 `{userid, skill}`；回调只认 errcode。"""
    sid = _key(ctx.param('skill') or ctx.param('skill_id') or ctx.param('skillId'))
    # ★★ 2026-10-21（对照官方）：**必须先通关第 35 章**才能向前辈请教。
    _ok_gate, _why = consult_gate(ctx)
    if not _ok_gate:
        return ctx.fail(_why, '★ 请教被拒：未通关第 35 章', errcode=2), False
    if not _skill_exists(sid):
        return ctx.fail('前辈没有这门武学', '★ 请教失败：%s 不在她 skill.lua' % sid), False
    pool = {_key(x['id']) for x in _other_skill_pool(ctx, p)}
    if pool and sid not in pool:
        return ctx.fail('前辈没有这门武学', '★ 请教失败：前辈遗产里没有 %s' % sid, errcode=2), False
    if sid not in p['studied']:
        p['studied'].append(sid)
    ctx.log('[inherit_skin] 向 %s 请教《%s》' % (ctx.param('userid'), _skill_name(sid)))
    return ctx.ok({'skill': sid, 'userid': _key(ctx.param('userid'))},
                  '★ 向前辈请教《%s》' % _skill_name(sid)), True


# ---------------------------------------------------------------------------
# 地宫古迹任务（task22）
# ---------------------------------------------------------------------------
def _task_week():
    """任务所属周（与客户端「本周任务已完成，请下周再来」文案对齐）。"""
    import fz_api.gametime as _gt
    return str(_gt.game_week())


def _roll_task_week(p):
    """跨周把 task22 回到空闲态；同一周不动。返回是否发生重置。"""
    t = p.get('task')
    if not isinstance(t, dict):
        return False
    if str(t.get('week') or '') == _task_week():
        return False
    now = int(time.time())
    t.update({
        'state': TASK_STATE_IDLE,
        'start_time': now,
        'finish_time': 0,
        'end_time': 0,
        'dcount': 0,
        'zcount': 0,
        'gujiPoint': 0,
        'rewardTime': 0,
        'week': _task_week(),
    })
    p['task'] = t
    return True


def _new_task(ctx, p):
    """她 `__getLocalRoleTaskInfo` 的默认值 + `TestLayer:3354` 里的真实字段。"""
    now = int(time.time())
    return {
        'task_id': TASK_ID,
        'state': TASK_STATE_IDLE,
        'start_time': now,
        'finish_time': 0,
        'end_time': 0,
        'dcount': 0,
        'zcount': 0,
        'gujiPoint': 0,
        'roleLv': int(_num(ctx.param('roleLv'), 0)),
        'luck': _num(ctx.param('luck'), 0),
        'kongfu': _num(ctx.param('kongfu'), 0),
        'exp': _num(ctx.param('exp'), 0),
        'rewardTime': 0,
        'week': _task_week(),
    }


def _task_payload(t):
    """★ 她 `__updateTaskInfo` 逐字段读这些（含 `extra.*`），一个都不能少。"""
    return {
        'task_id': TASK_ID,
        'state': int(_num(t.get('state'), TASK_STATE_IDLE)),
        'start_time': int(_num(t.get('start_time'), 0)),
        'finish_time': int(_num(t.get('finish_time'), 0)),
        'end_time': int(_num(t.get('end_time'), 0)),
        'dcount': int(_num(t.get('dcount'), 0)),
        'zcount': int(_num(t.get('zcount'), 0)),
        'extra': {
            'gujiPoint': _num(t.get('gujiPoint'), 0),
            'roleLv': int(_num(t.get('roleLv'), 0)),
            'luck': _num(t.get('luck'), 0),
            'kongfu': _num(t.get('kongfu'), 0),
            'exp': _num(t.get('exp'), 0),
        },
    }


def _apply_extra(t, ctx):
    """把上行 `extra` 里的角色快照写进任务（她 `acceptTask` 上行 `{roleLv,luck,kongfu,exp}`）。"""
    ex = ctx.param('extra')
    if isinstance(ex, dict):
        for k in ('roleLv', 'luck', 'kongfu', 'exp', 'gujiPoint'):
            if ex.get(k) is not None:
                t[k] = _num(ex.get(k), t.get(k))
    else:
        for k in ('roleLv', 'luck', 'kongfu', 'exp'):
            v = ctx.param(k)
            if v is not None:
                t[k] = _num(v, t.get(k))


def _accept_task(ctx, p):
    _roll_task_week(p)
    t = p.get('task') or _new_task(ctx, p)
    _apply_extra(t, ctx)
    state = int(_num(t.get('state'), TASK_STATE_IDLE))
    if state == TASK_STATE_COMPLETE:
        p['task'] = t
        return ctx.fail('任务已完成，无法接取。', '★ 接取失败：本周已完成', errcode=1), True
    if state == TASK_STATE_ACCEPT:
        p['task'] = t
        return ctx.fail('已经接取过该任务，无需重复接取。', '★ 接取失败：已接取', errcode=2), True
    t['state'] = TASK_STATE_ACCEPT
    t['start_time'] = int(time.time())
    t['finish_time'] = 0
    t['end_time'] = 0
    t['week'] = _task_week()
    p['task'] = t
    ctx.log('[inherit_skin] 接取地宫古迹任务 task22')
    return ctx.ok(_task_payload(t), '★ 接取地宫古迹任务'), True


def _finish_task(ctx, p):
    """`finishTask(task_id, extra)` —— `SelfCreatedSkillModule.lua:127` 上行 `{gujiPoint=N}`。
    她那边 errcode 语义：0 成功 / 2 未接取 / 3 已提交。"""
    _roll_task_week(p)
    t = p.get('task')
    if not isinstance(t, dict):
        return ctx.fail('任务未接取，无法完成', '★ 完成失败：没有任务记录', errcode=2), False
    state = int(_num(t.get('state'), TASK_STATE_IDLE))
    if state in (TASK_STATE_TO_SUBMIT, TASK_STATE_COMPLETE):
        return ctx.fail('任务已提交，无法完成', '★ 完成失败：已提交/待提交', errcode=3), False
    if state != TASK_STATE_ACCEPT:
        return ctx.fail('任务未接取，无法完成', '★ 完成失败：状态 %d' % state, errcode=2), False

    point = 0
    ex = ctx.param('extra')
    if isinstance(ex, dict):
        point = _num(ex.get('gujiPoint'), 0)
    if not point:
        point = _num(ctx.param('gujiPoint'), 0)
    t['gujiPoint'] = _num(t.get('gujiPoint'), 0) + point
    t['finish_time'] = int(time.time())
    t['dcount'] = int(_num(t.get('dcount'), 0)) + 1
    if _num(t['gujiPoint'], 0) >= GUJI_FINISH:
        t['state'] = TASK_STATE_TO_SUBMIT
    p['task'] = t
    ctx.log('[inherit_skin] 地宫古迹进度 %s/%d（本次 +%s）' % (t['gujiPoint'], GUJI_FINISH, point))
    return ctx.ok(_task_payload(t),
                  '★ 地宫古迹进度 %s/%s（+%s）' % (t['gujiPoint'], GUJI_FINISH, point)), True


def _reset_task(ctx, p):
    """`resetTask(task_id)` —— 进 fb220 前调；errcode 语义：0成功 / 1未接取 / 2无需重置 / 3本周已完成。"""
    _roll_task_week(p)
    t = p.get('task')
    if not isinstance(t, dict) or int(_num(t.get('state'), TASK_STATE_IDLE)) == TASK_STATE_IDLE:
        return ctx.fail('地宫古迹任务未接取，请先接取该任务。',
                        '★ 重置失败：未接取', errcode=1), False
    if int(_num(t.get('state'), TASK_STATE_IDLE)) == TASK_STATE_COMPLETE:
        return ctx.fail('地宫任务本周已完成，请下周再来。',
                        '★ 重置失败：本周已完成', errcode=3), False
    t['gujiPoint'] = 0
    t['start_time'] = int(time.time())
    t['finish_time'] = 0
    t['end_time'] = 0
    t['state'] = TASK_STATE_ACCEPT
    p['task'] = t
    ctx.log('[inherit_skin] 重置地宫古迹进度（重新进副本）')
    return ctx.ok(_task_payload(t), '★ 重置地宫古迹任务进度'), True


def _guji_reward():
    """提交奖励：**只给资源表里真实存在的东西**。

    * `server.selfCreatedItems`：她 fb220 里真实会掉的那件改良道具
      （`rlt_getitem02` → `glczwanquanchongzhi001`「复思之书」×1，id 在她 propMap 里）。
      过滤掉 propMap 里查不到的 id —— 她那边 `getPropMap(itemId).name` 会 index nil。
    * `server.currency` / `client.attrs`：原版的服务器奖励配置不在客户端里 ⇒ **回空字典**，
      她 `MapIsEmpty(...)` 判空跳过，不崩、也不凭空造数值。
    """
    items = {}
    if isinstance(_prop_record(GUJI_PROP_ID), dict):
        items[GUJI_PROP_ID] = 1
    return {
        'client': {'attrs': {}},
        'server': {'currency': {}, 'selfCreatedItems': items},
    }


def _submit_task(ctx, p):
    """`submitTask(task_id)` —— 回调读 `data.task` + `data.reward.{client.attrs,server.*}`。
    errcode 语义：0 成功 / 1 已提交 / 2 未接取 / 3 尚未完成 / 5 超过提交时间。"""
    _roll_task_week(p)
    t = p.get('task')
    if not isinstance(t, dict):
        return ctx.fail('提交失败，任务未接取。', '★ 提交失败：没有任务记录', errcode=2), False
    state = int(_num(t.get('state'), TASK_STATE_IDLE))
    if state == TASK_STATE_COMPLETE:
        return ctx.fail('任务已提交，无需重复提交。', '★ 提交失败：已提交', errcode=1), False
    if state == TASK_STATE_IDLE:
        return ctx.fail('提交失败，任务未接取。', '★ 提交失败：未接取', errcode=2), False
    if state != TASK_STATE_TO_SUBMIT:
        return ctx.fail('提交失败，任务尚未完成。',
                        '★ 提交失败：状态 %d 未完成' % state, errcode=3), False

    reward = _guji_reward()
    for pid, cnt in reward['server']['selfCreatedItems'].items():
        p['props'][_key(pid)] = int(_num(p['props'].get(_key(pid)), 0)) + int(_num(cnt, 0))
    t['state'] = TASK_STATE_COMPLETE
    t['zcount'] = int(_num(t.get('zcount'), 0)) + 1
    t['end_time'] = int(time.time())
    t['rewardTime'] = int(time.time())
    p['task'] = t
    ctx.log('[inherit_skin] 提交地宫古迹任务，发放 %s' % (reward['server']['selfCreatedItems'],))
    return ctx.ok({'task': _task_payload(t), 'reward': reward}, '★ 提交地宫古迹任务'), True


def _get_task_info(ctx, p):
    _roll_task_week(p)
    t = p.get('task')
    if not isinstance(t, dict):
        t = _new_task(ctx, p)
        p['task'] = t
        return ctx.ok(_task_payload(t), '★ 地宫古迹任务信息（首次，状态 %d）'
                      % TASK_STATE_IDLE), True
    return ctx.ok(_task_payload(t), '★ 地宫古迹任务信息（状态 %d）'
                  % int(_num(t.get('state'), TASK_STATE_IDLE))), True


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
# 处理器统一返回 `((应答, 说明), 是否需要落盘)` 的二元组，`handle` 负责写盘。
def _upload_wash_attribute_record(ctx, p):
    """`upload_wash_attribute_record` —— 洗点/洗髓丹的**记录上报**（客户端只判 errcode）。

    ★★ 2026-10-21 补：全仓库原先**没有**这个接口 ⇒ 落 `_PERMISSIVE_ACTIONS` 的宽容兜底
      （errcode=1）。客户端 `AttrPointRemove.lua:232` 与
      `RoleUseItem_XiSuiDan.lua` 都会把这次洗点的账（洗前/洗后属性、消耗点数、
      技能加成…）打上来存档；`HttpManager.lua:4183` 组包 `{record=...}`，
      回调体是空的 ⇒ 服务端只要**收下并留档**、回 errcode 0 即可。
      留档的用处：洗点历史可追溯（哪次洗了多少点、用的什么档位），
      也为将来"洗点次数/冷却"提供真实依据（现在冷却只按时间戳算）。
    """
    rec = ctx.body_obj.get('record') if isinstance(ctx.body_obj, dict) else None
    if rec is None:
        rec = ctx.param('record')
    if not isinstance(rec, dict):
        rec = {}
    hist = p.setdefault('washRecords', [])
    if not isinstance(hist, list):
        hist = p['washRecords'] = []
    hist.append({'t': int(time.time()), 'record': rec})
    p['washRecords'] = hist[-50:]              # 只留最近 50 条，别把存档撑爆
    ctx.log('[inherit_skin] 洗点记录上报：%s（累计 %d 条）'
            % (','.join(sorted(rec.keys())) or '空', len(p['washRecords'])))
    return ctx.ok({'count': len(p['washRecords'])}), True


_HANDLERS = {
    'createNextRoleTask': _create_next_role_task,
    'upload_wash_attribute_record': _upload_wash_attribute_record,
    'finishNextRoleTask': _finish_next_role_task,
    'get_chuanchen_user_info': _get_chuanchen_user_info,
    'get_other_skills': _get_other_skills,
    'study_other_skill': _study_other_skill,
    'buy_ui_theme': _buy_ui_theme,
    'use_ui_theme': _use_ui_theme,
    'get_attribute_times': _get_attribute_times,
    'remove_attribute_point': _remove_attribute_point,
    'get_propList': _prop_list,
    'use_create_prop': _use_create_prop,
    'use_improve_prop': _use_improve_prop,
    'get_record_skills': _get_record_skills,
    'learn_skill': _learn_skill,
    'record_skill': _record_skill,
    'accept_task': _accept_task,
    'finish_task': _finish_task,
    'get_task_info': _get_task_info,
    'reset_task': _reset_task,
    'submit_task': _submit_task,
}


def handle(ctx):
    ep = ctx.endpoint
    fn = _HANDLERS.get(ep)
    if fn is None:
        return None                                     # 不是我的接口
    try:
        st = _load(ctx)
        import fz_api.identity as ID
        migrated = ID.is_migrated(ctx) and isinstance(st.get('rolePlayers'), dict)
        before_role = ID.active_role_id(ctx) if migrated else None
        p = _me(ctx, st)
        # Inheritance switches the active role inside the handler. Preserve the
        # original role and move the resulting lineage state to the new role.
        previous = copy.deepcopy(p) if migrated and ep == 'finishNextRoleTask' else None
        reply, dirty = fn(ctx, p)
        if dirty:
            if migrated:
                skin = st['players'].setdefault(_uid(ctx), {})
                for k in _SKIN_KEYS:
                    skin[k] = copy.deepcopy(p.pop(k, None))
                after_role = ID.active_role_id(ctx)
                if previous is not None and after_role != before_role:
                    st['rolePlayers'][after_role] = copy.deepcopy(p)
                    for k in _SKIN_KEYS:
                        previous.pop(k, None)
                    st['rolePlayers'][before_role] = previous
            ctx.save_json(STATE, st)
        return reply
    except Exception as e:                              # noqa: BLE001
        ctx.log('[inherit_skin] %s 异常：%s\n%s' % (ep, e, traceback.format_exc()))
        # 读接口给"空但类型正确"的兜底，避免她回调里 index/拼接 nil 直接卡死 UI
        if ep == 'get_chuanchen_user_info':
            return ctx.ok([], '★ 历代传承角色属性兜底（内部异常）')
        if ep == 'get_other_skills':
            return ctx.ok({'userid': _uid(ctx), 'list': {}},
                          '★ 前辈武学兜底（内部异常）')
        if ep == 'get_propList':
            return ctx.ok([], '★ 道具列表兜底（内部异常）')
        if ep == 'get_record_skills':
            return ctx.ok({'record_skills': [], 'dream_skills': [],
                           'record': {'currency_cost': SKILL_COST,
                                      'currency_type': RECORD_CURRENCY},
                           'learn': {'currency_cost': SKILL_COST,
                                     'currency_type': LEARN_CURRENCY}},
                          '★ 先贤书案兜底（内部异常）')
        if ep in ('get_attribute_times', 'remove_attribute_point'):
            return ctx.ok({'count': _wash_limit(), 'cooltime': WASH_COOLTIME,
                           'num': 0, 'remove': WASH_PRICE},
                          '★ 洗点信息兜底（内部异常）')
        if ep == 'buy_ui_theme':
            return ctx.ok({'remove': 0, 'uiId': ''}, '★ 购买皮肤兜底（内部异常）')
        if ep == 'use_ui_theme':
            return ctx.fail('切换皮肤失败，请重试', '★ 使用皮肤失败：%s' % e, errcode=1)
        if ep in ('accept_task', 'finish_task', 'get_task_info', 'reset_task'):
            now = int(time.time())
            return ctx.ok({
                'task_id': TASK_ID, 'state': TASK_STATE_IDLE,
                'start_time': now, 'finish_time': 0, 'end_time': 0,
                'dcount': 0, 'zcount': 0,
                'extra': {'gujiPoint': 0, 'roleLv': 0, 'luck': 0, 'kongfu': 0, 'exp': 0},
            }, '★ 地宫古迹任务兜底（内部异常）')
        if ep == 'submit_task':
            now = int(time.time())
            return ctx.ok({
                'task': {'task_id': TASK_ID, 'state': TASK_STATE_IDLE,
                         'start_time': now, 'finish_time': 0, 'end_time': 0,
                         'dcount': 0, 'zcount': 0,
                         'extra': {'gujiPoint': 0, 'roleLv': 0, 'luck': 0,
                                   'kongfu': 0, 'exp': 0}},
                'reward': {'client': {'attrs': {}},
                           'server': {'currency': {}, 'selfCreatedItems': {}}},
            }, '★ 提交任务兜底（内部异常）')
        return ctx.fail('服务器内部错误：%s' % e, '★ %s 异常' % ep)
