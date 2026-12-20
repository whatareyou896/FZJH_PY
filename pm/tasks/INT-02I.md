# INT-02I · 回归套件补项：纳入 homeland + ui --panels B（热修）

- 波次：W5　估时：0.3 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/run_tests.py`
- `pc_client/tests/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- pc_client/run_tests.py TESTS 补入 homeland（MOD-07，专属端口 7917，自启私服，preserve_state）与 ui_panels_b（UI-03，pc_client/probes/ui/run.py --panels B）→ 25 项
- pc_client/tests/test_report.md 更新为 25 项

## 验收

- run_tests.py 全量 25/25 PASS rc=0
- 跑完 7917/7900 均无残留、状态文件还原、默认 ui / ui_panels_a 不回归

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client/run_tests.py 的 TESTS 中补入两项：① homeland：pc_client/probes/homeland/run.py（MOD-07；自启私服 127.0.0.1:7917，非 7900 —— needs_server 清理逻辑只匹配 7900 fz_boot_server，需确认 7917 进程由探针退出关闭并校验端口释放；preserve_state=True）；② ui_panels_b：pc_client/probes/ui/run.py --panels B（UI-03，46 项，offscreen，无需私服）。重跑全量 25 项必须 PASS rc=0、更新 pc_client/tests/test_report.md、无残留私服/临时项/状态漂移，默认 ui 与 ui_panels_a 不回归。只改 pc_client/run_tests.py 与 pc_client/tests/**。

## 总头检视备注

- 2026-12-20 09:10 总头检视开卡（R11）：INT-02H 补了 biwu/challenge/activity 后，MOD-07 homeland 又被验收但仍在 run_tests 之外（20→23 项，无 homeland）。
- 2026-12-20 09:28 总头：UI-03 验收后补充 —— --panels B（46 项）同样不在 run_tests，纳入本卡；估时 0.2→0.3g。

## 收尾（照做）

1. `python pm/pm.py claim INT-02I --agent <你的名字>`
2. 写 `pm/progress/INT-02I.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-02I`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
