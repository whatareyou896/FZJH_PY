--[[
    author:Seven
    time:2022-11-03 16:09:30
    desc: 技能详情展示界面
]]
local BasicSkillDetailPresenter = class("BasicSkillDetailPresenter", LayerEx)

local BasicSkillDetail = require("app.presenters.Skill.SkillDetail.BasicSkillDetail")

local BattleSceneRes = require("script.newbattle.demo.battleSceneConf")["战斗场景"]

local AnimResManager = require("app.FightSystem.ResourceManager.AnimResManager")

local BattleConstConf = require("app.FightSystem.Configuration.BattleConstConf")

local WeaponTypesResManager = require("app.FightSystem.FightRole.CharacterEquipment.WeaponTypesResManager")

local FightFormula = require("app.FightSystem.FightFormula")

local SkillDetailAnimUI = require("app.views.ui.SkillUI.SkillDetailAnimUI")

local DEFAULT_ATTACK_ANIM_RES_ID = 11012
local defaultAttackAnimResIdCache = {}

-- 武器 ID 不在表里（例如旧武学的武器类型已删）时退回空手，详情仍能打开。
local function getWeaponResSafe(weaponId)
    local ok, res = pcall(WeaponTypesResManager.getWeaponInfo, WeaponTypesResManager, weaponId)
    if ok and res then
        return res
    end
    local okEmpty, empty = pcall(WeaponTypesResManager.getEmptyHandedId, WeaponTypesResManager)
    if not okEmpty or not empty then
        return nil
    end
    local okFallback, fallback = pcall(WeaponTypesResManager.getWeaponInfo,
        WeaponTypesResManager, empty.id)
    if okFallback then
        return fallback
    end
    return nil
end

-- 某个武器模组没有配置对应攻击动画时，从动画资源表取该模组的第一条攻击动作。
local function getDefaultAttackAnimResId(weaponModule)
    if weaponModule == nil or weaponModule == "" then
        return DEFAULT_ATTACK_ANIM_RES_ID
    end
    if defaultAttackAnimResIdCache[weaponModule] ~= nil then
        return defaultAttackAnimResIdCache[weaponModule]
    end

    local ok, info = pcall(AnimResManager.getAnimResInfo, AnimResManager)
    if ok and info and info.attack_anim then
        for _, res in pairs(info.attack_anim) do
            if res.weaponModule == weaponModule and tonumber(res.animResId) then
                defaultAttackAnimResIdCache[weaponModule] = res.animResId
                return res.animResId
            end
        end
    end

    defaultAttackAnimResIdCache[weaponModule] = DEFAULT_ATTACK_ANIM_RES_ID
    return DEFAULT_ATTACK_ANIM_RES_ID
end

function BasicSkillDetailPresenter:create()
    local p = BasicSkillDetailPresenter.new()
    return p:__init()
end

function BasicSkillDetailPresenter:__init()
    --@RefType [SkillDetailUI]
    self.__ui = require("app.views.ui.SkillUI.SkillDetailUI"):create()
    self.__ui:addTo(self)

    self:setVisible(false)

    self.__ui:setPanelBackClickFunc(
        function()
            self:hideLayer()
        end
    )

    self.__ui:setAnimAreaBackground(BattleSceneRes["默认通用"].fightBackground)

    return self
end

function BasicSkillDetailPresenter:__showLegacyDetail(role, skillId)
    local TuJianUtil = require("app.models.TuJian.TuJianUtil")
    local titalIndex = TuJianUtil:getSkillDefalutTuJianType(skillId)
    if titalIndex == false then
        titalIndex = nil
    end
    if not titalIndex and self.__basicSkillDetail:getLegacyType() == 2 then
        -- 废案战斗武学没有 wxclassify，但旧详情仍可用通用拳脚动作演示。
        titalIndex = "quan"
    end
    PopupLayerController:showLayer("TuJianSkillInFoPopLayer", function(layer)
        layer:setRole(role)
        layer:setName(self.__basicSkillDetail:getName())
        layer:setSkillDetailDsc(self.__basicSkillDetail:getSkillDetailText())
        layer:setActiveZhaoList(role:getSkillZhaoList(skillId) or {})
        layer:playWuXueAnim(skillId, titalIndex)
        layer:setAutoZhaoDsc(skillId, titalIndex,
            role:getSkillStatus(skillId) == SKILL_STATE_GRASP)
        layer:showLayer()
    end)
end

function BasicSkillDetailPresenter:showLayer(role, skillId)
    if role == nil then
        assert(false, "BasicSkillDetailPresenter:showLayer 参数错误，角色参数不可为空")
    end

    self.__role = role

    --@RefType [src.app.presenters.Skill.SkillDetail.BasicSkillDetail#BasicSkillDetail]
    self.__basicSkillDetail = BasicSkillDetail:create(skillId)

    -- 新战斗表未实装的旧武学/知识类：详情回退旧版 TuJian 面板，
    -- 至少名称、描述、主动技列表与老动画仍可用。
    if self.__basicSkillDetail:isFallback() then
        self:__showLegacyDetail(role, skillId)
        return
    end

    local ok, err = pcall(function()
        self:__initTitle()
        self:__initSkillDetailText()
        self:__initActiveSkillDetail()
        self:__initAutoZhaoCombDetail()
    end)
    if not ok then
        print("BasicSkillDetail init fallback: " .. tostring(skillId) .. " / " .. tostring(err))
        self:__showLegacyDetail(role, skillId)
        return
    end

    local okAnim, animErr = pcall(function()
        self:__initAnimArea()
    end)
    if not okAnim then
        print("BasicSkillDetail anim fallback: " .. tostring(skillId) .. " / " .. tostring(animErr))
        self.__ui:setAnimAreaVisible(false)
    end

    self.__moveTime = 0

    self:show(
        function()
            if self.__basicSkillDetail:isShowAnim() then
                self.__handle =
                    self:schedule(
                    function(ft)
                        if self.__rightAnim and self.__leftAnim then
                            self.__leftAnim:update(ft)
                            self.__rightAnim:update(ft)

                            self["__" .. self.__currUpdateFuncName](self, ft)
                        end
                    end,
                    1 / 30
                )
            end
        end
    )
end

function BasicSkillDetailPresenter:__initTitle()
    self.__ui:setTitleName(self.__basicSkillDetail:getName())
    self.__ui:titleEnableOutline(cc.c4b(31, 31, 31), 5)
end

function BasicSkillDetailPresenter:__initSkillDetailText()
    self.__ui:setSkillDetailText(self.__basicSkillDetail:getSkillDetailText())
end

function BasicSkillDetailPresenter:__initActiveSkillDetail()
    self.__ui:setSecondTitleName("特殊招式：")

    self.__ui:clearSecondDetailList()

    local activeCombList = self.__basicSkillDetail:getActiveSkillCombList()

    --@desc 临时列表
    local temp_list = {}
    for i, v in ipairs(activeCombList) do
        --@RefType [src.app.models.skill.BasicSkill.BasicActiveSkill#BasicActiveSkill]
        local activeComb = v
        table.insert(temp_list, activeComb)
        if i % 2 == 0 or i == table.getn(activeCombList) then
            local itemPanel = self.__ui:createNewSecondItemPanel()

            for comb_index, comb in ipairs(temp_list) do
                --@RefType [src.app.models.skill.BasicSkill.BasicActiveSkill#BasicActiveSkill]
                local comb = comb

                local activeSkillPanel = self.__ui:createNewSecondItemDetailPanel()

                activeSkillPanel.Text_3:enableOutline(cc.c4b(0, 0, 0, 255), 5)
                activeSkillPanel.Text_3:setString(comb:getActiveName())

                if Helper:getDef(self.__role:getSkillZhaoExp(comb:getActiveId()), 0) <= 0 then
                    activeSkillPanel.Text_3:setTextColor(cc.c4b(123, 123, 123, 255))
                else
                    activeSkillPanel.Text_3:setTextColor(cc.c4b(208, 208, 208, 255))
                end

                if comb_index == 1 then
                    activeSkillPanel:setPosition(0, 0)
                else
                    activeSkillPanel:setPosition(350, 0)
                end
                activeSkillPanel:setVisible(true)

                activeSkillPanel:releaseFunc(
                    function()
                        PopupLayerController:showLayer(
                            "BasicActiveSkillDetailPresenter",
                            function(layer)
                                layer:showLayer(comb:getActiveId())
                            end
                        )
                    end
                )

                itemPanel:addChild(activeSkillPanel)
            end

            self.__ui:addSecondDetailListItem(itemPanel)

            temp_list = {}
        end
    end
end

function BasicSkillDetailPresenter:__initAutoZhaoCombDetail()
    local autoZhaoList = self.__basicSkillDetail:getAutoZhaoList()

    self.__ui:setThirdTitleName("被动招式：")

    local count = table.getn(autoZhaoList)
    if count > 0 then
        self.__ui:setThirdDetailVisible(true)
        self.__ui:setThirdDetailText("共有" .. Helper:numberCast(count) .. "招")
        self.__ui:setThirdDetailClickFunc(
            function()
                local desc = ""
                for _, autoZhao in ipairs(autoZhaoList) do
                    -- --@RefType[src.app.FightSystem.FightRole.AttackSystem.AutoSkill.AutoZhaoCombination#AutoZhaoCombination]
                    -- local autoZhao = autoZhao
                    desc = desc .. autoZhao:getZhaoIdText() .. ": " .. autoZhao:getZhaoName() .. "\n" .. self.__basicSkillDetail:getCombActionText(autoZhao:getId()) .. "\n  \n"
                end

                local DialogKlayer = require("app.views.layer.DialogLayer.DialogKLayer")

                local dialog = DialogKlayer:getInstance()

                dialog:hide()

                dialog:showLayer("CYN" .. self.__basicSkillDetail:getName() .. "武学招式：共有" .. Helper:numberCast(count) .. "招", desc)
            end
        )
    else
        self.__ui:setThirdDetailVisible(false)
    end
end

function BasicSkillDetailPresenter:__appendAttackAnim(animResId)
    local okName, attackAnim = pcall(
        AnimResManager.getAttackAnimName, AnimResManager, animResId, self.__weaponModule)
    if not okName or not attackAnim then
        return false
    end
    local okOffset, offset = pcall(
        AnimResManager.getAttackAnimOffset, AnimResManager, attackAnim)
    if not okOffset or offset == nil then
        offset = 0
    end
    table.insert(self.__attackAnimList, {attackAnim, offset})
    return true
end

function BasicSkillDetailPresenter:__initAnimArgs()
    --@desc 前跳执行的时间
    self.__moveTime = 0
    self.__leftAnimStartPos = cc.p(220, 174)
    self.__rightAnimStartPos = cc.p(794, 174)

    self.__attackAnimList = {}

    local attackerWeaponId = self.__basicSkillDetail:getWeaponResId()

    local weaponRes = getWeaponResSafe(attackerWeaponId)
    if weaponRes == nil then
        return false
    end

    self.__weaponModule = weaponRes.weaponModule

    self.__weaponSkin = weaponRes.weaponSkin

    local validCount = 0
    for i, v in ipairs(self.__basicSkillDetail:getAttackAnimResIdList()) do
        if self:__appendAttackAnim(v) then
            validCount = validCount + 1
        end
    end

    if validCount == 0 then
        local fallbackId = getDefaultAttackAnimResId(self.__weaponModule)
        if not self:__appendAttackAnim(fallbackId) then
            return false
        end
    end

    local firstOffset = self.__attackAnimList[1][2]

    self.__jumpForwardTargetPos = cc.p(self.__rightAnimStartPos.x - firstOffset, self.__rightAnimStartPos.y)

    self.__highest = math.abs((self.__jumpForwardTargetPos.x - self.__leftAnimStartPos.x)) / 1080 * 30

    self.__currUpdateFuncName = "animMoveUpdate"
    return true
end

function BasicSkillDetailPresenter:__animMoveUpdate(ft)
    if self.__moveTime == 0 then
        self.__leftAnim:playAnim(self.__runAnimName or self.__basicSkillDetail:getBattleRunAnim(), false)
    end

    local percent = math.min(self.__moveTime / (3 / 10), 1)
    local next_pos = FightFormula:jumpFoward(self.__leftAnimStartPos, self.__jumpForwardTargetPos, percent)
    local hight = FightFormula:jumpHeight(self.__highest, percent)
    self.__leftAnim:setPosition(next_pos.x, next_pos.y, hight)
    if percent >= 1 then
        self.__currUpdateFuncName = "animAttackUpdate"
        return
    end
    self.__moveTime = self.__moveTime + ft
end

function BasicSkillDetailPresenter:__animAttackUpdate(ft)
    if self.__currAttackIndex == nil then
        self.__currAttackIndex = 1
        self.__playing = false
    end

    if self.__playing == false then
        local offset = self.__attackAnimList[self.__currAttackIndex][2]
        self.__leftAnim:setPosition(self.__rightAnimStartPos.x - offset, self.__rightAnimStartPos.y, 0)

        self.__leftAnim:playAnim(
            self.__attackAnimList[self.__currAttackIndex][1],
            false,
            function()
                if self.__currAttackIndex == table.getn(self.__attackAnimList) then
                    self.__currAttackIndex = 1
                else
                    self.__currAttackIndex = self.__currAttackIndex + 1
                end
                self.__playing = false
            end
        )

        self.__leftAnim:setEventCallback(
            function(event)
                if event.name == "Hurt" then
                    self.__rightAnim:playAnim(AnimResManager:getOtherAnimName(BattleConstConf:get("hurtChestAnimScarecrow")))
                end
            end
        )
        self.__playing = true
    end
end

function BasicSkillDetailPresenter:__initAnimArea()
    if not self.__basicSkillDetail:isShowAnim() then
        self.__ui:setAnimAreaVisible(false)
        return
    end
    self.__ui:setAnimAreaVisible(true)

    if not self:__initAnimArgs() then
        self.__ui:setAnimAreaVisible(false)
        return
    end

    self.__standAnimName = self.__basicSkillDetail:getStandAnimName()
    self.__runAnimName = self.__basicSkillDetail:getBattleRunAnim()
    if self.__standAnimName == nil or self.__runAnimName == nil then
        self.__ui:setAnimAreaVisible(false)
        return
    end

    --@RefType [src.app.views.ui.SkillUI.SkillDetailAnimUI#SkillDetailAnimUI]
    self.__leftAnim = SkillDetailAnimUI:create(self.__ui:getNewAnimNode())
    self.__leftAnim:playAnim(self.__standAnimName, false)
    self.__leftAnim:setPosition(self.__leftAnimStartPos.x, self.__leftAnimStartPos.y, 0)
    self.__leftAnim:setWeaponSkin(self.__weaponSkin)

    --@RefType [src.app.views.ui.SkillUI.SkillDetailAnimUI#SkillDetailAnimUI]
    self.__rightAnim = SkillDetailAnimUI:create(self.__ui:getNewAnimNode())

    self.__rightAnim:setPosition(794, 174, 0)

    self.__rightAnim:setAnimScaleX(-1)

    self.__rightAnim:setSkeletonAnimationPosition(15, 0)

    self.__rightAnim:playAnim(AnimResManager:getOtherAnimName(BattleConstConf:get("battleIdleAnimScarecrow")), false)

    self.__ui:addAnimNode(self.__leftAnim:getNode())
    self.__ui:addAnimNode(self.__rightAnim:getNode())
end

function BasicSkillDetailPresenter:hideLayer()
    if self.__handle then
        self:unschedule(self.__handle)
        self.__handle = nil
    end

    PopupLayerController:hideLayer(
        "BasicSkillDetailPresenter",
        function(layer)
            self.__currAttackIndex = nil

            if self.__rightAnim and self.__leftAnim then
                self.__rightAnim:getNode():removeFromParent()
                self.__leftAnim:getNode():removeFromParent()
                self.__rightAnim = nil
                self.__leftAnim = nil
            end

            self:hide()
        end
    )
end

Helper:classDefNodeGetInstance(BasicSkillDetailPresenter)
return BasicSkillDetailPresenter
