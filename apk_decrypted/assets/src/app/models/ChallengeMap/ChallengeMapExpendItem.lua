--[[
Descripttion: 
version: 
Author: LvBin
Date: 2025-04-12 16:47:44
--]]
local newClass = require("third.class.NewClass")

local ChallengeMapExpendItem = {}

function ChallengeMapExpendItem:create(...)
    local p = ChallengeMapExpendItem.new()
    p:init(...)
    return p
end

function ChallengeMapExpendItem:ctor()
end

function ChallengeMapExpendItem:init(role,res)
    -- 旧表/节日表可能没有 ExpendItem 字段：`ipairs(nil)` 会让整个详情页/进入流程中断。
    self.__res = res or {}

    self.__role = role
end

function ChallengeMapExpendItem:check()
    local retItems = {}

    for i, items in ipairs(self.__res) do
        local isOk, item = self:__checkItems(items)

        if not isOk then
            return false,{},"进入该副本需的"..self:__getItemsText(items) .. "不足，无法开始"
        end

        table.insert(retItems,item)
    end

    return true,retItems,""
end

function ChallengeMapExpendItem:getTexts()
    local retTexts = {}

    for i, items in ipairs(self.__res) do
        table.insert(retTexts,self:__getItemsText(items))
    end

    return retTexts
end

function ChallengeMapExpendItem:__checkItems(items)
    -- ★ 2026-11-23（玩家反馈：有轶闻札记也照样扣轶闻值）：
    --   ExpendItem 的每组是“任一满足”。同一组里同时有副本拜帖与奇闻札记时，
    --   旧实现按表序返回第一个（多半是拜帖）⇒ 服务端看不到札记就扣轶闻值。
    --   这里优先选 `challengelv*`（奇闻札记），让札记真正跳过消耗。
    if type(items) ~= "table" then
        return false
    end

    local fallback = nil
    for i, item in ipairs(items) do
        local itemId = item[1]

        local count = item[2]
        
        local roleCount = self.__role:getItemCount(itemId)

        if roleCount >= count then
            local pick = {id = itemId, num = count}
            if string.sub(tostring(itemId), 1, 11) == "challengelv" then
                return true, pick
            end
            fallback = fallback or pick
        end
    end
    if fallback then
        return true, fallback
    end

    return false
end

function ChallengeMapExpendItem:__getItemsText(items)
    local text = ""
    if type(items) ~= "table" then
        return text
    end

    for i, item in ipairs(items) do
        local itemId = item[1]

        local count = item[2]
        
        local roleCount = self.__role:getItemCount(itemId)
        
        -- 旧档/GM/热更移除的道具查不到模板时不能对 nil 取 .name。
        local itemTpl = Item:getOneItemByKey(itemId)
        local itemName = itemTpl and itemTpl.name or tostring(itemId)

        if i == 1 then
            text = itemName.."*"..count
        else
            text = text .. "或" .. itemName .. "*" .. count
        end
    end

    return text
end

return newClass("ChallengeMapExpendItem", {}, ChallengeMapExpendItem)
