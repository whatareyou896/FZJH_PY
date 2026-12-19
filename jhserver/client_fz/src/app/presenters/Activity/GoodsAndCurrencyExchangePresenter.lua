local GoodsAndCurrencyExchangePresenter = class("GoodsAndCurrencyExchangePresenter", cc.Layer)
local GoodsHelper = require("app.models.Store.GoodsHelper")
local CurrencyUtil = require("app.models.Currency.CurrencyUtil")

function GoodsAndCurrencyExchangePresenter:create()
    local p = GoodsAndCurrencyExchangePresenter:new()
    p:init()
    return p
end

function GoodsAndCurrencyExchangePresenter:init()
    self._actionUI = require("app.views.ui.ActionUI.GoodsAndCurrencyExchangeUI"):create()

    self._actionUI:addTo(self)

    local GoodsAndCurrencyExchange = require("app.models.Action.GoodsAndCurrencyExchange")

    self._actionUI:setButtonBack(
        function()
            self:hideLayer()
        end
    )

    self:__setRuleFunc()

    self._interactor = GoodsAndCurrencyExchange:create()
end

function GoodsAndCurrencyExchangePresenter:showLayer()
    self._role = User:getRole()

    self._interactor:setRole(self._role)

    --1 回收 2 兑换
    self.__dataIndex = 1 

    self:__initData(function()
        self:__initUI()
        self._actionUI:showUI()
    end)
end

function GoodsAndCurrencyExchangePresenter:setActionId(actionId)
    self._interactor:setActionId(actionId)
end

function GoodsAndCurrencyExchangePresenter:__initData(func)
    self._interactor:init(
        function()
            if func then
                func()
            end
        end
    )
end

function GoodsAndCurrencyExchangePresenter:__initUI()
    self._actionUI:setTextTitle(self._interactor:getActionName())
    self._actionUI:setDesc(self._interactor:getActionDesc())

    self._actionUI:setTitieFunc(1, function()
        if self.__dataIndex == 1 then
            return
        end
        self.__dataIndex = 1
        self:showListview()
        self._actionUI:setTitieBgVisible(2, true)
        self._actionUI:setTitieBgVisible(1, false)
    end)

    self._actionUI:setTitieVisible(2, false)
    self._actionUI:setTitie1PosX(390)
    self._actionUI:setTitieBgVisible(1, true)

    self:refreshUI()
end

function GoodsAndCurrencyExchangePresenter:refreshUI()
    local currencyResClass = CurrencyUtil:getCurrencyResClass(self._interactor:getCurrencyId())
    local dailyRecycleNum = self._interactor:getDailyRecycleNum()
    local timeRecycleNum = self._interactor:getTimeRecycleNum()

    if not dailyRecycleNum then
        self._actionUI:setTextStr(1, "")
    else
        self._actionUI:setTextStr(1, currencyResClass:getName().."本日获得上限："..tostring(dailyRecycleNum).."/"..tostring(self._interactor:getDailyLimit()))
    end

    if not timeRecycleNum then
        self._actionUI:setTextStr(2, "")
    else
        self._actionUI:setTextStr(2, currencyResClass:getName().."活动获得上限："..tostring(timeRecycleNum).."/"..tostring(self._interactor:getTimeLimit()))
    end
    
    self:showListview()
end

function GoodsAndCurrencyExchangePresenter:showListview()
    local uiList = {}
    if self.__dataIndex == 1 then
        uiList = self:__getRecycleUIList()
    elseif self.__dataIndex == 2 then
        uiList = self:__getExchangeUIList()
    end

    if MapIsEmpty(uiList) then
        local text = "当前已无可回收道具"

        if self.__dataIndex == 2 then
            text = "当前已无可兑换道具"
        end

        self._actionUI:setTextStr(3, text)
    else
        self._actionUI:setTextStr(3, "")
    end

    self._actionUI:showListView(uiList)
end

function GoodsAndCurrencyExchangePresenter:__getRecycleUIList()
    local goodsList = self._interactor:getRecycleList()

    local uiList = {}

    if MapIsEmpty(goodsList) == false then
        for i,v in ipairs(goodsList) do
            if v.maxCount > 0 then
                local recycleItem = self._role:getOneItemByKey(v.itemId)
                local roleCount = self._role:getItemCount(v.itemId)

                local currencyResClass = CurrencyUtil:getCurrencyResClass(self._interactor:getCurrencyId())
                local recycleItemName = recycleItem.name
                local text1 = recycleItemName
                local text2 = "剩余次数："..tostring(v.maxCount)
                local text3 = string.format("(每%s个可获得%s个%s)", v.costNum, v.exchangeNum, currencyResClass:getName())
                local icon = v.icon
            
                local func = function()
                    if roleCount <= 0 then
                        PopText("没有"..recycleItemName)
                        return
                    end

                    local isTrue, limitNum, limitMsg = self._interactor:checkIsOverLimit(1)

                    if isTrue then
                        PopText("已达到"..currencyResClass:getName()..limitMsg.."最高可获得上限，无法回收")
                        return
                    end

                    local info = {}

                    local maxRecycleCount = v.maxCount
                
                    if v.limit then
                        maxRecycleCount = v.limit
                    else
                        if roleCount < maxRecycleCount then
                            maxRecycleCount = roleCount
                        end
                    end

                    info.priceName = currencyResClass:getName()
                    info.price = v.exchangeNum
                    info.unitCount = v.costNum
                    info.maxCount = maxRecycleCount
                    info.dsc = "    " .. recycleItem:getDsc()
                    info.name = recycleItemName
                    info.text1 = "将获得："

                    if not v.limit then
                        info.text2 = ""
                    else
                        info.text2 = "本日回收限制："..tostring(v.recycleCount).."/"..tostring(v.limit)
                    end
                    
                    info.text3 = "剩余回收次数：" .. tostring(v.maxCount)
                    info.text4 = "总持有数量：" .. tostring(roleCount)

                    info.func = function(buyNumber)
                        self:__recycle(v, buyNumber)
                    end

                    self:__showRecycleSelectLayer(info)
                end

                table.insert(uiList, {text1 = text1, text2 = text2, text3 = text3, icon = icon, func = func})
            end
        end
    end

    return uiList
end

function GoodsAndCurrencyExchangePresenter:__showRecycleSelectLayer(selectInfo)
    PopupLayerController:showLayer(
        "StoreGoodsSelectPresenter",
        function(layer)
            layer:setTitle("回收详情")
            layer:setTextDesc_1(selectInfo.dsc)
            layer:setTextDesc_2("")
            layer:setTextDesc_3(selectInfo.name, selectInfo.unitCount)
			layer:setTextDesc_4()
            layer:setText_1Str(selectInfo.text1)
            layer:setItemName(selectInfo.name)
            layer:setUnitPrice(selectInfo.price)
            layer:setGoodsUnitCount(selectInfo.unitCount)
            layer:setPriceName(selectInfo.priceName)
            layer:setText_2Str(tostring(selectInfo.price) .. selectInfo.priceName)
            layer:setBuyNumber(1)
            layer:setMaxBuyNumber(selectInfo.maxCount)
            layer:setLimitBuyNumber(selectInfo.limitCount)
            layer:setSelectText(tostring(1) .. "/" .. tostring(selectInfo.maxCount))
            layer:setText_3Str(Helper:getDef(selectInfo.text2, ""))
            layer:setText_4Str(Helper:getDef(selectInfo.text3, ""))
            layer:setText_5Str(Helper:getDef(selectInfo.text4, ""))

            layer:setButton_1Func(
                function(buyNumber)
                    if selectInfo.func then
                        selectInfo.func(buyNumber)
                    end
                end
            )

            layer:setButton_2Func(
                function()
                    layer:hideLayer()
                end
            )

            layer:showLayer()
        end
    )
end

function GoodsAndCurrencyExchangePresenter:__recycle(data, count)
    local recycleItem = self._role:getOneItemByKey(data.itemId)
    local currencyResClass = CurrencyUtil:getCurrencyResClass(self._interactor:getCurrencyId())

    local costNum = count * data.costNum
    local getNum = count * data.exchangeNum
    local currencyName = currencyResClass:getName()
    local recycleItemName = recycleItem.name

    local DialogALayer = require("app.views.layer.DialogLayer.DialogALayer")
    local dialog = DialogALayer:getInstance()
    dialog:show( "是否确认回收"..recycleItemName.."x"..tostring(costNum).."获得"..currencyName.."x"..tostring(getNum).."("..currencyResClass:getDesc()..")")
    dialog:setBack(false)

    dialog:setButton1("确定", function()
        if self._role:getItemCount(data.itemId) < costNum then
                PopText(recycleItemName.."不足，回收失败")
                return
            end

        local isTrue, limitNum, limitMsg = self._interactor:checkIsOverLimit(getNum)

        if isTrue then
            local dialog = DialogALayer:getInstance()
            local str = string.format("获得的%sx%s，将突破%s的%s最高可获得上限，超出部分将不计入%s数量，是否确认兑换？",currencyName,getNum,currencyName,limitMsg,currencyName)
            dialog:show(str)
            dialog:setBack(false)
            dialog:setButton1("确定", function()
                self._interactor:recycle(data.id, count, function()
                    local successText = string.format("成功回收%s×%s，获得%s×%s",recycleItemName, costNum, currencyName, limitNum)

                    PopText(successText)

                    self._interactor:init(function()
                        self:refreshUI()
                    end)
                end)
            end)

            dialog:setButton2("取消", function()
                dialog:hide()
            end)

            dialog:setWeChatVisible(false)
        else
            self._interactor:recycle(data.id, count, function()
                local successText = string.format("成功回收%s×%s，获得%s×%s",recycleItemName, costNum, currencyName, getNum)

                PopText(successText)
                
                self._interactor:init(function()
                    self:refreshUI()
                end)
            end)
        end

    end)

    dialog:setButton2("取消", function()
        dialog:hide()
    end)

    dialog:setWeChatVisible(false)
end

function GoodsAndCurrencyExchangePresenter:__getExchangeUIList()
end

function GoodsAndCurrencyExchangePresenter:__exchange()
end

function GoodsAndCurrencyExchangePresenter:hideLayer()
    PopupLayerController:hideLayer(
        "GoodsAndCurrencyExchangePresenter",
        function(layer)
            self._actionUI:hideUI()
        end
    )
end

function GoodsAndCurrencyExchangePresenter:initRule(ruleInfo)
	self.__ruleInfo = ruleInfo
end

function GoodsAndCurrencyExchangePresenter:__setRuleFunc()
	self._actionUI:setButtonRuleFunc(function()
        self:__showRule()
    end)
end

function GoodsAndCurrencyExchangePresenter:__showRule()
	PopupLayerController:showLayer("ActionRuleUI",function(layer)
        layer:showUI()
        layer:setTextTitle("活动规则")
        layer:showPanel_1(self.__ruleInfo)
        layer:setButtonBack(function()
            PopupLayerController:hideLayer("ActionRuleUI",function(layer)
                layer:hideUI()
            end)
        end)
    end)
end

Helper:classDefNodeGetInstance(GoodsAndCurrencyExchangePresenter)

return GoodsAndCurrencyExchangePresenter
