# UI-05F · UI-05F 长尾界面·经济长尾（黑市/充值/兑换/物品详情）

- 波次：W6+　估时：3.0 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/black_store_panel.py`
- `pc_client/ui/panels/pay_panel.py`
- `pc_client/ui/panels/exchange_panel.py`
- `pc_client/ui/panels/goods_info_panel.py`
- `pc_client/probes/ui/lt_f_economy.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- black_store_panel.py / pay_panel.py / exchange_panel.py / goods_info_panel.py
- pc_client/probes/ui/lt_f_economy.py

## 验收

- lt_f_economy.py rc=0 RESULT: PASS，两轮一致
- 每屏 ≥3 断言；黑市购买至少 1 条真实行为断言；涉及状态快照还原

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_f_economy.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 4 屏：① black_store_panel.py 黑市货架/购买（MOD-09：black_market_store 货架字段，或本地 Store/Bag 模型；真实路径优先 127.0.0.1:7900 往返并快照还原 jhserver 状态）；② pay_panel.py 充值/钱包（wallet 字段/条目标签，模型读数据）；③ exchange_panel.py 活动兑换（ChongGuangDuiHuan/Anniversary/SpringFestival 契约/模型，真实解析可用优先）；④ goods_info_panel.py 物品详情弹窗（GoodsInfo/ItemDescInfo）。只改本卡 5 个文件。

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。
- 2026-12-20 12:20 QA 审计（1200）硬要求：① 黑市购买必须走真实 127.0.0.1:7900 网关（buy_black_goods 钱包实扣 + 入包 + 幂等重放，参考 MOD-09），本地 Store 货架仅辅助；② socket 守卫白名单仅本机并正面测官方 IP 拦截；③ 状态快照 + finally 还原（wallet/items/state 等）；④ 不碰他人面板/run_tests.py；禁恒真断言。

## 收尾（照做）

1. `python pm/pm.py claim UI-05F --agent <你的名字>`
2. 写 `pm/progress/UI-05F.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05F`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
