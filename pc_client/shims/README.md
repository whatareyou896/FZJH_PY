# pc_client/shims/ —— shim 层所有权表与加载顺序

> 由 `pc_client/core/loader.py`（`SHIM_ORDER`）按序 dofile；`bootstrap.lua` 仅为兼容转发入口。
> **全部 shim 文件归 core agent 独占**；其他 agent 只读，发现缺口写 `pc_client/shims/requests/<module>.lua`（见 `pm/templates/shim_request-template.lua`）。

## 加载顺序与职责（顺序不可随意调：后层可依赖前层）

| # | 文件 | 当前内容 | 后续任务 | owner |
|---|------|----------|----------|-------|
| 1 | `00_env.lua` | 第 0 节 **Lua 5.1 专有 API 垫片**（`unpack/loadstring/math.mod/table.maxn/table.getn/setfenv/getfenv/module/debug.traceback` 参数转置）；目录全局（`PC_ROOT/PC_CLIENT_DIR/PC_SHIMS_DIR/PC_ASSETS`）、`constants.lua`、`MapIsEmpty/clone/tableCover/switch/string.split/table.keys/table.length`、**`pairs` 认 `__pairs`**（CORE-00H）、**`require` 兼容 `.lua` 后缀**（CORE-00I）、`PRINT_MODE/ROLE_AGE_LIMIT/DEBUG_MODE`、时间函数、`printTable`、dofile 原版 `extends/{tableEx,StringEx,MathEx}.lua` + `cocos/cocos2d/functions.lua` | 定稿（改动须走热修卡） | core |
| 2 | `10_cc.lua` | **已完成 CORE-02**：`_PC_CC` 调度器、`cc.Director`/Scheduler、`cc.Node`+30 余子类、`ccui.*`/`ccexp`/`display`、常量枚举、哑对象树、静默开关+监听收集、未知符号自动 stub、默认 `cc.UserDefault`/`cc.FileUtils` | 冻结（扩展走新卡） | core |
| 3 | `20_third.lua` | **已完成 CORE-03**：原版 third 直通（`third` 注册表：rx / async / coroutine / encryptor / json / http / module / cache / Random / inherit / class / dotween / tableProxy / TableToString）；全局别名 `Rx/AsyncFunction/AsyncFunctions/Encryptor/Random/LRU/Http`；rx `CooperativeScheduler` 按需挂 `_PC_CC` 每帧任务（队列空即摘除） | 定稿（改动须走热修卡） | core |
| 4 | `30_helper.lua` | **已完成 CORE-04**：`Helper = require("app.Helper")`（原版 2176 行 / 84 方法原样并入；附带原版 TableProxy 全局覆写）+ 4 处无头补丁（`isNan` 数值语义、`mathCeil/mathRound`、全局别名 `mathFloor/mathCeil/mathRound/getRange`、`getValueFromScript` 别名） | 定稿（改动须走热修卡） | core |
| 5 | `40_storage.lua` | **已完成 CORE-01**：双模式 —— 无 `_PC.storage` 为内存桩；有则走原版 `require("app.DataBase")` + 原版 `md5`/`tableToString`，把 `cc.UserDefault`/`cc.FileUtils`/`JMForLua` 接 `core/storage.py`（落盘 `pc_client/saves/`，JHHU02 容器） | 冻结 | core |
| 6 | `50_net.lua` | **已完成 CORE-05**：`PC_NET_ROOT=http://127.0.0.1:7900/`、`DOMAIN=.../api/v5/`；真实 `cc.XMLHttpRequest`（Python 线程池 + 主线程 pump，空闲自动摘除调度）；`JMForLua` 走 `_PC_NET`（JHHU02 固定 / FZJH03 会话钥）；全局 `json` 换原版 `third.json.json`；`Net` 校验/请求/握手辅助；`HttpManager.recordClickTask` 最低桩 | 定稿（扩展走新卡；完整 `HttpManager` 归 CORE-06） | core |
| 7 | `60_bus.lua` | **已完成 CORE-04**：`socket.gettime/sleep` 兼容、原版 `MainCoroutinePool`/`BlockCoroutinPool`（`CoroutinePool:create()`）/`CoroutineStack`/`MessageCenter`、`Game` 钩子桩（`addBlockAsyncFunc/schedule/unschedule/setLogicLoop/setRenderLoop/setTime/getTime`）、`MainControllLayer` 桩、`_PC_BUS.step(dt)` 帧推进（控制面 `core/loop.py`） | 定稿（扩展走新卡） | core |

## 关键约定

1. **加载顺序=分层依赖**：`00_env → 10_cc → 20_third → 30_helper → 40_storage → 50_net → 60_bus`。
   `functions.lua`（提供最终版 `class/iskindof/clone/table.keys`）在 `00_env` 末尾加载，使其后的所有 shim 与业务模块都看到它。
2. **`cc.exports = _G`**：原版 Loader 全部写 `cc.exports.X = require(...)`，等价于写全局。
3. **模块一律 `require`，不要 `dofile`**：`dofile` 绕过 `package.loaded` 会重复执行模块（`Skill.lua` 会崩）。
4. **只读区**：`apk_decrypted/**`、`apk_official_decrypted/**`、`jhserver/**` 只读，要改行为只能在 shim 层包。
5. **缺口提交流程**：在 `pc_client/shims/requests/<module>.lua` 写清「哪个全局/函数、原版在哪行、期望语义、最小样例」，由 core 在对应 shim 落地后 `python pm/pm.py shim-done <module>.lua`。

## 自检

```bash
D:/software/python/python pc_client/core/loader.py          # 装配运行时 + 关键全局抽查
D:/software/python/python pc_client/core/loader.py --list   # 查看 shim 列表/大小/owner
D:/software/python/python pc_client/lua_host.py             # 第一步：公式 + 技能曲线
D:/software/python/python pc_client/role_host.py            # 第二步：Role 属性链 9/9
```

## 待合并 shim 缺口请求（来自模块探针）

> 请求原文在 `pc_client/shims/requests/<module>.lua`。`pm.py shims` 读的是 `pm/shim_requests/`，
> 提交后请同时复制一份到 `pm/shim_requests/`；core 合并进公共 shim 后执行 `python pm/pm.py shim-done <module>`。
> 当前两个请求的缺口都只是**运行时全局缺失**，探针里已用本地兜底绕过（不阻塞模块验收）；建议随 **CORE-06 boot** 统一注入。

| 请求文件 | 来源卡 | 缺口符号 | 触发点（原版） | 期望行为 | 建议落点 | 探针内临时绕过 | 状态 |
|---|---|---|---|---|---|---|---|
| `mod_role.lua` | MOD-01 | `EMPTY_FUNC` | `models/role/Role_Item.lua:394` `recordFun()` | 全局 no-op `function() end`（原版 Definition/Loader） | `00_env.lua` 基础全局 | 探针里 `g.EMPTY_FUNC = lambda: None` | ✅ 已合并（CORE-06，落 `00_env.lua`） |
| `mod_role.lua` | MOD-01 | `ShenBingEffct`（全局别名） | `models/item/BaseItem.lua:1558`；`RoleModule_GetBaseAttr_GetAtk` | `require("app.models.ShenBing.ShenBingEffct")` 挂全局（原版 Loader `cc.exports.ShenBingEffct`） | `20_third.lua` 别名或 CORE-06 boot | 探针显式 `g.ShenBingEffct = require(...)` | ✅ 已合并（CORE-06 `boot.py` Loader 全局） |
| `mod_skill.lua` | MOD-02 | `HttpManagerEx`（全局） | `skillBreakThrough/SkillBreakThroughSystem.lua:156/199`、`ActiveSkillPracticeModel.lua` 多处 | 原版 `app.extends.Http.HttpManager` 挂全局 `HttpManagerEx`（Loader.lua:272） | CORE-05/06（50_net 或 boot 加载原版 HttpManager） | 探针注入桩捕获请求并同步回调 | ✅ 已合并（CORE-06 `boot.py` loadBase） |
| `mod_skill.lua` | MOD-02 | `Item`（全局） | `models/role/Role_Item.lua:1190` `Item:getItemByKey` | `require("app.models.item.Item")` 挂全局 | CORE-06 boot | 探针 `g.Item = require(...)` | ✅ 已合并（CORE-06 `boot.py` loadCustom） |
| `mod_skill.lua` | MOD-02 | `EMPTY_FUNC`（同 mod_role） | `Definition.lua:39`；`Role_Item:addItemCount` | 同 mod_role | `00_env.lua` 基础全局 | 探针 Lua 侧 `EMPTY_FUNC = function() end` | ✅ 已合并（CORE-06，落 `00_env.lua`） |
| `mod_skill.lua` | MOD-02 | `Role._skillBreakThroughSys`（实例字段） | `models/role/Role.lua:1438-1439`（`Role:init` 尾部创建） | 完整 `Role:init` 会创建 `SkillBreakThroughSystem:create(self)`；`role_bootstrap.lua` 的 `minimalInit` 跳过了它，导致 `getSkillLvLimit/getSkillBreId` 空指针 | `role_bootstrap.lua`/CORE-06（决定是否补回创建） | 探针 `__R._skillBreakThroughSys = SkillBreakThroughSystem:create(__R)` | ✅ 已解决（CORE-06 改走完整 `User:loadRole`/`Role:init`） |

> 合并进度可用 `python pm/pm.py shims` 查看（当前 `mod_role.lua` / `mod_skill.lua` 已 `.done`）。
> 新增/待合并（`python pm/pm.py shims`：3 条 PENDING = `mod_fight`、`mod_meridian`、`mod_task`；`mod_map` 已 closed）：
> - `mod_fight.lua`（MOD-06 战斗系统）——缺口 1 `AnimResManager` 无头化（spine38 动画资源表，探针用 `package.preload` 桩闭环，建议随 UI-04/后续战斗任务或 10_cc 合入）；缺口 2 `FightLog` 噪声（`LogSystem.enabled=false` 即可，无需合并）。状态 **PENDING**。
> - `mod_meridian.lua`（MOD-03 经脉/神兵/拳脚/自创/领悟）——缺口 1 冲穴运行时全局 `Audio` / `PopText` / `XingZhenEffects`（建议 `10_cc.lua` 静默哑对象）；缺口 2 `Record` 写档链 `DataBase:getLuaTable/setLuaTable` + `HttpManagerEx` 上报桩（CORE-01/06）；缺口 3 `ShenBingEffct` 全局（已在 `core/boot.py` Loader 全局注入，已覆盖）；缺口 4/5 仅记录（神兵本体只走 `_shenbingCache`；领悟状态机 `ActiveZhaoMeditateSystem` 只在私服 `client_fz`，官方 APK 无）。剩余可实施项：缺口 1/2。状态 **PENDING**。
> - `mod_task.lua`（MOD-04 任务系统）——缺口 1 全局 `Observable`（**已由 CORE-06H 落地 `core/boot.py` load_loader_globals**，见 boot 第 135 行；probes/task/run.py 已改为断言 boot 注入）；缺口 2 headless `PopText` 被 `Definition.lua:666` 覆盖为 UI 版（→ `app.Resource` → 缺 `Layer/PartUI/PartUI.lua`）**仍待静默层兜底**（建议 `10_cc.lua` 静默层或 CORE-06 boot 加载 Definition 后按 headless 重设）；缺口 3 `Role_Map:getCurrMap` 依赖地图场景（MOD-05 已 done，后续 UI 联调再按真实地图接）；另记 `Definition` 会把 `WEB_TIME` 重置 0（需启动链 `SetTime`）。状态 **PENDING**（仅缺口 2 需改 shim）。
> - `mod_map.lua`（MOD-05 地图/挂机）——缺口 1 `Observable` 已由 CORE-06H 解决；缺口 2 `getStep` 对不可达房间死循环（原版逻辑，非 shim；后续寻路/UI 需加循环上限）；缺口 3 `CalHangUpTaskRewards:getRewards` 首次返回 nil（原版 bug，调用方连调两次）；缺口 4 `Decorator/MapConstant` 已由 CORE-06 boot 覆盖。**无剩余改动 → `shim-done mod_map` 已 closed**。

## 当前状态（2026-12-19 收尾）

- 已完成并通过 `--full` 回归：CORE-00..07 + CORE-06H（boot 补 `Observable`）；模块层 MOD-01/02/03/04/05/06；UI-01/02/04；DOC-01/02。
- 运行时：**Lua 5.2**（lupa `lua52`，`PC_LUA_RUNTIME=51` 可回退对照，见 `pm/decisions/0002-lua52-runtime.md`）。
- 回归命令：`core/loader.py`（14/14）、`lua_host.py`、`role_host.py`（9/9）、`probes/storage/run.py`、`probes/cc/run.py`（41/41）、`probes/third/run.py`、`probes/bus/run.py`（67/67）、`probes/net/run.py`（47/47）、`probes/role/run.py`、`probes/skill/run.py`（18）、`probes/ui/run.py`（UI-01 32；`--panels A` 26 = UI-02）、`probes/ui/fight_demo.py`（UI-04 24）、`probes/boot/run.py`（13）、`probes/fight/run.py`、`probes/replay/run.py`（25）、`probes/meridian/run.py`（34）、`probes/task/run.py`（MOD-04 34）、`probes/map/run.py`（MOD-05 23）、`core/loop.py`。
- 待做：**ready 6 张** = MOD-07（家园 3.5g）、MOD-08（比武/PVP 5g）、MOD-09（活动/商城/钱包/邮件 6g）、MOD-10（挑战/梦境/传承/师门 5g）、INT-02（回归套件 2g）、INT-04（资源解包 2g 可选）；UI-03 等 MOD-09，UI-05/INT-01/INT-03 等后续。看板：`pm/board.json`（done 22 / 81.7 人日 / 32 卡）。
- 待合并 shim 请求：`mod_fight.lua`、`mod_meridian.lua`、`mod_task.lua` **PENDING**（可实施项：AnimResManager 桩、Audio/PopText/XingZhenEffects 静默、Record 写档链、PopText headless 兜底）；`mod_role`/`mod_skill`/`mod_map` 已 done。
- 非 shim 记录：`getStep` 不可达死循环、`CalHangUpTaskRewards:getRewards` 首次 nil、领悟状态机只在 client_fz、EventSink 的 `doViewEvent` 需真实 uiNode（UI-04 改用 MOD-06 逐帧 snapshot，事件流细化留后续）。
