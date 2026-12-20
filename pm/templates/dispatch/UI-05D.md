你是 fzjh Python 客户端重构项目的 ui-05d，只负责任务 UI-05D。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography 已装）
先读（按顺序，别跳）:
1. pm/HANDOFF.md
2. pm/tasks/UI-05D.md
3. pm/README.md 的 §3 §4
4. pm/plans/UI-05-split.md（拆卡方案，只读）
硬约束:
- 只能改 UI-05D 的 owned_paths（pc_client/ui/panels/challenge_map_panel.py、pc_client/ui/panels/dream_panel.py、pc_client/ui/panels/inherit_panel.py、pc_client/ui/panels/teacher_build_panel.py、pc_client/ui/panels/exam_panel.py、pc_client/probes/ui/lt_d_challenge.py）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读。
- 不要改公共 shim（pc_client/shims/*.lua）——缺口写 pc_client/shims/requests/<module>.lua。
- 不要碰 panels/__init__.py、probes/ui/run.py、run_tests.py、ui/widgets/**、theme.py、main_window.py（共享面只归 UI-05Z / UI-01）。
- 解释器只用 D:/software/python/python；Lua 运行时 Lua 5.2，模块走真实 require。
- 开工前三件事：确认无 .fzjh_suite.lock 与残留 fz_boot_server（有就先等/只跑单探针子集，别抢全量套件）；读 pm/plans/UI-05-split.md 的组内屏清单；只用本卡新增的 panel 文件 + 探针。
- 复用 UI-01 widgets 与 panels/asset_icon.py（读 pc_client/assets/index.json，缺资源纯文本降级）；不做动效；探针 offscreen、BootRuntime 装配，每屏 ≥3 断言（能打开 / 读原版数据 / 核心按钮产生真实模型可观测变化，grep 只作 [辅助]），两轮一致，打印 RESULT: PASS。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-05D --agent ui-05d
2) 干活 + 自测；进度写进 pm/progress/UI-05D.md
3) D:/software/python/python pm/pm.py submit UI-05D
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
