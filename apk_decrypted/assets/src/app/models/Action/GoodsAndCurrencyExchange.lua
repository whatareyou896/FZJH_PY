local class = require("third.class.NewClass")
local GoodsHelper = require("app.models.Store.GoodsHelper")
local ActionRewardsHelper = require("app.models.Action.ActionRewardsHelper")
local GrantGoodRequest = require("app.models.Store.GrantGoodRequest")
local CurrencyUtil = require("app.models.Currency.CurrencyUtil")

local GoodsAndCurrencyExchange = {}

function GoodsAndCurrencyExchange:create()
    return GoodsAndCurrencyExchange:new()
end

function GoodsAndCurrencyExchange:ctor()
    self._actionId = 0

    self._name = "江湖夺宝"

    self._desc = "江湖夺宝江湖夺宝江湖夺宝江湖夺宝江湖夺宝"

    self._currencyId = "zongheng"

    self._currencyNum = 0
    --当日兑换上限
    self._currencyDailyLimit = 0
    --活动兑换上限
    self._currencyTimeLimit = 0
    --当日已兑换数量
    self._dailyRecycleNum = 0
    --活动已兑换数量
    self._timeRecycleNum = 0

    self._recycleList = {}

    self._exchangeList = {}
end

function GoodsAndCurrencyExchange:setRole(role)
    self._role = role
end

function GoodsAndCurrencyExchange:setActionId(actionId)
    self._actionId = actionId
end

function GoodsAndCurrencyExchange:init(callback)
    local currencyVersion = self._role:getCurrencyVersion()

    HttpManagerEx:getRecycleActivityInfo(self._actionId, currencyVersion, function(status, errcode, errmsg, data)
        if status == 200 and errcode == 0 then
            self._name = data.act_name

            local desc = ""

            if MapIsEmpty(data.detail_desc) == false then
                for i, v in ipairs(data.detail_desc) do
                    desc = desc .. v .. "\n"
                end
            end

            self._desc = desc

            self._retrievalType = data.retrievalType

            self:__initCurrencyInfo(data.currencyInfo)

            self:__dealWithRecycleList(data.recycleList)

            self:__dealWithExchangeList(data.exchangeList)

            if callback then
                callback()
            end
        else
            PopText(errmsg)
        end
    end,IS_SHOW_WAITING)
end

function GoodsAndCurrencyExchange:getActionName()
    return self._name
end

function GoodsAndCurrencyExchange:getActionDesc()
    return self._desc
end

function GoodsAndCurrencyExchange:getRecycleList()
    return self._recycleList
end

function GoodsAndCurrencyExchange:getExchangeList()
    return self._exchangeList
end

function GoodsAndCurrencyExchange:getDuplicatePurchaseFlowType()
    if self._retrievalType == 0 then
        return GoodsHelper.DUPLICATE_PURCHASE_FLOW_TYPE.BLOCK
    elseif self._retrievalType == 1 then
        return GoodsHelper.DUPLICATE_PURCHASE_FLOW_TYPE.CONTINUE
    end
end

function GoodsAndCurrencyExchange:getCurrencyId()
    return self._currencyId
end

function GoodsAndCurrencyExchange:getDailyLimit()
    return self._currencyDailyLimit
end

function GoodsAndCurrencyExchange:getTimeLimit()
    return self._currencyTimeLimit
end

function GoodsAndCurrencyExchange:getDailyRecycleNum()
    return self._dailyRecycleNum
end

function GoodsAndCurrencyExchange:getTimeRecycleNum()
    return self._timeRecycleNum
end

function GoodsAndCurrencyExchange:checkIsOverLimit(count)
    if self._currencyDailyLimit then
        if self._dailyRecycleNum + count > self._currencyDailyLimit then
            return true, self._currencyDailyLimit - self._dailyRecycleNum, "每日"
        end
    end

    if self._currencyTimeLimit then
        if self._timeRecycleNum + count > self._currencyTimeLimit then
            return true, self._currencyTimeLimit - self._timeRecycleNum, "活动"
        end
    end

    return false
end

function GoodsAndCurrencyExchange:recycle(rid, count, func)
    local currencyVersion = self._role:getCurrencyVersion()

    HttpManagerEx:recycleItems(self._actionId, rid, count, currencyVersion, function(status, errcode, errmsg, data)
        if status == 200 and errcode == 0 then
            local recycleItem = data.recycleItem
            
            if MapIsEmpty(recycleItem) == false then
                self._role:addItemCount(recycleItem.itemId, -recycleItem.num)
            end

            if data.currencyVersion then
                self._role:setCurrencyVersion(data.currencyVersion)
            end

            if data.msg then
                PopText(data.msg)
            end

            if func then
                func()
            end
        else
            PopText(errmsg)
        end
    end,IS_SHOW_WAITING)
end

function GoodsAndCurrencyExchange:checkCanGetReward(rewards)
    local isDuplicate, searchInfo = GoodsHelper:checkDuplicatePurchaseList(self._role, rewards)

    return not isDuplicate, searchInfo
end

function GoodsAndCurrencyExchange:checkBagCanGetReward(rewards)
    local isTrue, msg = ActionRewardsHelper:checkBagCanGetRewards(rewards, self._role)
    return isTrue, msg
end

function GoodsAndCurrencyExchange:__initCurrencyInfo(currencyInfo)
    self._currencyId = currencyInfo.id

    self._currencyNum = currencyInfo.num

    self._currencyDailyLimit = currencyInfo.dailyObtainLimit

    self._currencyTimeLimit = currencyInfo.totalObtainLimit

    self._dailyRecycleNum = currencyInfo.dailyObtainCount

    self._timeRecycleNum = currencyInfo.totalObtainCount 
end

function GoodsAndCurrencyExchange:__dealWithRecycleList(list)
    self._recycleList = {}

    for k, v in pairs(list) do
        table.insert(self._recycleList, {id = v.rid, itemId = v.recycleItemId, icon = v.icon, recycleCount = v.dailyRecycleCount, maxCount = v.recyclableCount, limit = v.dailyRecycleLimit, costNum = v.recycleNum, exchangeNum = v.obtainNum})
    end
end

function GoodsAndCurrencyExchange:__dealWithExchangeList(list)
end

return class("GoodsAndCurrencyExchange", {}, GoodsAndCurrencyExchange)
