--[[
    author:Seven
    time:2024-01-24 12:05:13
    desc:
]]
local IConfigGetter = {}

--@desc:
--@author:Seven
--@time:2024-01-24 14:10:36
--@return [src.app.FightSystem.FightCharacterBuilder.PlayerBuilder.IFightCharacterAttrStrategyConfig#IFightCharacterAttrStrategyConfig]
function IConfigGetter:__getAttrGetterConfig()
end

function IConfigGetter:__getCharacterConfigClass()
end

local abstract = require("third.class.abstract")

local IFightCharacterBuilder = require("app.FightSystem.FightCharacterBuilder.IFightCharacterBuilder")

local FightCharacter = require("app.FightSystem.FightRole.NewFightCharacter")

local FightCommons = require("app.FightSystem.FightCommons")

local SkillConst = require("app.models.skill.SkillConst")

local SKILL_FIRST_TYPE = SkillConst.SkillFirstType

local SKILL_SECOND_TYPE = SkillConst.SkillSecondType

local ShenBingEffct = require("app.models.ShenBing.ShenBingEffct")

local ShenBingRes = require("app.models.ShenBing.ShenBingRes")

local EquipmentFactory = require("app.FightSystem.Factory.EquipmentFactory.EquipmentFactory")

local FightSkillFactory = require("app.FightSystem.FightSkill.Factory.FightSkillFactory")

local SkillHelper = require("app.models.skill.SkillHelper")

local SkillClassifyManager = require("app.FightSystem.FightSkill.SkillClassifyManager")

local SelfCreatedSkill = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkill.SelfCreatedSkill")

local SelfCreatedBasicFightSkill = require("app.FightSystem.FightSkill.SelfCreatedBasicFightSkill")

--@SuperType [src.app.FightSystem.FightCharacterBuilder.PlayerBuilder.APlayerFightCharacterBuilder#IConfigGetter]
local APlayerFightCharacterBuilder = {}

-- ★ 2026-12-09（玩家反馈：带 NPC 武学进轶闻战斗卡死 / 带自创进不去）：
--   新版战斗建造器以前对准备栏里的每门武学直接 `FightSkillFactory.createBasicFightSkill`：
--     · NPC / 废案武学在 `newbattle/demo/skillRes` 里没有条目 ⇒ 工厂 assert；
--     · 有 skillRes 但没有 `autoZhaoComb` 的攻击武学 ⇒ 开战后第一次出手 assert；
--   两者都会被战斗主循环/异步协程吞掉，玩家看到的就是“进不去”或“战斗卡死”。
--   这里统一按「先构造、再验证可实战、失败就跳过该槽位（回退基本武学）」处理。
local ATTACK_SECOND_TYPES = {
    [SKILL_SECOND_TYPE.QUAN_JIAO] = true,
    [SKILL_SECOND_TYPE.JIAN_FA] = true,
    [SKILL_SECOND_TYPE.DAO_FA] = true,
    [SKILL_SECOND_TYPE.GUN_FA] = true,
    [SKILL_SECOND_TYPE.AN_QI] = true,
    [SKILL_SECOND_TYPE.BIAN_FA] = true,
    [SKILL_SECOND_TYPE.SHUANG_CHI] = true,
    [SKILL_SECOND_TYPE.QIN_FA] = true
}

--@desc 自创武学数据在不同存档里有三种形状：按 skillId / 按书籍数据 id / 数组
local function getSelfCreatedSkillData(role, skillId)
    local all = role:getAttr("selfCreatedSkillData")
    if type(all) ~= "table" then
        return nil
    end

    local dataId = SkillHelper:skillIdToSelfCreatedSkillDataId(skillId)
    local rec = all[skillId] or all[dataId] or all[tonumber(dataId)]
    if type(rec) == "table" then
        return rec
    end

    for _, row in pairs(all) do
        if type(row) == "table" then
            local rowId = tostring(row.id or row.skillId or "")
            if rowId ~= "" and (rowId == tostring(dataId) or rowId == tostring(skillId)) then
                return row
            end
        end
    end

    return nil
end

--@desc 该技能放进新版战斗后是否真的能打（只验证，不修改技能）
local function canFightInNewBattle(skill, secondType)
    if skill == nil then
        return false
    end

    if secondType == SKILL_SECOND_TYPE.NEI_GONG then
        return true
    end

    if secondType == SKILL_SECOND_TYPE.QING_GONG or secondType == SKILL_SECOND_TYPE.ZHAO_JIA then
        local ok, ready = pcall(function()
            for _, hitPos in pairs(FightCommons.HIT_POS) do
                local class
                if secondType == SKILL_SECOND_TYPE.ZHAO_JIA then
                    class = skill:getParryClass(hitPos)
                else
                    class = skill:getDodgeClass(hitPos)
                end

                if class == nil then
                    return false
                end
            end

            return true
        end)

        return ok and ready
    end

    if ATTACK_SECOND_TYPES[secondType] then
        local ok, ready = pcall(function()
            local comb = skill:getAutoZhaoCombByLvMax()
            if comb == nil then
                return false
            end

            local zhaoList = comb:getAttackZhaoInfos()
            return zhaoList ~= nil and table.getn(zhaoList) > 0
        end)

        return ok and ready
    end

    return true
end

--@desc 构造一门准备武学；失败/不可实战返回 nil，由基本武学兜底
local function buildPrepFightSkill(role, skillId, secondType)
    local skillCfg = Skill:getSkill(skillId)
    if skillCfg == nil then
        print("[FightBuilder] 准备武学不存在，跳过：", tostring(skillId))
        return nil
    end

    local lv = math.max(role:getSkillLv(skillId), 1)
    local skill

    if skillCfg.type == SKILL_TYPE_SELFCREATE then
        local skillData = getSelfCreatedSkillData(role, skillId)
        local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(secondType)

        local ok, result = pcall(function()
            local selfSkill = SelfCreatedSkill:create(skillData)
            return SelfCreatedBasicFightSkill:create(selfSkill, skillId, baseSkillId, lv)
        end)

        if ok then
            skill = result
        else
            print("[FightBuilder] 自创武学构造失败，改用基本武学：", tostring(skillId), tostring(result))
        end

        if skill == nil then
            local okBase, baseSkill = pcall(FightSkillFactory.createBasicFightSkill, baseSkillId, lv)
            if okBase then
                skill = baseSkill
            end
        end
    else
        local ok, result = pcall(FightSkillFactory.createBasicFightSkill, skillId, lv)
        if ok then
            skill = result
        else
            print("[FightBuilder] 武学缺少新版战斗数据，跳过：", tostring(skillId), tostring(result))
        end
    end

    if skill == nil then
        return nil
    end

    if not canFightInNewBattle(skill, secondType) then
        print("[FightBuilder] 武学在新版战斗不可用，跳过该槽位：", tostring(skillId),
            " secondType=", tostring(secondType))
        return nil
    end

    return skill
end

function APlayerFightCharacterBuilder:setRole(role)
    self.__role = role
end

--@desc: 初始化角色属性
--@author:Seven
--@time:2023-02-21 10:20:51
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initAttr(character)
    self.__strategy = self:__getAttrGetterConfig()

    character:setAttr("id", self.__strategy:getRoleAttr("id"))

    character:setAttr("name", self.__strategy:getRoleAttr("name"))

    character:setAttr("lv", self.__strategy:getRoleAttr("lv"))

    character:setAttr("jingMax", self.__strategy:getRoleAttr("jingMax"))

    character:setAttr("looks", self.__strategy:getRoleAttr("looks"))

    character:setAttr("age", self.__strategy:getRoleAttr("age"))

    character:setAttr("qi", math.max(self.__strategy:getRoleAttr("qi"), 1))
    character:setAttr("qiMax", math.max(self.__strategy:getRoleAttr("qiMax"), 1))
    character:setAttr("qiLimit", self.__strategy:getRoleAttr("qiLimit"))

    character:setAttr("neili", self.__strategy:getRoleAttr("neili"))
    character:setAttr("neiliMax", self.__strategy:getRoleAttr("neiliMax"))
    character:setAttr("neiliLimit", self.__strategy:getRoleAttr("neiliLimit"))

    character:setAttr("str", self.__strategy:getRoleAttr("str"))
    character:setAttr("dex", self.__strategy:getRoleAttr("dex"))
    character:setAttr("con", self.__strategy:getRoleAttr("con"))
    character:setAttr("int", self.__strategy:getRoleAttr("int"))

    character:setAttr("strCondSkill", self.__strategy:getRoleAttr("strCondSkill"))
    character:setAttr("dexCondSkill", self.__strategy:getRoleAttr("dexCondSkill"))
    character:setAttr("conCondSkill", self.__strategy:getRoleAttr("conCondSkill"))
    character:setAttr("intCondSkill", self.__strategy:getRoleAttr("intCondSkill"))

    character:setAttr("zhengqi", self.__strategy:getRoleAttr("zhengqi"))

    character:setAttr("plusPoint", self.__strategy:getRoleAttr("plusPoint"))

    character:setSpecies(self.__strategy:getRoleAttr("species"))

    character:setFamilyID(self.__strategy:getRoleAttr("familyID"))
end

--@desc: 初始化基本技能
--@author:Seven
--@time:2023-02-21 10:41:49
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initBasicSkill(character)
    local FightSkillFactory = require("app.FightSystem.FightSkill.Factory.FightSkillFactory")

    local SkillClassifyManager = require("app.FightSystem.FightSkill.SkillClassifyManager")

    local baseSkillDict = {}

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.QUAN_JIAO)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseQuanjiaoSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.QUAN_JIAO] = baseQuanjiaoSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.JIAN_FA)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseSowrdSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.JIAN_FA] = baseSowrdSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.DAO_FA)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseKnifeSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.DAO_FA] = baseKnifeSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.GUN_FA)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseStickSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.GUN_FA] = baseStickSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.AN_QI)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseProjectileSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.AN_QI] = baseProjectileSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.BIAN_FA)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseScourgeSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.BIAN_FA] = baseScourgeSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.SHUANG_CHI)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseFunzerkerSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.SHUANG_CHI] = baseFunzerkerSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.QIN_FA)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseLyraSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.QIN_FA] = baseLyraSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.QING_GONG)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseDodgeSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.QING_GONG] = baseDodgeSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.NEI_GONG)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseNeigongSkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.NEI_GONG] = baseNeigongSkill

    local baseSkillId = SkillClassifyManager:getBaseSkillIdBySecondType(SKILL_SECOND_TYPE.ZHAO_JIA)
    local lv = math.max(self.__role:getSkillLv(baseSkillId), 1)
    local baseParrySkill = FightSkillFactory.createBasicFightSkill(baseSkillId, lv)
    baseSkillDict[SKILL_SECOND_TYPE.ZHAO_JIA] = baseParrySkill

    if not MapIsEmpty(baseSkillDict) then
        for base_type, baseSkill in pairs(baseSkillDict) do
            character:addBaseSkill(base_type, baseSkill)
        end
    end
end

--@desc: 初始化角色准备技能
--@author:Seven
--@time:2023-02-21 10:34:43
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initPrepSkillAndActiveSkill(character)

    local FightActiveSkillFactory = require("app.FightSystem.FightSkill.Factory.FightActiveSkillFactory")

    local ActiveSkillConf = require("app.FightSystem.Configuration.ActiveSkillConf")

    local pre_skill_map = {
        ["quanjiao1"] = SKILL_SECOND_TYPE.QUAN_JIAO,
        ["jianfa"] = SKILL_SECOND_TYPE.JIAN_FA,
        ["daofa"] = SKILL_SECOND_TYPE.DAO_FA,
        ["gunfa"] = SKILL_SECOND_TYPE.GUN_FA,
        ["anqi"] = SKILL_SECOND_TYPE.AN_QI,
        ["bianfa"] = SKILL_SECOND_TYPE.BIAN_FA,
        ["shuangchi"] = SKILL_SECOND_TYPE.SHUANG_CHI,
        ["qinfa"] = SKILL_SECOND_TYPE.QIN_FA,
        ["qinggong"] = SKILL_SECOND_TYPE.QING_GONG,
        ["neigong"] = SKILL_SECOND_TYPE.NEI_GONG,
        ["zhaojia"] = SKILL_SECOND_TYPE.ZHAO_JIA
    }

    for pre_id, second_type in pairs(pre_skill_map) do
        local skillId = self.__role:getPrepareSkill(pre_id)
        if skillId then
            local skill = buildPrepFightSkill(self.__role, skillId, second_type)

            if skill then
                character:addPrepSkill(second_type, skill)

                local okActive, activeIdList = pcall(function()
                    return skill:getActiveZhaos()
                end)
                if okActive and not MapIsEmpty(activeIdList) then
                    for _, actId in ipairs(activeIdList) do
                        local zhaoLv = self.__role:getSkillZhaoLv(actId)
                        -- 缺新战斗数据的主动技不放进战斗（用一次就 assert）
                        if zhaoLv > 0 and not ActiveSkillConf:isNotDeployedZhaoId(actId) then
                            local ok, activeSkill = pcall(
                                FightActiveSkillFactory.createPlayerFightActiveSkill, actId, zhaoLv)
                            if ok and activeSkill then
                                activeSkill:setCharacter(character)
                                character:addActiveSkill(activeSkill)
                            else
                                print("[FightBuilder] 主动技构造失败，跳过：", tostring(actId),
                                    tostring(activeSkill))
                            end
                        end
                    end
                end
            end
        end
    end
end

-- 知识类武学的功能需要逐步接入，不能一次性添加所有
local __konwledgeSkillIdList = FightCommons.ACCEPT_KONWLEDGE_SKILL
function APlayerFightCharacterBuilder:__initKonwledgeSkill(character)
    for _, skillId in ipairs(__konwledgeSkillIdList) do
        local role_skill = self.__role:getSkill(skillId)
        if role_skill ~= nil then
            local skill_exp = role_skill.exp or 0
            local skill = Skill:getSkill(skillId)
            if skill ~= nil then
                local lv = skill:getLv(skill_exp)
                local konwledgeFightSkill = FightSkillFactory.createKnowledgeFightSkill(skillId, lv)
                character:addKnowledgeSkill(skillId, konwledgeFightSkill)
            else
                error("unkonw Skill Id : " .. tostring(skillId))
            end
        end
    end
end

--@desc: 设置原始技能数据
--@author:Seven
--@time:2023-02-21 15:37:13
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initRawSkills(character)
    local inherit = require("third.inherit.inherit")

    local skillMap = self.__role:getSkills()

    character:setRawSkillMap(inherit({}, skillMap))
end

function APlayerFightCharacterBuilder:__createEquipWeapon()
    local weapon

    local role_weapon = self.__role:getEquipByName("weapon")
    if role_weapon then
        -- 存在准备了但背包中不存在该物品的情况
        local roleWeaponAttr = self.__role:getItemWithOnlyId(role_weapon.id)
        if roleWeaponAttr then
            local itemId = role_weapon.itemId
            if self.__role:isShengBing(itemId) then
                local item = self.__role:getOneItemByKey(role_weapon.itemId)
                local buffArray = ShenBingEffct:getFightBuffArray(item) -- 战斗常态buff
                local buffLauncherIdList = ShenBingEffct:getBuffLauncherIdList(item) -- 战斗buff添加器列表

                local itemTemplate = {
                    id = item.id, -- 物品id
                    damage = item:getWeaponDamage(self.__role),
                    protect = item.protect,
                    wanhaodu = item.wanhaodu,
                    cuilianCount = item.cuilianCount,
                    weight = item.weight,
                    rendu = item.rendu,
                    yindu = item.yindu,
                    name = item.name,
                    type2 = item:getCurrWeaponType2(),
                    type = item:getItemAttr("type"),
                    flyWeapon = item:getFlyWeapon(),
                    beflyWeapon = item:getBeFlyWeapon(),
                    breakWeapon = item:getBreakWeapon(),
                    brokenWeapon = item:getBrokenWeapon()
                }

                weapon = EquipmentFactory:createShenBingWeaponWithItem(role_weapon.id, itemTemplate, buffArray, buffLauncherIdList)
            else
                local item = self.__role:getOneItemByKey(role_weapon.itemId)
                weapon = EquipmentFactory:createWeaponWithItem(role_weapon.id, item)
            end
        else
            print("背包中未找到已准备的装备")
        end
    end

    return weapon
end

function APlayerFightCharacterBuilder:__createStandbyEquipWeapon()
    local weapon

    local role_weapon = self.__role:getPrepareWeapon()
    if role_weapon then
        -- 存在准备了但背包中不存在该物品的情况
        local roleWeaponAttr = self.__role:getItemWithOnlyId(role_weapon.id)
        if roleWeaponAttr then
            local itemId = role_weapon.itemId
            if self.__role:isShengBing(itemId) then
                local item = self.__role:getOneItemByKey(role_weapon.itemId)
                local buffArray = ShenBingEffct:getFightBuffArray(item)
                local buffLauncherIdList = ShenBingEffct:getBuffLauncherIdList(item)

                local itemAttr = {
                    id = item.id,
                    damage = item:getWeaponDamage(self.__role),
                    protect = item.protect,
                    wanhaodu = item.wanhaodu,
                    cuilianCount = item.cuilianCount,
                    weight = item.weight,
                    rendu = item.rendu,
                    yindu = item.yindu,
                    name = item.name,
                    type2 = item:getCurrWeaponType2(),
                    type = item:getItemAttr("type"),
                    flyWeapon = item:getFlyWeapon(),
                    beflyWeapon = item:getBeFlyWeapon(),
                    breakWeapon = item:getBreakWeapon(),
                    brokenWeapon = item:getBrokenWeapon()
                }

                weapon = EquipmentFactory:createShenBingWeaponWithItem(role_weapon.id, itemAttr, buffArray, buffLauncherIdList)
            else
                local item = self.__role:getOneItemByKey(role_weapon.itemId)
                weapon = EquipmentFactory:createWeaponWithItem(role_weapon.id, item)
            end
        end
    end

    return weapon
end

--@desc: 初始化角色装备
--@author:Seven
--@time:2023-02-21 10:48:55
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initEquipment(character)
    character:setEmptyHandWeapon(EquipmentFactory:createEmptyHandWeapon())

    character:setEquipWeapon(self:__createEquipWeapon())

    character:setStandbyWeapon(self:__createStandbyEquipWeapon())

    --@desc 除武器外的其它装备
    local parts = FightCommons.EQUIP_PART
    for _, part in pairs(parts) do
        if part ~= parts.WEAPON then
            local data = self.__role:getEquipByName(part)
            if data then
                local roleArmorAttr = self.__role:getItemWithOnlyId(data.id)
                if roleArmorAttr then
                    character:setEquipment(part, EquipmentFactory:createArmor(data.itemId))
                end
            end
        end
    end
end

--@desc: 初始化战斗拳脚系统
--@author:Seven
--@time:2023-02-21 11:39:44
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initFistFoot(character)
    local FightFistFootBranch = require("app.FightSystem.FightRole.FistFoot.FightFistFootBranch")

    local FightFistFootTechnique = require("app.FightSystem.FightRole.FistFoot.FightFistFootTechnique")

    local FightFistFootEffect = require("app.FightSystem.FightRole.FistFoot.FightFistFootEffect")

    local CharacterFistFootSystem = require("app.FightSystem.FightRole.FistFoot.CharacterFistFootSystem")

    local SkillClassifyManager = require("app.FightSystem.FightSkill.SkillClassifyManager")

    for _, b_type in ipairs(SkillClassifyManager:getQuanJiaoSkillClassifyTypes()) do
        local b_lv = self.__role:getFistFootSystem():getBranchLv(b_type)

        if b_lv > 0 then
            --@RefType [src.app.FightSystem.FightRole.FistFoot.FightFistFootBranch#FightFistFootBranch]
            local branch = FightFistFootBranch:create(b_type, b_lv)

            local t_list = self.__role:getFistFootSystem():getTechniquesByTypeFromClassMap(b_type)

            for _, v in ipairs(t_list) do
                --@RefType [src.app.models.FistFootSystem.FistFootTechniques.PlayerFistFootTechnique#PlayerFistFootTechnique]
                local v = v
                --@RefType [src.app.FightSystem.FightRole.FistFoot.FightFistFootTechnique#FightFistFootTechnique]
                local tech = FightFistFootTechnique:create(v:getTechniqueId(), v:getLevel())

                local effectList = v:getEffects()

                for _, e in ipairs(effectList) do
                    --@RefType [src.app.models.FistFootSystem.FistFootEffect.FistFootEffect#FistFootEffect]
                    local e = e
                    local f_effect = FightFistFootEffect:create(e:getPeculiarityid(), e:getLevel())

                    tech:addFistFootEffect(f_effect)
                end

                branch:insertTechnique(tech)
            end

            character:addFistFootBranch(branch)
        end
    end
end

--@desc: 初始化武学伤害抗性系统
--@author:Seven
--@time:2025-02-27 20:50:35
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initSkillResistance(character)
    --@RefType [src.app.models.Meridian.HiddenMeridianSystem.IHiddenMeridianSystem#IHiddenMeridianSystem]
    local hiddenMeridianSystem = self.__role:getHiddenMeridianSystem()

    local buffAttrMap = hiddenMeridianSystem:getHiddenMeridianBuffAttrs()

    for skillDamageResistanceId, infoMap in pairs(buffAttrMap) do
        for skillDamageResistanceType, value in pairs(infoMap) do
            if skillDamageResistanceType == "atkDamageClass" then
                character:addSkillAtkResistance(skillDamageResistanceId, value)
            elseif skillDamageResistanceType == "defDamageClass" then
                character:addSkillDefResistance(skillDamageResistanceId, value)
            end
        end
    end
end

--@desc: 加入外部携带的buff信息
--@author:Seven
--@time:2026-01-07 16:28:36
--@character: [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:__initCarryBuffs(character)
    if MapIsEmpty(self.__carrybuffs) then
        return
    end

    local CharacterCarryBuffWhenInit = require("app.FightSystem.FightRole.CharacterBuff.CharacterCarryBuffWhenInit")

    character:setCarryBuffHandler(CharacterCarryBuffWhenInit:create(character, self.__carrybuffs))
end

--@desc: 创建战斗角色
--@author:Seven
--@time:2023-02-20 21:34:28
--@return [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
function APlayerFightCharacterBuilder:buildCharacter()
    --@RefType [src.app.FightSystem.FightRole.NewFightCharacter#FightCharacter]
    local character = FightCharacter:create(self:__getCharacterConfigClass())

    self:__initAttr(character)
    self:__initBasicSkill(character)
    self:__initPrepSkillAndActiveSkill(character)
    self:__initKonwledgeSkill(character)
    self:__initRawSkills(character)
    self:__initEquipment(character)
    self:__initFistFoot(character)
    self:__initSkillResistance(character)
    self:__initCarryBuffs(character)

    character:init()

    return character
end

return abstract("APlayerFightCharacterBuilder", {IConfigGetter, IFightCharacterBuilder}, APlayerFightCharacterBuilder)
