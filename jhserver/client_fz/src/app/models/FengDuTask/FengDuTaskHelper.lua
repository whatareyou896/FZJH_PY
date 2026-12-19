local FengDuTaskHelper = {}

--[[
    @desc: 酆都特别活动时间（清明、中元等）
    author:tanqinjian
    time:2026-08-17 15:56:12
    @return:
]]
function FengDuTaskHelper:checkIsFestivalTime()
    if GetTime() > Helper:getTimeStampWithStringDate("20100101", 0)  and GetTime() < Helper:getTimeStampWithStringDate("20991231", 0) then 
        return true
    end

    return false
end

--[[
    @desc: 酆都任务（奈何桥、生死簿、抓鬼、祭品）佩戴面具奖励加成（夜叉、牛头、马面）
    author:tanqinjian
    time:2026-08-17 15:56:48
    --@mianjuId: 面具id
    @return:
]]
function FengDuTaskHelper:checkMianJuIsSpecialAdd(mianjuId)
    if not mianjuId then
        return false
    end

    if mianjuId == "mianju1069" or mianjuId == "mianju1070" or mianjuId == "mianju1151" then
        return true
	end

    return false
end

return FengDuTaskHelper