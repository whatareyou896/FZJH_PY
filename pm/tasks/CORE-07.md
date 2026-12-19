# CORE-07 · 日志 / 异常 / 录制回放 / 测试夹具

- 波次：W2　估时：1.5 人日　可选：False
- 依赖：CORE-06
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/core/replay.py`
- `pc_client/fixtures/**`

- `pc_client/probes/replay/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 接口响应录制成 fixture，可离线回放跑单测
- 统一未定义全局告警 + 汇总
- LogSystem/MainLogSystem 落文件

## 验收

- 断网情况下用 fixture 回放能完成启动链（不依赖私服进程）
- fixture 数量 >= 启动链所需接口数

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/replay/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 写 core/replay.py：录制/回放模式——录制时把每个 HTTP 响应存到 pc_client/fixtures/<seq>_<endpoint>.json，回放时 cc.XMLHttpRequest shim 直接从 fixture 取响应。并提供 LogSystem/MainLogSystem 输出到 pc_client/logs/。验收 pc_client/probes/replay/run.py：先录制一遍启动链，再在无网络模式回放跑通同一路径，退出码 0。只改 core/replay.py 与 fixtures/。

## 收尾（照做）

1. `python pm/pm.py claim CORE-07 --agent <你的名字>`
2. 写 `pm/progress/CORE-07.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-07`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-07`
