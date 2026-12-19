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

-- 新战斗表缺动画/武器时，详情使用通用动作，保证面板始终能打开。
local DEFAULT_STAND_ANIM_RES_ID = 1000       -- Kenpo/Normal/stand
local DEFAULT_RUN_ANIM_RES_ID = 11002        -- Kenpo/Hand/jumpforward
local DEFAULT_ATTACK_ANIM_RES_ID = 11012     -- Kenpo/Normal/attack1 / EmptyHanded

local function getSafeOtherAnimName(resId)
    local id = tonumber(resId)
    if id == nil or id <= 0 then
        return nil
    end
    local ok, animName = pcall(AnimResManager.getOtherAnimName, AnimResManager, id)
    return ok and animName or nil
end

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
    self.__hasNativeAttackAnim = false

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

        for i, active_skill_id in ipairs(self.__basicSkill:getDetailActiveZhaos()) do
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

function BasicSkillDetail:isAttackSkill()
    if self.__fallback or not self.__basicSkill then
        return false
    end
    local isAttack = false
    self:__walkSkillTypes(
        function(type_id)
            if BasicSkill.IsAttackType(type_id) == true then
                isAttack = true
                return true
            end
            return false
        end
    )
    return isAttack
end

function BasicSkillDetail:__defaultDetailText()
    local name = self:getName()
    if name == nil or name == "" then
        name = "该武学"
    end

    -- 旧版遗留武学（铁信商决/双林铁布功变体）没有独立图鉴描述：
    -- 用旧表里真实存在的主动技名称+描述拼一份，避免详情区空白。
    local details = {}
    local okList, zhaoList = pcall(
        LegacySkill.getSkillZhaoList, LegacySkill, self.__skillId)
    if okList and type(zhaoList) == "table" then
        for _, zhao in ipairs(zhaoList) do
            local okName, zhaoName = pcall(zhao.getName, zhao)
            local okDesc, zhaoDesc = pcall(zhao.getDesc, zhao)
            if okName and zhaoName and zhaoDesc and tostring(zhaoDesc) ~= "" then
                table.insert(details, tostring(zhaoName) .. "：" .. tostring(zhaoDesc))
            end
        end
    end

    if #details > 0 then
        return "HIW" .. name .. "NOR\n\n旧版武学。主动技：\n" .. table.concat(details, "\n")
    end
    return "HIW" .. name .. "NOR\n\n该武学暂无独立图鉴描述。"
end

function BasicSkillDetail:getLegacyType()
    if self.__legacySkill then
        return self.__legacySkill.type
    end
    return nil
end

function BasicSkillDetail:getName()
    if self.__fallback then
        local s = self.__legacySkill
        return s and s:getName() or tostring(self.__skillId or "")
    end
    return self.__basicSkill:getName()
end

function BasicSkillDetail:getSkillDetailText()
    local text = nil
    if self.__fallback then
        local s = self.__legacySkill
        text = s and s:getDsc() or nil
    else
        text = self.__basicSkill:getDsc()
    end
    if text == nil or tostring(text):match("^%s*$") then
        return self:__defaultDetailText()
    end
    return text
end

function BasicSkillDetail:getAutoZhaoList()
    return self.__autoZhaoCombList or {}
end

function BasicSkillDetail:getAttackAnimResIdList()
    if self.__fallback then
        return {}
    end
    local list = {}

    pcall(function()
        self:__walkZhaoCombList(
            function(v, index)
                --@RefType [src.app.models.skill.BasicSkill.AutoZhao.BasicAutoZhaoCombination#BasicAutoZhaoCombination]
                local autoComb = v

                local okAtk, attackZhaoIdInfos = pcall(autoComb.getAtkList, autoComb)
                if not okAtk or type(attackZhaoIdInfos) ~= "table" then
                    return
                end

                for i, zhaoInfoId in ipairs(attackZhaoIdInfos) do
                    --@RefType [src.app.models.skill.BasicSkill.AutoZhao.BasicAutoZhaoInfo#BasicAutoZhaoInfo]
                    local okInfo, zhaoInfo = pcall(
                        BasicSkillManager.getBasicSkillAutoZhaoInfo,
                        BasicSkillManager, zhaoInfoId)
                    if okInfo and zhaoInfo then
                        local okId, animResId = pcall(zhaoInfo.getAnimResId, zhaoInfo)
                        if okId and tonumber(animResId) and tonumber(animResId) > 0 then
                            table.insert(list, animResId)
                        end
                    end
                end
            end
        )
    end)

    self.__hasNativeAttackAnim = #list > 0
    if #list == 0 and self:isAttackSkill() then
        -- 缺被动招式/武器的新战斗攻击武学：用空手通用攻击，不再隐藏动画区。
        return {DEFAULT_ATTACK_ANIM_RES_ID}
    end
    return list
end

function BasicSkillDetail:getWeaponResId()
    local emptyHanded = nil
    local okEmpty, weaponManager = pcall(function()
        return require("app.FightSystem.FightRole.CharacterEquipment.WeaponTypesResManager")
    end)
    if okEmpty and weaponManager then
        local okId, info = pcall(weaponManager.getEmptyHandedId, weaponManager)
        if okId and info then
            emptyHanded = info.id
        end
    end

    if self.__fallback or not self.__hasNativeAttackAnim then
        return emptyHanded or ""
    end
    local okTypes, w_types = pcall(self.__basicSkill.getWeaponTypes, self.__basicSkill)
    if not okTypes or type(w_types) ~= "table" then
        return emptyHanded or ""
    end

    local count = table.getn(w_types)
    if count <= 0 then
        -- 少数攻击武学没有 weaponTypes；给空手分类，详情动画仍可打开。
        return emptyHanded or ""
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
        return getSafeOtherAnimName(DEFAULT_STAND_ANIM_RES_ID)
    end
    local resId = self.__basicSkill:getBattleIdleAnim()
    return getSafeOtherAnimName(resId) or getSafeOtherAnimName(DEFAULT_STAND_ANIM_RES_ID)
end

function BasicSkillDetail:getBattleRunAnim()
    if self.__fallback then
        return getSafeOtherAnimName(DEFAULT_RUN_ANIM_RES_ID)
    end
    local resId = self.__basicSkill:getBattleRunAnim()
    return getSafeOtherAnimName(resId) or getSafeOtherAnimName(DEFAULT_RUN_ANIM_RES_ID)
end

return newClass("BasicSkillDetail", {}, BasicSkillDetail)
