local EquipGoodsInfoUI = class("EquipGoodsInfoUI", LayerEx)

local DialogELayer = require("app.views.layer.DialogLayer.DialogELayer")

function EquipGoodsInfoUI:create()
    local p = EquipGoodsInfoUI:new()
    p:init()
    return p
end

function EquipGoodsInfoUI:init()
    self._UI = require("Layer/GoodsInfo/EquipGoodsInfoUI.lua").create()["root"]

    self._UI:addTo(self)

    Helper:convertUIByParent(self)

    self:setVisible(false)
end

function EquipGoodsInfoUI:showUI()
    self:show()
end

function EquipGoodsInfoUI:hideUI()
    self:hide()
end

function EquipGoodsInfoUI:setTitle(text)
    self.Text_title:setString(text)
end

function EquipGoodsInfoUI:setNodeText(nodeName,text)
	if self[nodeName] then
		self[nodeName]:setString(text)
	end
end

function EquipGoodsInfoUI:setPanelWeaponAttrisVisible(isVisible)
	self.Panel_weaponAttr:setVisible(isVisible)
end

function EquipGoodsInfoUI:setButtonBackVisible(bool)
    self.Button_back:setVisible(bool)
end

function EquipGoodsInfoUI:setButtonBack(func)
    self.Button_back:releaseFunc(
        function()
            if func then
                func()
            end
        end
    )
end

function EquipGoodsInfoUI:setAttributePanel(index,name,desc,func)
    local panel = self.Panel_weaponAttr["Panel_"..tostring(index)]
    if panel then
		panel.Text_name:setString(name)
		panel.Text_Info:setString(desc)
        panel:releaseFunc(function()
            panel.Image_8:setVisible(false)

            if func then
                func()
            end
        end)
    end
end

function EquipGoodsInfoUI:hideAttributePanel(index)
    local panel = self.Panel_weaponAttr["Panel_"..tostring(index)]
    if panel then
		panel.Image_8:setVisible(true)
    end
end



Helper:classDefNodeGetInstance(EquipGoodsInfoUI)

return EquipGoodsInfoUI
