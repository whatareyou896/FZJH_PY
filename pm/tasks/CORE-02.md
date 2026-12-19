# CORE-02 · cc.* 无头核心桩 + 调度器 + UI 静默开关

- 波次：W1　估时：4 人日　可选：False
- 依赖：CORE-00
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/10_cc.lua`
- `pc_client/core/cc_runtime.py`

- `pc_client/probes/cc/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- cc.Director/Scheduler/schedule/unschedule/performWithDelay 真实 tick
- cc.Node/Layer/Scene/Sprite/Widget 哑对象（可 addChild、可注册回调、不渲染）
- 显示/文件/音频/枚举/KeyCode 等常量与空实现
- UIControl 静默开关（可关闭全部 UI 副作用并收集监听）

## 验收

- 任一 models/*.lua 可 require 不报错（随机抽 30 个）
- schedule 回调能按 tick 触发 10 次
- 静默模式下 Layer:create() 返回可挂监听的对象且不抛错

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/cc/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 实现 Cocos 无头 shim：依据 apk_official_decrypted/assets/src 与 res 中对 cc./ccui./ccexp./display./device. 的引用（约 1169 个符号，头部约 150 个占 80%），写 shims/10_cc.lua + core/cc_runtime.py。要求 Director/Scheduler 真实按帧 tick（schedule/unschedule/performWithDelay/scheduleScriptFunc），Node/Layer/Scene/Sprite/Widget 等为可注册监听的哑对象（addChild/removeFromParent/retain/release/setPosition/runAction 等 no-op 返回 self），display/FileUtils/SimpleAudioEngine/KeyCode 常量齐备，并提供"UI 静默开关"让逻辑层 init 里对 UI 的调用全部无害。参考 pc_client/shims 现有写法，Lua 必须是 5.1。验收跑 pc_client/probes/cc/run.py：抽 30 个 models 文件 require 不报错 + tick 测试。只改 shims/10_cc.lua 与 core/cc_runtime.py。

## 收尾（照做）

1. `python pm/pm.py claim CORE-02 --agent <你的名字>`
2. 写 `pm/progress/CORE-02.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-02`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-02`
