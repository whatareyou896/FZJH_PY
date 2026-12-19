--[[
    新版战斗（挑战 / 轶闻副本 / 论剑）用的自创武学技能适配器。

    背景（2026-12-09 玩家反馈：带自创武学进轶闻战斗进不去）：
      · 官方基线里 `SelfCreatedFightSkill` 整段被注释，`SkillFactory` 却仍会调用；
        恢复出来的版本继承的是 `NormalFightSkill`（旧战斗类），
        而新版战斗的 `CharacterSkillSystem:prepSkill` 只接受 `BasicFightSkill`：
            self.__prep_skill[type] = isImplement(f_skill, BasicFightSkill)
        并且会调用 `f_skill:setCharacter(...)`（NormalFightSkill 没有）⇒
        带自创武学进副本时准备栏构造直接报错，看起来就是“进不去”。
      · 即便绕过构造，`SelfCreatedFightSkill:getAttackZhaoComb()` 返回的是旧战斗的
        `SelfCreatedAutoZhaoCombination`，缺少新版战斗要的
        `getCostTili / getCostNeili / getAttackCount / getBasicZhaoInfo /
        getCombAttackTotalWeight / getLevel / getCombName` ⇒ 开战后第一招就报错，
        战斗主循环停住（玩家看到“卡死”）。

    本类做的事：
      1. 继承 `BasicFightSkill`，所以准备栏、招架/闪避、血量/内力等新版战斗接口齐全；
      2. 用同一槽位的基础武学（如 `jibenjianfa`）提供格挡/闪避动作数据和武器类型，
         自创武学没有资源的部分不会在战斗中取到 nil；
      3. 攻击招式仍用自创武学自己的 `SelfCreatedZhao`（伤害/命中/消耗照旧），
         外面包一层新版战斗的招式组合接口（`SelfCreatedBasicAutoZhaoCombination`）。
]]
local newClass = require("third.class.NewClass")

local BasicFightSkill = require("app.FightSystem.FightSkill.BasicFightSkill")

local SelfCreatedAutoZhaoCombination = require("app.FightSystem.FightRole.AttackSystem.AutoSkill.SelfCreatedAutoZhaoCombination")

local SelfCreatedSkillBattleQuality = require("app.FightSystem.FightSkill.SelfCreatedSkillBattleQuality")

local FightFormula = require("app.FightSystem.FightFormula")

local FightUtil = require("app.FightSystem.FightUtil.FightUtil")

--@region 新版战斗招式组合适配
local SelfCreatedBasicAutoZhaoCombination = {}

function SelfCreatedBasicAutoZhaoCombination:create(oldComb, skill)
    local p = setmetatable({}, {__index = SelfCreatedBasicAutoZhaoCombination})
    p:__init(oldComb, skill)
    return p
end

function SelfCreatedBasicAutoZhaoCombination:__init(oldComb, skill)
    self.__comb = oldComb
    self.__skill = skill
    self.__atkZhaoList = nil

    return self
end

function SelfCreatedBasicAutoZhaoCombination:getCharacter()
    return self.__skill and self.__skill:getCharacter() or nil
end

--@desc 自创招式的攻击段（`ZhaoInfo`，新版战斗的命中/动画字段齐全）
function SelfCreatedBasicAutoZhaoCombination:getAttackZhaoInfos()
    if self.__atkZhaoList == nil then
        self.__atkZhaoList = self.__comb:getAtkList() or {}
    end

    return self.__atkZhaoList
end

function SelfCreatedBasicAutoZhaoCombination:getAttackCount()
    return table.getn(self:getAttackZhaoInfos())
end

function SelfCreatedBasicAutoZhaoCombination:getBasicZhaoInfo(index)
    if index <= 0 or index > self:getAttackCount() then
        error("SelfCreatedBasicAutoZhaoCombination:getBasicZhaoInfo index 越界")
    end

    return self:getAttackZhaoInfos()[index]
end

function SelfCreatedBasicAutoZhaoCombination:getCombAttackTotalWeight()
    local value = 0

    for _, zhao in ipairs(self:getAttackZhaoInfos()) do
        value = value + zhao:getHurtWeight()
    end

    return value
end

function SelfCreatedBasicAutoZhaoCombination:getId()
    return self.__comb:getId()
end

function SelfCreatedBasicAutoZhaoCombination:getZhaoId()
    return tonumber(self.__comb:getZhaoId())
end

function SelfCreatedBasicAutoZhaoCombination:getCombName()
    return self.__comb:getZhaoName()
end

function SelfCreatedBasicAutoZhaoCombination:getLevel()
    return tonumber(self.__comb:getLv())
end

function SelfCreatedBasicAutoZhaoCombination:getHurtPosClass()
    return self.__comb:getHurtPosClass()
end

function SelfCreatedBasicAutoZhaoCombination:getDamageType()
    return self.__comb:getDamageType()
end

function SelfCreatedBasicAutoZhaoCombination:getActionText()
    return self.__comb:getActionText()
end

function SelfCreatedBasicAutoZhaoCombination:getAttack()
    return self.__comb:getAttack()
end

function SelfCreatedBasicAutoZhaoCombination:getHit()
    return self.__comb:getHit()
end

function SelfCreatedBasicAutoZhaoCombination:getTopLimit()
    return self.__comb:getTopLimit()
end

function SelfCreatedBasicAutoZhaoCombination:getAttackAverage()
    return self.__comb:getAttackAverage()
end

function SelfCreatedBasicAutoZhaoCombination:getTiliCost()
    return self.__comb:getTiliCost()
end

--@desc 与 BasicFightAutoZhaoCombination 同口径：招式体力 × 角色 buff 修正
function SelfCreatedBasicAutoZhaoCombination:getCostTili()
    local character = self:getCharacter()
    if character == nil then
        return self:getTiliCost()
    end

    return FightFormula:calAutoAttackTiliCost(
        self:getTiliCost(),
        character:getBuffMaxValue("autoTiliCorrectionFactor"),
        character:getBuffAddAttr("autoTiliConst"))
end

--@desc 与 BasicFightAutoZhaoCombination 同口径：加力值 → 内力消耗
function SelfCreatedBasicAutoZhaoCombination:getCostNeili()
    local character = self:getCharacter()
    if character == nil then
        return 0
    end

    return FightFormula:calAutoAttackNeiliCost(
        character:getPlusPointBattle(),
        character:getBuffMaxValue("autoNeiliCorrectionFactor"),
        character:getBuffAddAttr("autoNeiliConst"))
end

function SelfCreatedBasicAutoZhaoCombination:releaseAreMet()
    local character = self:getCharacter()
    if character == nil then
        return true
    end

    return character:getAttr("tili") >= self:getCostTili()
end

function SelfCreatedBasicAutoZhaoCombination:getAutoZhaoAtkDamageClass()
    return self.__skill:getAutoZhaoAtkDamageClass()
end

function SelfCreatedBasicAutoZhaoCombination:getZhaoJiaDefDamageClass()
    return self.__skill:getZhaoJiaDefDamageClass()
end

function SelfCreatedBasicAutoZhaoCombination:getZhaoJiaDefDamageParam()
    return self.__skill:getZhaoJiaDefDamageParam()
end
--@endregion

--@region 新版战斗自创武学
local SelfCreatedBasicFightSkill = {}

function SelfCreatedBasicFightSkill:create(selfSkill, skillId, baseSkillId, lv)
    local p = SelfCreatedBasicFightSkill.new()

    -- 基础武学只提供“新版战斗必需、而自创武学没有”的静态资源：
    -- 格挡/闪避动作、武器类型、武学分类、命中/伤害抗性字段。
    BasicFightSkill.__init(p, baseSkillId)

    p.__selfSkill = selfSkill
    p.__skillId = skillId
    p.__battleQualityClass = SelfCreatedSkillBattleQuality:create()
    p.__matchZhaos = nil
    p.__combList = nil

    p:setLevel(math.max(lv or 1, 1))

    return p
end

function SelfCreatedBasicFightSkill:getCharacter()
    return self.__character
end

function SelfCreatedBasicFightSkill:getId()
    -- 存档/战斗记录里用的是 `userid_selfCreatedSkill_<书籍id>`，不能用书里的数字 id
    return self.__skillId
end

function SelfCreatedBasicFightSkill:getName()
    return "OLIVE" .. tostring(self.__selfSkill:getName()) .. "NOR"
end

function SelfCreatedBasicFightSkill:getDsc()
    return self.__selfSkill:getDsc()
end

function SelfCreatedBasicFightSkill:getNameColor()
    return "OLIVE"
end

function SelfCreatedBasicFightSkill:getType()
    return SKILL_TYPE_SELFCREATE
end

function SelfCreatedBasicFightSkill:getBattleQualityClass()
    if self.__battleQualityClass == nil then
        self.__battleQualityClass = SelfCreatedSkillBattleQuality:create()
    end

    return self.__battleQualityClass
end

--@desc 自创武学的主动技没有新版战斗投放数据，不放进战斗（与旧实现一致）
function SelfCreatedBasicFightSkill:getActiveZhaos()
    return {}
end

function SelfCreatedBasicFightSkill:__getMatchZhaos()
    if self.__matchZhaos == nil then
        local zhaos = self.__selfSkill:getAttackZhaos() or {}
        local lv = self:getLevel()
        local list = {}

        for _, zhao in ipairs(zhaos) do
            if zhao:getGrade() <= lv then
                table.insert(list, zhao)
            end
        end

        -- 低等级时所有招式 grade 都可能高于当前武学等级；退回全部，保证能出招。
        if MapIsEmpty(list) then
            list = zhaos
        end

        table.sort(
            list,
            function(a, b)
                if a:getGrade() == b:getGrade() then
                    return a:getId() < b:getId()
                else
                    return a:getGrade() < b:getGrade()
                end
            end)

        self.__matchZhaos = list
    end

    return self.__matchZhaos
end

function SelfCreatedBasicFightSkill:__wrapZhao(zhao)
    local oldComb = SelfCreatedAutoZhaoCombination:create(zhao, self.__selfSkill)

    return SelfCreatedBasicAutoZhaoCombination:create(oldComb, self)
end

function SelfCreatedBasicFightSkill:getAutoZhaoCombs()
    if self.__combList == nil then
        self.__combList = {}

        for _, zhao in ipairs(self:__getMatchZhaos()) do
            table.insert(self.__combList, self:__wrapZhao(zhao))
        end
    end

    return self.__combList
end

function SelfCreatedBasicFightSkill:getAttackZhaoComb()
    local list = self:getAutoZhaoCombs()

    if MapIsEmpty(list) then
        -- 没有可用招式时退回本槽位的基础武学组合，绝不在战斗主循环里 assert。
        local character = self:getCharacter()
        local base = character and character:getBaseAttackSkill() or nil
        if base ~= nil and base ~= self then
            return base:getAttackZhaoComb()
        end

        return nil
    end

    return list[FightUtil:random(1, table.getn(list))]
end

function SelfCreatedBasicFightSkill:getAutoZhaoCombByLvMax()
    local list = self:getAutoZhaoCombs()

    if MapIsEmpty(list) then
        local character = self:getCharacter()
        local base = character and character:getBaseAttackSkill() or nil
        if base ~= nil and base ~= self then
            return base:getAutoZhaoCombByLvMax()
        end

        return nil
    end

    return list[table.getn(list)]
end
--@endregion

return class("SelfCreatedBasicFightSkill", {BasicFightSkill}, SelfCreatedBasicFightSkill)
