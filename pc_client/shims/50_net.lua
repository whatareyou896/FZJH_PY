--[[
50_net.lua —— 网络层 shim（owner: core，当前为 CORE-00 空桩；由 CORE-05 真实化）

当前提供：
  - HttpManager 空桩（逻辑层不真正发请求，返回空）
  - cc.XMLHttpRequest 占位（CORE-05 会替换为 Python 线程池实现并接私服 7900）

依赖：00_env.lua、10_cc.lua。
其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。
]]

-- ===== HTTP shim（逻辑层不真正发请求，返回空）=====
HttpManager = HttpManager or {}
function HttpManager:recordClickTask() end

return true
