你是 fzjh Python 客户端重构项目的 ui-06f，只负责任务 UI-06F。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-06F.md  3. pm/README.md §3 §4  4. pc_client/ui/panels/__init__.py 的 build_all_panels/PANEL_GROUPS 与 pc_client/ui/main_window.py（只读）
硬约束:
- 只能改 owned_paths（pc_client/packaging/main.py、pc_client/packaging/smoke.py、pc_client/probes/ui/lt_gui_realapp.py、README.md）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim；不改面板/wiring/game_host。
- 解释器只用 D:/software/python/python；确认无 .fzjh_suite.lock 与残留 fz_boot_server/FZJHServer.exe；offscreen；两轮一致 RESULT: PASS。
任务：阶段1 集成补卡（0.2g）：最终复盘发现真实入口 packaging/main.py 仍只挂载 13 个核心面板（硬编码 panels 列表），UI-06B 的 PANEL_GROUPS/ALL_PANELS=51 与 UI-06D 的 wire_longtail 只在探针/e2e_gui 自建窗口里生效——真实双击 exe 看不到 35 个长尾面板。修法：改 pc_client/packaging/main.py 用 `from ui.panels import build_all_panels, PANEL_GROUPS`，在 MainWindow 中按分组 add_group 挂载全部 51 面板（构造 build_all_panels(host=host, win=win)，若需 win 先建空窗口再逐个 add）；--smoke 断言更新：面板注册=51、分组=11、至少抽查 1 个长尾面板（如 shenbing）存在并可 show、wire_all 后 host.wiring_actions 同时含核心与长尾动作（可用 host.wiring_actions 长度/内容检查）；保留退出停自有私服逻辑。新增 pc_client/probes/ui/lt_gui_realapp.py（offscreen：导入 packaging.main._build_window 或等价真实入口函数，断言 51 面板/11 分组/长尾面板 show 不崩/wiring 生效，两轮一致 RESULT: PASS）。更新 packaging/smoke.py（若断言 6/10 项含“13 面板/主界面”改为 51，保持 rc=0）；重跑 pc_client/build_exe.py 重建 dist，验证冻结 FZJHClient.exe --smoke PASS（用 QT_QPA_PLATFORM=offscreen，子进程；注意 launcher 会自动起 FZJHServer.exe，跑后确认 7900 释放），更新根 README.md「运行桌面客户端」段（13 面板→51 面板分组 + 自动起私服 + 双击 exe 说明）。只改 4 个 owned 文件；不要改面板/ wiring/game_host。自检 D:/software/python/python pc_client/probes/ui/lt_gui_realapp.py（另跑 main.py --smoke、冻结 exe --smoke）。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-06F --agent ui-06f
2) 干活+自测；进度写进 pm/progress/UI-06F.md
3) D:/software/python/python pm/pm.py submit UI-06F
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
