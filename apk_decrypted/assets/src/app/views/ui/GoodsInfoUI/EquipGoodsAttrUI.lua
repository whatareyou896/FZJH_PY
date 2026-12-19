local EquipGoodsAttrUI = class("EquipGoodsAttrUI", LayerEx)

function EquipGoodsAttrUI:create()
    local p = EquipGoodsAttrUI:new()
    p:init()
    return p
end

function EquipGoodsAttrUI:init()
    self._UI = require("Layer/GoodsInfo/EquipGoodsAttrUI.lua").create()["root"]

    self._UI:addTo(self)

    Helper:convertUIByParent(self)

    self:setVisible(false)
end

function EquipGoodsAttrUI:showUI()
    self:show()
end

function EquipGoodsAttrUI:hideUI()
    self:hide()
end

function EquipGoodsAttrUI:setPanelBack(func)
    self.Panel_back:releaseFunc(
        function()
            if func then
                func()
            end
        end
    )
end

function EquipGoodsAttrUI:setTipsDesc_1Text(text)
    self.Image_desc.Text_desc1:setString(Helper:getDef(text,""))
end

function EquipGoodsAttrUI:setTipsDesc_2Text(text)
    self.Image_desc.Text_desc2:setString(Helper:getDef(text,""))
end

function EquipGoodsAttrUI:setTipsDesc_3Text(text)
    self.Image_desc.Text_Val:setString(Helper:getDef(text,""))
end

Helper:classDefNodeGetInstance(EquipGoodsAttrUI)

return EquipGoodsAttrUI
