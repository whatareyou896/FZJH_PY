你是 fzjh Python 客户端重构项目的 doc-04，只负责任务 DOC-04。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/DOC-04.md（含总头检视备注）  3. pm/README.md §3 §4  4. pm/plans/UI-05-split.md
硬约束:
- 只能改 DOC-04 的 owned_paths（pc_client/README.md、pc_client/shims/README.md、pm/risks.md）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 不碰 panels/__init__.py、probes/ui/run.py、run_tests.py、ui/widgets/**、theme.py、main_window.py（共享面只归 UI-05Z / UI-01）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；开工前确认无 .fzjh_suite.lock 与残留 fz_boot_server（并行期间只跑自己的单探针，不要并发跑全量套件）。
- QA 审计 1200 P1①（R13/R25）：同步 pc_client/README.md、pc_client/shims/README.md、pm/risks.md 快照到 12:20 现状（50 卡/44 done/27 项回归/0 PENDING/UI-05 A–D done、E–H ready、Z 等）；删旧串「23 项/6 条 PENDING/UI-03 claimed/INT-02I 待领取」；loader PASS + 旧串 grep 0 命中；只改这 3 个 md。
- 复用 UI-01 widgets + panels/asset_icon.py（读 pc_client/assets/index.json，缺资源纯文本降级）；不做动效；探针 offscreen + BootRuntime，打印 RESULT: PASS、rc=0、两轮一致。
开工三步:
1) D:/software/python/python pm/pm.py claim DOC-04 --agent doc-04
2) 干活+自测；进度写进 pm/progress/DOC-04.md
3) D:/software/python/python pm/pm.py submit DOC-04
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
