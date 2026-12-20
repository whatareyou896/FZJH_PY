你是 fzjh Python 客户端重构项目的 ui-06b，只负责任务 UI-06B。
工作目录: E:/PythonProject/fzjh_re（所有命令先 cd 到这里）
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography / PyInstaller 6.22.3 已装）
先读（按顺序，别跳）: 1. pm/HANDOFF.md  2. pm/tasks/UI-06B.md（含总头检视备注）  3. pm/README.md §3 §4  4. pm/plans/UI-05-split.md 与打包入口 pc_client/packaging/main.py（只读）
硬约束:
- 只能改 UI-06B 的 owned_paths（pc_client/ui/main_window.py、pc_client/ui/panels/__init__.py、pc_client/ui/panel_wiring.py、pc_client/probes/ui/lt_gui_panels.py）；越界会被 submit 时的差异扫描拦下。
- apk_decrypted/、apk_official_decrypted/、jhserver/、reports/*.md 只读；不改公共 shim（缺口写 shims/requests/<module>.lua）。
- 解释器只用 D:/software/python/python；Lua 5.2、真实 require；开工前确认无 .fzjh_suite.lock 与残留 fz_boot_server；并行期间只跑自己的单探针，不要并发跑全量套件。
- 网络只连 127.0.0.1:7900，socket 守卫正面测官方 IP 拦截；涉及 jhserver 状态快照+finally 还原；offscreen 测试；输出 RESULT: PASS、rc=0、两轮一致。
- 依赖：UI-06A。本卡目标：阶段1（让 PC 客户端真正可玩）——阶段1·51 面板分组注册 + 13 核心面板动作接线
任务摘要：阶段 1 第二张卡（依赖 UI-06A 验收后）。在 E:/PythonProject/fzjh_re/pc_client：① ui/main_window.py 扩分组导航（保持旧 add_panel/show_panel/panel/panel_names 兼容，新增分组 API 如 add_group(title, [(name,title,widget),...]) 或 add_panel(..., group=)）；② ui/panels/__init__.py 定义 PANEL_GROUPS / ALL_PANELS：核心A（login/hud/attr/bag/skill/meridian 6）、核心B（task/map/store/activity/settings/mail/dialog 7）、战斗演出入口（FightPanel/FightView）、长尾 A–H 的 35 面板（shenbing/self_created/fistfoot/practice、homeland/house_skin/homeland_life、biwu/lunjian/pvp_match、challenge_map/dream/inherit/teacher_build/exam、tujian/chessboard/gambling/minigame、black_store/pay/exchange/goods_info、ranking/community/guide/title_skin、misc_dialogs 8 个弹窗按需入口），全部已可 import；③ 新增 ui/panel_wiring.py：wire_all(win, host) 把核心 13 面板的信号接到 host（host 由 UI-06A 提供：GameHost；面板已有信号名参考各 panel 与对应 probes/ui/run.py、probes/ui/lt_*.py 的宿主写法），真实动作走原版模型/host 网络并回填面板、刷新 HUD/货币/背包；不能接的按钮/面板显式标 [展示] 不假装；末尾 try: from ui.panel_wiring_lt import wire_longtail; wire_longtail(win, host) except ImportError: pass；④ 新增 probes/ui/lt_gui_panels.py（offscreen：用 GameHost / 本地档，验证 51 面板注册+逐个 show 不崩，核心 13 面板每面板≥1 真实动作断言，两轮一致 RESULT: PASS）。只改 4 个 owned 文件；不改 main.py（UI-06A 已预留 wire_all 调用）与各 panel 内部文件。自检 D:/software/python/python pc_client/probes/ui/lt_gui_panels.py。
开工三步:
1) D:/software/python/python pm/pm.py claim UI-06B --agent ui-06b
2) 干活+自测；进度写进 pm/progress/UI-06B.md
3) D:/software/python/python pm/pm.py submit UI-06B
完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 是否继续领别的卡。
