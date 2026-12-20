-- pc_client/shims/requests/mod_challenge.lua —— MOD-10 挑战/梦境/传承/师门/杂项缺口请求
-- 提交后同步一份到 pm/shim_requests/；core 合并后执行 pm.py shim-done mod_challenge

-- [缺口 1] AchievementSystem 全局（Loader 职责）
-- 触发点：DreamWorldModel/DreamSystem.lua:785 createMap 索引全局 AchievementSystem，
--   CORE-06 boot 注入的 32 全局未含 → 梦境建层崩。
-- 期望行为：Loader 期挂全局 AchievementSystem =
--   require("app.models.AchievementSystem.AchievementSystem"):getInstance()。
-- 建议落点：CORE-06 boot load_loader_globals 列表 +1 项。
-- 探针内临时绕过：run.py 里 g.AchievementSystem = require(...):getInstance()。

-- [缺口 2] WebTime 需显式 SetTime（HANDOFF §5）
-- 触发点：Definition.lua:260 把 WEB_TIME 重置 0，时间敏感活动/挑战判定异常。
-- 探针内处理：run.py 里 SetTime(1700000000)，无需 shim（仅记录）。

-- [缺口 3] CalHangUpTaskRewards:getRewards 首次返回 nil（原版 bug，MOD-05 已记录）
-- 探针内绕过：run.py 里连调两次拿真实收益；无需改 shim。

-- [缺口 4] 挑战地图 nextRole 为服务端契约字段（非客户端模块）
-- 现象：Inherit.lua 无 nextRole 写入；私服 inherit_skin.py 契约 nextRole={roleData,dataVer,currencyVersion,at}。
-- 探针按「role_data 字段可持久化 + 私服契约核对」验证，未在 headless 跑真实传承写回（需私服 7900）。

-- [缺口 5] ChallengeMap.room 是加密表（pairs/next 返回内部函数）
-- 现象：直接 next(__cm.room) 得到 function，需用 getRoom(id) 或 entryRoom1 取值。
-- 探针已用 getRoom；非 shim 缺口，仅记录。
