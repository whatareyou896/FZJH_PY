--[[
    author:Seven
    time:2024-01-19 16:39:00
    desc: NPC战斗角色配置属性获取接口
]]
local interface = require("third.class.interface")

local IFightNPCBuilderConfig = {}

function IFightNPCBuilderConfig:getBuilderConfigAttr(name)
end

return interface("IFightNPCBuilderConfig", IFightNPCBuilderConfig)
