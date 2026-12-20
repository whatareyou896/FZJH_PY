-- pc_client/shims/requests/mod_activity.lua —— MOD-09 活动/商城/钱包/邮件缺口请求
-- 提交后同步一份到 pm/shim_requests/；core 合并后执行 pm.py shim-done mod_activity

-- [缺口 1] LogSystem 全局（Loader 职责）
-- 触发点：GoodsHelper:__grantGoods（商城发奖）→ role:getServerActionSystem():setDataVersion
--   → ServerActionSystem.lua:45 索引全局 LogSystem（CORE-06 boot 未覆盖）。
-- 期望行为：Loader 期挂全局 LogSystem = require("app.models.LogSystem.LogSystem")。
-- 建议落点：CORE-06 boot load_loader_globals 列表 +1 项。
-- 探针内临时绕过：run.py 里 g.LogSystem = require(...)。

-- [缺口 2] PopText 被 Definition.lua:666 覆盖成 UI 版（headless 崩，MOD-04 已记录同类）
-- 触发点：商城/邮件/活动发奖路径大量 PopText（MOD-04 mod_task.lua 已登记同类）。
-- 期望行为：headless 下统一静默层兜底。
-- 探针内临时绕过：run.py 里 g.PopText = no-op。

-- [缺口 3] WEB_TIME 需显式 SetTime（HANDOFF §5）
-- 触发点：Definition.lua:260 把 WEB_TIME 重置 0；时间敏感活动（签到/月卡）判定异常。
-- 探针内处理：run.py 里 SetTime(1700000000)，无需 shim（仅记录）。

-- [缺口 4] 官方 APK 无签到配置表（script.action.baiDuanGe 不存在）
-- 现象：签到奖励全由服务端 action_festival 契约下发，客户端 BaiDuanGe 只消费 data；
--   探针按「私服契约 + 客户端 getRewardState/getRewardList/doReward 方法」验证，
--   未在 headless 跑真实签到领奖（需私服 7900）。不阻塞验收。
