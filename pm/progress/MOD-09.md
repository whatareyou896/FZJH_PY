# MOD-09 进度 · mod-09

## 做了什么
- 新增 `pc_client/probes/activity/run.py`：BootRuntime 全全局装配 + Lua 5.2，6 目标各 ≥1 例共 **27 项 PASS**：
  - **商城购买**：商品表 300519 小灯笼可查、`GoodsHelper:fromClientGrantGoods` 发奖入包（+3）、Store 货币账扣减 100、buyGoods/sellGoods 接口齐备
  - **邮件附件**：`MailBoxModel:receiveReward` 领附件入包（+5 大补丸）+ 货币（+200）、getEmails/getEmailReward 接口齐备
  - **签到领奖**：私服 action_festival 契约（get_login_reward/get_login_yuandan_info/REWARD_STATE 1·2·3·5）+ 客户端 BaiDuanGe 的 getRewardState/getRewardList/doReward 方法
  - **月卡/活动领奖**：私服 shop_store 契约（get_jhms_desc/get_jhms_reward/get_reward_2 + title_status/title_receive_per_day）+ activities 契约（get_daily_task_reward）
  - **次数/红点**：Store:getRoleItemLimit + 契约 limitBoughtCount/buyLimit/lottery_times/state/is_get
  - **钱包**：role:addAttr 碎银+500 / 元宝+10-5 + wallet 契约（currencies/不透支）+ items_currency 币种
- 新增 `pc_client/shims/requests/mod_activity.lua`（同步 pm/shim_requests/），登记 4 项缺口/记录。

## 怎么跑
- `D:/software/python/python pc_client/probes/activity/run.py` → **RESULT: PASS（27/0），rc=0，两轮稳定**
- 回归 loader / role_host / probes/role / probes/task 全 rc=0

## 未决 shim 缺口（PENDING，探针内兜底不阻塞）
- LogSystem 全局（商城发奖 → ServerActionSystem.setDataVersion 需要；建议 CORE-06 boot 补）
- PopText 被 Definition.lua:666 覆盖成 UI 版（MOD-04 已登记同类，建议统一静默层）
- WEB_TIME 需显式 SetTime（HANDOFF §5，探针已调 SetTime(1700000000)）
- 官方 APK 无签到配置表 → 按私服契约 + 客户端方法验证，未在 headless 跑真实签到领奖（需私服 7900）

## 说明
- 商城购买用 GoodsHelper 发奖 + Store 货币账验证（完整 Store:buyGoods 需服务端回包，本卡不拉私服）；邮件附件走原版 receiveReward 纯本地写回。符合"不重写业务逻辑、走原版模型"。
- 未改公共 shim / 其他卡产物；6 卡并行下只写自己的两个 owned_paths。
- `gate --full` 本轮 **FAIL（18/20）**：仅 `boot`（私服 7900 被并行卡进程占用导致握手失败）与 `replay`（replay.log 内容断言，另一卡在改日志）失败，均非本卡产物；本卡 verify 与其余 18 项全 PASS。submit 已单列 INT-02 的 fixtures 改动为 others，推进自己的 claim 快照基线后通过。
