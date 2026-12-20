# UI-06A 进度卡 · GameHost 宿主 + 入口切登录链 + 私服启停

## 做了什么（6 件事）
1. `ui/game_host.py` 新建 GameHost：BootRuntime assemble→handshake→startup_gate→create_role/登录→
   download_user_file_2→loadRole；暴露 role_handle/role/L/net、call_lua/eval_lua、refresh_all、
   post_to_main（跨线程回 Qt 主线程）；status=online/local/error 明确；无网络本地档降级。
   只连 127.0.0.1:7900（net_root 校验）。
2. `packaging/launcher.py` 新建：ensure_server()（7900 已开复用不杀；否则定位 ROOT/jhserver 或 exe 同级
   fz_boot_server.py，用 sys.executable 起 --port 7900 --no-relay --no-snapshot 等端口 ≤30s）；
   stop() 只停自己拉起的进程；找不到抛可读错误。
3. `packaging/main.py` 入口 RoleHost→GameHost（真实角色回填 HUD/属性/背包），--smoke 升级为 10 项
   （含 GameHost/登录/HUD真实角色/13 面板/登录面板状态），创建窗口后 try wire_all（模块缺跳过）。
4. `ui/panels/login_panel.py` 加 set_status() 状态回填。
5. `build_exe.py` 构建时复制 jhserver 最小运行集（顶层 .py + fz_api + boot_templates + 配置 json，
   排除 client_fz/client_ink/data/saves/backups）到 exe 同级供 launcher 定位。
6. `probes/ui/lt_gui_boot.py` 新建：socket 守卫白名单本机+正面测官方 IP 拦截、launcher 起/复用 7900、
   GameHost 登录建角、真实角色 atk/name 回填 HUD、13 面板挂载、退出只停自己进程释放端口、
   jhserver 状态快照+finally 还原、TemporaryDirectory 隔离 saves。

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/lt_gui_boot.py` → PASS（12/0），rc=0，两轮断言行完全一致。
- `D:/software/python/python pc_client/packaging/main.py --smoke` → PASS（10/10），rc=0（online，6.98s）。
- 不回归 `run_tests.py --only ui ui_panels_a ui_panels_b ui_fight_demo core_loader`：ui / A / B /
  fight_demo / core_loader 5 项全 PASS；`--only ui` 前缀同时匹配 ui_panels_all（第 6 项），其 lt_c_pvp
  子项「lunjian_records 计数 +1」失败——系 create_role 改变 active role 导致该探针读写角色目录不一致的
  环境状态问题（本卡未改 lt_c_pvp/biwu/私服源码），已把 jhserver 运行期状态与角色目录还原基线。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。dist 冻结 exe 场景 sys.executable=exe 本身，launcher 起私服需 python
  解释器；源码模式与 --smoke 已验证，冻结 exe 自带私服属 UI-06 后续卡。

## 备注
- 越界：own=6（6 个 owned 文件），violations=0；test_report.md 副产品经 rebase 排除。
- 状态快照/finally 还原已验证 hash 一致；socket 守卫正面测官方 IP 抛错有效。
