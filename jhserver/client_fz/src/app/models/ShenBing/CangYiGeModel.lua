local class = require("third.class.NewClass")

local CangYiGeModel = {}

local CKTYPE = "cangyige"

function CangYiGeModel:create()
    return CangYiGeModel:new()
end

function CangYiGeModel:ctor()
    self.__itemCount = {}
    self.__itemList = {}
    self._isInit = false
end

--@return [src.app.models.ShenBing.CangYiGeModel#CangYiGeModel]
function CangYiGeModel:getInstance()
    if not self._instance then
        self._instance = CangYiGeModel:create()
    end
    self._instance:setRole(User:getRole())

    return self._instance
end

function CangYiGeModel:isInit()
    return self._isInit
end

function CangYiGeModel:setRole(role)
    if self._role ~= role then
        self.__itemCount = {}
        self.__itemList = {}
        self._isInit = false
    end
    self._role = role
end

function CangYiGeModel:getListFromServer(successCallback)
    local role = self._role
    HttpManagerEx:getCkItemsList(
        CKTYPE,
        self._role.sCk_ver[CKTYPE],
        function(status, errcode, errmsg, data)
            if self._role ~= role or User:getRole() ~= role then
                return false
            end
            if status == 200 then
                if errcode == 0 then
                    self._isInit = true

                    self._role.sCk_ver[CKTYPE] = data.ver

                    self:__initList(data.list)

                    successCallback()
                    return true
                else
                    PopText(errmsg)
                    return false
                end
                return true
            else
                print("get CkItemsList error", errcode, status)
                PopText(errmsg)
                return false
            end
        end,
        IS_SHOW_WAITING,
        HTTP_MANAGER_RETRY_TYPE_RETRY
    )
end

function CangYiGeModel:__initList(list)
    self._role:setAttr("armorScore", 0)
    self.__itemCount = {}
    self.__itemList = {}
    if MapIsEmpty(list) then
        return
    end

    local temp_item_id_map = {}

    local need_remove_item_id = {}

    for k, item_data in pairs(list) do
        local itemAttr = Item:getOneItemByKey(item_data.itemId)
        if itemAttr == nil then
            print("藏衣阁物品数据异常，物品ID：" .. tostring(item_data.itemId) .. "，请检查 \n" .. debug.traceback())
            table.insert(need_remove_item_id, item_data.itemId)
            goto __continue__
        end

        if item_data.total > 1 then
            print("藏衣阁物品数量异常，物品ID：" .. tostring(item_data.itemId) .. "，数量：" .. tostring(item_data.total) .. "，请检查 \n" .. debug.traceback())
            item_data.total = 1
        end

        local t = {}

        t.itemId = item_data.itemId

        t.updateTime = item_data.update_time

        self:__updateItemCount(item_data.itemId, item_data.total)

        if item_data.info and item_data.info ~= "" then
            t.info = item_data.info
        end

        if not temp_item_id_map[item_data.itemId] then
            temp_item_id_map[item_data.itemId] = true

            table.insert(self.__itemList, t)

            self:__addScore("add", t.itemId)
        end

        ::__continue__::
    end

    table.sort(
        self.__itemList,
        function(a, b)
            local a_time = 0

            local b_time = 0

            if type(a.updateTime) == "number" then
                a_time = a.updateTime
            end

            if type(b.updateTime) == "number" then
                b_time = b.updateTime
            end
            return a_time < b_time
        end
    )

    if MapIsEmpty(need_remove_item_id) == false then
        for _, __item_id__ in ipairs(need_remove_item_id) do
            HttpManagerEx:outGoingCkItems(
                {itemId = __item_id__},
                CKTYPE,
                self._role:getAttr("sCk_ver")[CKTYPE],
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            local local_ver = self._role:getAttr("sCk_ver")
                            local_ver[CKTYPE] = data.ver
                            self._role:setAttr("sCk_ver", local_ver)
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    end
end

function CangYiGeModel:getCangYiGeList()
    return self.__itemList
end

function CangYiGeModel:__addScore(flag, itemId)
    local itemAttr = Item:getOneItemByKey(itemId)
    if itemAttr == nil or itemAttr.shoucang ~= 1 then
        return
    end

    if flag == "add" then
        self._role:addAttr("armorScore", tonumber(itemAttr.wuzang))
    elseif flag == "remove" then
        self._role:addAttr("armorScore", 0 - tonumber(itemAttr.wuzang))
    end

    local weaponScore = tonumber(self._role:getAttr("weaponScore"))
    local armorScore = tonumber(self._role:getAttr("armorScore"))
    local collectScore = tonumber(self._role:getAttr("collectScore"))

    if collectScore ~= weaponScore + armorScore then
        self._role:setAttr("collectScore", weaponScore + armorScore)
    end
end

function CangYiGeModel:__updateItemCount(itemId, count)
    local current_count = self:queryItemCount(itemId)
    local _count = current_count + count

    if _count < 0 then
        _count = 0
        print("玄兵洞物品数量异常，物品ID：" .. tostring(itemId) .. "，数量变动：" .. tostring(count) .. "，当前数量：" .. tostring(current_count) .. "，变动后数量：" .. tostring(_count) .. "，请检查 \n" .. debug.traceback())
    end

    if _count == 0 then
        self.__itemCount[itemId] = nil
    else
        self.__itemCount[itemId] = _count
    end
end

function CangYiGeModel:outItem(itemId, successCallback)
    if not itemId then
        return
    end
    -- ★ 2026-12-03：出库原先没有 in-flight 锁。快速连点两件/两次时两个请求
    --   读到同一个 sCk_ver，后到的必然版本冲突 ⇒ “网络错误”重试。
    if self._outPending then
        PopText("正在取回上一件，请稍候")
        return
    end

    local itemAttr = Item:getOneItemByKey(itemId)
    if itemAttr == nil then
        print("藏衣阁物品数据异常，物品ID：" .. tostring(itemId) .. "，请检查 \n" .. debug.traceback())
        return
    end
    self._outPending = true

    PopupLayerController:showLayer(
        "GlobalShadeLayer",
        function(layer)
            layer:showLayer()
        end
    )

    HttpManagerEx:outGoingCkItems(
        {itemId = itemId},
        CKTYPE,
        self._role:getAttr("sCk_ver")[CKTYPE],
        function(status, errcode, errmsg, data)
            local result = false
            if status == 200 then
                if errcode == 0 then
                    self._role.sCk_ver[CKTYPE] = data.ver

                    local _, roleItem = self._role:addItemCount(data.itemId, data.total, nil, nil, "藏衣阁出库")

                    self:__updateItemCount(itemId, -1)

                    for index, v in ipairs(self.__itemList) do
                        if v.itemId == itemId then
                            table.remove(self.__itemList, index)
                            break
                        end
                    end

                    self:__addScore("remove", itemId)

                    self:__uploadUserCollectScore()

                    if successCallback and type(successCallback) == "function" then
                        successCallback()
                    end

                    result = true
                elseif errcode == -1 then
                    -- ★ 2026-12-03：官方契约是 200 + errcode=-1 + data.ver。
                    --   旧代码写到不存在的 `self._ckType`（本模型只有 CKTYPE），
                    --   且把业务失败返回 false ⇒ HTTP 层弹“网络错误”并重发旧 ver。
                    --   同步到服务端最新 ver，让玩家重点一次即可；返回 true 停止重试。
                    if data and data.ver then
                        self._role.sCk_ver[CKTYPE] = data.ver
                    end
                    PopText("仓库已更新，请重试。")
                    result = true
                else
                    PopText(errmsg)
                    result = true
                end
            else
                print("out CkItems error", errcode, status)
                PopText(errmsg)
                result = false
            end

            PopupLayerController:hideLayer(
                "GlobalShadeLayer",
                function(layer)
                    layer:hideLayer()
                end
            )
            self._outPending = false
            return result
        end,
        IS_SHOW_WAITING,
        HTTP_MANAGER_RETRY_TYPE_RETRY
    )
end

function CangYiGeModel:putItem(item, successCallback)
    local role = self._role
    if not item or not item.itemId or not role or self._putPending then
        return
    end
    if not item.onlyid then
        -- 旧档/导入档可能没有装备唯一 id；静默 return 会让玩家以为按钮坏了。
        -- 注意 Lua 里 0 是真值：旧档 id=0 的行仍可走服务端的 noid claim。
        PopText("该物品缺少唯一编号，请重新登录后再试")
        return
    end
    local itemId = item.itemId
    local version = role.sCk_ver[CKTYPE]
    local function hasItem()
        for _, entry in ipairs(role.items or {}) do
            if entry.id == item.onlyid and entry.itemId == itemId and (tonumber(entry.count) or 0) > 0 then
                return true
            end
        end
        return false
    end
    if User:getRole() ~= role or not hasItem() then
        PopText("背包中没有该物品")
        return
    end
    self._putPending = true

    PopupLayerController:showLayer(
        "GlobalShadeLayer",
        function(layer)
            layer:showLayer()
        end
    )

    -- Account:uploadUserData 使用的协议也是 Account；直接接收状态以处理网络失败。
    HttpManagerEx:uploadUserData("Account", function(status, errcode, errmsg, data)
        if status ~= 200 or errcode ~= 0 or type(data) ~= "table" or data.saveStored ~= true
            -- ★ 2026-12-03：stale 上传只是重发了钱包基线，**没有真正落盘**；
            --   继续 beput 会让服务端读旧档 ⇒ “物品不足”。让玩家重试一次。
            or data.staleUpload == true
            or type(DataBase:getRoleData()) ~= "table"
            or self._role ~= role or User:getRole() ~= role or not hasItem()
            or role.sCk_ver[CKTYPE] ~= version then
            self._putPending = false
            PopupLayerController:hideLayer("GlobalShadeLayer", function(layer) layer:hideLayer() end)
            PopText("保存存档失败或角色、仓库已改变，请重试")
            return true
        end
    -- 每次“放入”生成唯一请求号；HTTP 层重发同一 body 时复用，玩家重点一次则换号。
    local nonce = tostring(GetTime()) .. "_" .. tostring(math.random(100000, 999999))
    HttpManagerEx:bePutCkItems(
        -- ★ 2026-12-03：带上装备唯一 id + nonce。服务端用它做入库幂等键：
        --   响应丢失后 HTTP 层重发同一件时直接回放首次应答，不会再扣第二件，
        --   也不会因为 onlyid 被新装备复用而误删新实物。
        {itemId = itemId, info = {}, onlyid = item.onlyid, nonce = nonce},
        CKTYPE,
        version,
        function(status, errcode, errmsg, data)
            self._putPending = false
            if self._role ~= role or User:getRole() ~= role then
                PopupLayerController:hideLayer("GlobalShadeLayer", function(layer) layer:hideLayer() end)
                return true
            end
            local result = false
            if status == 200 then
                if errcode == 0 then
                    self._role.sCk_ver[CKTYPE] = data.ver

                    self._role:addItemCount(itemId, -1, nil, item.onlyid, "藏衣阁入库")

                    if self:queryItemCount(itemId) <= 0 then
                        self:__updateItemCount(itemId, 1)

                        local temp = {}

                        temp.itemId = itemId

                        temp.updateTime = data.update_time

                        table.insert(self.__itemList, temp)

                        self:__addScore("add", item.itemId)

                        if DEBUG_MODE == 1 then
                            print("===================收藏评分=======================", self._role:getAttr("collectScore"))
                        end

                        if successCallback and type(successCallback) == "function" then
                            successCallback()
                        end
                    else
                        print("有错，库中已有一件，不应该运行到此处。")
                    end

                    result = true
                elseif errcode == -1 then
                    -- ★ 2026-12-03：-1 是“仓库版本已更新”的官方业务应答
                    --   （ShenBingRepair.lua:319-322 也按 200/-1/data.ver 处理）。
                    --   旧分支挂到外层 status 链上永远走不到，200/-1 会落到
                    --   下面的 else 并被 HTTP 层当网络错误无限重试。
                    if data and data.ver then
                        self._role.sCk_ver[CKTYPE] = data.ver
                    end
                    PopText("仓库已更新，请重试。")
                    result = true
                else
                    -- 业务失败（物品不足/详情冲突）不要返回 false：
                    -- Http.lua:185-194 的 RETRY 会弹“网络错误”并原样重发。
                    PopText(errmsg)
                    result = true
                end
            else
                PopText(errmsg)
                result = false
            end
            PopupLayerController:hideLayer(
                "GlobalShadeLayer",
                function(layer)
                    layer:hideLayer()
                end
            )
            return result
        end,
        IS_SHOW_WAITING,
        HTTP_MANAGER_RETRY_TYPE_RETRY
    )
        return true
    end, IS_SHOW_WAITING, HTTP_MANAGER_RETRY_TYPE_RETRY)
end

function CangYiGeModel:__uploadUserCollectScore()
    local fq = self._role:getHomelandAttr("fq")

    if MapIsEmpty(fq) then
        return
    end

    local mid = fq.mid

    local nowScore = Helper:getDef(self._role:getAttr("collectScore"), 1)

    local UserMap = require("app.models.map.UserMap")

    UserMap:updateMapExtraAttr(mid, {collectScore = nowScore}, 0)
end

function CangYiGeModel:getUserCollectScore()
    return Helper:getDef(self._role:getAttr("collectScore"), 1)
end

function CangYiGeModel:queryItemCount(itemId)
    return Helper:getDef(self.__itemCount[itemId], 0)
end

function CangYiGeModel.getItemCountById(role, itemId)
    assert(role ~= nil, "CangYiGeModel.getItemCountById role 不能为空")
    assert(itemId ~= nil, "CangYiGeModel.getItemCountById itemId 不能为空")

    -- 只有玩家主角才有效
    if role ~= User:getRole() then
        return 0
    end

    local instance = CangYiGeModel:getInstance()
    if not instance:isInit() then
        local count = 0

        instance:getListFromServer(
            function()
                count = instance:queryItemCount(itemId)
            end
        )

        return count
    end

    return instance:queryItemCount(itemId)
end

return class("CangYiGeModel", {}, CangYiGeModel)
