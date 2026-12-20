# pc_client/shims/ —— shim 层所有权表与加载顺序

> 由 `pc_client/core/loader.py`（`SHIM_ORDER`）按序 dofile；`bootstrap.lua` 仅为兼容转发入口。
> **全部公共 shim 文件归 core agent 独占**；其他 agent 只读，发现缺口写 `pc_client/shims/requests/<module>.lua`（见 `pm/templates/shim_request-template.lua`）。
> 文档快照：2026-12-20 16:45（57/58 done · 155.7/155.9 人日 · 回归 29 项 · 0 PENDING）（CORE-00..08 + CORE-06H/06I、MOD-01..10、UI-01/02/03/03H/04、UI-05A–H + Z、INT-01/02/02H/02I/02J/03/04/04H/05、DOC-01..04 全部 done；`pm.py shims` **0 条 PENDING（10/10 done）**；回归 `run_tests.py` **28 项 PASS**；`--panels all` 11 组 370 项；dist 已重打包）。

## 加载顺序与职责（顺序不可随意调：后层可依赖前层）

| # | 文件 | 当前内容 | 后续任务 | owner |
|---|------|----------|----------|-------|
| 1 | `00_env.lua` | 第 0 节 **Lua 5.1 专有 API 垫片**（`unpack/loadstring/math.mod/table.maxn/table.getn/setfenv/getfenv/module/debug.traceback` 参数转置）；目录全局（`PC_ROOT/PC_CLIENT_DIR/PC_SHIMS_DIR/PC_ASSETS`）、`constants.lua`、`MapIsEmpty/clone/tableCover/switch/string.split/table.keys/table.length`、**`pairs` 认 `__pairs`**（CORE-00H）、**`require` 兼容 `.lua` 后缀**（CORE-00I）、`EMPTY_FUNC`（CORE-06 落地 `mod_role`/`mod_skill` 请求）、`PRINT_MODE/ROLE_AGE_LIMIT/DEBUG_MODE`、时间函数、`printTable`、dofile 原版 `extends/{tableEx,StringEx,MathEx}.lua` + `cocos/cocos2d/functions.lua` | 定稿（改动须走热修卡） | core |
| 2 | `10_cc.lua` | **已完成 CORE-02**（含 CORE-06 补 `device` 全局、CORE-08 末尾 `package.preload` 注入 `Layer/PartUI/PartUI.lua` 哑层 + `AnimResManager` 无头桩）：`_PC_CC` 调度器、`cc.Director`/Scheduler、`cc.Node`+30 余子类、`ccui.*`/`ccexp`/`display`、`device`、常量枚举、哑对象树、静默开关+监听收集、未知符号自动 stub、默认 `cc.UserDefault`/`cc.FileUtils` | 冻结（扩展走新卡） | core |
| 3 | `20_third.lua` | **已完成 CORE-03**：原版 third 直通（`third` 注册表：rx / async / coroutine / encryptor / json / http / module / cache / Random / inherit / class / dotween / tableProxy / TableToString）；全局别名 `Rx/AsyncFunction/AsyncFunctions/Encryptor/Random/LRU/Http`；rx `CooperativeScheduler` 按需挂 `_PC_CC` 每帧任务（队列空即摘除） | 定稿（改动须走热修卡） | core |
| 4 | `30_helper.lua` | **已完成 CORE-04**：`Helper = require("app.Helper")`（原版 2176 行 / 84 方法原样并入；附带原版 TableProxy 全局覆写）+ 4 处无头补丁（`isNan` 数值语义、`mathCeil/mathRound`、全局别名 `mathFloor/mathCeil/mathRound/getRange`、`getValueFromScript` 别名） | 定稿（改动须走热修卡） | core |
| 5 | `40_storage.lua` | **已完成 CORE-01**：双模式 —— 无 `_PC.storage` 为内存桩；有则走原版 `require("app.DataBase")` + 原版 `md5`/`tableToString`，把 `cc.UserDefault`/`cc.FileUtils`/`JMForLua` 接 `core/storage.py`（落盘 `pc_client/saves/`，JHHU02 容器） | 冻结 | core |
| 6 | `50_net.lua` | **已完成 CORE-05 + CORE-08**：`PC_NET_ROOT=http://127.0.0.1:7900/`、`DOMAIN=.../api/v5/`；真实 `cc.XMLHttpRequest`（Python 线程池 + 主线程 pump，空闲自动摘除调度）；`JMForLua` 走 `_PC_NET`（JHHU02 固定 / FZJH03 会话钥）；全局 `json` 换原版 `third.json.json` 并加 `bind_json` 幂等包装（CORE-08 mixed-key 清洗）；`Net` 校验/请求/握手辅助；`HttpManager.recordClickTask` 最低桩 | 定稿（扩展走新卡） | core |
| 7 | `60_bus.lua` | **已完成 CORE-04 + CORE-06**：`socket.gettime/sleep` 兼容、`socket` 进 `package.loaded`；原版 `MainCoroutinePool`/`BlockCoroutinPool`（`CoroutinePool:create()`）/`CoroutineStack`/`MessageCenter`；`Game` 钩子桩（`addBlockAsyncFunc/schedule/unschedule/setLogicLoop/setRenderLoop/setTime/getTime` + `getDomain/getPlatformId/getVersion/getChannelId/getPackageId/isTesting`）；`MainControllLayer` 桩；`_PC_BUS.step(dt)` 帧推进（控制面 `core/loop.py`） | 定稿（扩展走新卡） | core |

> 不在 shim 层、由 **`core/boot.py` `BootRuntime`** 负责的公共注入：按原版 `Loader.lua` 顺序注入 **32 个全局**（`Definition` / `scheduler` / `GameChannelContext` / `Decorator` / `Collection` / `HttpManagerEx` / `Skill` / `Item` / `Role` / `Map` / `ShenBingEffct` / `Observable`（CORE-06H）等），并走完整 `User:loadRole`（`Role:init` 全量，不再裁剪）。CORE-08 另补：`LogSystem`/`AchievementSystem` 全局、`PopText/RichPrint/PopYuanBaoBuyItemLayer` 静默（`Definition` 加载后重设）、`Audio`/`XingZhenEffects` 静默表、`DataBase:getLuaTable/setLuaTable` 内存桩、`HttpManagerEx:addRecordCount`、`Game`/`HttpManager.isNeedNewEncript=false`。

## 关键约定

1. **加载顺序=分层依赖**：`00_env → 10_cc → 20_third → 30_helper → 40_storage → 50_net → 60_bus`。
   `functions.lua`（最终版 `class/iskindof/clone/table.keys`）在 `00_env` 末尾加载，使其后的所有 shim 与业务模块都看到它。
2. **`cc.exports = _G`**：原版 Loader 全部写 `cc.exports.X = require(...)`，等价于写全局。
3. **模块一律 `require`，不要 `dofile`**：`dofile` 绕过 `package.loaded` 会重复执行模块（`Skill.lua` 会崩）。
4. **只读区**：`apk_decrypted/**`、`apk_official_decrypted/**`、`jhserver/**` 只读，要改行为只能在 shim 层包（或 `core/`）。
5. **缺口提交流程**：在 `pc_client/shims/requests/<module>.lua` 写清「哪个全局/函数、原版在哪行、期望语义、最小样例」并同步一份到 `pm/shim_requests/`；core 在对应 shim/boot 落地后执行 `python pm/pm.py shim-done <module>`。`python pm/pm.py shims` 查看 PENDING/done（当前 **0 条 PENDING / 10/10 done**）。
6. **运行期状态**：探针会改 `jhserver/data` 下共享状态（`biwu_state.json` / `wallet.json` / `items_state.json` / `action_festival_state.json` / `shop_store_state.json` 等）及 `jhserver` 根级 mixed 状态（如 `misc_extra_state.json` 的账号键 `recharge/yashi/email_auth`）；探针自快照+finally 还原（UI-05C 已覆盖角色 state 目录 + jhserver 根级），`run_tests.py` 对 `biwu/challenge/activity/homeland/e2e` 另有进程外按字节整树快照（`STATE_NAMES` + 根级 `*.json` + `data/saves/backups/work` 目录树）兜底。

## 自检

```bash
cd E:/PythonProject/fzjh_re
P=D:/software/python/python
$P pc_client/core/loader.py            # 装配自检：7/7 shim、14/14 全局、Lua 5.2
$P pc_client/core/loader.py --list     # 查看 shim 列表/大小/owner
$P pc_client/lua_host.py               # 第一步：公式 + 技能曲线
$P pc_client/role_host.py              # 第二步：Role 属性链 9/9
$P pc_client/run_tests.py              # 全量回归 28 项（约 5 分钟；rc=0 全绿）
$P pc_client/probes/<mod>/run.py       # 单模块探针（probes/net boot replay biwu activity 会自启/复用 7900）
```

## 待合并 shim 缺口请求（当前 0 条 PENDING，10/10 done）

> 请求原文在 `pc_client/shims/requests/<module>.lua`（并同步到 `pm/shim_requests/`）。`pm.py shims` 读的是 `pm/shim_requests/`。
> 当前 **0 条 PENDING**（UI-05Z 收口终态）：全部 10 条 `.done`。CORE-08 已合并最后 3 条（`mod_biwu`/`mod_fight`/`mod_meridian`）；其余 `mod_role`/`mod_skill`/`mod_map`/`mod_activity`/`mod_challenge`/`mod_task`/`mod_homeland` 此前已 done（CORE-06/06H/boot 静默层）。
> CORE-08 合并落点：`10_cc.lua` 末尾 `package.preload` 注入 `Layer/PartUI/PartUI.lua` 哑层 + `AnimResManager` 无头桩；`50_net.lua` `bind_json` 幂等包装 `json.encode`（mixed-key 清洗）；`core/boot.py` `load_loader_globals` 补 `Audio`/`XingZhenEffects` 静默表、`DataBase:getLuaTable/setLuaTable` 内存桩、`HttpManagerEx:addRecordCount`、`Game`/`HttpManager.isNeedNewEncript` 桩。探针本地兜底保留但公共层已独立生效。

| 请求文件 | 来源卡 | 缺口符号 / 触发点 | 期望行为与建议落点 | 探针内临时绕过 | 状态 |
|---|---|---|---|---|---|
| `mod_activity.lua` | MOD-09 | 全局 `LogSystem`（`ServerActionSystem.lua:45`，商城发奖路径）；`PopText`（`Definition.lua:666` UI 版）；`WEB_TIME`（`Definition.lua:260` 重置 0） | `LogSystem = require("app.models.LogSystem.LogSystem")` 随 boot 注入；`PopText` 静默层兜底；时间敏感逻辑显式 `SetTime` | 探针 `g.LogSystem = require(...)`、`g.PopText = no-op`、`SetTime(...)` | ✅ 已合并（CORE-06 boot） |
| `mod_biwu.lua` | MOD-08 | `Layer/PartUI/PartUI.lua`（`Resource.lua:397` `create()['root']`，`BiWu.lua` 顶部 require `app.Resource`）；`HttpManager.isNeedNewEncript()` nil（`BaseHttp.lua:200`）+ mixed-key json 编码（`BaseHttp.lua:236`） | `10_cc.lua` 提供 `Layer/PartUI/PartUI.lua` 哑节点（cc.Node:create）；`boot.py` 补 `Game`/`HttpManager.isNeedNewEncript()=false`；`50_net.lua` `json.encode` mixed-key 清洗（幂等包装） | `package.preload["Layer/PartUI/PartUI.lua"]` 桩；绕开 `HttpManagerEx:sendBiWu*`（真实往返走 `Net.request`） | ✅ 已合并（CORE-08） |
| `mod_challenge.lua` | MOD-10 | 全局 `AchievementSystem`（`DreamSystem.lua:785` `createMap`）；`WEB_TIME`（记录）；`CalHangUpTaskRewards:getRewards` 首次 nil（原版 bug，记录） | boot 注入 `AchievementSystem = require(...):getInstance()`；`SetTime` 显式调用；`getRewards` 调用方连调两次 | 探针 `g.AchievementSystem = ...`、`SetTime(1700000000)`、连调两次 | ✅ 已合并（CORE-06 boot） |
| `mod_fight.lua` | MOD-06 | `AnimResManager:initAnimResInfo()`（`spine38==nil` 时索引全空 → `get*Anim*` assert）；`FightLog` 噪声 | 无头 AnimRes 桩已并入 `10_cc.lua`：查 `script.newbattle.demo.animRes["动画资源"]` 建三张索引，时长 0.5s/单 Hurt CHEST/位移 100（伤害/命中走数据表不受影响）；`LogSystem.enabled=false` 关噪声 | `probes/fight/headless_fight.lua` `installAnimResStub()`（公共层已注入，本地桩自动 no-op） | ✅ 已合并（CORE-08） |
| `mod_meridian.lua` | MOD-03 | 缺口1：`Audio` / `PopText` / `XingZhenEffects`（`Meridian.lua:716-753` 冲穴结果分支）；缺口2：`Record:addRecordCount` → `DataBase:getLuaTable/setLuaTable`（nil）+ `HttpManagerEx:addRecordCount`（`Record.lua:13`）；缺口3：`ShenBingEffct` 全局（已由 boot 覆盖） | `core/boot.py` 注入 `Audio`/`XingZhenEffects` 静默表；`DataBase:getLuaTable/setLuaTable` 内存桩（原版已有则不覆盖）；`HttpManagerEx:addRecordCount` 上报桩 | 探针 build() 里 `g.Audio` / `g.PopText` / `g.XingZhenEffects` | ✅ 已合并（CORE-08） |
| `mod_task.lua` | MOD-04 | 缺口1：全局 `Observable`（`BaseMap.lua:349`，已落地 `core/boot.py`）；缺口2：`PopText` 被 `Definition.lua:666` 覆盖 → `app.Resource` → 缺 `Layer/PartUI/PartUI.lua`；缺口3：`Role_Map:getCurrMap` 依赖地图场景（记录） | 缺口1 已完成（CORE-06H）；缺口2 已由 CORE-08 的 PartUI 哑层 + boot 静默层覆盖；缺口3 后续 UI 联调按真实地图接 | 探针 `g.PopText = lambda *a: None`（boot 注入 Observable 已改断言） | ✅ 已合并（CORE-06H/08） |
| `mod_homeland.lua` | MOD-07 | MOD-07 新提交的缺口请求（见文件内条目） | 已由 CORE-06 boot 全局/静默层覆盖并合并 | 探针内本地兜底（已随公共层收敛） | ✅ 已合并（CORE-06 boot） |
| `mod_role.lua` | MOD-01 | `EMPTY_FUNC`（`Role_Item.lua:394`）；`ShenBingEffct` 全局（`BaseItem.lua:1558`） | `00_env.lua` `EMPTY_FUNC`；boot Loader 全局 `ShenBingEffct` | 已取消探针本地兜底 | ✅ 已合并（CORE-06） |
| `mod_skill.lua` | MOD-02 | `HttpManagerEx` / `Item` 全局；`EMPTY_FUNC`；`Role._skillBreakThroughSys`（`Role.lua:1438`） | boot 注入全局 + 走完整 `User:loadRole`/`Role:init`（CORE-06） | — | ✅ 已合并（CORE-06） |
| `mod_map.lua` | MOD-05 | `Observable`（`BaseMap.lua:349`）；`getStep` 不可达死循环（原版 bug，记录） | `Observable` 由 CORE-06H `core/boot.py` loadBase 注入；死循环属原版逻辑，调用方加循环上限 | — | ✅ 已合并/closed（CORE-06H，`pm.py shim-done mod_map`） |

> `reports/shim_gaps.md` 另记 2 条 UI/视图层不阻塞缺口：`FubenClient.lua:74 getIdfv`（iOS 设备标识，headless 无）、`app.Resource` 的 `Layer/PartUI/PartUI.lua`（原 `mod_biwu` 缺口，已由 CORE-08 在 `10_cc.lua` 提供哑层）。

## 当前状态（UI-05Z 收口终态）

- 已完成：CORE-00..08 + CORE-06H/06I；模块层 **MOD-01..10 全 done**；UI-01/02/03/03H/04；**UI-05A–H + Z**（26/36/39/27/23/51/24/34 项 + `--panels all` 370 项）；**INT-01**（e2e 21 项）/ **INT-02..02J**（回归 27 项）/ **UI-05Z**（回归 28 项 + dist 重打包）/ **INT-03**（打包 smoke 10 项）/ **INT-04/04H**（资源解包 10 项）/ **INT-05**（`_common.py` 收敛）；DOC-01..04。
- 剩余：无（UI-05 母卡 0g 已归档 done）。看板 **51 卡盘 / done 51 / 151.0 人日（100%）**；UI-05A–H 与 Z 全 done，`pm.py shims` 0 PENDING。
- 回归：`pc_client/run_tests.py` 全量 **28 项 PASS**（约 5 分钟，rc=0；报告 `pc_client/tests/test_report.md`；含 `e2e`/`assets_extract`/`ui_panels_b`/`ui_panels_all`/`homeland`；`.fzjh_suite.lock` + 端口门禁 + 整树状态还原 + assets/fixtures 保护）；单探针：`probes/net`（47）、`probes/boot`（13）、`probes/replay`（25）、`probes/cc`（41）、`probes/bus`（67）、`probes/storage`（29）、`probes/role`（装备/属性 6 + 物品 8 例）、`probes/skill`（18）、`probes/meridian`（34）、`probes/task`（34）、`probes/map`（23）、`probes/fight`（公式 7/7 + 1851 帧 / 4526 事件）、`probes/homeland`（26，端口 7917）、`probes/biwu`（29）、`probes/activity`（27+11 辅助）、`probes/challenge`（26）、`probes/ui`（32；`--panels A` 26 = UI-02；`--panels B` 52 = UI-03）、`probes/ui/fight_demo.py`（24 条 = UI-04）、`probes/ui/lt_a_cultivation.py`（26）、`lt_b_homeland.py`（36）、`lt_c_pvp.py`（39）、`lt_d_challenge.py`（27）、`lt_e_collection.py`（23）、`lt_f_economy.py`（51）、`lt_g_misc.py`（24）、`lt_h_sweep.py`（34）、`run.py --panels all`（370，11 组）、`core/loop.py`。
- 待合并 shim：**0 条 PENDING**（CORE-08 已合并 `mod_biwu` / `mod_fight` / `mod_meridian`）；全部 10 条 done：`mod_role` / `mod_skill` / `mod_map` / `mod_activity` / `mod_challenge` / `mod_task` / `mod_homeland` / `mod_biwu` / `mod_fight` / `mod_meridian`。
- 非 shim 记录：`getStep` 不可达节点死循环、`CalHangUpTaskRewards:getRewards` 首次 nil、`Definition` 重置 `WEB_TIME=0`（需 `SetTime`）、`Definition.lua:666` 覆盖 `PopText`、领悟状态机只在私服 `client_fz`、EventSink `doViewEvent` 需真实 uiNode（UI-04 改用逐帧 snapshot）、scopes mixed 状态（`misc_extra_state.json` 账号键写 `jhserver` 根级）需探针/套件同时快照根级与角色 state。
