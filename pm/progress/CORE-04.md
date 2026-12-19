# 进度卡 · CORE-04 · 事件/协程底座（MainCoroutinePool / MessageCenter / addBlockAsyncFunc）+ Helper 并入

- agent: core　状态: 完成
- 相关文件：`shims/60_bus.lua`（重写）、`shims/30_helper.lua`（重写）、`core/loop.py`（新）、`core/loader.py`、`shims/00_env.lua`、`probes/bus/run.py`（新）

## 做了什么

1. **运行时切换 Lua 5.1 → Lua 5.2（lupa.lua52）**：原版 `third/coroutine/CoroutineStack.lua` 与
   `third/async/AsyncFunction.lua` 都在 `xpcall` 包裹的函数体里 `coroutine.yield()`（真机 LuaJIT 语义）；
   标准 Lua 5.1 会报 `attempt to yield across metamethod/C-call boundary`，5.2+ 才支持 yield 跨
   pcall/xpcall/metamethod（且保持 double 模型 `tostring(1.0)=="1"`；不选 5.3+ 以免整数/浮点分叉）。
   `loader.py` 默认 lua52（`PC_LUA_RUNTIME=51` 可回退对照）；`00_env.lua` 第 0 节补 5.1 专有 API：
   `unpack / loadstring / math.mod / table.maxn / table.getn / setfenv / getfenv / module`，
   并把 `debug.traceback(level, msg)`（原版 Helper.lua:1596 写法）转置为 5.2 的 `(msg, level)`。
2. **30_helper.lua 并入原版 app.Helper（2176 行 / 84 个方法）**：`Helper = require("app.Helper")`，
   不再保留手写子集；原版顶层 `require("third.tableProxy.TableProxy")` 同时启用原版 pairs/ipairs/
   table.insert/remove/getn/clone/createSafeTable（与真机一致）。仅 4 处无头补丁：
   P1 `isNan` 数值语义（lupa 下 `tostring(0/0)=="-nan(ind)"`、`1/0=="inf"` 原字符串判断漏）；
   P2 补 `Helper:mathCeil/mathRound`；P3 全局别名 mathFloor/mathCeil/mathRound/getRange；
   P4 `Helper:getValueFromScript` 小写别名。
3. **60_bus.lua 真实化**：`socket.gettime`（优先宿主 `PC_WALLTIME` = time.time）/
   原版 `MainCoroutinePool` / `BlockCoroutinPool` / `CoroutineStack` / `MessageCenter`；
   `Game` 钩子桩（addBlockAsyncFunc→CoroutineStack:push、setLogicLoop/setRenderLoop、
   schedule/unschedule/unscheduleAll 走 app.controllers.scheduler、setTime/getTime）；
   `MainControllLayer` 最小钩子（pauseUpdate/resumeUpdate/isUpdate/getLayer…）；
   `_PC_BUS.step(dt)` 复刻 `Game:load` 每帧回调：`_PC_CC.tick(dt)` → `CoroutineStack:resume()`
   占用则跳过逻辑循环、否则 `Game.__logicLoop` 或默认 `MainCoroutinePool:update + BlockCoroutinPool:update`
   → `Game.__renderLoop`；提供 stats/reset/pending/errors。
4. **core/loop.py**：`MainLoop(L)` Python 控制面（同 CCRuntime 风格）：tick/step/run_for/run_until/drain、
   add_block/add_coroutine/add_async、set_logic_loop/set_render_loop、count/pool_count/pending/stats/errors/reset、`cc` 访问器。
5. **probes/bus/run.py**：67 项自检 PASS（见下）。

## 怎么跑

- `D:/software/python/python pc_client/probes/bus/run.py` → 通过 67 项，失败 0 项，RESULT: PASS（约 17s；含抽样 30 models 30/30）
- `D:/software/python/python pc_client/core/loop.py` → RESULT: PASS
- 全套回归：`core/loader.py`（7/7 shim, 14/14 全局）、`lua_host.py` 与重构前基线逐字节一致、
  `role_host.py` 9/9、`probes/storage/run.py` PASS、`probes/cc/run.py` 41/41。

## 未决 / 交给下游

- CORE-03（third.* 其余库）、CORE-05（50_net）：Http 层走 `MainCoroutinePool:addAsync` / `AsyncFunction`，
  现在语义已与真机一致（yield 跨 xpcall），可直接用。
- CORE-06（boot）：`Game` 目前是钩子桩；加载原版 `app.models.game.Game` 后整体替换即可（字段名一致：
  `__logicLoop/__renderLoop/__schedulerHandleList`）。`Definition.lua` 里的 `GetColorList` 等全局仍需 Loader 期补齐。
- 原版 `CoroutineStack:resume` 完成的那一帧仍返回 true（占用逻辑帧），与原版逐行一致。

## 全量数据回填（`probes/bus/run.py --full`，2026-12-19）

- 抽样 30 个 models → **30/30**（17.5s）；全量 846 个 `app.models.*` 逐模块独立运行时 require → **804/846 = 95.0%**（578.5s）；自检 67/67 PASS。
- 较 CORE-02 的 780/846（92.2%）提升 24 个，来自原版 Helper 并入。余下 42 个失败归因（均非 CORE-04 范围）：
  - `Game` 钩子桩缺 `isTesting/getChannelId`（LiLian/FuBenClient/GameChannelContext，7+ 个）→ CORE-06 加载原版 `Game` 后消失；
  - Loader 期全局缺口：`Decorator`（9）、`OperationFactory`（4）、`Task`（3）、`AttrName`（1）、`GameConst`（1）→ CORE-06；
  - `require("Layer/PartUI/PartUI.lua")`（5）、`app.views.layer.DebugLayer.DebugHelper`（4）→ 视图层，后续 UI/boot；
  - `require("socket")` 未注册 `package.loaded["socket"]`（4）→ CORE-03/05 补（60_bus 只挂全局 `socket`）。
- 原始输出：`/tmp/bus_full.txt`。
