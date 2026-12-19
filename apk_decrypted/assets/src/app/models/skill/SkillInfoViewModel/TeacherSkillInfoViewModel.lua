local class = require("third.class.NewClass")

local BaseSkillInfoViewModel = require("app.models.skill.SkillInfoViewModel.BaseSkillInfoViewModel")

local TeacherSkillInfoViewModel = {}

function TeacherSkillInfoViewModel:create(role)
    local p = TeacherSkillInfoViewModel:new()
    p:init(role)
    return p
end

function TeacherSkillInfoViewModel:init(role)
    self:setRole(role)
    self.__isHuashanPublicTeacher = false

    self:__initRoleSkillList()
end

function TeacherSkillInfoViewModel:setHuashanPublicTeacher(isPublicTeacher)
    self.__isHuashanPublicTeacher = isPublicTeacher == true
end

function TeacherSkillInfoViewModel:isHuashanPublicTeacher()
    return self.__isHuashanPublicTeacher == true
end

function TeacherSkillInfoViewModel:__initRoleSkillList()
    local name = self.__role:getName()
     
    local list = self.__role:skillSort()

    -- ★ 2026-12-03：师傅的 tSkills 全空/全坏时 skillSort 会返回 nil，
    --   旧面板继续把它交给 ipairs 会崩。给空表让「师父的技能」正常显示为空。
    self.__skillListTab = {
        {name = name,list = list or {}}
    }
end

return class("TeacherSkillInfoViewModel", {BaseSkillInfoViewModel}, TeacherSkillInfoViewModel)