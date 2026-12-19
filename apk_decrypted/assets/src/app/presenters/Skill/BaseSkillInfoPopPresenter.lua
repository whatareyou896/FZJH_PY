local ISkillInfoPopPresenter = require("app.presenters.Skill.interface.ISkillInfoPopPresenter")

local abstract = require("third.class.abstract")

local BaseSkillInfoPopPresenter = {
    __backFunc = EMPTY_FUNC
}

function BaseSkillInfoPopPresenter:setUI(ui)
    self.__ui = ui
end

function BaseSkillInfoPopPresenter:getUI()
    return self.__ui
end

function BaseSkillInfoPopPresenter:setParentPresenter(parentPresenter)
    self.__parentPresenter = parentPresenter
end

function BaseSkillInfoPopPresenter:getParentPresenter()
    return self.__parentPresenter
end

function BaseSkillInfoPopPresenter:getParentModel()
    return self.__parentPresenter:getViewModel()
end

function BaseSkillInfoPopPresenter:setBackFunc(func)
    self.__backFunc = func
end

function BaseSkillInfoPopPresenter:updateSkin(skin_config)
    if self.__ui and self.__ui.updateSkin then
        self.__ui:updateSkin(skin_config)
    end
end

-- 任意武学详情面板初始化异常时，至少用旧 TuJian 面板展示名称/描述，
-- 避免「点了没反应 / 整个武学页打不开」。
function BaseSkillInfoPopPresenter:showFallbackSkillInfo()
    local model = self:getParentModel()
    if model == nil then
        return
    end
    local skillId = model:getSkillId()
    local role = model:getRole()
    local skill = Skill and Skill:getSkill(skillId) or nil
    local name = skill and skill:getName() or tostring(skillId)
    local dsc = skill and skill:getDsc() or ""

    PopupLayerController:showLayer("TuJianSkillInFoPopLayer", function(layer)
        if role ~= nil then
            layer:setRole(role)
        end
        layer:setName(name)
        layer:setSkillDetailDsc(dsc)
        layer:setActiveZhaoList(role and role:getSkillZhaoList(skillId) or {})
        layer:playWuXueAnim(skillId, nil)
        layer:setAutoZhaoDsc(skillId, nil, false)
        layer:showLayer()
    end)
end

return abstract("BaseSkillInfoPopPresenter", {ISkillInfoPopPresenter}, BaseSkillInfoPopPresenter)
