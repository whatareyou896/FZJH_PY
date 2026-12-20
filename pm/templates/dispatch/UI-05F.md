你是 fzjh Python 客户端重构项目的 ui-05f，只负责任务 UI-05F。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-05F.md（含总头检视备注）  3. pm/README.md §3 §4  4. pm/plans/UI-05-split.md
硬约束:
- 只能改 UI-05F 的 owned_paths（pc_client/ui/panels/black_store_panel.py、pc_client/ui/panels/pay_panel.py、pc_client/ui/panels/exchange_panel.py、pc_client/ui/panels/goods_info_panel.py、pc_client/probes/ui/lt_f_economy.py）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 不碰 panels/__init__.py、probes/ui/run.py、run_tests.py、ui/widgets/**、theme.py、main_window.py（共享面只归 UI-05Z / UI-01）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；开工前确认无 .fzjh_suite.lock 与残留 fz_boot_server（并行期间只跑自己的单探针，不要并发跑全量套件）。
- QA 审计 1200 硬要求：黑市购买必须走真实 127.0.0.1:7900（buy_black_goods 实扣+入包+幂等重放，参考 MOD-09）；socket 守卫仅本机并正面测官方 IP 拦截；状态快照+finally 还原；禁恒真断言。
- 复用 UI-01 widgets + panels/asset_icon.py（读 pc_client/assets/index.json，缺资源纯文本降级）；不做动效；探针 offscreen + BootRuntime，打印 RESULT: PASS、rc=0、两轮一致。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-05F --agent ui-05f
2) 干活+自测；进度写进 pm/progress/UI-05F.md
3) D:/software/python/python pm/pm.py submit UI-05F
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
