你是 fzjh Python 客户端重构项目的 ui-05j，只负责任务 UI-05J。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-05J.md（含总头检视备注）  3. pm/README.md §3 §4  4. 相关源码（只读）
硬约束:
- 只能改 owned_paths（pc_client/probes/ui/lt_c_pvp.py）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；确认无 .fzjh_suite.lock 与残留 fz_boot_server；并行期只跑单探针，不并发全量套件。
- 依赖：无。网络只连 127.0.0.1:7900；涉及 jhserver 状态快照+finally 还原；offscreen；RESULT: PASS、rc=0、两轮一致。
任务：在 E:/PythonProject/fzjh_re/pc_client/probes/ui/lt_c_pvp.py 修状态路径敏感 bug：现象=运行 packaging/main.py --smoke 或任何 create_role 后（jhserver account_archive_state.json active=1 且存在 active_role.json/roles/<roleId>/），服务端把 lunjian_records 等写入 active role 的 state 目录，而探针仍读写 roles/legacy/state/biwu_state.json，导致「服务端 biwu_state.lunjian_records 计数 +1」断言失败。改法：在探针内实现 _resolve_role_state_dir()：读 jhserver/data/users/<uid>/account_archive_state.json → active 为真且有 slots[0].roleId 时返回 roles/<roleId>/state，否则 roles/legacy/state（兼容旧基线）；所有 biwu_state/misc_extra_state 的读/写/快照/还原都走该解析；快照含 active_role.json 与目标 state 文件（新建即清，finally 还原）。验收：① 基线（当前已还原）lt_c_pvp PASS；② 先跑一次 QT_QPA_PLATFORM=offscreen D:/software/python/python pc_client/packaging/main.py --smoke（制造 active role）再跑 lt_c_pvp 必 PASS（注意：main.py --smoke 会起 7900 并建角，跑完你探针内需还原你动过的状态，但 active role 目录可能由 smoke 留下——可在验收说明里列出清理步骤）；③ 两轮一致。只改该 1 个文件。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-05J --agent ui-05j
2) 干活+自测；进度写进 pm/progress/UI-05J.md
3) D:/software/python/python pm/pm.py submit UI-05J
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
