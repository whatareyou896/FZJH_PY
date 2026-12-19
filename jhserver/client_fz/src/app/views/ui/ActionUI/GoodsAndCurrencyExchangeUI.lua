local GoodsAndCurrencyExchangeUI = class("GoodsAndCurrencyExchangeUI", LayerEx)

function GoodsAndCurrencyExchangeUI:create()
    local p = GoodsAndCurrencyExchangeUI:new()
    p:init()
    return p
end

function GoodsAndCurrencyExchangeUI:init()
    self._UI = require("Layer/ActionUI/GoodsAndCurrencyExchangeUI.lua").create()["root"]

    self._UI:addTo(self)

    Helper:convertUIByParent(self)

    self.ListView_item:setScrollBarEnabled(false)

    self:setVisible(false)
end

function GoodsAndCurrencyExchangeUI:showUI()
    self:show()
end

function GoodsAndCurrencyExchangeUI:hideUI()
    self:hide()
end

function GoodsAndCurrencyExchangeUI:setButtonBack(func)
    self.Button_back:releaseFunc(
        function()
            func()
        end
    )
end

function GoodsAndCurrencyExchangeUI:setTextTitle(title)
    self.Text_title:setString(Helper:getDef(title, ""))
end

function GoodsAndCurrencyExchangeUI:setDesc(desc)
    self.Text_desc:setString(Helper:getDef(desc, ""))
end

function GoodsAndCurrencyExchangeUI:showListView(listData)
    self.ListView_item:removeAllItems()

    if MapIsEmpty(listData) == true then
        return
    end

    for k, info in ipairs(listData) do
        if math.mod(k, 2) == 0 then
            local panel = self.ListView_item:getItem(#self.ListView_item:getItems() - 1)
            local item = self:__cloneItem()
            self:__initItem(item, info)
            panel:addChild(item)
            item:setPosition(512,0)
        else
            local panel = self:__cloneItemPanel()
            self.ListView_item:pushBackCustomItem(panel)
            local item = self:__cloneItem()
            self:__initItem(item, info)
            panel:addChild(item)
            item:setPosition(10,0)
        end
    end
end

function GoodsAndCurrencyExchangeUI:setTitieFunc(index, func)
    if self["Panel_title_"..tostring(index)] then
        self["Panel_title_"..tostring(index)].Text_1:releaseFunc(function()
            if func then
                func()
            end
        end)
    end
end

function GoodsAndCurrencyExchangeUI:setTitieBgVisible(index, visible)
    visible = Helper:getDef(visible,false)

    if self["Panel_title_"..tostring(index)] then
        self["Panel_title_"..tostring(index)].Image_bg:setVisible(visible)
        self["Panel_title_"..tostring(index)].Panel_bg:setVisible(visible)
    end
end

function GoodsAndCurrencyExchangeUI:setTitieVisible(index, visible)
    visible = Helper:getDef(visible,false)

    if self["Panel_title_"..tostring(index)] then
        self["Panel_title_"..tostring(index)]:setVisible(visible)
    end
end

function GoodsAndCurrencyExchangeUI:setTitie1PosX(posx)
    self.Panel_title_1:setPositionX(posx)
end

function GoodsAndCurrencyExchangeUI:setTextStr(index, text)
    text = Helper:getDef(text,"")
    if self["Text_"..tostring(index)] then
        self["Text_"..tostring(index)]:setString(text)
    end
end

function GoodsAndCurrencyExchangeUI:setButtonRuleFunc(func)
    self.Image_rule:releaseFunc(function()
        if func then
            func()
        end
    end)
end

function GoodsAndCurrencyExchangeUI:__cloneItemPanel()
    local itemUI = self.Panel_itemPanel:clone()
    Helper:convertUIByParent(itemUI)
    return itemUI
end

function GoodsAndCurrencyExchangeUI:__cloneItem()
    local itemUI = self.Panel_item:clone()
    Helper:convertUIByParent(itemUI)
    return itemUI
end

function GoodsAndCurrencyExchangeUI:__initItem(item, itemInfo)
    item.Text_name:setString(itemInfo.text1)
    item.Text_num:setString(itemInfo.text2)
    item.Text_tip:setString(itemInfo.text3)
    item.Image_icon:loadTexture(itemInfo.icon)
    item:releaseFunc(
            function()
                if itemInfo.func then
                    itemInfo.func()
                end
            end
        )
end

return GoodsAndCurrencyExchangeUI
