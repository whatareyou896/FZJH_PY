local MeridianDebug = require("app.views.layer.DebugLayer.MeridianDebug.MeridianDebug")
local Meridian = require("app.models.Meridian.Meridian")

local MeridianDebugLayer = {}

function MeridianDebugLayer:showui(layer, backFunc)
    self.__layer = layer
    self.__backFunc = backFunc
    self.__layer.ListView:removeAllItems()
    self:__init()

    self.__layer:addButton("返回", backFunc)
end

function MeridianDebugLayer:__init()
    -- ★ 2026-10-23（#14）：快速冲穴 —— 自选固本属性（1/2/3），
    --   区别于 GM 面板「打通经脉」把每个穴道固定成第 3 属性。
    self:__addButton(
        "快速冲穴（自选属性）",
        function()
            self:__showFastAcupoint()
        end
    )
    self:__addButton(
        "从配置中重置成旧版本数据",
        function()
            local role = User:getRole()
            MeridianDebug:resetMerianImprintingsBefore20250121(role)

            PopText("重置成功")

            Game:restart()
        end
    )

    self:__addEditor(
        "（需重启）设置服务器记录天赋页解锁页数",
        "填写解锁页数(重启游戏生效)",
        function(editBox, text)
            local pageNum = tonumber(text)
            if type(pageNum) ~= "number" then
                PopText("请填写正确的数字")
                return
            end

            if pageNum < 1 then
                PopText("解锁页数不能小于1")
                return
            end

            HttpManagerEx:testSetMeridianPageNum(
                pageNum,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("设置成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:__addButton(
        "解锁天赋页",
        function()
            local pageIndex = User:getRole():getMeridianSystem():unlockMeridianImprintingPage()

            if pageIndex == -1 then
                PopText("天赋页已满")
                return
            end


            HttpManagerEx:testSetMeridianPageNum(
                pageIndex,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("新增天赋页" .. pageIndex .. "成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:__addButton(
        "经脉传承",
        function()
            local ImprintingInherit = require("app.models.Meridian.Inherit.ImprintingInherit"):create(User:getRole())

            if ImprintingInherit:needSelectMeridianImprintingForInherit() then
                PopupLayerController:showLayer(
                    "MeridianInheritPresenter",
                    function(presenter)
                        local ui = require("app.views.ui.Meridian.MeridianInheritUI"):create()
                        presenter:setInput(ImprintingInherit)
                        presenter:setUI(ui)
                        presenter:showPresenter()
                    end
                )
            else
                ImprintingInherit:initInheritDefaultSelectMeridianImprintingData()
                ImprintingInherit:inherit()
            end
        end
    )
end

function MeridianDebugLayer:__applyAcupoint(meridianIndex, selectNum)
    local role = User:getRole()
    local meridian = role:getAttr("meridian")
    if type(meridian) ~= "table" then
        meridian = {attrList = {}, meridianCount = 0, acupointCount = 0, attrTotal = {}}
    end
    meridian.attrList = meridian.attrList or {}
    local list = Meridian:getAcupointList(meridianIndex)
    if not list or #list <= 0 then
        return 0
    end
    -- 同一经脉的旧记录先清掉，再按所选属性重写
    local kept = {}
    for _, v in ipairs(meridian.attrList) do
        if v.meridianIndex ~= meridianIndex then
            table.insert(kept, v)
        end
    end
    meridian.attrList = kept
    for acupointIndex, _ in ipairs(list) do
        table.insert(meridian.attrList, {
            meridianIndex = meridianIndex,
            acupointIndex = acupointIndex,
            selectNum = selectNum,
        })
    end
    meridian.meridianCount = math.max(tonumber(meridian.meridianCount) or 0, meridianIndex - 1)
    if meridianIndex == (tonumber(meridian.meridianCount) or 0) + 1 then
        meridian.acupointCount = #list
    end
    meridian.acupointState = 7
    role:setAttr("meridian", meridian)
    Meridian:countGuBenAttrTotal(role)
    role:reInitMeridianSystem()
    return #list
end

function MeridianDebugLayer:__showFastAcupoint()
    local layer = self.__layer
    layer.ListView:removeAllItems()

    layer:addButton("返回", function()
        self:showui(layer, self.__backFunc)
    end)

    for n = 1, 3 do
        layer:addButton("全部经脉按第 " .. n .. " 属性冲穴", function()
            local total = 0
            for i = 1, 8 do
                total = total + self:__applyAcupoint(i, n)
            end
            local role = User:getRole()
            local meridian = role:getAttr("meridian")
            meridian.meridianCount = 8
            meridian.acupointState = 7
            role:setAttr("meridian", meridian)
            Meridian:countGuBenAttrTotal(role)
            role:reInitMeridianSystem()
            PopText("已按第 " .. n .. " 属性冲穴 " .. total .. " 个穴道")
        end)
    end

    layer:addEditor(
        "单条经脉冲穴（经脉序号|属性1-3）",
        "例：3|1（第 3 条经脉全按第 1 属性）",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入：经脉序号|属性")
                return
            end
            local parts = string.split(text, "|")
            local mi = tonumber(parts[1])
            local sn = tonumber(parts[2])
            if mi == nil or mi < 1 or mi > 8 or sn == nil or sn < 1 or sn > 3 then
                PopText("经脉 1-8，属性 1-3")
                return
            end
            local n = self:__applyAcupoint(mi, sn)
            PopText("经脉 " .. mi .. " 已冲 " .. n .. " 穴（属性 " .. sn .. "）")
        end
    )
end

function MeridianDebugLayer:__addButton(name, func)
    self.__layer:addButton(name, func)
end

function MeridianDebugLayer:__addEditor(name, placeholder, func)
    self.__layer:addEditor(name, placeholder, func)
end

return MeridianDebugLayer
