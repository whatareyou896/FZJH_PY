--[[
    新版战斗用自创武学

    2026-11-02：官方基线里这个文件整段是注释，SkillFactory 却仍然调用它。
    玩家把自创武学准备到「拳脚/兵器」后，新战斗会在
    `SelfCreatedFightSkill:create()` 处直接拿到 nil/true，报
    "attempt to index ..."。这里按注释里的原始实现恢复，并补两处防御：
      1. 没有可用被动招式时不再 assert，交给上层跳过该武学；
      2. 继承 NormalFightSkill 的 ctor，保证 parry/dodge 槽位按实例初始化。
]]

local NormalFightSkill = require("app.FightSystem.FightSkill.NormalFightSkill")

local SelfCreatedSkillBattleQuality = require("app.FightSystem.FightSkill.SelfCreatedSkillBattleQuality")

local SelfCreatedAutoZhaoCombination = require("app.FightSystem.FightRole.AttackSystem.AutoSkill.SelfCreatedAutoZhaoCombination")

local FightUtil = require("app.FightSystem.FightUtil.FightUtil")

local class = require("third.class.NewClass")

local SelfCreatedFightSkill = {
    __id = 0,
    __type = 2,
    __dsc = "",
    __nameColor = "",
    __name = "拳",
    __battleJoinAnim = 0,
    __battleIdleAnim = 0,
    __battleRunAnim = 0,
    __battleBackAnim = 0,
    __parryClass = {},
    __dodgeClass = {},
    __skillType = {},
    __weaponTypes = {},
    __activeZhaos = {},
    __level = 0,
}

function SelfCreatedFightSkill:create()
    return SelfCreatedFightSkill.new()
end

function SelfCreatedFightSkill:ctor()
    -- 父类按 HIT_POS 初始化格挡/闪避槽位；不调用的话 addParryClass 会断言
    NormalFightSkill.ctor(self)
end

function SelfCreatedFightSkill:initData(skill)
    self.__skill = skill

    self.__id = skill:getId()

    self.__type = skill:getType()

    local dsc = "HIW"..skill:getDsc().."NOR"
    local skillTypeName = skill:getSkillTypeName()
    local weaponTypeText = skill:getWeapontypeText()

    dsc = dsc.."\n \n可准备为:"..tostring(skillTypeName)
    if type(weaponTypeText) == "string" then
        dsc = dsc.."\n需要装备:"..weaponTypeText
    end

    self.__dsc = dsc
    self.__nameColor = "OLIVE"
    self.__name = skill:getName()
    self.__battleJoinAnim = skill:getBattleJoinAnim()
    self.__battleIdleAnim = skill:getBattleIdleAnim()
    self.__battleRunAnim = skill:getBattleRunAnim()
    self.__battleBackAnim = skill:getBattleBackAnim()
    self.__skillType = skill:getSkillType()
    self.__weaponTypes = skill:getWeaponTypes()
    self.__activeZhaos = {}
    self.__battleQualityClass = SelfCreatedSkillBattleQuality:create()
end

function SelfCreatedFightSkill:getBattleQualityClass()
    return self.__battleQualityClass
end

function SelfCreatedFightSkill:__getMatchCombResList()
    local autoZhaos = self.__skill:getAttackZhaos()
    local skill_lv = self:getLevel()

    local list = {}
    for _, autoZhao in ipairs(autoZhaos) do
        if autoZhao:getGrade() <= skill_lv then
            table.insert(list, autoZhao)
        end
    end

    -- 低等级时服务端生成的招式 grade 可能都高于当前武学等级。
    -- 官方旧实现直接 assert，导致刚学会的自创武学一进战斗就崩。
    -- 这里退回全部招式，至少保证「能打」，不卡死界面。
    if MapIsEmpty(list) then
        list = autoZhaos
    end

    if MapIsEmpty(list) then
        return {}
    end

    table.sort(
        list,
        function(a, b)
            if a:getGrade() == b:getGrade() then
                return a:getId() < b:getId()
            else
                return a:getGrade() < b:getGrade()
            end
        end
    )

    return list
end

function SelfCreatedFightSkill:getAttackAutoZhaoComb()
    local random_list = self:__getMatchCombResList()
    if MapIsEmpty(random_list) then
        return nil
    end

    local index = FightUtil:random(1, #random_list)
    local autoZhao = random_list[index]

    return SelfCreatedAutoZhaoCombination:create(autoZhao, self.__skill)
end

function SelfCreatedFightSkill:getAutoZhaoCombs()
    local zhao_combs = {}
    for _, autoZhao in ipairs(self.__skill:getZhaos()) do
        table.insert(zhao_combs, SelfCreatedAutoZhaoCombination:create(autoZhao, self.__skill))
    end
    return zhao_combs
end

function SelfCreatedFightSkill:getAutoZhaoCombByLvMax()
    local list = self:__getMatchCombResList()
    if MapIsEmpty(list) then
        return nil
    end
    return SelfCreatedAutoZhaoCombination:create(list[#list], self.__skill)
end

return class("SelfCreatedFightSkill", {NormalFightSkill}, SelfCreatedFightSkill)
