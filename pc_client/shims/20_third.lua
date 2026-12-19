--[[
20_third.lua —— 原版 third/ 框架核心全局（owner: core，由 CORE-03 扩展）

当前提供：
  - inherit / assertIsInstance / NewClass（require third.* 真实模块）
  - NewClass 展开出的全局：class / abstract 等
  - requireWithEncrypt(name)：解密后 Lua 是明文，直接 require

依赖：00_env.lua（package.path 已由宿主设置，常量与 class 已就位）。
其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。
]]

-- ===== third 框架核心全局（原版 Loader.lua 里设置）=====
inherit = require("third.inherit.inherit")
assertIsInstance = require("third.assertIsInstance.assertIsInstance")
NewClass = require("third.class.NewClass")
if NewClass and type(NewClass) == "table" then
    for k, v in pairs(NewClass) do
        if _G[k] == nil then _G[k] = v end
    end
    class = NewClass.class or NewClass.newClass or class
    abstract = NewClass.abstract or abstract
end

-- ===== 加密表加载器：解密后的 Lua 是明文，直接 require =====
function requireWithEncrypt(name)
    return require(name)
end

return true
