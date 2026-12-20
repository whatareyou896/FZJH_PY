-- pc_client/shims/requests/mod_homeland.lua —— MOD-07 家园（地皮/家具/仆人/门客/生活产出）缺口请求
-- 提交后同步一份到 pm/shim_requests/；core 合并后执行 pm.py shim-done mod_homeland

-- [缺口 1] LogSystem 全局（Loader 职责）
-- 触发点：家园请求经 HttpManagerEx → BaseHttp 上报走 app.models.LogSystem.LogSystem
--   的全局 LogSystem（CORE-06 boot 注入的 32 全局未含）。
-- 期望行为：Loader 期挂全局 LogSystem = require("app.models.LogSystem.LogSystem")。
-- 建议落点：CORE-06 boot load_loader_globals 列表 +1 项（与 mod_activity 同缺口）。
-- 探针内临时绕过：run.py 里 g.LogSystem = require(...)；LogSystem.enabled=false。

-- [缺口 2] PopText / PopYuanBaoBuyItemLayer 被 Definition.lua 覆盖成 UI 版（headless 崩）
-- 触发点：家园买地/摆家具/雇人的回调链大量 PopText（MOD-04 mod_task.lua 已登记同类
--   PopText 被 Definition.lua:666 覆盖 → 缺 Layer/PartUI/PartUI.lua）；元宝不足分支
--   调 PopYuanBaoBuyItemLayer。
-- 期望行为：headless 下统一静默层兜底（10_cc.lua 在 Definition 加载后重设）。
-- 探针内临时绕过：run.py 里 g.PopText = no-op；g.PopYuanBaoBuyItemLayer = no-op。

-- [缺口 3] WEB_TIME 需显式 SetTime（HANDOFF §5）
-- 触发点：Definition.lua:260 把 WEB_TIME 重置 0，家园竞价 deadline/派遣 stay_room_time
--   时间判定异常。探针内处理：run.py 里 SetTime(1700000000)，无需 shim（仅记录）。

-- [缺口 4] 家园请求上行需 FZJH03 会话钥（非 shim 缺口，探针按契约处理）
-- 现象：HttpManagerEx:biddingLand/putinFurniture/addEmployee 走 retryPostWithHeader
--   → Game:addBlockAsyncFunc 协程 + WaitingLayer（UI）→ 无头下协程栈可跑但需 pump。
--   探针改用 50_net 的 Net.request（真实 HTTP + 签名 + JMForLua 加解密）+ MainLoop
--   pump，绕开 WaitingLayer UI；body 用 JMForLua:encrypt(json.encode(...),"FZJH03")。
-- 该路径已在 MOD-05/08/09/10 验证，非新增 shim 缺口，仅记录供复用。

-- [缺口 5] Role:getHouseId 依赖 HomelandAttr.fq.mid（非 shim 缺口）
-- 现象：本地最小角色存档无 fq → getHouseId() 返回 nil，家园地图/家具链无法起。
-- 探针内处理：Role:setHomelandAttr("fq", {mid="451", status=1}) 真实模型方法建家，
--   get_user_map 端点按 mid 生成房间；无需 shim。
