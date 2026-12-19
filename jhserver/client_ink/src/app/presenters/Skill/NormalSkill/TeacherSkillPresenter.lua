local class = require("third.class.NewClass")

local BaseSkillInfoPopPresenter = require("app.presenters.Skill.BaseSkillInfoPopPresenter")

local SkillConst = require("app.models.skill.SkillConst")

local SkillClassifyManager = require("app.FightSystem.FightSkill.SkillClassifyManager")

local TeacherSkillPresenter = {}

function TeacherSkillPresenter:create()
    local p = TeacherSkillPresenter:new()
    p:init()
    return p
end

function TeacherSkillPresenter:init()
end

function TeacherSkillPresenter:showLayer()
    self.__role = self:getParentModel():getRole()
    self.__isHuashanPublicTeacher = self:getParentModel():isHuashanPublicTeacher()
    self.__teacher = self.__role:getAttr("consultTeacher")
    if self.__isHuashanPublicTeacher and self.__teacher == nil then
        self.__teacher = self.__role
    end

    self.__player = User:getRole()

    self.__skillId = self:getParentModel():getSkillId()

    self.__skillExp = self.__role:getSkillExp(self.__skillId)

    self.__skill = Skill:getSkill(self.__skillId)
    if self.__skill == nil then
        PopText("这项技能暂时无法请教。")
        return
    end

    self.__skillLv = self.__skill:getLv(self.__skillExp)
    -- ★ 2026-10-27：公共师傅按角色等级兜底后，界面上的“师父等级”也要同步，
    --   否则会出现“显示 1000/280 级但仍能请教”的自相矛盾。
    if self.__isHuashanPublicTeacher then
        local _roleLv = tonumber(self.__player:getAttr("lv")) or 0
        if _roleLv > self.__skillLv then
            self.__skillLv = _roleLv
        end
    end

    local name = self.__skill:getName()

    local desc = self.__skill:getStageDsc(self.__role)

    local dsc = self.__skill:getDsc()

    self:__initBut1()

    self:__initBut2()

	self.__ui:setName(name)
	self.__ui:setSkillStageDsc(desc)
	self.__ui:setSkillDetailDsc(dsc)
    self:__setSkillExpDsc()
    self.__ui:setThirdTypeVisible(false)
    self.__ui:setUseTipVisible(true)
	self.__ui:setImageBackFunc(function()
        if self.__backFunc then
            self.__backFunc()
        end
		self.__ui:hide(true)
	end)

    self.__ui:show(true)
end

function TeacherSkillPresenter:setSkillZhaoList(zhaoList)
    self.__ui:setActiveZhaoList(zhaoList)
end

function TeacherSkillPresenter:__getConsultInfo(times)
    return Skill:getConsultInfo(self.__player, self.__skillId, times, self.__teacher)
end

function TeacherSkillPresenter:__setSkillExpDsc()
    local roleSkillLv = self.__player:getSkillLvWithRoleLvLimit(self.__skillId)
    if self.__skill:checkIsSpecialZhiShiSkill() then
        roleSkillLv = self.__player:getSpecialZhiShiSkillLv(self.__skillId)
    end

    local expDsc = roleSkillLv.."/"..self.__skillLv.."级"

    self.__ui:setSkillExpDsc(expDsc)
end

function TeacherSkillPresenter:__initBut1()
    local consultInfo = self:__getConsultInfo(10)
    local btn1 = nil
    local func1 = EMPTY_FUNC
    local costDesc1 = nil

    if consultInfo.canLearn == true then
        btn1 = "请十\n教次"
        func1 = function()
            Audio:playEffect("daAnNiu")
            Skill:consult(self.__player, self.__skillId, 10, self.__teacher)
            self:__initBut1()
            self:__initBut2()
            self:__setSkillExpDsc()
        end
        costDesc1 = "消耗" .. consultInfo.cost .. "点潜能"
	else
		-- ★ 2026-10-23（#2）：不可请教时把原因亮出来，不再"按钮凭空消失"
		costDesc1 = consultInfo.reason
    end

    self.__ui:setButton1(btn1, func1)
    self.__ui:setTextDesc1(costDesc1)
end

function TeacherSkillPresenter:__initBut2()
    local consultInfo = self:__getConsultInfo(1)
    local btn2 = nil
    local func2 = EMPTY_FUNC
    local costDesc2 = nil

    if consultInfo.canLearn == true then
        btn2 = "请一\n教次"
        func2 = function()
            Audio:playEffect("daAnNiu")
            Skill:consult(self.__player, self.__skillId, 1, self.__teacher)
            self:__initBut1()
            self:__initBut2()
            self:__setSkillExpDsc()
        end
        costDesc2 = "消耗" .. consultInfo.cost .. "点潜能"
	else
		costDesc2 = consultInfo.reason
    end

    self.__ui:setButton2(btn2, func2)
    self.__ui:setTextDesc2(costDesc2)
end

return class("TeacherSkillPresenter", {BaseSkillInfoPopPresenter}, TeacherSkillPresenter)
