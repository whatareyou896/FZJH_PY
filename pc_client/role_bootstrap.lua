--[[
role_bootstrap.lua —— 第二步：最小角色存档 → 还原 Role 对象 → 跑完整属性链

说明：
  `Role:init()` 尾部会创建挂机/炼气/边框/突破等系统，其中 HangUpTaskSystem 通过
  require 拉入 UI 层（DialogALayer -> Helper:classDefNodeGetInstance 等），
  这些与属性计算链无关。
  这里执行 `Role:init()` 中**与属性计算相关的前半段**（全部调用真实模块的 create/init），
  只跳过末尾这四个 UI 重依赖系统：
      HangUpTaskSystem / LiLianTaskSystem / RoleViewBorderSys / SkillBreakThroughSystem
]]

local RoleBoot = {}

function RoleBoot.minimalInit(role)
    role.onlyId = Helper:getOnlyId()
    role.__hiddenMeridianSystem = nil

    -- 属性模块链（getFinalAttr / getBaseAttr / setAttr / getAttr 的来源）
    local ModuleManager = require("third.module.ModuleManager")
    ModuleManager:addModule(role, "app.models.role.module.RoleModule")

    role._mapIsInited = false

    -- 自创武学系统
    local SelfCreatedSkillSystem = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillSystem")
    role._selfCreatedSkillSystem = SelfCreatedSkillSystem:create()
    local SelfCreatedSkillPropSystem = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillPropSystem")
    role._selfCreatedSkillSystem:setPropSystem(SelfCreatedSkillPropSystem:create())
    role._selfCreatedSkillSystem:init(role)
    role._selfCreatedSkillSystem:repairRoleSelfCreatedSkillId()

    -- 技能子系统
    role._roleSkillSystem = require("app.models.role.skillSystem.RoleSkillSystem"):create(role)

    -- 面具 / 称号 / 物品
    role._maskSystem = require("app.models.mask.MaskSystem"):create(role)
    role._titleSystem = require("app.models.role.titleSystem.RoleTitleSystem"):create(role)
    role._roleItemSystem = require("app.models.role.item.RoleItemSystem"):create(role)

    -- Buff
    local BuffManager = require("app.models.Buff.BuffManager")
    role._buffManager = BuffManager:create()
    role._buffManager:registerUpdateFunc(function()
        role:dispatchEvent("roleBuffUpdate")
    end)
    role._buffManager:init(role)

    -- 角色增益
    local RoleBuff = require("app.models.role.RoleBuff")
    role._roleBuff = RoleBuff:create()
    role:updateRoleBuff()

    role:initIgnoreCloneTb()

    -- 跳过（UI 依赖，与属性计算无关）：
    --   HangUpTaskSystem, LiLianTaskSystem, RoleViewBorderSys, SkillBreakThroughSystem
    return role
end

return RoleBoot
