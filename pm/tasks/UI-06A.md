# UI-06A · 阶段1·GameHost 宿主 + 入口切 BootRuntime/登录链 + 私服启停

- 波次：W7　估时：1.0 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/game_host.py`
- `pc_client/packaging/main.py`
- `pc_client/packaging/launcher.py`
- `pc_client/build_exe.py`
- `pc_client/probes/ui/lt_gui_boot.py`
- `pc_client/ui/panels/login_panel.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- ui/game_host.py：GameHost 封装 BootRuntime 装配→握手→启动闸门→create_role/登录→download_user_file_2→loadRole；暴露 role_handle/role/L/net、call_lua、refresh_all、跨线程回主线程回调；无网络时本地档降级并有明确状态
- packaging/launcher.py：私服生命周期（检测 127.0.0.1:7900，空闲则定位 ROOT/jhserver/fz_boot_server.py 或 exe 同级 jhserver/，子进程起 --port 7900 --no-relay --no-snapshot，等端口；退出终止自己拉起的进程；找不到时明确提示）
- packaging/main.py：入口从 RoleHost 最小档切换到 GameHost（真实登录/建角→真实 Role 回填 HUD/属性/背包）；保留 --smoke 并升级其自检项；预留可选调用 ui.panel_wiring.wire_all(win, host)（模块不存在时跳过）
- ui/panels/login_panel.py：接真实登录/建角信号与状态回填（网络由 host 执行）
- build_exe.py：dist 随包可用的私服启动方式（随包复制 jhserver 最小运行集或构建 FZJHServer.exe；暂不可行则保证启动提示明确可操作）

## 验收

- lt_gui_boot.py rc=0 RESULT: PASS：offscreen 起私服→握手→建角/登录→loadRole→HUD 显示真实角色 atk/name；退出释放 7900；两轮一致；socket 守卫仅 127.0.0.1
- packaging/main.py --smoke offscreen rc=0（重打包后冻结 exe --smoke 同样 PASS）
- 不回归：run_tests.py --only ui ui_panels_a ui_panels_b ui_fight_demo core_loader PASS

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_gui_boot.py`

## 给这个 agent 的指令

阶段 1 第一张卡（最终目标：让 PC 客户端真正可玩）。现状见打包入口 pc_client/packaging/main.py：用 role_host.RoleHost() 固定最小档（测试侠客），无网络无登录、0 接线；core/boot.py 的 BootRuntime + core/net.py + core/e2e.py 已证明 7900 私服全链路可行。在 E:/PythonProject/fzjh_re/pc_client 新建 ui/game_host.py：GameHost(assets=None, saves_dir=None, net_root="http://127.0.0.1:7900/")，提供 start()/login_or_create()/refresh_all()/call etc.，内部用 BootRuntime（assemble→handshake→startup_gate→create_role→download_role/本地档→load_role），把 role 包装成 RoleHandle（参考 role_host.py 的 RoleHandle 或自己封装）；网络调用遵守既有约定（只连 127.0.0.1），socket 守卫白名单仅本机；状态可还原。新建 packaging/launcher.py：ensure_server()/stop()——若 7900 已开则复用不杀；否则在 ROOT/jhserver 或 exe 同级 jhserver 找 fz_boot_server.py 用 sys.executable 拉起 --port 7900 --no-relay --no-snapshot 并等端口 ≤30s，atexit/finally 只停自己拉的进程；找不到时抛出可读错误（UI 弹提示不静默）。改 packaging/main.py：用 GameHost 替换 RoleHost（保留 --smoke，smoke 检查项升级为含 GameHost/登录/HUD真实角色/13 面板注册），并在创建窗口后 try: from ui.panel_wiring import wire_all; wire_all(win, host)（模块暂缺则跳过）；同步 login_panel.py 提供 set_status/信号接 host。改 build_exe.py：让 dist 同级带最小 jhserver 运行集（fz_boot_server.py/fz_*.py/fz_api/boot_templates 等运行必需文件，排除 client_fz/client_ink 大目录；或将 fz_boot_server 打成 FZJHServer.exe）供 launcher 定位；README 写明运行方式。新增 pc_client/probes/ui/lt_gui_boot.py（offscreen，TemporaryDirectory saves，先用 launcher 起/复用 7900，构造 GameHost→登录建角→断言真实角色 atk/name 回填窗口 HUD、13 面板挂载、退出释放端口/状态还原，两轮一致 RESULT: PASS）。只改 owned_paths 6 个文件；不要动 cores/shims/其它面板。自检：D:/software/python/python pc_client/probes/ui/lt_gui_boot.py。

## 总头检视备注

- 2026-12-20 14:30 总头拆阶段1卡（最终目标收口 P0-1/2/3）：GameHost 宿主 + 入口切 BootRuntime 登录链 + 私服 launcher。依赖：无（ready）。

## 收尾（照做）

1. `python pm/pm.py claim UI-06A --agent <你的名字>`
2. 写 `pm/progress/UI-06A.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-06A`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
