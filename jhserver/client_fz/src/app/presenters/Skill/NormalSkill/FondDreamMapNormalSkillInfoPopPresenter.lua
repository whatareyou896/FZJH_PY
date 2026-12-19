local class = require("third.class.NewClass")

local MapNormalSkillInfoPopPresenter = require("app.presenters.Skill.NormalSkill.MapNormalSkillInfoPopPresenter")

local SelfCreatedSkillConstants = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillConstants")

local FondDreamMapNormalSkillInfoPopPresenter = {}

function FondDreamMapNormalSkillInfoPopPresenter:create()
    local p = FondDreamMapNormalSkillInfoPopPresenter:new()
    p:init()
    return p
end

function FondDreamMapNormalSkillInfoPopPresenter:__showNormalMapSkilInfo()
    -- ★ 2026-10-26：废案残骸用正典 id 进新战斗详情（newbattle 没有废案的招式表）。
    local displayId = self.__skillId
    local okSkill, Skill = pcall(function() return require("app.models.skill.Skill") end)
    if okSkill and Skill and Skill.getCanonicalSkillId then
        local okCid, cid = pcall(function() return Skill:getCanonicalSkillId(self.__skillId) end)
        if okCid and cid then
            displayId = cid
        end
    end
    PopupLayerController:showLayer("BasicSkillDetailPresenter",function (layer)
        layer:showLayer(self.__role,displayId)
    end)
end

return class("FondDreamMapNormalSkillInfoPopPresenter", {MapNormalSkillInfoPopPresenter}, FondDreamMapNormalSkillInfoPopPresenter)
