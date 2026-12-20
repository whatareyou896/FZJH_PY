# UI-05Z · UI-05Z 长尾聚合收口（--panels all + 导出 + 回归 28 项）

- 波次：W6+　估时：1.0 人日　可选：True
- 依赖：UI-05A, UI-05B, UI-05C, UI-05D, UI-05E, UI-05F, UI-05G, UI-05H
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/ui/run.py`
- `pc_client/ui/panels/__init__.py`
- `pc_client/run_tests.py`
- `pc_client/tests/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- --panels all 汇总全部组 PASS（默认无参不回归）
- panels/__init__.py 导出全部新 panel
- run_tests.py 28 项（+ui_panels_all）

## 验收

- probes/ui/run.py --panels all rc=0 RESULT: PASS
- run_tests.py 全量 28/28 PASS rc=0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/run.py --panels all`

## 给这个 agent 的指令

聚合卡：待 UI-05A..H 全部 done 后，改 pc_client/probes/ui/run.py 新增 --panels all 分支：依次跑 UI-01 默认检查 + UI-02(A) + UI-03(B) + 逐个调用/导入各 lt_*.py（或对应 panels 检查）汇总为一份报告，默认无参分支保持 UI-01 原检查不动；在 pc_client/ui/panels/__init__.py 导出全部新 panel 与分组常量；在 pc_client/run_tests.py TESTS 增加 ui_panels_all 项（27→28 项，超时给足），更新 tests/test_report.md；不修改他人面板内部逻辑，仅聚合与导出。verify=D:/software/python/python pc_client/probes/ui/run.py --panels all。

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 聚合收口卡（pm/plans/UI-05-split.md），依赖 A–H 全部 done；改 run.py/__init__.py/run_tests.py 的共享面只由本卡负责。

## 收尾（照做）

1. `python pm/pm.py claim UI-05Z --agent <你的名字>`
2. 写 `pm/progress/UI-05Z.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05Z`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
