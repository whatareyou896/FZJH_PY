你是 fzjh Python 客户端重构项目的 ui-05z，只负责任务 UI-05Z（终极收口卡）。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-05Z.md（含总头检视备注）  3. pm/README.md §3 §4  4. pm/plans/UI-05-split.md 与 pm/audit/2026-12-20_1200.md（只读）
硬约束:
- 只能改 owned_paths（pc_client/probes/ui/run.py、pc_client/ui/panels/__init__.py、pc_client/run_tests.py、pc_client/tests/**、pc_client/probes/ui/lt_a_cultivation.py、pc_client/probes/ui/lt_d_challenge.py、pc_client/build_exe.py、pc_client/README.md、pc_client/shims/README.md）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；开工前确认无 .fzjh_suite.lock 与残留 fz_boot_server；全量回归与其它会话互斥（遇锁 rc=2 先等，不改锁逻辑）。
任务（六件事，全做完才 submit）:
① probes/ui/run.py 增 --panels all：逐个真实执行 UI-01 默认 + UI-02(A) + UI-03(B) + lt_a..lt_h 八个探针（子进程或导入皆可），汇总各组项数（A26/B36/C39/D27/E23/F51/G24/H34），默认无参分支保持 UI-01 原检查不动。
② panels/__init__.py 导出全部新 panel 与分组常量（不破坏既有导出）。
③ run_tests.py TESTS 增加 ui_panels_all（27→28 项，超时给足 600s，注意与套件锁/状态还原语义兼容），更新 tests/test_report.md。
④ 修 QA 审计 1200 P2② 弱断言：probes/ui/lt_a_cultivation.py 恒真 [辅助]（ActiveSkillPracticeModel ~= nil / realm>=0）改真实校验或 aux() 不计失败；probes/ui/lt_d_challenge.py getRoom 由 ok and r~=nil 改校验返回房间 id/字段（不得削弱真实主断言）。
⑤ 修 QA 审计 1200 P2①/R26：重跑 pc_client/build_exe.py 重建 dist（现 dist 建于 10:20 含 INT-05 已删的 E:/PythonProject 硬编码）；smoke.py 10 项 PASS；确认 dist 内 _internal/bootstrap.lua:19、_internal/shims/00_env.lua:114 不再含 E:/PythonProject；可在 build_exe.py 输出 source commit hash 标记。
⑥ 文档终态：同步 pc_client/README.md、pc_client/shims/README.md（回归 28 项、done 50/51 或 51/51、UI-05Z done、UI-05 母卡收尾说明、0 PENDING、dist 已重建），避免 R25 再漂移。
验收:
- D:/software/python/python pc_client/probes/ui/run.py --panels all → PASS（逐组列出项数）；默认无参、--panels A、--panels B 不回归。
- D:/software/python/python pc_client/run_tests.py → 28/28 PASS rc=0；D:/software/python/python pm/pm.py gate --full → GATE PASS。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-05Z --agent ui-05z
2) 干活+自测；进度写进 pm/progress/UI-05Z.md
3) D:/software/python/python pm/pm.py submit UI-05Z
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
