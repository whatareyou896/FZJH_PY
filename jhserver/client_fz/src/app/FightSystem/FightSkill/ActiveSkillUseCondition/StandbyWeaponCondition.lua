--[[
    玩家备用武器类型判断
]]
local newClass = require("third.class.NewClass")

local FightUtil = require("app.FightSystem.FightUtil.FightUtil")

local IActiveUseCondition = require("app.FightSystem.FightSkill.ActiveSkillUseCondition.IActiveUseCondition")

local WeaponTypesResManager = require("app.FightSystem.FightRole.CharacterEquipment.WeaponTypesResManager")

local StandbyWeaponCondition = {
    __type = 8
}

function StandbyWeaponCondition:create(conditionSource, logicalSymbol, conditionValue)
    local p = StandbyWeaponCondition.new()
    p:__init(conditionSource, logicalSymbol, conditionValue)
    return p
end

function StandbyWeaponCondition:__init(conditionSource, logicalSymbol, conditionValue)
    if conditionSource ~= "大类" and conditionSource ~= "子类" then
        error("主动技能使用条件判断 - 备用武器判断：条件来源填写错误，只可填写“大类”或“子类”")
    end

    if logicalSymbol ~= "等于" and logicalSymbol ~= "不等于" then
        error("主动技能使用条件判断 - 备用武器判断：判断方式填写错误，只可填写“等于”或“不等于”")
    end

    if conditionValue == nil then
        error("主动技能使用条件判断 - 备用武器判断：判断值不可为空")
    end

    self.__conditionSource = conditionSource
    self.__logicalSymbol = logicalSymbol
    self.__conditionValue = conditionValue
end

function StandbyWeaponCondition:getConditionType()
    return tostring(self.__type)
end

--@f_character: [src.app.FightSystem.FightRole.FightCharacter#FightCharacter]
function StandbyWeaponCondition:matchCondititon(f_character)
    local standbyWeapon = f_character:getStandbyWeapon()
    local standbyWeaponValue

    if self.__conditionSource == "大类" then
        standbyWeaponValue = standbyWeapon:getAutoChooseSkill()
    else
        standbyWeaponValue = standbyWeapon:getWeaponResId()
    end

    local isEqual = tostring(standbyWeaponValue) == tostring(self.__conditionValue)
    local isMatch

    if self.__logicalSymbol == "等于" then
        isMatch = isEqual
    else
        isMatch = not isEqual
    end

    FightUtil:printLog(
        string.format(
            "角色备用武器条件判断：【条件来源】%s，【备用武器值】%s，【判断方式】%s，【判断值】%s，【结果】%s",
            self.__conditionSource,
            tostring(standbyWeaponValue),
            self.__logicalSymbol,
            tostring(self.__conditionValue),
            tostring(isMatch)
        )
    )

    return isMatch
end

function StandbyWeaponCondition:getConditionText()
    local weaponTypeName

    if self.__conditionSource == "大类" then
        for firstType, autoChooseSkill in pairs(WeaponTypesResManager:getWeaponFirstTypeForSkillPrepType()) do
            if tostring(autoChooseSkill) == tostring(self.__conditionValue) then
                weaponTypeName = firstType
                break
            end
        end

        if weaponTypeName == nil then
            error("主动技能使用条件判断 - 备用武器判断：武器大类不存在，判断值：" .. tostring(self.__conditionValue))
        end
    else
        weaponTypeName = WeaponTypesResManager:getWeaponInfo(self.__conditionValue).secondTypeName
    end

    local logicalSymbolText = self.__logicalSymbol == "等于" and "是" or "不是"

    return string.format("备用武器%s[%s]", logicalSymbolText, weaponTypeName)
end

return newClass("StandbyWeaponCondition", {IActiveUseCondition}, StandbyWeaponCondition)
