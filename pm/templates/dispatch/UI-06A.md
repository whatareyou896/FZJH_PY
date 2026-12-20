你是 fzjh Python 客户端重构项目的 ui-06a，只负责任务 UI-06A。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-06A.md（含总头检视备注）  3. pm/README.md §3 §4  4. pm/plans/UI-05-split.md 与打包入口 pc_client/packaging/main.py（只读）
硬约束:
- 只能改 UI-06A 的 owned_paths（pc_client/ui/game_host.py、pc_client/packaging/main.py、pc_client/packaging/launcher.py、pc_client/build_exe.py、pc_client/probes/ui/lt_gui_boot.py、pc_client/ui/panels/login_panel.py）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；开工前确认无 .fzjh_suite.lock 与残留 fz_boot_server；并行期间只跑自己的单探针，不要并发跑全量套件。
- 网络只连 127.0.0.1:7900，socket 守卫正面测官方 IP 拦截；涉及 jhserver 状态快照+finally 还原；offscreen 测试；输出 RESULT: PASS、rc=0、两轮一致。
- 依赖：无。本卡目标：阶段1（让 PC 客户端真正可玩）——阶段1·GameHost 宿主 + 入口切 BootRuntime/登录链 + 私服启停
任务摘要：阶段 1 第一张卡（最终目标：让 PC 客户端真正可玩）。现状见打包入口 pc_client/packaging/main.py：用 role_host.RoleHost() 固定最小档（测试侠客），无网络无登录、0 接线；core/boot.py 的 BootRuntime + core/net.py + core/e2e.py 已证明 7900 私服全链路可行。在 E:/PythonProject/fzjh_re/pc_client 新建 ui/game_host.py：GameHost(assets=None, saves_dir=None, net_root="http://127.0.0.1:7900/")，提供 start()/login_or_create()/refresh_all()/call etc.，内部用 BootRuntime（assemble→handshake→startup_gate→create_role→download_role/本地档→load_role），把 role 包装成 RoleHandle（参考 role_host.py 的 RoleHandle 或自己封装）；网络调用遵守既有约定（只连 127.0.0.1），socket 守卫白名单仅本机；状态可还原。新建 packaging/launcher.py：ensure_server()/stop()——若 7900 已开则复用不杀；否则在 ROOT/jhserver 或 exe 同级 jhserver 找 fz_boot_server.py 用 sys.executable 拉起 --port 7900 --no-relay --no-snapshot 并等端口 ≤30s，atexit/finally 只停自己拉的进程；找不到时抛出可读错误（UI 弹提示不静默）。改 packaging/main.py：用 GameHost 替换 RoleHost（保留 --smoke，smoke 检查项升级为含 GameHost/登录/HUD真实角色/13 面板注册），并在创建窗口后 try: from ui.panel_wiring import wire_all; wire_all(win, host)（模块暂缺则跳过）；同步 login_panel.py 提供 set_status/信号接 host。改 build_exe.py：让 dist 同级带最小 jhserver 运行集（fz_boot_server.py/fz_*.py/fz_api/boot_templates 等运行必需文件，排除 client_fz/client_ink 大目录；或将 fz_boot_server 打成 FZJHServer.exe）供 launcher 定位；README 写明运行方式。新增 pc_client/probes/ui/lt_gui_boot.py（offscreen，TemporaryDirectory saves，先用 launcher 起/复用 7900，构造 GameHost→登录建角→断言真实角色 atk/name 回填窗口 HUD、13 面板挂载、退出释放端口/状态还原，两轮一致 RESULT: PASS）。只改 owned_paths 6 个文件；不要动 cores/shims/其它面板。自检：D:/software/python/python pc_client/probes/ui/lt_gui_boot.py。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-06A --agent ui-06a
2) 干活+自测；进度写进 pm/progress/UI-06A.md
3) D:/software/python/python pm/pm.py submit UI-06A
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
