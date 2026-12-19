# ADR 0002 · 核心 Lua 运行时从 Lua 5.1 切换到 Lua 5.2（lupa.lua52）

- 日期：2026-12-19
- 状态：已采纳（CORE-04）
- 相关：`pc_client/core/loader.py`、`pc_client/shims/00_env.lua`、`pc_client/shims/60_bus.lua`

## 背景

项目初期用 `lupa.lua51`（Lua 5.1.5）跑原版 Lua。做 CORE-04 协程底座时发现：

- 原版 `third/coroutine/CoroutineStack.lua` 的 `push` 与 `third/async/AsyncFunction.lua` 的 `create`
  都用 **`xpcall(func, handler, ...)` 包裹协程函数体**，而函数体里大量 `coroutine.yield()`
  （`Game:addBlockAsyncFunc` 的阻塞协程、`AsyncFunction:await/finish`、`Http.lua` 的
  `while isFinished == false do coroutine.yield() end`）。
- 真机是 LuaJIT 2.x，支持 yield 跨 `pcall/xpcall/metamethod`；**标准 Lua 5.1 不支持**，会报
  `attempt to yield across metamethod/C-call boundary`（实测 lupa.lua51 同样报错）。
- 因此 Lua 5.1 下原版 `CoroutineStack` / `AsyncFunction` 无法原样工作；若自写替代品，也只是绕开局部，
  后续 HTTP / 战斗 / 挑战等原版代码里任何 `pcall(... yield ...)` 都会再踩雷。

## 备选

| 方案 | 结论 |
|---|---|
| 留在 Lua 5.1，自写可 yield 的 CoroutineStack + AsyncFunction | 只能修两个点，原版其它 pcall 内 yield 仍会炸；背离“直接复用原版 Lua”原则 |
| 升 Lua 5.3 / 5.4 | 支持 yield，但引入整数/浮点子类型：`tostring(1.0)=="1.0"`、`%d` 格式化差异，对 100 万行按 5.1/LuaJIT 写的代码是系统性风险 |
| **Lua 5.2（lupa.lua52）** | **支持 yield 跨 pcall/xpcall/metamethod（实测通过），仍是纯 double 数字模型（`tostring(1)=="1"`），语义与 5.1 最接近** |

## 决定

默认运行时改为 `lupa.lua52`（`loader.LUA_RUNTIME='52'`；设 `PC_LUA_RUNTIME=51` 可回退对照）。
在 `00_env.lua` 第 0 节补回 5.1 专有 API 垫片：

- `unpack = table.unpack`、`loadstring = load`、`math.mod = math.fmod`
- `table.maxn` / `table.getn`（后者随后被原版 TableProxy 覆盖）
- `setfenv`（函数形式替换 `_ENV` upvalue；level 形式仅返回 env，原版只有 PerformanceAnalysis.lua 用到且 DEBUG_MODE==1）、
  `getfenv`、`module`（最小实现，cocos json 旧文件用）
- `debug.traceback` 参数转置：5.2 起为 `(message [, level])`，原版 `Helper.lua:1596` 写的是
  `debug.traceback(3, msg)`（`(level, message)`，LuaJIT 容忍），转置为 `(msg, level)`

## 验证

- 既有全部回归在 Lua 5.2 下通过：
  `core/loader.py` 7/7 shim、14/14 全局；`lua_host.py` 输出与 5.1 基线**逐字节一致**；
  `role_host.py` 9/9（atk=580.4919479 等数值一致）；`probes/storage/run.py` PASS（跨子进程读档深度相等 + 属性一致）；
  `probes/cc/run.py` 41/41。
- 新能力：`probes/bus/run.py` 67/67 PASS —— 含 3 层嵌套 yield 回传结果、yield 跨 xpcall、
  Http.lua `while ... yield` 模式、嵌套 push 串行、addAsync/asyncCall、scheduler/MessageCenter/Helper。

## 后果 / 注意

- 新增代码不要依赖 5.1 专属 API；确需时在 `00_env.lua` 垫片里补并写进 `probes/bus/run.py`。
- 第三方/原版 Lua 若用 `setfenv(1, env)` 或依赖 `module()` 切换 chunk 环境，在 5.2 下只做了降级实现。
- `lupa.lua52` 在 lupa 2.9 内自带；跨机器部署需保证同一份 `D:/software/python/python`（含 lupa 2.9 + cryptography）。
