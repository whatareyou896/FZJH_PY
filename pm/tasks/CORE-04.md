# CORE-04 · 事件/协程底座（MainCoroutinePool / MessageCenter / addBlockAsyncFunc）

- 波次：W1　估时：2.5 人日　可选：False
- 依赖：CORE-02
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/60_bus.lua`
- `pc_client/shims/30_helper.lua`
- `pc_client/shims/00_env.lua`
- `pc_client/core/loader.py`
- `pc_client/core/loop.py`

- `pc_client/probes/bus/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- MainCoroutinePool 真实调度（resume/yield/等待条件）
- Game:addBlockAsyncFunc / MainControllLayer 相关钩子桩
- MessageCenter 广播
- Helper 缺口补齐（tableCover/getOnlyId/getRange 等）
- scheduler.lua(937行) 接入主循环

## 验收

- 3 层嵌套 coroutine.yield 的协程能跑完并回传结果
- while not done do coroutine.yield() end 语义被支持（Http.lua 模式）
- Helper 缺口有单测

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/bus/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 实现事件与协程底座：读 apk_official_decrypted/assets/src/app/extends/Http/Http.lua、BaseHttp.lua、src/app/MessageCenter.lua、src/app/controllers/scheduler.lua、pc_client 现有 bootstrap.lua，写 shims/60_bus.lua + core/loop.py。核心是 MainCoroutinePool 能真实 resume 协程：支持 `while isFinished == false do coroutine.yield() end`（HTTP 异步等待模式）、支持 Game:addBlockAsyncFunc 排队串行、支持 MessageCenter 广播、Helper 缺失方法补齐。验收 pc_client/probes/bus/run.py：嵌套 yield、条件等待、消息广播三组用例，退出码 0。只改 shims/60_bus.lua 与 core/loop.py。

## 收尾（照做）

1. `python pm/pm.py claim CORE-04 --agent <你的名字>`
2. 写 `pm/progress/CORE-04.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-04`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-04`
