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
"""拳脚 / 练功 / 心身 / 天赋（技巧心得）/ 挂机 —— 20 个接口的 1:1 还原。

**契约出处（逐个读过她客户端代码，不是猜的）**

===========================================================================
一、心身（心神）——`app/models/role/xinShen/XinShenSystem.lua` +
    `app/views/ui/AttrUI/JiangHuAttrUI.lua:250-315` +
    `app/presenters/LianGong/XinShenPresenter.lua` /
    `XinShenRecoveryPresenter.lua`
===========================================================================
| 接口(URL 末段)                 | 她读的 `data.字段`                 | 出处 |
|---|---|---|
| `getXinShenValue`              | `curr` `max`（**都参与 `<` 比较与 `..`**，缺一个就崩） | `JiangHuAttrUI.lua:260/:271/:272`、`TeacherLayer.lua:379-380`、`SkillXiuLianLayer.lua:884-885`、`MySelfSkillInfoPresenter.lua:448-449`、`NormalSkillInfoPresenter.lua:171-172` |
| `getXinShenLevel`              | `level`（数字）                     | `JiangHuAttrUI.lua:273` |
| `getXinShenRecoverStartTime`   | `time`（unix 秒，参与 `GetTime()-t` 取模） | `JiangHuAttrUI.lua:274` → `XinShenPresenter.lua:24` |
| `upgradeXinShenLevel`          | `curr` `max`（`setXinShen(data.curr)` / `setXinShenMax(data.max)`） | `XinShenPresenter.lua:228-229` |
| `recoverXinShenValue`          | `curr` `max`                        | `XinShenSystem.lua:106` → 调用方同 `upgradeXinShenLevel` |
`upgradeXinShenLevel` / `recoverXinShenValue` 在
`ServerActionSystem.lua:280-297` / `:333-350` 里都走 **`self:__saveAction(data.dataVer, ...)`**
⇒ 应答**必须带数字 `dataVer`**（`:44 setDataVersion` 拿不到数字直接 `error()`，协程被打断
⇒ 界面卡死、连弹窗都没有）。本模块所有回复都由 `ctx.ok()` 自动补 `dataVer`。

数值来源（她的表，不是我编的）：
  * `res/script/skill/liangongParamsConf.lua["通用参数"]`
      - `17` = 400 → **心神基础上限**（`XinShenSystem:getBaseXinShenMax`）
      - `24` = 300 → **心神恢复间隔(秒)**（`getXinShenRecoverInterval`）
      - `25` = 10  → **每次恢复值**（`getXinShenRecoverValue`）
  * `res/script/skill/maxMindUpgrade.lua["心神上限升级"]` → 每级 `{stage,maxMind,level,deplete}`
      - 心神上限 = 基础 400 + 当前 stage 的 `maxMind`
      - 升级消耗 `deplete` 点**精力**(`jing`)、并要求「任意心法等级 ≥ `level`」（客户端自己会拦）
      - `stage` 条数 = 等级上限（`XinShenResManager:getMaxLevel`）
  * `res/script/skill/mindRecoverItems.lua["心神回复道具"]` → `minditem1..4` 的 `effect`
      （清心散 50 / 谧心丸 100 / 凝心露 200 / 聚心丹 500），`recoverXinShenValue` 的
      `value` 就是她那边算好的 `effect`（DebugLayer 才直接手输数字）。

===========================================================================
二、练功体力（笃志）——`ServerActionSystem:getLianGongTiLi`(:352) +
    `TeacherLayer.lua:376` / `LianGongPresenter.lua:116-120` /
    `NormalSkillInfoPresenter.lua:168`
===========================================================================
* `get_liangong_tili` 的 URL（`app/extends/Http/HttpManager.lua:4636`）就是 `get_liangong_tili`，
  函数名是 `getLianGongTiLi`。
* 她只读 **`currTiLi` `maxTiLi`** 两个字段：
  `layer:setTiLi(tiliData.currTiLi)` / `layer:setTiLiMax(tiliData.maxTiLi)`
  （`TeacherLayer.lua:381-382`、`MySelfSkillInfoPresenter.lua:450-451`、
   `NormalSkillInfoPresenter.lua:173-174`、`SkillXiuLianLayer.lua:886-887`），
  两个都会进 `tili.."/"..tiliMax` 的字符串拼接 ⇒ **必须是数字**。
* 上限/消耗倍率也来自 `liangongParamsConf.lua["通用参数"]` 的 `29`(=0.2224，笃志换算)、
  `28`(=0.128，笃志加成)，客户端自己算「可投入上限 = costXinShen * 29」。

===========================================================================
三、天赋（技巧心得）——`app/models/FistFootSystem/FistFootSystem.lua` +
    `app/models/FistFootSystem/TalentPage/BasicTalentPage.lua` +
    `app/presenters/FistFoot/TalentPagePresenter.lua`
===========================================================================
| 接口 | 她读的字段 | 出处 |
|---|---|---|
| `get_talent_info`     | `resetCount`(数字) `currPageIndex`(数字) `list`(**数组**)；每页 `{feelPoint, branchInfo}` | `FistFootMenuPresenter.lua:139-141` → `BasicTalentPage:__init` |
| `switch_talent_page`  | 同上：`feelPoint` + `branchInfo`（**缺一个她就 `error("返回数据错误，请联系服务器")`**） | `ServerActionSystem.lua:810-826` → `FistFootSystem:changeTelentPage:1274-1282` |
| `get_characterPool_info` | `characterList`（**数组**，元素 `{id, state}`）；`CharacterInfoPresenter:setCharacterList` 会 `table.sort` 并读 `.state`/`.id` | `ComprehendCharacterPresenter.lua:214` → `CharacterInfoPresenter.lua:33-49` |
| `grasp_technique_feature` | `characterInfo[techniqueId].characterId`（**table，按技巧id取**）+ `characterPoint`(数字) | `FistFootSystem:extractCharacter:803-811` |
| `replace_technique_feature` | 无（只看 errcode） | `FistFootSystem:replaceCharacter:848-866` |
| `upgrade_technique`   | `lv`(数字，`tech:upgradeLevel(data.lv)`) `feelPoint`(数字) `cost`(数字) | `FistFootSystem:upgradeTechnique:770-777` |
* `branchInfo` 结构（`FistFootSystem.lua:19-86` 的默认表 + `:164-231` 的读法）：
  `{ [branchType] = {exp, costTechnique, techniqueList=[{id,lv,branchId}],
                      characterInUse=[{techniqueId,characterId}],
                      characterUnused=[{techniqueId,characterId}] } }`
  branchType 取自 `res/script/fistFoot/branchLevel.lua["1"]` 的 `type`：
  **10010 拳法 / 10020 掌法 / 10030 爪法 / 10040 指法 / 10050 腿法**。
* 页数上限 = `res/script/fistFoot/fistFootConst.lua["data"].skillpageUL.content` = **10**
  （`TalentPagePresenter:__init:19-21` 用它算列表格子）。
* 回溯消耗 = `res/script/fistFoot/techniqueReset.lua["1"]`
  `{recall=N, type=1(元宝), count=1500..5000}`，`recall` 就是该页已回溯次数
  （`FistFootResManager:getResetData/getMaxResetCount`）。
* 技巧等级/谙技/升级消耗 = `res/script/fistFoot/techniqueLevel.lua["1"]`
  `{skillid, skilllv, type(分支), jqdamage(谙技), skillcon(升级消耗感悟点), papool(特性池), resource}`
* 特性 = `res/script/fistFoot/character.lua["1"]` `{peculiarityid, level, ...}`；
  特性池 = `res/script/fistFoot/characterPool.lua["1"]` `{papool, weight, peculiarityid}`。
  ★ 关键：`FistFootSystem:extractCharacter:803` 拿到 `characterId` 后立刻
    `getFistFootEffect(characterId, 技巧当前等级)` → `getCharacterData(id, lv)`，
    **查不到就 assert 抛错**⇒ 必须选一个「该 `peculiarityid` 在该等级真有记录」的特性。

===========================================================================
四、挂机 ——`app/models/Task2/HangUpTaskSystem.lua`
===========================================================================
| 接口 | 她读的字段 | 出处 |
|---|---|---|
| `start_hang_up_task` | `start_time`（参与 `SetTime` 与 `currTime + TaskConst.MaxHangUpTime`）`version` | `HangUpTaskSystem.lua:316` `:339` |
| `stop_hang_up_task`  | 无（奖励由**客户端** `CalHangUpTaskRewards` 算好回传；`rewardInfos` 是她本地对象） | `HangUpTaskSystem.lua:500-581` |
| `get_hangUp_yashi_time` | `data` **本身是数组**，元素 `{start_time, end_time}`（`ipairs`） | `HangUpTaskSystem.lua:787-797` |
| `record_click_task`  | 无（只看 errcode） | `HangUpTaskSystem.lua:230-275` |
* `MaxHangUpTime = 72*3600`（`TaskConst.lua:31`）。
* 雅士加成倍率 `yaShiAwardExpAdd = 0.15`（`res/script/HangUpTask/hangUpTaskConst.lua`）。
* 挂机任务表 = `res/script/HangUpTask/hangUpTaskConfig.lua["挂机任务"]`（12 条，`taskType=1` 才是挂机）。
* 雅士是否生效：角色存档 `yaShi`（0/1）+ `yashi`(到期时间戳)，见 `Role.lua:3602-3625`。

===========================================================================
五、招式对练 / 残页 ——`app/models/ActiveSkillPractice/ActiveSkillPracticeModel.lua`
    + `app/presenters/ActiveZhaoPractice/*.lua`
===========================================================================
| 接口 | 她读的字段 | 出处 |
|---|---|---|
| `get_zhao_practiceInfo` | `practice_day_num` `practice_max_num` `curr_num` `max_num`（4 个都进 `..` 拼接 ⇒ 必须数字） | `ActiveZhaoPracticePresenter:initData:68-76`，显示在 `:102` `:106` |
| `zhao_practice`         | `practice_day_num` `curr_num`（+ 可选 `currencyVersion`） | `ActiveZhaoPracticePresenter.lua:352-354` `:423-425`；`ActiveSkillPracticeModel.lua:102-104` 读 `data.currencyVersion` |
| `gift_zhao_page`        | 无（本地把 zhaoId 塞进 `npc.extra.zhaoIdList`、`zhaoLearnNum+1`、残页 -1） | `ActiveSkillPracticeModel.lua:128-145` |
| `forget_zhao_page`      | **`yuanbao_num`**（`User:setRoleAttr("yuanbao", data.yuanbao_num)`） | `ActiveSkillPracticeModel.lua:182` |
* `practice_max_num` = 陪练当前忠诚度等级的 `maxTimes`，来自
  `res/script/others/trainServant.lua["Sheet1"]`（`{levelId, maxTimes, jingSave, baseproficiencyAdd, proficiencyAdd}`），
  忠诚度等级 = `HomelandRoleUtil:getFidelityLv(defaultZhongCheng)`（0/200/500/800/1200/1800/2700 → 1..7）。
* `curr_num`/`max_num` = **凝神丹**数量（`Role:getCHAttrName("ningshendan")`，
  `res/script/others/monetarymanagement.lua["Sheet1"].ningshendan`）。
* 遗忘消耗 = `res/script/others/homeServant.lua["Sheet1"].deleteCostYuanbao.content` = **2300 元宝**
  （`ForgetPagePresenter.lua:315` 显示的就是它）。

**状态**：`work/fist_liangong_state.json`（本模块独占，不与 `meridian_state.json` 混）。
    心神（当前/上限/等级/恢复起点）、笃志、技巧等级/特性/天赋页回溯次数、招式页与
    对练次数、挂机版本与进行中的挂机任务，全部读真值、动作真改。
    钱（凝神丹/元宝/银票）**不另造第二份** —— 与 `items_currency.py` /
    `fz_boot_server.py` 共用 `work/homeland_state.json["currency"]`。

**已知还没做 / 做不到的（诚实记录，见文件末尾 `KNOWN_GAPS`）**
"""
import json
import math
import os
import random
import sys
import time
import hashlib
import threading

def _hangup_load(ctx):
    path, userid = _role_state_path(ctx)
    state = _load(ctx)
    task = _s(ctx.param('saved_task_id'))
    start = _num(ctx.param('saved_start_time'))
    version = _num(ctx.param('version'))
    if not state.get('hangupTaskId') and not _num(state.get('hangupVersion')):
        old = ctx.load_json(STATE, {})
        if (isinstance(old, dict) and task and start > 0 and
                task == _s(old.get('hangupTaskId')) and
                _num(old.get('roleUserid')) in (0, userid) and
                start == _num(old.get('hangupStart')) and
                version == _num(old.get('hangupVersion'))):
            claim_key = hashlib.sha256(('%s|%s|%s' % (task, start, version)).encode('utf-8')).hexdigest()
            claim_path = ctx.data_file('hangup_legacy_' + claim_key + '.claim')
            owner = os.path.abspath(path)
            try:
                with open(claim_path, 'x', encoding='utf-8') as f:
                    f.write(owner)
                    f.flush()
                    os.fsync(f.fileno())
            except FileExistsError:
                with open(claim_path, encoding='utf-8') as f:
                    if f.read() != owner:
                        raise ValueError('旧挂机记录已属于其他角色')
            state.update({k: old.get(k) for k in ('hangupTaskId', 'hangupStart', 'hangupVersion')})
            _save(ctx, state)
        elif not state.get('hangupProtocolVersion') and ctx.endpoint == 'start_hang_up_task':
            state['hangupVersion'] = version
    return state

def _hangup_save(ctx, state):
    state['hangupProtocolVersion'] = 1
    _save(ctx, state)

NAME = 'fist_liangong'
TITLE = '拳脚/练功/心身/天赋/挂机'
ENDPOINTS = [
    'getXinShenLevel',
    'getXinShenRecoverStartTime',
    'getXinShenValue',
    'recoverXinShenValue',
    'upgradeXinShenLevel',
    'get_characterPool_info',
    'get_liangong_tili',
    'get_talent_info',
    'get_talent_page_count',
    'switch_talent_page',
    'grasp_technique_feature',
    'replace_technique_feature',
    'upgrade_technique',
    'forget_zhao_page',
    'get_zhao_practiceInfo',
    'gift_zhao_page',
    'zhao_practice',
    'get_hangUp_yashi_time',
    'get_hangUp_task_info',
    'test_reset_hang_task',
    'record_click_task',
    'start_hang_up_task',
    'stop_hang_up_task',
    # ★ 2026-12-06：客户端版本不一致时 `__repairVersion()` 重新上报任务，
    #   官方 `HangUpTaskController::uploadAbnormalHangUpTask()` 写回挂机表。
    'upload_abnormal_hangUp_task',
]

STATE = 'fist_liangong_state.json'

# 挂机任务最长按 72 小时结算（`TaskConst.lua:31 MaxHangUpTime = 72*3600`）
MAX_HANGUP_SECONDS = 72 * 3600
# 客户端时长与服务端记录允许的时钟抖动（秒）；超过就按比例缩放收益
HANGUP_CLAMP_SLACK = 120
# 技巧心得页：配置表 `skillpageUL=10`，客户端 UI 最多 12 个页槽。
# 默认给 10（老号不会掉页）；GM「增加心得页」最多加到 12。
TALENT_PAGE_DEFAULT = 10
TALENT_PAGE_MAX = 12
# v2（2026-12-03）：把 `charInUse/charUnused` 收敛到客户端真实的“单槽位”语义。
#   客户端 `FistFootSystem.lua:855-856` 在再次领悟时先 `p:removeUnusedEffect(1)`
#   再 `p:insertUnusedEffect(new)` —— 每个技巧的未装备列表**只保留 1 条（最新）**；
#   旧服务端一直 append，重登后客户端把最早那条当最新特性显示，替换时也先拿它，
#   表现为“特性锁不住 / 自己刷新成旧特性”。
FEATURE_MIGRATE_VERSION = 2

KNOWN_GAPS = """\
1) `get_talent_info` / `switch_talent_page` 的 `branchInfo.techniqueList` 一律给 **空表**：
   她的配表里没有「玩家初始该会哪些技巧」的初始值（`get_fist_info` 的旧实现也给空），
   所以「共有谙技」显示 0、「已领悟特性」空。要让面板有内容得有技巧产出玩法
   （修行任务 `fistFoot/tasks.lua` 的 `AwardType.Exp/1` 给分支阅历），不在本模块 20 个接口里。
2) `feelPoint`（感悟点数）的**产出**在她表里查不到（只有消耗：`techniqueLevel.skillcon`），
   按 `get_fist_info` 的旧实现从 0 起；不够时 `upgrade_technique` 回 errcode=1 弹提示，
   不假装成功。`characterPoint`（特性见解）来自 `fistFoot/tasks.lua` 里
   `awards={{4,"characterPoint",N}}` 的修行任务，本模块只做与 `get_fist_info` 一致的记账。
3) `upgrade_technique` 的前提「拳法锻境等级」由 `get_fist_tasks`/`finish_fist_task`
   （**别人的接口，不在本模块清单里**）推进，本模块不校验锻境等级（没有该数据源）。
4) `get_characterPool_info` 的 `state`（是否已解锁）一律给 1（已解锁）：
   解锁条件 `condition`（如「拳法锻境等级 130」）要锻境数据，本模块拿不到 ⇒ 不假装"未解锁"
   （给 0 只是列表里画成灰字，但会让玩家以为功能坏了）。
5) `record_click_task` 的**收益**是她客户端根据 `hangUpTaskRewardConfig.lua` 自己算的，
   服务端只记录；本模块记账不发放。
6) 挂机停止奖励同样由客户端计算后回传（`stop_hang_up_task` 的 `reward` 上行），
   服务端不重复发放、不校验（她那边 `rewardInfos` 本来就是本地对象）。
7) `get_hangUp_yashi_time`：她表里没有「一天中哪几段算雅士时段」的配置，
   只能按角色存档的雅士到期时间与挂机起点求交集（`Role.lua:3602-3625`）。
   无雅士 → 回空数组（她 `MapIsEmpty` 判断，正确行为）。
8) **精力(`jing`) 不做"第二份账"**：现值 = `roles/full.json.jing` 减去本模块记的
   `jingSpent`（`work/fist_liangong_state.json`）。她客户端本地也会 `addAttr("jing",-costJing)`，
   所以真实扣减是"客户端本地 + 本模块记账"两处同时发生，服务端只保证
   `get_zhao_practiceInfo` / `zhao_practice` 回的 `curr_num` 与 `max_num` 是真数字。
   角色存档 `roles/full.json` **只读、绝不改写**。
9) 角色属性读取带 **30 秒缓存**（`_role_cache`）：刚买雅士后最迟 30 秒才会在
   `get_hangUp_yashi_time` 里体现（客户端自己会 `updateYaShiStatus` 立刻刷新画面）。
"""

# ---------------------------------------------------------------------------
# 她的资源表
# ---------------------------------------------------------------------------
RES_ROOT = _fz_res()
RES_LIANGGONG_CONF = os.path.join(RES_ROOT, 'skill', 'liangongParamsConf.lua')
RES_MAX_MIND = os.path.join(RES_ROOT, 'skill', 'maxMindUpgrade.lua')
RES_MIND_ITEMS = os.path.join(RES_ROOT, 'skill', 'mindRecoverItems.lua')
RES_FIST_CONST = os.path.join(RES_ROOT, 'fistFoot', 'fistFootConst.lua')
RES_BRANCH_LEVEL = os.path.join(RES_ROOT, 'fistFoot', 'branchLevel.lua')
RES_TECHNIQUE_LEVEL = os.path.join(RES_ROOT, 'fistFoot', 'techniqueLevel.lua')
RES_TECHNIQUE_RESET = os.path.join(RES_ROOT, 'fistFoot', 'techniqueReset.lua')
RES_CHARACTER = os.path.join(RES_ROOT, 'fistFoot', 'character.lua')
RES_CHARACTER_POOL = os.path.join(RES_ROOT, 'fistFoot', 'characterPool.lua')
RES_TRAIN_SERVANT = os.path.join(RES_ROOT, 'others', 'trainServant.lua')
RES_HOME_SERVANT = os.path.join(RES_ROOT, 'others', 'homeServant.lua')
RES_HANGUP_TASK = os.path.join(RES_ROOT, 'HangUpTask', 'hangUpTaskConfig.lua')

# 角色存档（fz_boot_server.py 里 `--role ours` 下发的就是 roles/full.json；
# 上传的存档落在 saves/<key>.json）。只读，绝不改写她的存档。
ROLE_FULL = 'roles/full.json'

_TABLES = {}

# 心神恢复参数兜底（`liangongParamsConf` 读不到时才用；值就是表里的 17/24/25）
FALLBACK_BASE_XINSHEN_MAX = 400
FALLBACK_RECOVER_INTERVAL = 300
FALLBACK_RECOVER_VALUE = 10
# 笃志兜底（角色存档里没有 `lianGongTiLi` 时给一份能让面板真的有用的初始值）
FALLBACK_TILI = 100




def _here():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lua_table(path):
    """用 `work/fz_luatable.py` 解析她的数据表；失败返回 {}（绝不抛）。"""
    if path in _TABLES:
        return _TABLES[path]
    val = {}
    try:
        try:
            import fz_luatable
        except ImportError:
            sys.path.insert(0, _here())
            import fz_luatable
        val = fz_luatable.load_lua_table(path) or {}
        if not isinstance(val, dict):
            val = {}
    except Exception:                          # noqa: BLE001
        val = {}
    _TABLES[path] = val
    return val


def _num(v, d=0):
    try:
        if v is None or v == '' or isinstance(v, bool):
            return d
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _fnum(v, d=0.0):
    try:
        if v is None or v == '' or isinstance(v, bool):
            return d
        return float(v)
    except (TypeError, ValueError):
        return d


def _s(v):
    return '' if v is None else str(v)


def _now():
    return int(time.time())


def _uid(ctx):
    # ★ 统一角色账：权威 userid（原实现读请求头 userid/uuid，落成 '248475'/'local'）
    import fz_api.role_data as _rd
    return _rd.uid(ctx)


# ---------------------------------------------------------------------------
# 读她的表
# ---------------------------------------------------------------------------
def _lg_conf():
    """`liangongParamsConf.lua["通用参数"]` → {id(str): float}。"""
    t = _lua_table(RES_LIANGGONG_CONF)
    conf = t.get('通用参数') or {}
    out = {}
    for k, v in (conf or {}).items():
        if isinstance(v, dict):
            out[str(k)] = _fnum(v.get('content'))
    return out


def _conf(key, default):
    v = _lg_conf().get(str(key))
    return default if v is None else v


def _mind_upgrades():
    """`maxMindUpgrade.lua["心神上限升级"]` → {stage(int): row}（按 stage 排序）。"""
    t = _lua_table(RES_MAX_MIND)
    raw = t.get('心神上限升级') or {}
    out = {}
    for v in (raw or {}).values():
        if isinstance(v, dict):
            st = _num(v.get('stage'))
            if st > 0:
                out[st] = v
    return out


def _mind_item_effect(item_id):
    t = _lua_table(RES_MIND_ITEMS)
    it = (t.get('心神回复道具') or {}).get(_s(item_id))
    return _num((it or {}).get('effect')) if isinstance(it, dict) else 0


def _fist_conf(key, default=None):
    t = _lua_table(RES_FIST_CONST)
    row = (t.get('data') or {}).get(_s(key))
    if isinstance(row, dict) and 'content' in row:
        return row.get('content')
    return default


def _branch_types():
    """所有拳脚分支 type（`branchLevel.lua`）—— 10010 拳法 … 10050 腿法。"""
    t = _lua_table(RES_BRANCH_LEVEL)
    seen = []
    for v in (t.get('1') or {}).values():
        if isinstance(v, dict):
            ty = _s(v.get('type'))
            if ty and ty not in seen:
                seen.append(ty)
    if not seen:                                # 表读不到 → 用她 `FistFootSystem.lua:19-83` 的默认分支
        seen = ['10010', '10020', '10030', '10040', '10050']
    return sorted(seen)


def _technique_levels():
    """`techniqueLevel.lua["1"]` → {skillid(str): {skilllv(int): row}}（惰性建索引，缓存）。"""
    key = '__tech_idx__'
    if key in _TABLES:
        return _TABLES[key]
    t = _lua_table(RES_TECHNIQUE_LEVEL)
    idx = {}
    for v in (t.get('1') or {}).values():
        if not isinstance(v, dict):
            continue
        sid = _s(v.get('skillid'))
        lv = _num(v.get('skilllv'))
        if sid and lv:
            idx.setdefault(sid, {})[lv] = v
    _TABLES[key] = idx
    return idx


def _technique_row(skill_id, lv):
    return (_technique_levels().get(_s(skill_id)) or {}).get(_num(lv))


def _technique_max_lv(skill_id):
    grp = _technique_levels().get(_s(skill_id)) or {}
    return max(grp) if grp else 0


def _technique_resets():
    """`techniqueReset.lua["1"]` → {recall(int): {type,count}}。"""
    t = _lua_table(RES_TECHNIQUE_RESET)
    out = {}
    for v in (t.get('1') or {}).values():
        if isinstance(v, dict):
            out[_num(v.get('recall'))] = v
    return out


def _characters():
    """`character.lua["1"]` → {peculiarityid(str): {level(int): row}}。"""
    key = '__char_idx__'
    if key in _TABLES:
        return _TABLES[key]
    t = _lua_table(RES_CHARACTER)
    idx = {}
    for v in (t.get('1') or {}).values():
        if not isinstance(v, dict):
            continue
        pid = _s(v.get('peculiarityid'))
        lv = _num(v.get('level'))
        if pid and lv:
            idx.setdefault(pid, {})[lv] = v
    _TABLES[key] = idx
    return idx


def _character_pools():
    """`characterPool.lua["1"]` → {papool(str): [pool entry, ...]}。"""
    key = '__pool_idx__'
    if key in _TABLES:
        return _TABLES[key]
    t = _lua_table(RES_CHARACTER_POOL)
    idx = {}
    for v in (t.get('1') or {}).values():
        if not isinstance(v, dict):
            continue
        idx.setdefault(_s(v.get('papool')), []).append(v)
    for k in idx:
        idx[k].sort(key=lambda r: _num(r.get('id')))
    _TABLES[key] = idx
    return idx


def _train_servants():
    """`trainServant.lua["Sheet1"]` → {fidelityLv(int): row}。"""
    t = _lua_table(RES_TRAIN_SERVANT)
    out = {}
    for v in (t.get('Sheet1') or {}).values():
        if isinstance(v, dict):
            out[_num(v.get('levelId'))] = v
    return out


def _fidelity_lv(fidelity):
    """`HomelandRoleUtil:getFidelityLv`（0/200/500/800/1200/1800/2700 → 1..7）。"""
    lv = 0
    for v, l in ((0, 1), (200, 2), (500, 3), (800, 4), (1200, 5), (1800, 6), (2700, 7)):
        if _num(fidelity) >= v:
            lv = l
        else:
            break
    return lv or 1


def _hangup_tasks():
    """`hangUpTaskConfig.lua["挂机任务"]` → {taskId(str): row}。"""
    t = _lua_table(RES_HANGUP_TASK)
    raw = t.get('挂机任务') or {}
    out = {}
    for k, v in (raw or {}).items():
        if isinstance(v, dict):
            out[_s(k)] = v
    return out


# ---------------------------------------------------------------------------
# 读角色存档（只读，用来拿精力/陪练忠诚度/雅士到期这类"她自己的账"）
# ---------------------------------------------------------------------------
def _read_save(filename):
    try:
        p = os.path.join(_here(), filename)
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(d, list):
            d = d[0] if d else {}
        return d if isinstance(d, dict) else {}
    except Exception:                          # noqa: BLE001
        return {}


def _read_role_save(ctx=None):
    """读**当前角色档** —— 统一走 `fz_api.role_data`（唯一入口）。

    ★★ 2026-10-21：这里原来自己拼了一套"`roles/full.json` → 最新存档 → 账号映射"的
      退回顺序，与 `biwu` / `action_festival` 各自的顺序**都不一样** ⇒ 同一个"精力"
      在不同模块能读出 215 和 101 两个值（实测）。
      现在全部收敛到 `role_data.current_role()`（以宿主 `_canonical_save_path()` 为准）。
    """
    try:
        import fz_api.role_data as rd
        return rd.current_role(ctx)
    except Exception:                              # noqa: BLE001
        return _read_save(ROLE_FULL)


def _role_attr(ctx, *keys, **kw):
    from fz_api import identity, role_data
    role = role_data.read_role(identity.role_save_path(ctx))
    if kw.get('fresh') is not None:
        kw['fresh'][0] = True
    if not isinstance(role, dict):
        return None
    for key in keys:
        if key in role and role[key] is not None:
            return role[key]
    return None


def _jing_now(ctx, st):
    """当前精力。

    ★ 不做"第二份 jing"：现值 = 她角色存档里的 `jing` 减去**本模块本次对账周期内**
      记下的消耗 `jingSpent`。
    ★ 对账周期怎么结束：客户端每次行动后都会把存档（含它自己扣过的 jing）传上来。
      所以只要**刚**读到的那份存档和我们上次记 `jingSpent` 时那份**不是同一份**
      （`jingHash` 变了）⇒ 说明她那边已经自己扣过/补过了，我们**清零** `jingSpent`，
      改以存档现值 + 之后的记账为准。否则（同一份存档的缓存期内）继续累加。
      这样"升级心神上限消耗精力""对练消耗精力"在多次操作间都不会漂。
    """
    fresh = [False]
    v = _role_attr(ctx, 'jing', fresh=fresh)
    if v is None:
        # 角色档还没上传/刚重置：按 `Role.lua:139` 的基础精力结算，
        # 不再回退 0（否则新角色每次点“提升上限”都必然资源不足）。
        v = st.get('jingBase', 100)
    cur = _num(v)
    # ★ 2026-10-27：把角色档 mtime 纳入账本键。玩家重新用 GM 把精力设回同一个
    #   数值（例如 500）再同步时，`cur|jingMax` 没变 ⇒ 旧 `jingSpent` 不会清零，
    #   第三次升级会按「500-前两级已扣265=235」判定，差 5 点失败。
    #   上传一次 mtime 必变 ⇒ 旧扣减清零，以最新角色档为准。
    _mt = 0
    try:
        import fz_api.role_data as _rdp2
        _sp2 = _rdp2.canonical_path(ctx)
        if _sp2 and os.path.exists(_sp2):
            _mt = int(os.path.getmtime(_sp2) * 1000)
    except Exception:                          # noqa: BLE001
        _mt = 0
    h = '%d|%d|%d' % (cur, _jing_max(ctx), _mt)
    # ★ 2026-10-27：不再要求 fresh=True。前一个请求可能已经把新角色档读进缓存，
    #   下一次升级 fresh=False；但账本键（含 mtime）已经变了，仍必须清零旧扣减。
    if _s(st.get('jingHash')) != h:
        # 新观察到的一份存档：它的 jing 已经包含她之前的扣减 ⇒ 旧账清零
        if _num(st.get('jingSpent')):
            _mark(st, 'jing', '存档 jing=%d 变了（旧账 %d 清零）' % (cur, _num(st.get('jingSpent'))))
        st['jingSpent'] = 0
        st['jingHash'] = h
    return max(0, cur - _num(st.get('jingSpent', 0)))


def _spend_jing(ctx, st, n):
    """扣 `n` 点精力（记账）；不够回 False。"""
    n = abs(_num(n))
    if n <= 0:
        return True
    have = _jing_now(ctx, st)
    if have < n:
        return False
    st['jingSpent'] = _num(st.get('jingSpent')) + n
    return True


def _jing_max(ctx):
    v = _role_attr(ctx, 'jingMax')
    n = _num(v, 0)
    # `Role.lua:139` 的基础 jingMax=100；角色档读不到时不能返回 0，
    # 否则 upgradeXinShenLevel 会用满额 deplete 判定，新角色必失败。
    return n if n > 0 else 100


def _fidelity_lv_of(ctx):
    """陪练忠诚度等级 —— 存档里 `homeLandRoleData.peilian001.defaultZhongCheng`。"""
    d = _role_attr(ctx, 'homeLandRoleData')
    if isinstance(d, dict):
        pei = d.get('peilian001')
        if isinstance(pei, dict) and pei.get('defaultZhongCheng') is not None:
            return _fidelity_lv(pei.get('defaultZhongCheng'))
    return 1


# ---------------------------------------------------------------------------
# 钱袋子（与 items_currency.py / fz_boot_server.py 共用 homeland_state.json["currency"]）
# ---------------------------------------------------------------------------
def _items():
    try:
        try:
            from fz_api import items_currency
        except ImportError:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import items_currency                       # type: ignore
        return items_currency
    except Exception:                          # noqa: BLE001
        return None


def _get_currency(ctx, kind):
    # ★ 唯一账本：`fz_api.wallet`（经 `items_currency`）。**不再**回退
    #   `homeland_state.json["currency"]` —— 那条回退只在模块导入失败时生效，
    #   却会让"另一个文件里的旧数字"重新变成真值。
    m = _items()
    if m is None:
        import fz_api.wallet as _W
        return int(_W.get(ctx, _s(kind), 0))
    try:
        return _num(m.get_currency(ctx, kind))
    except Exception:                          # noqa: BLE001
        return 0


def _add_currency(ctx, kind, n):
    """真写盘；`n<0` 且不够回 None。

    ★ 2026-11-15：扣款（n<0）打 silent ref；入账保持原样（客户端可能回声）。
    """
    m = _items()
    if m is None:
        return None
    try:
        ref = ''
        if _num(n) < 0:
            import fz_api.wallet as _W
            ref = _W.silent_ref('fistll')
        return m.add_currency(ctx, kind, n, ref=ref)
    except Exception:                          # noqa: BLE001
        return None


def _item_count(ctx, item_id):
    m = _items()
    if m is None:
        return 0
    try:
        return _num(m.get_count(ctx, item_id))
    except Exception:                          # noqa: BLE001
        return 0


def _take_item(ctx, item_id, n=1):
    m = _items()
    if m is None:
        return False
    try:
        return bool(m.spend(ctx, item_id, n))
    except Exception:                          # noqa: BLE001
        return False


# ---------------------------------------------------------------------------
# 状态
# ---------------------------------------------------------------------------
def _blank():
    return {
        'version': 0,
        # ---- 精力兜底（角色档未上传时按基础值 100 结算）----
        'jingBase': 100,
        # ---- 心身 ----
        'xsLevel': 0,            # 已提升次数（0 = 基础 400 上限）
        'xsCurr': -1,            # -1 = 还没初始化（第一次读时按上限填满）
        'xsRecoverStart': 0,     # 恢复计时起点（unix 秒）
        'xsLast': 0,             # xsCurr 的最后结算时间（心跳恢复用）
        # ---- 练功笃志 ----
        'tili': -1,
        'tiliMax': -1,
        # ---- 天赋（技巧心得）----
        'feelPoint': 0,
        'characterPoint': 0,
        'currPageIndex': 1,
        'talentPage': TALENT_PAGE_DEFAULT,   # 已解锁的心得页数（GM 可加，上限 12）
        # ★ 2026-12-03：默认**必须是 0**。`_load()` 会先把 `_blank()` 合并进档，
        #   如果这里写当前版本（2），生产路径读到的 featureMigrateV 永远 >=2，
        #   v1 的“首次领悟恢复到装备位”迁移分支就永远不会执行（单测直接调
        #   `_migrate_legacy_first_equip` 会绕过 `_load`，造成假绿）。
        'featureMigrateV': 0,
        'techLv': {},            # {"技巧id": 等级}
        'charInUse': {},         # {"技巧id": [characterId,...]}（已装备特性）
        'charUnused': {},        # {"技巧id": [characterId,...]}（已抽取未装备）
        'pageReset': {},         # {"页码": 已回溯次数}
        # ---- 招式对练（陪练）----
        'npcZhao': {},           # {"npcId": [zhaoId,...]}
        'practiceDay': '',       # YYYYMMDD
        'practiceNum': {},       # {"npcId": 今日已对练次数}
        # ---- 挂机 ----
        'hangupVersion': 0,
        'hangupTaskId': '',
        'hangupStart': 0,
        'clickDaily': {},        # {"taskId": [YYYYMMDD, 次数]}（打工点击记账）
        # ---- 记账 ----
        'jingSpent': 0,          # 本对账周期内已消耗的精力（见 `_jing_now`）
        'jingHash': '',          # 上次记 `jingSpent` 时那份存档的 (jing|jingMax)
        'log': [],
    }


try:
    _ROLE_STATE_LOCK
except NameError:
    _ROLE_STATE_LOCK = threading.RLock()

def role_state_lock(ctx):
    return _ROLE_STATE_LOCK

def _role_state_path(ctx):
    from fz_api import identity, role_data
    active = identity.active(ctx)
    userid = _num(active.get('userid'))
    role = role_data.read_role(identity.role_save_path(ctx))
    saved_userid = _num(role.get('userid')) if isinstance(role, dict) else 0
    if userid > 0 and saved_userid > 0 and userid != saved_userid:
        raise ValueError('当前角色身份与存档不一致')
    userid = userid or saved_userid
    requested = _num(ctx.param('role_id'))
    if userid <= 0 or (requested and requested != userid):
        raise ValueError('无法确定当前角色身份')
    role_id = _s(active.get('roleId'))
    if active.get('source') == 'legacy-canonical':
        role_id = identity.role_id_for(identity.account_id(ctx), userid, _s(active.get('save')), 0)
    if not role_id or role_id in ('legacy', 'empty'):
        raise ValueError('无法确定当前角色存档')
    return identity.role_state_path(ctx, STATE, role_id), userid

def _read_role_state(ctx):
    from fz_api import identity
    path, userid = _role_state_path(ctx)
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            state = json.load(f)
        if not isinstance(state, dict):
            raise ValueError('练功状态损坏')
        if not identity.is_migrated(ctx) and _num(state.get('roleUserid')) != userid:
            raise ValueError('练功状态不属于当前角色')
        return state
    if identity.is_migrated(ctx):
        return {}
    old = ctx.load_json(STATE, {})
    if isinstance(old, dict) and _num(old.get('roleUserid')) == userid:
        return old
    return {}

def _gm_added_unused(st, tid):
    """最近一次特性变更是不是 GM 直接塞的“未装备特性”。

    marker=1 的档既可能是 11-16 之前“首次领悟写进 charUnused”的老档，
    也可能是 GM 刚加了一条未装备特性。GM 写入时 `_mark` 会留
    `gmAddUnusedFeature` 日志；若此后玩家又抽取/替换过，则以玩家操作为准。
    """
    tid = _s(tid)
    gm_unused = st.get('gmUnused')
    if isinstance(gm_unused, dict) and gm_unused.get(tid):
        return True
    for line in reversed([_s(x) for x in (st.get('log') or [])][-120:]):
        if 'gmAddUnusedFeature' in line and tid in line:
            return True
        # 只有**同一技巧**的玩家抽取/替换才算覆盖 GM 未装备特性；
        # 别的技巧抽一次不能把这条标记清掉。
        if (('extractCharacter' in line or 'replaceCharacter' in line)
                and tid in line):
            return False
    return False


def _migrate_legacy_first_equip(ctx, st):
    """旧版缺陷修复 + 特性槽位归一（两次迁移，`featureMigrateV` 记版本）。

    v1（2026-11-16）：首次领悟被写进 `charUnused`，客户端本地却是装备状态。
    当年服务端 `grasp_technique_feature` 一律 append 到 `charUnused`；客户端
    `isFirst=true` 走 `insertEffect`。老档里"该技巧没有任何 charInUse、却有
    charUnused"的组合就是被重置的首次领悟，这里把第一条挪进 charInUse。

    v2（2026-12-03）：客户端 `FistFootSystem.lua:855-856` 的“再次领悟”是
    **先 `removeUnusedEffect(1)` 再 `insertUnusedEffect(new)`** —— 每个技巧的
    未装备列表只有 1 个槽位，永远是“最新抽到的那条”。旧服务端只 append 不删，
    重登后客户端把最早那条当第 1 条显示；点“确认更换”时服务端又先弹最早那条，
    ⇒ 玩家看到特性自己刷新成旧特性、锁不住。这里统一收敛：
      · `charInUse` 每个技巧只保留第 1 条（客户端装备位也只有 1 个）；
      · `charUnused` 每个技巧只保留**最后 1 条**（最新抽到的）。
    """
    version = _num(st.get('featureMigrateV'))
    changed = False
    # v1：把“首次领悟被写进 charUnused”的老档第一条挪回装备位。
    #   · version < 1：真正无版本老档，直接恢复；
    #   · version == 1：11-16 之后 `_blank()` 默认值导致 marker 被写成 1，
    #     但 v1 迁移从未执行过；这类档同样需要恢复。若最近一次特性变更是
    #     GM 直接塞的未装备特性（有 `gmAddUnusedFeature` 日志），跳过，
    #     保持 docs/71 §2 的 GM 语义。
    if version < FEATURE_MIGRATE_VERSION:
        for tid, unused in list((st.get('charUnused') or {}).items()):
            if not isinstance(unused, list) or not unused:
                continue
            in_use = st.setdefault('charInUse', {}).get(tid)
            if isinstance(in_use, list) and in_use:
                continue
            if version == 1 and _gm_added_unused(st, tid):
                continue
            st['charInUse'][tid] = [unused.pop(0)]
            changed = True
    if version < FEATURE_MIGRATE_VERSION:
        st['featureMigrateV'] = FEATURE_MIGRATE_VERSION
        changed = True                       # 版本号本身也要落盘

    # 客户端只有单槽位；每次读都归一，兼容 GM/历史档写入的多条。
    for key, keep_last in (('charInUse', False), ('charUnused', True)):
        bucket = st.get(key)
        if not isinstance(bucket, dict):
            bucket = st[key] = {}
        for tid, ids in list(bucket.items()):
            if not isinstance(ids, list):
                bucket[tid] = []
                changed = True
                continue
            if len(ids) > 1:
                bucket[tid] = ids[-1:] if keep_last else ids[:1]
                changed = True

    # ★ 2026-12-03：只有真的迁移/归一改了数据才落盘。`read_role_state` 也被
    #   `fist_main._read_mirror` 用于纯读；无条件 _save 会让每个 get_fist_info
    #   都重写权威档（updated 漂移、读接口可因写盘失败而失败）。
    if ctx is not None and changed:
        if version < 1:
            _mark(st, 'migrateFirstFeatureEquip', '旧档首次领悟恢复到装备位 + 单槽归一')
        elif version < FEATURE_MIGRATE_VERSION:
            _mark(st, 'upgradeFeatureSlots', '特性槽位升级到 v2（装备 1 / 未装备 1）')
        else:
            _mark(st, 'normalizeFeatureSlots', '特性槽位归一（装备 1 / 未装备 1）')
        _save(ctx, st)
    return st


def read_role_state(ctx):
    with role_state_lock(ctx):
        return _migrate_legacy_first_equip(ctx, _load(ctx))

def add_role_character_point(ctx, delta):
    with role_state_lock(ctx):
        state = _load(ctx)
        state['characterPoint'] = max(0, _num(state.get('characterPoint')) + _num(delta))
        _save(ctx, state)
        return state['characterPoint']


def _load(ctx):
    st = _read_role_state(ctx)
    if not isinstance(st, dict):
        st = {}
    for k, v in _blank().items():
        if k not in st or st[k] is None:
            st[k] = v
    for k in ('techLv', 'charInUse', 'charUnused', 'pageReset', 'npcZhao',
              'practiceNum', 'clickDaily'):
        if not isinstance(st.get(k), dict):
            st[k] = {}
    for k in ('charInUse', 'charUnused', 'npcZhao'):
        for kk, vv in list(st[k].items()):
            if not isinstance(vv, list):
                st[k][kk] = []
    if not isinstance(st.get('log'), list):
        st['log'] = []
    # 心得页：缺省给 10（老号不掉页），钳到 1..12
    try:
        tp = int(_num(st.get('talentPage'), 0))
    except (TypeError, ValueError):
        tp = 0
    if tp <= 0:
        tp = _page_count()
    st['talentPage'] = max(1, min(TALENT_PAGE_MAX, tp))
    today = time.strftime('%Y%m%d')
    if st.get('practiceDay') != today:          # 每日对练次数刷新
        st['practiceDay'] = today
        st['practiceNum'] = {}
    return st


def _save(ctx, st):
    st['log'] = st.get('log', [])[-120:]
    st['userid'] = _uid(ctx)
    st['updated'] = _now()
    from fz_api import identity
    path, userid = _role_state_path(ctx)
    st['roleUserid'] = userid
    identity.write_json_atomic(path, st)
    return st


def _mark(st, who, msg):
    st.setdefault('log', []).append('%d %s %s' % (_now(), who, msg))


def _bump(st):
    st['version'] = _num(st.get('version')) + 1
    return st['version']


# ---------------------------------------------------------------------------
# GM 写入 helper（唯一账本 = 本模块的 fist_liangong_state.json）
#
# ★ 2026-10-26：GM 面板的「设置技巧等级 / 增加感悟点 / 增加心得页 / 选择特性」
#   以前直接写 fist_main_state.json 的同名字段，而真实系统只把 fist_main 当
#   **只读镜像**，权威账本在这里 ⇒ 玩家点了「设置成功」但游戏里毫无变化。
#   现在 GM 统一走这些 helper，写完下一次 get_fist_info / get_talent_info
#   立刻能看到（两个模块每次请求都重新读文件，没有缓存）。
# ---------------------------------------------------------------------------
def _feature_valid(cid, lv):
    """该特性在技巧当前等级是否真有记录（客户端 `getCharacterData` 会 assert）。"""
    return _num(lv) in (_characters().get(_s(cid)) or {})


def gm_add_feel_point(ctx, n):
    st = _load(ctx)
    delta = int(_num(n))
    st['feelPoint'] = max(0, _num(st.get('feelPoint')) + delta)
    _mark(st, 'gmAddFeelPoint', '%+d → %d' % (delta, st['feelPoint']))
    _save(ctx, st)
    return ({'feelPoint': st['feelPoint']},
            '★ GM 感悟点 %+d（现 %d）' % (delta, st['feelPoint']))


def gm_add_character_point(ctx, n):
    st = _load(ctx)
    delta = int(_num(n))
    st['characterPoint'] = max(0, _num(st.get('characterPoint')) + delta)
    _mark(st, 'gmAddCharacterPoint', '%+d → %d' % (delta, st['characterPoint']))
    _save(ctx, st)
    return ({'characterPoint': st['characterPoint']},
            '★ GM 特性见解 %+d（现 %d）' % (delta, st['characterPoint']))


def gm_set_tech_level(ctx, tid, lv):
    """设置技巧等级（写本模块的 `techLv`），并把该等级下不存在的特性剔除。"""
    tid = _s(tid)
    lv = int(_num(lv, 0))
    if not tid:
        return None, '技巧 id 为空'
    if _technique_row(tid, lv) is None:
        return None, '技巧 %s 等级 %d 在 techniqueLevel.lua 里不存在' % (tid, lv)
    # GM 直接读写前先跑迁移：否则 marker=0 的档会在 GM 写入“未装备特性”后
    # 被下一次 read_role_state 的 v1 自动搬进装备位（docs/71 §2 明确禁止）。
    st = _migrate_legacy_first_equip(ctx, _load(ctx))
    st.setdefault('techLv', {})[tid] = lv
    for key in ('charInUse', 'charUnused'):
        bucket = st.setdefault(key, {})
        ids = bucket.get(tid)
        if isinstance(ids, list):
            bucket[tid] = [cid for cid in ids if _feature_valid(cid, lv)]
    _mark(st, 'gmSetTechLevel', '%s → Lv%d' % (tid, lv))
    _save(ctx, st)
    # 清掉 fist_main 的「回溯清空」记录，否则 get_fist_info 仍把该技巧藏起来
    try:
        import fz_api.fist_main as _FM
        _FM.gm_clear_cleared(ctx, tid)
    except Exception:                          # noqa: BLE001
        pass
    return ({'techniqueId': tid, 'level': lv},
            '★ GM 技巧 %s 等级 → Lv%d' % (tid, lv))


def gm_fist_all(ctx):
    """一键升满拳脚系统：感悟/见解/笃志给足，全部技巧升到表内最高等级。

    ★ 2026-11-23 玩家要求「快捷功能里加一键升满拳脚系统，技巧全满」。
    权威账本在本模块（`fist_liangong_state.json`），分支阅历在 `fist_main`。
    """
    st = _migrate_legacy_first_equip(ctx, _load(ctx))
    big = 1000000
    st['feelPoint'] = big
    st['characterPoint'] = big
    st['tili'] = max(1000, _num(st.get('tiliMax'), 0))
    st['tiliMax'] = max(1000, _num(st.get('tiliMax'), 0))
    # 心得页给满（客户端 UI 最多 12 个页槽）。
    st['talentPage'] = TALENT_PAGE_MAX
    techniques = 0
    for tid, rows in _technique_levels().items():
        max_lv = max(rows) if rows else 0
        if max_lv < 1:
            continue
        st['techLv'][tid] = max_lv
        for key in ('charInUse', 'charUnused'):
            bucket = st.setdefault(key, {})
            ids = bucket.get(tid)
            if isinstance(ids, list):
                bucket[tid] = [cid for cid in ids if _feature_valid(cid, max_lv)]
        techniques += 1
    _mark(st, 'gmFistAll', '感悟/见解全满，%d 条技巧全满' % techniques)
    _save(ctx, st)
    return ({'techniques': techniques, 'feelPoint': st['feelPoint'],
             'characterPoint': st['characterPoint'],
             'talentPage': st['talentPage'], 'tiliMax': st['tiliMax']},
            '★ GM 拳脚全满：%d 条技巧、感悟/见解/笃志全满' % techniques)


def gm_add_unused_feature(ctx, tid, cid):
    """把某个特性加到「已抽取未装备」列表（写本模块的 `charUnused`）。"""
    tid = _s(tid)
    cid = _s(cid)
    if not tid or not cid:
        return None, '技巧 id / 特性 id 为空'
    st = _migrate_legacy_first_equip(ctx, _load(ctx))
    lv = _num((st.get('techLv') or {}).get(tid), 1)
    if _technique_row(tid, lv) is None:
        return None, '技巧 %s 不在 techniqueLevel.lua 里' % tid
    if not _feature_valid(cid, lv):
        return None, '特性 %s 在技巧 %s 的 Lv%d 没有记录' % (cid, tid, lv)
    bucket = st.setdefault('charUnused', {}).setdefault(tid, [])
    if cid not in bucket:
        bucket.append(cid)
    # 结构化标记：迁移时不用只靠 120 行日志的模糊匹配。
    st.setdefault('gmUnused', {})[tid] = cid
    _mark(st, 'gmAddUnusedFeature', '%s ← %s' % (tid, cid))
    _save(ctx, st)
    return ({'techniqueId': tid, 'characterId': cid},
            '★ GM 技巧 %s 解锁特性 %s（未装备）' % (tid, cid))


def gm_add_talent_page(ctx, n=1):
    st = _load(ctx)
    cur = _talent_pages(st)
    add = max(0, int(_num(n, 1)))
    new = min(TALENT_PAGE_MAX, cur + add)
    st['talentPage'] = new
    _mark(st, 'gmAddTalentPage', '%d → %d' % (cur, new))
    _save(ctx, st)
    note = '★ GM 技巧心得页 +%d → %d' % (add, new)
    if new >= TALENT_PAGE_MAX:
        note += '（已达 UI 上限 %d）' % TALENT_PAGE_MAX
    return ({'count': new, 'talentPage': new}, note)


def gm_add_tili(ctx, n):
    """GM 加笃志：已满时抬高上限，保证按钮真的“加得进去”。"""
    st = _load(ctx)
    mx = _num(st.get('tiliMax'), -1)
    if mx < 0:
        mx = 100
    cur = _num(st.get('tili'), 0)
    delta = max(0, int(_num(n)))
    if cur >= mx:
        mx = cur + delta
    st['tiliMax'] = mx
    st['tili'] = min(mx, cur + delta)
    _mark(st, 'gmAddTiLi', '%+d → %d/%d' % (delta, st['tili'], mx))
    _save(ctx, st)
    return ({'currTiLi': st['tili'], 'maxTiLi': mx},
            '★ GM 笃志 %+d → %d/%d' % (delta, st['tili'], mx))


def gm_set_hangup(ctx, task_id, start_time, version):
    """GM 改通用挂机任务：写本模块的 hangupTaskId/hangupStart（真实账本）。"""
    st = _load(ctx)
    now = int(_now())
    start = int(_num(start_time, now))
    if start <= 0 or start > now:
        start = now
    # 服务端仍按 72 小时封顶，GM 也不能把起点改到无限早
    start = max(now - MAX_HANGUP_SECONDS, start)
    tid = _s(task_id) or _s(st.get('hangupTaskId'))
    st['hangupTaskId'] = tid
    st['hangupStart'] = start
    st['hangupVersion'] = max(int(_num(version)), int(_num(st.get('hangupVersion')))) + 1
    _mark(st, 'gmSetHangup', '%s start=%d' % (tid or '?', start))
    _save(ctx, st)
    return ({'task_id': tid, 'start_time': start, 'version': st['hangupVersion']},
            '★ GM 改挂机任务 %s（起点 %d，剩 %d 秒）'
            % (tid or '?', start, max(0, start + MAX_HANGUP_SECONDS - now)))


def gm_reset_hangup(ctx):
    st = _load(ctx)
    st['hangupTaskId'] = ''
    st['hangupStart'] = 0
    st['clickDaily'] = {}
    _mark(st, 'gmResetHangup', '清空挂机记录')
    _save(ctx, st)
    return ({}, '★ GM 重置挂机记录')


# ---------------------------------------------------------------------------
# 心身
# ---------------------------------------------------------------------------
def _xs_max_of_level(lv):
    """心神上限 = 基础(400) + maxMindUpgrade[stage=lv+1].maxMind。"""
    base = int(_conf('17', FALLBACK_BASE_XINSHEN_MAX))
    ups = _mind_upgrades()
    stage = _num(lv) + 1
    row = ups.get(stage)
    if row is None and ups:                     # 超出表范围 → 用最后一级
        row = ups[max(ups)]
    return base + _num((row or {}).get('maxMind'))


def _xs_sync(ctx, st):
    """按 `liangongParamsConf` 的恢复规则把心神结算到"现在"。返回 (curr, max)。"""
    interval = int(_conf('24', FALLBACK_RECOVER_INTERVAL)) or FALLBACK_RECOVER_INTERVAL
    per = int(_conf('25', FALLBACK_RECOVER_VALUE)) or FALLBACK_RECOVER_VALUE
    mx = _xs_max_of_level(st.get('xsLevel'))
    if _num(st.get('xsCurr'), -1) < 0:
        # 第一次：给满（她面板的"当前/上限"才不是 0/0）
        st['xsCurr'] = mx
        st['xsLast'] = _now()
        st['xsRecoverStart'] = 0
        return st['xsCurr'], mx
    curr = max(0, min(_num(st.get('xsCurr')), mx))
    last = _num(st.get('xsLast')) or _now()
    now = _now()
    if curr < mx and now > last:
        ticks = (now - last) // interval
        if ticks > 0:
            curr = min(mx, curr + ticks * per)
            last += ticks * interval
            st['xsLast'] = last
    if curr >= mx:
        st['xsRecoverStart'] = 0
    elif not _num(st.get('xsRecoverStart')):
        # 不满且没有恢复起点 → 从现在开始计时（她 `(GetTime()-time) % interval`）
        st['xsRecoverStart'] = now
        st['xsLast'] = now
    st['xsCurr'] = curr
    return curr, mx


# ---------------------------------------------------------------------------
# 天赋（技巧心得）页
# ---------------------------------------------------------------------------
def _page_count():
    n = _num(_fist_conf('skillpageUL', 10), 10)
    return n if n > 0 else TALENT_PAGE_DEFAULT


def _talent_pages(st):
    """当前实际开放的页数：配置 10 页为底线，GM 可加到 12；上限 12 与 UI 槽位一致。"""
    n = int(_num((st or {}).get('talentPage'), 0))
    if n <= 0:
        n = _page_count()
    return max(_page_count(), min(TALENT_PAGE_MAX, n))


def _branch_info_of(page_index, st, ctx=None):
    """构造一页的 `branchInfo`（结构照 `FistFootSystem.lua:19-86` + `:164-231`）。

    ★ 2026-11-25（接口审计 fist-02）：`exp/costTechnique` 的真账在
      `fist_main_state`；本模块以前恒回 0，客户端切页后把本地 branchInfo
      覆盖成 0。传 ctx 时从 fist_main 读真实值。
    """
    idx = _num(page_index)
    fm_branch = {}
    if ctx is not None:
        try:
            import fz_api.fist_main as _fm
            fm_branch = _fm._all_branch_info(_fm._load(ctx)) or {}
        except Exception:                          # noqa: BLE001
            fm_branch = {}
    out = {}
    for bt in _branch_types():
        tech_list = {}
        for tid, lv in (st.get('techLv') or {}).items():
            row = _technique_row(tid, lv)
            if row is None:
                continue
            if _s(row.get('type')) != _s(bt):
                continue
            tech_list[_s(tid)] = {'id': _s(tid), 'lv': _num(lv), 'branchId': _s(bt)}
        # ★ 特性引用的技巧如果还没写进 techLv（例如刚 grasp、从未升级），
        #   也要补进本分支 techniqueList（按 Lv1 行判类型），否则客户端
        #   `BasicTalentPage.lua:45-52` 查不到技巧会 nil 崩，特性也显示不出来。
        for _key in ('charInUse', 'charUnused'):
            for _tid in (st.get(_key) or {}):
                _tid = _s(_tid)
                if not _tid or _tid in tech_list:
                    continue
                _lv = _num((st.get('techLv') or {}).get(_tid), 1)
                _row = _technique_row(_tid, _lv) or _technique_row(_tid, 1)
                if _row is not None and _s(_row.get('type')) == _s(bt):
                    tech_list[_tid] = {'id': _tid, 'lv': _lv, 'branchId': _s(bt)}
        in_use = []
        unused = []
        if idx == _num(st.get('currPageIndex'), 1):
            # ★ 只放本分支技巧的特性。以前把全部 charInUse/charUnused 复制进
            #   每个 branchInfo，客户端 `BasicTalentPage.lua:45-52` 按分支查技巧
            #   查不到就 `tech:getLevel()` nil 崩；也会让同一特性在 5 个分支重复。
            branch_tids = set(tech_list)
            for tid, ids in (st.get('charInUse') or {}).items():
                if _s(tid) not in branch_tids:
                    continue
                for cid in (ids or []):
                    in_use.append({'techniqueId': _s(tid), 'characterId': _s(cid)})
            for tid, ids in (st.get('charUnused') or {}).items():
                if _s(tid) not in branch_tids:
                    continue
                for cid in (ids or []):
                    unused.append({'techniqueId': _s(tid), 'characterId': _s(cid)})
        _src = fm_branch.get(_s(bt)) if isinstance(fm_branch.get(_s(bt)), dict) else {}
        out[_s(bt)] = {
            'exp': _num(_src.get('exp')),
            'costTechnique': _num(_src.get('costTechnique')),
            'techniqueList': tech_list,
            'characterInUse': in_use,
            'characterUnused': unused,
        }
    return out


def _page_data(page_index, st, ctx=None):
    return {
        'feelPoint': _num(st.get('feelPoint')),
        'branchInfo': _branch_info_of(page_index, st, ctx),
    }


def _reset_count(st):
    """下一次回溯的**全局序号**（1 起）。

    ★ 2026-11-25（接口审计 fist-01）：客户端把 `resetCount` 直接当
      `techniqueReset.recall` 下标（1..11）查价；以前回“有过回溯的页数”，
      新号=0 → `getResetData(0)` 命中 nil 触发 assert。改成 1+已回溯总次数，
      与 `fist_main.reset_fist_technique` 的计价序号统一。
    """
    return 1 + sum(int(_num(v)) for v in (st.get('pageReset') or {}).values()
                   if _num(v) > 0)


def _reset_cost(recall):
    """第 `recall+1` 次回溯的消耗（`techniqueReset.lua`）。"""
    rows = _technique_resets()
    if not rows:
        return None, 0
    nxt = _num(recall) + 1
    row = rows.get(nxt) or rows[max(rows)]
    return row, _num((row or {}).get('count'))


# ---------------------------------------------------------------------------
# 特性
# ---------------------------------------------------------------------------
def _pick_character(papool, level):
    """按 `weight` 从特性池里挑一个「在该等级真有记录」的特性，返回 peculiarityid(str)。"""
    pool = _character_pools().get(_s(papool)) or []
    chars = _characters()
    cand = [e for e in pool if _num(level) in (chars.get(_s(e.get('peculiarityid'))) or {})]
    if not cand:
        return ''
    total = sum(max(0, _num(e.get('weight'))) for e in cand)
    if total <= 0:
        return _s(random.choice(cand).get('peculiarityid'))
    r = random.uniform(0, total)
    acc = 0.0
    for e in cand:
        acc += max(0, _num(e.get('weight')))
        if r <= acc:
            return _s(e.get('peculiarityid'))
    return _s(cand[-1].get('peculiarityid'))


def _technique_of_id(ctx):
    return _s(ctx.param('techniqueId') or ctx.param('techniqueid') or '')


# ---------------------------------------------------------------------------
# 招式对练
# ---------------------------------------------------------------------------
def _zhao_list_of(st, npc_id):
    v = (st.get('npcZhao') or {}).get(_s(npc_id))
    return list(v) if isinstance(v, list) else []


def _practice_max(ctx):
    """今日对练次数上限 = 陪练忠诚度等级的 `trainServant.maxTimes`。"""
    lv = _fidelity_lv_of(ctx)
    row = _train_servants().get(lv) or _train_servants().get(1) or {}
    n = _num((row or {}).get('maxTimes'))
    return n if n > 0 else 2                      # 表读不到时她 Lv1 就是 2


def _npc_id(ctx):
    return _s(ctx.param('npcId') or ctx.param('npcid') or '')


# ---------------------------------------------------------------------------
# 残页物品（`gift_zhao_page` / `forget_zhao_page` 用）
#
# 契约：`ActiveSkillPracticeModel.lua:122-145` 上行只给 `npcId`/`mid`/`zhaoId`，
# 成功回调里 `self.__role:addZhaoShuXiang(itemId, -1)`（`:141`）说明 **itemId 就是 zhaoId**。
# 她 `res/script/store/shoplist.lua` 里的残页道具形如
#   id="500001", itemId="xiaoyaoyiguncanye", name="一棍逍遥残页"
# 而 `Role_Item:getZhaoShuXiangItems()`（`:95`）挑的是 `itemId` 里含 "canye" 的道具
#   （`CommonResults.lua:3385` 用的键就是 "biluohuangquancanye"）。
# ⇒ 这里按 ①zhaoId 原样 ②shoplist 里 itemId==zhaoId 的商品键 ③zhaoId 去重后与
#   残页 itemId 互查 的顺序找一件真残页；一件都找不到时**不假装成功**（errcode=1）。
# ---------------------------------------------------------------------------
RES_SHOPLIST = os.path.join(RES_ROOT, 'store', 'shoplist.lua')


def _shoplist():
    t = _lua_table(RES_SHOPLIST)
    return t.get('Sheet1') or {}


def _shop_index():
    """{itemId(str小写): [商品键, ...]} —— 只建一次，避免每次扫 764 条商品。"""
    key = '__shop_idx__'
    if key in _TABLES:
        return _TABLES[key]
    idx = {}
    for gid, v in (_shoplist() or {}).items():
        if not isinstance(v, dict):
            continue
        iid = _s(v.get('itemId')).lower()
        if iid:
            idx.setdefault(iid, []).append(_s(gid))
    _TABLES[key] = idx
    return idx


def _page_item_ids(zhao_id):
    """返回候选残页物品键（按优先级）。"""
    z = _s(zhao_id).lower()
    if not z:
        return []
    out = [z]
    if not z.endswith('canye'):
        out.append(z + 'canye')
    idx = _shop_index()
    for cand in (z, z + 'canye' if not z.endswith('canye') else ''):
        if not cand:
            continue
        for gid in (idx.get(cand) or []):
            out.append(gid)
            out.append(cand)
    seen = []
    for x in out:
        if x and x not in seen:
            seen.append(x)
    return seen


def _page_item_count(ctx, zhao_id):
    """最优先一件候选残页的持有数（持有最多的那件）。"""
    best = 0
    for iid in _page_item_ids(zhao_id):
        n = _item_count(ctx, iid)
        if n > best:
            best = n
    return best


def _take_page_item(ctx, zhao_id):
    """真扣一张残页，返回扣到的物品键；扣不到返回 ''。"""
    for iid in _page_item_ids(zhao_id):
        if _item_count(ctx, iid) >= 1 and _take_item(ctx, iid, 1):
            return iid
    return ''


# ---------------------------------------------------------------------------
# 挂机
# ---------------------------------------------------------------------------
def _yashi_expired(ctx):
    v = _role_attr(ctx, 'yashi', 'yaShiExpiredTime')
    return _num(v)


def _yashi_active(ctx):
    v = _role_attr(ctx, 'yaShi')
    if v is None:
        return _yashi_expired(ctx) > _now()
    return _num(v) == 1


MAX_HANGUP_TIME = 72 * 3600                       # `TaskConst.lua:31`


# ===========================================================================
# 接口实现
# ===========================================================================
def _ep_get_xinshen_value(ctx, st):
    curr, mx = _xs_sync(ctx, st)
    _save(ctx, st)
    return ctx.ok({'curr': curr, 'max': mx},
                  '★ 心神 %d/%d（上限=基础400+maxMindUpgrade[stage=%d]）'
                  % (curr, mx, _num(st.get('xsLevel')) + 1))


def _ep_get_xinshen_level(ctx, st):
    # `XinShenSystem.lua:69` → `JiangHuAttrUI.lua:273 layer:setXinShenMaxLevel(levelData.level)`
    # ★ 这个 level 是**表里的 stage 号**，`script/skill/maxMindUpgrade.lua` 只有 stage≥1（没有 0）。
    #   回 0 的话 `XinShenPresenter:setXinShenMaxUi`(:128 `getXinShenMaxUpgradeDataByLevel(level)`)
    #   拿到 nil，:161 `currXinShenData.maxMind` 直接抛错（被 xpcall 吞）⇒ 面板卡死 +
    #   客户端一直重试 getXinShenLevel ⇒ 界面上就是「网络错误，请重试」。
    #   我们内部 xsLevel = 已升级次数 ⇒ 对外 level = xsLevel + 1。
    ups = _mind_upgrades()
    lv = _num(st.get('xsLevel')) + 1
    if ups:
        lv = max(1, min(lv, len(ups)))
    return ctx.ok({'level': lv},
                  '★ 心神上限等级 = %d（表里共 %d 级）'
                  % (lv, max(1, len(ups))))


def _ep_get_xinshen_recover_time(ctx, st):
    _xs_sync(ctx, st)
    _save(ctx, st)
    # `JiangHuAttrUI.lua:274 setRecoverTime(recoverData.time)`；满了给 0（她满值分支自己给 0）
    t = _num(st.get('xsRecoverStart'))
    return ctx.ok({'time': t},
                  '★ 心神恢复计时起点 = %d' % t)


def _ep_recover_xinshen(ctx, st):
    value = _num(ctx.param('value'))
    curr, mx = _xs_sync(ctx, st)
    new = max(0, min(mx, curr + max(0, value)))
    st['xsCurr'] = new
    st['xsLast'] = _now()
    if new < mx and not _num(st.get('xsRecoverStart')):
        st['xsRecoverStart'] = _now()
    if new >= mx:
        st['xsRecoverStart'] = 0
    _mark(st, 'recoverXinShenValue', '+%d → %d/%d' % (value, new, mx))
    _save(ctx, st)
    # `ServerActionSystem.lua:342 __saveAction(data.dataVer, ...)` ⇒ dataVer 由 ctx.ok 补
    return ctx.ok({'curr': new, 'max': mx}, '★ 恢复心神 +%d → %d/%d' % (value, new, mx))


def _ep_upgrade_xinshen_level(ctx, st):
    ups = _mind_upgrades()
    lv = _num(st.get('xsLevel'))
    stage = lv + 2                       # ★ 要**升到**的 stage（内部 xsLevel=已升级次数）
    nxt = ups.get(stage)                 #   升到 stage 的消耗/加成都在这一行
    if nxt is None:
        return ctx.fail('心神上限已达最高等级',
                        '★ 提升心神上限：已满级（当前 stage=%d / 共 %d）' % (lv + 1, len(ups)))
    deplete = _num(nxt.get('deplete'))
    # ★ 2026-10-23（#12）：`maxMindUpgrade` 从 stage 2 起就要 130/135/240… 精力，
    #   而 `jingMax` 基础只有 100（`Role.lua:139`，靠月卡/奇遇/行针才涨）。
    #   ⇒ 精力上限低于升级消耗时，这个系统**永远升不动**。
    #   修法：单次消耗不超过当前精力上限（`min(deplete, jingMax)`），客户端同口径。
    need = deplete
    jmax = _jing_max(ctx)
    if jmax > 0 and need > jmax:
        need = jmax
    if need > 0 and not _spend_jing(ctx, st, need):
        _have = _jing_now(ctx, st)
        return ctx.fail('心神上限升级资源不足：需要 %d，当前 %d' % (need, _have),
                        '★ 提升心神上限需要 %d 精力，当前 %d' % (need, _have))
    st['xsLevel'] = lv + 1
    mx = _xs_max_of_level(st['xsLevel'])
    curr = max(0, min(_num(st.get('xsCurr')), mx))
    if curr < mx and not _num(st.get('xsRecoverStart')):
        st['xsRecoverStart'] = _now()
        st['xsLast'] = _now()
    st['xsCurr'] = curr
    _mark(st, 'upgradeXinShenLevel', 'stage %d → 上限 %d（消耗 %d 精力%s）'
          % (stage, mx, need, '，已按精力上限封顶' if need < deplete else ''))
    _save(ctx, st)
    # `XinShenPresenter.lua:228-229` setXinShen(data.curr) / setXinShenMax(data.max)
    return ctx.ok({'curr': curr, 'max': mx, 'cost': need},
                  '★ 提升心神上限 → stage %d（上限 %d，耗 %d 精力）' % (stage, mx, need))


def _ep_get_liangong_tili(ctx, st):
    if _num(st.get('tiliMax'), -1) < 0:
        # 第一次：上限取存档里的 `lianGongTiLi`（有就用她的真值），否则给一份可用初值
        mx = _num(_role_attr(ctx, 'lianGongTiLi'), FALLBACK_TILI)
        st['tiliMax'] = mx if mx > 0 else FALLBACK_TILI
        st['tili'] = st['tiliMax']
    mx = _num(st.get('tiliMax'))
    curr = max(0, min(_num(st.get('tili')), mx))
    st['tili'] = curr
    _save(ctx, st)
    # `TeacherLayer.lua:381-382` 读 currTiLi / maxTiLi，两个都会进字符串拼接
    return ctx.ok({'currTiLi': curr, 'maxTiLi': mx},
                  '★ 笃志 %d/%d（练功/修炼加速用）' % (curr, mx))


def _ep_get_talent_info(ctx, st):
    pages = _talent_pages(st)
    lst = [_page_data(i + 1, st, ctx) for i in range(pages)]
    _save(ctx, st)
    # `FistFootMenuPresenter.lua:139-141` 读 resetCount / currPageIndex / list
    return ctx.ok({'resetCount': _reset_count(st),
                   'currPageIndex': _num(st.get('currPageIndex'), 1),
                   'list': lst},
                  '★ 技法心得 %d 页（当前第 %d 页，已回溯 %d 页）'
                  % (pages, _num(st.get('currPageIndex'), 1), _reset_count(st)))


def _ep_get_talent_page_count(ctx, st):
    """`get_talent_page_count` —— 客户端 `FistFootSystem.lua:926-940` 读 `data.count`。

    ★ 2026-10-26：以前服务端没有这个接口，客户端拿不到 count 就按 1 页兜底，
    商城 800003「技巧心得页」的判定也永远过不了。现在回真实已解锁页数。
    """
    n = _talent_pages(st)
    return ctx.ok({'count': n}, '★ 技巧心得页数 %d' % n)


def _ep_switch_talent_page(ctx, st):
    page = _num(ctx.param('pageIndex') or ctx.param('pageNum'))
    pages = _talent_pages(st)
    if page <= 0 or page > pages:
        return ctx.fail('页码错误', '★ 切换技法心得：pageIndex=%s 越界（1..%d）' % (page, pages))
    st['currPageIndex'] = page
    _mark(st, 'switchTalentPage', '当前页 → %d' % page)
    _save(ctx, st)
    data = _page_data(page, st, ctx)
    # ★ `FistFootSystem.lua:1274` 缺 branchInfo 或 feelPoint 会直接 error ⇒ 两个都必须给
    return ctx.ok(data, '★ 切换技法心得 → 第 %d 页（feelPoint=%d）'
                  % (page, _num(st.get('feelPoint'))))


def _ep_get_character_pool_info(ctx, st):
    pool_id = _s(ctx.param('papool') or (ctx.args[0] if ctx.args else ''))
    pool = _character_pools().get(pool_id) or []
    if not pool:
        # 特性池 id 不在表里（或探针没带 papool）→ 回空数组（她 `ipairs` 空表安全），并说明
        if not pool_id:
            return ctx.ok({'characterList': []},
                          '★ 特性池：本请求没带 papool（上行 `{papool=dataVer...}`，'
                          '`HttpManager.lua:4973`）⇒ 空列表')
        return ctx.ok({'characterList': []},
                      '★ 特性池 %s：`characterPool.lua` 里没有这个 papool' % pool_id)
    chars = _characters()
    lst = []
    for e in pool:
        cid = _s(e.get('peculiarityid'))
        if not cid or cid not in chars:
            continue
        # `CharacterInfoPresenter.lua:33-49` 读 .id / .state（state==0 画灰字）
        lst.append({'id': cid, 'state': 1})
    if not lst:
        return ctx.ok({'characterList': []},
                      '★ 特性池 %s：池里的特性在 `character.lua` 里都没有定义' % pool_id)
    return ctx.ok({'characterList': lst},
                  '★ 特性池 %s → %d 个特性（characterPool+character 真表）'
                  % (pool_id, len(lst)))


def _ep_upgrade_technique(ctx, st):
    tid = _technique_of_id(ctx)
    if not tid:
        return ctx.fail('技巧参数错误', '★ upgrade_technique：上行没有 techniqueId')
    lv = _num((st.get('techLv') or {}).get(tid), 1)     # 她 `PlayerFistFootTechnique:create(id, 1)` 从 1 起
    nxt = _technique_row(tid, lv + 1)
    if nxt is None and _technique_row(tid, lv) is None:
        return ctx.fail('技巧不存在', '★ upgrade_technique：技巧 %s 不在 techniqueLevel.lua' % tid)
    if nxt is None:
        return ctx.fail('技巧已达最高等级', '★ upgrade_technique：技巧 %s 已满级 %d' % (tid, lv))
    cost = _num(nxt.get('skillcon'))
    feel = _num(st.get('feelPoint'))
    if cost > 0 and feel < cost:
        return ctx.fail('感悟点数不足',
                        '★ upgrade_technique：技巧 %s 升到 %d 级需 %d 感悟点，当前 %d'
                        % (tid, lv + 1, cost, feel))
    st.setdefault('techLv', {})[tid] = lv + 1
    st['feelPoint'] = max(0, feel - cost)
    _mark(st, 'upgradeTechnique', '%s %d→%d（-%d 感悟点）' % (tid, lv, lv + 1, cost))
    _save(ctx, st)
    # ★ 2026-12-03：技巧被“回溯”后 `fist_main.cleared` 会把它永久隐藏；
    #   玩家重新修炼（upgrade_technique）只写 techLv，不会清 cleared ⇒
    #   get_fist_info 里技巧和特性永远不回来。升级即视为重新拥有，清掉隐藏记录。
    try:
        import fz_api.fist_main as _FM
        _FM.gm_clear_cleared(ctx, tid)
    except Exception:                          # noqa: BLE001
        pass
    # `FistFootSystem.lua:770-777` 读 data.lv / data.feelPoint / data.cost
    return ctx.ok({'lv': lv + 1, 'feelPoint': _num(st.get('feelPoint')), 'cost': cost},
                  '★ 提升技巧 %s → Lv%d（耗 %d 感悟点，余 %d）'
                  % (tid, lv + 1, cost, _num(st.get('feelPoint'))))


def _ep_grasp_technique_feature(ctx, st):
    tid = _technique_of_id(ctx)
    if not tid:
        return ctx.fail('技巧参数错误', '★ grasp_technique_feature：上行没有 techniqueId')
    lv = _num((st.get('techLv') or {}).get(tid), 1)
    row = _technique_row(tid, lv)
    if row is None:
        return ctx.fail('技巧不存在',
                        '★ grasp_technique_feature：技巧 %s 等级 %d 不在 techniqueLevel.lua' % (tid, lv))
    pool_id = _s(row.get('papool'))
    if not pool_id or pool_id == '0':
        return ctx.fail('该技巧没有可领悟的特性',
                        '★ grasp_technique_feature：技巧 %s 的 papool=0（不可领悟特性）' % tid)
    cid = _pick_character(pool_id, lv)
    if not cid:
        return ctx.fail('特性池配置缺失',
                        '★ grasp_technique_feature：特性池 %s 在 %d 级没有可用特性' % (pool_id, lv))
    # ★ 2026-10-23：领悟特性要扣「特性见解」——消耗 = `techniqueLevel.lua` 的 `resource`，
    #   客户端 `TechniquePresenter.lua:200 basicTechnique:getResource()` 显示的就是它。
    #   以前服务端不扣 ⇒ 免费无限抽。
    cost = _num(row.get('resource'))
    point = _num(st.get('characterPoint'))
    if cost > 0 and point < cost:
        return ctx.fail('特性见解不足',
                        '★ grasp_technique_feature：技巧 %s 领悟需 %d 见解，当前 %d'
                        % (tid, cost, point))
    if cost > 0:
        st['characterPoint'] = max(0, point - cost)
    # ★ 2026-11-16：客户端 `FistFootSystem:extractCharacter(type, techniqueId, isFirst)`
    #   在 isFirst=true（该技巧还没有装备特性）时执行的是 `p:insertEffect(...)` ——
    #   **直接装备**；只有 isFirst=false 才进 `unUseEffects`。
    #   旧服务端一律写 `charUnused` ⇒ 客户端本地已装备，重登后服务端把同一条
    #   特性回成"未装备" ⇒ 玩家看到技巧特性自动重置/消失。
    in_use = st.setdefault('charInUse', {}).get(tid)
    if not isinstance(in_use, list):
        in_use = []
    if not in_use:
        st['charInUse'][tid] = [cid]
        mode = '已装备'
    else:
        # ★ 2026-12-03：与客户端 `extractCharacter(isFirst=false)` 完全对齐：
        #   `p:removeUnusedEffect(1)`（丢掉旧的未装备）→ `insertUnusedEffect(new)`。
        #   客户端每个技巧只有 1 个未装备槽；服务端再 append 会积累旧特性，
        #   重登后 UI 把最早那条当最新特性显示，替换也先拿旧的 ⇒ “锁不住”。
        st['charUnused'][tid] = [cid]
        mode = '已抽取未装备（替换旧槽）'
    _mark(st, 'extractCharacter', '技巧 %s 领悟特性 %s（池 %s，-%d 见解，%s）'
          % (tid, cid, pool_id, cost, mode))
    _save(ctx, st)
    # ★ `FistFootSystem.lua:803`：`data.characterInfo[tostring(techniqueId)].characterId`
    #   拿不到就 `attempt to index a nil value`；而且这个 characterId 必须能让
    #   `getCharacterData(id, 技巧等级)` 查到（否则 assert 抛错）—— `_pick_character` 已保证。
    return ctx.ok({'characterInfo': {tid: {'characterId': cid}},
                   'characterPoint': _num(st.get('characterPoint'))},
                  '★ 领悟特性：技巧 %s → 特性 %s（池 %s 按 weight 抽）' % (tid, cid, pool_id))


def _ep_replace_technique_feature(ctx, st):
    tid = _technique_of_id(ctx)
    if not tid:
        return ctx.fail('技巧参数错误', '★ replace_technique_feature：上行没有 techniqueId')
    unused = list((st.get('charUnused') or {}).get(tid) or [])
    if not unused:
        return ctx.fail('没有可替换的特性',
                        '★ replace_technique_feature：技巧 %s 没有已抽取未装备的特性' % tid)
    new_cid = unused.pop(0)
    in_use = list((st.get('charInUse') or {}).get(tid) or [])
    old = in_use[0] if in_use else ''
    # `FistFootSystem.lua:855-856`：`removeEffect(1)` 然后把未装备的第 1 个 `insertEffect`
    #   ⇒ 装备位永远只有 1 个；被换下来的**直接丢弃**（她本地也把它从 unUseEffects 里 pop 掉了，
    #     不会再塞回未装备列表，所以服务端跟着丢弃，否则会出现两边列表不一致）。
    st.setdefault('charInUse', {})[tid] = [new_cid]
    st.setdefault('charUnused', {})[tid] = unused
    _mark(st, 'replaceCharacter', '技巧 %s 特性 %s → %s' % (tid, old or '空', new_cid))
    _save(ctx, st)
    # `FistFootSystem.lua:848-866` 只看 ok，不读 data 字段
    return ctx.ok({'techniqueId': tid, 'characterId': new_cid},
                  '★ 替换特性：技巧 %s %s → %s（未装备余 %d）'
                  % (tid, old or '空', new_cid, len(unused)))


def _ep_get_zhao_practice_info(ctx, st):
    npc = _npc_id(ctx)
    mx_prac = _practice_max(ctx)
    day = _num((st.get('practiceNum') or {}).get(npc))
    curr = _get_currency(ctx, 'ningshendan')
    limit = _currency_limit('ningshendan')
    cv = _num((ctx.load_json('items_state.json', {}) or {}).get('currencyVersion'), 1)
    _save(ctx, st)
    # ★ `ActiveZhaoPracticePresenter.lua:68-76` 四个字段全部进字符串拼接 ⇒ 必须数字
    return ctx.ok({'practice_day_num': day, 'practice_max_num': mx_prac,
                   'curr_num': curr, 'max_num': limit,
                   'currencyVersion': cv},
                  '★ 对练详情：今日 %d/%d 次，凝神丹 %d/%d（陪练%s）'
                  % (day, mx_prac, curr, limit, npc or '?'))


def _currency_limit(kind):
    try:
        from fz_api import items_currency
        return _num(items_currency.currency_limit(kind))
    except Exception:                          # noqa: BLE001
        try:
            import items_currency                      # type: ignore
            return _num(items_currency.currency_limit(kind))
        except Exception:                      # noqa: BLE001
            return 9999


def _ep_zhao_practice(ctx, st):
    npc = _npc_id(ctx)
    zhao_id = _s(ctx.param('zhaoId') or ctx.param('zhaoid'))
    ptype = _num(ctx.param('type'), 1)
    price = _num(ctx.param('price'))
    add_exp = _num(ctx.param('addExp'), 0)
    cost_jing = _num(ctx.param('costJing'), 0)
    if not zhao_id:
        return ctx.fail('招式参数错误', '★ zhao_practice：上行没有 zhaoId')
    known = _zhao_list_of(st, npc)
    if zhao_id not in known:
        return ctx.fail('你的陪练没有学习该招式',
                        '★ zhao_practice：陪练 %s 未学招式 %s（已学 %s）'
                        % (npc, zhao_id, ','.join(known) or '无'))
    mx_prac = _practice_max(ctx)
    day = _num((st.get('practiceNum') or {}).get(npc))
    if day >= mx_prac:
        return ctx.fail('今日对练次数已达上限',
                        '★ zhao_practice：陪练 %s 今日已对练 %d/%d 次' % (npc, day, mx_prac))
    if ptype == 2 and price > 0:                 # 潜心（加速）对练：扣凝神丹
        left = _add_currency(ctx, 'ningshendan', -price)
        if left is None:
            return ctx.fail('凝神丹数量不足，无法练习',
                            '★ zhao_practice：潜心对练需 %d 凝神丹，只有 %d'
                            % (price, _get_currency(ctx, 'ningshendan')))
    elif cost_jing > 0:                          # 普通对练：扣精力（记在本模块账上）
        if not _spend_jing(ctx, st, cost_jing):
            return ctx.fail('精力不足，无法对练',
                            '★ zhao_practice：需 %d 精力，当前 %d'
                            % (cost_jing, _jing_now(ctx, st)))
    st.setdefault('practiceNum', {})[npc] = day + 1
    _mark(st, 'zhaoPractice', '陪练 %s 招式 %s +%d 熟练度（type=%d, price=%d, jing=%d）'
          % (npc, zhao_id, add_exp, ptype, price, cost_jing))
    cv = _num((ctx.load_json('items_state.json', {}) or {}).get('currencyVersion'), 1)
    _save(ctx, st)
    # `ActiveZhaoPracticePresenter.lua:352-354` 读 practice_day_num / curr_num
    return ctx.ok({'practice_day_num': day + 1, 'curr_num': _jing_now(ctx, st),
                   'practice_max_num': mx_prac,
                   'max_num': _jing_max(ctx),
                   'currencyVersion': cv},
                  '★ 对练 %s：今日 %d/%d 次，精力 %d/%d'
                  % (zhao_id, day + 1, mx_prac, _jing_now(ctx, st), _jing_max(ctx)))


def _ep_gift_zhao_page(ctx, st):
    npc = _npc_id(ctx)
    zhao_id = _s(ctx.param('zhaoId') or ctx.param('zhaoid'))
    if not zhao_id:
        return ctx.fail('招式参数错误', '★ gift_zhao_page：上行没有 zhaoId')
    known = _zhao_list_of(st, npc)
    if zhao_id in known:
        return ctx.fail('该招式陪练已经学过了',
                        '★ gift_zhao_page：陪练 %s 已学 %s' % (npc, zhao_id))
    # 残页物品：`zhaoId` 就是残页 `itemId`（`ActiveSkillPracticeModel.lua:141` 的
    # `addZhaoShuXiang(itemId,-1)`）；`shoplist.lua` 里残页 itemId 形如 xxxcanye。
    have = _page_item_count(ctx, zhao_id)
    if have < 1:
        return ctx.fail('残页不足，无法赠与',
                        '★ gift_zhao_page：残页 %s 只有 %d 张（候选键 %s）'
                        % (zhao_id, have, ','.join(_page_item_ids(zhao_id)[:3])))
    used = _take_page_item(ctx, zhao_id)
    if not used:
        return ctx.fail('残页不足，无法赠与',
                        '★ gift_zhao_page：扣残页 %s 失败' % zhao_id)
    known.append(zhao_id)
    st.setdefault('npcZhao', {})[npc] = known
    _mark(st, 'giftZhaoPage', '陪练 %s 学会招式 %s（残页 %s -1）' % (npc, zhao_id, used))
    _save(ctx, st)
    return ctx.ok({'zhaoId': zhao_id, 'itemId': used, 'learn_num': len(known)},
                  '★ 赠与残页：陪练 %s 学会 %s（残页 %s -1，现共 %d 招）'
                  % (npc, zhao_id, used, len(known)))


def _ep_forget_zhao_page(ctx, st):
    npc = _npc_id(ctx)
    zhao_id = _s(ctx.param('zhaoId') or ctx.param('zhaoid'))
    if not zhao_id:
        return ctx.fail('招式参数错误', '★ forget_zhao_page：上行没有 zhaoId')
    known = _zhao_list_of(st, npc)
    if zhao_id not in known:
        return ctx.fail('你的陪练没有学习该招式',
                        '★ forget_zhao_page：陪练 %s 未学 %s' % (npc, zhao_id))
    # 遗忘消耗 = `homeServant.lua["Sheet1"].deleteCostYuanbao.content`（表里是 2300 元宝）
    _hs = (_lua_table(RES_HOME_SERVANT).get('Sheet1') or {}).get('deleteCostYuanbao') or {}
    cost = _num(_hs.get('content'), 2300)
    left = _add_currency(ctx, 'yuanbao', -cost)
    if left is None:
        return ctx.fail('元宝不足，无法遗忘',
                        '★ forget_zhao_page：需 %d 元宝，只有 %d'
                        % (cost, _get_currency(ctx, 'yuanbao')))
    known.remove(zhao_id)
    st.setdefault('npcZhao', {})[npc] = known
    _mark(st, 'forgetZhaoPage', '陪练 %s 遗忘招式 %s（-%d 元宝）' % (npc, zhao_id, cost))
    _save(ctx, st)
    # ★ `ActiveSkillPracticeModel.lua:182` `User:setRoleAttr("yuanbao", data.yuanbao_num)`
    return ctx.ok({'yuanbao_num': _num(left), 'learn_num': len(known)},
                  '★ 遗忘残页：陪练 %s 忘掉 %s（-%d 元宝，余 %d）'
                  % (npc, zhao_id, cost, _num(left)))


def _ep_get_hangup_yashi_time(ctx, st):
    start = _num(st.get('hangupStart'))
    expiry = _num(st.get('yashiExpiry'))
    end = min(_now(), start + MAX_HANGUP_TIME, expiry)
    out = [{'start_time': start, 'end_time': end}] if start > 0 and end > start else []
    return ctx.ok(out, '挂机雅士有效时段')


def _ep_get_hangup_task_info(ctx, st):
    """服务端挂机任务/版本读数 —— 供客户端登录或 GM 面板对账。"""
    return ctx.ok({
        'task_id': _s(st.get('hangupTaskId')),
        'start_time': _num(st.get('hangupStart'), 0),
        'extra': st.get('startExtra') or {},
        'version': _num(st.get('hangupVersion'), 0),
        'click_daily': (st.get('clickDaily')
                        if isinstance(st.get('clickDaily'), dict) else {}),
    }, '★ 挂机任务信息：task=%s start=%d version=%d'
       % (_s(st.get('hangupTaskId')) or '无', _num(st.get('hangupStart'), 0),
          _num(st.get('hangupVersion'), 0)))


def _ep_test_reset_hang_task(ctx, st):
    """GM「根据当前状态重置挂机系统」的服务端落点（以前是纯客户端内存操作）。"""
    st['hangupTaskId'] = ''
    st['hangupStart'] = 0
    st['clickDaily'] = {}
    st['hangupVersion'] = _num(st.get('hangupVersion'), 0) + 1
    _mark(st, 'gmResetHangup', 'GM 重置挂机（test_reset_hang_task）')
    _save(ctx, st)
    return ctx.ok({'task_id': '', 'start_time': 0,
                   'version': st['hangupVersion']},
                  '★ GM 重置挂机记录（version=%d）' % st['hangupVersion'])


def _ep_record_click_task(ctx, st):
    task_id = _s(ctx.param('task_id') or ctx.param('taskId'))
    conf = _hangup_tasks().get(task_id)
    if conf is None:
        # 2026-09-30 改宽松：以前未知 id 直接回 errcode!=0。但客户端的按钮回调
        # **只看 errcode**（`HangUpTaskSystem.lua:234-267`），回失败会把界面留在
        # "处理中"状态（老板点「停止任务」卡死就是这么来的）。所以照常认账。
        conf = {}
        _mark(st, 'recordClickTask', '未知任务 id=%r，照常认账（避免客户端界面锁死）' % task_id)
    today = time.strftime('%Y%m%d')
    rec = st.setdefault('clickDaily', {}).get(task_id)
    if not isinstance(rec, list) or len(rec) != 2 or _s(rec[0]) != today:
        rec = [today, 0]
    rec[1] = _num(rec[1]) + 1
    st['clickDaily'][task_id] = rec
    limit = _num(conf.get('clickLimit'))
    _mark(st, 'recordClickTask', '%s(%s) 打工第 %d 次%s'
          % (task_id, _s(conf.get('taskName')), rec[1],
             '（今日上限 %d）' % limit if limit else ''))
    _save(ctx, st)
    # `HangUpTaskSystem.lua:234-267` 只看 errcode；收益是她按 `hangUpTaskRewardConfig.lua` 自己算的
    return ctx.ok({}, '★ 打工点击记账：%s(%s) 今日第 %d 次'
                  % (task_id, _s(conf.get('taskName')), rec[1]))


def _hangup_rewards(task_id, start, finish, yashi_expiry, stats):
    if finish - start < 60:
        return {}
    if not isinstance(stats, dict):
        raise ValueError('缺少挂机开始属性')
    for key in ('kongfu', 'luck', 'inheritAddition', 'shiSiZhenValue'):
        value = stats.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError('挂机开始属性无效：' + key)
    task = _hangup_tasks().get(task_id) or {}
    reward_path = os.path.join(RES_ROOT, 'HangUpTask', 'hangUpTaskRewardConfig.lua')
    rows = (_lua_table(reward_path).get('挂机奖励') or {}).values()
    rows = [row for row in rows if isinstance(row, dict) and
            _num(row.get('awardClass')) == _num(task.get('autoAwardClass'))]
    if not rows:
        raise ValueError('挂机奖励配置缺失')
    const_path = os.path.join(RES_ROOT, 'HangUpTask', 'hangUpTaskConst.lua')
    constants = _lua_table(const_path).get('挂机通用参数') or {}
    bonus = (constants.get('yaShiAwardExpAdd') or {}).get('content')
    if not isinstance(bonus, (int, float)):
        raise ValueError('挂机雅士配置缺失')
    yashi_time = max(0, min(finish, yashi_expiry) - start)
    plain_time = finish - start - yashi_time
    result = {}
    for row in rows:
        name = {1: 'exp', 2: 'pot', 3: 'money'}.get(_num(row.get('awardType')))
        if not name:
            raise ValueError('挂机奖励类型无效')
        base = row['baseAward']
        if row['awardNumType'] == 0:
            plain = enhanced = base
        elif row['awardNumType'] == 1:
            kongfu = min(max(row['sklvLowLimit'], stats['kongfu']), row['sklvUpperLimit'])
            addition = ((kongfu - row['sklvAddBase']) * row['sklvBaseCorrection'] /
                        row['sklvAddCorrection'])
            luck = min(stats['luck'], row['fyLimit'])
            luck_add = ((row['fyFactorA'] * luck + row['fyParamA']) /
                        (row['fyFactorB'] * luck + row['fyParamB']))
            other = (base * (1 + addition + stats['shiSiZhenValue'] +
                     stats['inheritAddition'] * row['inheritCountAddCorrection']) *
                     row['fyScale'] * luck_add)
            pay = base * (1 + addition) * row['payScale']
            plain = (pay + other) / 3600
            enhanced = (pay * (1 + bonus) + other) / 3600
        else:
            raise ValueError('挂机收益配置无效')
        value = plain * plain_time + enhanced * yashi_time
        if not math.isfinite(value) or value < 0:
            raise ValueError('挂机收益计算无效')
        if name == 'money':
            # ★★ 2026-11-10：碎银是整数币种。客户端
            #   `HangUpTaskSystem:__commitHangUp` 把这里下发的 reward **原样**
            #   `addAttr` 进角色档；带小数的 money 会让下一次
            #   `upload_user_file_3` 的钱包对账判成非法币值（进游戏弹
            #   「货币存档未对账」+「网络错误」）。收益按客户端显示口径向下取整。
            value = int(value)
        result[name] = result.get(name, 0) + value
    return result


def _ep_upload_abnormal_hangup(ctx, st):
    """`upload_abnormal_hangUp_task`：客户端升级后版本号不一致，`__repairVersion()`
    用当前任务重新上报（`HangUpTaskSystem.lua:1034-1060`），官方补一条异常挂机记录。

    单机版不另建"异常任务表"：只要任务 id 在配置里，且当前没有**不同**的挂机任务，
    就把这条写回本模块唯一的挂机档，随后 `get_hangUp_task_info` 能正常领回。
    """
    task_id = _s(ctx.param('task_id') or ctx.param('taskId'))
    conf = _hangup_tasks().get(task_id)
    if not conf or _num(conf.get('taskType')) != 1:
        return ctx.fail('挂机任务不存在', '★ 异常挂机：未知任务 %r' % task_id, 1)
    start = _num(ctx.param('taskStartTime') or ctx.param('start_time'))
    if start <= 0:
        return ctx.fail('参数异常', '★ 异常挂机：缺少 taskStartTime', 1)
    version = _num(ctx.param('version'))
    cur = _s(st.get('hangupTaskId'))
    if cur and cur != task_id:
        return ctx.fail('已有进行中的挂机任务', '★ 异常挂机：已有 %s，拒绝覆盖' % cur, 1)
    extra = ctx.param('extra')
    st['hangupTaskId'] = task_id
    st['hangupStart'] = start
    st['hangupVersion'] = version
    if isinstance(extra, dict):
        st['startExtra'] = extra
    _mark(st, 'abnormalHangup', '版本修复：%s @ %d (v=%d)' % (task_id, start, version))
    _save(ctx, st)
    return ctx.ok({'task_id': task_id, 'start_time': start, 'version': version},
                  '★ 异常挂机已恢复（%s @ %d）' % (task_id, start))


def _ep_start_hangup_task(ctx, st):
    task_id = _s(ctx.param('task_id') or ctx.param('taskId'))
    conf = _hangup_tasks().get(task_id)
    version = _num(ctx.param('version'))
    current_version = _num(st.get('hangupVersion'))
    if not conf or _num(conf.get('taskType')) != 1:
        return ctx.fail('挂机任务不存在', '挂机任务配置无效')
    if st.get('hangupTaskId'):
        if task_id == st['hangupTaskId'] and version == current_version - 1:
            return ctx.ok({'start_time': st['hangupStart'], 'version': current_version,
                           'server_time': _now(), 'extra': st.get('startExtra', {})}, '重复开始请求')
        # ★ 2026-11-10 复查：客户端 `__restoreHangUp()` 每会话会用
        #   `get_hangUp_task_info` 领回服务端记录（本地丢档也能恢复），所以这里
        #   保持「已有进行中的挂机任务」的拒绝语义：客户端主动重开 = 它确有任务在跑
        #   （双击/竞态）时不能覆盖服务端真记录，否则会两边各挂一个任务。
        return ctx.fail('已有进行中的挂机任务', '挂机任务未结束')
    if version != current_version:
        return ctx.fail('挂机版本不一致', '挂机版本不一致')
    now = _now()
    expiry = 0
    try:
        from fz_api import shop_store
        expiry = _num(shop_store.privilege_expired(ctx).get('yashi_expired_time'))
    except (ImportError, OSError, ValueError, TypeError, AttributeError):
        pass
    extra = ctx.param('extra')
    extra = extra if isinstance(extra, dict) else {}
    # ★ 2026-11-10 复查：这四项是结算公式的输入。缺了它们，服务端复算会失败，
    #   客户端 `__restoreHangUp` 也会因为 `extra.kongfu/luck/...` 不是数字而
    #   放弃领回 ⇒ 这局既停不了也收不了尾（只能 GM 重置）。在开始时就拒绝，
    #   让玩家立刻看到业务提示，而不是埋一颗必死的挂机记录。
    for _stat in ('kongfu', 'luck', 'inheritAddition', 'shiSiZhenValue'):
        _value = extra.get(_stat)
        if isinstance(_value, bool) or not isinstance(_value, (int, float)) or \
                not math.isfinite(_value):
            return ctx.fail('挂机参数异常，请重试',
                            '挂机开始参数无效：%s' % _stat)
    st.update({'hangupVersion': version + 1, 'hangupTaskId': task_id,
               'hangupStart': now, 'yashiExpiry': expiry, 'startExtra': extra})
    _hangup_save(ctx, st)
    return ctx.ok({'start_time': now, 'server_time': now, 'version': version + 1, 'extra': extra}, '开始挂机')


def _ep_stop_hangup_task(ctx, st):
    task_id = _s(ctx.param('task_id') or ctx.param('taskId'))
    version = _num(ctx.param('version'))
    extra = ctx.param('extra')
    extra = extra if isinstance(extra, dict) else {}
    start = _num(extra.get('calStartTime'))
    previous = st.get('lastSettlement') or {}
    if (previous.get('task_id') == task_id and previous.get('version') == version
            and previous.get('start_time') == start):
        return ctx.ok(previous, '重复领取请求')
    server_task = _s(st.get('hangupTaskId'))
    server_start = _num(st.get('hangupStart'))
    if task_id != server_task or start != server_start or start <= 0:
        # ★★ 2026-11-10（同轮复查）：**幻影停止**。客户端本地还有挂机任务，
        #   但服务端没有对应记录（存档回滚/导入丢档、GM 重置、上一次 start 只
        #   落了一边）。旧逻辑回「挂机记录不匹配」⇒ 客户端永远停不掉：
        #   `update()` 每帧 `autoStopHangUp`，在 72 小时封顶后变成请求风暴，
        #   还会把「网络错误」刷到玩家脸上。这里给一个**零奖励结算**让客户端
        #   收尾（不写钱包、不动服务端仍在进行的记录）。
        settlement = {'task_id': task_id, 'version': version, 'start_time': start,
                      'finish_time': start, 'reward': {}, 'phantom': True}
        st['lastSettlement'] = settlement
        _hangup_save(ctx, st)
        return ctx.ok(settlement, '幻影停止：服务端无对应记录，零奖励收尾')
    if version != _num(st.get('hangupVersion')):
        _version_drift = True
    else:
        _version_drift = False
    finish = _num(extra.get('calFinishTime'))
    if finish < start or finish > min(_now(), start + MAX_HANGUP_TIME):
        return ctx.fail('挂机时间不一致，请重试', '挂机结算时间不合法')
    stats = st.get('startExtra') or extra.get('startStats')
    try:
        reward = _hangup_rewards(task_id, start, finish, _num(st.get('yashiExpiry')), stats)
    except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        # ★ 2026-11-10 复查：收益复算失败（旧版本开始的任务没有 `startExtra`、
        #   配置行缺失）**不能**让整局停不下来 —— 旧逻辑回业务失败，客户端
        #   到 72h 封顶后永远停不掉，只能找 GM。这里零奖励收尾并留痕；
        #   客户端会显示「本次任务无任何收益」，任务可以正常结束。
        reward = {}
        _mark(st, 'hangupRewardFallback', '收益复算失败（%s）→ 零奖励收尾' % exc)
    settlement = {'task_id': task_id, 'version': version, 'start_time': start,
                  'finish_time': finish, 'reward': reward}
    if _version_drift:
        # 同任务同起点、只有版本号漂移（客户端存档回滚）⇒ 按服务端记录结算，
        # 并把服务端版本对齐回客户端，否则下一次 start 会「挂机版本不一致」。
        st['hangupVersion'] = version
    st['hangupTaskId'] = ''
    st['hangupStart'] = 0
    st['lastSettlement'] = settlement
    _hangup_save(ctx, st)
    return ctx.ok(settlement, '停止挂机')


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
_HANDLERS = {
    'getXinShenValue': _ep_get_xinshen_value,
    'getXinShenLevel': _ep_get_xinshen_level,
    'getXinShenRecoverStartTime': _ep_get_xinshen_recover_time,
    'recoverXinShenValue': _ep_recover_xinshen,
    'upgradeXinShenLevel': _ep_upgrade_xinshen_level,
    # 她 `HttpManager:getLianGongTiLi` 发的 URL（`HttpManager.lua:4636`）
    'get_liangong_tili': _ep_get_liangong_tili,
    # `HttpManager:getTalentPageInfo`（`:4968`）
    'get_talent_info': _ep_get_talent_info,
    # `HttpManager:getTalentPageCount`（`:5078`）
    'get_talent_page_count': _ep_get_talent_page_count,
    # `HttpManager:switchTalentPage`（`:5031`）
    'switch_talent_page': _ep_switch_talent_page,
    # `HttpManager:getCharacterPoolInfo`（`:4973`）
    'get_characterPool_info': _ep_get_character_pool_info,
    # `HttpManager:upgradeTechnique`（`:4948`）
    'upgrade_technique': _ep_upgrade_technique,
    # `HttpManager:extractCharacter`（`:4953`）
    'grasp_technique_feature': _ep_grasp_technique_feature,
    # `HttpManager:replaceCharacter`（`:4958`）
    'replace_technique_feature': _ep_replace_technique_feature,
    'get_zhao_practiceInfo': _ep_get_zhao_practice_info,
    'zhao_practice': _ep_zhao_practice,
    'gift_zhao_page': _ep_gift_zhao_page,
    'forget_zhao_page': _ep_forget_zhao_page,
    'get_hangUp_yashi_time': _ep_get_hangup_yashi_time,
    'get_hangUp_task_info': _ep_get_hangup_task_info,
    'test_reset_hang_task': _ep_test_reset_hang_task,
    'record_click_task': _ep_record_click_task,
    'start_hang_up_task': _ep_start_hangup_task,
    'upload_abnormal_hangUp_task': _ep_upload_abnormal_hangup,
    'stop_hang_up_task': _ep_stop_hangup_task,
}


def handle(ctx):
    ep = ctx.endpoint
    fn = _HANDLERS.get(ep)
    if fn is None:
        return None                     # 不是我的接口
    from fz_api import items_currency, wallet
    try:
        with items_currency._ITEMS_LOCK, wallet._wallet_lock(ctx), role_state_lock(ctx):
            if ep in ('start_hang_up_task', 'stop_hang_up_task', 'get_hangUp_yashi_time', 'get_hangUp_task_info'):
                st = _hangup_load(ctx)
            else:
                st = _migrate_legacy_first_equip(ctx, _load(ctx))
            return fn(ctx, st)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        return ctx.fail('角色状态读取或保存失败', '角色状态错误：%s' % exc)
