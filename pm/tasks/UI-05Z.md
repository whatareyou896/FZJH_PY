# UI-05Z · UI-05Z 长尾聚合收口（--panels all + 导出 + 回归 28 项）

- 波次：W6+　估时：1.0 人日　可选：True
- 依赖：UI-05A, UI-05B, UI-05C, UI-05D, UI-05E, UI-05F, UI-05G, UI-05H
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/ui/run.py`
- `pc_client/ui/panels/__init__.py`
- `pc_client/run_tests.py`
- `pc_client/tests/**`
- `pc_client/probes/ui/lt_a_cultivation.py`
- `pc_client/probes/ui/lt_d_challenge.py`
- `pc_client/build_exe.py`
- `pc_client/README.md`
- `pc_client/shims/README.md`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- probes/ui/run.py --panels all：逐个真实执行 UI-01 默认 + UI-02(A) + UI-03(B) + lt_a..lt_h 八个探针（子进程/导入皆可），汇总报告含各卡项数（A26/B36/C39/D27 + E/F/G/H 实际项数），默认无参保持 UI-01 原检查不回归
- ui/panels/__init__.py 导出全部新 panel 与分组常量
- run_tests.py TESTS +ui_panels_all（27→28 项）+ tests/test_report.md 更新
- P2② 弱断言修补：lt_a_cultivation.py 恒真 [辅助]（ActiveSkillPracticeModel ~=nil / realm>=0）改真实校验或 aux() 不计失败；lt_d_challenge.py getRoom 由 ok and r~=nil 改为校验返回房间 id/字段
- P2① dist 重建：重跑 build_exe.py 重建 dist（源码 INT-05 已去硬编码路径），smoke.py 10 项 PASS 且 dist 内 bootstrap.lua:19 / 00_env.lua:114 不再含 E:/PythonProject；输出带 source commit 标记（build_exe.py 可加）
- 收口文档：pc_client/README.md / pc_client/shims/README.md 更新到终态（回归 28 项、done 50/51、UI-05Z done、UI-05 母卡收尾说明、0 PENDING、dist 重建），防 R25 文档漂移

## 验收

- probes/ui/run.py --panels all rc=0 且逐组列出项数、汇总 PASS；默认无参/--panels A/--panels B 不回归
- run_tests.py 全量 28/28 PASS rc=0（含 ui_panels_all）
- grep 检查：dist 内无 E:/PythonProject 默认路径；lt_a/lt_d 无恒真主断言；panels/__init__.py 可 import 全部新 panel
- README/shims README 无旧数字（grep "27 项|28 项|44 done|待领取" 与终态一致）；风险 R25 关闭建议写入进度卡

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/run.py --panels all`

## 给这个 agent 的指令

聚合收口卡（依赖 UI-05A..H 全 done）。① pc_client/probes/ui/run.py 增 --panels all：逐个真实执行 UI-01 默认 + UI-02(A) + UI-03(B) + lt_a..lt_h 八组探针并汇总各组项数（A26/B36/C39/D27 + E/F/G/H 实际项数），默认无参分支保持 UI-01 原检查不动；② panels/__init__.py 导出全部新 panel 与分组常量；③ run_tests.py TESTS 增加 ui_panels_all（27→28 项，超时给足），更新 test_report.md；④ QA 审计 1200 P2②：修 probes/ui/lt_a_cultivation.py 的恒真 [辅助]（ActiveSkillPracticeModel ~=nil、realm>=0）与 lt_d_challenge.py getRoom 的 ok and r~=nil 弱断言，改为真实字段校验或 aux() 不计失败（不得削弱原有真实主断言）；⑤ QA 审计 1200 P2①：重跑 pc_client/build_exe.py 重建 dist（当前 dist 建于 10:20，含 INT-05 已删的硬编码路径），smoke.py 10 项 PASS，确认 dist 内 bootstrap.lua:19 与 _internal/shims/00_env.lua:114 不再含 E:/PythonProject；可在 build_exe.py 输出 source commit hash 标记。只改 owned_paths 内文件。 ⑥ 文档收口：把 pc_client/README.md、pc_client/shims/README.md 同步到终态（回归 27→28 项含 ui_panels_all、done 50/51、UI-05Z done、UI-05 母卡收尾、0 PENDING），避免再次漂移（R25）。

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 聚合收口卡（pm/plans/UI-05-split.md），依赖 A–H 全部 done；改 run.py/__init__.py/run_tests.py 的共享面只由本卡负责。
- 2026-12-20 12:20 QA 审计（1200）硬要求：--panels all 必须逐个真实执行 lt_a..h 八探针（非仅检查面板可打开）；run_tests 28 项；顺带修 P2② 弱断言 + P2① dist 重建；不碰他人面板内部逻辑。
- 2026-12-20 13:00 总头：E/F/G/H + DOC-04 已于 12:55 验收 done；Z 解锁并扩权 +pc_client/README.md、shims/README.md 做终态文档收口（防 R25 再发）。

## 收尾（照做）

1. `python pm/pm.py claim UI-05Z --agent <你的名字>`
2. 写 `pm/progress/UI-05Z.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05Z`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
