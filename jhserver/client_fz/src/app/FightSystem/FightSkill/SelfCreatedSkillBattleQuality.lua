--[[
    新版战斗：自创武学的品质属性

    官方基线里这个文件整段是注释，但 SelfCreatedFightSkill 需要
    `getBattleQualityClass():getAttr("atk"/"damage"/"hit")`。
    这里恢复实现，并给其它属性补 0，避免准备/切换类型时 getAttr 断言。
]]

local class = require("third.class.NewClass")

local SelfCreatedSkillManager = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillManager.SelfCreatedSkillManager")

local ISkillBattleQuality = require("app.FightSystem.FightSkill.ISkillBattleQuality")

local function _param(name)
    local ok, value = pcall(function()
        return SelfCreatedSkillManager:getParamsById(name)
    end)
    if ok and type(value) == "number" then
        return value
    end
    return 0
end

local SelfCreatedSkillBattleQuality = {
    __atk = 0,
    __damage = 0,
    __hit = 0,
    __dodge = 0,
    __tiliRegain = 0,
    __def = 0,
    __parry = 0,
    __blood = 0,
    __recoveryQixue = 0,
    __recoveryQiMax = 0,
    __recoveryNeili = 0,
}

function SelfCreatedSkillBattleQuality:create()
    local p = SelfCreatedSkillBattleQuality.new()
    p:init()
    return p
end

function SelfCreatedSkillBattleQuality:init()
    self.__atk = _param("transform_atk")
    self.__damage = _param("transform_powerDamRate")
    self.__hit = _param("transform_hitRate")
    self.__dodge = _param("transform_dodge")
    self.__def = _param("transform_nDef")
    self.__parry = _param("transform_parry")
end

function SelfCreatedSkillBattleQuality:getAttr(attr)
    local value = self["__" .. tostring(attr)]
    if value == nil then
        return 0
    end
    return value
end

return class("SelfCreatedSkillBattleQuality", {ISkillBattleQuality}, SelfCreatedSkillBattleQuality)
