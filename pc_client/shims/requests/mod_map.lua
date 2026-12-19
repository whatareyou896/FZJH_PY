-- pc_client/shims/requests/mod_map.lua —— MOD-05 地图/行动/移动/挂机缺口请求
-- 提交后同步一份到 pm/shim_requests/；core 合并后执行 pm.py shim-done mod_map

-- [缺口 1] Observable 全局（Loader 职责）
-- 触发点：app/models/map/BaseMap.lua:340 BaseMap:ctor 调 Observable:create()，
--   CORE-06 boot 注入的 32 全局未含 Observable → MapFactory:createMap 报 nil。
-- 期望行为：Loader 期挂全局 Observable = require("app.extends.observable.Observable")。
-- 建议落点：CORE-06 boot load_loader_globals 列表 +1 项。
-- 探针内临时绕过：probes/map/run.py 里 g.Observable = require(...)。

-- [缺口 2] getStep 对不可达房间死循环（原版逻辑，非 shim 缺口，仅记录）
-- 触发点：BaseMap.lua:3071 getStep(from,to) 的 while not isTheRoom(rmap) 无上限，
--   目标房间不可达（如 fb01_01b → fb01_42 跨图）时永不退出。
-- 探针内绕过：只测已知可达节点（fb01_01b→fb01_01c=1、→fb01_01a=2），
--   不给任意房间 id。后续若做寻路 UI 需在 Lua 侧加循环上限保护（不属 shim）。

-- [缺口 3] CalHangUpTaskRewards:getRewards 首次返回 nil（原版 bug）
-- 触发点：CalHangUpTaskRewards.lua:173 `if self.__rewardInfo then self:__calRewards() end`，
--   首次 __rewardInfo 为 nil → 直接返回 nil；需调两次才拿到真实收益。
-- 探针内绕过：run.py 里 __c:getRewards() 连续两次；收益计算本身正确（60s → pot/exp 两条）。
-- 建议：调用方（PlayerHangUpTask 等）已适配，无需改 shim；仅记录。

-- [缺口 4] app.models.map.Map 需 Decorator/MapConstant 等 Loader 全局
-- 触发点：Map.lua:2 require EMap 链读 Decorator（CORE-06 boot 已覆盖）。
-- 探针用 BootRuntime 装配完整全局，无需额外 shim。
