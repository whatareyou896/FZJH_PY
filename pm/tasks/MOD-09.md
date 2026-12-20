# MOD-09 · 活动 / 商城 / 钱包 / 邮件

- 波次：W4　估时：6 人日　可选：False
- 依赖：CORE-05, MOD-01
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/activity/**`
- `pc_client/shims/requests/mod_activity.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 商店买卖与货币扣减
- 钱包/货币（wallet）
- 签到/月卡/十载共此约等活动领奖
- 邮件领取附件
- 活动红点/次数限制字段

## 验收

- 买一件物品 货币扣减+入包；领一封邮件；签到领奖各 1 例
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/activity/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做活动/商城/钱包/邮件探针：范围 apk_official_decrypted/assets/src/app/presenters/Activity/(10.2k行,42文件)、models/Store/(4.7k,34)、models/Activities、Anniversary、SpringFestival、MailBox、reward；服务端契约看 jhserver/fz_api/shop_store.py、store.py、activities.py、action_festival.py、wallet.py、mailbox.py、items_currency.py。目标 headless 验证 购买、领邮件、签到、月卡类领奖、货币变更。缺的公共 shim 写 pc_client/shims/requests/mod_activity.lua。验收 pc_client/probes/activity/run.py 退出码 0。

## 总头检视备注

- 2026-12-20 08:25 总头检视（R12/R9）返工要求：主断言必须是真实模型/私服 7900 往返 —— 真实购买（货币实扣+入包，走购买入口或 buy 端点+客户端回调）、真实签到（get_login_reward 响应→奖励入账/状态 2→5）；grep 契约仅作辅助并标注；探针不得持久改 jhserver/data/**（必须改写须 finally 还原）；缺口只登记 mod_activity.lua。

## 收尾（照做）

1. `python pm/pm.py claim MOD-09 --agent <你的名字>`
2. 写 `pm/progress/MOD-09.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-09`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-09`
