--[[
MOD-08 · 比武/PVP/论剑 headless 缺口请求（module → core）
状态：PENDING（探针内已本地兜底，不阻塞验收）
自检：pc_client/probes/biwu/run.py（29 项 PASS，rc=0）

说明：本卡的比武链路验证走 Net.request（50_net 既有签名/加密桥）直接打私服端点，
绕开了 BiWu 实例的 UI 依赖。以下是「如果要走原版 BiWu:sendBiWu* 方法链」时需 core
在公共 shim / boot 补齐的缺口。
]]

local M = {
    card = "MOD-08",
    title = "比武/PVP/论剑 headless 公共缺口",
    items = {},
}

-- 1. app.Resource require 崩（BiWu.lua 顶部 require app.Resource）
--    Resource.lua:397 loadUI() 里 require("Layer/PartUI/PartUI.lua").create()['root']
--    → 该 Layer 不在解密资产里（HANDOFF 已知缺口）。
--    探针兜底：package.preload["Layer/PartUI/PartUI.lua"] = function() return {create=function() return {root=...} end} end
--    建议 core：10_cc.lua 提供 Layer/PartUI/PartUI.lua 哑节点（create()['root'] 返回可 convertUI 的 cc.Node）。
M.items[#M.items + 1] = {
    name = "Layer/PartUI/PartUI.lua",
    where = "app.Resource:loadUI (Resource.lua:397), 被 BiWu.lua 顶部 require 触发",
    need = "package.preload 或 shim 提供 create()['root'] 的哑实现",
    probe_fallback = "package.preload 注入空表（本卡改用 Net.request 直连，未强依赖）",
}

-- 2. HttpManager 原版方法链在无头下依赖真机对象方法
--    BaseHttp.lua:200 self:isNeedNewEncript()（nil value）；
--    BaseHttp.lua:236 json.encode(sendData) 遇 mixed-key table 报 invalid table。
--    探针兜底：不用 HttpManagerEx:sendBiWu*，直接用 Net.request + JMForLua（签名/加密仍走 50_net）。
--    建议 core：为 HttpManager 补 isNeedNewEncript 桩 + 上报数据清洗（剔除 function/userdata 键）。
M.items[#M.items + 1] = {
    name = "HttpManager.isNeedNewEncript / upload_acquisition_log encode",
    where = "extends/Http/BaseHttp.lua:200,236",
    need = "isNeedNewEncript 方法桩；acquisition_log 上报 table 过滤不可编码字段",
    probe_fallback = "改用 Net.request 直连端点（已验证 join_fight2/fight2/4/report/领奖全通）",
}

-- 3. LogSystem 全局（BaseHttp 上报回调需要）
--    BootRuntime 装配后 _G.LogSystem 仍为 nil → BaseHttp.lua:223 index nil 崩。
--    探针兜底：g.LogSystem = require("app.models.LogSystem.LogSystem"); LogSystem.enabled=false。
--    建议 core：boot.py 在 Loader 全局注入后补 LogSystem（与 Observable 同类）。
M.items[#M.items + 1] = {
    name = "LogSystem 全局",
    where = "extends/Http/BaseHttp.lua:223",
    need = "core/boot.py 注入 _G.LogSystem = require('app.models.LogSystem.LogSystem')",
    probe_fallback = "探针内 g.LogSystem 赋值 + enabled=false",
}

-- 4. PopText / PopYuanBaoBuyItemLayer 静默层（BiWu 回调 errcode 分支调用）
--    Definition.lua:666 会把 00_env 的 no-op PopText 覆盖成 UI 版 → headless 崩（MOD-04 同类）。
--    探针兜底：g.PopText / g.PopYuanBaoBuyItemLayer = no-op。
M.items[#M.items + 1] = {
    name = "PopText / PopYuanBaoBuyItemLayer 静默层",
    where = "BiWu.lua:1168/1205 等 errcode 分支；Definition.lua:666",
    need = "10_cc.lua 静默层在 Definition 加载后重设 headless 版 PopText",
    probe_fallback = "探针内 lambda no-op",
}

-- 非缺口记录（原版语义，供下游调用方注意）：
--  * 私服把角色 _flags["PVP战斗状态"] 钉死为「离线模式」，BaseMap.lua:1103 据此不拨官方 119.23.215.99:9529。
--  * report_fight_result2 幂等窗口 10s（私服 IDEM-11）：同 fid+result 回放上次结果，不重复加人气。
--  * get_fight_reward 一次性（is_get='Y' 后拒绝），跨周 _roll 重置；探针按「成功或幂等拒绝」双路径验收。
--  * ReplayPVPBattleRunner:__createCharacter 需完整 role + fistFoot/teacherBuild PVP 数据；本卡只验 create/方法存在 + MOD-06 同 seed 复现。

return M

-- [lead 2026-12-20 09:10] 部分合并：已并入 boot.py（LogSystem 全局、PopText/RichPrint/PopYuanBaoBuyItemLayer 静默、AchievementSystem 全局）。
-- 仍 PENDING 的缺口：Layer/PartUI/PartUI.lua 哑层、HttpManager.isNeedNewEncript 桩 + mixed-key encode 清洗。
