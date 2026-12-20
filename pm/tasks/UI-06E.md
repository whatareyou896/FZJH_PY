# UI-06E · 阶段1补·冻结 exe 自带私服启停（launcher frozen 模式）

- 波次：W7　估时：0.5 人日　可选：False
- 依赖：UI-06A
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/packaging/launcher.py`
- `pc_client/packaging/server_entry.py`
- `pc_client/build_exe.py`
- `pc_client/packaging/README.md`
- `pc_client/probes/ui/lt_gui_frozen.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- launcher.py frozen 模式：sys.frozen 时不拿 sys.executable 当 python；优先定位同目录 FZJHServer.exe（或同目录 python+sh 脚本/jhserver 解释器），起 --port 7900 --no-relay --no-snapshot；找不到时给明确可读错误（不静默）
- server_entry.py + build_exe.py：PyInstaller 将 fz_boot_server.py 打成 FZJHServer.exe（onedir/onefile 均可），随 dist/FZJHClient/ 同级分发（含 fz_api/boot_templates 必要数据）
- probes/ui/lt_gui_frozen.py：重打包后验证：7900 关闭状态下 frozen FZJHClient.exe --smoke 自动拉起私服并 PASS（rc=0）、退出后自起私服被停/7900 释放、无残留；源码模式 lt_gui_boot 不回归
- packaging/README.md 写明双击运行/自动起服行为

## 验收

- lt_gui_frozen.py rc=0 RESULT: PASS：frozen FZJHClient.exe --smoke 自启私服 PASS 且退出后 7900 释放
- D:/software/python/python pc_client/probes/ui/lt_gui_boot.py 仍 PASS（源码模式不回归）
- build_exe.py 重建成功，dist 带 FZJHServer.exe / BUILD_INFO source_commit 更新；dist 内 *.lua 无 E:/PythonProject

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_gui_frozen.py`

## 给这个 agent 的指令

阶段1 补卡（依赖 UI-06A，已 done）。问题：UI-06A 的 packaging/launcher.py 用 sys.executable 起 fz_boot_server.py，冻结后 sys.executable 是 FZJHClient.exe 本身，导致双击 exe 无法自动拉起私服。在 E:/PythonProject/fzjh_re/pc_client：① packaging/launcher.py 加 frozen 检测（getattr(sys,"frozen",False) 或 sys.executable 后缀 .exe 且同目录 _internal）：优先找 exe 同级 FZJHServer.exe（新）→ 或 exe 同级 jhserver/ + 可用 python 解释器（环境变量 FZJH_PYTHON）→ 都没有时抛可读错误并说明如何手动起服；源码模式逻辑不变。② 新建 packaging/server_entry.py（调用 jhserver/fz_boot_server.py 的启动入口，参数透传）并用 build_exe.py 追加一步 PyInstaller 构建 FZJHServer.exe（把 jhserver 顶层 .py、fz_api、boot_templates、配置 json 打入；排除 client_fz/client_ink/data/saves/backups 等大目录与运行期目录；产物放 dist/FZJHClient/FZJHServer.exe 或 dist/FZJHClient/server/FZJHServer.exe，并同步最小 jhserver 资源到其运行 cwd 可定位位置）；正文 build_exe.py 重建 dist，BUILD_INFO 写 source_commit。③ 新建 probes/ui/lt_gui_frozen.py：设 QT_QPA_PLATFORM=offscreen；先确认 7900 关闭并清理残留；运行打包后的 FZJHClient.exe --smoke 子进程（不手工起私服），断言 rc=0 且输出 SMOKE PASS、期间 7900 曾监听、进程退出后 7900 释放、无残留 fz_boot_server；跑后还原 jhserver 状态（参考 lt_gui_boot.py 快照/还原），两轮一致 RESULT: PASS。④ packaging/README.md 更新运行说明。只改 owned_paths 5 个文件；不要改 main.py / game_host.py。自检 D:/software/python/python pc_client/probes/ui/lt_gui_frozen.py。

## 总头检视备注

- 2026-12-20 15:30 总头开卡（R27）：UI-06A 进度卡自报「冻结 exe 场景 launcher 无法起私服，属后续」；验收项「重打包后冻结 exe --smoke PASS」需本卡补齐。

## 收尾（照做）

1. `python pm/pm.py claim UI-06E --agent <你的名字>`
2. 写 `pm/progress/UI-06E.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-06E`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
