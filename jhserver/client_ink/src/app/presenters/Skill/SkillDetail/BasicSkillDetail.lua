--[[
    author:Seven
    time:2022-11-02 20:27:03
    desc: 武功详情界面展示用model（匹配新版武学）

    TODO: 目前只用于棋局内技能详情展示，后续可转移至所有需要查看配置武学详情的界面使用
]]
local newClass = require("third.class.NewClass")

local BasicSkillManager = require("app.models.skill.BasicSkill.BasicSkillManager")

local BasicSkill = require("app.models.skill.BasicSkill.BasicSkill")

local SkillConst = require("app.models.skill.SkillConst")

local SkillClassifyManager = require("app.FightSystem.FightSkill.SkillClassifyManager")

local BasicActiveSkillManager = require("app.models.skill.BasicSkill.BasicActiveSkillManager")

local AnimResManager = require("app.FightSystem.ResourceManager.AnimResManager")

local Desc = require("app.FightSystem.FightBuff.Desc")

local LegacySkill = require("app.models.skill.Skill")

local SkillThirdType = SkillConst.SkillThirdType

--@desc 暂时程序写死，后续考虑配置到武学分类表
local WEAPON_REPLACE = {
    [tostring(SkillThirdType.JIAN_FA)] = "宝剑",
    [tostring(SkillThirdType.DAO_FA)] = "宝刀",
    [tostring(SkillThirdType.FU_FA)] = "斧子",
    [tostring(SkillThirdType.GUN_FA)] = "棍子",
    [tostring(SkillThirdType.QIANG_FA)] = "兵刃",
    [tostring(SkillThirdType.BIAN_FA)] = "鞭子",
    [tostring(SkillThirdType.AN_QI)] = "暗器",
    [tostring(SkillThirdType.SHUANG_CHI)] = "兵刃",
    [tostring(SkillThirdType.QIN_FA)] = "乐器"
}

local BasicSkillDetail = {}

function BasicSkillDetail:create(skillId)
    local p = BasicSkillDetail.new()

    return p:__init(skillId)
end

function BasicSkillDetail:__init(skillId)
    self.__skillId = skillId
    self.__fallback = false
    self.__autoZhaoCombList = {}
    self.__activeCombList = {}

    local ok = pcall(function()
        self.__basicSkill = BasicSkillManager:getBasicSkill(skillId)

        local isAttackType = false

        self:__walkSkillTypes(
            function(type_id)
                if BasicSkill.IsAttackType(type_id) == true then
                    isAttackType = true

                    return true
                end

                return false
            end
        )

        if isAttackType == true then
            local okComb, list = pcall(
                BasicSkillManager.getBasicSkillAutoZhaoCombinations,
                BasicSkillManager, self.__basicSkill:getId())
            self.__autoZhaoCombList = okComb and list or {}
        end

        for i, active_skill_id in ipairs(self.__basicSkill:getActiveZhaos()) do
            local activeZhaoCombination = BasicActiveSkillManager:getBasicActiveSkill(active_skill_id)

            table.insert(self.__activeCombList, activeZhaoCombination)
        end
    end)

    if not ok or not self.__basicSkill then
        -- 新战斗表只实装了 699/774 门。剩余旧武学/知识类仍应能打开详情：
        -- 名称与描述回退旧 Skill 表，动画/主动技留空，详情层不 assert。
        self.__fallback = true
        self.__basicSkill = nil
        self.__autoZhaoCombList = {}
        self.__activeCombList = {}
        self.__legacySkill = LegacySkill:getSkill(skillId)
        print("SkillDetail fallback: " .. tostring(skillId))
    end

    return self
end

function BasicSkillDetail:isFallback()
    return self.__fallback == true
end

function BasicSkillDetail:getName()
    if self.__fallback then
        local s = self.__legacySkill
        return s and s:getName() or tostring(self.__skillId or "")
    end
    return self.__basicSkill:getName()
end

function BasicSkillDetail:getSkillDetailText()
    if self.__fallback then
        local s = self.__legacySkill
        return s and s:getDsc() or ""
    end
    return self.__basicSkill:getDsc()
end

function BasicSkillDetail:getAutoZhaoList()
    return self.__autoZhaoCombList or {}
end

function BasicSkillDetail:getAttackAnimResIdList()
    if self.__fallback then
        return {}
    end
    local list = {}

    local ok = pcall(function()
        self:__walkZhaoCombList(
            function(v, index)
                --@RefType [src.app.models.skill.BasicSkill.AutoZhao.BasicAutoZhaoCombination#BasicAutoZhaoCombination]
                local autoComb = v

                local attackZhaoIdInfos = autoComb:getAtkList()

                for i, zhaoInfoId in ipairs(attackZhaoIdInfos) do
                    --@RefType [src.app.models.skill.BasicSkill.AutoZhao.BasicAutoZhaoInfo#BasicAutoZhaoInfo]
                    local zhaoInfo = BasicSkillManager:getBasicSkillAutoZhaoInfo(zhaoInfoId)
                    table.insert(list, zhaoInfo:getAnimResId())
                end
            end
        )
    end)
    return ok and list or {}
end

function BasicSkillDetail:getWeaponResId()
    if self.__fallback then
        return ""
    end
    local w_types = self.__basicSkill:getWeaponTypes()

    local count = table.getn(w_types)
    if count <= 0 then
        -- 少数攻击武学没有 weaponTypes；给空手分类，详情动画仍可打开。
        return require("app.FightSystem.FightRole.CharacterEquipment.WeaponTypesResManager"):getEmptyHandedId().id
    end

    local randIndex = math.random(1, count)

    return w_types[randIndex]
end

function BasicSkillDetail:getCombActionText(combZhaoId)
    if self.__fallback then
        return ""
    end
    local comb = nil

    self:__walkZhaoCombList(
        function(v, index)
            if v:getId() == combZhaoId then
                comb = v
                return true
            end
        end
    )

    if comb == nil then
        assert(false, "BasicSkillDetail:getCombDsc 获取招式组合错误，招式组合id：" .. combZhaoId)
    end

    local actionText = comb:getActionText()

    local replaceArray = {}
    table.insert(replaceArray, {"$N", "你"})
    table.insert(replaceArray, {"$n", "对方"})
    table.insert(replaceArray, {"$l", "身体"})

    self:__walkSkillTypes(
        function(skill_type_id)
            if BasicSkill.IsAttackType(skill_type_id) then
                local third_type = SkillClassifyManager:getClassifyThirdType(skill_type_id)
                table.insert(replaceArray, {"$Nw", Helper:getDef(WEAPON_REPLACE[tostring(third_type)], "")})
                return true
            end
        end
    )

    --@RefType [src.app.FightSystem.FightBuff.Desc#Desc]
    local desc_class = Desc:create(actionText, replaceArray)

    local desc = desc_class:getString()

    --@desc 去除颜色
    for _, v in ipairs(GetColorList()) do
        local s, e = string.find(desc, v.id)
        if s ~= nil and e ~= nil then
            desc = string.gsub(desc, v.id, "")
        end
    end

    return desc
end

function BasicSkillDetail:getSkillTypes()
    if self.__fallback then
        return {}
    end
    return self.__basicSkill:getSkillType()
end

function BasicSkillDetail:__walkSkillTypes(func)
    for _, skill_type_id in ipairs(self:getSkillTypes()) do
        if func(skill_type_id) == true then
            break
        end
    end
end

function BasicSkillDetail:getActiveSkillCombList()
    return self.__activeCombList or {}
end

function BasicSkillDetail:isShowAnim()
    if self.__fallback then
        return false
    end
    local isShowAnim = false

    self:__walkSkillTypes(
        function(type_id)
            if BasicSkill.IsAttackType(type_id) == true then
                isShowAnim = true

                return true
            end

            return false
        end
    )

    if not isShowAnim then
        return false
    end
    -- 有攻击分类但没有被动招式/动画时，不能进入 __initAnimArgs（会取空列表）。
    return #self:getAttackAnimResIdList() > 0
end

function BasicSkillDetail:__walkZhaoCombList(func)
    for i, v in ipairs(self.__autoZhaoCombList) do
        if func(v, i) == true then
            break
        end
    end
end

function BasicSkillDetail:getStandAnimName()
    if self.__fallback then
        return nil
    end
    local resId = self.__basicSkill:getBattleIdleAnim()
    if resId == 0 then
        return nil
    end

    return AnimResManager:getOtherAnimName(resId)
end

function BasicSkillDetail:getBattleRunAnim()
    if self.__fallback then
        return nil
    end
    return AnimResManager:getOtherAnimName(self.__basicSkill:getBattleRunAnim())
end

return newClass("BasicSkillDetail", {}, BasicSkillDetail)
