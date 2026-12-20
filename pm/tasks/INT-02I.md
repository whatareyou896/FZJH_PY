# INT-02I · 回归套件补项：纳入 homeland（热修）

- 波次：W5　估时：0.2 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/run_tests.py`
- `pc_client/tests/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- pc_client/run_tests.py TESTS 补入 homeland（MOD-07，专属端口 7917，自启私服，preserve_state）→ 24 项
- pc_client/tests/test_report.md 更新为 24 项

## 验收

- run_tests.py 全量 24/24 PASS rc=0
- 跑完 7917/7900 均无残留、状态文件还原

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client/run_tests.py 的 TESTS 中补入 homeland 项：pc_client/probes/homeland/run.py（MOD-07；自启私服 127.0.0.1:7917，非 7900 —— 注意 needs_server 清理逻辑只匹配 7900 fz_boot_server，需确认 7917 进程由探针自身退出时关闭，并跑后校验端口已释放；preserve_state=True 保护 jhserver/data 状态）。重跑全量 24 项必须 PASS rc=0、更新 test_report.md、无残留私服/临时项/状态漂移。只改 pc_client/run_tests.py 与 pc_client/tests/**。

## 总头检视备注

- 2026-12-20 09:10 总头检视开卡（R11）：INT-02H 补了 biwu/challenge/activity 后，MOD-07 homeland 又被验收但仍在 run_tests 之外（20→23 项，无 homeland）。

## 收尾（照做）

1. `python pm/pm.py claim INT-02I --agent <你的名字>`
2. 写 `pm/progress/INT-02I.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-02I`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
