你是 fzjh Python 客户端重构项目的 ui-06e，只负责任务 UI-06E。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-06E.md（含总头检视备注）  3. pm/README.md §3 §4  4. 相关源码（只读）
硬约束:
- 只能改 owned_paths（pc_client/packaging/launcher.py、pc_client/packaging/server_entry.py、pc_client/build_exe.py、pc_client/packaging/README.md、pc_client/probes/ui/lt_gui_frozen.py）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；确认无 .fzjh_suite.lock 与残留 fz_boot_server；并行期只跑单探针，不并发全量套件。
- 依赖：UI-06A。网络只连 127.0.0.1:7900；涉及 jhserver 状态快照+finally 还原；offscreen；RESULT: PASS、rc=0、两轮一致。
任务：阶段1 补卡（依赖 UI-06A，已 done）。问题：UI-06A 的 packaging/launcher.py 用 sys.executable 起 fz_boot_server.py，冻结后 sys.executable 是 FZJHClient.exe 本身，导致双击 exe 无法自动拉起私服。在 E:/PythonProject/fzjh_re/pc_client：① packaging/launcher.py 加 frozen 检测（getattr(sys,"frozen",False) 或 sys.executable 后缀 .exe 且同目录 _internal）：优先找 exe 同级 FZJHServer.exe（新）→ 或 exe 同级 jhserver/ + 可用 python 解释器（环境变量 FZJH_PYTHON）→ 都没有时抛可读错误并说明如何手动起服；源码模式逻辑不变。② 新建 packaging/server_entry.py（调用 jhserver/fz_boot_server.py 的启动入口，参数透传）并用 build_exe.py 追加一步 PyInstaller 构建 FZJHServer.exe（把 jhserver 顶层 .py、fz_api、boot_templates、配置 json 打入；排除 client_fz/client_ink/data/saves/backups 等大目录与运行期目录；产物放 dist/FZJHClient/FZJHServer.exe 或 dist/FZJHClient/server/FZJHServer.exe，并同步最小 jhserver 资源到其运行 cwd 可定位位置）；正文 build_exe.py 重建 dist，BUILD_INFO 写 source_commit。③ 新建 probes/ui/lt_gui_frozen.py：设 QT_QPA_PLATFORM=offscreen；先确认 7900 关闭并清理残留；运行打包后的 FZJHClient.exe --smoke 子进程（不手工起私服），断言 rc=0 且输出 SMOKE PASS、期间 7900 曾监听、进程退出后 7900 释放、无残留 fz_boot_server；跑后还原 jhserver 状态（参考 lt_gui_boot.py 快照/还原），两轮一致 RESULT: PASS。④ packaging/README.md 更新运行说明。只改 owned_paths 5 个文件；不要改 main.py / game_host.py。自检 D:/software/python/python pc_client/probes/ui/lt_gui_frozen.py。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-06E --agent ui-06e
2) 干活+自测；进度写进 pm/progress/UI-06E.md
3) D:/software/python/python pm/pm.py submit UI-06E
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
