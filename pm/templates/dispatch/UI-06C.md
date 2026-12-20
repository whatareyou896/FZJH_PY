你是 fzjh Python 客户端重构项目的 ui-06c，只负责任务 UI-06C。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-06C.md（含总头检视备注）  3. pm/README.md §3 §4  4. pm/plans/UI-05-split.md 与打包入口 pc_client/packaging/main.py（只读）
硬约束:
- 只能改 UI-06C 的 owned_paths（pc_client/core/e2e_gui.py、pc_client/run_tests.py、pc_client/tests/**）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；开工前确认无 .fzjh_suite.lock 与残留 fz_boot_server；并行期间只跑自己的单探针，不要并发跑全量套件。
- 网络只连 127.0.0.1:7900，socket 守卫正面测官方 IP 拦截；涉及 jhserver 状态快照+finally 还原；offscreen 测试；输出 RESULT: PASS、rc=0、两轮一致。
- 依赖：UI-06A, UI-06B。本卡目标：阶段1（让 PC 客户端真正可玩）——阶段1·GUI 点击流 E2E + 回归第 29 项
任务摘要：阶段 1 第三张卡（依赖 UI-06A、UI-06B 验收后）。新增 pc_client/core/e2e_gui.py：在 offscreen 下用 QTest/Qt 事件驱动真实 GUI 点击流（不是直接调 python API 绕过界面）：launcher/ensure 私服 7900 → GameHost 登录建角 → MainWindow 显示且 HUD 为真实角色 → 任务面板接/交 → 地图移动/挂机计时 60s → 商店购买扣款入包 → 战斗入口（FightRunner/FightPanel 至少 1 场）→ 存档上传 upload_user_file_3 → 销毁并重建 GameHost 下载存档 → 核对 money/items/skills 一致；状态快照+finally 还原、socket 守卫仅 127.0.0.1、只连 7900（参考 core/e2e.py 与 probes/ui/run.py 的 offscreen 写法）。在 pc_client/run_tests.py 的 TESTS 增 e2e_gui（第 29 项，timeout 充足，preserve_state=True / 端口管理参考 e2e 项），更新 tests/test_report.md。只改 owned_paths 3 个文件。自检 D:/software/python/python pc_client/core/e2e_gui.py（另跑 run_tests.py 确认 29/29）。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-06C --agent ui-06c
2) 干活+自测；进度写进 pm/progress/UI-06C.md
3) D:/software/python/python pm/pm.py submit UI-06C
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
