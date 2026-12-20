# UI-06B 进度卡（ui-06b）

## 做了什么
- `ui/main_window.py`：分组导航（add_group / add_panel(group=) + groups()/group_panels()），
  保持旧 add_panel(name,title,widget)/show_panel/panel/panel_names 完全兼容；分组标题行不可选，
  nav row→stack index 映射，UI-01/02/03 无 group 分支行为不变。
- `ui/panels/__init__.py`：新增 PANEL_GROUPS(11 组)/ALL_PANELS(51)/ALL_PANEL_NAMES + build_panel/
  build_all_panels 工厂；核心A6+核心B7+战斗演出3+长尾A–H35=51，全部可 import、可构造。
- `ui/panel_wiring.py`（新）：wire_all(win,host) 把 13 核心面板信号接到 GameHost 原版模型真实动作：
  登录读角色回填、HUD导航、加点+saveRole、背包入包(use)、武学准备、经脉冲穴(1→2)、任务接交(6→5)、
  地图移动(getStep)+挂机(CalHangUpTaskRewards)、商店buyGoods(银票5000→4990)、
  存档zip导出导入(pc_save_zip)、邮件附件入账(+200)、弹窗队列；签到显式[展示]（端点往返由MOD-09覆盖）；
  末尾 hook wire_longtail（ImportError 即跳过）。动作记入 host.wiring_actions 供断言防假绿。
- `probes/ui/lt_gui_panels.py`（新）：offscreen 本地档 GameHost，socket 守卫正面测官方 IP 拦截；
  51 面板注册+逐个 show 不崩；13 面板各≥1 真实动作断言+面板回填；两轮一致（settings 临时路径已规范化）。

## 怎么跑（自检全 PASS）
- `D:/software/python/python pc_client/probes/ui/lt_gui_panels.py` → RESULT: PASS（77 项，rc=0，两轮一致）
- 不回归：run.py 默认/--panels A/--panels B 全 PASS；lt_gui_boot 12/12；packaging/main.py --smoke 10/10；
  --panels all 10/11 组 PASS（唯一失败 lt_c_pvp=lunjian_records 计数，属已登记 UI-05J 既有卡，与 UI-06B 无关）。

## 踩坑（已解决）
- Lua 5.2+lupa 下 xpcall 错误处理器调 debug.traceback 偶发 segfault → 去掉；
- receiveReward 的 PopText UI 弹窗链在 headless 崩 → 改原版 addAttr/addItemCount 等价写入；
- Item:getItemByKey 索引崩 → 背包改 initOneItem+addItemCount 真实入包；
- PyQt5 槽函数 Python 异常（无占位符 % 格式化）会 abort 进程 → 修正。

## 未决 shim 缺口
- 无新增公共 shim 缺口（`pm.py shims` 保持 0 PENDING）。
- activity 签到端点往返由 MOD-09 覆盖，本卡按任务卡要求显式 [展示]，未假装真实动作。
- 已知非本卡问题：UI-05J（lt_c_pvp active role 计数）待总头派发。
