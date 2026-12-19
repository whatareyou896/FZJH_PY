-- 测试界面
local TestFuncLayer = class("TestFuncLayer", LayerEx)
local LogSystem = require("app.models.LogSystem.LogSystem")
local GameConst = require("app.models.game.GameConst")
local Inherit = require("app.models.inherit.Inherit")
local Meridian = require("app.models.Meridian.Meridian")
local MapResHelper = require("app.models.map.MapResHelper")
local SkillHelper = require("app.models.skill.SkillHelper")
local BiWu = require("app.models.BiWu.BiWu")
local DebugHelper = require("app.views.layer.DebugLayer.DebugHelper")
local shoplistRes = require("res.script.store.shoplist")["Sheet1"]
local GoodsHelper = require("app.models.Store.GoodsHelper") 
local Goods = require("app.models.Store.Goods")
--@RefType [MeridianResources]
local MeridianResources = require("app.models.Meridian.MeridianResources")
local CurrencyUtil = require("app.models.Currency.CurrencyUtil")

-- ★ GM 面板显示名精简：不改回调，只把按钮/编辑器标题映射为短名。
--   规则：去掉「一键」「相关」「功能」等冗余词，保留动作与数量，不带括号。
local GM_SHORT_LABELS = {
    ["自动同步（每 10 秒上传）"] = "自动同步10秒",
    ["一键功能（书籍/毒药/容量/头衔/云境/心神）"] = "快捷功能",
    ["地皮处于缴费状态(马上)"] = "地皮缴费马上",
    ["地皮处于缴费状态(3分钟)"] = "地皮缴费3分钟",
    ["邀请函-数据清除（测试）"] = "清空邀请函",
    ["一键解锁所有仆人特性（随机）"] = "解锁仆人特性",
    ["打开自创武学界面（只打开，不改开关）"] = "打开自创界面",
    ["接取任务（接取时间提前1天）"] = "接取任务提前1天",
    ["完成任务(完成时间提前1天)"] = "完成任务提前1天",
    ["提交任务(时间提前1天，无奖励获得)"] = "提交任务提前1天",
    ["一键增加武学突破相关货币各1000"] = "突破货币各+1000",
    ["一键增加招式突破相关道具各1000"] = "突破道具各+1000",
    ["一键添加满锻造材料"] = "添加满锻造材料",
    ["一键添加满淬炼材料"] = "添加满淬炼材料",
    ["一键师门建设满级+最高名位"] = "师门建设满级",
    ["武学限制：点击切换（开/关）"] = "切换武学限制",
    ["清洗武学存档（删中文名重复条目）"] = "清洗武学存档",
    ["设置门派为游侠（无门派）"] = "恢复游侠身份",
    ["一键添加所有面具"] = "获得所有面具",
    ["一键增加人物属性"] = "增加人物属性",
    ["用完美模板生成上一任（全武学）"] = "完美模板传承",
    ["添加上一代传承角色…（性别/门派/名称/年龄/时间）"] = "添加传承角色",
    ["★ 生成（武学池沿用当前所学）"] = "生成上一代",
    ["★ 生成（武学池 = 全部非门派武学）"] = "生成全武学上代",
    ["删除所有记录(进京赶考 官员)"] = "清空官员记录",
    ["添加政绩(50)"] = "政绩+50",
    ["减少政绩(-50)"] = "政绩-50",
    ["添加文学典籍(背包)"] = "典籍入背包",
    ["添加文学典籍(书箱)"] = "典籍入书箱",
    ["清除隐脉数据(清除后重启)"] = "清除隐脉数据",
    ["通关轶闻副本标记(重启失效)"] = "通关轶闻副本",
    ["存档导出（完整备份）"] = "导出存档",
    ["存档导入（选择备份）"] = "导入存档",
    ["重置当前角色（保留账号资产）"] = "重置当前角色",
    ["强制下载服务端存档（清本地重登）"] = "下载服务端存档",
    ["一键解锁全部锻造图谱（44本满级）"] = "解锁44本图谱",
    ["修改神兵描述/特效（逐把编辑）"] = "编辑神兵描述",
    ["武学满级方案（先补全武学，再逐个加经验）"] = "武学满级",
    ["自创：一键解锁全部颜料/名字后缀/描述系列"] = "自创样式解锁",
    ["自创：全部招式升为神通品质（6 条满词缀）"] = "自创招式神通",
    ["自创：把所有书籍招式补满 6 招（可直接成书）"] = "自创招式补满",
    ["毒药一键（知识+配方+材料）"] = "毒药全解锁",
    ["一键开启隐脉（全图/全窍/全玄络）"] = "开启隐脉",
    ["一键获得26把神兵（28类去古琴/笛子）"] = "获得26把神兵",
    ["神兵持有上限→500（背包+拥有）"] = "神兵上限500",
    ["获得所有武学云境（装饰箱）"] = "解锁武学云境",
    ["心神上限一键突破"] = "心神上限突破",
    ["背包/仓库扩容到500格"] = "背包仓库500格",
    ["所有书籍入书匣并满级1000"] = "书匣全部满级1000",
    ["书匣满级目标（默认1000，可填3000/5000）"] = "书匣目标等级",
    ["神兵持有上限（1–500，默认500）"] = "神兵上限",
    ["神兵重量（全部神兵统一设置，0–100000）"] = "神兵重量",
    ["按名称或ID添加单门武学（如 云龙心法 / yunlongxinfa；可填 ;等级）"] = "添加单门武学",
    ["设置打坐/读书加速倍率（0=默认100）"] = "打坐读书倍率",
    ["修改特质（槽位1-3|特质id）"] = "修改特质",
    ["师门任务加速(小时)"] = "师门任务加速",
    ["修改角色名称（只涉及修改本地存档，谨慎使用）"] = "修改角色名",
    ["性别（填 男 或 女）"] = "性别",
    ["门派（填 id 或中文名）"] = "门派",
    ["年龄（数字）"] = "年龄",
    ["章节序列（如第十章 填10）"] = "章节序列",
    ["修改隐脉图等级(修改后重启)"] = "隐脉等级",
    ["修改养真丹数量(负数为减)"] = "养真丹数量",
    ["获取玄络(多个用#隔开)"] = "获取玄络",
    ["通关指定轶闻副本标记(重启失效)"] = "通关指定副本",
    ["师门日常建设相关"] = "师门建设",
    ["修改人物属性"] = "修改人物属性",
    ["修改物品"] = "修改物品",
    ["状态标识系统"] = "状态标识",
    ["修改人物标记"] = "修改人物标记",
    ["武学相关"] = "武学管理",
    ["武学突破相关"] = "武学突破",
    ["武器相关"] = "武器管理",
    ["货币和服务器道具相关"] = "货币与道具",
    ["活动相关"] = "活动管理",
    ["任务相关"] = "任务管理",
    ["旧副本相关"] = "旧副本",
    ["挑战副本"] = "挑战副本",
    ["毒药相关"] = "毒药系统",
    ["旧版战斗相关"] = "旧版战斗",
    ["商人相关"] = "商人系统",
    ["拳脚系统"] = "拳脚系统",
    ["新版练功相关"] = "练功系统",
    ["新版挂机任务相关"] = "挂机任务",
    ["游戏时间设定"] = "游戏时间",
    ["新版战斗相关"] = "新版战斗",
    ["自创武学相关"] = "自创武学",
    ["梦境相关"] = "梦境",
    ["南柯梦境相关"] = "南柯梦境",
    ["充值相关"] = "充值管理",
    ["传承相关"] = "传承管理",
    ["师门版本"] = "师门任务",
    ["家园相关"] = "家园管理",
    ["进京赶考"] = "进京赶考",
    ["官员系统"] = "官员系统",
    ["书籍系统"] = "书籍系统",
    ["经脉系统"] = "经脉系统",
    ["副本功能"] = "副本功能",
    ["头衔相关"] = "头衔管理",
    ["策略奖励相关"] = "策略奖励",
    ["装饰箱功能"] = "装饰箱",
    ["皮肤相关GM工具"] = "皮肤管理",
    ["← 返回（重新输入）"] = "重新输入",
    ["← 返回候选列表"] = "返回候选",
    ["返回（重新搜索）"] = "重新搜索",
}
local function gmShortLabel(label)
    if type(label) ~= "string" then return label end
    return GM_SHORT_LABELS[label] or label
end

function TestFuncLayer:create()
    local p = TestFuncLayer:new()
    p:init()
    return p
end

function TestFuncLayer:init()
    self._UI = require("Layer/DebugUI/TestUI.lua").create()["root"]
    self._UI:addTo(self)

    Helper:convertUIByParent(self)

    self:setButton()

    self:setVisible(false)
end

function TestFuncLayer:showLayer()
    self:setMainBtn()
    self:maxZ()
    self:setVisible(true)
end

-- ★ 2026-10-27：GM 数据同步。以前 GM 改角色属性只改客户端内存/本地档，
--   服务端要等 20~40 分钟的自动上传才看得到（心神提升按旧精力判定）。
--   这里提供「立即上传 / 自动上传 / 从服务端重拉」三个入口。
function TestFuncLayer:syncRoleToServer(showText, onComplete)
    local function cb(status, errcode, errmsg, data)
        -- stale 上传只重发了钱包基线、没有真正落盘；不能提示“已同步”。
        local ok = (status == 200 and errcode == 0 and type(data) == "table"
            and data.saveStored == true and data.staleUpload ~= true)
        if ok then
            self.__lastSyncAt = GetTime()
        end
        if showText then
            if ok then
                PopText("已同步当前角色到服务端")
            else
                PopText("同步失败：" .. tostring(errmsg or errcode or status))
            end
        end
        if onComplete then
            onComplete(ok, errmsg)
        end
        -- ★ 2026-10-27：Http.lua 的重试层看**回调第一个返回值**（notNeedRetry）。
        --   不返回 true 时，即使服务端已成功收到存档，也会弹「网络错误, 请重试」。
        return true
    end
    if not User or not User:getRole() then
        if showText then PopText("当前没有角色可同步") end
        if onComplete then onComplete(false, "当前没有角色可同步") end
        return
    end
    -- uploadUserData 内部会先 User:save()，确保上传的是最新数据
    HttpManagerEx:uploadUserData("gm", cb, IS_SHOW_WAITING,
                                 HTTP_MANAGER_RETRY_TYPE_RETRY)
end

function TestFuncLayer:syncRoleFromServer()
    PopText("正在拉取服务端最新存档...")
    Account:downloadUserData(function(result, roleData, errmsg)
        if result == "有存档" and roleData then
            DataBase:setRoleData(roleData)
            User:init()
            User:loadRole()
            PopText("已拉取服务端存档，正在重载...")
            Game:restart()
        else
            PopText("拉取失败：" .. tostring(errmsg or result))
        end
    end)
end

function TestFuncLayer:toggleAutoSync()
    self.__autoSyncOn = not self.__autoSyncOn
    if self.__autoSyncOn then
        PopText("自动同步已开启（每 10 秒上传一次）")
        if self.__autoSyncHandle then
            self:unschedule(self.__autoSyncHandle)
        end
        self.__autoSyncHandle = self:schedule(function()
            if self.__autoSyncOn then
                self:syncRoleToServer(false)
            end
        end, 10)
    else
        PopText("自动同步已关闭")
        if self.__autoSyncHandle then
            self:unschedule(self.__autoSyncHandle)
            self.__autoSyncHandle = nil
        end
    end
end

function TestFuncLayer:setMainBtn()
    self.ListView:removeAllItems()

    self:addButton("立即同步当前角色到服务端", function()
        self:syncRoleToServer(true)
    end)
    self:addButton("从服务端重新拉取当前角色", function()
        self:syncRoleFromServer()
    end)
    self:addButton("自动同步（每 10 秒上传）", function()
        self:toggleAutoSync()
    end)

    self:addButton("论剑功能",function()
        self:lunJianHelper()
    end)

    self:addButton("防作弊辅助数据",function()
        self:cheatHelper()
    end)

    -- ★ 2026-10-23：私服 GM 一键能力合集（#7/#10/#11/#13/#21/#25/#26）
    self:addButton("一键功能（书籍/毒药/容量/头衔/云境/心神）", function()
        self:gmOneKeyFunc()
    end)

    self:addButton("叛师相关",function()
        self:departFromFamily()
    end)

    self:addButton(
        "防沉迷验证",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:setMainBtn()
                end
            )

            self:addEditor(
                "测试当前时间是否开启防沉迷",
                "20231011;20;59(年月日;时;分)",
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数" .. text)
                        return
                    end

                    local timeMap = string.split(text,";")
                    local hour = tonumber(timeMap[2])

                    local time = Helper:getTimeStampWithStringDate(timeMap[1], hour) + tonumber(timeMap[3]) * 60

                    local AntiAddictionSystem = require("app.models.AntiAddictionSystem.AntiAddictionSystem")

                    AntiAddictionSystem:setTime(time)

                    if AntiAddictionSystem:isOpen() then
                        PopText("当前时间需开启防沉迷")
                    else
                        PopText("当前时间不需开启防沉迷")
                    end

                    if Helper:isHoliday(time) then
                        PopText("当前时间为节假日")
                    end

                    if Helper:isForbidDay(time) then
                        PopText("当前时间为禁止游戏时间")
                    end

                    local dayName = {
                        ["0"] = "星期天",
                        ["5"] = "星期五",
                        ["6"] = "星期六",
                    }

                    local day = os.date("%w",time)
                    if dayName[tostring(day)] then
                        PopText("当天为"..dayName[tostring(day)])
                    end
                end
            )

            self:addEditor(
                "模拟测试防沉迷",
                "20231011;20;59(年月日;时;分)",
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数" .. text)
                        return
                    end

                    local timeMap = string.split(text,";")
                    local hour = tonumber(timeMap[2])

                    local time = Helper:getTimeStampWithStringDate(timeMap[1], hour) + tonumber(timeMap[3]) * 60

                    local AntiAddictionSystem = require("app.models.AntiAddictionSystem.AntiAddictionSystem")
                    local currTime = time
                    AntiAddictionSystem:setTime(time)
                    local isShowRemainTime
                    
                    local isOpen = AntiAddictionSystem:isOpen()
                    if isOpen == false then
                        local Hour = tonumber(Helper:date("%H",currTime))
                        local Minute = tonumber(Helper:date("%M",currTime))
                        if Hour == 20 and Minute >= 50 then
                            PopupLayerController:showLayer("PopWindowsLayer", function(layer)
                                local title = "确定"
                                local text = "还有"..tostring(Helper:getRange(60 - Minute,1,10)).."分钟就到达21：00，根据未成年人防沉迷的规定，届时您将无法登录游戏，请合理安排游戏时间，享受健康生活。"
                                local canHide = true
                                local func = function()
                                    layer:hide()
                                end
                                layer:showLayer(title,text,canHide,func)
                            end)
                        else
                           PopText("正常游戏时间")     
                        end
                    else
                        PopupLayerController:showLayer("WarmPromptLayer", function(layer)
                            layer:showLayer()
                        end)
                    end
                end
            )
        end
    )

    self:addButton(
        "师门日常建设相关",
        function()
            self:teacherBuild()
        end
    )

    self:addButton(
        "修改人物属性",
        function()
            self:playerAttrModify()
        end
    )

    self:addButton(
        "修改物品",
        function()
            self:playerItems()
        end
    )

    self:addButton("状态标识系统",function ()
        self:statusTags()
    end)

    self:addButton(
        "修改人物标记",
        function()
            self:playerFlags()
        end
    )

    self:addButton(
        "武学相关",
        function()
            self:playerSkillButtons()
        end
    )

    self:addButton(
        "武学突破相关",
        function()
            self:breakSkillButtons()
        end
    )
    
    self:addButton(
        "武器相关",
        function()
            self:playerWeaponButtons()
        end
    )

    self:addButton(
        "货币和服务器道具相关",
        function()
            self:playerModify()
        end
    )

    self:addButton(
        "活动相关",
        function()
            self:activityButtons()
        end
    )

    self:addButton(
        "任务相关",
        function()
            self:taskButtons()
        end
    )

    self:addButton(
        "旧副本相关",
        function()
            self:mapButtons()
        end
    )

    self:addButton(
        "挑战副本",
        function()
            self:challengeMapButtons()
        end
    )

    self:addButton(
        "毒药相关",
        function()
            self:poison()
        end
    )

    self:addButton(
        "旧版战斗相关",
        function()
            self:oldFightButtons()
        end
    )

    self:addButton(
        "商人相关",
        function()
            self:merchantButtons()
        end
    )

    self:addButton(
        "拳脚系统",
        function()
            self:fistFoot()
        end
    )

    self:addButton(
        "新版练功相关",
        function()
            self:newLianGong()
        end
    )

    self:addButton(
        "新版挂机任务相关",
        function()
            self:hangUpTaskNewVersion()
        end
    )

    self:addButton(
        "游戏时间设定",
        function()
            self:gameTimeModify()
        end
    )

    self:addButton(
        "新版战斗相关",
        function()
            self:newBattle()
        end
    )

    self:addButton(
        "自创武学相关",
        function()
            self:addCreatedSkill()
        end
    )

    self:addButton(
        "梦境相关",
        function()
            self:addDreamVersion()
        end
    )

    self:addButton(
        "南柯梦境相关",
        function()
            self:addFondDreamVersion()
        end
    )

    self:addButton(
        "充值相关",
        function()
            self:setRecharge()
        end
    )

    self:addButton(
        "传承相关",
        function()
            self:setInheritBtn()
        end
    )

    self:addButton(
        "师门版本",
        function()
            self:shimenVersion()
        end
    )

    self:addButton(
        "家园相关",
        function()
            self:setJiaYuanButton()
        end
    )

    self:addButton(
        "进京赶考",
        function()
            self:setExamBtn()
        end
    )

    self:addButton(
        "官员系统",
        function()
            self:setOfficialBtn()
        end
    )

    self:addButton(
        "书籍系统",
        function()
            self:setLiteraryBtn()
        end
    )

    self:addButton(
        "经脉系统",
        function()
            self:setMeridianBtn()
        end
    )

    self:addButton(
        "副本功能",
        function()
            self:setMapBtn()
        end
    )

    self:addButton(
        "头衔相关",
        function()
            self:setChenHaoBtn()
        end
    )

    self:addButton(
        "策略奖励相关",
        function()
            self:addRewardManager()
        end
    )

    self:addButton("装饰箱功能",function ()
        self:decorativeBoxFunc()
    end)

    self:addButton("皮肤相关GM工具",function ()
        self:uiSkinTest()
    end)
end


-----------------------------------------------------------------------------------------------------------
-- @author XiaoZhiWei
-- @time 2018/05/21 18:59:48
-- @params
-- @desc 家园系统相关的按键
function TestFuncLayer:setJiaYuanButton()
    self.ListView:removeAllItems()
    --@RefType [app.models.role.Role#Role]
    local role = User:getRole()

    local mid = role:getHouseId()

    self:addButton(
        "银票 +1000",
        function()
            HttpManagerEx:updateCurrencyByType(
                "add",
                "yinpiao",
                1000,
                nil,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("银票" .. "+" .. tostring(1000))
                        else
                            PopText(errmsg)
                        end
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "银票 +10000",
        function()
            HttpManagerEx:updateCurrencyByType(
                "add",
                "yinpiao",
                10000,
                nil,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("银票" .. "+" .. tostring(10000))
                        else
                            PopText(errmsg)
                        end
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "家园系统开关",
        function()
            self.ListView:removeAllItems()
            self:addButton(
                "家园系统开关打开",
                function()
                    JIAYUAN_SYSTEM_IS_OPEN = true
                    PopText("打开")
                end
            )
            self:addButton(
                "家园系统开关关闭",
                function()
                    JIAYUAN_SYSTEM_IS_OPEN = false
                    PopText("关闭")
                end
            )
        end
    )

    self:addButton(
        "快速完成家园引导",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()
            HttpManagerEx:getHomeSwitch(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("获得了" .. data.yinpiao .. "银票")
                            -- ★★ 2026-11-08：GM 快速通关也只调了 get_home_switch，
                            --   以前没改全局开关 ⇒ 当前会话仍被 HomelandUtil:sysIsOpen()
                            --   拦「该系统暂未开放」。成功即开，并补可传承标记。
                            JIAYUAN_SYSTEM_IS_OPEN = true
                            role:setInheritFlag("家园引导", 2)
                            PopText("完成")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "删除家园相关数据）",
        function()
            local role = User:getRole()
            local fq = role:getHomelandAttr("fq")
            if MapIsEmpty(fq) then
                PopText("没有房契数据，删除失败")
                return
            end

            HttpManagerEx:testHomeland(
                4,
                {mid = fq.mid},
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            --@RefType [app.models.role.Role#Role]
                            local role = User:getRole()

                            local bagItems = role:getItems()

                            for i = #bagItems, 1, -1 do
                                local item = bagItems[i]

                                local itemAttr = Item:getOneItemByKey(item.itemId)

                                if itemAttr and (itemAttr.type == "房契" or itemAttr.type == "地契" or itemAttr.type == "邀请函") then
                                    table.remove(bagItems, i)
                                end
                            end

                            role:setAttr("fq", nil)
                            role:setAttr("dq", nil)
                            role:setAttr("yq", nil)
                            role:setHomelandAttr("fq", {})
                            role:setHomelandAttr("dq", {})
                            role:setHomelandAttr("yq", {})
                            role:setHomelandAttr("dinner", {})
                            role:setAttr("homeLandRoleData", {})
                            role:setAttr("DispatchTask", {})

                            PopText("删除成功")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    end
                end
            )
        end
    )

    self:addButton(
        "测试公共副本",
        function()
            HttpManagerEx:getCommonFuben(
                "fb304",
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        -- 进入玩家副本房间
                        -- self:initUserMap(data)
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "获取玩家副本信息",
        function()
            HttpManagerEx:getUserMap(
                "35",
                1012,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        -- 进入玩家副本房间
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "购房",
        function()
            PopupLayerController:showLayer(
                "BuyHouseLayer",
                function(layer)
                    layer:showLayer("yangzhou001", "fb10")
                end
            )
        end
    )

    self:addButton(
        "购地",
        function()
            PopupLayerController:showLayer(
                "BuyLandLayer",
                function(layer)
                    layer:showLayer("fb10", "yangzhou001")
                end
            )
        end
    )

    self:addButton(
        "购地查询",
        function()
            PopupLayerController:showLayer(
                "BiddingQueryLayer",
                function(layer)
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "地皮处于缴费状态(马上)",
        function()
            HttpManagerEx:testHomeland(
                7,
                {mid = role:getHouseId(), datime = 0},
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("你的地皮处于缴费状态。")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )
    self:addButton(
        "地皮处于缴费状态(3分钟)",
        function()
            HttpManagerEx:testHomeland(
                7,
                {mid = role:getHouseId(), datime = 180},
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("你的3分钟后地皮处于缴费状态。")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "马上回收地皮",
        function()
            HttpManagerEx:testHomeland(
                8,
                {mid = role:getHouseId(), datime = 0},
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("你的地皮被回收，进入副本查看更新状态。")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "3分钟后回收地皮",
        function()
            HttpManagerEx:testHomeland(
                8,
                {mid = role:getHouseId(), datime = 180},
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("你的地皮将于3分钟后回收。")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "竞拍过期时间为0",
        function()
            HttpManagerEx:setAuctionTime(
                0,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("设置成功！")
                        else
                            print(errmsg, errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "竞拍过期时间为3分钟",
        function()
            HttpManagerEx:setAuctionTime(
                60 * 3,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("设置成功！")
                        else
                            print(errmsg, errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "邀请函-数据清除（测试）",
        function()
            local role = User:getRole()
            --@RefType [app.models.HomelandModel.YaoQingHanModel#YaoQingHanModel]
            local YaoQingHanModel = require("app.models.HomelandModel.YaoQingHanModel")

            local yq = role:getHomelandAttr("yq")
            for k, v in pairs(yq) do
                YaoQingHanModel:deleteInfoAndItem(v.id)
            end

            local items =
                role:getItems(
                function(obj)
                    if string.find(obj.itemId, "yq") then
                        return true
                    end
                end
            )

            if not MapIsEmpty(items) then
                for k, v in pairs(items) do
                    print("多余的...", v.itemId)
                    role:addItemCount(v.itemId, -1)
                end
            end
        end
    )

    self:addButton(
        "清除休息CD",
        function()
            local role = User:getRole()
            role:setDayFlag("bedrest", 0)
        end
    )

    self:addButton(
        "清除做饭CD",
        function()
            local role = User:getRole()
            role:setTimeLimitFlag("做饭", 0, 0)
        end
    )

    self:addButton(
        "打印dinner数据",
        function()
            local role = User:getRole()
            local dinner = role:getHomelandAttr("dinner")
            print("-------------------- dinner ---------------------")
            Helper:print_lua_table(dinner)
        end
    )

    self:addButton(
        "搬家",
        function()
            local role = User:getRole()
            local fq = role:getHomelandAttr("fq")
            if not fq then
                PopText("你没有房契数据，无法搬家")
                return
            end
            fq.status = 1 --@搬家状态
            PopText("搬家完成")
        end
    )
    self:addButton(
        "清除所有练功木人数据",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            role:setAttr("lianGongItems", {})
        end
    )
    self:addButton(
        "增加所有仆人忠诚度100",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local fq = role:getHomelandAttr("fq")
            if not fq then
                PopText("你没有房契数据，无法增加")
                return
            end

            HttpManagerEx:testHomeland(
                1,
                {mid = role:getHouseId(), loyal = 180},
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            role:setMapWithId("user_fb_" .. fq.mid, nil)
                            PopText("所有仆人忠诚度增加100")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )
    self:addButton(
        "增加所有仆人忠诚度1000",
        function()
            HttpManagerEx:testHomeland(
                1,
                {mid = role:getHouseId(), loyal = 180},
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            role:setMapWithId("user_fb_" .. mid, nil)
                            PopText("所有仆人忠诚度增加1000")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "查看所有仆人",
        function()
            self:checkAllHomelandNpc()
        end
    )

    self:addButton(
        "删除所有仆人",
        function()
            HttpManagerEx:testHomeland(
                2,
                {mid = role:getHouseId()},
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            role:setAttr("homeLandRoleData", {})
                            role:setMapWithId("user_fb_" .. mid, nil)
                            PopText("成功删除所有仆人")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )
    self:addButton(
        "种植时间减少30分钟",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local plant = role:getHomelandAttr("plant")

            if MapIsEmpty(plant) then
                return
            end

            for k, v in pairs(plant) do
                if v.endTime then
                    v.endTime = math.max(v.endTime - 60 * 30, GetTime())
                elseif v.reTime then
                    v.reTime = math.max(v.reTime - 60 * 30, 0)
                end
            end
            PopText("所有种植完成时间减少30分钟。")
        end
    )
    self:addButton(
        "种植所有种植完成",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local plant = role:getHomelandAttr("plant")

            if MapIsEmpty(plant) then
                return
            end

            for k, v in pairs(plant) do
                if v.endTime then
                    v.endTime = GetTime()
                elseif v.reTime then
                    v.reTime = 0
                end
                v.status = 2
            end

            PopText("所有种植完成。")
        end
    )

    self:addButton(
        "偶遇模块",
        function()
            self:setOuYuBtn()
        end
    )

    self:addButton(
        "派遣模块",
        function()
            self:setDispatchTaskBtn()
        end
    )

    self:addButton(
        "一键解锁所有仆人特性（随机）",
        function()
            local role = User:getRole()
            local fq = role:getHomelandAttr("fq")
            if not fq then
                PopText("你没有房契数据，无法解锁")
                return
            end

            HttpManagerEx:testHomeland(
                3,
                {mid = role:getHouseId(), loyal = 180},
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            role:setMapWithId("user_fb_" .. fq.mid, nil)
                            PopText("一键解锁所有仆人特性")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    end
                end
            )
        end
    )

    self:addButton(
        "特殊房间功能CD限制去除",
        function()
            role:setTimeLimitFlag("品书", 0)
            role:setTimeLimitFlag("晶台闭关", 0)
            role:setTimeLimitFlag("设宴CD", 0)
            role:setDayFlag("观景", 0)
            role:setDayFlag("打水", 0)

            PopText("清除成功")
        end
    )

    self:addEditor(
        "指定怪客id战斗",
        "怪客模板id(2805)",
        function(editBox, text)
            if tonumber(text) == nil then
                PopText("怪客id错误")
                return
            end

            local npcId = text

            local JHGKMoBan = require("script.others.guaike").Sheet1
            
            local npcRole = JHGKMoBan[npcId]

            if not npcRole then
                PopText("怪客id错误")
                return
            end

            npcRole.name = "测试怪客"

            Npc:initNpc(npcRole)
            npcRole = Role:create(npcRole)

            local FightLayer = require("app.views.layer.FightLayer.FightLayer")
            FightLayer:startMapFight({clone(User:getRole())}, {npcRole}, function(fightLayer, eventType,...)
                local fight = fightLayer:getFight()
                if eventType == FightLayer.EVENT_TYPE_FIGHT_READY then
                    -- 战斗开始的时候设置下玩家
                    local role = fight:getRoleByTeamIdAndInTeamId(1, 1)
                    fight:setPlayer(role)
                    -- fight:start()
                    fightLayer:printRolePrologue(1, "切磋")
                elseif eventType == FightLayer.EVENT_TYPE_FIGHT_START then
                    PopText("战斗开始!!!")
                elseif eventType == FightLayer.EVENT_TYPE_FIGHT_FINISH then
                    local winTeamId, teams = ...
                    -- 隐藏按钮区域
                    fightLayer:callUIMemFunc("setButtonAreaVisble", false)
                    -- 显示战斗结束文本区域
                    fightLayer:callUIMemFunc("showFightEndTextArea")

                    -- 设置战斗结束文本区域的文本
                    if winTeamId == 1 then
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 1, "胜利")
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 2, "你战胜了" .. npcRole.name)
                    else
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 1, "失败")
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 2, "你被" .. npcRole.name .. "打趴在地")
                    end
                    
                    fightLayer:callUIMemFunc("setFightEndTextAreaReleaseFunc", function()
                        fightLayer:hide(function()
                            fightLayer:destroyInstance()
                        end)
                    end)
                elseif eventType == FightLayer.EVENT_TYPE_FIGHT_RUNAWAY then
                    fightLayer:hide(function()
                        fightLayer:destroyInstance()
                    end)
                end
            end)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:npcFunc(npc)
    self.ListView:removeAllItems()

    local npc = npc

    local npcId = npc.rwId

    local mid = npc.mid

    local function addZc(npcId, value)
        HttpManagerEx:updateEmployRoleData(
            npcId,
            mid,
            "free",
            value,
            0,
            function(status, errcode, errmsg, data)
                if status == 200 then
                    if errcode == 0 then
                        PopText("忠诚度增加 +" .. value)
                    else
                        print("errcode : ", errcode)
                        PopText(errmsg)
                    end
                else
                    PopText(errmsg)
                end
            end
        )
    end

    self:addButton(
        "忠诚度增加10 ",
        function()
            addZc(npcId, 10)
        end
    )
    self:addButton(
        "忠诚度增加50 ",
        function()
            addZc(npcId, 50)
        end
    )
    self:addButton(
        "忠诚度增加100 ",
        function()
            addZc(npcId, 100)
        end
    )
    self:addButton(
        "忠诚度增加500 ",
        function()
            addZc(npcId, 500)
        end
    )
    self:addButton(
        "忠诚度增加1000 ",
        function()
            addZc(npcId, 1000)
        end
    )

    self:addButton(
        "设置仆人进入闹事",
        function()
            print("mid =", mid, "npcId = ", npcId)
            HttpManagerEx:setPuRenStatus(
                mid,
                npcId,
                "naoshi",
                0,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("设置成功")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "设置仆人离开",
        function()
            HttpManagerEx:setPuRenStatus(
                mid,
                npcId,
                "leave",
                0,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("设置成功")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    end
                end
            )
        end
    )

    self:addButton(
        "设置门客进入云游状态",
        function()
            print("mid =", mid, "npcId = ", npcId)
            HttpManagerEx:setPuRenStatus(
                mid,
                npcId,
                "wild",
                0,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("设置成功")
                        else
                            print("errcode : ", errcode)
                            PopText(errmsg)
                        end
                    end
                end
            )
        end
    )

    -- ★ 2026-10-23（#17）：GM 修改仆人/管家特质
    self:addEditor(
        "修改特质（槽位1-3|特质id）",
        "例：1|texing001（特质id留空=清空该槽）",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入：槽位|特质id")
                return
            end
            local parts = string.split(text, "|")
            local slot = tonumber(parts[1])
            local tid = parts[2] or ""
            if slot == nil or slot < 1 or slot > 3 then
                PopText("槽位必须是 1/2/3")
                return
            end
            local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    PopText("特质已修改：" .. (data.trait1 or "空") .. "/" ..
                        (data.trait2 or "空") .. "/" .. (data.trait3 or "空"))
                else
                    PopText(errmsg or "修改失败")
                end
            end)
            HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_set_person_trait",
                {mid = mid, objId = npcId, slot = slot, traitId = tid}, nil,
                callback, IS_SHOW_WAITING)
        end
    )

    self:addButton(
        "返回",
        function()
            self:checkAllHomelandNpc()
        end
    )
end

function TestFuncLayer:checkAllHomelandNpc()
    --@RefType [app.models.role.Role#Role]
    local role = User:getRole()
    local fq = role:getHomelandAttr("fq")
    if MapIsEmpty(fq) then
        PopText("你没房子")
        return
    end

    HttpManagerEx:testHomeland(
        5,
        {mid = role:getHouseId()},
        function(status, errcode, errmsg, data)
            if status == 200 then
                if errcode == 0 then
                    if MapIsEmpty(data) then
                        return
                    end
                    self.ListView:removeAllItems()

                    for i, npc in ipairs(data) do
                        self:addButton(
                            npc.name,
                            function()
                                self:npcFunc(npc)
                            end
                        )
                    end
                    self:addButton(
                        "返回",
                        function()
                            self:setJiaYuanButton()
                        end
                    )
                else
                    print("errcode : ", errcode)
                    PopText(errmsg)
                end
            else
                PopText(errmsg)
            end
        end
    )
end

function TestFuncLayer:setDispatchTaskBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "完成所有派遣任务",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()
            --@RefType [app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager#DispatchTaskManager]
            local DispatchTaskManager = require("app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager")

            local tasks = role:getTasks()

            for taskId, task in pairs(tasks) do
                if task.state == TASK_STATE_DISPATCH then
                    task.endTime = GetTime()
                    DispatchTaskManager:finishTask(taskId, task)
                end
            end

            PopText("已完成所有派遣任务，进入玩家副本领取奖励。")
        end
    )

    self:addButton(
        "所有派遣任务加速30分钟",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()
            --@RefType [app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager#DispatchTaskManager]
            local DispatchTaskManager = require("app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager")

            local tasks = role:getTasks()

            for taskId, task in pairs(tasks) do
                if task.state == TASK_STATE_DISPATCH then
                    if task.endTime > GetTime() then
                        task.startTime = task.startTime - 1800
                        task.endTime = math.max(task.endTime - 1800, GetTime())
                    end
                    if task.endTime == GetTime() then
                        DispatchTaskManager:finishTask(taskId, task)
                    end
                end
            end

            PopText("所有派遣任务加速30分钟")
        end
    )

    self:addButton(
        "清除派遣列表数据",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()
            --@RefType [app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager#DispatchTaskManager]
            local DispatchTaskManager = require("app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager")

            local roleDispatchTask = role:getAttr("DispatchTask")

            roleDispatchTask.npcTaskList = {}

            PopText("已清除派遣列表数据。")
        end
    )

    self:addButton(
        "重置所有任务当日次数",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local tasks = role:getAttr("tasks")

            for k, v in pairs(tasks) do
                v.dCount = 0
            end

            PopText("重置所有任务当日次数")
        end
    )

    self:addButton(
        "返回",
        function()
            self:setJiaYuanButton()
        end
    )
end

function TestFuncLayer:setOuYuBtn()
    self.ListView:removeAllItems()

    --@RefType [app.models.HomelandModel.MapMeetModel.MapMeetUtil#MapMeetUtil]
    local MapMeetUtil = require("app.models.HomelandModel.MapMeetModel.MapMeetUtil")

    --@RefType [app.models.HomelandModel.MapMeetModel.OuYuModel#OuYuModel]
    local OuYuModel = require("app.models.HomelandModel.MapMeetModel.OuYuModel")

    local OUYUATTR = "ouYuTask"

    self:addButton(
        "查看偶遇信息",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local ouYuTask = role:getAttr(OUYUATTR)

            if not ouYuTask then
                PopText("你没有偶遇任务")
                return
            end

            local task = MapMeetUtil:getTaskById(ouYuTask.id)

            Helper:print_lua_table(ouYuTask)

            print("偶遇任务状态：", role:getFlag(task.mark))
        end
    )

    self:addButton(
        "设置当前偶遇任务为过期状态",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local ouYuTask = role:getAttr(OUYUATTR)

            if not ouYuTask then
                PopText("你没有偶遇任务")
                return
            end

            local task = MapMeetUtil:getTaskById(ouYuTask.id)

            ouYuTask.exTime = GetTime() - 10

            role:setAttr(OUYUATTR, ouYuTask)

            PopText("偶遇任务已过期")
        end
    )

    self:addButton(
        "设置偶遇任务标记2",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local ouYuTask = role:getAttr(OUYUATTR)

            if not ouYuTask then
                return
            end

            local task = MapMeetUtil:getTaskById(ouYuTask.id)

            role:setAttr(task.mark, 2)

            PopText("你的偶遇任务已完成。")
        end
    )

    self:addButton(
        "完成偶遇任务",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local ouYuTask = role:getAttr(OUYUATTR)

            if not ouYuTask then
                PopText("你没有偶遇任务")
                return
            end

            local task = MapMeetUtil:getTaskById(ouYuTask.id)

            role:setAttr(task.mark, 0)

            PopText("你的偶遇任务已完成。")
        end
    )

    self:addButton(
        "清除偶遇任务",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local ouYuTask = role:getAttr(OUYUATTR)

            role:setAttr(OUYUATTR, {})

            PopText("任务删除成功，进入副本前先刷新副本")
        end
    )

    self:addButton(
        "清除身世任务",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            local ssTask = role:getAttr("ssTask")

            if ssTask == nil or MapIsEmpty(ssTask) then
                PopText("你当前没有身世任务")
                return
            end

            local mid = role:getHouseId()

            local npcId = ssTask.serId

            local update_data = {
                {
                    rwId = npcId,
                    extra = {
                        shenshi_status = 0
                    }
                }
            }

            HttpManagerEx:updateEmployeeExtra(
                mid,
                update_data,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            role:setAttr("ssTask", {})
                            PopText("任务清除成功")
                        else
                            PopText("人物属性更改失败。")
                            print(errmsg, errcode)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:shimenVersion()
    self.ListView:removeAllItems()

    -- ★ 2026-11-16：师门任务（挂机）加速。任务计时是客户端档
    --   （`teacherGuaJiTask[task].endTime`），服务端只结算奖励，所以 GM 直接改本地
    --   结束时间并落档；到点后 `refreshRoleTask` 会把它置为「已完成待提交」。
    local function accelerateTeacherGuaJiTask(seconds)
        local role = User:getRole()
        local tasks = role:getAttr("teacherGuaJiTask")
        if type(tasks) ~= "table" then
            PopText("当前没有进行中的师门任务")
            return
        end
        local task
        for _, v in pairs(tasks) do
            if type(v) == "table" and v.state == TASK_STATE_GUAJI then
                task = v
                break
            end
        end
        if task == nil then
            PopText("当前没有进行中的师门任务")
            return
        end
        local endTime = tonumber(task.endTime)
        if endTime == nil then
            PopText("任务结束时间异常，请重新接取")
            return
        end
        task.endTime = endTime - seconds
        if task.endTime <= GetTime() then
            task.endTime = GetTime() - 1
        end
        local TeacherGuaJiTaskUtil = require("app.models.task.teacherGuaJiTask.TeacherGuaJiTaskUtil")
        TeacherGuaJiTaskUtil:refreshRoleTask(task)
        User:saveRole()
        local refreshTaskListFunc = TeacherGuaJiTaskUtil:getRefreshTaskListFunc()
        if refreshTaskListFunc then
            refreshTaskListFunc()
        end
        if task.state == TASK_STATE_TO_SUBMIT then
            PopText("师门任务已立即完成，可以提交")
        else
            PopText("师门任务已加速" .. tostring(seconds / 3600) .. "小时")
        end
    end

    self:addEditor(
        "师门任务加速(小时)",
        "1",
        function(editBox, text)
            local hours = tonumber(string.trim(text))
            if hours == nil or hours <= 0 then
                PopText("请输入大于0的小时数")
                return
            end
            accelerateTeacherGuaJiTask(hours * 3600)
        end
    )

    self:addButton(
        "立即完成当前师门任务",
        function()
            accelerateTeacherGuaJiTask(100000 * 3600)
        end
    )

    self:addButton(
        "通关前二十章",
        function()
            local role = User:getRole()

            local v01 = Map:getMapIdListInVolume("volume_1")
            local v02 = Map:getMapIdListInVolume("volume_2")

            for _, mapId in ipairs(v01) do
                role:setMapCompleted(mapId)
            end
            for _, mapId in ipairs(v02) do
                role:setMapCompleted(mapId)
            end

            PopText("通关前20章")
        end
    )

    --@RefType [src.app.models.family.FamilyGroup#FamilyGroup]
    local FamilyGroup = require("app.models.family.FamilyGroup")
    self:addButton(
        "清除舍友缓存",
        function()
            FamilyGroup:clearCache()
        end
    )

    self:addButton(
        "清除今日舍友相关操作标记",
        function()
            FamilyGroup:getGroupMembers(
                function(data)
                    if MapIsEmpty(data) then
                        return
                    end

                    local player = User:getRole()

                    for i, roleData in ipairs(data) do
                        local roleId = roleData.userid
                        for _, prefix in pairs(FamilyGroup.FLAGS_PREFIX) do
                            player:setDayFlag(prefix .. roleId, nil)
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "清除舍友切磋记录",
        function()
            FamilyGroup:getGroupMembers(
                function(data)
                    if MapIsEmpty(data) then
                        return
                    end

                    local player = User:getRole()

                    for i, roleData in ipairs(data) do
                        local roleId = roleData.userid
                        player:setDayFlag(FamilyGroup.FLAGS_PREFIX.DAY_FIGHT_FLAG .. roleId, nil)
                    end
                end
            )
        end
    )

    self:addButton(
        "退出师门小团体",
        function()
            HttpManagerEx:removeManpaiTeam(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("退出成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "清除师门任务存档",
        function()
            local role = User:getRole()
            role:setAttr("teacherGuaJiTask", {})
            role:removeRoleCurrState(ROLE_CURR_STATE_TEACHERGUAJI)
        end
    )

    self:addButton(
        "解锁门派唯一头衔",
        function()
            HttpManagerEx:setSoleTitle(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("解锁成功")
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "重新检测头衔是否解锁",
        function()
            local FamilyPrestige = require("app.models.family.FamilyPrestige")
            FamilyPrestige:getUserPrestige(
                function(data)
                    Helper:print_lua_table(data)
                end
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:teacherBuild()
    self.ListView:removeAllItems()

    self:addEditor(
        "刷新师门日常建设任务",
        "任务id",
        function(editBox, text)
            local str = string.trim(text)

            HttpManagerEx:testTeacherBuildAction(
                3,
                str,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("刷新成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton("师门指点次数刷新",function()
        HttpManagerEx:testResetSectGuidance(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                PopText("师门指点次数刷新成功！")
            else
                PopText(errmsg)
            end
        end,IS_SHOW_WAITING)
    end)

    self:addButton(
        "立即刷新门派昌盛度",
        function()
            HttpManagerEx:testTeacherBuildAction(
                6,
                1,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("刷新成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    local itemList = {
        reputation = 1,
        diligent = 2,
        sgbpoint = 4,
        gbpoint = 5,
        bmaterials1 = 7,
        bmaterials2 = 8,
        bmaterials3 = 9,
        bmaterials4 = 10,
        bmaterials5 = 11,
        bmaterials6 = 12,
        renown = 13,
        donate = 15,
        featscount = 16,
        -- ★ 2026-11-16：师门贡献点 / 师门声望（两者都只住统一钱包）
        gongxiandian = 18,
        prestige = 19
    }
    for k,v in pairs(itemList) do
        self:addEditor(
            User:getRole():getCHAttrName(k).."数量修改",
            "增减值",
            function(editBox, text)
                local str = string.trim(text)
    
                if tonumber(str) == nil then
                    PopText("填写非数字")
                    return
                end
    
                HttpManagerEx:testTeacherBuildAction(
                    v,
                    tonumber(str),
                    function(status, errcode, errmsg, data)
                        if status == 200 and errcode == 0 then
                            PopText("添加成功")
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING
                )
            end
        )
    end

    self:addButton(
        "重置每日捐献次数",
        function()
            HttpManagerEx:testTeacherBuildAction(
                14,
                0,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("重置每日捐献次数")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addEditor(
        "建筑建设值修改",
        "建筑类型id#增减值",
        function(editBox, text)
            local str = string.trim(text)

            local buildTypeId = string.split(text,"#")[1]

            local number = tonumber(string.split(text,"#")[2])

            if buildTypeId == nil or number == nil then
                PopText("检查填写参数格式 "..text)
                return
            end

            HttpManagerEx:testUpdateBuildingDegree(
                User:getRole():getFamilyId(),
                buildTypeId,
                number,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("添加成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "获得进入叛师挑战副本标记",
        function()
            User:getRole():setFlag("23defectstart",1)
            PopText("添加成功")
        end
    )

    self:addButton(
        "删除进入叛师挑战副本标记",
        function()
            User:getRole():setFlag("23defectstart",0)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:addFondDreamVersion()
    self.ListView:removeAllItems()
    local role = User:getRole()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "棋局选择",
        function()
            PopupLayerController:showLayer(
                "ChessboardLayer",
                function(layer)
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "删除南柯梦境存档",
        function()
            HttpManagerEx:deleteFondDreamRoleData(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("删除成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "臂力+20",
        function()
            local map = Map:getCurrMap()
            local player = map:getPlayer()
            player:addAttr("str", 20)
            PopText("臂力+20")
        end
    )
    self:addButton(
        "根骨+20",
        function()
            local map = Map:getCurrMap()
            local player = map:getPlayer()
            player:addAttr("con", 20)
            PopText("根骨+20")
        end
    )

    self:addButton(
        "身法+20",
        function()
            local map = Map:getCurrMap()
            local player = map:getPlayer()
            player:addAttr("dex", 20)
            PopText("身法+20")
        end
    )

    self:addEditor(
        "战队对决",
        "战队id1;战队id2",
        function(editBox, text)
            local function getTeam(indexOffset, combatId)
                local ChallengeMapResource = require("app.models.ChallengeMap.ChallengeMapResource")
                local team_info = ChallengeMapResource:getInstance():getNpcTeamMapById(combatId)

                local rightTeam = {}

                if team_info.pos1NPCbgID and team_info.pos1NPCbgID ~= 0 then
                    local name = team_info.pos1NPCname
                    local baseAttrId = team_info.pos1NPCbgID
                    local attrId = team_info.pos1AttributeID

                    local npcAttrRes = assert(requireWithEncrypt("script.challengeMap.fightNpcAttrs")[team_info.pos1AttributeLevel])
                    --@RefType [src.app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder#ChallengeMapFightNpcBuilder]
                    local builder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder"):create()
                    local r_character1 = builder:setAttrRes(npcAttrRes):setAttrId(attrId):setBaseAttrId(baseAttrId):setName(name):setPosIndex(1 + indexOffset):build()
                    table.insert(rightTeam, r_character1)
                end

                if team_info.pos2NPCbgID and team_info.pos2NPCbgID ~= 0 then
                    local name = team_info.pos2NPCname
                    local baseAttrId = team_info.pos2NPCbgID
                    local attrId = team_info.pos2AttributeID

                    local npcAttrRes = assert(requireWithEncrypt("script.challengeMap.fightNpcAttrs")[team_info.pos2AttributeLevel])
                    --@RefType [src.app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder#ChallengeMapFightNpcBuilder]
                    local builder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder"):create()
                    local r_character2 = builder:setAttrRes(npcAttrRes):setAttrId(attrId):setBaseAttrId(baseAttrId):setName(name):setPosIndex(2 + indexOffset):build()
                    table.insert(rightTeam, r_character2)
                end

                if team_info.pos3NPCbgID and team_info.pos3NPCbgID ~= 0 then
                    local name = team_info.pos3NPCname
                    local baseAttrId = team_info.pos3NPCbgID
                    local attrId = team_info.pos3AttributeID

                    local npcAttrRes = assert(requireWithEncrypt("script.challengeMap.fightNpcAttrs")[team_info.pos3AttributeLevel])
                    --@RefType [src.app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder#ChallengeMapFightNpcBuilder]
                    local builder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder"):create()
                    local r_character3 = builder:setAttrRes(npcAttrRes):setAttrId(attrId):setBaseAttrId(baseAttrId):setName(name):setPosIndex(3 + indexOffset):build()
                    table.insert(rightTeam, r_character3)
                end

                return rightTeam
            end

            local leftTeamId, rightTeamId, playerIndex = unpack(string.split(text, ";"))
            leftTeamId = tonumber(leftTeamId)
            rightTeamId = tonumber(rightTeamId)
            playerIndex = tonumber(playerIndex)

            local leftTeam = getTeam(0, leftTeamId)
            local rightTeam = getTeam(3, rightTeamId)

            if playerIndex then
                if playerIndex <= 3 then
                    leftTeam[playerIndex]:setPlayer(true)
                else
                    rightTeam[playerIndex - 3]:setPlayer(true)
                end
            else
                leftTeam[1]:setPlayer(true)
            end

            LogSystem:log("leftTeam:", leftTeam)
            LogSystem:log("rightTeam:", rightTeam)

            local FightFinishCallback = require("app.FightSystem.Fight.FightFinishCallback")

            --@RefType[src.app.FightSystem.Fight.FightFinishCallback#FightFinishCallback]
            local finishCallback = FightFinishCallback:create()

            finishCallback:setWinCallbackFunc(
                function()
                    print("你赢了！！！！！！！！！！")
                end
            )

            finishCallback:setLoseCallbackFunc(
                function()
                    print("你输了！！！！！！！！！")
                end
            )

            local FightRunner = require("app.FightSystem.FightRunner")
            local fight = FightRunner:mapFightRun(leftTeam, rightTeam, finishCallback)
        end
    )

    self:addEditor(
        "进阶对战",
        '{leftTeamId = {}, rightTeamId = {}, buffId = ""}',
        function(editBox, text)
            if text == "" then
                text = "{}"
            end
            local function getTeam(indexOffset, combatId)
                if combatId == nil then
                    local leftTeam = {}

                    local FightCommons = require("app.FightSystem.FightCommons")
                    local ChallengeMapFightPlayerBuilder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightPlayerBuilder")
                    local builder = ChallengeMapFightPlayerBuilder:create(User:getRole())

                    local l_character = builder:getCharacter()

                    l_character:setAttr("id", tostring(indexOffset + 1))

                    local pos = FightCommons.CHARACTER_POSITION[indexOffset + 1]
                    l_character:setPosIndex(indexOffset + 1)
                    l_character:setPosition(pos.x, pos.y, 0)

                    table.insert(leftTeam, l_character)
                    return leftTeam
                end

                local ChallengeMapResource = require("app.models.ChallengeMap.ChallengeMapResource")
                local team_info = ChallengeMapResource:getInstance():getNpcTeamMapById(combatId)

                local rightTeam = {}

                if team_info.pos1NPCbgID and team_info.pos1NPCbgID ~= 0 then
                    local name = team_info.pos1NPCname
                    local baseAttrId = team_info.pos1NPCbgID
                    local attrId = team_info.pos1AttributeID

                    local npcAttrRes = assert(requireWithEncrypt("script.challengeMap.fightNpcAttrs")[team_info.pos1AttributeLevel])
                    --@RefType [src.app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder#ChallengeMapFightNpcBuilder]
                    local builder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder"):create()
                    local r_character1 = builder:setAttrRes(npcAttrRes):setAttrId(attrId):setBaseAttrId(baseAttrId):setName(name):setPosIndex(1 + indexOffset):build()
                    table.insert(rightTeam, r_character1)
                end

                if team_info.pos2NPCbgID and team_info.pos2NPCbgID ~= 0 then
                    local name = team_info.pos2NPCname
                    local baseAttrId = team_info.pos2NPCbgID
                    local attrId = team_info.pos2AttributeID

                    local npcAttrRes = assert(requireWithEncrypt("script.challengeMap.fightNpcAttrs")[team_info.pos2AttributeLevel])
                    --@RefType [src.app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder#ChallengeMapFightNpcBuilder]
                    local builder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder"):create()
                    local r_character2 = builder:setAttrRes(npcAttrRes):setAttrId(attrId):setBaseAttrId(baseAttrId):setName(name):setPosIndex(2 + indexOffset):build()
                    table.insert(rightTeam, r_character2)
                end

                if team_info.pos3NPCbgID and team_info.pos3NPCbgID ~= 0 then
                    local name = team_info.pos3NPCname
                    local baseAttrId = team_info.pos3NPCbgID
                    local attrId = team_info.pos3AttributeID

                    local npcAttrRes = assert(requireWithEncrypt("script.challengeMap.fightNpcAttrs")[team_info.pos3AttributeLevel])
                    --@RefType [src.app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder#ChallengeMapFightNpcBuilder]
                    local builder = require("app.FightSystem.Factory.CharacterFactory.ChallengeMapFightNpcBuilder"):create()
                    local r_character3 = builder:setAttrRes(npcAttrRes):setAttrId(attrId):setBaseAttrId(baseAttrId):setName(name):setPosIndex(3 + indexOffset):build()
                    table.insert(rightTeam, r_character3)
                end

                return rightTeam
            end

            local config = loadstring("return " .. text)()

            local leftTeamId, rightTeamId = config.leftTeamId, config.rightTeamId
            leftTeamId = tonumber(leftTeamId)
            rightTeamId = tonumber(rightTeamId)

            local leftTeam = getTeam(0, leftTeamId)
            local rightTeam = getTeam(3, rightTeamId)

            leftTeam[1]:setPlayer(true)

            local FightFinishCallback = require("app.FightSystem.Fight.FightFinishCallback")

            --@RefType[src.app.FightSystem.Fight.FightFinishCallback#FightFinishCallback]
            local finishCallback = FightFinishCallback:create()

            finishCallback:setWinCallbackFunc(
                function()
                    print("你赢了！！！！！！！！！！")
                end
            )

            finishCallback:setLoseCallbackFunc(
                function()
                    print("你输了！！！！！！！！！")
                end
            )

            local FightRunner = require("app.FightSystem.FightRunner")
            local fight = FightRunner:mapFightRun(leftTeam, rightTeam, finishCallback)
        end
    )

    self:addEditor(
        "南柯梦境角色增加物品",
        "物品id;数量|物品id;数量",
        function(editBox, text)
            local str = text
            print("str = ", str)
            local map = Map:getCurrMap()
            local player = map:getPlayer()

            local function addItem(str1)
                local itemId, count
                if string.find(str1, ";") then
                    itemId = string.split(str1, ";")[1]
                    count = tonumber(string.split(str1, ";")[2])
                else
                    itemId = str1
                    count = 1
                end
                print("itemId = ", itemId, "count = ", count)
                player:addItemCount(itemId, count)
            end

            if string.find(str, "|") then
                local list = string.split(str, "|")
                for i, v in ipairs(list) do
                    addItem(v)
                end
            else
                addItem(str)
            end
        end
    )

    self:addEditor(
        "人物经验设定",
        "经验值",
        function(editBox, text)
            local str = string.trim(text)

            if tonumber(str) == nil then
                PopText("填写非数字")
                return
            end

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:setAttr("exp", tonumber(str))
        end
    )

    self:addEditor(
        "当前房间添加NPC",
        "npcid",
        function(editBox, text)
            local str = string.trim(text)

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            map:addRoomRole(map:getCurrRoomId(), str)
            map.__MapLayer:delayRefreshMap()
        end
    )

    self:addEditor(
        "南柯梦境角色设置技能经验",
        "技能id;经验值|技能id;经验值",
        function(editBox, text)
            local str = text

            local function setSkillExp(str1)
                local skillId, skillExp
                if string.find(str1, ";") then
                    skillId = string.split(str1, ";")[1]
                    skillExp = tonumber(string.split(str1, ";")[2])
                else
                    skillId = str1
                    skillExp = 1
                end
                local map = Map:getCurrMap()
                local player = map:getPlayer()

                skillExp = math.min(skillExp, player:conversionSkillExpAndLv("exp", player:getSkillLvLimit(skillId)))

                player:setSkill(skillId, {id = skillId, exp = tonumber(skillExp)})
                PopText("技能 ：" .. skillId .. " 经验设置为 " .. skillExp)
            end

            if string.find(str, "|") then
                local list = string.split(str, "|")
                for i, v in ipairs(list) do
                    setSkillExp(v)
                end
            else
                setSkillExp(str)
            end
        end
    )

    self:addEditor(
        "南柯梦境提升招式重数",
        "招式id;重数|招式id;重数",
        function(editBox, text)
            local str = text

            local function addZhaoLv(str1)
                local zhaoId, addLv
                if string.find(str1, ";") then
                    zhaoId = string.split(str1, ";")[1]
                    addLv = tonumber(string.split(str1, ";")[2])
                else
                    zhaoId = str1
                    addLv = 1
                end
                local map = Map:getCurrMap()
                local player = map:getPlayer()
                local currLv = player:getSkillZhaoLv(zhaoId)
                local maxLv = player:getZhaoLvLimit(zhaoId)
                if currLv >= maxLv then
                    PopText(zhaoId .. "已练至最高重数")
                    return
                end
                addLv = math.min(maxLv - currLv, addLv)
                currLv = currLv + addLv
                local exp = player:conversionZhaoExpAndLv("exp", currLv, player:getSkillZhaoPotEfficiency(zhaoId))

                local roleSkillZhao = {id = zhaoId, exp = exp}
                player:setSkillZhao(zhaoId, roleSkillZhao)
                PopText(zhaoId .. "提升了" .. addLv .. "重")
            end
            if string.find(str, "|") then
                local zhaoIdList = string.split(str, "|")
                for i, v in ipairs(zhaoIdList) do
                    addZhaoLv(v)
                end
            else
                addZhaoLv(str)
            end
        end
    )
end

function TestFuncLayer:addDreamVersion()
    self.ListView:removeAllItems()
    local role = User:getRole()

    local drSystem = require("app.models.DreamWorldModel.DreamSystem"):create(role)

    self:addEditor(
        "进入梦境",
        "梦境层数;门派模板;属性模板",
        function(editBox, text)
            local floorNum, sectMobanId, attrMobanId
            local Str = string.split(text, ";")
            floorNum = tonumber(Str[1])
            sectMobanId = tonumber(Str[2])
            attrMobanId = tonumber(Str[3])
            print("floorNum = ", floorNum, "sectMobanId = ", sectMobanId, "attrMobanId = ", attrMobanId)
            if floorNum == nil or floorNum <= 0 then
                PopText("请输入正确的层数")
                return
            end

            local addPijuanFunc = function(addValue)
                if addValue == 0 or type(addValue) ~= "number" then
                    return
                end
                local role = User:getRole()
                role:addAttr("pijuan", addValue)
                local text
                if addValue > 0 then
                    text = "随着梦境的深入，疲倦值增加" .. tostring(addValue) .. "点"
                else
                    text = "随着梦境的深入，疲倦值扣除" .. tostring(math.abs(addValue)) .. "点"
                end
                PopText(text)
            end

            local DreamRoleModel = require("app.models.DreamWorldModel.DreamRoleModel")
            PopupLayerController:showLayer(
                "DreamEntryLayer",
                function(layer)
                    local role = drSystem:createNewDreamRole(attrMobanId, sectMobanId)
                    role.dreamPoints = role.dreamPoints + User:getRole():getFinalAttr("drRoleMoneyAdd")
                    role.weight = role.weight + User:getRole():getFinalAttr("drRoleWeightAdd")
                    User:getRole():dispatchEvent("CreateNewDrPlayerEvent", {role = role})
                    layer:showLayer(
                        MAP_TYPE.FONDDREAMMAP,
                        function()
                            --上传服务器
                            DreamRoleModel:uploadDreamRole(
                                role:getTrimData(),
                                function(errcode, errmsg, data)
                                    if errcode == 0 then
                                        role.dreamWorld.eFloor = floorNum

                                        addPijuanFunc(data.addPijuan)
                                        if floorNum == 1 then
                                            drSystem:enterNewMap(role)
                                        else
                                            drSystem:enterMap(floorNum, role)
                                        end
                                        return true
                                    elseif errcode == 2 then
                                        --@desc 数据有变动，需重新创建
                                        role:destory()
                                        role = drSystem:createDreamRoleWithData(data)
                                        role.dreamWorld.eFloor = floorNum

                                        addPijuanFunc(data.addPijuan)
                                        if floorNum == 1 then
                                            drSystem:enterNewMap(role)
                                        else
                                            drSystem:enterMap(floorNum, role)
                                        end
                                        return true
                                    else
                                        PopText(errmsg)
                                        return false
                                    end
                                end
                            )
                        end
                    )
                    layer:setAfterFunc(
                        function()
                            local DreamTalentModel = require("app.models.DreamWorldModel.DreamTalentModel")
                            DreamTalentModel:unlockActiveTalent(User:getRole())

                            drSystem:showFloorSettleLayer(floorNum, User:getRole():getCurrMap())
                        end
                    )
                end
            )

            self:setVisible(false)
            -- self:hide()
        end
    )

    self:addEditor(
        "设置梦境门派模板权重",
        "门派1,权重1（emei,50）;门派2,权重2",
        function(editBox, text)
            local Str = string.split(text, ";")

            local debug_data = User:getRole():getDayFlag("DreamFamilyWeight")

            if debug_data == 0 then
                debug_data = {}
            end

            for k, v in pairs(Str) do
                local info = string.split(v, ",")

                local familyId = info[1]

                local weight = tonumber(info[2])

                debug_data[familyId] = weight
            end

            User:getRole():setDayFlag("DreamFamilyWeight", debug_data)
        end
    )

    self:addButton(
        "设置所有梦境门派模板权重为零",
        function()
            local dreamLeadrole = require("script.dreamworld.dreamLeadrole")

            local RoleSkillTab = dreamLeadrole["主角门派"]

            local debug_data = User:getRole():getDayFlag("DreamFamilyWeight")

            if debug_data == 0 then
                debug_data = {}
            end

            for k, v in pairs(RoleSkillTab) do
                debug_data[v.family] = 0
            end

            User:getRole():setDayFlag("DreamFamilyWeight", debug_data)
        end
    )

    self:addButton(
        "进入未完成梦境",
        function()
            local DreamRoleModel = require("app.models.DreamWorldModel.DreamRoleModel")
            DreamRoleModel:getDreamRoleFromWeb(
                function(roleData)
                    local role
                    local floorNum = 1
                    if roleData == nil then
                        PopText("没有未完成梦境")
                    else
                        --@desc 有数据，接上次数据继续未完梦境
                        role = drSystem:createDreamRoleWithData(roleData)
                        floorNum = Helper:getDef(role.dreamWorld.cFloor, 1)
                        PopupLayerController:showLayer(
                            "DreamEntryLayer",
                            function(layer)
                                layer:showLayer(
                                    MAP_TYPE.FONDDREAMMAP,
                                    function()
                                        drSystem:enterMap(floorNum, role)
                                    end
                                )
                            end
                        )
                    end
                    self:setVisible(false)
                    self:hide()
                end
            )
        end
    )

    self:addButton(
        "梦境币+10000",
        function()
            HttpManagerEx:updateCurrencyByType(
                "add",
                "dreamCoins",
                10000,
                nil,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("梦境币+" .. tostring(data.dreamCoins))
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )
    
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
    self:addButton(
        "完成梦境前置",
        function()
            User:getRole():setFlag("drqianzhi", 1)
            PopText("完成梦境前置")
        end
    )
    self:addButton(
        "重置梦境前置任务进度",
        function()
            User:getRole():setFlag("drqianzhi", nil)
            PopText("重置梦境前置任务进度")
        end
    )
    self:addButton(
        "梦境流程开始按钮",
        function()
            local DreamWorldPreConditionUtils = require("app.models.DreamWorldModel.DreamWorldPreConditionUtils")
            if DreamWorldPreConditionUtils:checkCanOpenPreTask() then
                local state = DreamWorldPreConditionUtils:checkCanToHome()
                if state == 2 then
                    self:setVisible(false)
                    self:hide()
                    DreamWorldPreConditionUtils:goHome()
                elseif state == 0 then
                    self:setVisible(false)
                    self:hide()
                    DreamWorldPreConditionUtils:startPreTask()
                elseif state == 1 then
                    PopText("少侠尚且未有家园，听闻华山村北石室的石床亦可入梦。")
                end
            end
        end
    )

    self:addEditor(
        "梦境角色加buff",
        "buff id",
        function(editBox, text)
            local buffId = tonumber(text)
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:addBuffV2(buffId)
        end
    )

    self:addButton(
        "梦境角色添加所有BUFF",
        function()
            local BuffData = require("script.Buff.BuffAll")["buff"]

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            for k, v in pairs(BuffData) do
                player:addBuffV2(v.id)
            end
        end
    )

    self:addButton(
        "梦境角色删除所有buff",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player._buffManager:removeAllBuff()
        end
    )

    self:addButton(
        "打印梦境角色buff信息",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            print("=============== start print =========================")
            player._buffManager:printBuffsInfo()
            print("=============== end print ========================= \n")
        end
    )

    self:addButton(
        "打印玩家buff信息",
        function()
            local role = User:getRole()

            print("=============== start print =========================")
            role._buffManager:printBuffsInfo()
            print("=============== end print ========================= \n")
        end
    )
    self:addEditor(
        "添加入梦buff",
        "buff id",
        function(editBox, text)
            local buffId = tonumber(text)
            local role = User:getRole()
            local AsleepBuff = {
                {
                    id = buffId,
                    startTime = GetTime()
                }
            }
            role:setAttr("AsleepBuff", AsleepBuff)
            role:updateRoleBuff()

            Helper:print_lua_table(role._roleBuff)
        end
    )

    self:addEditor(
        "查询梦境主角最终属性",
        "属性代号",
        function(editBox, text)
            local attrId = tonumber(text)
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            local attrName = AttrName[attrId]

            local value
            if attrId > 1200 then
                value = player:getBaseAttr(attrName)
            else
                value = player:getFinalAttr(attrName)
            end

            print(value)

            PopText(attrName .. " : " .. value)
        end
    )

    self:addEditor(
        "查询玩家最终属性",
        "属性代号",
        function(editBox, text)
            local attrId = tonumber(text)

            local player = User:getRole()

            local attrName = AttrName[attrId]

            local value
            if attrId > 1200 then
                value = player:getAttr(attrName)
            else
                value = player:getFinalAttr(attrName)
            end

            print(value)

            PopText(attrName .. " : " .. value)
        end
    )

    self:addButton(
        "清除梦境入梦buff",
        function()
            User:getRole():setAttr("AsleepBuff", {})
            PopText("清除成功")
        end
    )
    self:addButton(
        "清除梦境天赋",
        function()
            User:getRole():setAttr("PrepareTalent", {})
            local DreamTalentModel = require("app.models.DreamWorldModel.DreamTalentModel")
            local DreamTalent = User:getRole():getAttr("DreamTalent")
            for talentId, v in pairs(DreamTalent) do
                local talent = DreamTalentModel:getTalentAttrById(talentId)
                if talent.drbuffid and talent.drbuffid ~= 0 and talent.talentType == 1 then
                    print("清除 buff = ", talent.drbuffid)
                    User:getRole():removeBuffV2(talent.drbuffid)
                end
            end
            User:getRole():setAttr("DreamTalent", {})
            PopText("清除成功")
        end
    )

    self:addButton(
        "梦境角色增加经验+100000",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:addAttr("exp", 100000)
        end
    )

    self:addButton(
        "梦境角色臂力20",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:addAttr("str", 20)
        end
    )

    self:addButton(
        "梦境角色根骨20",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:addAttr("con", 20)
        end
    )

    self:addButton(
        "梦境角色身法20",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:addAttr("dex", 20)
        end
    )

    self:addButton(
        "梦境角色清醒值加5",
        function()
            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:addAttr("sober", 5)

            print("当前清醒值 = ", player:getAttr("sober"))
        end
    )

    self:addButton(
        "梦境角色增加neiLiLimit 1000",
        function()
            -- local map = Map:getMapById("drFloor_" .. 1)
            local map = Map:getCurrMap()
            local player = map:getPlayer()

            player:addAttr("neiLiLimit", 1000)
            player:addAttr("qiMax", 1000)
        end
    )

    self:addEditor(
        "疲倦值设定",
        "0",
        function(editBox, text)
            local value = tonumber(text)
            local player = User:getRole()
            player:setAttr("pijuan", value)
            PopText("疲倦值设定为" .. value)
        end
    )

    self:addButton(
        "玩家当前疲倦值打印",
        function()
            local role = User:getRole()
            local pijuan = role:getAttr("pijuan")
            print("当前疲倦值" .. pijuan)
            PopText("当前疲倦值" .. pijuan)
        end
    )

    self:addButton(
        "情绪切换",
        function()
            -- local map = Map:getMapById("drFloor_" .. 1)
            local map = Map:getCurrMap()
            local player = map:getPlayer()

            self.ListView:removeAllItems()

            local list = {}
            local DreamConst = require("app.models.DreamWorldModel.DreamConst")

            for k, v in pairs(DreamConst.EmotionType) do
                table.insert(list, v)
            end

            table.sort(
                list,
                function(a, b)
                    return a > b
                end
            )

            local Emotion = require("script.dreamworld.Emotion")
            local EmotionData = Emotion["emotion"]

            for i = 1, #list do
                local id = list[i]
                self:addButton(
                    EmotionData[tostring(id)].name,
                    function()
                        player.emotionMgr:changeEmotion(id)
                    end
                )
            end

            self:addButton(
                "返回",
                function()
                    self:addDreamVersion()
                end
            )
        end
    )

    self:addEditor(
        "梦境角色增加物品",
        "物品id;数量|物品id;数量",
        function(editBox, text)
            local str = text
            print("str = ", str)
            local map = Map:getCurrMap()
            local player = map:getPlayer()

            local function addItem(str1)
                local itemId, count
                if string.find(str1, ";") then
                    itemId = string.split(str1, ";")[1]
                    count = tonumber(string.split(str1, ";")[2])
                else
                    itemId = str1
                    count = 1
                end
                print("itemId = ", itemId, "count = ", count)
                player:addItemCount(itemId, count)
            end

            if string.find(str, "|") then
                local list = string.split(str, "|")
                for i, v in ipairs(list) do
                    addItem(v)
                end
            else
                addItem(str)
            end
        end
    )

    self:addEditor(
        "人物经验设定",
        "经验值",
        function(editBox, text)
            local str = string.trim(text)

            if tonumber(str) == nil then
                PopText("填写非数字")
                return
            end

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player:setAttr("exp", tonumber(str))
        end
    )

    self:addEditor(
        "梦境相关效果触发",
        "效果编号",
        function(editBox, text)
            local str = string.trim(text)

            if tonumber(str) == nil then
                PopText("填写非数字")
                return
            end

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            local DreamEffects = require("app.models.DreamWorldModel.DreamEffects")

            DreamEffects:triggerEffect(str, {role = player, map = map, roomId = map:getCurrRoomId()})
        end
    )

    self:addEditor(
        "当前房间添加NPC",
        "npcid",
        function(editBox, text)
            local str = string.trim(text)

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            map:addRoomRole(map:getCurrRoomId(), str)
            map.__MapLayer:delayRefreshMap()
        end
    )

    self:addEditor(
        "直接触发随机事件",
        "事件id",
        function(editBox, text)
            local EmotionData = require("script.dreamworld.Emotion")

            local randomEvents = EmotionData.randomEvents

            local event = randomEvents[text]

            if event == nil then
                PopText("没有该事件")
                return
            end

            PopText("触发事件：" .. event.id)

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player.emotionMgr:_triggerEffect(event.effects, {role = player, map = map, roomId = map:getCurrRoomId()})
            RichPrint("main", event.text)
        end
    )
    self:addEditor(
        "直接触发开箱事件",
        "事件id",
        function(editBox, text)
            local EmotionData = require("script.dreamworld.Emotion")

            local boxEvents = EmotionData.boxOpenEvents

            local event = boxEvents[text]

            if event == nil then
                PopText("没有该事件")
                return
            end

            PopText("触发事件：" .. event.id)

            local map = Map:getCurrMap()

            local player = map:getPlayer()

            player.emotionMgr:_triggerEffect(event.effects, {role = player, map = map, roomId = map:getCurrRoomId()})
            RichPrint("main", event.text)
        end
    )
    self:addButton(
        "梦境楼层生成npc重复检测",
        function()
            for i = 1, 50 do
                print("=============== 生成第" .. i .. " 层=================")

                local npc_dict = {}

                local map = drSystem:createMap(i)

                local rooms = map.room

                for roomId, room in pairs(rooms) do
                    local roleList = room.roleList
                    for i, npcId in ipairs(roleList) do
                        if npc_dict[npcId] == nil then
                            npc_dict[npcId] = {
                                count = 0,
                                roomIds = {},
                                roomTypes = {},
                                drEventIds = {}
                            }
                        end

                        npc_dict[npcId].count = npc_dict[npcId].count + 1
                        table.insert(npc_dict[npcId].roomIds, roomId)
                        table.insert(npc_dict[npcId].roomTypes, room.roomType)
                        table.insert(npc_dict[npcId].drEventIds, room.drEventId)
                    end
                end

                local repetitive_npc = {}
                for npcId, info in pairs(npc_dict) do
                    if info.count > 1 then
                        table.insert(repetitive_npc, {npcId, info})
                    end
                end

                if #repetitive_npc > 0 then
                    Helper:print_lua_table(repetitive_npc)
                else
                    print("没有重复NPC生成")
                end
            end
        end
    )

    self:addEditor(
        "梦境角色设置技能经验",
        "技能id;经验值|技能id;经验值",
        function(editBox, text)
            local str = text

            local function setSkillExp(str1)
                local skillId, skillExp
                if string.find(str1, ";") then
                    skillId = string.split(str1, ";")[1]
                    skillExp = tonumber(string.split(str1, ";")[2])
                else
                    skillId = str1
                    skillExp = 1
                end
                local map = Map:getCurrMap()
                local player = map:getPlayer()

                skillExp = math.min(skillExp, player:conversionSkillExpAndLv("exp", player:getSkillLvLimit()))

                player:setSkill(skillId, {id = skillId, exp = tonumber(skillExp)})
                PopText("技能 ：" .. skillId .. " 经验设置为 " .. skillExp)
            end

            if string.find(str, "|") then
                local list = string.split(str, "|")
                for i, v in ipairs(list) do
                    setSkillExp(v)
                end
            else
                setSkillExp(str)
            end
        end
    )

    self:addEditor(
        "梦境招式重数",
        "招式id;经验值|招式id;经验值",
        function(editBox, text)
            local str = text
            local function addZhaoExp(str1)
                local zhaoId, addExp
                if string.find(str1, ";") then
                    zhaoId = string.split(str1, ";")[1]
                    addExp = tonumber(string.split(str1, ";")[2])
                else
                    zhaoId = str1
                    addExp = 1
                end
                local map = Map:getCurrMap()
                local player = map:getPlayer()
                player:addSkillZhaoExp(zhaoId, addExp)
            end
            if string.find(str, "|") then
                local zhaoIdList = string.split(str, "|")
                for i, v in ipairs(zhaoIdList) do
                    addZhaoExp(v)
                end
            else
                addZhaoExp(str)
            end
        end
    )
end

function TestFuncLayer:addCreatedSkill()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "控制台查看已学自创武学数据",
        function()
            local role = User:getRole()

            local allSelfCreatedSkills = role:getSelfCreatedSkillSystem():getCreatedSkillData()

            if MapIsEmpty(allSelfCreatedSkills) == false then
                print("------------------------- 已学自创武学 ---------------------------")
                for skillId, skillInfo in pairs(allSelfCreatedSkills) do
                    print(" 技能id：" .. skillId .. "  名称：" .. skillInfo.name)
                end
                print("-------------------------------------------------------------\n")
            else
                PopText("你没有任何自创武学")
            end
        end
    )

    self:addButton(
        "查看正在创建的武学id",
        function()
            local role = User:getRole()
            local skill = role:getSelfCreatedSkillSystem():getSelfCreatingSkill()
            if skill:getId() ~= nil then
                print("正在自创的武学ID : " .. skill:getId())
            else
                PopText("你暂无自创中的武学")
            end
        end
    )

    self:addButton(
        "查看已创建完成的武学书籍",
        function()
            local role = User:getRole()
            local books = role:getSelfCreatedSkillSystem():getBooks()

            if MapIsEmpty(books) == false then
                print("------------------------- 已创建完成的书籍 ---------------------------")
                Helper:print_lua_table(books)
                print("-------------------------------------------------------------\n")
            else
                PopText("")
            end
        end
    )

    self:addEditor(
        "未完成武学或已完成书籍添加武学招式",
        "武学id;增加招式数量",
        function(editBox, text)
            local strs = string.split(text, ";")

            local skillId = strs[1]

            local num = strs[2]

            if skillId == nil or skillId == "" then
                PopText("技能ID填写错误")
                return
            end

            if tonumber(num) == nil or tonumber(num) <= 0 then
                PopText("招数数量填写错误")
                return
            end

            HttpManagerEx:testAddZhaoNum(
                skillId,
                num,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        -- 服务端已写入，拉一次最新的书/创作中数据，避免界面还是旧招式数
                        User:getRole():getSelfCreatedSkillSystem():downloadData()
                        PopText("添加成功。")
                    else
                        PopText(errmsg .. ":" .. errcode)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addEditor(
        "清除已学书籍的学习状态",
        "技能ID（可填数字书籍id，或 userid_selfCreatedSkill_x 全串）",
        function(editBox, text)
            -- ★ 2026-10-28：原来 `tonumber(text)` 会把控制台打印的
            --   `userid_selfCreatedSkill_3` 直接变成 nil→0，服务端永远删不到。
            --   服务端两种写法都认，这里原样传字符串。
            local skillId = tostring(text or ""):match("^%s*(.-)%s*$") or ""
            if skillId == "" then
                PopText("技能ID填写错误")
                return
            end
            HttpManagerEx:testClearBook(
                skillId,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        local role = User:getRole()
                        local allSelfCreatedSkills = role:getSelfCreatedSkillSystem():getCreatedSkillData()

                        -- 本地表的键是**书籍数据 id**；输入全串时先转回来。
                        local dataId = SkillHelper:skillIdToSelfCreatedSkillDataId(tostring(skillId))
                        local fullId = tostring(skillId)
                        if fullId == dataId then
                            fullId = SkillHelper:selfCreatedSkillDataIdToSkillId(
                                role:getAttr("userid"), dataId)
                        end
                        allSelfCreatedSkills[dataId] = nil
                        role:removeSkill(fullId)

                        PopText("清除成功。")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "清除已学习的自创武学数据",
        function()
            local role = User:getRole()
            role:deleteSelfCreatedSkillData()
            role:getSelfCreatedSkillSystem():updataSelfCreatedSkillMap()
        end
    )

    self:addButton(
        "清除所有自创武学书籍",
        function()
            HttpManagerEx:testDeleteBook(
                3,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        -- ★ 2026-10-28：服务端已清空 books/creating 与角色档里的
                        --   selfCreatedSkillData/skills；客户端也要同步，否则本会话
                        --   仍能打开已删书籍。
                        local role = User:getRole()
                        local system = role:getSelfCreatedSkillSystem()
                        system:downloadData()
                        role:deleteSelfCreatedSkillData()
                        system:updataSelfCreatedSkillMap()
                        for sid, _ in pairs(role.skills or {}) do
                            if string.find(tostring(sid), "_selfCreatedSkill_", 1, true) then
                                role:removeSkill(sid)
                            end
                        end
                        PopText("删除成功")

                        return true
                    else
                        PopText(errmsg)
                        return false
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "开启神功系统并打开界面",
        function()
            local role = User:getRole()
            local system = role:getSelfCreatedSkillSystem()
            system:openSystem()
            -- ★ 2026-10-28：开关记在 `_inherit_flags`，立刻同步一份到服务端，
            --   否则自动上传间隔（20~40 分钟）内重登会被旧存档打回"未开启"。
            self:syncRoleToServer(false)
            system:downloadData(function()
                PopupLayerController:showLayer("SelfCreatedSkillMenuUI", function(layer)
                    layer:showLayer(system)
                end)
            end)
        end
    )

    self:addButton(
        "打开自创武学界面（只打开，不改开关）",
        function()
            local system = User:getRole():getSelfCreatedSkillSystem()
            system:downloadData(function()
                PopupLayerController:showLayer("SelfCreatedSkillMenuUI", function(layer)
                    layer:showLayer(system)
                end)
            end)
        end
    )

    self:addButton(
        "关闭自创武学系统",
        function()
            local role = User:getRole()
            role:getSelfCreatedSkillSystem():closeSystem()
            self:syncRoleToServer(false)
        end
    )

    self:addButton(
        "地宫古迹任务修改",
        function()
            self:addDiGongTask()
        end
    )

    self:addButton(
        "添加自创武学道具",
        function()
            self:propBtn()
        end
    )

    self:addButton(
        "查看自创武学招式动画",
        function()
            self:selfCreatedZhaoAnim()
        end
    )
    self:addButton(
        "检查招式名称词库",
        function()
            local SelfCreatedSkillManager = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillManager.SelfCreatedSkillManager")
            local zhaoNameMap = SelfCreatedSkillManager:getZhaoNameMap()
            local randomResult = {
                {"words1", "words2"},
                {"words1", "words1", "words2"},
                {"words1", "words1", "words1", "words2"},
                {"words3", "words2"},
                {"words1", "words3", "words2"},
                {"words3", "words1", "words2"},
                {"words3", "words3", "words2"},
                {"words1", "words3"}
            }
            local maskOffList = {}
            for index, result in ipairs(randomResult) do
                local name1s, name2s, name3s, name4s = {}, {}, {}, {}
                if result[1] then
                    name1s = zhaoNameMap[result[1]]
                end
                if result[2] then
                    name2s = zhaoNameMap[result[2]]
                end
                if result[3] then
                    name3s = zhaoNameMap[result[3]]
                end
                if result[4] then
                    name4s = zhaoNameMap[result[4]]
                end
                local name = ""

                for i1, v1 in ipairs(name1s) do
                    name = v1
                    for i2, v2 in ipairs(name2s) do
                        name = v1 .. v2
                        if MapIsEmpty(name3s) == false then
                            for i3, v3 in ipairs(name3s) do
                                name = v1 .. v2 .. v3
                                if MapIsEmpty(name4s) == false then
                                    for i4, v4 in ipairs(name4s) do
                                        name = v1 .. v2 .. v3 .. v4
                                        print("规则 = ", result[1] .. result[2] .. result[3] .. result[4], "v1 = ", v1, "v2 = ", v2, "v3 = ", v3, "v4 = ", v4, "name = ", name)
                                        if Helper:isMaskOff(name) then
                                            table.insert(maskOffList, select(2, Helper:isMaskOff(name)))
                                        end
                                    end
                                else
                                    print("规则 = ", result[1] .. result[2] .. result[3], "v1 = ", v1, "v2 = ", v2, "v3 = ", v3, "name = ", name)
                                    if Helper:isMaskOff(name) then
                                        table.insert(maskOffList, select(2, Helper:isMaskOff(name)))
                                    end
                                end
                            end
                        else
                            print("规则 = ", result[1] .. result[2], "v1 = ", v1, "v2 = ", v2, "name = ", name)
                            if Helper:isMaskOff(name) then
                                table.insert(maskOffList, select(2, Helper:isMaskOff(name)))
                            end
                        end
                    end
                end
            end
            print("------------------招式名称屏蔽词-------------------")
            Helper:print_lua_table(maskOffList)
            print("------------------end-------------------")
        end
    )

    self:addButton(
        "检查武学名称词库",
        function()
            local SelfCreatedSkillManager = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillManager.SelfCreatedSkillManager")
            local skillNameMap = SelfCreatedSkillManager:getSkillNameMap()
            local randomResult = {
                {"words1", "words2"},
                {"words1", "words3"},
                {"words2", "words3"},
                {"words3", "words1", "words2"},
                {"words3"}
            }
            local maskOffList = {}
            for index, result in ipairs(randomResult) do
                local name1s, name2s, name3s = {}, {}, {}
                if result[1] then
                    name1s = skillNameMap[result[1]]
                end
                if result[2] then
                    name2s = skillNameMap[result[2]]
                end
                if result[3] then
                    name3s = skillNameMap[result[3]]
                end
                local name = ""

                for i1, v1 in ipairs(name1s) do
                    name = v1
                    if MapIsEmpty(name2s) == false then
                        for i2, v2 in ipairs(name2s) do
                            name = v1 .. v2
                            if MapIsEmpty(name3s) == false then
                                for i3, v3 in ipairs(name3s) do
                                    name = v1 .. v2 .. v3
                                    print("规则 = ", result[1] .. result[2] .. result[3], "v1 = ", v1, "v2 = ", v2, "v3 = ", v3, "name = ", name)
                                    if Helper:isMaskOff(name) then
                                        table.insert(maskOffList, select(2, Helper:isMaskOff(name)))
                                    end
                                end
                            else
                                print("规则 = ", result[1] .. result[2], "v1 = ", v1, "v2 = ", v2, "name = ", name)
                                if Helper:isMaskOff(name) then
                                    table.insert(maskOffList, select(2, Helper:isMaskOff(name)))
                                end
                            end
                        end
                    else
                        print("规则 = ", result[1], "v1 = ", v1, "name = ", name)
                        if Helper:isMaskOff(name) then
                            table.insert(maskOffList, select(2, Helper:isMaskOff(name)))
                        end
                    end
                end
            end
            print("------------------武学名称屏蔽词-------------------")
            Helper:print_lua_table(maskOffList)
            print("------------------end-------------------")
        end
    )

    self:addButton(
        "清除每日创作上限缓存",
        function()
            HttpManagerEx:deleteCreateBookDayLimit(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("删除成功")

                        return true
                    else
                        PopText(errmsg)
                        return false
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )
end

function TestFuncLayer:addDiGongTask()
    self.ListView:removeAllItems()
    local SelfCreatedSkillTaskModel = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillTask.SelfCreatedSkillTaskModel")
    local acceptConfig = {
        task_id = "task22",
        start_time = GetTime(),
        finish_time = 0,
        end_time = 0,
        state = TASK_STATE_ACCEPT,
        dcount = 0,
        extra = {
            gujiPoint = 0,
            roleLv = User:getRole():getLv(),
            luck = Helper:mathFloor(User:getRole():getFinalAttr("luck")),
            kongfu = Helper:mathFloor(User:getRole():getKongfu()),
            exp = Helper:mathFloor(User:getRole():getAttr("exp"))
        }
    }

    local completeConfig = {
        task_id = "task22",
        finish_time = GetTime(),
        end_time = 0,
        state = TASK_STATE_TO_SUBMIT,
        dcount = 0,
        extra = {
            gujiPoint = 0,
            roleLv = User:getRole():getLv(),
            luck = Helper:mathFloor(User:getRole():getFinalAttr("luck")),
            kongfu = Helper:mathFloor(User:getRole():getKongfu()),
            exp = Helper:mathFloor(User:getRole():getAttr("exp"))
        }
    }

    local submitConfig = {
        task_id = "task22",
        start_time = GetTime(),
        finish_time = GetTime(),
        end_time = GetTime(),
        state = TASK_STATE_COMPLETE,
        dcount = 1,
        extra = {
            gujiPoint = 100,
            roleLv = User:getRole():getLv(),
            luck = Helper:mathFloor(User:getRole():getFinalAttr("luck")),
            kongfu = Helper:mathFloor(User:getRole():getKongfu()),
            exp = Helper:mathFloor(User:getRole():getAttr("exp"))
        }
    }

    local updateTask = function(updateInfo)
        HttpManagerEx:testUpdateTask(
            "task22",
            updateInfo,
            function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    PopText("更新成功！")

                    SelfCreatedSkillTaskModel:__updateTaskInfo(updateInfo)

                    return true
                else
                    PopText(errmsg)
                    return false
                end
            end,
            IS_SHOW_WAITING
        )
    end

    self:addButton(
        "任务清零",
        function()
            local config = clone(acceptConfig)
            config.start_time = 0
            config.state = TASK_STATE_IDLE
            User:getRole():setFlag("digongguji", 0)
            updateTask(config)
        end
    )

    self:addButton(
        "接取任务",
        function()
            updateTask(acceptConfig)
        end
    )

    self:addButton(
        "接取任务（接取时间提前1天）",
        function()
            local config = clone(acceptConfig)
            config.start_time = GetTime() - 3600 * 24
            updateTask(config)
        end
    )

    self:addEditor(
        "完成任务并设置地宫积分",
        "0",
        function(editBox, text)
            local point = Helper:getDef(tonumber(text), 0)

            local role = User:getRole()

            local task = role:getTask("task22")

            if task.state == TASK_STATE_IDLE then
                PopText("先接取任务")
                return
            end

            local config = clone(completeConfig)

            config.extra.gujiPoint = point

            updateTask(config)
        end
    )

    self:addButton(
        "完成任务(完成时间提前1天)",
        function(editBox, text)
            local role = User:getRole()

            local task = role:getTask("task22")

            if task.state ~= TASK_STATE_ACCEPT then
                PopText("先接取任务")
                return
            end

            local config = clone(completeConfig)

            config.start_time = GetTime() - 3600 * 24 - 60

            config.finish_time = GetTime() - 3600 * 24

            config.extra.gujiPoint = 1

            updateTask(config)
        end
    )

    self:addButton(
        "提交任务",
        function()
            SelfCreatedSkillTaskModel:submitTask(
                function(result, taskInfo, rewards)
                    if result == 0 then
                        local clientReward = rewards.client
                        local role = User:getRole()
                        if MapIsEmpty(clientReward.attrs) == false then
                            for attrName, value in pairs(clientReward.attrs) do
                                if value > 0 then
                                    PopText(role:getCHAttrName(attrName) .. " +" .. value)
                                end
                            end
                        end

                        local serverReward = rewards.server

                        if MapIsEmpty(serverReward.currency) == false then
                            for currencyName, value in pairs(serverReward.currency) do
                                if value > 0 then
                                    PopText(role:getCHAttrName(currencyName) .. " +" .. value)
                                end
                            end
                        end

                        local SelfCreatedSkillManager = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillManager.SelfCreatedSkillManager")
                        if MapIsEmpty(serverReward.selfCreatedItems) == false then
                            for itemId, count in pairs(serverReward.selfCreatedItems) do
                                if tonumber(count) > 0 then
                                    PopText(SelfCreatedSkillManager:getPropMap(itemId).name .. " +" .. tostring(count))
                                end
                            end
                        end
                    elseif result == 1 then
                        PopText("任务已提交，无需重复提交。")
                    elseif result == 2 then
                        PopText("提交失败，任务未接取。")
                    elseif result == 3 then
                        PopText("提交失败，任务尚未完成。")
                    elseif result == 4 then
                        PopText("提交失败，该任务已超过提交时间。")
                    end
                end
            )
        end
    )

    self:addButton(
        "提交任务(时间提前1天，无奖励获得)",
        function()
            local config = clone(submitConfig)
            config.start_time = GetTime() - 3600 * 24 - 120
            config.finish_time = GetTime() - 3600 * 24 - 60
            config.end_time = GetTime() - 3600 * 24
            updateTask(config)

            PopText("提交时间设置为 ：" .. Helper:getTimeStrCNFormat(config.end_time))
        end
    )

    self:addButton(
        "返回",
        function()
            self:addCreatedSkill()
        end
    )
end

function TestFuncLayer:propBtn()
    self.ListView:removeAllItems()
    local PropMap = require("script.selfCreatedSkill.propMap")["Sheet1"]
    for k, v in pairs(PropMap) do
        self:addEditor(
            -- ★ 2026-10-28：服务端 `add_prop` 是**增量**语义（正数增加、负数扣减），
            --   原来的「修改数量」容易让人以为是"设为 N"。
            "修改" .. v.name.."数量（正加负减）",
            "数量（正数增加 / 负数扣减）",
            function(editBox, text)
                local num = tonumber(text)

                if not num then
                    PopText("数量异常！！！")
                    return
                end

                HttpManagerEx:addProp(
                    v.id,
                    num,
                    function(status, errcode, errmsg, data)
                        if status == 200 then
                            if errcode == 0 then
                                PopText("添加成功")
                            else
                                PopText(errmsg)
                            end
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING
                )
            end
        )
    end
end

function TestFuncLayer:newBattle()
    local FightUtil = require("app.FightSystem.FightUtil.FightUtil")
    self.ListView:removeAllItems()

    self:addEditor(
        "播放新版动画资源",
        "输入开始播放序号,默认为1",
        function(editBox, text)
            if text == nil or text == "" then
                text = 1
            end

            local animIndex = tonumber(text)

            PopupLayerController:showLayer(
                "AnimTestLayer",
                function(layer)
                    local animRes = require("script.newbattle.demo.animRes")["动画资源"]
                    local anims = {}

                    for k, v in pairs(animRes) do
                        if v.altlasPath == "Anim/gongfu1/gongfu" then
                            table.insert(anims, v)
                        end
                    end
                    table.sort(
                        anims,
                        function(a, b)
                            return tonumber(a.id) < tonumber(b.id)
                        end
                    )
                    
                    layer:setIndex(animIndex)
                    layer:setAnimList(anims)
                    layer:showLayer()
                end
            )
        end
    )

    self:addEditor(
        "播放旧版动画资源",
        "输入开始播放序号,默认为1",
        function(editBox, text)
            if text == nil or text == "" then
                text = 1
            end

            local animIndex = tonumber(text)

            PopupLayerController:showLayer(
                "AnimOldFightTestLayer",
                function(layer) 
                    local anims = require("app.views.layer.DebugLayer.testOldFightAnimRes")
                    layer:setIndex(animIndex)
                    layer:setAnimList(anims)
                    layer:showLayer()
                end
            )
        end
    )

    -- self:addButton(
    --     "检查被动招式动画资源",
    --     function()
    --         local skillRes = require("script.newbattle.demo.skillRes")["武学"]
    --         local AutoZhaoFactory = require("app.FightSystem.Factory.FightSkillFactory.AutoZhaoFactory")
    --         local SkillFactory = require("app.FightSystem.Factory.FightSkillFactory.SkillFactory")
    --         local WeaponTypesResManager = require("app.FightSystem.FightRole.CharacterEquipment.WeaponTypesResManager")
    --         local AnimResManager = require("app.FightSystem.ResourceManager.AnimResManager")
    --         local AnimResInfo = AnimResManager:getAnimResInfo()
    --         print("-----------------------检查开始---------------------")
    --         for k, v in pairs(skillRes) do
    --             local skillId = v.id
    --             local skill = SkillFactory:createSkill(skillId)
    --             if skill:isAttackSkill() == true then
    --                 local weaponTypes = skill:getWeaponTypes()

    --                 local autoZhaoCombs = skill:getAutoZhaoCombs()

    --                 for i, autoZhaoComb in ipairs(autoZhaoCombs) do
    --                     local animResIds = {}
    --                     local zhaoinfoList = autoZhaoComb:getAtkList()

    --                     for index, zhaoinfo in ipairs(zhaoinfoList) do
    --                         local animResId = zhaoinfo:getAnimResId()

    --                         for i, weaponType in ipairs(weaponTypes) do
    --                             local weaponInfo = WeaponTypesResManager:getWeaponInfo(weaponType)
    --                             local weaponModule = weaponInfo.weaponModule

    --                             local attack_anim_info = AnimResInfo.attack_anim[tostring(animResId) .. "|" .. weaponModule]
    --                             if attack_anim_info == nil then
    --                                 local text =
    --                                     "武学:" .. skillId .. " " .. autoZhaoComb:getZhaoIdText() .. " 第" .. index .. "段攻击" .. " 无动画资源ID：" .. animResId .. " 武器模组： " .. weaponModule .. " 所对应的攻击动画"

    --                                 print(text)
    --                             end
    --                         end
    --                     end
    --                 end
    --             end
    --         end
    --         print("-----------------------检查结束---------------------")
    --     end
    -- )

    -- self:addButton(
    --     "检查主动招式动画资源",
    --     function()
    --         local skillRes = require("script.newbattle.demo.skillRes")["武学"]
    --         local ActiveFactory = require("app.FightSystem.Factory.FightSkillFactory.ActiveFactory")
    --         local SkillFactory = require("app.FightSystem.Factory.FightSkillFactory.SkillFactory")
    --         local WeaponTypesResManager = require("app.FightSystem.FightRole.CharacterEquipment.WeaponTypesResManager")
    --         local AnimResManager = require("app.FightSystem.ResourceManager.AnimResManager")
    --         local AnimResInfo = AnimResManager:getAnimResInfo()
    --         print("-----------------------检查主动招式开始---------------------")
    --         local function checkFunc(skillId, zhaoinfo, typeText)
    --             local animResId = zhaoinfo:getAnimResId()
    --             local attack_anim_info = AnimResInfo.other_anim[tostring(animResId)]
    --             if attack_anim_info == nil then
    --                 local text = "武学:" .. skillId .. typeText .. " 主动招式动作id :" .. zhaoinfo:getId() .. " 无动画资源：" .. animResId .. "所对应的攻击动画"

    --                 print(text)
    --             end
    --         end

    --         local function checkIsAttackFunc(skillId, zhaoinfo, weaponTypes, typeText)
    --             local animResId = zhaoinfo:getAnimResId()

    --             for i, weaponType in ipairs(weaponTypes) do
    --                 local weaponInfo = WeaponTypesResManager:getWeaponInfo(weaponType)
    --                 local weaponModule = weaponInfo.weaponModule

    --                 local attack_anim_info = AnimResInfo.attack_anim[tostring(animResId) .. "|" .. weaponModule]
    --                 if attack_anim_info == nil then
    --                     local text = "武学:" .. skillId .. typeText .. " 主动招式动作id :" .. zhaoinfo:getId() .. " 无动画资源：" .. animResId .. " 武器模组： " .. weaponModule .. " 所对应的攻击动画"

    --                     print(text)
    --                 end
    --             end
    --         end

    --         for k, v in pairs(skillRes) do
    --             local skillId = v.id
    --             local skill = SkillFactory:createSkill(skillId)
    --             local weaponTypes = skill:getWeaponTypes()
    --             local actId_list = skill:getActiveZhaos()

    --             for _, actId in ipairs(actId_list) do
    --                 for lv = 1, 11 do
    --                     local activeSkillComb = ActiveFactory:createActiveZhaoComb(actId, lv)
    --                     local zhaoinfoList = activeSkillComb:getAtkList()
    --                     local readyZhaoInfo = activeSkillComb:getReadyZhao()
    --                     local isAttck = false
    --                     if #(activeSkillComb:getHurtIDs()) > 0 then
    --                         isAttck = true
    --                     end

    --                     if isAttck == false then
    --                         if readyZhaoInfo then
    --                             checkFunc(skillId, readyZhaoInfo, "  主动准备招式动作  ")
    --                         end
    --                         if #zhaoinfoList > 0 then
    --                             for index, zhaoinfo in ipairs(zhaoinfoList) do
    --                                 checkFunc(skillId, zhaoinfo, "  主动攻击招式动作组  ")
    --                             end
    --                         end
    --                     else
    --                         if readyZhaoInfo then
    --                             checkFunc(skillId, readyZhaoInfo, "  主动准备招式动作  ")
    --                         end
    --                         if #zhaoinfoList > 0 then
    --                             for index, zhaoinfo in ipairs(zhaoinfoList) do
    --                                 checkIsAttackFunc(skillId, zhaoinfo, weaponTypes, "  主动攻击招式动作组  ")
    --                             end
    --                         end
    --                     end
    --                 end
    --             end
    --         end
    --         print("-----------------------检查结束---------------------")
    --     end
    -- )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:hangUpTaskNewVersion()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    local TestHangUpTaskUtil = require("app.models.Task2.TestHangUpTaskUtil")
    self:addButton(
        "根据当前状态重置挂机系统",
        function()
            TestHangUpTaskUtil:resetAllTasks()
        end
    )

    self:addButton(
        "打印当前挂机版本号",
        function()
            local role = User:getRole()

            --@RefType [src.app.models.Task2.HangUpTaskSystem#HangUpTaskSystem]
            local hangUpSystem = role:getHangUpSystem()

            print(hangUpSystem:getVersion())
        end
    )

    self:addButton(
        "模拟挂机版本号异常",
        function()
            local num1 = math.random(1,100)
            local num2 = math.random(1,100)
            local version = num1.."SASDKALDKSALKDAFKLAJDSA"..num2

            TestHangUpTaskUtil:setHangUpVersion(version)

            print("version:",version)
        end
    )

    self:addButton(
        "设置固定挂机版本号",
        function()
            TestHangUpTaskUtil:setHangUpVersion("SASDKALDKSALKDAFKLAJDSA")

            print("version:SASDKALDKSALKDAFKLAJDSA")
        end
    )

    self:addButton(
        "设置当前挂机最大时长",
        function()
            TestHangUpTaskUtil:finishCurrTaskByMaxTime()
        end
    )

    self:addEditor(
        "增加当前挂机时长",
        "秒",
        function(editBox, text)
            local sec = tonumber(text)

            TestHangUpTaskUtil:addHangUpTaskTime(sec)
        end
    )

    self:addButton(
        "重置点击任务单日次数",
        function()
            TestHangUpTaskUtil:resetWorkTasksDailyCount()
        end
    )

    local function getTime(timeList)
        local month = tonumber(timeList[1])
        local day = tonumber(timeList[2])
        local hour = tonumber(timeList[3])
        local min = tonumber(timeList[4])
        if month == nil or month < 1 or month > 12 then
            error("月份格式不对 month = " .. month)
        end
        if day == nil or day < 1 or day > 31 then
            error("日期格式不对 day = " .. day)
        end
        if hour == nil or hour < 1 or hour > 24 then
            error("小时格式不对 hour = " .. hour)
        end
        if min == nil or min < 1 or min > 60 then
            error("分钟格式不对 min = " .. min)
        end

        local retTime = (os.time({year = 2021, month = month, day = day, hour = hour, min = min, sec = 0}) - Helper:getTimeZone())

        if os.date("*t", retTime).isdst then
            return retTime + 3600
        else
            return retTime
        end
    end

    self:addEditor(
        "上传雅士开始和结束时间数据",
        "开始:月,日,时,分;结束:月,日,时,分|开始:月,日,时,分;结束:月,日,时,分",
        function(editBox, text)
            local timesList = string.split(text, "|")
            local timeCount = #timesList
            for i = 1, timeCount do
                local time_str = string.split(timesList[i], ";")
                local strat_time_str = time_str[1]
                local end_time_str = time_str[2]

                local strat_time = getTime(string.split(strat_time_str, ","))
                local end_time = getTime(string.split(end_time_str, ","))
                print("------" .. i .. "------" .. "strat_time_str = ", strat_time_str, "end_time_str = ", end_time_str, "开始时间戳 = ", strat_time, "结束时间戳 = ", end_time)

                HttpManagerEx:testSetUpdateYaShiTime(
                    strat_time,
                    end_time,
                    function(status, errcode, errmsg, data)
                        if status == 200 and errcode == 0 then
                            PopText("上传成功了第" .. i .. "条")

                            return true
                        else
                            PopText(errmsg)
                            return false
                        end
                    end,
                    IS_SHOW_WAITING
                )
            end
        end
    )

    local function addYaShiTime(dayNum)
        if type(dayNum) ~= "number" then
            PopText("天数有误 dayNum = " .. dayNum)
            return
        end
        HttpManagerEx:getYaShiExpiredTime(
            function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    local endTime = data.yashi
                    if endTime == nil or endTime == 0 then
                        endTime = GetTime()
                    end
                    local strat_time = GetTime()
                    local end_Time = endTime + (dayNum * 24 * 60 * 60)
                    HttpManagerEx:testSetUpdateYaShiTime(
                        strat_time,
                        end_Time,
                        function(status, errcode, errmsg, data)
                            if status == 200 and errcode == 0 then
                                PopText("上传成功,增加" .. dayNum .. "天雅士")
                                User:getRole():updateYaShiStatus(end_Time)
                                return true
                            else
                                PopText(errmsg)
                                return false
                            end
                        end,
                        IS_SHOW_WAITING
                    )
                else
                    PopText(errmsg)
                    return false
                end
            end,
            IS_SHOW_WAITING
        )
    end
    self:addEditor(
        "增加雅士天数",
        "填天数",
        function(editBox, text)
            local dayNum = tonumber(text)
            addYaShiTime(tonumber(text))
        end
    )

    self:addButton(
        "增加雅士1天",
        function()
            addYaShiTime(1)
        end
    )

    self:addButton(
        "增加雅士3天",
        function()
            addYaShiTime(3)
        end
    )

    self:addButton(
        "增加雅士7天",
        function()
            addYaShiTime(7)
        end
    )

    self:addButton(
        "打印当前版本挂机信息",
        function()
            TestHangUpTaskUtil:viewHangUpDetail()
        end
    )

    self:addButton(
        "打印测试奖励",
        function()
            TestHangUpTaskUtil:testRewards()
        end
    )

    self:addButton(
        "打印测试开始挂机后奖励",
        function()
            TestHangUpTaskUtil:testCalAfterStartInfo()
        end
    )

    self:addButton(
        "打印测试挂机奖励计算",
        function()
            TestHangUpTaskUtil:testPlayerHangUpReward()
        end
    )

    self:addEditor(
        "历练任务提交测试",
        "任务id",
        function(editBox, text)
            local taskId = text
            local role = User:getRole()
            role:getLiLianTaskSystem():submitZhuDongTask(taskId)
        end
    )
end

function TestFuncLayer:fistFoot()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    local function refreshFistAfterGM(role, message)
        role:getFistFootSystem():pullData(function(ok, err)
            if ok then
                PopText(message)
            else
                PopText("已保存，但刷新拳脚数据失败：" .. tostring(err or "未知错误"))
            end
        end)
    end

    local function fistTaskRequest(endpoint, params)
        local role = User:getRole()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if User:getRole() ~= role then return true end
            if status == 200 and errcode == 0 and type(data) == "table" and type(data.guajiInfo) == "table" then
                role:getFistFootSystem():setGuaJiInfo(data.guajiInfo)
                local task = data.guajiInfo
                if task.taskId then
                    PopText("拳脚修行：" .. tostring(task.taskId) .. "，开始时间 " .. tostring(task.startTime)
                        .. "，加速 " .. tostring(task.speedUpTime) .. " 秒")
                else
                    PopText("当前没有拳脚修行")
                end
            else
                PopText(errmsg or "拳脚修行操作失败")
            end
            return status == 200
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. endpoint, {data = params}, nil, callback, IS_SHOW_WAITING)
    end

    self:addButton("查看拳脚修行", function()
        fistTaskRequest("test_get_fist_task", {})
    end)
    self:addEditor("设置拳脚修行开始时间", "时间戳（秒）", function(editBox, text)
        local value = tonumber(text)
        if not value or value <= 0 or value ~= math.floor(value) then
            PopText("请输入有效的开始时间")
            return
        end
        fistTaskRequest("test_update_fist_task", {startTime = value})
    end)
    self:addEditor("设置拳脚修行加速时间", "秒", function(editBox, text)
        local value = tonumber(text)
        if not value or value < 0 or value ~= math.floor(value) then
            PopText("请输入非负整数秒数")
            return
        end
        fistTaskRequest("test_update_fist_task", {speedUpTime = value})
    end)
    self:addButton("清除当前拳脚修行", function()
        fistTaskRequest("test_update_fist_task", {reset = true})
    end)

    self:addButton("选择特性效果",function()
        self.ListView:removeAllItems()

        self:addButton(
            "返回",
            function()
                self:fistFoot()
            end
        )

        local SkillClassifyManager = require("app.FightSystem.FightSkill.SkillClassifyManager")
        local FistFootConst = require("app.models.FistFootSystem.FistFootConst")
        local role = User:getRole()
        local list = role:getFistFootSystem():getBranchInfo()

        for type, v in pairs(list) do
            local name = SkillClassifyManager:getClassifyInfo(tostring(type)).thirdTypeName
            self:addButton(
                name,
                function()
                    self.ListView:removeAllItems()

                    self:addButton(
                        "返回",
                        function()
                            self:fistFoot()
                        end
                    )
                    
                    local techniqueList = role:getFistFootSystem():getTechniqueList(tostring(type))
                    
                    for k, technique in pairs(techniqueList) do
                        local basicTechnique = role:getFistFootSystem():getBasicFistFootTechnique(technique.id,technique.lv)
                        if basicTechnique:isEffect() == FistFootConst.TechniqueType.Special and technique.lv > 0 then
                            local techniqueName = basicTechnique:getName()
                            local poolId = basicTechnique:getPapool()
                            self:addButton(
                                techniqueName,
                                function()
                                    self.ListView:removeAllItems()
    
                                    self:addButton(
                                        "返回",
                                        function()
                                            self:fistFoot()
                                        end
                                    )
                                    
                                    role:getFistFootSystem():getCharacterPoolInfo(
                                        poolId,
                                        function(isOk,msg,data)
                                            if isOk then
                                                local characterList = data.characterList
                                                for i, character in pairs(characterList) do
                                                    if character.state ~= 0 then
                                                        local effect = role:getFistFootSystem():getFistFootEffect(character.id,technique.lv)
                                                        local characterName = effect:getName()
                                                        self:addButton(characterName,function()
                                                            local dataVer = role:getServerActionSystem():getDataVersion()
                                                            local codeVer = role:getFistFootSystem():getCodeVersion()
                                                            HttpManagerEx:testUpdateTechniqueFeature(technique.id,character.id,dataVer, codeVer,
                                                                function(status, errcode, errmsg, data)
                                                                    if status == 200 and errcode == 0 then
                                                                        if data.dataVer then
                                                                            role:getServerActionSystem():setDataVersion(data.dataVer)
                                                                        end
                                                                        refreshFistAfterGM(role, "设置成功")
                                                                    else
                                                                        PopText(errmsg)
                                                                    end
                                                                    return status == 200
                                                                end,
                                                            IS_SHOW_WAITING)
                                                        end)
                                                    end
                                                end
                                            else
                                                PopText(msg)
                                            end
                                        end
                                    )
                                end
                            )
                        end
                    end
                end
            )
        end

        
    end)

    self:addButton(
        "一键升满拳脚系统（技巧全满）",
        function()
            local role = User:getRole()
            local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
                if User:getRole() ~= role then return true end
                if status == 200 and errcode == 0 then
                    refreshFistAfterGM(role, "拳脚系统已全满（技巧 "
                        .. tostring(data and data.techniques or "?") .. " 条）")
                else
                    PopText(errmsg or "一键升满拳脚失败")
                end
                return status == 200
            end)
            HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_fist_all", {}, nil,
                callback, IS_SHOW_WAITING)
        end
    )
    self:addButton(
        "快速完成拳脚系统前置任务",
        function()
            User:getRole():getFistFootSystem():createFistInfo(
                function(isOk, msg)
                    if isOk then
                        User:getRole():getFistFootSystem():unlockSystem()
                        PopText("开启成功")
                    else
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addButton(
        "添加拳脚系统开启标记",
        function()
            -- ★ 2026-10-27：服务端 get_fist_info 的门禁是 fist_main_state.unlocked，
            --   只写客户端 inheritFlag 不会打开它（表现为“标记加了但面板还是打不开”）。
            User:getRole():getFistFootSystem():createFistInfo(
                function(isOk, msg)
                    if isOk then
                        User:getRole():getFistFootSystem():unlockSystem()
                        PopText("开启成功")
                    else
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addButton(
        "清除拳脚系统开启标记",
        function()
            local FistFootConst = require("app.models.FistFootSystem.FistFootConst")
            local unlockFlag = FistFootConst:getConf("unlockFlag")
            User:getRole():setInheritFlag(unlockFlag, nil)
            PopText("清除成功")
        end
    )
    self:addEditor(
        "添加修行任务解锁标记,可多个",
        "标记id#标记id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end
            local flags = string.split(text, "#")
            User:getRole():getFistFootSystem():updataFistFlag(
                flags,
                {},
                function(isOk, msg)
                    if isOk then
                        PopText("添加成功")
                    else
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addEditor(
        "删除修行任务解锁标记,可多个",
        "标记id#标记id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local flags = string.split(text, "#")
            User:getRole():getFistFootSystem():updataFistFlag(
                {},
                flags,
                function(isOk, msg)
                    if isOk then
                        PopText("删除成功")
                    else
                        PopText(msg)
                    end
                end
            )
        end
    )

    self:addEditor(
        "锻体经验调整",
        "调整分支类型#调整后的经验值",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end
            local itemList = string.split(text, "#")
            local bType = itemList[1]
            local exp = tonumber(itemList[2])
            if bType == nil or exp == nil or exp < 0 then
                PopText("请输入正确参数" .. text)
                return
            end
            local role = User:getRole()

            local dataVer = role:getServerActionSystem():getDataVersion()

            HttpManagerEx:testSetFistBranchExp(
                bType,
                exp,
                dataVer,
                role:getFistFootSystem():getCodeVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data.dataVer then
                            role:getServerActionSystem():setDataVersion(data.dataVer)
                        end

                        refreshFistAfterGM(role, "设置成功")
                    else
                        PopText(errmsg)
                    end
                    return status == 200
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addEditor(
        "潜思经验调整",
        "调整后的经验值",
        function(editBox, text)
            if text == nil or tonumber(text) == nil or tonumber(text) < 0 then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            local dataVer = role:getServerActionSystem():getDataVersion()

            local codeVersion = role:getFistFootSystem():getCodeVersion()

            HttpManagerEx:testSetFistReflectExp(
                tonumber(text),
                dataVer,
                codeVersion,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data.dataVer then
                            role:getServerActionSystem():setDataVersion(data.dataVer)
                        end

                        refreshFistAfterGM(role, "设置成功")
                    else
                        PopText(errmsg)
                    end
                    return status == 200
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addEditor(
        "设置技巧等级",
        "技巧Id#等级",
        function(editBox, text)
            local list = string.split(text, "#")
            local techniqueId = tostring(list[1])
            local level = tonumber(list[2])
            if techniqueId == nil or level == nil or level < 1 or level > 10 then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            local dataVer = role:getServerActionSystem():getDataVersion()

            HttpManagerEx:testSetFistTechniqueLevel(
                techniqueId,
                level,
                dataVer,
                role:getFistFootSystem():getCodeVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data.dataVer then
                            role:getServerActionSystem():setDataVersion(data.dataVer)
                        end

                        refreshFistAfterGM(role, "设置成功")
                    else
                        PopText(errmsg)
                    end
                    return status == 200
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addEditor(
        "增加固身元气点数",
        "增加值",
        function(editBox, text)
            local addCount = tonumber(text)
            if addCount == nil or addCount == "" or addCount <= 0 then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            role:getXinShenSystem():addItemCount(
                "accpoint",
                addCount,
                function(ok, recoverData)
                    if ok then
                        role:getFistFootSystem():setAccpoint(recoverData.count)
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )

    self:addEditor(
        "增加特性见解点数",
        "增加值",
        function(editBox, text)
            local addCount = tonumber(text)
            if addCount == nil or addCount == "" or addCount <= 0 then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            role:getXinShenSystem():addItemCount(
                "characterPoint",
                addCount,
                function(ok, recoverData)
                    if ok then
                        role:getFistFootSystem():setCharacterPoint(recoverData.count)
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )

    self:addEditor(
        "增加技巧感悟点数",
        "增加值",
        function(editBox, text)
            local addCount = tonumber(text)
            if addCount == nil or addCount == "" or addCount <= 0 then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            local dataVer = role:getServerActionSystem():getDataVersion()

            HttpManagerEx:testAddFeelPoint(
                addCount,
                dataVer,
                role:getFistFootSystem():getCodeVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data.dataVer then
                            role:getServerActionSystem():setDataVersion(data.dataVer)
                        end

                        refreshFistAfterGM(role, "增加成功")
                    else
                        PopText(errmsg)
                    end
                    return status == 200
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "增加技巧心得页",
        function()
            local role = User:getRole()

            local dataVer = role:getServerActionSystem():getDataVersion()

            HttpManagerEx:testAddTalentPage(
                dataVer,
                role:getFistFootSystem():getCodeVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data.dataVer then
                            role:getServerActionSystem():setDataVersion(data.dataVer)
                        end

                        refreshFistAfterGM(role, "添加成功")
                    else
                        PopText(errmsg)
                    end
                    return status == 200
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "拳脚系统PVP系列化测试",
        function()
            local role = User:getRole()

            local fistFootSystem = role:getFistFootSystem()

            local data = fistFootSystem:serializationForPVP()

            local newRole = Role:create()

            local newFistFootSystem = require("app.models.FistFootSystem.FistFootSystem"):create(newRole)

            newFistFootSystem:initFromPVPData(data)
        end
    )
end

function TestFuncLayer:newLianGong()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addEditor(
        "恢复指定心神值",
        "心神值",
        function(editBox, text)
            if text == nil or text == "" or tonumber(text) == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()
            role:getXinShenSystem():recoverXinShenValue(
                tonumber(text),
                function(ok, recoverData)
                    if ok then
                        PopText("恢复心神" .. text)
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )

    self:addButton(
        "回满心神值",
        function()
            local role = User:getRole()
            role:getXinShenSystem():recoverXinShenValue(
                999999,
                function(ok, recoverData)
                    if ok then
                        PopText("恢复心神回满")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )

    self:addEditor(
        "添加笃志值",
        "添加数量",
        function(editBox, text)
            local count = tonumber(text)
            if count == nil or count < 0 then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            local dataVer = role:getServerActionSystem():getDataVersion()

            HttpManagerEx:testAddLianGongTiLi(
                count,
                dataVer,
                role:getFistFootSystem():getCodeVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            if data.dataVer then
                                role:getServerActionSystem():setDataVersion(data.dataVer)
                            end

                            PopText("添加笃志值成功")
                        else
                            PopText(errmsg)
                        end
                    end
                    return true
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "添加回复心神道具清心散+1",
        function()
            local role = User:getRole()
            role:getXinShenSystem():addItemCount(
                "minditem1",
                1,
                function(ok, recoverData)
                    if ok then
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addButton(
        "添加回复心神道具谧心丸+1",
        function()
            local role = User:getRole()
            role:getXinShenSystem():addItemCount(
                "minditem2",
                1,
                function(ok, recoverData)
                    if ok then
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addButton(
        "添加回复心神道具凝心露+1",
        function()
            local role = User:getRole()
            role:getXinShenSystem():addItemCount(
                "minditem3",
                1,
                function(ok, recoverData)
                    if ok then
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addButton(
        "添加回复心神道具聚心丹+1",
        function()
            local role = User:getRole()
            role:getXinShenSystem():addItemCount(
                "minditem4",
                1,
                function(ok, recoverData)
                    if ok then
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )
    self:addEditor(
        "恢复指定道具",
        "道具id#数量",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end
            local itemList = string.split(text, "#")
            local id = itemList[1]
            local num = tonumber(itemList[2])
            if id == nil or num == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()
            role:getXinShenSystem():addItemCount(
                id,
                num,
                function(ok, recoverData)
                    if ok then
                        PopText("添加成功")
                    else
                        local msg = recoverData
                        PopText(msg)
                    end
                end
            )
        end
    )
end


local SKILL_NAME_DB = {
    ["AcalanathaRule"]="明王圣法",
    ["AscendCosmos"]="自踏乾坤",
    ["AzoicHook"]="无生钩",
    ["BearEightHardships"]="八苦八渡",
    ["BigDipperSowrdVII"]="北斗七式",
    ["BodhiBirding"]="菩下观鹤集",
    ["BreakSandAndArmy"]="催沙破军掌",
    ["BurnDownlswd"]="烬灭剑法",
    ["ClearRippleGripWood"]="清涟揽木手",
    ["ColdToadQigong"]="寒蟾三劲功",
    ["CtrlColdAbyss"]="寒渊练神功",
    ["CurseRitualDance"]="敬仙傩舞",
    ["DaybreakerPunch"]="贯日拳法",
    ["DefyingDeath"]="何惧死",
    ["DesperateTreadstar"]="踏星逐命",
    ["DouKuiIV"]="斗魁四式",
    ["DrunkDragonSubdue"]="笑醉御龙拳",
    ["DrunkFlipSky"]="大醉掀天掌",
    ["EarthlyRealmEightTunes"]="红尘八音",
    ["EnterFormationSong"]="入阵曲",
    ["FacingDeathSolo"]="独入黄泉",
    ["FearlessBattle"]="无惧战",
    ["FlappyCrane"]="鹤翔天",
    ["FormulaBigDipper"]="天罡北斗诀",
    ["GoldenAscensionStep"]="执金通天步",
    ["GrapHeartTenThunder"]="掌心十雷",
    ["HarmonyNatureSteps"]="顺天踏吉步法",
    ["HeavenReversalFinger"]="倒转天罡指法",
    ["HeavenlyAscendingToad"]="玉蟾攀云",
    ["ImmortalPace"]="谪仙步",
    ["ImperishableForm"]="不坏身",
    ["JudgeFatePen"]="掌命判官笔",
    ["JupiterProphecy"]="岁星谶录",
    ["MoonWaxesWwanes"]="月嬗心法",
    ["MountainStep"]="游山步法",
    ["MysticSunFist"]="玄阳拳",
    ["NirvanaPurify"]="涅槃净心经",
    ["NourishPoisonInsect"]="毓仙蛊经",
    ["OccultCraneFeather"]="鹤羽玄机剑",
    ["OldTreeBreakWave"]="苍木破浪腿",
    ["PeachBlossomSong"]="玄都吟",
    ["PeachBlossomSound"]="芳菲瑶",
    ["PeakCalmScroll"]="观岳镇心卷",
    ["PhaselessSwordMight"]="无相剑意",
    ["PolarTransHeartSutra"]="两仪易元心经",
    ["QuakeMartialEssence"]="震道内法",
    ["RainbowChasingSun"]="长虹逐日",
    ["RidingThunderSkySoarer"]="御雷飞霄",
    ["RoamingDesert"]="漠中逍遥步",
    ["ScatteredStarRain"]="星离雨散镖",
    ["ShadowyStrike"]="太阴指",
    ["ShakeDesertTiger"]="震漠虎斧",
    ["ShatteringJadeKnife"]="碎玉刀法",
    ["SixPhaseConfusion"]="六相乱神",
    ["SpringAutumnSwordplay"]="春秋剑法",
    ["StealDivineLongevity"]="盗天寿录",
    ["StepFogShadowless"]="踏雾无影",
    ["SupremeNarayanMethod"]="无上那洛密法",
    ["SyncreticGoldRing"]="六合吞金环",
    ["TiangangZhuaIII"]="天罡三式",
    ["TigerEndImpass"]="虎破天罗枪",
    ["TigerGuardVariable"]="虎守无常法",
    ["TitanSword"]="巨阙剑意",
    ["TransformDragon"]="身化游龙",
    ["TreasureChronicle"]="貔貅积宝录",
    ["TriUnityRighteousPalm"]="三才正意掌法",
    ["TrigramGridStep"]="九宫八卦步",
    ["UncertainDeadAlive"]="生死无定诀",
    ["VengeanceFinger"]="睚眦剑指",
    ["ViewOfHeart"]="观心道",
    ["WindController"]="驭风手",
    ["YinYangEsoterica"]="阴阳内玄经",
    ["aluohanshengong"]="阿罗汉神功",
    ["anranxiaohunzhang"]="离殇销骨掌",
    ["antiinvasionSing"]="破虏吟",
    ["anyingfuxiang"]="暗影浮香",
    ["babinazhajifa"]="八臂哪吒戟法",
    ["baguadaofa"]="八卦刀法",
    ["bahuanggong"]="天玄独尊功",
    ["baihuacuoquan"]="繁花百杀拳",
    ["bailianjiaojingong"]="白莲教进攻",
    ["baimangbianfa"]="灵蟒鞭术",
    ["baishengdaofa"]="百胜刀法",
    ["baiyuanjianfa"]="白猿剑法",
    ["baiyuanjianfa1"]="白猿剑法",
    ["baiyuantongbeiquan"]="白猿通背拳",
    ["baiyunxinfa"]="白云心法",
    ["bajidaqiangshu"]="八极大枪术",
    ["bajiquan"]="八极拳",
    ["banchengjue"]="半城诀",
    ["baniaochaofengqiang"]="百鸟朝凤枪",
    ["bawangqiangfa"]="霸王枪法",
    ["bazhenbaguazhang"]="云锁盘龙掌",
    ["beimingshengong"]="心斋御虚功",
    ["benleishou"]="御雷掌",
    ["biboshengong"]="碧涛神功",
    ["bigDipperZenStick"]="天罡禅武棍",
    ["biluozhang"]="碧罗掌",
    ["bingfazhance"]="兵法战策",
    ["bingpohandao"]="冰魄寒刀",
    ["bingweimoquan"]="病维摩拳",
    ["bingxuexinfa"]="冰雪心法",
    ["bitaoxinfa"]="碧涛心法",
    ["bixuexinfa"]="碧血心法",
    ["biyesuifengwu"]="碧叶随风舞",
    ["biyunxinfa"]="碧云心法",
    ["bloodbaneFrenzy"]="血煞狂刀",
    ["bloodilySword"]="戾血剑法",
    ["boluomishou"]="波罗蜜手",
    ["borezhang"]="六般若掌",
    ["brightLunaDuskyCandle"]="月映阑珊",
    ["brightLunaSword"]="月华剑法",
    ["budongmingwangjian"]="不动明王剑",
    ["caiweijianfa"]="采薇剑法",
    ["calmTideStepWaves"]="熄潮踏浪",
    ["cangfengdaofa"]="藏锋刀法",
    ["canghubu"]="藏狐步",
    ["canglangbianfa"]="沧浪鞭法",
    ["canglongzhuri"]="苍龙逐日",
    ["cangxueguyingshi"]="苍雪孤鹰势",
    ["canhezhi"]="磁南指",
    ["chan"]="缠",
    ["chanchubufa"]="三蟾步玉门",
    ["changshengjue"]="长生诀",
    ["changshengjueyang"]="长生诀(阳)",
    ["changshengjueyin"]="长生诀(阴)",
    ["chanhunsuo"]="缠魂索",
    ["chansiqinnashou"]="千缠百绕掌",
    ["chanzongxinfa"]="禅宗心法",
    ["chijiayangshagong"]="赤伽阳煞功",
    ["chilianlingbo"]="赤练凌波",
    ["chilianshenzhang"]="紫微夜霜掌",
    ["chixinqingchangjian"]="痴心无悔剑",
    ["chongguangnei"]="重光内功",
    ["chongguangqing"]="重光轻功",
    ["chousuizhang"]="腐骨掌",
    ["chronStartlString"]="惊弦录",
    ["chuanhuaraoshu"]="独步穿花",
    ["chuanyunshou"]="穿云手",
    ["chuanyuntui"]="穿云腿",
    ["chunfengkuaiyidaofa"]="春风快意刀法",
    ["chunfengkuaiyidaofa1"]="春风快意刀法",
    ["chunyanggong"]="纯阳功",
    ["cibeidao"]="慈悲刀",
    ["closeShaveMagic"]="天幸承仙术",
    ["cuixinzhang"]="化心绵骨掌",
    ["dachengboregong"]="大般若心法",
    ["dagoubangfa"]="八诀棍",
    ["dajingangquan"]="迦叶大化拳",
    ["dajingangshenzhang"]="阿罗金刚掌",
    ["daluoyanshou"]="大落雁手",
    ["damojian"]="达摩剑法",
    ["damoshenchanzhangfa"]="达摩神禅杖法",
    ["dankuixuangong"]="丹匮玄功",
    ["daojianguizhen"]="刀剑归真",
    ["daoxuexinfa"]="道学心法",
    ["dasongyangzhang"]="嵩山极阳掌",
    ["dazangzhangxueyinshou"]="大藏掌血印手",
    ["dealIron1"]="铁信商决强体无篇",
    ["dealIron11"]="铁信商决强体无篇真章",
    ["dealIron12"]="铁信商决强体阳篇真章",
    ["dealIron13"]="铁信商决强体阴篇真章",
    ["dealIron14"]="铁信商决强体混篇真章",
    ["dealIron15"]="铁信商决强体外篇真章",
    ["dealIron2"]="铁信商决强体阳篇",
    ["dealIron3"]="铁信商决强体阴篇",
    ["dealIron4"]="铁信商决强体混篇",
    ["dealIron5"]="铁信商决强体外篇",
    ["deceiveHvnsFW"]="弥天玄步",
    ["dingzibu"]="丁字步",
    ["disartBlazClaw"]="拆离折火爪",
    ["dislodgeDistracting"]="清净心经",
    ["douzhuanxingyi"]="移星瞒天",
    ["douzhuanxingyizhang"]="移星瞒天掌",
    ["dualGrooveIronGar1"]="双林铁布功锻骨无篇",
    ["dualGrooveIronGar11"]="双林铁布功锻骨无篇真章",
    ["dualGrooveIronGar12"]="双林铁布功锻骨阳篇真章",
    ["dualGrooveIronGar13"]="双林铁布功锻骨阴篇真章",
    ["dualGrooveIronGar14"]="双林铁布功锻骨混篇真章",
    ["dualGrooveIronGar15"]="双林铁布功锻骨外篇真章",
    ["dualGrooveIronGar2"]="双林铁布功锻骨阳篇",
    ["dualGrooveIronGar3"]="双林铁布功锻骨阴篇",
    ["dualGrooveIronGar4"]="双林铁布功锻骨混篇",
    ["dualGrooveIronGar5"]="双林铁布功锻骨外篇",
    ["duanjiajian"]="段家剑",
    ["duanjinsuigu"]="断筋碎骨",
    ["duanshiyiyangzhi"]="段氏纯阳指",
    ["duantijing"]="锻体经",
    ["duanyunfu"]="断云斧",
    ["duanzaozhishu"]="锻造之术",
    ["duanzhilixianqin"]="断指离弦琴",
    ["dugujiujian"]="凌绝九剑",
    ["duhuojian"]="独活剑",
    ["dulongshenzhuagong"]="毒龙神爪功",
    ["duohunmice"]="夺魂秘册",
    ["duoluoyezhi"]="妙法莲华指",
    ["duominglianhuanjian"]="三衡封喉剑",
    ["dushazhang"]="噬魂掌",
    ["dushushizi"]="读书识字",
    ["duzhuojianfa"]="独酌剑法",
    ["duzhuojianfa1"]="独酌剑法",
    ["eightGatLtaStaff"]="八门八煞棍",
    ["emeijiuyanggong"]="五蕴明灭功",
    ["emptyCharacteristics"]="空相幻身",
    ["esoterPrimordReturn"]="玄冥归藏决",
    ["essenceDevoured"]="万毒蚀魄",
    ["fangshenshu"]="防身术",
    ["fanliangyidaofa"]="反天常刀法",
    ["feifengbian"]="凤舞鞭",
    ["feixianjianfa"]="飞仙剑法",
    ["feixingshu"]="飞星术",
    ["feixueyingmeizhang"]="飞雪映梅掌",
    ["feiyanhuixiang"]="飞雁回翔",
    ["feiyingshisanshi"]="飞影十三逝",
    ["fengbaojinxingqu"]="风暴进行曲",
    ["fengjuancanyungong"]="风卷残云功",
    ["fengmozhangfa"]="狂人豪醉杖",
    ["fengshanjianfa"]="封山剑法",
    ["fengshenjue"]="风神诀",
    ["fengyunshou"]="风云手",
    ["flowCloudsInkSils"]="流云墨影",
    ["flyingLeaf"]="飞叶",
    ["forbearancePairSword"]="隐龙出渊剑法",
    ["frenzBoneWhip"]="狂骨鞭法",
    ["fuguanglueying"]="浮光掠影",
    ["fuhuquan"]="伏虎拳",
    ["fuhuzhang"]="镇象掌",
    ["fumoguangmingquan"]="降魔天明掌",
    ["fumojian"]="伏摩剑",
    ["fuyueliuyunzhi"]="浮月流云指",
    ["gaogejianfa"]="高歌剑法",
    ["geludaofa"]="问鼎刀法",
    ["getWetLotusSprout"]="落水生莲",
    ["ghstStlHvnStep"]="窃天鬼步",
    ["gouyao"]="狗咬",
    ["grabwindtoadhand"]="蟾影捕风手",
    ["greenWindHuan"]="青岚环诀",
    ["guanxingshu"]="观星术",
    ["guisha"]="鬼拳",
    ["guisuomishu1"]="鬼索秘术",
    ["guiyoushenfa"]="鬼幽身法",
    ["guiyuantunafa"]="归元吐纳法",
    ["hamagong"]="寒眠功",
    ["hanbingguizhua"]="寒冰鬼抓",
    ["hanbingmianzhang"]="太阴寒绵掌",
    ["hanshanzhangfa"]="寒山掌法",
    ["hantianshenshou"]="寒天神手",
    ["hanxingbada"]="寒星八打",
    ["hanxuebianfa"]="寒雪鞭法",
    ["haotianzhang"]="玉京掌",
    ["heishasishijiuzhua"]="黑煞四十九爪",
    ["heishazhang"]="黑风手",
    ["hengshan_sword"]="石破苍穹剑",
    ["hengshanjianfa"]="飞絮刀法",
    ["heqidao"]="合气道",
    ["hidInAbyss"]="遁入溟渊",
    ["hidingSkyStride"]="天藏步",
    ["honghuashengong"]="红花神功",
    ["houquan"]="猴拳",
    ["huagongdafa"]="七星化功法",
    ["huagumianzhang"]="蚀骨掌法",
    ["hualingliushuizhang"]="花零流水掌",
    ["huashanjianfa"]="西岳剑法",
    ["huashanneigong"]="华山内功",
    ["huaxinggong"]="化星功",
    ["huaxuyin"]="华胥引",
    ["huifengfuliujian"]="破月花影剑",
    ["huifengluoyanjian"]="猿啸悲秋剑",
    ["huiyanxinfa"]="回雁心法",
    ["hujiadaofa"]="穿空刀法",
    ["hujiadaofa1"]="白衣卿相刀",
    ["hujiaquanfa"]="胡家拳法",
    ["hundLegPiercSoulHook"]="百足刺魂钩",
    ["huntianqigong"]="浑元气功",
    ["hunyuangong"]="混元神功",
    ["hunyuanyiqigong"]="混元一气功",
    ["hunyuanzhang"]="泰初掌",
    ["huoyandao"]="赤燃掌",
    ["immolCallMystic"]="丰沮道藏",
    ["inchGleamStrid"]="寸芒行",
    ["innatePointSwitch"]="易天诀",
    ["invisibleShadow"]="化影无形",
    ["itavanaBreakBarrier"]="寒林尊破障",
    ["jianghudushu"]="江湖毒术",
    ["jiangshibufa"]="僵尸步法",
    ["jiangwangguibu"]="将亡诡步",
    ["jiangwangguibu2"]="将亡诡步",
    ["jiangxingpoegou"]="将行破恶钩",
    ["jiaohuajuehuo"]="叫花绝活",
    ["jiayishengong"]="焕衣神功",
    ["jiazixuanjixinfa"]="甲子玄机心法",
    ["jibenanqi"]="基本暗器",
    ["jibenbianfa"]="基本鞭法",
    ["jibendaofa"]="基本刀法",
    ["jibenduji"]="基本毒技",
    ["jibengunfa"]="基本棍法",
    ["jibenjianfa"]="基本剑法",
    ["jibenneigong"]="基本内功",
    ["jibenqinfa"]="基本乐器",
    ["jibenqinggong"]="基本轻功",
    ["jibenquanjiao"]="基本拳脚",
    ["jibenshuangchi"]="基本双持",
    ["jibenzhaojia"]="基本招架",
    ["jiguananqi"]="机关暗器",
    ["jimiezhua"]="寂灭爪",
    ["jinchuibashi"]="金锤八式",
    ["jincuodaofa"]="金错刀法",
    ["jindingmianzhang"]="金顶宗莲掌",
    ["jinfenglu"]="金风录",
    ["jingangxiangmochu"]="金刚降魔杵",
    ["jingangyujiamuquan"]="金刚瑜迦母拳",
    ["jingbogunfa"]="惊波棍法",
    ["jinghaishengong"]="靖海神功",
    ["jinghongzhaoying"]="惊鸿照影",
    ["jinguangdaofa"]="金光刀法",
    ["jingxinjing"]="镜心经",
    ["jingyixinfa"]="无垢心法",
    ["jinhuoruyihuan"]="金火如意环",
    ["jinyangong"]="拂松步",
    ["jinyuquan"]="沧石拳",
    ["jiugongliuhezhang"]="九宫五行掌",
    ["jiulongbianfa"]="九龙鞭法",
    ["jiutianxianglongtui"]="九天翔龙腿",
    ["jiuyangshengong"]="极阳真功",
    ["jiuyinbaguzhua"]="阴杀噬骨爪",
    ["jiuyinbaituopian"]="阴符鸩羽篇",
    ["jiuyinzhenjing"]="阴符经",
    ["jubaoquan"]="聚宝拳",
    ["jueqingbianfa"]="绝情鞭法",
    ["kaitianfufa"]="开天斧法",
    ["knightCodeConduct"]="贞龙隐渊心经",
    ["kongmingquan"]="孤鸿横江拳",
    ["kuaihuojianfa"]="快意剑法",
    ["kuaihuoshisanzhang"]="千山潇洒掌",
    ["kuangfengkuaijian"]="乘云剑法",
    ["kuihuadafa"]="向日神功",
    ["kuihuafeiying"]="倾日鸿影",
    ["kuihuaxinfa"]="向日心法",
    ["kunlunzhang"]="昆仑掌",
    ["kurongchangong"]="生灭功",
    ["kusangbangfa"]="啼血棒法",
    ["kwTransform"]="溯源诀",
    ["langrenmindskill"]="逍遥心法",
    ["lanhuafuxueshou"]="烟柳拂岸手",
    ["lanshashou"]="血虹手",
    ["lanyeshenzhang"]="揽夜神掌",
    ["lanyeshenzhang2"]="揽夜神掌",
    ["lengyueshengong"]="冷月神功",
    ["liandanshu"]="炼丹术",
    ["liangshixinfa"]="梁氏心法",
    ["liangyijianfa"]="天常剑法",
    ["liehuobianfa"]="烈火鞭法",
    ["liehuojian"]="烈火剑",
    ["lieyandao"]="烈焰刀",
    ["lihejiuchai"]="离合九拆",
    ["lingboweibu"]="虚步太清",
    ["linghexinfa1"]="灵鹤心法",
    ["lingshequan"]="竞蛇游拳",
    ["lingshezhangfa"]="月明蛇影杖",
    ["lingxiaoxinfa"]="凌霄心法",
    ["lingxiyizhi"]="灵羽一指",
    ["lingxubu"]="凌虚步",
    ["lingyuanmishu"]="灵猿秘术",
    ["lingyuanxinfa"]="灵元心法",
    ["linjishierzhuang"]="临济十二庄",
    ["liuhezhang"]="定坤掌",
    ["liumaishenjian"]="气脉奇剑",
    ["liumangshenquan"]="流氓神拳",
    ["liushiyunxingshenfa"]="流石陨星身法",
    ["liuxingganyuebiao"]="流星赶月镖",
    ["liuxingguaifa"]="流星拐法",
    ["liuyinzhuihunjian"]="六阴追魂剑",
    ["liuyuejianwu"]="流月剑舞",
    ["longwujiutianshou"]="龙舞九天手",
    ["longxiangboregong"]="阎浮提神通",
    ["longxingboji"]="龙形搏击",
    ["longyinjue"]="龙吟诀",
    ["longzhuagong"]="龙爪功",
    ["luanpifengjianfa"]="骤雨潇潇剑",
    ["luanqisha"]="乱气杀",
    ["luanyuzhangfa"]="乱玉掌法",
    ["luaoyuanmingliuquanshu"]="陆奥圆明流拳术",
    ["lubanshu"]="鲁班术",
    ["lunhuijianfa"]="轮回剑法",
    ["lunhuijianfa2"]="轮回剑法",
    ["lunhuixinfa"]="轮回心法",
    ["luohanquan"]="十八罗汉拳",
    ["luohuashisanjian"]="落花十三剑",
    ["luorishenquan"]="落日神拳",
    ["luoyingshenjian"]="秋杀剑法",
    ["luoyingshenjianzhang"]="秋杀百花掌",
    ["luoyuejianfa"]="落月剑法",
    ["luoyuejianfa1"]="落月剑法",
    ["luoyuejiaxun"]="明心诀",
    ["luoyuezhuanggui"]="落月庄规",
    ["mailudaofa"]="买路刀法",
    ["mangfutiequan"]="莽夫铁拳",
    ["manjianghongjianfa"]="满江红剑法",
    ["mantianhuayu"]="漫天花雨",
    ["mantianxing"]="满天星",
    ["meihuashengong"]="傲梅诀",
    ["meinvquan"]="美女拳",
    ["meirongshu"]="美容术",
    ["mengbishenghuajing"]="梦笔生花经",
    ["mengtianzhang"]="梦天掌",
    ["meridianConvert"]="洞元录",
    ["miaojiajianfa"]="青天揽月剑",
    ["miaosuanzhishu"]="庙算之术",
    ["mingjiaojiaoyi"]="明教教义",
    ["mingjunjingong"]="明军进攻",
    ["mingyugong"]="天机诀",
    ["mizhijianfa"]="迷之剑法",
    ["mizhizhangfa"]="迷之杖法",
    ["mizongdashouyin"]="密宗大手印",
    ["mizongxinfa"]="禅学心法",
    ["mohezhi"]="大释迦指",
    ["mojiajiguanshu"]="墨家机关术",
    ["mortalAnnals"]="浮世录",
    ["murongdaofa"]="大燕扶摇刀法",
    ["murongjianfa"]="大燕天出剑法",
    ["musicTemperament"]="玄音心法",
    ["nianhuazhi"]="拈花指",
    ["niaozhuo"]="鸟抓",
    ["niyangong"]="逆焰功",
    ["paiyuntuishou"]="排云推手",
    ["panshishengong"]="磐石神功",
    ["panyangzhang"]="攀阳掌",
    ["peijiangjunshizhangfa"]="裴将军诗杖法",
    ["peripateticismgun"]="逍遥棍法",
    ["pianxianbufa"]="翩仙步法",
    ["piaomiaoshenfa"]="飘渺身法",
    ["piaoyibufa"]="飘逸步法",
    ["pilibiao"]="霹雳镖",
    ["pingweifenjinquan"]="平威分筋拳",
    ["pishipoyuquan"]="开碑碎玉拳",
    ["pixiejianfa"]="却邪剑法",
    ["pocaishou"]="破财手",
    ["pomopimajianfa"]="墨云拖雨剑",
    ["poyunshou"]="破云手",
    ["primBindAsceDrag"]="太初缚龙诀",
    ["puduzhang"]="普渡杖",
    ["purifyHellAxe"]="罗刹诛罪斧",
    ["purifyMind"]="焚净经",
    ["putixinfa"]="菩提心法",
    ["qianhunlie"]="千魂裂",
    ["qianjinjue"]="千金诀",
    ["qiankundanuoyi"]="阴阳挪移功",
    ["qianlongfeidun"]="潜龙飞遁",
    ["qianlonghubaoxinfa"]="潜龙护宝心法",
    ["qianzhuwandushou"]="嗜血毒蛛手",
    ["qibaotianlanwu"]="七宝天岚舞",
    ["qihuangzhishu"]="岐黄之术",
    ["qijingjianzhang"]="棋经剑掌",
    ["qimenwuxing"]="奇门五行",
    ["qimenwuzhuan"]="六甲秘行",
    ["qingchengcuixinzang"]="震心夺命掌",
    ["qingchengliuhedao"]="青城六合刀",
    ["qingdianzilei"]="青电紫雷",
    ["qingdianzilei1"]="青电紫雷",
    ["qingdishengong"]="青帝神功",
    ["qingfengbufa"]="清风步法",
    ["qingfushenfa"]="月影夜蝠步",
    ["qingmingxuangong"]="青冥玄功",
    ["qingpingzhi"]="清平指",
    ["qingshejianfa"]="青蛇剑法",
    ["qingyunshou"]="青云手",
    ["qinlonggong"]="御龙功",
    ["qinnashou"]="擒拿功",
    ["qinqishuhua"]="琴棋书画",
    ["qishadaofa"]="七杀刀法",
    ["qishajian"]="七煞剑",
    ["qishangquan"]="逆劲拳",
    ["qiugeqidao"]="秋歌七刀",
    ["qiulinshiye"]="秋林拾叶",
    ["qiuyannanhui"]="秋雁南回",
    ["qixianwuyinjian"]="七弦五音剑",
    ["qixingfentianshou"]="天星拆云手",
    ["qixinghuanwei"]="七星换位",
    ["qixingjianfa"]="天星剑法",
    ["qixingmizongbu"]="七星迷踪步",
    ["qixingxingyishou"]="七星星移手",
    ["qixingxuanlingjianfa"]="七行玄灵剑法",
    ["quanzhenjianfa"]="重阳剑法",
    ["qufengshu"]="驯蜂心术",
    ["ranmudaofa"]="无焰燃刀",
    ["raoliangqinyi"]="绕梁琴艺",
    ["raozhiroujianfa"]="秋风缠剑法",
    ["renshu"]="忍术",
    ["ribengujianshu"]="日本古剑术",
    ["ribenguwushu"]="日本古武术",
    ["riyuebianfa"]="日月鞭法",
    ["riyuelun"]="日月轮",
    ["riyuelun1"]="日月轮",
    ["rollingDragon"]="游龙回转",
    ["ruanhongzhusuo"]="连蛛软索",
    ["rulaiqianyeshou"]="天照菩提手",
    ["ruyidaofa"]="如意刀法",
    ["ruyingsuixingtui"]="随心如影腿",
    ["sacrePyricStep"]="圣焰步法",
    ["sanhuajudingzhang"]="三花聚顶",
    ["sanhuazhang"]="千石掌",
    ["sanshenfodao"]="三身佛刀",
    ["sanshoubapu"]="散手八扑",
    ["sanyinwugongzhua"]="聚阴蝎爪",
    ["satashenfa"]="飒沓身法",
    ["sevenRhymeFootwork"]="七韵踏音行",
    ["shalangjue"]="杀浪决",
    ["shaolinshenfa"]="少林身法",
    ["shaolintantui"]="少林弹腿",
    ["shaolinwuyingjian"]="少林无影剑",
    ["shaolinzuigun"]="少林醉棍",
    ["shayi"]="杀意",
    ["shayixinfa"]="杀意心法",
    ["shedaoqigong"]="蛇岛奇功",
    ["sheduqiqiao"]="蛇毒奇巧",
    ["shengcaizhidao"]="生财之道",
    ["shenghuolingfa"]="神教教义",
    ["shenghuoshengong"]="圣阳神功",
    ["shengongguifu"]="神工鬼斧",
    ["shengsibo"]="鹰蛇搏",
    ["shengsibu"]="生死簿",
    ["shenguhuoxinliu"]="神谷活心流",
    ["shenkongxing"]="身空行",
    ["shenlongbashi"]="神龙八式",
    ["shenlongdiwangquan"]="神龙帝王拳",
    ["shenlongtuifa"]="神龙腿法",
    ["shenlongxinfa"]="神龙心法",
    ["shenmenshisanjian"]="神门剑法",
    ["shenmidushu"]="神秘毒术",
    ["shentuoxueshanzhang"]="天峰冠绝掌",
    ["shenxingbaibian"]="神行天步",
    ["shenyuangong"]="神元功",
    ["shenzhaojing001"]="入神篇",
    ["shenzhaojing002"]="坐照篇",
    ["shenzhaojing003"]="灵照经",
    ["shexingdiaoshou"]="蛇狡手",
    ["sheyao"]="蛇咬",
    ["shibashoutiezhangyingou"]="十八手铁掌银钩",
    ["shierdishaqi"]="十二地煞旗",
    ["shilikuangdao"]="浪行醉刀",
    ["shizhenjue"]="十阵决",
    ["shockmountaintoadleg"]="地蟾镇山腿",
    ["shouxinjie"]="手心劫",
    ["shuishangpiao"]="飞掠步",
    ["shuiyunbianfa"]="水云鞭法",
    ["sifangzalu"]="四方杂录",
    ["sihaisanjianggong"]="四海三江功",
    ["siqijianfa"]="四奇剑法",
    ["sixiangbufa"]="四象步法",
    ["songfengjianfa"]="风饕剑法",
    ["songshanjianfa"]="朝日出岫剑",
    ["souguyingzhuagong"]="透骨飞鹰爪",
    ["soulBreakInFlash"]="三息断魂",
    ["soulSevFixSun"]="断魂定巽指",
    ["soulStepStride"]="踏魂虚渡步",
    ["spiritBindCircles"]="三魂归阴环",
    ["stGammaSutra"]="楞严宗典",
    ["stygSoulGraspClaw"]="催魂冥爪",
    ["suohougong"]="锁喉功",
    ["suolian"]="锁链",
    ["suxinjianfa"]="玉心清虚剑",
    ["swalVanish"]="燕不留痕",
    ["taijijian"]="太极剑",
    ["taijiquan"]="太极拳",
    ["taijishengong"]="太极心经",
    ["taiquan2"]="泰拳",
    ["taishanjianfa"]="西风恶剑法",
    ["taixuangong"]="太玄经",
    ["taixuangong2"]="太玄经",
    ["taiyangshenzhua"]="太阳神抓",
    ["taizuchangquan"]="鉴心直拳",
    ["takongxubu"]="虚空踏步",
    ["tangmenmishu"]="唐门秘术",
    ["tanzhishentong"]="蓬莱神指",
    ["tashaxing"]="踏沙行",
    ["taxuewuhen"]="踏雪无痕",
    ["ti"]="踢",
    ["tiancantuifa"]="天残腿法",
    ["tianchangzhangfa"]="天偿掌法",
    ["tiangangquanfa"]="天罡拳法",
    ["tiangangzhixuefa"]="天罡指穴法",
    ["tianleipo"]="天雷破",
    ["tianlongchangong"]="天龙禅功",
    ["tianluobufa"]="四象天步",
    ["tianluodiwangshi"]="漫天飞星",
    ["tianmodafa"]="天魔大法",
    ["tianmodao"]="天魔刀",
    ["tianmojian"]="天魔剑",
    ["tianmoquanfa"]="天魔拳法",
    ["tianmozhang"]="天魔掌",
    ["tianmozhi"]="天魔指",
    ["tianmozhi1"]="天魔指",
    ["tiannanbufa"]="风巽步法",
    ["tiannvsanhuashou"]="天女散花手",
    ["tianshanliuyangzhang"]="天池雪阳掌",
    ["tianshanzhangfa"]="天山杖法",
    ["tianshanzhemeishou"]="天池落梅手",
    ["tianwangbuxinzhenfa"]="阎罗刺魂针法",
    ["tianxingzhengqigong1"]="天行正气功",
    ["tianyanxinjing"]="天衍心经",
    ["tianyidaofa"]="天意刀法",
    ["tianyuqijian"]="飞羽奇剑",
    ["tianzhufozhi"]="天竺无量指",
    ["tiebushan1"]="铁布衫",
    ["tiexueshijian"]="铁血誓剑",
    ["tiezhangbanggui"]="伏龙山规",
    ["tiezhangmifa"]="伏龙秘法",
    ["tiezhangzhangfa"]="铁陨沉砂掌",
    ["tingfengjing"]="听风经",
    ["tiyunzong"]="借岳步云",
    ["tongbiliuhezhang"]="青冥浩荡掌",
    ["tripleStringSound"]="三弦奏",
    ["tsxiaowuxianggong"]="五炼玄经",
    ["vastBlade"]="溟涨刀法",
    ["wangshenggong"]="往生功",
    ["wanxiangshoujian"]="万象手剑",
    ["wanzaikonglingzhangfa"]="万载空灵杖法",
    ["weijinxinfa"]="未尽心法",
    ["weijinxinfa2"]="未尽心法",
    ["weituochu"]="韦陀杵",
    ["weituogun"]="韦陀棍",
    ["weituozhang"]="华严掌",
    ["whistlingTemperament"]="妙韵心法",
    ["wuchangjiasuoshou"]="无常枷锁手",
    ["wuchangzhang"]="无常杖",
    ["wudangmianyanbu"]="五当绵延步",
    ["wudangmianzhang"]="绵掌功",
    ["wudinggou"]="无定钩",
    ["wudiweijian"]="无底微剑",
    ["wudugoufa"]="万灵钩法",
    ["wudujing"]="万灵经",
    ["wudushengong"]="万灵神功",
    ["wuduyanluobu"]="万灵烟萝步",
    ["wugongyao"]="蜈蚣咬",
    ["wuhenjin"]="无痕劲",
    ["wuhuduanmendao"]="五虎断门刀",
    ["wulangbaguagun"]="五郎八卦棍",
    ["wuliangjianfa"]="上妙无量剑法",
    ["wulongjiaozhutui"]="乌龙绞柱腿",
    ["wuluoqingyanzhang"]="月胧轻纱掌",
    ["wumuyishu"]="武穆遗书",
    ["wuqichaoyangjian"]="朝元剑法",
    ["wuqituifa"]="五契腿法",
    ["wuqituifa2"]="五契腿法",
    ["wushashenzhang"]="五煞神掌",
    ["wuxiangjiezhi"]="三昧法指",
    ["wuxianshu"]="五仙书",
    ["wuxingdong"]="五行遁",
    ["wuxingdunfa"]="五行遁法",
    ["wuxingquan"]="五行拳",
    ["wuxingzhi"]="无形指",
    ["wuxudaofa"]="戊戌刀法",
    ["wuyingfeidao"]="流星飞刀",
    ["wuyingtui"]="无影腿",
    ["wuyinmifa"]="五音秘法",
    ["wuyinrumengjue"]="五音入梦诀",
    ["wuyunqixianjian"]="五韵七弦剑",
    ["wuzhanmei"]="五展梅",
    ["wuzhengxinfa"]="无争心法",
    ["wuzuoshu"]="仵作术",
    ["xianglongshibazhang"]="八步神龙掌",
    ["xiangmashu"]="相马术",
    ["xiangmianshu"]="相面术",
    ["xiangmozhangfa"]="镇恶杖法",
    ["xianluoji"]="暹罗戟",
    ["xiantianqigong"]="先天气功",
    ["xianyindaofa"]="弦音刀法",
    ["xiaolifeidao"]="探花飞刀",
    ["xiaowuxianggong"]="五戒禅功",
    ["xiaoyaowuxiangjian"]="逍遥无相剑",
    ["xiaoyaoyou"]="逍遥游步",
    ["xiezici"]="蝎子刺",
    ["xikuangyijuan"]="西狂遗卷",
    ["xinbawangqiangfa"]="霸王枪法",
    ["xingxiududian"]="天狼毒典",
    ["xingyiquanfa"]="形意拳法",
    ["xingyunlu"]="星陨录",
    ["xinmingyugong"]="天机诀",
    ["xinshenghuolingfa"]="圣火诀",
    ["xiuluodao"]="修罗刀",
    ["xiuluojuemingdaofa"]="修罗绝命刀法",
    ["xixingdafa"]="归海神功",
    ["xiyudujing"]="西域毒经",
    ["xiyuesanshenjian"]="西岳三神剑",
    ["xiyutiezhengyin"]="雪域肃寒音",
    ["xuanfengsaoyetui"]="落花逐浪腿",
    ["xuanhualiuquanfa"]="喧哗流拳法",
    ["xuanmingshenzhang"]="夜冥霜掌",
    ["xuantianbingcanzhang"]="寒星毒蚕掌",
    ["xuantianwujigong"]="玄天无极功",
    ["xuantianwuqingzhi"]="玄天无情指",
    ["xuantiejianfa"]="陨铁剑法",
    ["xuanyuanfufa"]="轩辕斧法",
    ["xuanyuexinfa"]="玄月心法",
    ["xuedaodaofa"]="忽风血刃",
    ["xueshanjianfa"]="西岭千秋剑",
    ["xunleijianfa"]="奔雷闪剑",
    ["yangjiaqiangfa"]="杨家枪法",
    ["yangsheshu"]="养蛇术",
    ["yangxinjue"]="养心决",
    ["yanlingshenfa"]="燕灵身法",
    ["yanshuangfei"]="燕双飞",
    ["yanxingdaofa"]="乘云刀法",
    ["yanyunpiaomiaobufa"]="烟云缥缈步法",
    ["yao"]="咬",
    ["yechagunfa"]="小夜叉棍法",
    ["yidaoliu"]="一刀流",
    ["yidaoliujianshu"]="一刀流剑术",
    ["yijinjingshengong"]="易筋经心法",
    ["yilanshizhang"]="猗兰十章",
    ["yinfengzhua"]="哭魂夜爪",
    ["yingfengzhulangbu"]="迎风逐浪步",
    ["yingliubadaoshu"]="影流拔刀术",
    ["yingzhuagong"]="龙爪手",
    ["yinsuojinling"]="碧藤舞影",
    ["yinyangdaoluanrenfa"]="天地乱序刃法",
    ["yinyangguiyihuan"]="阴阳归一环",
    ["yiqigong"]="一气功",
    ["yirongshu"]="易容术",
    ["yitianjianfa"]="慈航渡世剑",
    ["yitianjianfa1"]="慈航渡世剑",
    ["yitiantulonggong"]="九霄斩龙功",
    ["yixingbufa"]="意形步法",
    ["yiyangzhi"]="纯阳指",
    ["yizhichan"]="指禅功",
    ["yongyemishu"]="大梦心术",
    ["youhunniyinggong1"]="幽魂匿影功",
    ["youlongshenfa"]="游龙身法",
    ["youmingguizhua"]="九幽鬼爪",
    ["youmingjiaoyi"]="幽冥教义",
    ["yuanyanglianhuantui"]="鸳鸯连环腿",
    ["yueguangjian"]="月光剑",
    ["yuejiaqiangfa"]="岳家枪法",
    ["yuenvjianfa"]="越女剑法",
    ["yueyingwubu"]="花摇影步",
    ["yunlongbianfa"]="云龙鞭法",
    ["yunlongjian"]="云龙剑",
    ["yunlongshenfa"]="云龙身法",
    ["yunlongshengong"]="云龙神功",
    ["yunlongshou"]="云龙手",
    ["yunlongxinfa"]="云龙心法",
    ["yunlongzhua"]="云龙爪",
    ["yunvjianfa"]="天女剑法",
    ["yunvshenfa"]="天女身法",
    ["yunvxinfa"]="天女心法",
    ["yuxianjue2"]="羽仙诀",
    ["yuxiaojianfa"]="绮音萧绝剑",
    ["zhaixinggong"]="摘星功",
    ["zhanxingshu"]="占星术",
    ["zhaohunshibajian"]="招魂十八剑",
    ["zhengaoxuanjing"]="振槁玄经",
    ["zhengqijue"]="正气诀",
    ["zhentianquan"]="震天拳",
    ["zhenyangwujigong"]="玄阳太初功",
    ["zhizhuyao"]="蜘蛛咬",
    ["zhongyueshenfeng"]="中岳神风",
    ["zhongzhizhishu"]="种植之术",
    ["zhougongjianfa"]="周公剑法",
    ["zhougongzhishu"]="周公之术",
    ["zhoutiangong"]="周天功",
    ["zhouyukuangfengfu"]="骤雨狂风斧",
    ["zhuihundduomingjian"]="剑雨封喉",
    ["zhuihunduomingbiao"]="追魂夺命镖",
    ["zhuiyingsuifengqiang"]="追影随风枪",
    ["zhuizongshu"]="追踪术",
    ["zhuo"]="啄",
    ["zhuoguqin"]="斫骨琴",
    ["zhutianhuashenbu"]="诸天化身步",
    ["zhuxianqinyin"]="朱弦琴音",
    ["zimuzhenfa"]="子母针法",
    ["zixiashengong"]="紫极神功",
    ["zouxueshisijing"]="走穴十四经",
    ["zuibaxiangunfa"]="醉八仙棍法",
    ["zuixianwangyuebu"]="醉仙望月步",
}

-- ★ 知识栏真实判据：skill.lua 中 wxclassify == "zhishi" 的 64 门
--   （易天诀 innatePointSwitch / 周公之术 / 读书识字 / 锻造之术 / 溯源诀 …）
--   这就是 UI「知识」那一栏，不用再靠 getMaxLv() 或手写黑名单去猜。
--   每行末尾标注对应武学中文名，方便直接核对该 id 是哪一门。

local KNOWLEDGE_SKILL_IDS = {
    ["bingfazhance"]=true, -- 兵法战策
    ["changshengjueyang"]=true, -- 长生诀(阳)
    ["changshengjueyin"]=true, -- 长生诀(阴)
    ["chanzongxinfa"]=true, -- 禅宗心法
    ["dachengboregong"]=true, -- 大般若心法
    ["dankuixuangong"]=true, -- 丹匮玄功
    ["daoxuexinfa"]=true, -- 道学心法
    ["dislodgeDistracting"]=true, -- 清净心经
    ["duanzaozhishu"]=true, -- 锻造之术
    ["dushushizi"]=true, -- 读书识字
    ["guanxingshu"]=true, -- 观星术
    ["innatePointSwitch"]=true, -- 易天诀
    ["jianghudushu"]=true, -- 江湖毒术
    ["jiaohuajuehuo"]=true, -- 叫花绝活
    ["jibenduji"]=true, -- 基本毒技
    ["jiguananqi"]=true, -- 机关暗器
    ["kuihuaxinfa"]=true, -- 向日心法
    ["kwTransform"]=true, -- 溯源诀
    ["langrenmindskill"]=true, -- 逍遥心法
    ["liandanshu"]=true, -- 炼丹术
    ["lubanshu"]=true, -- 鲁班术
    ["luoyuejiaxun"]=true, -- 明心诀
    ["luoyuezhuanggui"]=true, -- 落月庄规
    ["meirongshu"]=true, -- 美容术
    ["meridianConvert"]=true, -- 洞元录
    ["miaosuanzhishu"]=true, -- 庙算之术
    ["mingjiaojiaoyi"]=true, -- 明教教义
    ["mizongxinfa"]=true, -- 禅学心法
    ["mojiajiguanshu"]=true, -- 墨家机关术
    ["qihuangzhishu"]=true, -- 岐黄之术
    ["qimenwuxing"]=true, -- 奇门五行
    ["qinqishuhua"]=true, -- 琴棋书画
    ["qufengshu"]=true, -- 驯蜂心术
    ["shalangjue"]=true, -- 杀浪决
    ["shengcaizhidao"]=true, -- 生财之道
    ["shenghuolingfa"]=true, -- 神教教义
    ["shengsibu"]=true, -- 生死簿
    ["shenzhaojing003"]=true, -- 灵照经
    ["sifangzalu"]=true, -- 四方杂录
    ["stGammaSutra"]=true, -- 楞严宗典
    ["tangmenmishu"]=true, -- 唐门秘术
    ["tiezhangbanggui"]=true, -- 伏龙山规
    ["wudujing"]=true, -- 万灵经
    ["wumuyishu"]=true, -- 武穆遗书
    ["wuxianshu"]=true, -- 五仙书
    ["wuxingdunfa"]=true, -- 五行遁法
    ["wuzuoshu"]=true, -- 仵作术
    ["xiangmashu"]=true, -- 相马术
    ["xiangmianshu"]=true, -- 相面术
    ["xingxiududian"]=true, -- 天狼毒典
    ["xingyunlu"]=true, -- 星陨录
    ["xiyudujing"]=true, -- 西域毒经
    ["yangsheshu"]=true, -- 养蛇术
    ["yangxinjue"]=true, -- 养心决
    ["yirongshu"]=true, -- 易容术
    ["yongyemishu"]=true, -- 大梦心术
    ["youmingjiaoyi"]=true, -- 幽冥教义
    ["zhanxingshu"]=true, -- 占星术
    ["zhengaoxuanjing"]=true, -- 振槁玄经
    ["zhengqijue"]=true, -- 正气诀
    ["zhongzhizhishu"]=true, -- 种植之术
    ["zhougongzhishu"]=true, -- 周公之术
    ["zhuizongshu"]=true, -- 追踪术
    ["zouxueshisijing"]=true, -- 走穴十四经
}

--  上面这串代码是武学检索的检索代码


local function findSkillsByName(keyword)
    local exact, prefix, other = {}, {}, {}
    for id, nm in pairs(SKILL_NAME_DB) do
        if nm == keyword or id == keyword then
            exact[#exact + 1] = {id = id, name = nm}
        elseif nm:find(keyword, 1, true) == 1 or id:find(keyword, 1, true) == 1 then
            prefix[#prefix + 1] = {id = id, name = nm}
        elseif nm:find(keyword, 1, true) or id:find(keyword, 1, true) then
            other[#other + 1] = {id = id, name = nm}
        end
    end
    local function cmp(a, b)
        if a.name == b.name then return a.id < b.id end
        return a.name < b.name
    end
    table.sort(exact, cmp)
    table.sort(prefix, cmp)
    table.sort(other, cmp)
    local ret = {}
    for _, v in ipairs(exact) do ret[#ret + 1] = v end
    for _, v in ipairs(prefix) do ret[#ret + 1] = v end
    for _, v in ipairs(other) do ret[#ret + 1] = v end
    return ret
end

--  上面这串代码是武学检索的检索代码配置


-- ★ 物品中文名全量索引（10349 条）：Items 7981 + equipment 1525 + mask 297 + homeland 496 + appearance 50。
--   键=物品Id，值=去色后的中文名；随热更新表重建，不再使用外部 ItemDB 快照。
-- ★ 物品中文名全量索引（10785 条）：Items/equipment/mask/homeland/appearance + drItems/drequipment/fondDrItems/fondDrequipment + storeItem。
--   键=物品Id，值=去色后的中文名；按当前热更覆盖 base 表重建，随版本更新。
local ITEM_NAME_DB = {
    ["10yuegift001"]="千秋万寿礼",
    ["18183libao1"]="独家活动礼包",
    ["18183libao2"]="独家礼包",
    ["18183libao3"]="活动礼包",
    ["19hyjdj01"]="红豆饭",
    ["19hyjdj02"]="洒金纸",
    ["19hyjdj03"]="包袱",
    ["19lddj01"]="白菜馅饺子",
    ["19lddj02"]="羊肉馅饺子",
    ["19lddj03"]="韭菜馅饺子",
    ["19lddj04"]="三色混元饺",
    ["2018dongzhi001"]="鹿皮披风",
    ["2018dongzhi002"]="员外裤",
    ["2018dongzhi003"]="鹿皮帽",
    ["2018dongzhi004"]="杖南看雪靴",
    ["2018dongzhi005"]="夜行衣",
    ["2018jiaozi001"]="猪肉饺",
    ["2018jiaozi002"]="蔬菜饺",
    ["2018jiaozi003"]="鱼肉饺",
    ["2018jiaozi004"]="牛肉饺",
    ["2018jiaozi005"]="三阳羹",
    ["2018shuang11q1"]="菩萨蛮",
    ["2018shuang11q2"]="八声甘州",
    ["2018shuang11q3"]="点绛唇",
    ["2018shuang11q4"]="华胥引",
    ["2018shuang11q5"]="相见欢",
    ["2018shuang11q6"]="六丑",
    ["2018shuang11q7"]="花犯",
    ["2018shuang11q8"]="临江仙",
    ["2018shuang11q9"]="清平乐",
    ["2018yuebing1"]="莲蓉月饼",
    ["2018yuebing10"]="如烟的月饼",
    ["2018yuebing2"]="五仁月饼",
    ["2018yuebing3"]="冰皮月饼",
    ["2018yuebing4"]="豆沙月饼",
    ["2018yuebing5"]="莲蓉月饼",
    ["2018yuebing6"]="五仁月饼",
    ["2018yuebing7"]="冰皮月饼",
    ["2018yuebing8"]="豆沙月饼",
    ["2018yuebing9"]="如烟的月饼",
    ["2018zhongqiu001"]="陆千侯手札",
    ["2018zqeq001"]="貂裘",
    ["2018zqeq002"]="长绳",
    ["2018zqeq003"]="华山公卿剑",
    ["2018zqeq004"]="七星道袍",
    ["2018zqfood1"]="香烤鸭肉",
    ["2018zqfood2"]="软炸桂花糕",
    ["2018zqshiwu001"]="二十四桥明月夜",
    ["2018zqshiwu002"]="叫花鸡",
    ["2019buchang001"]="五谷七宝羹",
    ["2019buchang002"]="五谷七宝羹",
    ["2019buchang1"]="补偿心意礼",
    ["2019buchangbox1"]="江湖致歉礼",
    ["2019buchangbox2"]="江湖致歉礼",
    ["2019buchangbox3"]="江湖致歉礼",
    ["2019buchangbox4"]="江湖致歉礼",
    ["2019chunfengift1"]="江湖春分礼",
    ["2019chunfengift2"]="名士春分礼",
    ["2019duanqi1"]="金刚石",
    ["2019dztangdi1"]="清汤底",
    ["2019dztangdi2"]="麻辣汤底",
    ["2019dztangdi3"]="酸辣汤底",
    ["2019dztangdi4"]="香辣汤底",
    ["2019dzyangrou"]="羊肉",
    ["2019dzyangroutang1"]="羊肉清汤",
    ["2019dzyangroutang2"]="麻辣羊肉汤",
    ["2019dzyangroutang3"]="酸辣羊肉汤",
    ["2019dzyangroutang4"]="香辣羊肉汤",
    ["2019filmbox1"]="江湖观影礼",
    ["2019filmbox2"]="江湖追影礼",
    ["2019filmbox3"]="江湖风影礼",
    ["2019filmbox4"]="江湖心影礼",
    ["2019gq001"]="冠军侯",
    ["2019gqift1"]="国庆倾情礼",
    ["2019gqjzwp001"]="国字令牌",
    ["2019gqjzwp002"]="泰字令牌",
    ["2019gqjzwp003"]="民字令牌",
    ["2019gqjzwp004"]="安字令牌",
    ["2019gqjzwp005"]="华字令牌",
    ["2019huaweibox"]="论坛活动礼",
    ["2019hwgift001"]="五月温情礼",
    ["2019hyjeq01"]="月中天",
    ["2019hyjeq02"]="春晖袄",
    ["2019hyjeq03"]="归去来",
    ["2019hyjeq04"]="踏冰",
    ["2019jizi001"]="祥瑞",
    ["2019jizi002"]="封禅",
    ["2019jizi003"]="吉兆",
    ["2019jizi004"]="开疆",
    ["2019jizibox1"]="江湖通达礼盒",
    ["2019jizibox2"]="江湖精进礼盒",
    ["2019jizibox3"]="江湖扬名礼盒",
    ["2019jizibox4"]="江湖传家礼盒",
    ["2019luckybag1"]="迎春福袋",
    ["2019luntangift01"]="论坛迎新礼",
    ["2019luntangift02"]="萌新助力礼",
    ["2019luntangift03"]="大侠成长礼",
    ["2019luntangift04"]="武功大成礼",
    ["2019luntangift05"]="论坛福利礼",
    ["2019luntangift06"]="签到有礼",
    ["2019luntangift07"]="江湖侠义礼",
    ["2019luntangift08"]="萌新助益礼",
    ["2019luntangift09"]="大侠养成礼",
    ["2019luntangift10"]="百尺竿头礼",
    ["2019luntangift11"]="高谈阔论礼",
    ["2019luntangift12"]="日常伴手礼",
    ["2019luntangift13"]="车夫致谢礼",
    ["2019luntangift14"]="江湖怪谈礼",
    ["2019tehui4yue001"]="月特惠(幽冥教)",
    ["2019tehui4yue002"]="月特惠(官府)",
    ["2019tehui4yue003"]="月特惠(少林派)",
    ["2019tehui5yue001"]="月特惠(天狼教)",
    ["2019tehui5yue002"]="月特惠(唐门)",
    ["2019tehui5yue003"]="月特惠(天龙寺)",
    ["2019tehui6yue001"]="月特惠(海鲸帮)",
    ["2019tehui6yue002"]="月特惠(拜日教)",
    ["2019tehui6yue003"]="月特惠(万灵谷)",
    ["2019tehui7yue01"]="官府的小金库",
    ["2019tehui7yue02"]="少林楞伽经",
    ["2019tehui7yue03"]="全真道藏",
    ["2019tehui7yue04"]="天龙禅寺蒲团",
    ["2019tehui7yue05"]="丐帮狗头金",
    ["2019tehui7yue06"]="峨眉无名佛经",
    ["2019tehui7yue07"]="武当道藏",
    ["2019tehui7yue08"]="华山猴儿酒",
    ["2019tehui7yue09"]="昆仑古卷",
    ["2019tehui7yue10"]="海鲸派的压舱石",
    ["2019tehui7yue11"]="拜日宝鉴残卷",
    ["2019tehui7yue12"]="万灵哀哉袋",
    ["2019tehui7yue13"]="伏龙山的沙箱",
    ["2019tehui7yue14"]="雪山寺唐卡",
    ["2019tehui7yue15"]="天狼机关盒",
    ["2019tehui7yue16"]="唐门追风令",
    ["2019tehui7yue17"]="鸩羽残卷",
    ["2019tehui7yue18"]="镜花坞手抄本",
    ["2019tehui7yue19"]="光明顶的长明灯",
    ["2019tehui7yue20"]="剑仙的酒葫芦",
    ["2019tehui7yue21"]="蓬莱岛箫谱",
    ["2019tehui7yue22"]="古陵的石棺",
    ["2019tehui7yue23"]="崆峒山的石像",
    ["2019tehui7yue24"]="财神帮的账本",
    ["2019tehui7yue25"]="虚渺红莲匣",
    ["2019tehui7yue26"]="幽冥教的招魂幡",
    ["2019tehui8yue01"]="永夜楼的夜明珠",
    ["2019wx5yue001"]="五月关注礼",
    ["2019wxgift01"]="新春福至礼",
    ["2019wxgift02"]="元宵节礼包",
    ["2019xcjzwp001"]="良字令牌",
    ["2019xcjzwp002"]="豕字令牌",
    ["2019xcjzwp003"]="报字令牌",
    ["2019xcjzwp004"]="岁字令牌",
    ["2019xcjzwp005"]="华字令牌",
    ["2019xctr001"]="糖人(鼠)",
    ["2019xctr002"]="糖人(牛)",
    ["2019xctr003"]="糖人(虎)",
    ["2019xctr004"]="糖人(兔)",
    ["2019xctr005"]="糖人(龙)",
    ["2019xctr006"]="糖人(蛇)",
    ["2019xctr007"]="糖人(马)",
    ["2019xctr008"]="糖人(羊)",
    ["2019xctr009"]="糖人(猴)",
    ["2019xctr010"]="糖人(鸡)",
    ["2019xctr011"]="糖人(狗)",
    ["2019xctr012"]="糖人(猪)",
    ["2019xcxc001"]="年糕",
    ["2019xcxc002"]="春卷",
    ["2019xcxc003"]="糍粑",
    ["2019xcxc004"]="什锦菜",
    ["2019xcxc005"]="八宝鸭",
    ["2019xcxc006"]="红烧鸡",
    ["2019xcxc007"]="清蒸鲤鱼",
    ["2019xcxc008"]="粘豆包",
    ["2019xcxc009"]="牛肉汤",
    ["2019xcxc010"]="饺子",
    ["2019xcxc011"]="金丝翅肚羹",
    ["2019year3eq1"]="龙形玉佩",
    ["2019year3eq2"]="钓鱼竿",
    ["2019yuekan1"]="江湖艺文礼",
    ["2019yxdl001"]="双鲤鱼盏",
    ["2019yxdl002"]="青纹墨侠灯",
    ["2019yxdl003"]="惊鸿练裳灯",
    ["2019yxdl004"]="琼宫白玉灯",
    ["2019yxdl005"]="八仙云莲灯",
    ["2019yxdl006"]="灯谜券",
    ["2019yxgift1"]="江湖元宵礼",
    ["2019yxgift2"]="名士元宵礼",
    ["2019yxgift3"]="灯笼箱子",
    ["2019yxgift4"]="装备箱子",
    ["2019yxyneed1"]="生禽",
    ["2019yxyneed2"]="调料",
    ["2019yxyneed3"]="蔬菜",
    ["2019yxyneed4"]="坚果",
    ["2019yxyneed5"]="活禽",
    ["2019yxyneed6"]="水产",
    ["2019znq01"]="葱泼兔",
    ["2019znq02"]="割肉胡饼",
    ["2019znq03"]="脆筋巴子",
    ["2019znq04"]="乌栗豆腐",
    ["2019znq05"]="糖环",
    ["2019znq06"]="重阳糕",
    ["2019znq07"]="笑口枣",
    ["2019znq08"]="馄饨",
    ["2019znq09"]="糖人(鼠)",
    ["2019znq10"]="糖人(牛)",
    ["2019znq11"]="糖人(虎)",
    ["2019znq12"]="糖人(兔)",
    ["2019znq13"]="糖人(龙)",
    ["2019znq14"]="糖人(蛇)",
    ["2019znq15"]="糖人(马)",
    ["2019znq16"]="糖人(羊)",
    ["2019znq17"]="糖人(猴)",
    ["2019znq18"]="糖人(鸡)",
    ["2019znq19"]="糖人(狗)",
    ["2019znq20"]="糖人(猪)",
    ["2019zqeq1"]="一念",
    ["2019zqeq2"]="茕兔",
    ["2019zqeq3"]="玉人面",
    ["2019zqeq4"]="碧萧剑",
    ["2019zqgift1"]="江湖中秋礼",
    ["2019zqgift2"]="中秋名士礼",
    ["2019zqgift3"]="宫廷月饼礼盒",
    ["2019zqgift4"]="中秋温情礼",
    ["2019zqms01"]="酒蟹",
    ["2019zqms02"]="莼菜鲈鱼烩",
    ["2019zqms03"]="烟熏鸭",
    ["2019zqms04"]="桂花鸭",
    ["2019zqyb01"]="莲蓉月饼",
    ["2019zqyb02"]="五仁月饼",
    ["2019zqyb03"]="冰皮月饼",
    ["2019zqyb04"]="豆沙月饼",
    ["2019zqyb05"]="椰奶月饼",
    ["2019zqyb06"]="蛋黄月饼",
    ["2019zqyb07"]="火腿月饼",
    ["2019zqybld01"]="月饼礼袋",
    ["2020bfyl"]="挂饰礼盒",
    ["2020bingqiwuxuecanpian1"]="千机武盒",
    ["2020buchangbox1"]="江湖致歉礼",
    ["2020cflibao01"]="江湖春分礼包",
    ["2020cflibao02"]="名士春分礼包",
    ["2020dengmiq"]="灯谜券",
    ["2020dreamcdmj1"]="段王手札",
    ["2020dreamyure01"]="悠然入梦礼",
    ["2020drxiangbc1"]="艾香补偿礼",
    ["2020duanwu"]="荆楚冠",
    ["2020duanwu1"]="玉龙桨",
    ["2020duanwu2"]="九歌袍",
    ["2020duanwu3"]="天问剑",
    ["2020duanwu4"]="汨罗鞭",
    ["2020duanwu5"]="夫差矛",
    ["2020duanwu6"]="碧竹棍",
    ["2020duanwu7"]="枣核钉",
    ["2020fanchangmiji"]="绝技之礼",
    ["2020fanchangwx"]="汇武之礼",
    ["2020gqghblg"]="桂花板栗糕",
    ["2020gqtr09"]="糖人(鼠)",
    ["2020gqtr10"]="糖人(牛)",
    ["2020gqtr11"]="糖人(虎)",
    ["2020gqtr12"]="糖人(兔)",
    ["2020gqtr13"]="糖人(龙)",
    ["2020gqtr14"]="糖人(蛇)",
    ["2020gqtr15"]="糖人(马)",
    ["2020gqtr16"]="糖人(羊)",
    ["2020gqtr17"]="糖人(猴)",
    ["2020gqtr18"]="糖人(鸡)",
    ["2020gqtr19"]="糖人(狗)",
    ["2020gqtr20"]="糖人(猪)",
    ["2020gqytg"]="芋头糕",
    ["2020guashi01"]="何满子礼盒",
    ["2020guashi02"]="捣练子礼盒",
    ["2020guashi03"]="生查子礼盒",
    ["2020guashi04"]="七夕礼盒",
    ["2020guashi05"]="庆千秋礼盒",
    ["2020guashi06"]="中秋礼盒",
    ["2020guashi07"]="国庆礼盒",
    ["2020guashi08"]="逍遥云游礼",
    ["2020guashi09"]="立冬礼盒",
    ["2020guashi10"]="冬至礼盒",
    ["2020hdbd"]="泰阿剑",
    ["2020jbgz"]="煎饼果子",
    ["2020jhhyl01"]="逆水刃",
    ["2020jizibox1"]="江湖通达礼盒",
    ["2020jizibox2"]="江湖精进礼盒",
    ["2020jizibox3"]="江湖扬名礼盒",
    ["2020jizibox4"]="江湖传家礼盒",
    ["2020ldlibao1"]="江湖劳动礼",
    ["2020ldlibao2"]="名士劳动礼",
    ["2020lidongbuchang01"]="补偿礼包",
    ["2020lrhs"]="驴肉火烧",
    ["2020mianjufudai1"]="江湖面具福袋",
    ["2020mijicanye1"]="紫阁秘录盒",
    ["2020mijicanye2"]="子鼠紫阁秘录盒",
    ["2020neiwaigongcanpian1"]="星月奇匣",
    ["2020qixi"]="七夕花灯",
    ["2020qixi01"]="祈福红绳",
    ["2020qixi02"]="绿水秋波菊",
    ["2020qixi03"]="段王爷的信",
    ["2020qixi04"]="织蓝钱袋",
    ["2020qixi05"]="白狐狸面具",
    ["2020qixi06"]="浆糊",
    ["2020qixi07"]="兔子河灯",
    ["2020qixi08"]="素纱蝉衣",
    ["2020qixi09"]="烟花",
    ["2020qxbuchang01"]="七夕补偿礼包",
    ["2020sjb"]="水晶包",
    ["2020stx"]="松塔虾",
    ["2020week01"]="朝天钩",
    ["2020week02"]="金城",
    ["2020week03"]="铁壁",
    ["2020week04"]="断线鹞子",
    ["2020week05"]="鱼跃鸢飞",
    ["2020week06"]="风举云摇",
    ["2020week07"]="月寒刀",
    ["2020weekdy01"]="切水鞭",
    ["2020weekdy02"]="过线环",
    ["2020weekfz01"]="往来风",
    ["2020weekfz02"]="轻鸢剪掠",
    ["2020weekhztc1"]="汇字令牌",
    ["2020weekhztc2"]="字字令牌",
    ["2020weekhztc3"]="天字令牌",
    ["2020weekhztc4"]="成字令牌",
    ["2020weekqgjl01"]="水之谣",
    ["2020weekqgjl02"]="鸢破云",
    ["2020weekqgjl03"]="白骨藤",
    ["2020weekzj01"]="江湖通达礼盒",
    ["2020weekzj02"]="江湖精进礼盒",
    ["2020weekzj03"]="江湖扬名礼盒",
    ["2020weekzjbd04"]="江湖扬名礼盒",
    ["2020wjlxz01"]="刮骨香",
    ["2020wjlxz02"]="金纽琉璃环",
    ["2020wx5gift1"]="五月劳动礼",
    ["2020wxgift01"]="贺岁至福礼",
    ["2020wxgift02"]="新章洞察礼",
    ["2020wxgift03"]="新章初明礼",
    ["2020xcjzwp001"]="锦字令牌",
    ["2020xcjzwp002"]="鲤字令牌",
    ["2020xcjzwp003"]="辞字令牌",
    ["2020xcjzwp004"]="岁字令牌",
    ["2020xcjzwp005"]="华字令牌",
    ["2020xclibao1"]="江湖喜气礼",
    ["2020xclibao2"]="名士吉祥礼",
    ["2020xcmlydj1"]="贺岁乐谱",
    ["2020xcqffd"]="浮云寺福袋",
    ["2020xcxc001"]="年糕",
    ["2020xcxc002"]="春卷",
    ["2020xcxc003"]="粘豆包",
    ["2020xcxc004"]="饺子",
    ["2020xcxc005"]="金丝翅肚羹",
    ["2020xcxc006"]="糖醋鲤鱼",
    ["2020xcxc007"]="银耳莲子羹",
    ["2020xcxc008"]="馄饨",
    ["2020xhb"]="蟹黄包",
    ["2020xiayuanjiexinwu"]="福巾",
    ["2020xzyflb01"]="消灾迎福礼包",
    ["2020ytsgz"]="月兔烧果",
    ["2020yxdmq"]="灯谜券",
    ["2020yxgift1"]="灯谜券箱子",
    ["2020yxgift2"]="上元福运盒",
    ["2020yxhd001"]="双鲤鱼盏",
    ["2020yxhd002"]="青纹墨侠灯",
    ["2020yxhd003"]="惊鸿练裳灯",
    ["2020yxhd004"]="琼宫白玉灯",
    ["2020yxhd005"]="八仙云莲灯",
    ["2020yxyneed1"]="生禽",
    ["2020yxyneed2"]="调料",
    ["2020yxyneed3"]="蔬菜",
    ["2020yxyneed4"]="坚果",
    ["2020yxyneed5"]="活禽",
    ["2020yxyneed6"]="水产",
    ["2020yxyzqj1"]="锦元金丝裤礼盒",
    ["2020zhdchip01"]="白发老者手札",
    ["2020zhdchip02"]="红衣女子手札",
    ["2020zhdchip03"]="风天行手札",
    ["2020zhounian01"]="归巢帽",
    ["2020zhounian02"]="雁声靴",
    ["2020zhounian03"]="孤烟服",
    ["2020zhounian04"]="趋海裤",
    ["2020zhounian05"]="海曲戒",
    ["2020zhounian06"]="长天链",
    ["2020zhounian07"]="盈虚琴",
    ["2020zhounian08"]="星垂刺",
    ["2020znq01"]="煎饼果子",
    ["2020znq02"]="桂花糕",
    ["2020znq03"]="驴肉火烧",
    ["2020znq04"]="水晶包",
    ["2020znq05"]="虾饺",
    ["2020znq06"]="蟹黄包",
    ["2020znq07"]="锅包肉",
    ["2020znq08"]="朝天锅",
    ["2020znq09"]="糖人(鼠)",
    ["2020znq10"]="糖人(牛)",
    ["2020znq11"]="糖人(虎)",
    ["2020znq12"]="糖人(兔)",
    ["2020znq13"]="糖人(龙)",
    ["2020znq14"]="糖人(蛇)",
    ["2020znq15"]="糖人(马)",
    ["2020znq16"]="糖人(羊)",
    ["2020znq17"]="糖人(猴)",
    ["2020znq18"]="糖人(鸡)",
    ["2020znq19"]="糖人(狗)",
    ["2020znq20"]="糖人(猪)",
    ["2020znqcdwp01"]="欺恶",
    ["2020znqcdwp02"]="欺善",
    ["2020znqcdzb01"]="嬉笑鬼",
    ["2020znqcdzb02"]="怒目鬼",
    ["2020znqcdzb03"]="爱哭鬼",
    ["2020znqcdzb04"]="咸菜",
    ["2020znqcdzb05"]="饭桶",
    ["2020znqcdzb06"]="榴莲菠萝蜜",
    ["2020znqdj1"]="生花笔",
    ["2020znqdj10"]="小木马",
    ["2020znqdj11"]="三枚铜钱",
    ["2020znqdj12"]="残破钱袋",
    ["2020znqdj13"]="藕糕",
    ["2020znqdj14"]="带血的钱袋",
    ["2020znqdj15"]="红叶",
    ["2020znqdj16"]="何归戒",
    ["2020znqdj2"]="桃木双刀",
    ["2020znqdj3"]="桑皮纸",
    ["2020znqdj4"]="曾相识",
    ["2020znqdj5"]="无名信件",
    ["2020znqdj6"]="翠竹钱袋",
    ["2020znqdj7"]="木藤旧斧",
    ["2020znqdj8"]="梁家女儿红",
    ["2020znqdj9"]="千年寒玉",
    ["2020zqgift1"]="江湖中秋礼",
    ["2020zqgift2"]="名士中秋礼",
    ["2020zqgift3"]="中秋狂欢礼",
    ["2020zqgift4"]="盛唐月饼礼盒",
    ["2020zqhd01"]="咏霞",
    ["2020zqhd02"]="凤栖",
    ["2020zqhd03"]="公子游",
    ["2020zqhtx"]="火腿馅",
    ["2020zqhtyb"]="火腿月饼",
    ["2020zqjj01"]="赏月案",
    ["2020zqjj02"]="飞月凳",
    ["2020zqjj03"]="仲秋柜",
    ["2020zqjj04"]="月色秋声图",
    ["2020zqjj05"]="霜月镜",
    ["2020zqlihe01"]="明月青天盒",
    ["2020zqlihe02"]="月圆思乡盒",
    ["2020zqlq01"]="白露戒指",
    ["2020zqlq02"]="枫叶长袍",
    ["2020zqlq03"]="秋霜长裤",
    ["2020zqlq04"]="盈月白镯",
    ["2020zqlq05"]="秋水珠冠",
    ["2020zqlq06"]="仲秋长靴",
    ["2020zqlq07"]="长天腰带",
    ["2020zqlq08"]="玉兔小坠",
    ["2020zqlq09"]="清秋长链",
    ["2020zqlryb"]="莲蓉月饼",
    ["2020zqmf"]="面粉",
    ["2020zqwrx"]="五仁馅",
    ["2020zqwryb"]="五仁月饼",
    ["2020zqxrx"]="莲蓉馅",
    ["2020zqyb01"]="冰皮月饼",
    ["2020zqyb02"]="豆沙月饼",
    ["2021bailubwdh1"]="藕丝步云履礼盒",
    ["2021bailubwdh2"]="貔貅噬火盔礼盒",
    ["2021bailubwdh3"]="凤翅紫金冠礼盒",
    ["2021bailubwdh4"]="如意金箍棒礼盒",
    ["2021bfyl"]="挂饰锦袋",
    ["2021bfylsr001"]="墨云铁戒",
    ["2021bfylsr002"]="墨云长袍",
    ["2021bfylsr003"]="墨蕴青镯",
    ["2021bfylsr004"]="墨蕴斗笠",
    ["2021bfylsr005"]="墨武长裤",
    ["2021bfylsr006"]="墨武棋链",
    ["2021bfylsr007"]="墨染华靴",
    ["2021bfylsr008"]="墨染丝带",
    ["2021bfylsr009"]="墨龙玉坠",
    ["2021bfylsr010"]="金蛇戒指",
    ["2021bfylsr011"]="独行幽铠",
    ["2021bfylsr012"]="流云玉镯",
    ["2021bfylsr013"]="流火头带",
    ["2021bfylsr014"]="习武长裤",
    ["2021bfylsr015"]="菩提挂珠",
    ["2021bfylsr016"]="黑铁重靴",
    ["2021bfylsr017"]="红绒腰带",
    ["2021bfylsr018"]="混元玉珠",
    ["2021bingqicanpian1"]="兵器武学录",
    ["2021buchanglibao1"]="江湖补偿礼盒",
    ["2021chahui01"]="浩气贯宗极",
    ["2021chahui02"]="清极不知寒",
    ["2021chahui03"]="四极挽天倾",
    ["2021chahuiaz01"]="水镜金纹佩",
    ["2021chahuiaz02"]="凤翅紫金冠",
    ["2021chahuiaz03"]="锁子黄金甲",
    ["2021czjfeq1"]="金牛伏魔刀",
    ["2021dengmiq"]="灯谜券",
    ["2021duiniutanqin"]="挂饰锦袋",
    ["2021dyjl01"]="双鲈对剑",
    ["2021dyjl02"]="青鳞靴",
    ["2021fhdjlxgs1"]="行功散",
    ["2021fzjhcflb1"]="放置江湖春分礼包",
    ["2021fzjhxchl1"]="放置江湖新春好礼",
    ["2021fzjl01"]="风鸢坠",
    ["2021fzjl02"]="飞鹞斧",
    ["2021gqghblg"]="桂花板栗糕",
    ["2021gqtr09"]="糖人(鼠)",
    ["2021gqtr10"]="糖人(牛)",
    ["2021gqtr11"]="糖人(虎)",
    ["2021gqtr12"]="糖人(兔)",
    ["2021gqtr13"]="糖人(龙)",
    ["2021gqtr14"]="糖人(蛇)",
    ["2021gqtr15"]="糖人(马)",
    ["2021gqtr16"]="糖人(羊)",
    ["2021gqtr17"]="糖人(猴)",
    ["2021gqtr18"]="糖人(鸡)",
    ["2021gqtr19"]="糖人(狗)",
    ["2021gqtr20"]="糖人(猪)",
    ["2021gqytg"]="芋头糕",
    ["2021guashilihe1"]="藤木坠动作礼盒",
    ["2021guashilihe10"]="玉韵青笛动作礼盒",
    ["2021guashilihe11"]="对牛弹琴动作礼盒",
    ["2021guashilihe12"]="黄铜铃铛动作礼盒",
    ["2021guashilihe13"]="丝绸腕带动作礼盒",
    ["2021guashilihe14"]="玉韵青笛动作礼盒",
    ["2021guashilihe15"]="珠玑笔动作礼盒",
    ["2021guashilihe16"]="幻花吊坠动作礼盒",
    ["2021guashilihe17"]="飞火动作礼盒",
    ["2021guashilihe18"]="鎏金龙牌动作礼盒",
    ["2021guashilihe2"]="竹编斗笠动作礼盒",
    ["2021guashilihe3"]="铁手环动作礼盒",
    ["2021guashilihe4"]="银带钩动作礼盒",
    ["2021guashilihe5"]="同心结动作礼盒",
    ["2021guashilihe6"]="春晓披风动作礼盒",
    ["2021guashilihe7"]="浮云伞动作礼盒",
    ["2021guashilihe8"]="逍遥扇动作礼盒",
    ["2021guashilihe9"]="酣畅酒壶动作礼盒",
    ["2021jbgz"]="煎饼果子",
    ["2021jhhuayuefd1"]="江湖花月福袋",
    ["2021jhshbox01"]="九龙鞭法残篇礼盒",
    ["2021jhshbox02"]="哭魂夜爪残篇礼盒",
    ["2021jhshbox03"]="藏锋刀法残篇礼盒",
    ["2021jhshbox04"]="骤雨狂风斧残篇礼盒",
    ["2021jhshbox05"]="追影随风枪残篇礼盒",
    ["2021jhshbox06"]="铁血誓剑残篇礼盒",
    ["2021jhshbox07"]="猗兰十章残篇礼盒",
    ["2021jhshbox08"]="惊波棍法残篇礼盒",
    ["2021jhshbox09"]="飞影十三逝残篇礼盒",
    ["2021jhshbox10"]="藏狐步残篇礼盒",
    ["2021jhshbox11"]="逆焰功残篇礼盒",
    ["2021jhshbox12"]="往生功残篇礼盒",
    ["2021jhshbox13"]="夺魂秘册残篇礼盒",
    ["2021jhshbox14"]="阴阳归一环残篇礼盒",
    ["2021jhshbox15"]="丹匮玄功残篇礼盒",
    ["2021jhzhanxiangfd1"]="江湖绀香福袋",
    ["2021kxtqlb1"]="开学特权礼包",
    ["2021kxxslb1"]="开学新手礼包",
    ["2021lcjl1"]="子鼠千机礼盒",
    ["2021lcjl2"]="子鼠星月礼盒",
    ["2021lcjl3"]="子鼠千星礼盒",
    ["2021lcjl4"]="子鼠御龙功礼盒",
    ["2021lrhs"]="驴肉火烧",
    ["2021mijicanye1"]="武林秘录盒",
    ["2021mijicanye2"]="子鼠秘录盒",
    ["2021neigongcanpian1"]="江湖内功录",
    ["2021qinggongcanpian1"]="江湖轻功录",
    ["2021quanjiaocanpian1"]="拳脚武学录",
    ["2021sanyueyunyingeq1"]="碧玺带扣",
    ["2021sanyueyunyingeq2"]="貂皮金褂",
    ["2021sanyueyunyingeq3"]="黑貂绒冠",
    ["2021sjb"]="水晶包",
    ["2021stx"]="松塔虾",
    ["2021taozhuang01"]="朝华新春裳",
    ["2021taozhuang02"]="福华金牛坠",
    ["2021taozhuang03"]="新华龙凤冠",
    ["2021taozhuang04"]="映华晓月链",
    ["2021taozhuang05"]="春华锦鲤衣",
    ["2021taozhuang06"]="芳华金玉戒",
    ["2021taozhuang07"]="年华洪福带",
    ["2021taozhuang08"]="春华皎月镯",
    ["2021taozhuang09"]="岁华富贵靴",
    ["2021xccd01"]="夜莺语",
    ["2021xccditem01"]="金边瑞香",
    ["2021xccditem02"]="一桶水",
    ["2021xccditem03"]="剔红福字盒",
    ["2021xccditem04"]="金红喜字盒",
    ["2021xccditem05"]="千家诗",
    ["2021xccditem06"]="新春银袋",
    ["2021xchongbao1"]="新春红包",
    ["2021xchongbao2"]="新春红包",
    ["2021xclqeq1"]="皇华长裤",
    ["2021xclqeq2"]="海棠迎春",
    ["2021xclqeq3"]="鹊羽夜燕",
    ["2021xclqeq4"]="莲鱼宝坠",
    ["2021xclqeq5"]="轩掖披袍",
    ["2021xclqeq6"]="渊汀岳立",
    ["2021xclqeq7"]="玉泉垂虹",
    ["2021xclqeq8"]="霄元护手",
    ["2021xclqeq9"]="鸳鸯暖水",
    ["2021xctr01"]="糖人(鼠)",
    ["2021xctr02"]="糖人(牛)",
    ["2021xctr03"]="糖人(虎)",
    ["2021xctr04"]="糖人(兔)",
    ["2021xctr05"]="糖人(龙)",
    ["2021xctr06"]="糖人(蛇)",
    ["2021xctr07"]="糖人(马)",
    ["2021xctr08"]="糖人(羊)",
    ["2021xctr09"]="糖人(猴)",
    ["2021xctr10"]="糖人(鸡)",
    ["2021xctr11"]="糖人(狗)",
    ["2021xctr12"]="糖人(猪)",
    ["2021xcxiaochi01"]="桂花板栗糕",
    ["2021xcxiaochi02"]="芋头糕",
    ["2021xcxiaochi03"]="月兔烧果",
    ["2021xcxiaochi04"]="松塔虾",
    ["2021xcxiaochi05"]="煎饼果子",
    ["2021xcxiaochi06"]="驴肉火烧",
    ["2021xcxiaochi07"]="水晶包",
    ["2021xcxiaochi08"]="蟹黄包",
    ["2021xhb"]="蟹黄包",
    ["2021xiaohan05"]="小寒礼盒",
    ["2021xinchungun1"]="金丝玉牛打狗棒",
    ["2021xinchunliquan1"]="潜能丹(3颗)",
    ["2021xinmeitibizhan01"]="星明天音冠",
    ["2021xinmeitibizhan02"]="七星镇天袍",
    ["2021xinmeitibizhan03"]="龙凤阴阳裤",
    ["2021xinmeitibizhan04"]="日月踏虚靴",
    ["2021xinmeitibizhan05"]="玄金金刚腕",
    ["2021xinmeitibizhan06"]="夜河东来带",
    ["2021xinmeitibizhan07"]="如来玄晶坠",
    ["2021xinmeitibizhan08"]="天外玄晶链",
    ["2021xinmeitibizhan09"]="金晶玉扳指",
    ["2021ytsgz"]="月兔烧果",
    ["2021yxdjlb1"]="元宵独家礼包",
    ["2021yxdl001"]="琉璃莲花灯",
    ["2021yxdl002"]="月恋冰河盏",
    ["2021yxdl003"]="三千明珠灯",
    ["2021yxdl004"]="琉璃牡丹灯",
    ["2021yxdl005"]="花灯券",
    ["2021yxfd1"]="元宵福袋",
    ["2021yxgzhlibao1"]="元之迷活动礼盒",
    ["2021yxlqitem1"]="真气丹(2颗)",
    ["2021yxlqitem2"]="经脉丹(2颗)",
    ["2021yxlqitem3"]="潜能丹(2颗)",
    ["2021yxmhfd1"]="元宵庙会福袋",
    ["2021yxweapon01"]="春生",
    ["2021yxweapon02"]="华光",
    ["2021yxweapon03"]="圆子",
    ["2021yxweapon04"]="繁骨",
    ["2021yxweapon05"]="双刺",
    ["2021yxweapon06"]="献喜",
    ["2021yxweapon07"]="乱火",
    ["2021yxyneed1"]="兽类",
    ["2021yxyneed2"]="调料",
    ["2021yxyneed3"]="果蔬",
    ["2021yxyneed4"]="坚果",
    ["2021yxyneed5"]="水禽",
    ["2021yxyneed6"]="海鲜",
    ["2021zhdchip01"]="沈夜行手札",
    ["2021zhdchip02"]="慕容米手札",
    ["2021zqhd01"]="咏霞",
    ["2021zqhd02"]="凤栖",
    ["2021zqhd03"]="公子游",
    ["2021zqhtx"]="火腿馅",
    ["2021zqhtyb"]="火腿月饼",
    ["2021zqlryb"]="莲蓉月饼",
    ["2021zqmf"]="面粉",
    ["2021zqwrx"]="五仁馅",
    ["2021zqwryb"]="五仁月饼",
    ["2021zqxrx"]="莲蓉馅",
    ["2022daxiebox1"]="天机老人的答谢",
    ["2022daxiebox2"]="皇帝的赏赐",
    ["2022daxiebox3"]="无名剑客的答谢",
    ["2022daxiebox4"]="皇帝的赏赐",
    ["2022guashilihe19"]="八卦盘动作礼盒",
    ["2022guashilihe20"]="威虎指动作礼盒",
    ["2022guashilihe21"]="白罴吊坠动作礼盒",
    ["2022guashilihe22"]="海笛吊坠动作礼盒",
    ["2022guashilihe23"]="壶觞吊坠动作礼盒",
    ["2022guashilihe24"]="吞云吊坠动作礼盒",
    ["2023cfequip01"]="柳梢青",
    ["2023cfequip02"]="一枝春",
    ["2023cfequip03"]="春江水",
    ["2023dwequip01"]="朝露玄蟾",
    ["2023dwequip02"]="白蛇软镯",
    ["2023dwequip03"]="百足腰带",
    ["2023dwequip04"]="护宝玉蝎",
    ["2023guashilihe01"]="演武-魁元动作礼盒",
    ["2023guashilihe02"]="演武-问鼎动作礼盒",
    ["2023guashilihe03"]="演武-斩将动作礼盒",
    ["2023guashilihe04"]="牛郎挂饰动作礼盒",
    ["2023guashilihe05"]="织女挂饰动作礼盒",
    ["2023guashilihe06"]="踏风符动作礼盒",
    ["2023guashilihe07"]="演武-片玉动作礼盒",
    ["2023guashilihe08"]="演武-逐鹿动作礼盒",
    ["2023guashilihe09"]="演武-折桂动作礼盒",
    ["2023guashilihe10"]="灵蛇傩面动作礼盒",
    ["2023guashilihe11"]="金刚恫面动作礼盒",
    ["2023guashilihe12"]="北冥玄面动作礼盒",
    ["2023guashilihe13"]="撼山腕动作礼盒",
    ["2024cjjqdj01"]="湖鱼",
    ["2024cjjqdj02"]="鱼饵",
    ["2024cjjqdj03"]="一壶酒",
    ["2024cjjqdj04"]="硬竹笋",
    ["2024cjjqdj05"]="硬竹笋",
    ["2024cjjqdj06"]="丑竹笋",
    ["2024cjjqdj07"]="丑竹笋",
    ["2024cjjqdj08"]="香竹笋",
    ["2024cjjqdj09"]="好竹笋",
    ["2024cjjqdj10"]="竹笋鱼汤",
    ["2024cjjqdj11"]="包裹",
    ["2024cjjqdj12"]="冬衣",
    ["2024cjjqdj13"]="乾坤袋",
    ["2024cjjqdj14"]="琵琶",
    ["2024cjjqdj15"]="彩花令",
    ["2024cjjqdj16"]="御酒",
    ["2024cjjqdj17"]="松枝",
    ["2024cjjqdj18"]="连翘根",
    ["2024cjjqdj19"]="连翘水",
    ["2024cjjqdj20"]="连翘酒",
    ["2024cjjqdj21"]="包裹",
    ["2024cjjqdj22"]="琉璃簪",
    ["2024dwequip01"]="菖平靴",
    ["2024dwequip02"]="艾虎冠",
    ["2024dwequip03"]="白玉喜蛛",
    ["2024dwequip04"]="艾蒿辟疫袍",
    ["2024guashilihe01"]="辰灵-云螭动作礼盒",
    ["2024guashilihe02"]="卯灵-月精动作礼盒",
    ["2024guashilihe03"]="戌灵-乌龙动作礼盒",
    ["2024znqequip01"]="君子风",
    ["2024znqequip02"]="锻志",
    ["2024znqequip03"]="入静",
    ["2024znqequip04"]="遂心",
    ["2024znqhome01"]="万象书柜",
    ["2024znqhome02"]="止水案",
    ["2024znqhome03"]="花下猫窥蝶",
    ["2024znqhome04"]="白釉游仙鹿",
    ["2024zqhd01"]="青蟹花灯",
    ["2024zqhd02"]="红莲花灯",
    ["2024zqhd03"]="鲤鱼花灯",
    ["2024zqhd04"]="永明花灯",
    ["2024zqhd05"]="月兔花灯",
    ["2024zyequip01"]="魂啼",
    ["2024zyequip02"]="黄泉音",
    ["2024zyequip03"]="骨索",
    ["2025cjdj01"]="投壶礼花",
    ["2025cjdj02"]="糖人(鼠)",
    ["2025cjdj03"]="糖人(牛)",
    ["2025cjdj04"]="糖人(虎)",
    ["2025cjdj05"]="糖人(兔)",
    ["2025cjdj06"]="糖人(龙)",
    ["2025cjdj07"]="糖人(蛇)",
    ["2025cjdj08"]="糖人(马)",
    ["2025cjdj09"]="糖人(羊)",
    ["2025cjdj10"]="糖人(猴)",
    ["2025cjdj11"]="糖人(鸡)",
    ["2025cjdj12"]="糖人(狗)",
    ["2025cjdj13"]="糖人(猪)",
    ["2025cjdj14"]="阳春酒",
    ["2025cjdj15"]="对联礼花",
    ["2025cjdj16"]="包裹",
    ["2025cjdj17"]="食盒",
    ["2025cjdj18"]="板栗糕",
    ["2025cjdj19"]="葱包桧",
    ["2025cjdj20"]="麻球",
    ["2025cjdj21"]="烧鸡",
    ["2025cjgzhcd"]="江湖贺岁礼",
    ["2025cjhb01"]="新禧礼盒",
    ["2025cjhb02"]="新岁礼盒",
    ["2025cjhb03"]="新瑞礼盒",
    ["2025cjhb04"]="纳吉红包",
    ["2025cjhb05"]="纳利红包",
    ["2025cjhb06"]="纳福红包",
    ["2025cjhb07"]="迎祥礼盒",
    ["2025cjhb08"]="迎庆礼盒",
    ["2025cjhb09"]="迎寿礼盒",
    ["2025dwhd01"]="素阳令",
    ["2025dwhd02"]="素银玉牌",
    ["2025dwhd03"]="翡翠玉牌",
    ["2025dwhd04"]="砗磲玉牌",
    ["2025dwhd05"]="南红玉牌",
    ["2025dwhd06"]="蜜蜡玉牌",
    ["2025dwhd07"]="青阳令",
    ["2025dwhd08"]="玄阳令",
    ["2025dwhd09"]="赤阳令",
    ["2025dwhd10"]="柘阳令",
    ["2025dwhd11"]="瓷瓶",
    ["2025dwhd12"]="瓷瓶",
    ["2025dwhd13"]="一题",
    ["2025guashilihe01"]="巳灵-玉京子动作礼盒",
    ["2025qmdj01"]="柳枝",
    ["2025qmdj02"]="竹筐",
    ["2025qmdj03"]="青团",
    ["2025qmdj04"]="竹篮",
    ["2025qmdj05"]="《隐脉图》",
    ["2025zqhd01"]="鸾鸟令牌",
    ["2025zqhd02"]="明灯牌",
    ["2025zqhd03"]="酒曲",
    ["2025zqhd04"]="三步倒",
    ["2025zqhd05"]="基础灯架",
    ["2025zqhd06"]="透光纱",
    ["2025zqhd07"]="金灯架",
    ["2025zqhd08"]="琉璃片",
    ["2025zqhd09"]="缺损花灯",
    ["2025zqhd10"]="完美花灯",
    ["2025zqhd11"]="词通令",
    ["2026cjhd01"]="长鲫鱼",
    ["2026cjhd02"]="令牌",
    ["2026cjhd03"]="年糕",
    ["2026dwequip01"]="蒲剑履",
    ["2026dwequip02"]="悬艾冠",
    ["2026dwequip03"]="朱砂囊",
    ["2026dwequip04"]="角黍衣",
    ["2026dwequip05"]="缠彩丝",
    ["2026dwequip06"]="桡歌行",
    ["2026dywxhd01"]="秘阁遗箱",
    ["2026dywxhd02"]="断简残匣",
    ["2026dywxhd03"]="仙楼秘藏",
    ["2026dywxhd04"]="惊变遗录箱",
    ["2026dywxhd05"]="迎仙秘籍",
    ["2026hdfb2007"]="灵猴菜谱",
    ["2026hdfbrwwp07"]="绯碧桃花",
    ["2026hdfbrwwp08"]="拓片",
    ["2026hdfbrwwp09"]="江湖轶闻",
    ["2026hdfbrwwp10"]="《搜神记》",
    ["2026hdfbrwwp11"]="《中庸》",
    ["2026hdfbrwwp12"]="《人物志》",
    ["2026hdfbrwwp13"]="《晏子春秋》",
    ["2026hdfbrwwp14"]="《轶闻后续》",
    ["2026hdfbrwwp15"]="《内功册》",
    ["2026hdfbrwwp16"]="《武器图纸》",
    ["2026hdfbrwwp17"]="博弈心得",
    ["2026hdfbrwwp18"]="武学散页",
    ["2026znqequip01"]="斩首巨刃",
    ["2026znqequip02"]="魅蛛之剑",
    ["2026znqequip03"]="时夜长杖",
    ["2026znqequip04"]="金乌重斧",
    ["2026znqequip05"]="L伯都之刃",
    ["2026znqequip06"]="霜茸法杖",
    ["2026znqequip07"]="赤炎长刀",
    ["2026znqequip08"]="玉京权杖",
    ["2026znqequip09"]="常灵木之面",
    ["2026znqequip10"]="常磁岩之面",
    ["2026znqequip11"]="VE常漠风之面",
    ["2026znqequip12"]="退隐令",
    ["2026znqequip13"]="松糕刃",
    ["2026znqequip14"]="惊弦索",
    ["2026znqequip15"]="四柳戒",
    ["2026znqequip16"]="惊鸿裤",
    ["2026znqequip17"]="易容袍",
    ["2026znqequip18"]="三尺靴",
    ["2026znqwp3"]="诗词残章",
    ["2026znqwp5"]="武学手记上册",
    ["2026znqwp6"]="武学手记下册",
    ["20bafanghmjh"]="红木锦盒",
    ["20bafangju1"]="翡翠骏马",
    ["20bafangju2"]="观海图",
    ["20bafangju3"]="枯木逢春桌",
    ["20bafangju4"]="苞米叶躺椅",
    ["20bafangju5"]="四季挂屏",
    ["20bafangju6"]="花岗石磨",
    ["20bafangptjh"]="普通锦盒",
    ["20bafangrwwp1"]="盛满水的桶",
    ["20bafangrwwp2"]="农家肥",
    ["20bafangrwwp3"]="除虫药",
    ["20bafangzbq1"]="陈旧铜币",
    ["20cyjiaju01"]="桃木台",
    ["20cyjiaju02"]="登高垫",
    ["20cyjiaju03"]="菊花图",
    ["20cyjiaju04"]="花糕柜",
    ["20cyjiaju05"]="金玉秋菊屏风",
    ["20cyqreq1"]="重九枪",
    ["20cyqreq10"]="龙山落冠",
    ["20cyqreq2"]="茱萸服",
    ["20cyqreq3"]="登高裤",
    ["20cyqreq4"]="青麻手套",
    ["20cyqreq5"]="青云缎带",
    ["20cyqreq6"]="方口尖头履",
    ["20cyqreq7"]="金丝重阳戒",
    ["20cyqreq8"]="阳石串饰",
    ["20cyqreq9"]="三阳玉佩",
    ["20cyrwwp1"]="茱萸",
    ["20cyrwwp2"]="淡黄秋菊",
    ["20cyrwwp3"]="玉制佛珠",
    ["20cyrwwp4"]="蟹笼",
    ["20cyrwwp5"]="螃蟹",
    ["20czjiaju01"]="仕女含笑像",
    ["20czjiaju02"]="清风炉",
    ["20daxuejlwp1"]="香炸蜈蚣",
    ["20daxuejlwp2"]="半只叫花鸡",
    ["20daxuejlwp3"]="珍珠翡翠白玉汤",
    ["20daxuejnp1"]="酒葫芦",
    ["20daxuerwwp1"]="公鸡",
    ["20daxuerwwp2"]="肥鸡",
    ["20daxuerwwp3"]="剧毒公鸡",
    ["20daxuerwwp4"]="黄泥团",
    ["20daxuerwwp5"]="馊豆腐",
    ["20daxuerwwp6"]="烂菜叶",
    ["20dongzhicaidanrwwp1"]="蟹粉狮子头",
    ["20dongzhihcwp1"]="温冬党参汤",
    ["20dongzhihcwp2"]="五花肉",
    ["20dongzhihcwp3"]="羔羊肉",
    ["20dongzhihcwp4"]="野鸡肉",
    ["20dongzhijiroutang"]="暖冬温阳汤",
    ["20dongzhirwwp1"]="羊肉",
    ["20dongzhirwwp2"]="豆腐",
    ["20dongzhirwwp3"]="胡椒",
    ["20dongzhirwwp4"]="面皮",
    ["20dongzhirwwp5"]="麻黄",
    ["20dongzhirwwp6"]="镜盒",
    ["20dongzhirwwp7"]="剑套",
    ["20dongzhiyangroutang"]="暖冬长寿汤",
    ["20dongzhizhuroutang"]="暖冬清肺汤",
    ["20dxcjjiaju01"]="翡翠白菜",
    ["20dxcjjiaju02"]="七贤笔筒",
    ["20dxcjjiaju03"]="黄花梨木椅",
    ["20dxcjjiaju04"]="神骏图",
    ["20dxcjjiaju05"]="月纱床",
    ["20dyjiaju01"]="愿者上钩桌",
    ["20dyleq1"]="葫芦坠",
    ["20dyleq10"]="国士无双牌",
    ["20dyleq11"]="帷幄吊坠",
    ["20dyleq12"]="草荆戒指",
    ["20dyleq2"]="归去来兮绸",
    ["20dyleq3"]="冥水剑",
    ["20dyleq4"]="透甲红",
    ["20dyleq5"]="克己白裤",
    ["20dyleq6"]="岳家盔",
    ["20dyleq7"]="灵宝护臂",
    ["20dyleq8"]="火牛靴",
    ["20dyleq9"]="悔悟腰带",
    ["20dzcdjiaju1"]="青龙葵口碗",
    ["20dzeq1"]="子母阴阳环",
    ["20dzlqeq1"]="彻骨戒",
    ["20dzlqeq10"]="月之寒川",
    ["20dzlqeq2"]="寒鸦袍",
    ["20dzlqeq3"]="烟冰袖",
    ["20dzlqeq4"]="冰熊帽",
    ["20dzlqeq5"]="雪貂裤",
    ["20dzlqeq6"]="暖灯链",
    ["20dzlqeq7"]="雪烬靴",
    ["20dzlqeq8"]="凛冬丝",
    ["20dzlqeq9"]="盈雪球",
    ["20dzlqjiaju1"]="赏雪暖桌",
    ["20dzlqjiaju2"]="冬雪青山屏",
    ["20dzlqjiaju3"]="白虎像",
    ["20dzlqjiaju4"]="踏雪寻梅图",
    ["20hycdjnp"]="蝶梦佩",
    ["20hycdrwwp1"]="甘草",
    ["20hycdrwwp2"]="轻神香",
    ["20hyeq1"]="青山悦云",
    ["20hyeq10"]="朝霜",
    ["20hyeq2"]="长情不负",
    ["20hyeq3"]="惘然追忆",
    ["20hyeq4"]="杳杳长暮",
    ["20hyeq5"]="镜中折花",
    ["20hyeq6"]="朝夕寄语",
    ["20hyeq7"]="逐晓云空",
    ["20hyeq8"]="叹猎风兮",
    ["20hyeq9"]="望风魂悸",
    ["20hyjiaju1"]="素绸落地屏",
    ["20hyjiaju2"]="傲梅翘头案",
    ["20hyjiaju3"]="雪晴长筒瓶",
    ["20hyjiaju4"]="雪梅大圈椅",
    ["20hyrwwp1"]="寒梅傲雪棉衣",
    ["20hyrwwp2"]="狸猫戏球棉衣",
    ["20hyrwwp3"]="红柿灯照棉衣",
    ["20hyrwwp4"]="草料",
    ["20hyrwwp5"]="饭团",
    ["20ldeq1"]="白狐裘",
    ["20ldeq2"]="白鹿手套",
    ["20ldeq3"]="狐貉帽",
    ["20ldeq4"]="白羽长裤",
    ["20ldeq5"]="云雪",
    ["20ldeq6"]="飞雪",
    ["20ldeq7"]="月白祥云腰带",
    ["20ldeq8"]="寒玉酒暖",
    ["20ldeq9"]="伊人似水",
    ["20ldjiaju01"]="青牛童子像",
    ["20ldjiaju02"]="悯农夏耕图",
    ["20ldjiaju03"]="南山恭耕帖",
    ["20ldjiaju04"]="东风清凉柜",
    ["20ldjiaju05"]="金风细雨榻",
    ["20ldjst"]="装满水的水桶",
    ["20ldjtl"]="铁犁",
    ["20ldjxmzz"]="小麦种子",
    ["20lidongbaicaijiaozi"]="白菜饺子",
    ["20lidongrwwp1"]="饺子皮",
    ["20lidongrwwp2"]="一桶水",
    ["20lidongrwwp3"]="白菜",
    ["20lidongrwwp4"]="白菜馅",
    ["20lidongrwwp5"]="一条鱼",
    ["20lidongrwwp6"]="鱼肉馅",
    ["20lidongrwwp7"]="羊肉",
    ["20lidongrwwp8"]="羊肉馅",
    ["20lidongyangroujiaozi"]="羊肉饺子",
    ["20lidongyuroujiaozi"]="鱼肉饺子",
    ["20qxjiaju01"]="鹊桥相会图",
    ["20qxjiaju02"]="乞巧镜",
    ["20qxjiaju03"]="织云柜",
    ["20qxjiaju04"]="西厢案",
    ["20qxjiaju05"]="蝶舞榻",
    ["20s11jiaju1"]="金彩漆梳妆镜台",
    ["20s11jiaju2"]="花开富贵八仙桌",
    ["20s11jiaju3"]="赤玉砚",
    ["20s11jiaju4"]="财神轿椅",
    ["20shengongz01"]="启思凝神案",
    ["20shengongz02"]="书架",
    ["20shuang11rwwp1"]="红木食盒",
    ["20shuang11rwwp2"]="沉甸甸的钱袋",
    ["20shuang11rwwp3"]="井锁钥匙",
    ["20vote3eq01"]="彩云蓝龙绵甲",
    ["20vote3eq02"]="黄色云龙夹裤",
    ["20vote3eq03"]="金石斋戒牌",
    ["20vote3eq04"]="琥珀猴桃纹佩",
    ["20vote3eq05"]="越王青铜剑",
    ["20vote3jiaju1"]="雪莲砚",
    ["20vote3jiaju2"]="铁掌执剑图",
    ["20wxgzhgift01"]="仗剑江湖礼",
    ["20wxgzhgift02"]="妙语连珠礼",
    ["20xcsmhongbao1"]="红包",
    ["20xcsmhongbao2"]="红包",
    ["20xyjiaju1"]="水官神龟图",
    ["20xyjiaju2"]="万兽祈福屏",
    ["20xyjiaju3"]="水月观音铜像",
    ["20xyjiaju4"]="祭文台",
    ["20xyjiaju5"]="山水道士瓶",
    ["20xyjiaju6"]="祭官扶手椅",
    ["20xylqeq1"]="青棉蟒袍",
    ["20xylqeq2"]="玄蛇长裤",
    ["20xylqeq3"]="明珠祭酒冠",
    ["20xylqeq4"]="串珠云头靴",
    ["20xylqeq5"]="金錾古钱护指",
    ["20xylqeq6"]="白蟒玉带",
    ["20xylqeq7"]="水官鱼祭佩",
    ["20xylqeq8"]="鸣驺",
    ["20xylqeq9"]="祈天寿",
    ["20yxitem1"]="芝麻元宵",
    ["20yxitem2"]="豆沙元宵",
    ["20yxitem3"]="黄桂元宵",
    ["20yxitem4"]="果仁元宵",
    ["20yxitem5"]="酒酿元宵",
    ["20zqjiaju01"]="秋霜映月榻",
    ["20zqjiaju02"]="海升明月垫",
    ["20zqjiaju03"]="明月乘风炉",
    ["20zyjiaju01"]="鬼点灯",
    ["20zyjiaju02"]="奉魂",
    ["21biwudahui01"]="荆山问鼎",
    ["21biwudahui02"]="行道凭契",
    ["21biwudahui03"]="谓我何求",
    ["21biwudahui04"]="UE旷古长青",
    ["21biwudahui05"]="罪霜天",
    ["21blanzhuobiwu01"]="藕丝步云履",
    ["21blanzhuobiwu02"]="貔貅噬火盔",
    ["21blanzhuobiwu03"]="凤翅紫金冠",
    ["21blanzhuobiwu04"]="如意金箍棒",
    ["21bqwuxuemiji"]="兵器武学秘籍",
    ["21cfitem01"]="鸡蛋",
    ["21cfitem02"]="春分礼盒",
    ["21chujiqin"]="青木",
    ["21cuilianbox1"]="淬炼小锦囊(10包)",
    ["21dritem01"]="霜木盒",
    ["21dritem02"]="信",
    ["21dritem03"]="铁钥匙",
    ["21dritem04"]="面具",
    ["21dritem05"]="信",
    ["21dritem06"]="鹤顶红",
    ["21dritemreward1"]="神秘锦囊",
    ["21duobaolihe01"]="美人如玉礼盒",
    ["21duobaolihe02"]="英姿飒爽礼盒",
    ["21duobaolihe03"]="娴淑典雅礼盒",
    ["21guoduqin"]="挽柱",
    ["21guyuweapon01"]="赤霄剑",
    ["21gybuchanglibao1"]="江湖补偿礼包",
    ["21gybuchanglibao2"]="武学补偿礼包",
    ["21gyitem01"]="犒赏礼包",
    ["21itemsxnmg01"]="十步一杀礼盒",
    ["21jianghuhaoyi"]="江湖好义礼",
    ["21jianghuzaijulibao"]="江湖再聚礼包",
    ["21labacanye"]="江湖精选残页",
    ["21labazhou"]="腊八粥",
    ["21laodongweapon01"]="东箕双剑",
    ["21ldequip01"]="清露挂珠",
    ["21ldequip02"]="十样白",
    ["21ldequip03"]="点落玉盘",
    ["21ldequip04"]="烟波白浩",
    ["21ldequip05"]="痕沾珠箔",
    ["21ldequip06"]="碧波",
    ["21ldequip07"]="赫炎",
    ["21ldequip08"]="涧肃",
    ["21ldequip09"]="凌霜",
    ["21ldjwuxuebox01"]="猗兰十章礼盒上",
    ["21ldjwuxuebox02"]="猗兰十章礼盒下",
    ["21ldjwuxuebox03"]="藏锋刀法礼盒上",
    ["21ldjwuxuebox04"]="藏锋刀法礼盒下",
    ["21ldjwuxuebox05"]="镇恶杖法礼盒上",
    ["21ldjwuxuebox06"]="镇恶杖法礼盒下",
    ["21ldjwuxuebox07"]="御龙功礼盒上",
    ["21ldjwuxuebox08"]="御龙功礼盒下",
    ["21ldjwuxuebox09"]="九天翔龙腿礼盒上",
    ["21ldjwuxuebox10"]="九天翔龙腿礼盒下",
    ["21ldsjbingqixiang"]="四季兵器箱",
    ["21lidongbiwu1"]="荆山问鼎礼盒",
    ["21lidongbiwu2"]="行道凭契礼盒",
    ["21lidongbiwu3"]="谓我何求礼盒",
    ["21lidongbiwu4"]="旷古长青礼盒",
    ["21lidongbiwu5"]="罪霜天礼盒",
    ["21maskbox1"]="观戏赠礼",
    ["21maskitem01"]="苍鹰之羽",
    ["21maskitem02"]="字画",
    ["21maskitem03"]="龙香剂墨",
    ["21maskitem04"]="美人图",
    ["21maskitem05"]="秦淮图",
    ["21maskitem06"]="画",
    ["21newyearxy"]="幸运礼包",
    ["21qfbuchanglibao"]="全服补偿礼包",
    ["21qibfjiu1"]="下了药的酒",
    ["21qixibox1"]="菘蓝礼盒",
    ["21qixibox2"]="蓼蓝礼盒",
    ["21qixiitem01"]="织女面具",
    ["21qixiitem02"]="牵牛花",
    ["21qixiitem03"]="一桶水",
    ["21qixiitem04"]="牛郎面具",
    ["21qjwuxuemiji"]="拳脚武学秘籍",
    ["21qmbuchanglibao1"]="补偿礼包",
    ["21qmitem01"]="胡刀八十一式",
    ["21qmitem02"]="洪将军的头骨",
    ["21qmitem03"]="答谢礼包",
    ["21qmitem04"]="好感大礼",
    ["21qnwuxuemiji"]="轻内武学秘籍",
    ["21qybaogelibao1"]="卿云宝阁武学礼包",
    ["21qybaogelibao2"]="卿云宝阁丹药礼包",
    ["21qybaogelibao3"]="卿云宝阁礼包",
    ["21qybuchanglibao"]="卿云补偿礼包",
    ["21sjanzhuobiwu01"]="天都君子行",
    ["21syfudai1"]="江湖春意福袋",
    ["21syfudai2"]="江湖踏春福袋",
    ["21taqinglibao"]="踏青礼包",
    ["21wjequip01"]="罪生鞭",
    ["21wjequip02"]="药王镰刀",
    ["21wjequip03"]="锦衣剑",
    ["21wjequip04"]="斗武枪",
    ["21wjequip05"]="望尘琴",
    ["21xccdjiaju1"]="寿岁隶书七言联",
    ["21xcxwfd1"]="乐行福袋",
    ["21xcxwfd2"]="守岁福袋",
    ["21xcxwfd3"]="新桃福袋",
    ["21xhlqeq1"]="红梅戒",
    ["21xhlqeq2"]="白眠链",
    ["21xhlqeq3"]="雪鹿带",
    ["21xhlqeq4"]="火石坠",
    ["21xhlqeq5"]="水寒剑",
    ["21xhlqjiaju1"]="翠竹瓶",
    ["21xhlqjiaju2"]="青松砚",
    ["21xhlqjiaju3"]="虎皮大椅",
    ["21xhlqjiaju4"]="乌巷冬梅图",
    ["21xiaohanwp1"]="冰霜梅花",
    ["21xiaohanwp2"]="冰雪梅花酒",
    ["21xiaohanwp3"]="映月护手",
    ["21xiaohanwp4"]="糖炒栗子",
    ["21xiaohanwp5"]="大雁",
    ["21yunyinglibao1"]="江湖逐梦礼",
    ["21yunyinglibao2"]="盛唐星服箱",
    ["21yunyinglibao3"]="盛唐隐武卷",
    ["21yunyinlb1"]="梦之殇礼",
    ["21yunyinlb2"]="梦之美新春礼",
    ["21yxyeq1"]="风见君笑",
    ["21yxyfood1"]="玲珑千丝包",
    ["21yxyfood2"]="玉雪滚圆糕",
    ["21yxyjiaju1"]="香牵圆角凳",
    ["21zhounianqing01"]="鎏金跃龙鼎",
    ["21zhounianqing02"]="碧石飞凤镜",
    ["21zhounianqing03"]="达摩像",
    ["21zhounianqing04"]="清明上河图",
    ["21zhounianqing05"]="莲香荷绽垫",
    ["21zhulijianghuli"]="助力江湖礼",
    ["21zjfllb1"]="宅家福利礼包",
    ["21zjfllb1buchang"]="宅家福利礼包",
    ["21znqbox1"]="资源礼包",
    ["21znqchenghao"]="戍卫中原称号",
    ["21znqitem01"]="松木牌",
    ["21znqitem02"]="红松令",
    ["21zqnequip01"]="龙泉盔甲",
    ["21zqnequip02"]="龙泉丝带",
    ["21zqnequip03"]="龙泉指环",
    ["21zqnequip04"]="龙泉踏靴",
    ["21zsitem01"]="铁锹",
    ["21zsitem02"]="油松树苗",
    ["21zsitem03"]="红枫树苗",
    ["21zsitem04"]="梧桐树苗",
    ["21zsitem05"]="一桶水",
    ["21zsitem06"]="盘龙木",
    ["21zslibao1"]="新生礼盒",
    ["21zslibao2"]="善果礼盒",
    ["21zslibao3"]="善缘包裹",
    ["21zslibao4"]="善因包裹",
    ["21zslibao5"]="善心包裹",
    ["21zyjequip01"]="目连之悲",
    ["21zyjequip02"]="阴云晦日",
    ["21zyjequip03"]="照水之行",
    ["21zyjequip04"]="无言之寂",
    ["21zyjjiaju01"]="孟婆像",
    ["21zyjjiaju02"]="腐鬼噬恶图",
    ["21zyjjiaju03"]="封灵鼎",
    ["21zyjjiaju04"]="炼尸炉",
    ["2209jhsynewweapon1"]="如意棒",
    ["22anniversarybox"]="资源礼包",
    ["22anniversaryjj01"]="紫檀八仙桌",
    ["22anniversaryjj02"]="朱漆雕金椅",
    ["22anniversaryjj03"]="墨松石素屏",
    ["22anniversaryjj04"]="群青珐琅鼎",
    ["22anniversarytx"]="乱世枭雄称号",
    ["22anniversaryzb01"]="霜日盔",
    ["22anniversaryzb02"]="战离靴",
    ["22anniversaryzb03"]="孤城戒",
    ["22anniversaryzb04"]="望归甲",
    ["22anniversaryzb05"]="殊途坠",
    ["22backcolordanlb"]="彩蛋礼包",
    ["22backgiftcy"]="残页礼包",
    ["22backgifthg1"]="回归一天礼包",
    ["22backgifthg2"]="回归两天礼包",
    ["22backgifthg3"]="回归三天礼包",
    ["22backgifthg4"]="回归四天礼包",
    ["22backgifthg5"]="回归五天礼包",
    ["22backgifthg6"]="回归六天礼包",
    ["22backgifthg7"]="回归七天礼包",
    ["22backgiftmj"]="名酒礼包",
    ["22biwudahui01"]="君子世无双",
    ["22biwudahui02"]="陌上人如玉",
    ["22biwudahui03"]="飒沓如流星",
    ["22biwudahui04"]="粉莲挂星月",
    ["22biwudahui05"]="了然正气身",
    ["22biwudahui06"]="灼艾焚须玦",
    ["22biwudahui07"]="青鸢逐梦环",
    ["22congratulationsxn"]="恭贺新春称号",
    ["22cxanzhuobiwu1"]="君子世无双礼盒",
    ["22cxanzhuobiwu2"]="陌上人如玉礼盒",
    ["22cxanzhuobiwu3"]="飒沓如流星礼盒",
    ["22cxanzhuobiwu4"]="粉莲挂星月礼盒",
    ["22cxanzhuobiwu5"]="了然正气身礼盒",
    ["22cxanzhuobiwu6"]="灼艾焚须玦礼盒",
    ["22cxanzhuobiwu7"]="青鸢逐梦环礼盒",
    ["22duobaolihe01"]="凌霜飘逸礼盒",
    ["22duobaolihe02"]="傲雪凌霜礼盒",
    ["22dwnewweapon1"]="地腊",
    ["22dwnewweapon2"]="龙纹舟戒",
    ["22dwnewweapon3"]="长命缕",
    ["22dwnewweapon4"]="菖蒲带",
    ["22dwnewweapon5"]="五色线袍",
    ["22dwnewweaponlb"]="端午装备礼包",
    ["22fengdumoney1"]="一袋铜钱",
    ["22fengdumoney2"]="一包铜钱",
    ["22fengdumoney3"]="一盒铜钱",
    ["22fukutoken"]="府库令",
    ["22gjll3jitem01"]="石料",
    ["22gjll3jitem02"]="虎蟾",
    ["22gjll3jitem03"]="泉鱼",
    ["22gjll3jitem04"]="丹果",
    ["22gjll3jitem05"]="浮木",
    ["22jianghureelbox"]="江湖续卷礼盒",
    ["22jiaren01box2g"]="干草人偶礼盒",
    ["22menpaireelbox"]="门派续卷礼盒",
    ["22moneybox1w"]="一盒碎银",
    ["22moneybox5w"]="一箱碎银",
    ["22newyearboard"]="新岁牌",
    ["22newyearboardbox"]="武学残篇礼盒",
    ["22qftx01item01"]="荷包",
    ["22qftx01item02"]="钱袋",
    ["22qixijieTX"]="巧夺天工称号",
    ["22qjjq1Baritem01"]="荷囊",
    ["22qjjq1Baritem02"]="香蕈",
    ["22qjjq1Baritem03"]="紫藤花",
    ["22qjjq1Baritem04"]="苗舒的竹篓",
    ["22qjjq1Baritem05"]="一篓蛇鼠",
    ["22qjll4item01"]="青石板",
    ["22qjll4item02"]="鱼篓",
    ["22qjll4item03"]="腐木",
    ["22qjll4item04"]="货物",
    ["22qjll4item05"]="乌果",
    ["22qjll5item01"]="一筐铁矿",
    ["22qjll5item02"]="一筐煤饼",
    ["22qjll5item03"]="一筐面饼",
    ["22qjll5item04"]="流民名册",
    ["22qjll5item05"]="药汤",
    ["22qjll5item06"]="药粉",
    ["22qjll5item07"]="一袋银钱",
    ["22qjll5item08"]="置阱图",
    ["22qjll5item09"]="一筐果子",
    ["22qjll5item10"]="竹子堆",
    ["22qjll7-8item01"]="汤药",
    ["22qjll7-8item02"]="密信",
    ["22qjll7-8item03"]="谷中集录",
    ["22qjll7-8item04"]="布阵图",
    ["22qjll7-8item05"]="铜制令牌",
    ["22qjll7-8item06"]="置阵图",
    ["22qjll7-8item07"]="残余药材",
    ["22qjll7-8item08"]="一筐毒药",
    ["22qjll7-8item09"]="易容面具",
    ["22qjll7-8item10"]="白罗伞",
    ["22qjquanjqBar01"]="缎扇",
    ["22qjqzitem01"]="书信",
    ["22qjtuijqBar01"]="豁口刀",
    ["22qjtuijqBar02"]="短刀",
    ["22qjzhijqBar01"]="一篮桑果",
    ["22qmitem01"]="胡刀八十一式",
    ["22qmitem02"]="洪将军的头骨",
    ["22qmitem03"]="答谢礼包",
    ["22qmitem04"]="好感大礼",
    ["22quanreelbox"]="续卷礼盒",
    ["22qxfenshenfu"]="分身符(2张)",
    ["22qxitem01"]="红绸包裹",
    ["22qxitem02"]="针包",
    ["22qxitem03"]="青绸布",
    ["22qxitem04"]="红丝线",
    ["22qxitem05"]="天女图",
    ["22qxitem06"]="旧银丝",
    ["22qxitem07"]="新银丝",
    ["22qxitem08"]="薄纱",
    ["22qxnewweapon1"]="星河",
    ["22qxnewweapon2"]="公卿剑",
    ["22qxnewweapon3"]="玉盘双星",
    ["22qxnewweapon4"]="夜上月",
    ["22qxnewweapon5"]="星拱",
    ["22qxnewweapon6"]="相思鹊",
    ["22qxnewweapon7"]="芊云弄巧",
    ["22sharelibao"]="分享礼包",
    ["22springdiegoldzb1"]="春分装备礼包",
    ["22springnewzb1"]="暮春链",
    ["22springnewzb2"]="昼夜均",
    ["22springnewzb3"]="春寒坠",
    ["22springnewzb4"]="寒暑平",
    ["22springnewzb5"]="迎风冠",
    ["22tfdj5iem01"]="野猪",
    ["22tfjql2item01"]="糖人",
    ["22tigerydai"]="兽君带",
    ["22tigeryjie"]="大虫戒",
    ["22tigeryku"]="山王裤",
    ["22tigerylian"]="织纹虎链",
    ["22tigerymao"]="吊睛白额",
    ["22tigerypao"]="山君袍",
    ["22tigerywepon1"]="虎锋",
    ["22tigerywepon2"]="虎眈",
    ["22tigerywepon3"]="虎踞",
    ["22tigerywepon4"]="虎翼",
    ["22tigerywepon5"]="虎斗",
    ["22tigerywepon6"]="啸虎",
    ["22tigerywepon7"]="疾虎",
    ["22tigeryxue"]="斑子靴",
    ["22xctr01"]="糖人(鼠)",
    ["22xctr02"]="糖人(牛)",
    ["22xctr03"]="糖人(虎)",
    ["22xctr04"]="糖人(兔)",
    ["22xctr05"]="糖人(龙)",
    ["22xctr06"]="糖人(蛇)",
    ["22xctr07"]="糖人(马)",
    ["22xctr08"]="糖人(羊)",
    ["22xctr09"]="糖人(猴)",
    ["22xctr10"]="糖人(鸡)",
    ["22xctr11"]="糖人(狗)",
    ["22xctr12"]="糖人(猪)",
    ["22xcxc001"]="年糕",
    ["22xcxc002"]="春卷",
    ["22xcxc003"]="粘豆包",
    ["22xcxc004"]="饺子",
    ["22xcxc005"]="金丝翅肚羹",
    ["22xcxc006"]="糖醋鲤鱼",
    ["22xcxc007"]="银耳莲子羹",
    ["22xcxc008"]="馄饨",
    ["22xinshengiftbox"]="心神礼盒",
    ["22zftx01item01"]="青玉坠",
    ["22zhitx01item01"]="药膏",
    ["22zhuatx01item01"]="兔子",
    ["22zhuatx01item02"]="花鹿",
    ["22zncaiegg01"]="铁锅",
    ["22zncaiegg02"]="星相伴",
    ["22zncaiegg03"]="月光光",
    ["22zncaiegg04"]="风紧扯呼",
    ["22znythrw01"]="书籍",
    ["22znythrw02"]="书籍",
    ["22znythrw03"]="书籍",
    ["22znythrw04"]="书籍",
    ["22znythrw05"]="书籍",
    ["22zqhdjl01"]="无名剑客手札",
    ["22zqhdjl02"]="豆沙月饼",
    ["22zqhdjl03"]="五仁月饼",
    ["22zqhdjl04"]="莲蓉月饼",
    ["22zyfestivaljj01"]="暗香绕月",
    ["22zyitem01"]="绣画",
    ["22zyitem02"]="一桶水",
    ["23dwjqwp01"]="钱袋",
    ["23dwjqwp02"]="咸蛋粽子",
    ["23dwjqwp03"]="布包裹",
    ["23dwjqwp04"]="咸鸭蛋",
    ["23dwjqwp05"]="灰毛鸭",
    ["23dwjqwp06"]="红豆粽子",
    ["23dwjqwp07"]="一袋豆子",
    ["23dwjqwp08"]="米酿",
    ["23dwjqwp09"]="雄黄酒",
    ["23dwjqwp10"]="蜜枣粽子",
    ["23dwjqwp11"]="蟾蜍",
    ["23dwjqwp12"]="大蟾蜍",
    ["23dwjqwp13"]="石块",
    ["23dwjqwp14"]="蜜枣",
    ["23dwjqwp15"]="金蟾蜍",
    ["23dwjqwp16"]="雄黄",
    ["23dwjqwp17"]="酒香鸭",
    ["23dwjqwp18"]="腰带",
    ["23dwjqwp19"]="陶罐",
    ["23dwjqwp20"]="鸭子",
    ["23dwjqwp21"]="老酒",
    ["23dwjqwp22"]="菜来粽子",
    ["23dwjqwp23"]="戒指",
    ["23dwjqwp24"]="玉佩",
    ["23dwjqwp25"]="软镯",
    ["23jqjs6item01"]="典籍抄本",
    ["23jqjs6item02"]="一罐蜂蜜",
    ["23qxjlCH"]="红尘鹊仙称号",
    ["23qxrwwp01"]="绿水秋波菊",
    ["23qxrwwp02"]="烟花",
    ["23qxrwwp03"]="段王爷的信",
    ["23qxrwwp04"]="织蓝钱袋",
    ["23qxrwwp05"]="白狐狸面具",
    ["23qxrwwp06"]="浆糊",
    ["23qxrwwp07"]="兔子河灯",
    ["23qxrwwp08"]="钱袋",
    ["23yuanxiaojieTX"]="万家灯火称号",
    ["23zhijql3item"]="半块玉佩",
    ["23znqjiaju01"]="雾里观山案",
    ["23znqjiaju02"]="财宝天王像",
    ["23znqjiaju03"]="露水菡萏屏",
    ["23znqjiaju04"]="关公擒将图",
    ["23znqjlCH"]="天纵之才称号",
    ["23znqrwwp01"]="纸条",
    ["23znqrwwp02"]="纸条",
    ["23znqrwwp03"]="纸条",
    ["23znqrwwp04"]="纸条",
    ["23znqrwwp05"]="纸条",
    ["23znqrwwp06"]="纸条",
    ["23znqrwwp07"]="纸条",
    ["23znqrwwp08"]="纸条",
    ["23znqrwwp09"]="纸条",
    ["23znqrwwp10"]="纸条",
    ["23znqrwwp11"]="纸条",
    ["23znqrwwp12"]="纸条",
    ["23znqrwwp13"]="纸条",
    ["23znqrwwp14"]="纸条",
    ["23znqrwwp15"]="纸条",
    ["23znqrwwp16"]="纸条",
    ["23znqrwwp17"]="信件",
    ["23znqrwwp18"]="信件",
    ["23znqrwwp19"]="武学精要",
    ["23znqrwwp20"]="红松木盒",
    ["23zqweapon01"]="月饼",
    ["23zqweapon02"]="鹤唳",
    ["23zqweapon03"]="驱云",
    ["23zqweapon04"]="杀破狼",
    ["23zqweapon05"]="斫月斧",
    ["23zqweapon06"]="云天蟾光",
    ["23zqweapon07"]="扑朔双兔",
    ["23zyjlCH"]="邪不犯正称号",
    ["23zyrwitem01"]="银镯子",
    ["23zyrwitem02"]="灵蛇丹",
    ["23zyrwitem03"]="银镯子",
    ["23zyrwitem04"]="钥匙",
    ["24cfweapon01"]="武陵音",
    ["24cfweapon02"]="春芽",
    ["24cfweapon03"]="缠风藤",
    ["24dwjqwp01"]="白玉腰坠",
    ["24maskequip01"]="暗度",
    ["24maskequip02"]="斗衡胫甲",
    ["24maskequip03"]="隐刃靴",
    ["24maskequip04"]="神臂弩",
    ["24maskitem01"]="信件",
    ["24maskitem02"]="铁棘轮",
    ["24maskitem03"]="包袱",
    ["24threespcls"]="一盒饰品材料",
    ["24votenpcjl01"]="镇国宝剑碎片",
    ["24votenpcjl02"]="龙渊的书信",
    ["24votenpcjl03"]="剑温书的答谢",
    ["24votenpcjl04"]="允慕雁的答谢",
    ["24xcjqweapon01"]="春水衫",
    ["24xcjqweapon02"]="百福镯",
    ["24xcjqweapon03"]="花胜冠",
    ["24xcjqweapon04"]="春山苍",
    ["24xcjqweapon05"]="踏春风",
    ["24xcjqweapon06"]="春晖丝",
    ["24xcjqweapon07"]="祈和安",
    ["24znqrwwp01"]="密函",
    ["24znqrwwp02"]="待改密函",
    ["24znqrwwp03"]="改后密函",
    ["24znqrwwp04"]="秘籍",
    ["24znqrwwp05"]="画纸",
    ["24znqrwwp06"]="超级绝世秘籍",
    ["24znqrwwp07"]="黄金鱼干",
    ["24znqrwwp08"]="爬行宝箱",
    ["24zqweapon01"]="菩提念珠",
    ["24zqweapon02"]="七宝袈裟",
    ["24zqweapon03"]="五斗冠",
    ["24zqweapon04"]="混元衫",
    ["24zqweapon05"]="蕴金斗笠",
    ["24zqweapon06"]="蕴金蓑衣",
    ["24zqweapon07"]="辟毒玉葫芦",
    ["25_1votenpcjl01"]="飞贼的答谢",
    ["25_1votenpcjl02"]="李诗仙的答谢",
    ["25_1votenpcjl0201"]="欲上青天揽明月",
    ["25_1votenpcjl0202"]="玉碗盛来琥珀光",
    ["25_1votenpcjl0203"]="千金散尽还复来",
    ["25_1votenpcjl0204"]="三山半落青山外",
    ["25bosstz1"]="三英扬名礼",
    ["25bosstz2"]="三英江湖礼",
    ["25cfequip01"]="昼夜衡",
    ["25cfequip02"]="青阳笠",
    ["25cfequip03"]="震木符",
    ["25dwhome01"]="照夜白图",
    ["25dwhome02"]="菖蒲瓶",
    ["25dwhome03"]="青筠案",
    ["25dwhome04"]="灸草柜",
    ["25dwhome05"]="百舸竞渡像",
    ["25maskequip01"]="担山褂",
    ["25maskequip02"]="盘龙腰甲",
    ["25maskequip03"]="飞燕屐",
    ["25maskequip04"]="飞燕索",
    ["25maskequip05"]="玑衡甲",
    ["25maskequip06"]="阵枢袍",
    ["25maskequip07"]="步罡履",
    ["25maskequip08"]="破阵护",
    ["25maskitem01"]="金箔",
    ["25maskitem02"]="铁枢轴",
    ["25maskitem03"]="信件",
    ["25maskitem04"]="枢机扣",
    ["25maskitem05"]="鲁班木",
    ["25maskitem06"]="无扣盒",
    ["25qxhome01"]="玉青竹",
    ["25qxhome02"]="蝶恋花",
    ["25qxhome03"]="比翼双飞像",
    ["25qxhome04"]="终相会",
    ["25qxhome05"]="长相守",
    ["25qxhome06"]="共白头",
    ["25votenpcjl01"]="崖壁拓墨",
    ["25votenpcjl02"]="随心锦囊",
    ["25znqequip01"]="百虑销",
    ["25znqequip02"]="白狸耳",
    ["25znqequip03"]="天下剑",
    ["25znqhome01"]="E青龙乘云",
    ["25znqhome02"]="S青龙玉雕",
    ["25znqhome03"]="万籁静",
    ["25znqmask"]="青龙鳞",
    ["25znqrwwp01"]="花型面具",
    ["25znqrwwp02"]="擀面杖",
    ["25znqrwwp03"]="靴子",
    ["25znqrwwp04"]="密函",
    ["25znqrwwp05"]="肉骨头",
    ["25znqrwwp06"]="雕像",
    ["25zqequip01"]="栖云甲",
    ["25zqequip02"]="望舒坠",
    ["25zqequip03"]="隐星帽",
    ["26bdghome01"]="青纱蚊帱",
    ["26bdghome02"]="鎏金芸香樟脑盒",
    ["26blequip01"]="引魂剑",
    ["26blequip02"]="渡厄刀",
    ["26blequip03"]="引渡杖",
    ["26blequip04"]="缚魄索",
    ["26blequip05"]="夺魄钉",
    ["26blequip06"]="清夜笛",
    ["26blequip07"]="素魂冠",
    ["26blequip08"]="寒露衣",
    ["26blequip09"]="幽灯裤",
    ["26blequip10"]="踏阴履",
    ["26blequip11"]="白露魂灯",
    ["26blhome01"]="引魂灯架",
    ["26blhome02"]="白露供案",
    ["26blhome03"]="冥河纸屏",
    ["26blhome04"]="盂兰香炉",
    ["26cjfbjiaju01"]="竹编岁盘",
    ["26cjfbjiaju02"]="吉庆有余柜",
    ["26cjfbjiaju03"]="鎏金瑞兽炉",
    ["26cjfbjiaju04"]="鹏程万里图",
    ["26cjfbjiaju05"]="万象升平金玉屏",
    ["26cjhdjiaju01"]="撼山罗汉像",
    ["26cjhdjiaju02"]="盘龙镇岳架",
    ["26cjhdjiaju03"]="千机隐锋匣",
    ["26cjhdjiaju04"]="寒芒衔梅",
    ["26cjmask"]="白虎牙",
    ["26dyequip01"]="问月冠",
    ["26dyequip02"]="囚楼氅",
    ["26dyequip03"]="衔山裤",
    ["26dyequip04"]="坠星履",
    ["26dyequip05"]="千握",
    ["26dyequip06"]="双婢珮",
    ["26dyequip07"]="阶前血",
    ["26dyequip08"]="百丈戒",
    ["26dyequip09"]="空名锁",
    ["26gqjiaju01"]="松风解愠",
    ["26gqjiaju02"]="青玉引鹤",
    ["26gqjiaju03"]="蟠龙托月",
    ["26gqjiaju04"]="枫红落",
    ["26maskequip5"]="E金丝凌云杖",
    ["26maskequip6"]="E汉白玉竹笛",
    ["26maskequip7"]="E玄铁寒绒铠",
    ["26maskequip8"]="E铁鳞踏雪靴",
    ["26maskitem1"]="竹扇",
    ["26maskitem2"]="竹笠",
    ["26maskitem3"]="竹蓑",
    ["26maskitem4"]="竹灯",
    ["26moyingtz1"]="破妄御敌礼",
    ["26moyingtz2"]="明锋酬勋礼",
    ["26myequip01"]="何歧的盘算",
    ["26myequip02"]="义庄烛烬",
    ["26myequip03"]="蝶翼金铃",
    ["26qfhome01"]="龙脊刀架",
    ["26qfhome02"]="霜林敛锋柜",
    ["26qfhome03"]="游龙盘云架",
    ["26qfhome04"]="清风藏影匣",
    ["26qmequip01"]="衔哀戒",
    ["26qmequip02"]="烟青冠",
    ["26qmequip03"]="寻春履",
    ["26qmequip04"]="青笠",
    ["26qzwxth11"]="见微寻踪袋",
    ["26votenpcjl01"]="燕纹荷包",
    ["26votenpcjl02"]="朱红荷包",
    ["26znqmask"]="灵猴的书",
    ["26zqequip01"]="问天阶",
    ["26zqequip02"]="醉挑灯",
    ["26zqequip03"]="雁不回",
    ["26zqequip04"]="海棠醉",
    ["26zqequip05"]="断水流",
    ["26zqequip06"]="月满西楼",
    ["26zqequip07"]="渊底龙",
    ["26zqequip08"]="扇底藏风",
    ["26zqequip09"]="松间照月",
    ["26zqequip10"]="灯下黑",
    ["3ytqgift1"]="三月踏青礼",
    ["4399buchang1"]="补偿礼盒",
    ["4399dujia1"]="4399新手礼包",
    ["4399dujia2"]="4399独家礼包",
    ["4399dujia3"]="4399暑期新手礼包",
    ["4399dujia4"]="4399暑期礼包",
    ["4399dujia5"]="4399独家定制礼包",
    ["4399dujia6"]="4399分享礼包",
    ["4399dujia7"]="4399签到礼包",
    ["4399gift001"]="新春贺岁礼",
    ["4399gift002"]="江湖游乐礼",
    ["4399gift003"]="江湖喜乐礼",
    ["4399gift004"]="五一江湖礼",
    ["4399gift005"]="江湖五月礼",
    ["4399gift006"]="江湖疯乐礼包",
    ["4399gift007"]="江湖十月礼包",
    ["4399gift008"]="三月礼包",
    ["4399gift009"]="江湖六月礼",
    ["4399gift010"]="周年论坛礼",
    ["4399gift011"]="周年游乐礼",
    ["4399gift012"]="周年狂欢礼",
    ["4399gift013"]="发奋勤学礼",
    ["4399gift014"]="书声琅琅礼",
    ["4399gift015"]="江湖十二月礼",
    ["4399gift016"]="双旦暖心礼",
    ["4399gift017"]="江湖畅玩礼",
    ["4399guoqinjielibao1"]="国庆豪华礼",
    ["4399jiaoshijielibao1"]="感恩教师礼",
    ["4399kaixuelibao1"]="开学大礼包",
    ["4399qiandao1"]="勤修苦练礼盒",
    ["4399qiandao10"]="持之以恒礼盒",
    ["4399qiandao11"]="登堂入室礼盒",
    ["4399qiandao12"]="出类拔萃礼盒",
    ["4399qiandao13"]="融会贯通礼盒",
    ["4399qiandao2"]="孜孜不倦礼盒",
    ["4399qiandao3"]="初入江湖礼盒",
    ["4399qiandao4"]="初窥门径礼盒",
    ["4399qiandao5"]="已有小成礼盒",
    ["4399qiandao6"]="驾轻就熟礼盒",
    ["4399qiandao7"]="青出于蓝礼盒",
    ["4399qiandao8"]="融会贯通礼盒",
    ["4399qiandao9"]="残页宝箱",
    ["4399summer1"]="4399暑期新手礼包",
    ["4399summer2"]="4399暑期独家礼包",
    ["4399summer3"]="4399暑期特权礼包",
    ["4399summer4"]="江湖酷暑礼",
    ["4qidrequip"]="星耀存华",
    ["4qidritem1"]="雪花清",
    ["4qidritem2"]="秋江涩",
    ["4qidritem3"]="雨伞",
    ["4qidritem4"]="手帕",
    ["4qidritem5"]="木签",
    ["77letterbox1"]="七夕缘起礼盒",
    ["77letterbox2"]="七夕结缘礼盒",
    ["77letterbox3"]="七夕情缘礼盒",
    ["77letterbox4"]="七夕缘定礼盒",
    ["77letterbox5"]="七夕诚挚礼盒",
    ["77lights1"]="七夕彩灯",
    ["77loveletter"]="七夕情书",
    ["8yuegift100"]="江湖浓情礼",
    ["8yuegift101"]="江湖幽情礼",
    ["8yuegift102"]="关注感恩礼",
    ["8yuegift103"]="七夕名士礼",
    ["9yuegift001"]="诚意礼包",
    ["9yuegift002"]="程门立雪",
    ["9yuegift003"]="韦编三绝",
    ["9yuegift004"]="曾子避席",
    ["9yuegift005"]="圯上受书",
    ["9yuegift006"]="金秋进学礼",
    ["9yuegift007"]="九月鹰飞礼",
    ["9yuegift008"]="中秋浓情礼",
    ["9yuegift009"]="国庆呈祥礼",
    ["9yuegift010"]="月饼礼盒",
    ["9yuegift011"]="宫廷月饼礼盒",
    ["9yuegift012"]="江湖中秋礼",
    ["9yuegift013"]="中秋名士礼",
    ["9yuegift014"]="中秋如意礼",
    ["9yuegift015"]="更新心意礼",
    ["AblationMoonbeamcanye"]="盈消蚀戕残页",
    ["AdvantageCowEnemycanye"]="以势怯敌残页",
    ["AdvantageCowEnemycanyebox1"]="以势怯敌残页宝箱",
    ["AliothGuardiancanye"]="玉衡抱一残页",
    ["AllDirectionscanye"]="大道通衢残页",
    ["AllThingSpringRisecanye"]="万物自生残页",
    ["AllWrongRepaidcanye"]="有怨必报残页",
    ["AzoicHook1"]="无生钩残篇之一",
    ["AzoicHook2"]="无生钩残篇之二",
    ["AzoicHook3"]="无生钩残篇之三",
    ["AzoicHook4"]="无生钩残篇之四",
    ["AzoicHook5"]="无生钩残篇之五",
    ["BeIntoxicationcanye"]="引仙入魂残页",
    ["BigDipperSowrdVII1"]="北斗七式残篇之一",
    ["BigDipperSowrdVII2"]="北斗七式残篇之二",
    ["BigDipperSowrdVII3"]="北斗七式残篇之三",
    ["BigDipperSowrdVII4"]="北斗七式残篇之四",
    ["BigDipperSowrdVII5"]="北斗七式残篇之五",
    ["BlazeRebirthcanye"]="焚厄复我残页",
    ["BoldAndUncaringcanye"]="一无忌惮残页",
    ["BoldAndUncaringcanyebox1"]="一无忌惮残页宝箱",
    ["BoltCommandCoreBoostcanye"]="驱霆通身残页",
    ["BothAdvanceRetreatcanye"]="纵横两可残页",
    ["BreakSandAndArmy1"]="催沙破军掌残篇之一",
    ["BreakSandAndArmy2"]="催沙破军掌残篇之二",
    ["BreakSandAndArmy3"]="催沙破军掌残篇之三",
    ["BreakSandAndArmy4"]="催沙破军掌残篇之四",
    ["BreakSandAndArmy5"]="催沙破军掌残篇之五",
    ["BrightPureHeartcanye"]="纵心皓然残页",
    ["BurnDownlswd1"]="烬灭剑法残篇之一",
    ["BurnDownlswd2"]="烬灭剑法残篇之二",
    ["BurnDownlswd3"]="烬灭剑法残篇之三",
    ["BurnDownlswd4"]="烬灭剑法残篇之四",
    ["BurnDownlswd5"]="烬灭剑法残篇之五",
    ["CentipedePoisoncanye"]="仙蜈赐缘残页",
    ["ChallengewuqiA0101"]="长剑",
    ["ChallengewuqiA0102"]="短剑",
    ["ChallengewuqiA0103"]="细剑",
    ["ChallengewuqiA0104"]="长刀",
    ["ChallengewuqiA0105"]="短刀",
    ["ChallengewuqiA0106"]="板斧",
    ["ChallengewuqiA0107"]="长棍",
    ["ChallengewuqiA0108"]="长枪",
    ["ChallengewuqiA0109"]="长鞭",
    ["ChallengewuqiA0110"]="对剑",
    ["ChallengewuqiA0111"]="木琴",
    ["ChallengewuqiA0112"]="铜箭",
    ["ChallengewuqiA0201"]="长剑",
    ["ChallengewuqiA0202"]="短剑",
    ["ChallengewuqiA0203"]="细剑",
    ["ChallengewuqiA0204"]="长刀",
    ["ChallengewuqiA0205"]="短刀",
    ["ChallengewuqiA0206"]="板斧",
    ["ChallengewuqiA0207"]="长棍",
    ["ChallengewuqiA0208"]="长枪",
    ["ChallengewuqiA0209"]="长鞭",
    ["ChallengewuqiA0210"]="对剑",
    ["ChallengewuqiA0211"]="木琴",
    ["ChallengewuqiA0212"]="铜箭",
    ["ChallengewuqiA0301"]="长剑",
    ["ChallengewuqiA0302"]="短剑",
    ["ChallengewuqiA0303"]="细剑",
    ["ChallengewuqiA0304"]="长刀",
    ["ChallengewuqiA0305"]="短刀",
    ["ChallengewuqiA0306"]="板斧",
    ["ChallengewuqiA0307"]="长棍",
    ["ChallengewuqiA0308"]="长枪",
    ["ChallengewuqiA0309"]="长鞭",
    ["ChallengewuqiA0310"]="对剑",
    ["ChallengewuqiA0311"]="木琴",
    ["ChallengewuqiA0312"]="铜箭",
    ["ClearRippleGripWood1"]="清涟揽木手残篇之一",
    ["ClearRippleGripWood2"]="清涟揽木手残篇之二",
    ["ClearRippleGripWood3"]="清涟揽木手残篇之三",
    ["ClearRippleGripWood4"]="清涟揽木手残篇之四",
    ["ClearRippleGripWoodbox1"]="清涟揽木手",
    ["CraneDancingBlowcanye"]="玄鹤舞风残页",
    ["CraneReturnAncestorcanye"]="灵鹤归宗残页",
    ["CraneThroughCloudcanye"]="玄鹤穿云残页",
    ["DaybreakerPunch1"]="贯日拳法残篇之一",
    ["DaybreakerPunch2"]="贯日拳法残篇之二",
    ["DaybreakerPunch3"]="贯日拳法残篇之三",
    ["DaybreakerPunch4"]="贯日拳法残篇之四",
    ["DaybreakerPunch5"]="贯日拳法残篇之五",
    ["DecayBodySoulcanye"]="形神俱腐残页",
    ["DecreedFatecanye"]="天命有归残页",
    ["DeepStreamSinkWoodcanye"]="伏流沉木残页",
    ["DeepStreamSinkWoodcanyebox1"]="伏流沉木残页宝箱",
    ["DefyingDeath1"]="何惧死残篇之一",
    ["DefyingDeath2"]="何惧死残篇之二",
    ["DefyingDeath3"]="何惧死残篇之三",
    ["DefyingDeath4"]="何惧死残篇之四",
    ["DefyingDeath5"]="何惧死残篇之五",
    ["DefyingDeathbox1"]="何惧死",
    ["DestinedAdversitycanye"]="命有此厄残页",
    ["DevouringRainbowcanye"]="气吞虹蛻残页",
    ["DieLiveCapriciouscanye"]="死生无常残页",
    ["DirectionsCircularcanye"]="八方循复残页",
    ["DragonBranchWatercanye"]="虬枝破水残页",
    ["DragonBranchWatercanyebox1"]="虬枝破水残页宝箱",
    ["DragonDivingSeacanye"]="强龙入海残页",
    ["DragonShakeEarthcanye"]="龙荡山河残页",
    ["DrawCircleCreateJailcanye"]="画地成牢残页",
    ["DrunkDragonSubdue1"]="笑醉御龙拳残篇之一",
    ["DrunkDragonSubdue2"]="笑醉御龙拳残篇之二",
    ["DrunkDragonSubdue3"]="笑醉御龙拳残篇之三",
    ["DrunkDragonSubdue4"]="笑醉御龙拳残篇之四",
    ["DrunkDragonSubdue5"]="笑醉御龙拳残篇之五",
    ["DrunkFlipSky1"]="大醉掀天掌残篇之一",
    ["DrunkFlipSky2"]="大醉掀天掌残篇之二",
    ["DrunkFlipSky3"]="大醉掀天掌残篇之三",
    ["DrunkFlipSky4"]="大醉掀天掌残篇之四",
    ["DrunkFlipSky5"]="大醉掀天掌残篇之五",
    ["DrunkenStrikeSkycanye"]="醉打乾坤残页",
    ["DrunkenStuporcanye"]="一醉销愁残页",
    ["DubheAgainstEnemycanye"]="魁星御敌残页",
    ["EarthboundSoulcanye"]="缚灵于地残页",
    ["EarthlyRealmEightTunes1"]="红尘八音残篇之一",
    ["EarthlyRealmEightTunes2"]="红尘八音残篇之二",
    ["EarthlyRealmEightTunes3"]="红尘八音残篇之三",
    ["EarthlyRealmEightTunes4"]="红尘八音残篇之四",
    ["EarthlyRealmEightTunes5"]="红尘八音残篇之五",
    ["EarthlyRealmEightTunesbox1"]="红尘八音",
    ["EightTrialBreakHeartcanye"]="八苦摧心残页",
    ["EnemyWeakWeStrongcanye"]="彼竭我盈残页",
    ["EnterFormationSong1"]="入阵曲残篇之一",
    ["EnterFormationSong2"]="入阵曲残篇之二",
    ["EnterFormationSong3"]="入阵曲残篇之三",
    ["EnterFormationSong4"]="入阵曲残篇之四",
    ["EnterFormationSong5"]="入阵曲残篇之五",
    ["EnthralledGoldDreamcanye"]="心醉黄粱残页",
    ["FateSingleStrokecanye"]="一判生死残页",
    ["FearlessBattle1"]="无惧战残篇之一",
    ["FearlessBattle2"]="无惧战残篇之二",
    ["FearlessBattle3"]="无惧战残篇之三",
    ["FearlessBattle4"]="无惧战残篇之四",
    ["FearlessBattle5"]="无惧战残篇之五",
    ["FearlessBattlebox1"]="无惧战",
    ["FleePainCagecanye"]="渡恶清神残页",
    ["FlyAshLifecanye"]="浮尘生相残页",
    ["FrostFreezeBodycanye"]="玄冰塑身残页",
    ["FrostyAutumnChillsLandcanye"]="霜秋寒千里残页",
    ["GlowingFlamescanye"]="浴火生辉残页",
    ["GrantAuspiciousTimecanye"]="上得天时残页",
    ["GrapHeartTenThunder1"]="掌心十雷残篇之一",
    ["GrapHeartTenThunder2"]="掌心十雷残篇之二",
    ["GrapHeartTenThunder3"]="掌心十雷残篇之三",
    ["GrapHeartTenThunder4"]="掌心十雷残篇之四",
    ["GrapHeartTenThunder5"]="掌心十雷残篇之五",
    ["HeavenReversalFinger1"]="倒转天罡指法残篇之一",
    ["HeavenReversalFinger2"]="倒转天罡指法残篇之二",
    ["HeavenReversalFinger3"]="倒转天罡指法残篇之三",
    ["HeavenReversalFinger4"]="倒转天罡指法残篇之四",
    ["HeavenReversalFinger5"]="倒转天罡指法残篇之五",
    ["HideShadowcanye"]="藏形匿影残页",
    ["HoldYinSecrecycanye"]="抱阴以藏残页",
    ["ImperishableForm1"]="不坏身残篇之一",
    ["ImperishableForm2"]="不坏身残篇之二",
    ["ImperishableForm3"]="不坏身残篇之三",
    ["ImperishableForm4"]="不坏身残篇之四",
    ["ImperishableForm5"]="不坏身残篇之五",
    ["ImperishableFormbox1"]="不坏身",
    ["JadeConcealedcanye"]="敛玉于石残页",
    ["JudgeFatePen1"]="掌命判官笔残篇之一",
    ["JudgeFatePen2"]="掌命判官笔残篇之二",
    ["JudgeFatePen3"]="掌命判官笔残篇之三",
    ["JudgeFatePen4"]="掌命判官笔残篇之四",
    ["JudgeFatePen5"]="掌命判官笔残篇之五",
    ["JustLiveFreecanye"]="何不疏狂残页",
    ["LightAsCranecanye"]="身轻如鹤残页",
    ["MartialStarShiningcanye"]="武曲高照残页",
    ["MindGuardCentercanye"]="意守中关残页",
    ["MindSwordAsOnecanye"]="心剑如一残页",
    ["MirageInDaylightcanye"]="日下蜃楼残页",
    ["MizarVanquishFoecanye"]="开阳克敌残页",
    ["MultipleRepaymentcanye"]="倍息而偿残页",
    ["MysticPolarSlaycanye"]="玄极化杀残页",
    ["MysticSunFist1"]="玄阳拳残篇之一",
    ["MysticSunFist2"]="玄阳拳残篇之二",
    ["MysticSunFist3"]="玄阳拳残篇之三",
    ["MysticSunFist4"]="玄阳拳残篇之四",
    ["MysticSunFist5"]="玄阳拳残篇之五",
    ["NoBirthOrDeathcanye"]="无生无灭残页",
    ["NotFollowRulescanye"]="应变无方残页",
    ["ObscuredLiveWaycanye"]="不见生门残页",
    ["OccultCraneFeather1"]="鹤羽玄机剑残篇之一",
    ["OccultCraneFeather2"]="鹤羽玄机剑残篇之二",
    ["OccultCraneFeather3"]="鹤羽玄机剑残篇之三",
    ["OccultCraneFeather4"]="鹤羽玄机剑残篇之四",
    ["OccultCraneFeather5"]="鹤羽玄机剑残篇之五",
    ["OldTreeBreakWave1"]="苍木破浪腿残篇之一",
    ["OldTreeBreakWave2"]="苍木破浪腿残篇之二",
    ["OldTreeBreakWave3"]="苍木破浪腿残篇之三",
    ["OldTreeBreakWave4"]="苍木破浪腿残篇之四",
    ["OldTreeBreakWavebox1"]="苍木破浪腿",
    ["OneSwordBreakArmycanye"]="一剑破军残页",
    ["OthersJudgeSelfcanye"]="借祸为盾残页",
    ["PeachBlossomAcanye"]="合音绕残页",
    ["PeachBlossomBcanye"]="工音拂残页",
    ["PeachBlossomCcanye"]="凡韵晓残页",
    ["PeachBlossomDcanye"]="尺音注残页",
    ["PeachBlossomSong1"]="玄都吟残篇之一",
    ["PeachBlossomSong2"]="玄都吟残篇之二",
    ["PeachBlossomSong3"]="玄都吟残篇之三",
    ["PeachBlossomSong4"]="玄都吟残篇之四",
    ["PeachBlossomSong5"]="玄都吟残篇之五",
    ["PersistentPoisoncanye"]="仙缘不绝残页",
    ["PhaselessSwordMight1"]="无相剑意残篇之一",
    ["PhaselessSwordMight2"]="无相剑意残篇之二",
    ["PhaselessSwordMight3"]="无相剑意残篇之三",
    ["PhaselessSwordMight4"]="无相剑意残篇之四",
    ["PhaselessSwordMight5"]="无相剑意残篇之五",
    ["PlayWaitingGamecanye"]="相时而动残页",
    ["PoisoningBackfirecanye"]="迎仙归位残页",
    ["QXQYitem1"]="模糊的情书",
    ["QXQYitem10"]="情书",
    ["QXQYitem11"]="情书",
    ["QXQYitem2"]="情书",
    ["QXQYitem3"]="香囊",
    ["QXQYitem4"]="回信",
    ["QXQYitem5"]="木鱼",
    ["QXQYitem6"]="玉屏箫",
    ["QXQYitem7"]="左宁根",
    ["QXQYitem8"]="点心",
    ["QXQYitem9"]="云梦生",
    ["QuartetBringLuckcanye"]="四象生吉残页",
    ["QuickenDoomEndcanye"]="促死促灭残页",
    ["RationalizationsLivescanye"]="理绝众相残页",
    ["RefugeRenewalcanye"]="避难回元残页",
    ["RegardDeathAsLifecanye"]="视死若生残页",
    ["RegardDeathAsLifecanyebox1"]="视死若生残页宝箱",
    ["ResonantBladecanye"]="鸣剑破岳残页",
    ["ResoundingThunderclapcanye"]="洊雷叱咤残页",
    ["RestlessMindcanye"]="心神无定残页",
    ["ResurrectTheDeadcanye"]="起死回骸残页",
    ["ResurrectTheDeadcanyebox1"]="起死回骸残页宝箱",
    ["RetrogradeReverseActcanye"]="逆行倒施残页",
    ["RightPathNoCalamitiescanye"]="守正弭灾残页",
    ["RightPathNoCalamitiescanyebox1"]="守正弭灾秘籍",
    ["RockSteadycanye"]="安如磐石残页",
    ["RuinWithoutTracecanye"]="澌灭无闻残页",
    ["SacrificeSelfWarcanye"]="舍身搏杀残页",
    ["ScatteredStarRain1"]="星离雨散镖残篇之一",
    ["ScatteredStarRain2"]="星离雨散镖残篇之二",
    ["ScatteredStarRain3"]="星离雨散镖残篇之三",
    ["ScatteredStarRain4"]="星离雨散镖残篇之四",
    ["ScatteredStarRain5"]="星离雨散镖残篇之五",
    ["SevenStarFallVastSkycanye"]="七星落长空残页",
    ["SevenStarIntoVastSkycanye"]="七星入云霄残页",
    ["ShadowyStrike1"]="太阴指残篇之一",
    ["ShadowyStrike2"]="太阴指残篇之二",
    ["ShadowyStrike3"]="太阴指残篇之三",
    ["ShadowyStrike4"]="太阴指残篇之四",
    ["ShadowyStrike5"]="太阴指残篇之五",
    ["ShakeTigerRiseSandcanye"]="虎震沙腾残页",
    ["ShatteringJadeKnife1"]="碎玉刀法残篇之一",
    ["ShatteringJadeKnife2"]="碎玉刀法残篇之二",
    ["ShatteringJadeKnife3"]="碎玉刀法残篇之三",
    ["ShatteringJadeKnife4"]="碎玉刀法残篇之四",
    ["ShatteringJadeKnife5"]="碎玉刀法残篇之五",
    ["SilentRoarDoomcanye"]="喑呜崩颓残页",
    ["SixPhaseConfusion1"]="六相乱神残篇之一",
    ["SixPhaseConfusion2"]="六相乱神残篇之二",
    ["SixPhaseConfusion3"]="六相乱神残篇之三",
    ["SixPhaseConfusion4"]="六相乱神残篇之四",
    ["SixPhaseConfusion5"]="六相乱神残篇之五",
    ["SkyFallsFrostcanye"]="长空落霜残页",
    ["SkysplitSwordcanye"]="一剑开天残页",
    ["SpendtoEarncanye"]="疏财开路残页",
    ["SpewingCentipedecanye"]="仙予生息残页",
    ["SpringAutumnSwordplay1"]="春秋剑法残篇之一",
    ["SpringAutumnSwordplay2"]="春秋剑法残篇之二",
    ["SpringAutumnSwordplay3"]="春秋剑法残篇之三",
    ["SpringAutumnSwordplay4"]="春秋剑法残篇之四",
    ["SpringAutumnSwordplay5"]="春秋剑法残篇之五",
    ["SpringSunBreaksBarriercanye"]="春晖破万障残页",
    ["StakeAtonecanye"]="焚躯净业残页",
    ["StillUnrepentantcanye"]="迷而不返残页",
    ["StrikeUnpreparedcanye"]="见危掩杀残页",
    ["SufferingSoulcanye"]="八苦羁魂残页",
    ["SummonCentipedecanye"]="礼祀仙蜈残页",
    ["SwiftBraveMotivateselfcanye"]="我武惟扬残页",
    ["SyncreticGoldRing1"]="六合吞金环残篇之一",
    ["SyncreticGoldRing2"]="六合吞金环残篇之二",
    ["SyncreticGoldRing3"]="六合吞金环残篇之三",
    ["SyncreticGoldRing4"]="六合吞金环残篇之四",
    ["SyncreticGoldRing5"]="六合吞金环残篇之五",
    ["TaraProlongLifecanye"]="度母相修寿残页",
    ["ThunderForwardUncrosscanye"]="震行无厄残页",
    ["ThunderousRevivalcanye"]="雷动苏生残页",
    ["TigerEndImpass1"]="虎破天罗枪残篇之一",
    ["TigerEndImpass2"]="虎破天罗枪残篇之二",
    ["TigerEndImpass3"]="虎破天罗枪残篇之三",
    ["TigerEndImpass4"]="虎破天罗枪残篇之四",
    ["TigerEndImpass5"]="虎破天罗枪残篇之五",
    ["TigerHowlsSandFliescanye"]="虎啸飞沙残页",
    ["TitanSword1"]="巨阙剑意残篇之一",
    ["TitanSword2"]="巨阙剑意残篇之二",
    ["TitanSword3"]="巨阙剑意残篇之三",
    ["TitanSword4"]="巨阙剑意残篇之四",
    ["TitanSword5"]="巨阙剑意残篇之五",
    ["TriUnityRighteousPalm1"]="三才正意掌法残篇之一",
    ["TriUnityRighteousPalm2"]="三才正意掌法残篇之二",
    ["TriUnityRighteousPalm3"]="三才正意掌法残篇之三",
    ["TriUnityRighteousPalm4"]="三才正意掌法残篇之四",
    ["TriUnityRighteousPalm5"]="三才正意掌法残篇之五",
    ["TriflingAngercanye"]="睚眦之怨残页",
    ["TryWhileIronSharpcanye"]="及锋而试残页",
    ["TwisterStruckTroopscanye"]="风卷千军残页",
    ["VengeanceFinger1"]="睚眦剑指残篇之一",
    ["VengeanceFinger2"]="睚眦剑指残篇之二",
    ["VengeanceFinger3"]="睚眦剑指残篇之三",
    ["VengeanceFinger4"]="睚眦剑指残篇之四",
    ["VengeanceFinger5"]="睚眦剑指残篇之五",
    ["VoluntaryImpassecanye"]="自择绝途残页",
    ["VoluntaryJailcanye"]="自入樊笼残页",
    ["WildWindBanMovingcanye"]="狂风遏身残页",
    ["WindController1"]="驭风手残篇之一",
    ["WindController2"]="驭风手残篇之二",
    ["WindController3"]="驭风手残篇之三",
    ["WindController4"]="驭风手残篇之四",
    ["WindController5"]="驭风手残篇之五",
    ["WinebibberTriumphcanye"]="酒仙盈元残页",
    ["WipeOutDecisiveBattlecanye"]="十荡十决残页",
    ["WorldIntolerablecanye"]="天地不容残页",
    ["WorldsShiftcanye"]="乾坤转易残页",
    ["YangImpetusProgresscanye"]="阳动而进残页",
    ["ahuang11wup5"]="江湖福袋",
    ["aicao"]="艾草",
    ["ailaoshanjianyicanye"]="哀牢山剑意残页",
    ["allbooksbox"]="盛唐阁藏书箱",
    ["allbooksbox1"]="盛唐阁藏书箱（经）",
    ["allbooksbox2"]="盛唐阁藏书箱（史）",
    ["allbooksbox3"]="盛唐阁藏书箱（子）",
    ["allbooksbox4"]="盛唐阁藏书箱（集）",
    ["anjincanye"]="暗劲残页",
    ["anqi100"]="木箭",
    ["anqi101"]="铁箭",
    ["anqi102"]="铜箭",
    ["anqi103"]="金钱镖",
    ["anqi104"]="飞蝗石",
    ["anqi105"]="铁莲子",
    ["anqi106"]="燕尾针",
    ["anqi107"]="金钱镖",
    ["anqi108"]="无影",
    ["anqi109"]="冰莹",
    ["anqi110"]="灵眸",
    ["anqi111"]="松墨",
    ["anqi112"]="残雪",
    ["anqi113"]="墨麟",
    ["anqi114"]="孔雀翎",
    ["anqi115"]="如意珠",
    ["anqi116"]="金弹子",
    ["anqi117"]="化血神针",
    ["anqi118"]="梅花金针",
    ["anqi119"]="流萤",
    ["anqi120"]="金步摇",
    ["anqi121"]="惊蛰",
    ["anqi122"]="卜算子",
    ["anranxiaohuncanye"]="黯然销魂残页",
    ["antiinvasionSing1"]="破虏吟残篇之一",
    ["antiinvasionSing2"]="破虏吟残篇之二",
    ["antiinvasionSing3"]="破虏吟残篇之三",
    ["antiinvasionSing4"]="破虏吟残篇之四",
    ["antiinvasionSing5"]="破虏吟残篇之五",
    ["antiinvasionSingbox"]="破虏吟",
    ["aomeijue1"]="傲梅诀",
    ["aqybag001"]="精英礼包(天)",
    ["aqybag002"]="精英礼包(地)",
    ["aqybag003"]="精英礼包(玄)",
    ["aqybag004"]="精英礼包(黄)",
    ["atassitem1"]="紫珠草",
    ["atassitem10"]="武学秘籍(内功）",
    ["atassitem11"]="武学秘籍(拳脚兵器）",
    ["atassitem12"]="武学秘籍（轻功）",
    ["atassitem13"]="官府的赏格",
    ["atassitem14"]="金元宝",
    ["atassitem15"]="荆木剑",
    ["atassitem16"]="稀灵水",
    ["atassitem17"]="火雷",
    ["atassitem18"]="真火玉",
    ["atassitem19"]="木菩萨",
    ["atassitem2"]="赤金镖",
    ["atassitem3"]="念珠",
    ["atassitem4"]="金丝楠木",
    ["atassitem5"]="寻龙盘",
    ["atassitem6"]="小纸条",
    ["atassitem7"]="机关鼠",
    ["atassitem8"]="包袱",
    ["atassitem9"]="武学秘籍",
    ["augustgift1"]="补偿礼盒",
    ["autumnbag001"]="江湖金秋福袋",
    ["autumnbag002"]="秋露白福袋",
    ["aweprestigecanye"]="威震八荒残页",
    ["babeizhaoshicanye"]="八臂招实残页",
    ["badaozhancanye"]="拔刀斩残页",
    ["badaozhanmiji"]="拔刀斩秘籍",
    ["bafanglihe01"]="八方礼盒(500)",
    ["bafengbudongcanye"]="八风不动残页",
    ["bagwooden001"]="背包木人",
    ["baidupu1"]="百毒谱宝箱",
    ["baijiabooks"]="百家典籍(集部)",
    ["baimangbianfa1"]="灵蟒鞭术残篇之一",
    ["baimangbianfa2"]="灵蟒鞭术残篇之二",
    ["baimangbianfa3"]="灵蟒鞭术残篇之三",
    ["baimangbianfa4"]="灵蟒鞭术残篇之四",
    ["baimangbianfa5"]="灵蟒鞭术残篇之五",
    ["baimangbianfabox1"]="灵蟒鞭术",
    ["baituoshan1"]="鸩羽山低级残页",
    ["baituoshan2"]="鸩羽山中级残页",
    ["baituoshan3"]="鸩羽山高级残页",
    ["baituoshan4"]="鸩羽山顶级残页",
    ["baituoshan5"]="鸩羽山高级残页",
    ["baituoshanxinwu"]="蛇哨",
    ["baituowupin1"]="神驼膏",
    ["baituowupin2"]="西域琵琶",
    ["baituoyuetehui"]="鸩羽山庄(月特惠)",
    ["baixuehuicuibox01"]="百学荟萃箱",
    ["baiyuanbook1"]="白猿提纵术",
    ["baiyuanbox1"]="白猿秘藏",
    ["baiyuanjianfa"]="白猿剑法",
    ["baiyuanjianfa1"]="白猿剑法残篇之一",
    ["baiyuanjianfa2"]="白猿剑法残篇之二",
    ["baiyuanjianfa3"]="白猿剑法残篇之三",
    ["baiyuanjianfa4"]="白猿剑法残篇之四",
    ["baiyuanmiji"]="白猿秘籍",
    ["baiyuantongbeiquan"]="白猿通背拳",
    ["baiyuantongbiquan1"]="白猿通背拳残篇之一",
    ["baiyuantongbiquan2"]="白猿通背拳残篇之二",
    ["baiyuantongbiquan3"]="白猿通背拳残篇之三",
    ["baiyuantongbiquan4"]="白猿通背拳残篇之四",
    ["banrihong"]="半日红",
    ["banzhugift1"]="版主礼包",
    ["bao1anqimiji"]="暗器秘籍",
    ["bao1bianfamiji"]="鞭法秘籍",
    ["bao1daofamiji"]="刀法秘籍",
    ["bao1gunfamiji"]="棍法秘籍",
    ["bao1jianfamiji"]="剑法秘籍",
    ["bao1neigongmiji"]="内功秘籍",
    ["bao1qinggongmiji"]="轻功秘籍",
    ["bao1quanfamiji"]="拳法秘籍",
    ["baocanshouquecanye"]="抱残守缺残页",
    ["baoyihanyuancanye"]="纳气归一残页",
    ["baoyuzhouluocanye"]="暴雨骤落残页",
    ["bashiheyicanye"]="八式合一残页",
    ["bawangmiji"]="霸王秘籍",
    ["bayehongtucanye"]="霸业宏图残页",
    ["bayemiji"]="霸业秘籍",
    ["bdjhmiji"]="拔刀居合秘籍",
    ["beichengjieyicanye"]="背城借一残页",
    ["bf2084shuhua"]="字画",
    ["bfitem1"]="三字经",
    ["bfitem10"]="金明丹",
    ["bfitem11"]="拈花指",
    ["bfitem12"]="玉烟壶",
    ["bfitem13"]="沙蟾",
    ["bfitem2"]="珠宝",
    ["bfitem3"]="馒头",
    ["bfitem4"]="碎银",
    ["bfitem5"]="鸡",
    ["bfitem6"]="镇宅宝剑",
    ["bfitem7"]="三步倒",
    ["bfitem8"]="机关术",
    ["bfitem9"]="冷玉",
    ["bi100"]="狼毫笔",
    ["bian100"]="皮鞭",
    ["bian101"]="皮鞭",
    ["bian102"]="长鞭",
    ["bian103"]="长鞭",
    ["bian104"]="精致长鞭",
    ["bian105"]="黑鞭",
    ["bian106"]="黑蛇鞭",
    ["bian107"]="惊龙",
    ["bian108"]="黑蛟",
    ["bian109"]="玲珑",
    ["bian110"]="曜日鞭",
    ["bian111"]="月影鞭",
    ["bian112"]="日月鞭",
    ["bian113"]="烈火",
    ["bian114"]="袭风",
    ["bian115"]="金龙鞭",
    ["bian116"]="双头蛇软鞭",
    ["bian117"]="五节九菱鞭",
    ["bian118"]="金丝软鞭",
    ["bian119"]="白色绸带",
    ["bian200"]="龙须面",
    ["bianzoulongshecanye"]="鞭走龙蛇残页",
    ["bianzoulongshecanyebox1"]="鞭走龙蛇残页宝箱",
    ["bianzoulongshemiji"]="鞭走龙蛇秘籍",
    ["bigDipperZenStick1"]="天罡禅武棍残篇之一",
    ["bigDipperZenStick2"]="天罡禅武棍残篇之二",
    ["bigDipperZenStick3"]="天罡禅武棍残篇之三",
    ["bigDipperZenStick4"]="天罡禅武棍残篇之四",
    ["bigDipperZenStick5"]="天罡禅武棍残篇之五",
    ["bihaishengchaocanye"]="碧海生潮残页",
    ["biluohuangquancanye"]="碧落黄泉残页",
    ["bindingBonescanye"]="束骨缚魂残页",
    ["bingjiyugucanye"]="冰肌玉骨残页",
    ["bingqi001"]="青铜剑",
    ["bingqi002"]="铁刀",
    ["bingqi003"]="木棍",
    ["bingqi004"]="三尖枪",
    ["bingqi005"]="软鞭",
    ["bingqi006"]="铁弹子",
    ["bingqi007"]="紫电剑",
    ["bingqi008"]="新亭侯",
    ["bingqi009"]="寒月",
    ["bingqi010"]="庖丁菜刀",
    ["bingqi011"]="青龙偃月",
    ["bingqi012"]="轩辕剑",
    ["bingtanghulu"]="冰糖葫芦",
    ["bixuejiancanye"]="碧血箭残页",
    ["biyancanye"]="碧焰残页",
    ["bizarreUnsettlingcanye"]="行怪扰神残页",
    ["blindingFumecanye"]="青烟障目残页",
    ["bloodSoakCangcanye"]="苍龙浴血残页",
    ["bloodbaneFrenzy1"]="血煞狂刀残篇之一",
    ["bloodbaneFrenzy2"]="血煞狂刀残篇之二",
    ["bloodbaneFrenzy3"]="血煞狂刀残篇之三",
    ["bloodbaneFrenzy4"]="血煞狂刀残篇之四",
    ["bloodbaneFrenzy5"]="血煞狂刀残篇之五",
    ["bloodbaneFrenzybox1"]="血煞狂刀",
    ["bloodbrandcanye"]="横刀砺血残页",
    ["blueSkyUnlimitedFlowcanye"]="碧虚纵流残页",
    ["bohujuecanye"]="搏虎诀残页",
    ["bojierfucanye"]="剥极而复残页",
    ["boreboluomicanye"]="般若波罗蜜残页",
    ["bothSufferKharmacanye"]="互受业果残页",
    ["boyunjianricanye"]="拨云见日残页",
    ["breakingBonescanye"]="神离骨错残页",
    ["brightLunaSword1"]="月华剑法残篇之一",
    ["brightLunaSword2"]="月华剑法残篇之二",
    ["brightLunaSword3"]="月华剑法残篇之三",
    ["brightLunaSword4"]="月华剑法残篇之四",
    ["brightLunaSword5"]="月华剑法残篇之五",
    ["brightLunaSwordbox"]="月华剑法",
    ["buchang"]="补偿",
    ["buchanggift1"]="补偿心意礼",
    ["buchanggift2"]="庚子心意礼",
    ["buchanggift3"]="易身弥心礼",
    ["buchanglibao1"]="全服心意礼包",
    ["buchanglibao2"]="全服补偿礼包",
    ["buchanglibao3"]="全服致歉礼包",
    ["buchanglihe1"]="补偿礼盒",
    ["buchanglihe2"]="补偿礼盒",
    ["buchanglihe3"]="补偿礼盒",
    ["buchanglihe4"]="补偿礼盒",
    ["buchanglihe5"]="补偿礼盒",
    ["budongjinchancanye"]="不动金蟾残页",
    ["budongmingwangcanye"]="不动明王残页",
    ["bufengzhuoyingcanye"]="捕风捉影残页",
    ["buwutianxiacanye"]="布武天下残页",
    ["byjfnote1"]="白猿心史",
    ["caan001"]="茶案",
    ["caidaneq01"]="银鳞胸甲",
    ["caidaneq02"]="咸鱼",
    ["caidaneq03"]="断尘裂阳剑",
    ["caidaneq04"]="狗腿打断",
    ["caidaneq05"]="白菜与酸菜",
    ["caidaneq06"]="月下捣练鞭",
    ["caidaneq07"]="锅盔",
    ["cailiao200_01"]="折扇扇页",
    ["cailiao200_02"]="折扇扇骨",
    ["cailiao200_03"]="算盘珠子",
    ["cailiao200_04"]="算盘框杆",
    ["cailiao200_05"]="崆阁剑",
    ["cailiao200_06"]="飞星棋",
    ["cailiao200_07"]="靛紫琴",
    ["cailiao200_08"]="白玉",
    ["cailiao200_09"]="白银",
    ["cailiao200_10"]="玛瑙",
    ["cailiao200_11"]="翡翠",
    ["cailiao200_12"]="笔杆",
    ["cailiao200_13"]="狼毫",
    ["cailiao200_14"]="残布",
    ["cailiao200_15"]="针线",
    ["cailiao200_16"]="剑柄",
    ["cailiao200_17"]="剑穗",
    ["cailiao200_18"]="剑体",
    ["cailiao200_19"]="上好的精铁",
    ["cailiao200_20"]="木条",
    ["cailiao200_21"]="玩偶脑袋",
    ["cailiao200_22"]="玩偶身体",
    ["cailiao200_23"]="细杆",
    ["cailiao200_24"]="纸绢",
    ["cailiao200_25"]="破碎的玉玺",
    ["cailiao200_26"]="玉玺印泥",
    ["cailiao200_27"]="宣纸",
    ["cailiao200_28"]="木框",
    ["cailiaoxiang1"]="黑铁盒(青金)",
    ["cailiaoxiang10"]="黑铁盒(寒铜金精)",
    ["cailiaoxiang2"]="黑铁盒(云钢)",
    ["cailiaoxiang3"]="黑铁盒(磁母)",
    ["cailiaoxiang4"]="黑铁盒(铁精)",
    ["cailiaoxiang5"]="黑铁盒(铜精)",
    ["cailiaoxiang6"]="黑铁盒(百炼寒铁)",
    ["cailiaoxiang7"]="黑铁盒(青云金铁)",
    ["cailiaoxiang8"]="黑铁盒(赤日铁)",
    ["cailiaoxiang9"]="黑铁盒(墨金)",
    ["caiweijianfa1"]="采薇剑法残篇之一",
    ["caiweijianfa2"]="采薇剑法残篇之二",
    ["caiweijianfa3"]="采薇剑法残篇之三",
    ["caiweijianfa4"]="采薇剑法残篇之四",
    ["caiweijianfa5"]="采薇剑法残篇之五",
    ["caiweijianfabox1"]="采薇剑法",
    ["caiweimiji"]="采薇秘籍",
    ["caiyunjianshuicanye"]="裁云剪水残页",
    ["cangfengdaofa"]="藏锋刀法",
    ["cangfengdaofa1"]="藏锋刀法残篇之一",
    ["cangfengdaofa2"]="藏锋刀法残篇之二",
    ["cangfengdaofa3"]="藏锋刀法残篇之三",
    ["cangfengdaofa4"]="藏锋刀法残篇之四",
    ["cangfengdaofa5"]="藏锋刀法残篇之五",
    ["canghaiyixiaocanye"]="四海遨游残页",
    ["canghubu"]="藏狐步",
    ["canghubu1"]="藏狐步残篇之一",
    ["canghubu2"]="藏狐步残篇之二",
    ["canghubu3"]="藏狐步残篇之三",
    ["canghubu4"]="藏狐步残篇之四",
    ["canghubu5"]="藏狐步残篇之五",
    ["canghubujinjiebox"]="藏狐步谱录",
    ["cangku001"]="储物箱",
    ["canglongtuokunbox1"]="苍龙脱困残页礼盒",
    ["canglongtuokuncanye"]="苍龙脱困残页",
    ["canglongzhaxiancanye"]="苍龙乍现残页",
    ["cangxueguyingshi1"]="苍雪孤鹰势残篇之一",
    ["cangxueguyingshi2"]="苍雪孤鹰势残篇之二",
    ["cangxueguyingshi3"]="苍雪孤鹰势残篇之三",
    ["cangxueguyingshi4"]="苍雪孤鹰势残篇之四",
    ["cangxueguyingshi5"]="苍雪孤鹰势残篇之五",
    ["cangyanluozhaocanye"]="苍烟落照残页",
    ["cankao1"]="押题集",
    ["cankao2"]="内部真题",
    ["canpianbuchang1"]="夺魂秘册残篇之一补偿",
    ["canpianbuchang2"]="夺魂秘册残篇之二补偿",
    ["canpianbuchang3"]="夺魂秘册残篇之三补偿",
    ["canpianbuchang4"]="夺魂秘册残篇之四补偿",
    ["canpianbuchang5"]="夺魂秘册残篇之五补偿",
    ["canxuelingcanye"]="残血令残页",
    ["canyebaoxiang1"]="哀牢山剑意残页宝箱",
    ["canyebaoxiang10"]="四海遨游残页宝箱",
    ["canyebaoxiang100"]="牧野鹰扬残页宝箱",
    ["canyebaoxiang101"]="暮雨飞残页宝箱",
    ["canyebaoxiang102"]="内力吸取残页宝箱",
    ["canyebaoxiang103"]="攀阳邀月残页宝箱",
    ["canyebaoxiang104"]="霹雳无形残页宝箱",
    ["canyebaoxiang105"]="剑寒九州残页宝箱",
    ["canyebaoxiang106"]="破气针残页宝箱",
    ["canyebaoxiang107"]="普渡天下残页宝箱",
    ["canyebaoxiang108"]="千幻神诀残页宝箱",
    ["canyebaoxiang109"]="扭转乾坤残页宝箱",
    ["canyebaoxiang11"]="苍龙乍现残页宝箱",
    ["canyebaoxiang110"]="千蛇出洞残页宝箱",
    ["canyebaoxiang111"]="九重毒蛛残页宝箱",
    ["canyebaoxiang112"]="七宝色相阵残页宝箱",
    ["canyebaoxiang113"]="琴剑双绝残页宝箱",
    ["canyebaoxiang114"]="七禽升天残页宝箱",
    ["canyebaoxiang115"]="七星连心残页宝箱",
    ["canyebaoxiang116"]="拳腿双绝(拳)残页宝箱",
    ["canyebaoxiang117"]="拳腿双绝(腿)残页宝箱",
    ["canyebaoxiang118"]="群魔乱舞残页宝箱",
    ["canyebaoxiang119"]="群星璀璨残页宝箱",
    ["canyebaoxiang12"]="残血令残页宝箱",
    ["canyebaoxiang120"]="柔月穿空残页宝箱",
    ["canyebaoxiang121"]="如意连环刀残页宝箱",
    ["canyebaoxiang122"]="如影如幻残页宝箱",
    ["canyebaoxiang123"]="三环套月残页宝箱",
    ["canyebaoxiang124"]="暗影飞扬残页宝箱",
    ["canyebaoxiang125"]="三阴毒爪残页宝箱",
    ["canyebaoxiang126"]="圣火光明残页宝箱",
    ["canyebaoxiang127"]="神指点穴残页宝箱",
    ["canyebaoxiang128"]="尸蛊咒残页宝箱",
    ["canyebaoxiang129"]="狮子吼残页宝箱",
    ["canyebaoxiang13"]="蟾飞九天残页宝箱",
    ["canyebaoxiang130"]="双剑合璧残页宝箱",
    ["canyebaoxiang131"]="点水飞掠残页宝箱",
    ["canyebaoxiang132"]="四季散花残页宝箱",
    ["canyebaoxiang133"]="锁魂势残页宝箱",
    ["canyebaoxiang134"]="桃花飞舞残页宝箱",
    ["canyebaoxiang135"]="天地人魔残页宝箱",
    ["canyebaoxiang136"]="天地同仁残页宝箱",
    ["canyebaoxiang137"]="天地五转残页宝箱",
    ["canyebaoxiang138"]="天雷一击残页宝箱",
    ["canyebaoxiang139"]="天网恢恢残页宝箱",
    ["canyebaoxiang14"]="缠身诀残页宝箱",
    ["canyebaoxiang140"]="天马行空残页宝箱",
    ["canyebaoxiang141"]="天绅倒悬残页宝箱",
    ["canyebaoxiang142"]="天下无忧残页宝箱",
    ["canyebaoxiang143"]="铁爪锁喉残页宝箱",
    ["canyebaoxiang144"]="借岳步云残页宝箱",
    ["canyebaoxiang145"]="亡魂鬼爪残页宝箱",
    ["canyebaoxiang146"]="唯我独尊残页宝箱",
    ["canyebaoxiang147"]="无剑残页宝箱",
    ["canyebaoxiang148"]="月胧轻纱残页宝箱",
    ["canyebaoxiang149"]="无形幻影残页宝箱",
    ["canyebaoxiang15"]="蟾震九天残页宝箱",
    ["canyebaoxiang150"]="雨雾残页宝箱",
    ["canyebaoxiang151"]="五指刀残页宝箱",
    ["canyebaoxiang152"]="小拳拳残页宝箱",
    ["canyebaoxiang153"]="星光点点残页宝箱",
    ["canyebaoxiang154"]="星移斗转残页宝箱",
    ["canyebaoxiang155"]="吸焰令残页宝箱",
    ["canyebaoxiang156"]="旋风腿残页宝箱",
    ["canyebaoxiang157"]="一剑寒九州残页宝箱",
    ["canyebaoxiang158"]="饮风浴火咒残页宝箱",
    ["canyebaoxiang159"]="一苇渡江残页宝箱",
    ["canyebaoxiang16"]="缠字诀残页宝箱",
    ["canyebaoxiang160"]="一指乾坤残页宝箱",
    ["canyebaoxiang161"]="幽梦无常残页宝箱",
    ["canyebaoxiang162"]="月光如影残页宝箱",
    ["canyebaoxiang163"]="玉环鸳鸯拳残页宝箱",
    ["canyebaoxiang164"]="运太极残页宝箱",
    ["canyebaoxiang165"]="天女清心残页宝箱",
    ["canyebaoxiang166"]="天女无心残页宝箱",
    ["canyebaoxiang167"]="云霞幻生残页宝箱",
    ["canyebaoxiang168"]="与天比高残页宝箱",
    ["canyebaoxiang169"]="摘星辰残页宝箱",
    ["canyebaoxiang17"]="朝天阙残页宝箱",
    ["canyebaoxiang170"]="镇魂舞残页宝箱",
    ["canyebaoxiang171"]="追波逐浪残页宝箱",
    ["canyebaoxiang172"]="紫气护体残页宝箱",
    ["canyebaoxiang173"]="蛇舞残页宝箱",
    ["canyebaoxiang174"]="六神倒逆残页宝箱",
    ["canyebaoxiang175"]="太上剑诀残页宝箱",
    ["canyebaoxiang176"]="龙跃云霄残页宝箱",
    ["canyebaoxiang177"]="力荡群魔残页宝箱",
    ["canyebaoxiang178"]="破招残页宝箱",
    ["canyebaoxiang179"]="弦外之音残页宝箱",
    ["canyebaoxiang18"]="赤阳煞气残页宝箱",
    ["canyebaoxiang180"]="无形无相残页宝箱",
    ["canyebaoxiang181"]="七弦无形音残页宝箱",
    ["canyebaoxiang182"]="移字诀残页宝箱",
    ["canyebaoxiang183"]="气撼云霄残页宝箱",
    ["canyebaoxiang184"]="群邪辟易残页宝箱",
    ["canyebaoxiang185"]="分身无影残页宝箱",
    ["canyebaoxiang186"]="碧海生潮残页宝箱",
    ["canyebaoxiang187"]="洛神凌波残页宝箱",
    ["canyebaoxiang188"]="幻剑诀残页宝箱",
    ["canyebaoxiang189"]="破山残页宝箱",
    ["canyebaoxiang19"]="重阳连环掌残页宝箱",
    ["canyebaoxiang190"]="锁龙诀残页宝箱",
    ["canyebaoxiang191"]="凤翥龙骧残页宝箱",
    ["canyebaoxiang192"]="人定胜天残页宝箱",
    ["canyebaoxiang193"]="似醉如痴残页宝箱",
    ["canyebaoxiang194"]="月字诀残页宝箱",
    ["canyebaoxiang195"]="独酌月下残页宝箱",
    ["canyebaoxiang196"]="举杯对月残页宝箱",
    ["canyebaoxiang197"]="月钩西沉残页宝箱",
    ["canyebaoxiang198"]="落月剑意残页宝箱",
    ["canyebaoxiang199"]="雷破天惊残页宝箱",
    ["canyebaoxiang2"]="黯然销魂残页宝箱",
    ["canyebaoxiang20"]="捶胸口残页宝箱",
    ["canyebaoxiang200"]="万象残页宝箱",
    ["canyebaoxiang201"]="碎琼乱玉残页宝箱",
    ["canyebaoxiang202"]="松石云泉残页宝箱",
    ["canyebaoxiang203"]="十步绝杀残页宝箱",
    ["canyebaoxiang204"]="剑中掌残页宝箱",
    ["canyebaoxiang205"]="太岁残页宝箱",
    ["canyebaoxiang206"]="黄庭慧剑残页宝箱",
    ["canyebaoxiang207"]="五虎断门刀宝箱",
    ["canyebaoxiang208"]="飞仙剑法宝箱",
    ["canyebaoxiang209"]="流石陨星宝箱",
    ["canyebaoxiang21"]="纯阳无极残页宝箱",
    ["canyebaoxiang210"]="杨家枪法宝箱",
    ["canyebaoxiang211"]="醉八仙棍法宝箱",
    ["canyebaoxiang212"]="清风步法宝箱",
    ["canyebaoxiang213"]="烟云缥缈宝箱",
    ["canyebaoxiang214"]="燕双飞宝箱",
    ["canyebaoxiang215"]="阳春白雪残页宝箱",
    ["canyebaoxiang216"]="流风回雪残页宝箱",
    ["canyebaoxiang217"]="畸人侔天残页宝箱",
    ["canyebaoxiang218"]="乾坤一掷残页宝箱",
    ["canyebaoxiang219"]="深藏身与名残页宝箱",
    ["canyebaoxiang22"]="刺字诀残页宝箱",
    ["canyebaoxiang220"]="扶乩残页宝箱",
    ["canyebaoxiang221"]="玉人无双残页宝箱",
    ["canyebaoxiang222"]="以杀证道残页宝箱",
    ["canyebaoxiang223"]="神游残页宝箱",
    ["canyebaoxiang224"]="千里不留行残页宝箱",
    ["canyebaoxiang225"]="千钧纯阳残页宝箱",
    ["canyebaoxiang226"]="弦犹在耳残页宝箱",
    ["canyebaoxiang227"]="乘风天穹残页宝箱",
    ["canyebaoxiang228"]="九龙噬天残页(3张)",
    ["canyebaoxiang229"]="焰火燎原残页(3张)",
    ["canyebaoxiang23"]="摧筋破骨残页宝箱",
    ["canyebaoxiang230"]="以杀止杀残页(3张)",
    ["canyebaoxiang231"]="弦外之音残页(3张)",
    ["canyebaoxiang232"]="天外闪剑残页(3张)",
    ["canyebaoxiang233"]="无形无相残页(3张)",
    ["canyebaoxiang234"]="弦外之音残页(5张)",
    ["canyebaoxiang235"]="天外闪剑残页(5张)",
    ["canyebaoxiang236"]="无形无相残页(5张)",
    ["canyebaoxiang237"]="龙游江海残页(3张)",
    ["canyebaoxiang238"]="阴阳环阵残页(3张)",
    ["canyebaoxiang239"]="以杀证道残页(3张)",
    ["canyebaoxiang24"]="错字诀残页宝箱",
    ["canyebaoxiang240"]="弦犹在耳残页(3张)",
    ["canyebaoxiang241"]="佛在心头残页(3张)",
    ["canyebaoxiang242"]="乘风天穹残页(3张)",
    ["canyebaoxiang243"]="弦犹在耳残页(5张)",
    ["canyebaoxiang244"]="佛在心头残页(5张)",
    ["canyebaoxiang245"]="乘风天穹残页(5张)",
    ["canyebaoxiang246"]="以血为誓残页(3张)",
    ["canyebaoxiang247"]="回身刀残页(3张)",
    ["canyebaoxiang248"]="四象八卦残页(3张)",
    ["canyebaoxiang249"]="凶年恶犬残页(3张)",
    ["canyebaoxiang25"]="达摩三绝剑残页宝箱",
    ["canyebaoxiang250"]="恶贯满盈残页(3张)",
    ["canyebaoxiang251"]="侵掠如火残页(3张)",
    ["canyebaoxiang252"]="凶年恶犬残页(5张)",
    ["canyebaoxiang253"]="恶贯满盈残页(5张)",
    ["canyebaoxiang254"]="侵掠如火残页(5张)",
    ["canyebaoxiang255"]="心眼通残页(3张)",
    ["canyebaoxiang256"]="趟手刀残页(3张)",
    ["canyebaoxiang257"]="巡山夜叉残页(3张)",
    ["canyebaoxiang258"]="人猿揖别残页(3张)",
    ["canyebaoxiang259"]="回马枪残页(3张)",
    ["canyebaoxiang26"]="丹心诀残页宝箱",
    ["canyebaoxiang260"]="惊雁残页(3张)",
    ["canyebaoxiang261"]="人猿揖别残页(5张)",
    ["canyebaoxiang262"]="回马枪残页(5张)",
    ["canyebaoxiang263"]="惊雁残页(5张)",
    ["canyebaoxiang264"]="孤竹傲残页(3张)",
    ["canyebaoxiang265"]="神游残页(3张)",
    ["canyebaoxiang266"]="太岁残页(3张)",
    ["canyebaoxiang267"]="蹑空步残页(3张)",
    ["canyebaoxiang268"]="逝者如斯残页(3张)",
    ["canyebaoxiang269"]="摄魂爪残页(3张)",
    ["canyebaoxiang27"]="刀影掌残页宝箱",
    ["canyebaoxiang270"]="蹑空步残页(5张)",
    ["canyebaoxiang271"]="逝者如斯残页(5张)",
    ["canyebaoxiang272"]="摄魂爪残页(5张)",
    ["canyebaoxiang273"]="首阳归残页(3张)",
    ["canyebaoxiang274"]="牵机掌力残页(3张)",
    ["canyebaoxiang275"]="龙出沧海残页(3张)",
    ["canyebaoxiang276"]="破空残页(3张)",
    ["canyebaoxiang277"]="攻其不备残页(3张)",
    ["canyebaoxiang278"]="借霞蔽月残页(3张)",
    ["canyebaoxiang279"]="破空残页(5张)",
    ["canyebaoxiang28"]="大手印残页宝箱",
    ["canyebaoxiang280"]="攻其不备残页(5张)",
    ["canyebaoxiang281"]="借霞蔽月残页(5张)",
    ["canyebaoxiang282"]="倒刃夺锋残页(3张)",
    ["canyebaoxiang283"]="双影逝残页(3张)",
    ["canyebaoxiang284"]="遗世独立残页(3张)",
    ["canyebaoxiang285"]="如泣如诉残页(3张)",
    ["canyebaoxiang286"]="锁天笼地残页(3张)",
    ["canyebaoxiang287"]="死而不僵残页(3张)",
    ["canyebaoxiang288"]="遗世独立残页(5张)",
    ["canyebaoxiang289"]="如泣如诉残页(5张)",
    ["canyebaoxiang29"]="大小庄残页宝箱",
    ["canyebaoxiang290"]="锁天笼地残页(5张)",
    ["canyebaoxiang291"]="死而不僵残页(5张)",
    ["canyebaoxiang292"]="风定天南残页(3张)",
    ["canyebaoxiang293"]="惊世残页(3张)",
    ["canyebaoxiang294"]="例无虚发残页(3张)",
    ["canyebaoxiang295"]="灵元诀残页(3张)",
    ["canyebaoxiang296"]="气贯周身残页(3张)",
    ["canyebaoxiang297"]="暴雨骤落残页(3张)",
    ["canyebaoxiang298"]="例无虚发残页(5张)",
    ["canyebaoxiang299"]="灵元诀残页(5张)",
    ["canyebaoxiang3"]="八臂招实残页宝箱",
    ["canyebaoxiang30"]="点杀残页宝箱",
    ["canyebaoxiang300"]="气贯周身残页(5张)",
    ["canyebaoxiang301"]="暴雨骤落残页(5张)",
    ["canyebaoxiang302"]="狐藏残页(3张)",
    ["canyebaoxiang303"]="旋风腿残页(3张)",
    ["canyebaoxiang304"]="扶乩残页(3张)",
    ["canyebaoxiang305"]="天师符残页(3张)",
    ["canyebaoxiang306"]="销骨煞残页(3张)",
    ["canyebaoxiang307"]="升阳净邪残页(3张)",
    ["canyebaoxiang308"]="扶乩残页(5张)",
    ["canyebaoxiang309"]="天师符残页(5张)",
    ["canyebaoxiang31"]="点穴残页宝箱",
    ["canyebaoxiang310"]="销骨煞残页(5张)",
    ["canyebaoxiang311"]="升阳净邪残页(5张)",
    ["canyebaoxiang312"]="纯阳无极残页(3张)",
    ["canyebaoxiang313"]="千钧纯阳残页(3张)",
    ["canyebaoxiang314"]="天火降临残页(3张)",
    ["canyebaoxiang315"]="飞练残页(3张)",
    ["canyebaoxiang316"]="霸业宏图残页(3张)",
    ["canyebaoxiang317"]="生当鼎食残页(3张)",
    ["canyebaoxiang318"]="天火降临残页(5张)",
    ["canyebaoxiang319"]="飞练残页(5张)",
    ["canyebaoxiang32"]="地魔式残页宝箱",
    ["canyebaoxiang320"]="霸业宏图残页(5张)",
    ["canyebaoxiang321"]="生当鼎食残页(5张)",
    ["canyebaoxiang322"]="烟锁池塘柳残页(3张)",
    ["canyebaoxiang323"]="往生极乐残页(3张)",
    ["canyebaoxiang324"]="拔刀斩残页(3张)",
    ["canyebaoxiang325"]="居合斩残页(3张)",
    ["canyebaoxiang326"]="深藏身与名残页(3张)",
    ["canyebaoxiang327"]="千里不留行残页(3张)",
    ["canyebaoxiang328"]="拔刀斩残页(5张)",
    ["canyebaoxiang329"]="居合斩残页(5张)",
    ["canyebaoxiang33"]="定魂残页宝箱",
    ["canyebaoxiang330"]="深藏身与名残页(5张)",
    ["canyebaoxiang331"]="千里不留行残页(5张)",
    ["canyebaoxiang332"]="力拔山兮残页(3张)",
    ["canyebaoxiang333"]="苍龙脱困残页(3张)",
    ["canyebaoxiang334"]="苏秦背剑残页(3张)",
    ["canyebaoxiang335"]="起八方残页(3张)",
    ["canyebaoxiang336"]="鞭走龙蛇残页(3张)",
    ["canyebaoxiang337"]="阴阳调和残页(3张)",
    ["canyebaoxiang338"]="苍龙脱困残页(5张)",
    ["canyebaoxiang339"]="苏秦背剑残页(5张)",
    ["canyebaoxiang34"]="地狱炼残页宝箱",
    ["canyebaoxiang340"]="起八方残页(5张)",
    ["canyebaoxiang341"]="鞭走龙蛇残页(5张)",
    ["canyebaoxiang342"]="阴阳调和残页(5张)",
    ["canyebaoxiang35"]="断云斩残页宝箱",
    ["canyebaoxiang36"]="断字诀残页宝箱",
    ["canyebaoxiang37"]="夺魂势残页宝箱",
    ["canyebaoxiang38"]="夺命残页宝箱",
    ["canyebaoxiang39"]="毒仙炎残页宝箱",
    ["canyebaoxiang4"]="八式合一残页宝箱",
    ["canyebaoxiang40"]="雪域围城残页宝箱",
    ["canyebaoxiang41"]="凤凰三点头残页宝箱",
    ["canyebaoxiang42"]="风雷残页宝箱",
    ["canyebaoxiang43"]="焚心以火残页宝箱",
    ["canyebaoxiang44"]="佛嗔残页宝箱",
    ["canyebaoxiang45"]="佛光普照残页宝箱",
    ["canyebaoxiang46"]="佛转轮残页宝箱",
    ["canyebaoxiang47"]="佛在心头残页宝箱",
    ["canyebaoxiang48"]="拂穴残页宝箱",
    ["canyebaoxiang49"]="归元吐纳残页宝箱",
    ["canyebaoxiang5"]="碧血箭残页宝箱",
    ["canyebaoxiang50"]="横扫千军残页宝箱",
    ["canyebaoxiang51"]="化蝶残页宝箱",
    ["canyebaoxiang52"]="七星化功残页宝箱",
    ["canyebaoxiang53"]="花开并蒂残页宝箱",
    ["canyebaoxiang54"]="回马枪残页宝箱",
    ["canyebaoxiang55"]="回梦残页宝箱",
    ["canyebaoxiang56"]="回雁飞舞残页宝箱",
    ["canyebaoxiang57"]="神魂不定残页宝箱",
    ["canyebaoxiang58"]="浑然一剑残页宝箱",
    ["canyebaoxiang59"]="混元无极残页宝箱",
    ["canyebaoxiang6"]="碧焰残页宝箱",
    ["canyebaoxiang60"]="护身游潜残页宝箱",
    ["canyebaoxiang61"]="护心诀残页宝箱",
    ["canyebaoxiang62"]="剑芒残页宝箱",
    ["canyebaoxiang63"]="剑掌五连环残页宝箱",
    ["canyebaoxiang64"]="剑转七星残页宝箱",
    ["canyebaoxiang65"]="借尸还魂残页宝箱",
    ["canyebaoxiang66"]="金蝉脱壳残页宝箱",
    ["canyebaoxiang67"]="金光逼人残页宝箱",
    ["canyebaoxiang68"]="金钟罩残页宝箱",
    ["canyebaoxiang69"]="九重寒天掌残页宝箱",
    ["canyebaoxiang7"]="搏虎诀残页宝箱",
    ["canyebaoxiang70"]="绝心剑残页宝箱",
    ["canyebaoxiang71"]="拘魂摄魄残页宝箱",
    ["canyebaoxiang72"]="开天辟地残页宝箱",
    ["canyebaoxiang73"]="空洞残页宝箱",
    ["canyebaoxiang74"]="空空如也残页宝箱",
    ["canyebaoxiang75"]="空前绝后残页宝箱",
    ["canyebaoxiang76"]="快刀斩乱麻残页宝箱",
    ["canyebaoxiang77"]="快剑残页宝箱",
    ["canyebaoxiang78"]="狂风二十一式残页宝箱",
    ["canyebaoxiang79"]="狂风扫落叶残页宝箱",
    ["canyebaoxiang8"]="不动金蟾残页宝箱",
    ["canyebaoxiang80"]="倾日换天残页宝箱",
    ["canyebaoxiang81"]="雷动九天残页宝箱",
    ["canyebaoxiang82"]="雷霆残页宝箱",
    ["canyebaoxiang83"]="雷霆霹雳残页宝箱",
    ["canyebaoxiang84"]="雷霆万钧残页宝箱",
    ["canyebaoxiang85"]="雷霆一击残页宝箱",
    ["canyebaoxiang86"]="连环八步残页宝箱",
    ["canyebaoxiang87"]="连环镖残页宝箱",
    ["canyebaoxiang88"]="灵动如燕残页宝箱",
    ["canyebaoxiang89"]="凌空指穴残页宝箱",
    ["canyebaoxiang9"]="捕风捉影残页宝箱",
    ["canyebaoxiang90"]="流月剑诀残页宝箱",
    ["canyebaoxiang91"]="罗汉残页宝箱",
    ["canyebaoxiang92"]="落日残页宝箱",
    ["canyebaoxiang93"]="漫天飞雪残页宝箱",
    ["canyebaoxiang94"]="漫天花雨残页宝箱",
    ["canyebaoxiang95"]="梅开五度残页宝箱",
    ["canyebaoxiang96"]="绵字诀残页宝箱",
    ["canyebaoxiang97"]="灭尘剑残页宝箱",
    ["canyebaoxiang98"]="魔气杀残页宝箱",
    ["canyebaoxiang99"]="魔笑击残页宝箱",
    ["causeEffectSamsaracanye"]="因果轮涅残页",
    ["centiBindcanye"]="百足封脉残页",
    ["cfitem1"]="荠菜",
    ["cfitem2"]="蕨菜",
    ["cfitem3"]="苋菜",
    ["cfitem4"]="水芹",
    ["cfitem5"]="香椿",
    ["cfitem6"]="鱼腥草",
    ["cfjiaju01"]="踏青凳",
    ["cfjiaju02"]="红杏桌",
    ["cfjiaju03"]="春归茶几",
    ["cfjiaju04"]="莺飞镜台",
    ["cfjiaju05"]="醉春榻",
    ["cfjiaju06"]="烟柳椅",
    ["cg2item1"]="货物",
    ["cg2item2"]="重光锦囊",
    ["cg2item3"]="金疮药",
    ["cg2item4"]="货物",
    ["cg2item5"]="钥匙",
    ["cg2item6"]="茶叶",
    ["cgbfweapon01"]="西洋细剑",
    ["cgbfweapon02"]="东瀛太刀",
    ["cgbfweapon03"]="赤山斧",
    ["cgbossweapon1"]="科拉达",
    ["cgbossweapon10"]="洛迦",
    ["cgbossweapon11"]="舍施尔弯刀",
    ["cgbossweapon12"]="梅花袖箭",
    ["cgbossweapon13"]="囚龙",
    ["cgbossweapon2"]="合比雷",
    ["cgbossweapon3"]="塔巴斧",
    ["cgbossweapon4"]="雷切",
    ["cgbossweapon5"]="云剑",
    ["cgbossweapon6"]="碎颅",
    ["cgbossweapon7"]="福音回响",
    ["cgbossweapon8"]="圣殿曙光",
    ["cgbossweapon9"]="月光十字剑",
    ["cgdznote1"]="重光锻造书",
    ["cgjiezhi1"]="圣歌",
    ["cgjinku1"]="重光教小金库",
    ["cglingpai1"]="天字令牌",
    ["cglingpai2"]="地字令牌",
    ["cglingpai3"]="玄字令牌",
    ["cglingpai4"]="黄字令牌",
    ["cglingpai5"]="日字令牌",
    ["cglingpai6"]="月字令牌",
    ["cglingpai7"]="重字令牌",
    ["cglingpai8"]="光字令牌",
    ["cglingpai9"]="教字令牌",
    ["cgweapon1"]="科拉达",
    ["cgweapon10"]="洛迦",
    ["cgweapon11"]="舍施尔弯刀",
    ["cgweapon12"]="梅花袖箭",
    ["cgweapon13"]="囚龙",
    ["cgweapon2"]="合比雷",
    ["cgweapon3"]="塔巴斧",
    ["cgweapon4"]="雷切",
    ["cgweapon5"]="云剑",
    ["cgweapon6"]="碎颅",
    ["cgweapon7"]="福音回响",
    ["cgweapon8"]="圣殿曙光",
    ["cgweapon9"]="月光十字剑",
    ["cgwine"]="伏特加",
    ["challengelv4"]="奇闻札记其四",
    ["challengelv5"]="奇闻札记其五",
    ["challengelv6"]="奇闻札记其六",
    ["chanfeijiutiancanye"]="蟾飞九天残页",
    ["changpu"]="菖蒲",
    ["changshengjuequanpian"]="长生诀五篇",
    ["changshengjueshengji2"]="长生诀残篇",
    ["changshengjueshengji3"]="长生诀残篇",
    ["changshengjueshengji4"]="长生诀残篇",
    ["changshengjueshengji5"]="长生诀残篇",
    ["changshengjueyang"]="长生诀残篇",
    ["changshengjueyin"]="长生诀残篇",
    ["changshengli"]="长生礼",
    ["changxiaward1"]="梨花笑",
    ["changxiaward2"]="笑谈扇",
    ["chanshenjuecanye"]="缠身诀残页",
    ["chanzhenjiutiancanye"]="蟾震九天残页",
    ["chanzijuecanye"]="缠字诀残页",
    ["chaotianquecanye"]="朝天阙残页",
    ["chb250note"]="藏狐步秘录",
    ["chefugift001"]="车夫礼包",
    ["chefuitem001"]="车夫的干粮",
    ["chefuitem002"]="车夫的随身物",
    ["chefuitem003"]="车夫的私房钱",
    ["chefuitem004"]="车行徽记",
    ["chenyuanduanjuecanye"]="尘缘断绝残页",
    ["chi100"]="冰糖葫芦",
    ["chi101"]="莲子糕",
    ["chi102"]="松饼",
    ["chi103"]="糯米糕",
    ["chi104"]="龙游发糕",
    ["chi105"]="马肉米粉",
    ["chi106"]="汾酒",
    ["chi107"]="花雕酒",
    ["chi108"]="五香茶叶蛋",
    ["chi109"]="素鸡",
    ["chi110"]="酥糖",
    ["chi111"]="灌汤包",
    ["chi112"]="香菇菜心",
    ["chi113"]="清炖甲鱼",
    ["chi114"]="人参鸡汤",
    ["chi115"]="翠玉豆腐",
    ["chi116"]="海参青蟹",
    ["chi117"]="八味拼盘",
    ["chi118"]="珍品果羹",
    ["chi119"]="红烧蹄膀",
    ["chi120"]="松子桂鱼",
    ["chi121"]="甑糕",
    ["chi122"]="荞面",
    ["chi123"]="蜂蜜凉粽子",
    ["chi124"]="华山大刀面",
    ["chi125"]="花生",
    ["chilianlingbo1"]="赤练凌波残篇之一",
    ["chilianlingbo2"]="赤练凌波残篇之二",
    ["chilianlingbo3"]="赤练凌波残篇之三",
    ["chilianlingbo4"]="赤练凌波残篇之四",
    ["chilianlingbo5"]="赤练凌波残篇之五",
    ["chilianlingbobox1"]="赤练凌波",
    ["chilianlingbobox2"]="赤练凌波宝箱",
    ["chirenshuomengcanye"]="痴人说梦残页",
    ["chivalrous1"]="行守辙令",
    ["chivalrous2"]="行守信令",
    ["chivalrous3"]="行守仁令",
    ["chivalrous4"]="行守义令",
    ["chivalrous5"]="行无拘令",
    ["chivalrous6"]="行无法令",
    ["chivalrous7"]="行无惮令",
    ["chivalrous8"]="行无忌令",
    ["chiyanshaqicanye"]="赤阳煞气残页",
    ["chongyangcailiao1"]="茱萸叶",
    ["chongyangcailiao2"]="红绳",
    ["chongyangcailiao3"]="木齿",
    ["chongyangcailiao4"]="牛革",
    ["chongyanglianhuanzhangcanye"]="重阳连环掌残页",
    ["chongyangmingshili1"]="重阳名士礼",
    ["chongyangzhuangbei1"]="茱萸",
    ["chongyangzhuangbei2"]="登高靴",
    ["chronStartlString1"]="惊弦录残篇之一",
    ["chronStartlString2"]="惊弦录残篇之二",
    ["chronStartlString3"]="惊弦录残篇之三",
    ["chronStartlString4"]="惊弦录残篇之四",
    ["chronStartlString5"]="惊弦录残篇之五",
    ["chronStartlStringbox1"]="惊弦录",
    ["chuang001"]="木板床",
    ["chuang002"]="架子床",
    ["chuang003"]="吊床",
    ["chuang004"]="铁床",
    ["chuang005"]="草垛",
    ["chuang006"]="雕花床",
    ["chuang007"]="六柱架子床",
    ["chuang008"]="三屏罗汉床",
    ["chuang009"]="万字绳纹床",
    ["chuang010"]="如意绳纹床",
    ["chuang011"]="丹凤朝阳床",
    ["chuang012"]="鹤鸣九皋床",
    ["chuang013"]="紫檀云纹床",
    ["chuang014"]="黄梨八宝床",
    ["chuanshoucangdaocanye"]="趟手刀残页",
    ["chuanshoucangdaocanyebox1"]="趟手刀残页宝箱",
    ["chuixiongkoucanye"]="捶胸口残页",
    ["chunfengbuchanglibao1"]="春分补偿礼盒",
    ["chunfengmingshili1"]="春分名士礼",
    ["chunfenhuodong1"]="簪花",
    ["chunfenhuodong10"]="野菜汤（少量）",
    ["chunfenhuodong11"]="野菜汤（一口）",
    ["chunfenhuodong2"]="柳仙酿(满)",
    ["chunfenhuodong3"]="柳仙酿(大量)",
    ["chunfenhuodong4"]="柳仙酿(一半)",
    ["chunfenhuodong5"]="柳仙酿(少量)",
    ["chunfenhuodong6"]="柳仙酿(一口)",
    ["chunfenhuodong7"]="野菜汤（满）",
    ["chunfenhuodong8"]="野菜汤（大量）",
    ["chunfenhuodong9"]="野菜汤（一半）",
    ["chunguijie1"]="春归戒",
    ["chunguijiu1"]="春归酒",
    ["chunjie1"]="柴炭",
    ["chunjie10"]="鱼",
    ["chunjie100"]="白菜肉饺",
    ["chunjie101"]="韭菜肉饺",
    ["chunjie102"]="煮汤圆",
    ["chunjie103"]="炸春卷",
    ["chunjie104"]="红烧鱼",
    ["chunjie105"]="清蒸鱼",
    ["chunjie106"]="屠苏酒",
    ["chunjie107"]="煮年糕",
    ["chunjie108"]="炸年糕",
    ["chunjie109"]="蒸腊肠",
    ["chunjie11"]="香料",
    ["chunjie110"]="蒜苔腊肉",
    ["chunjie12"]="大米",
    ["chunjie13"]="腊肠",
    ["chunjie14"]="腊肉",
    ["chunjie15"]="蒜苔",
    ["chunjie16"]="饺子皮",
    ["chunjie17"]="春卷皮",
    ["chunjie18"]="年糕",
    ["chunjie19"]="糯米粉",
    ["chunjie2"]="油",
    ["chunjie20"]="白菜肉馅",
    ["chunjie201"]="春联",
    ["chunjie202"]="干果",
    ["chunjie203"]="陈年老酒",
    ["chunjie204"]="年画",
    ["chunjie205"]="麻布",
    ["chunjie206"]="鞭炮",
    ["chunjie207"]="果脯",
    ["chunjie21"]="韭菜肉馅",
    ["chunjie22"]="肉馅",
    ["chunjie23"]="汤圆",
    ["chunjie3"]="清泉",
    ["chunjie4"]="面粉",
    ["chunjie5"]="白菜",
    ["chunjie500"]="江湖密礼",
    ["chunjie501"]="武秘礼盒",
    ["chunjie502"]="武功密礼",
    ["chunjie503"]="武学密礼",
    ["chunjie504"]="武功秘典",
    ["chunjie505"]="新武功秘典",
    ["chunjie6"]="韭菜",
    ["chunjie7"]="鲜肉",
    ["chunjie8"]="糯米",
    ["chunjie9"]="调料",
    ["chunjiedahongbao1"]="红包",
    ["chunjieleiji1"]="五煞神掌",
    ["chunjieleiji2"]="太玄经",
    ["chunjieleiji3"]="小夜叉棍法",
    ["chunjieleiji4"]="虚空踏步",
    ["chunjiemeishi1"]="七春糕",
    ["chunjiemeishi2"]="留香酥",
    ["chunjiemeishi3"]="五福饼",
    ["chunjiexiaohongbao1"]="红包",
    ["chunyangneijincanye"]="纯阳内劲残页",
    ["chunyangwujicanye"]="纯阳无极残页",
    ["cizijuecanye"]="刺字诀残页",
    ["cjxslibao1"]="春节侠士礼包",
    ["cleansePollutioncanye"]="无净催升残页",
    ["cleaveKillcanye"]="折罪劈杀残页",
    ["closeShaveMagic1"]="天幸承仙术残篇之一",
    ["closeShaveMagic2"]="天幸承仙术残篇之二",
    ["closeShaveMagic3"]="天幸承仙术残篇之三",
    ["closeShaveMagic4"]="天幸承仙术残篇之四",
    ["closeShaveMagic5"]="天幸承仙术残篇之五",
    ["clxl"]="香囊",
    ["coldMoonExpelcanye"]="寒月逐残页",
    ["coldbooks1"]="冷僻藏书箱",
    ["consumeSymbiocanye"]="同销蚀元残页",
    ["corrosionBoneFogcanye"]="软骨迷烟残页",
    ["corrosionBoneNeedlecanye"]="无形化骨针残页",
    ["crimsonTemperedcanye"]="血铠凝锋残页",
    ["cuijingpogucanye"]="摧筋破骨残页",
    ["cuikulaxiucanye"]="摧枯拉朽残页",
    ["cuilianbaoxiang"]="淬炼小锦囊",
    ["cuiliancailiao1"]="锐金",
    ["cuiliancailiao10"]="古藤",
    ["cuiliancailiao11"]="绵铁",
    ["cuiliancailiao12"]="蟒筋",
    ["cuiliancailiao13"]="镜铁",
    ["cuiliancailiao14"]="磷石",
    ["cuiliancailiao15"]="黄晶",
    ["cuiliancailiao16"]="泡桐木",
    ["cuiliancailiao17"]="凤栖木",
    ["cuiliancailiao18"]="古云杉",
    ["cuiliancailiao19"]="岳髓",
    ["cuiliancailiao2"]="玄铁",
    ["cuiliancailiao20"]="金晶钢",
    ["cuiliancailiao21"]="龙陨天铁",
    ["cuiliancailiao3"]="晶竹",
    ["cuiliancailiao4"]="陨铁",
    ["cuiliancailiao5"]="锡沙",
    ["cuiliancailiao6"]="秘银",
    ["cuiliancailiao7"]="降龙木",
    ["cuiliancailiao8"]="锰钢",
    ["cuiliancailiao9"]="血龙木",
    ["cuilianjinnang1"]="淬炼锦囊",
    ["cuilianjinnang2"]="淬炼小锦囊",
    ["cuilianjinnang3"]="淬炼小锦囊",
    ["cuilianlihe1"]="淬炼礼盒",
    ["cuilianruyi"]="如意",
    ["cuozijuecanye"]="错字诀残页",
    ["cyanLotusFocuscanye"]="青莲驻神诀残页",
    ["dabuwan"]="大补丸",
    ["dai100"]="旧皮腰带",
    ["dai101"]="护腰",
    ["dai102"]="侠士护腰",
    ["dai103"]="丝质腰带",
    ["dai104"]="硬皮护腰",
    ["dai105"]="铜护腰",
    ["dai106"]="束皮护腰",
    ["dai107"]="精致护腰",
    ["dai108"]="一缕白发",
    ["dai109"]="金玉腰带",
    ["dai110"]="云纹腰带",
    ["dai111"]="麻布腰带",
    ["dai112"]="天龙寺低级残页",
    ["dai113"]="天龙寺低级残页",
    ["dai114"]="天龙寺低级残页",
    ["dai115"]="天龙寺低级残页",
    ["dali1"]="天龙寺低级残页",
    ["dali2"]="天龙寺中级残页",
    ["dali3"]="天龙寺高级残页",
    ["dali4"]="天龙寺顶级残页",
    ["dali5"]="天龙寺高级残页",
    ["dali6"]="天龙寺顶级残页",
    ["dalixinwu"]="禅因",
    ["damengsanshengcanye"]="大梦三生残页",
    ["damosanjuejiancanye"]="达摩三绝剑残页",
    ["damoshenchanzhangfa"]="达摩神禅杖法",
    ["damoshenchanzhangfa1"]="达摩神禅杖法残篇之一",
    ["damoshenchanzhangfa2"]="达摩神禅杖法残篇之二",
    ["damoshenchanzhangfa3"]="达摩神禅杖法残篇之三",
    ["damoshenchanzhangfa4"]="达摩神禅杖法残篇之四",
    ["damoshenchanzhangfa5"]="达摩神禅杖法残篇之五",
    ["dangpocanye"]="荡魄残页",
    ["dankuixuangong"]="丹匮玄功",
    ["dankuixuangong1"]="丹匮玄功残篇之一",
    ["dankuixuangong2"]="丹匮玄功残篇之二",
    ["dankuixuangong3"]="丹匮玄功残篇之三",
    ["dankuixuangong4"]="丹匮玄功残篇之四",
    ["dankuixuangong5"]="丹匮玄功残篇之五",
    ["danxinjuecanye"]="丹心诀残页",
    ["danxinwan"]="丹心丸",
    ["dao100"]="短刀",
    ["dao101"]="单刀",
    ["dao102"]="单刀",
    ["dao103"]="钢刀",
    ["dao104"]="长刀",
    ["dao105"]="板斧",
    ["dao106"]="大板斧",
    ["dao107"]="环首刀",
    ["dao108"]="雁翎刀",
    ["dao109"]="九环刀",
    ["dao110"]="百辟",
    ["dao111"]="鬼哭",
    ["dao112"]="青云",
    ["dao113"]="无前",
    ["dao114"]="烽烟",
    ["dao115"]="无伤",
    ["dao116"]="沧浪",
    ["dao117"]="乾刃",
    ["dao118"]="坤刃",
    ["dao119"]="乾坤",
    ["dao120"]="青纹刀",
    ["dao121"]="龙牙刀",
    ["dao122"]="金丝大环刀",
    ["dao123"]="犬神刀",
    ["dao124"]="绣鸾刀",
    ["dao125"]="七星鬼头刀",
    ["dao126"]="虎纹胡刀",
    ["dao200"]="寒铁菜刀",
    ["daomi"]="稻米",
    ["daorenduofengcanye"]="倒刃夺锋残页",
    ["daorenduofengmiji"]="倒刃夺锋秘籍",
    ["daoyingzhangcanye"]="刀影掌残页",
    ["daqiaobugongcanye"]="天巧成工残页",
    ["dashouyincanye"]="大手印残页",
    ["daxiaozhuangcanye"]="大小庄残页",
    ["daxiataocan"]="大侠套餐",
    ["dayluckybag1"]="每日福袋",
    ["debtcollectioncanye"]="如数收之残页",
    ["deceiveHvnsFW1"]="弥天玄步残篇之一",
    ["deceiveHvnsFW2"]="弥天玄步残篇之二",
    ["deceiveHvnsFW3"]="弥天玄步残篇之三",
    ["deceiveHvnsFW4"]="弥天玄步残篇之四",
    ["deceiveHvnsFW5"]="弥天玄步残篇之五",
    ["deceiveHvnsFWbox1"]="弥天玄步",
    ["desk001"]="四海八极桌",
    ["despairAttackcanye"]="置死后生残页",
    ["dianshacanye"]="点杀残页",
    ["dianxuecanye"]="点穴残页",
    ["diaolingzhiyucanye"]="凋零之羽残页",
    ["diaoxiang001"]="木雕鸟",
    ["diaoxiang002"]="木雕鸡",
    ["diaoxiang003"]="木雕马",
    ["diaoxiang004"]="木雕牛",
    ["diaoxiang005"]="木雕武士像",
    ["diaoxiang006"]="木雕虎",
    ["diaoxiang007"]="石雕真人像",
    ["diaoxiang008"]="观音坐莲像",
    ["diaoxiang009"]="石雕狻猊像",
    ["diaoxiang010"]="石雕穷奇像",
    ["diaoxiang011"]="煤精貔貅像",
    ["diaoxiang012"]="羊脂白泽像",
    ["digongitem01"]="伤药",
    ["digongitem02"]="堪舆符",
    ["digongitem03"]="堪舆图",
    ["dimoshicanye"]="地魔式残页",
    ["dinghuncanye"]="定魂残页",
    ["dinglaoxianbox1"]="丁老仙(限时返场)",
    ["dingtoys1"]="丁小红",
    ["dingtoys2"]="丁小蝶",
    ["dingtoys3"]="丁小绿",
    ["dingtoys4"]="丁小蓝",
    ["dingtoys5"]="丁小白",
    ["dingzhiwan"]="定志丸",
    ["disartBlazClaw1"]="拆离折火爪残篇之一",
    ["disartBlazClaw2"]="拆离折火爪残篇之二",
    ["disartBlazClaw3"]="拆离折火爪残篇之三",
    ["disartBlazClaw4"]="拆离折火爪残篇之四",
    ["disartBlazClaw5"]="拆离折火爪残篇之五",
    ["disartBlazClawbox"]="拆离折火爪",
    ["divingDragoncanye"]="潜龙入潭残页",
    ["diyuliancanye"]="地狱炼残页",
    ["dlwyhycy1"]="会岳残页宝箓",
    ["donglinzheguicanye"]="东临折桂残页",
    ["dongyuefudai1"]="冬月福袋",
    ["dongzhi100"]="葱",
    ["dongzhi101"]="羊肉",
    ["dongzhi102"]="鲜蔬",
    ["dongzhi103"]="酱料",
    ["dongzhi104"]="山泉",
    ["dongzhi105"]="香料",
    ["dongzhi106"]="牛肉",
    ["dongzhi107"]="木炭",
    ["dongzhi108"]="面粉",
    ["dongzhi109"]="羊肉饺子",
    ["dongzhi110"]="牛肉饺子",
    ["dongzhi111"]="煮烂的羊肉饺子",
    ["dongzhi112"]="煮烂的牛肉饺子",
    ["dongzhi113"]="羊肉汤",
    ["dongzhi114"]="喝过一口的羊肉汤",
    ["dongzhi115"]="快喝完的羊肉汤",
    ["dongzhi116"]="七宝牛羊锅（满）",
    ["dongzhi117"]="七宝牛羊锅（大量）",
    ["dongzhi118"]="七宝牛羊锅（一半）",
    ["dongzhi119"]="七宝牛羊锅（少量）",
    ["dongzhi120"]="七宝牛羊锅（一口）",
    ["dongzhi121"]="牛羊烩锅（满）",
    ["dongzhi122"]="牛羊烩锅（大量）",
    ["dongzhi123"]="牛羊烩锅（一半）",
    ["dongzhi124"]="牛羊烩锅（少量）",
    ["dongzhi125"]="牛羊烩锅（一口）",
    ["dongzhi126"]="汤底",
    ["dongzhi127"]="火锅锅底",
    ["dongzhi128"]="羊肉片",
    ["dongzhi129"]="牛肉片",
    ["dongzhi130"]="羊肉馅",
    ["dongzhi131"]="牛肉馅",
    ["dongzhi132"]="饺子皮",
    ["dongzhi133"]="千素锅（满）",
    ["dongzhi134"]="千素锅（大量）",
    ["dongzhi135"]="千素锅（一半）",
    ["dongzhi136"]="千素锅（少量）",
    ["dongzhi137"]="千素锅（一口）",
    ["dongzhi2019box1"]="冬至暖心礼",
    ["dongzhi2019box2"]="冬至名士礼",
    ["dongzhibag1"]="冬至福袋",
    ["dongzhibag2"]="冬日暖心礼",
    ["dongzhibag3"]="更新致歉礼",
    ["dongzhidai"]="灶爷袍带",
    ["dongzhifudai1"]="冬至传奇福袋",
    ["dongzhiku"]="灶爷裤",
    ["dongzhixie"]="灶爷靴",
    ["dongzhiyi"]="灶爷衣",
    ["donzhi2018box1"]="冬至衣帽箱",
    ["donzhi2018box2"]="无烟煤(5个)",
    ["donzhi2018box3"]="冬至倾情礼",
    ["donzhi2018box4"]="名士冬至礼",
    ["doomBaneSealcanye"]="命绝煞印残页",
    ["door001"]="门",
    ["dousha"]="豆沙",
    ["dr3equip01"]="青雀托梦",
    ["dr3equip02"]="星汉灿烂",
    ["dragVeinRunsDeepcanye"]="龙血回渊残页",
    ["drbingqi001"]="武器",
    ["drbingqi002"]="武器",
    ["drbingqi003"]="武器",
    ["drbingqi004"]="武器",
    ["drbingqi005"]="武器",
    ["drbingqi006"]="武器",
    ["drbingqi007"]="武器",
    ["drbingqi008"]="武器",
    ["drbingqi009"]="武器",
    ["drbingqi010"]="武器",
    ["drbingqi011"]="武器",
    ["drbingqi012"]="武器",
    ["drbingqi013"]="武器",
    ["drbingqi014"]="武器",
    ["drbingqi015"]="武器",
    ["drbingqi016"]="武器",
    ["drbingqi017"]="武器",
    ["drbingqi018"]="武器",
    ["drbingqi019"]="武器",
    ["drbingqi020"]="武器",
    ["drbingqi021"]="武器",
    ["drbingqi022"]="武器",
    ["drbingqi023"]="武器",
    ["drbingqi024"]="武器",
    ["drbingqi025"]="武器",
    ["drbingqi026"]="武器",
    ["drbingqi027"]="武器",
    ["drbingqi028"]="武器",
    ["drugyaonang"]="余光白的药囊",
    ["drwp1"]="馒头",
    ["drwp10"]="灵芝",
    ["drwp101"]="铜环钥",
    ["drwp102"]="百解钥",
    ["drwp103"]="续魂灯",
    ["drwp104"]="老旧行囊",
    ["drwp105"]="兽皮包袱",
    ["drwp106"]="锦布包袱",
    ["drwp107"]="破旧卷轴",
    ["drwp108"]="红丝卷轴",
    ["drwp109"]="玉轴书卷",
    ["drwp11"]="玉滋丹",
    ["drwp110"]="干瘪钱袋",
    ["drwp111"]="棉布钱袋",
    ["drwp112"]="锦绣荷包",
    ["drwp113"]="老旧木箱",
    ["drwp114"]="精制木箱",
    ["drwp115"]="豪华木箱",
    ["drwp116"]="木制宝箱",
    ["drwp117"]="亮银宝箱",
    ["drwp118"]="金边宝箱",
    ["drwp12"]="风华玉露丹",
    ["drwp2"]="止血散",
    ["drwp200"]="生锈指环",
    ["drwp201"]="螺纹指环",
    ["drwp202"]="精钢指环",
    ["drwp203"]="荒烟指环",
    ["drwp204"]="神力指环",
    ["drwp205"]="锦绣香囊",
    ["drwp206"]="寒鸦羽毛",
    ["drwp207"]="残破面具",
    ["drwp208"]="黑鹰之羽",
    ["drwp209"]="雾隐之石",
    ["drwp210"]="红木令牌",
    ["drwp211"]="灰石令牌",
    ["drwp212"]="先锋令牌",
    ["drwp213"]="翠玉令牌",
    ["drwp214"]="玄铁令牌",
    ["drwp215"]="小珍珠",
    ["drwp216"]="凉石珠",
    ["drwp217"]="醉生珠",
    ["drwp218"]="苍龙珠",
    ["drwp219"]="磨刀石",
    ["drwp220"]="天选石",
    ["drwp221"]="心剑之戒",
    ["drwp222"]="锯齿小刀",
    ["drwp223"]="月光石",
    ["drwp224"]="教礼杖",
    ["drwp225"]="破旧护腕",
    ["drwp226"]="如归散",
    ["drwp227"]="摄教铁戒",
    ["drwp228"]="青眠散",
    ["drwp229"]="青铜铠",
    ["drwp230"]="迷魂纱衣",
    ["drwp231"]="破烂囚衣",
    ["drwp232"]="封穴针",
    ["drwp233"]="蕴气符",
    ["drwp234"]="藏气符",
    ["drwp235"]="铁镯",
    ["drwp236"]="碧玉镯",
    ["drwp237"]="拨浪鼓",
    ["drwp238"]="染血银钗",
    ["drwp239"]="胭脂盒",
    ["drwp240"]="黄金冕冠",
    ["drwp241"]="蕴怒钉",
    ["drwp242"]="藏锋钉",
    ["drwp243"]="铁御钉",
    ["drwp244"]="护心镜",
    ["drwp245"]="飞豹牌",
    ["drwp246"]="雄狮牌",
    ["drwp247"]="麒麟牌",
    ["drwp248"]="铁衣符",
    ["drwp249"]="银甲符",
    ["drwp250"]="金刚符",
    ["drwp251"]="霸王旗",
    ["drwp252"]="武圣旗",
    ["drwp253"]="战神旗",
    ["drwp254"]="锐剑石",
    ["drwp255"]="锐刀石",
    ["drwp256"]="明棍石",
    ["drwp257"]="展鞭石",
    ["drwp258"]="锐器石",
    ["drwp259"]="双成石",
    ["drwp260"]="空遂丹",
    ["drwp261"]="执剑护手",
    ["drwp262"]="执刀护手",
    ["drwp263"]="执棍护手",
    ["drwp264"]="执鞭护手",
    ["drwp265"]="暗器护手",
    ["drwp266"]="双刃护手",
    ["drwp267"]="空念丹",
    ["drwp268"]="小圆盾",
    ["drwp269"]="云纹盾",
    ["drwp270"]="明火盾",
    ["drwp271"]="铰鞭钳",
    ["drwp272"]="轻皮盾",
    ["drwp273"]="护手双盾",
    ["drwp274"]="锈蚀铁板",
    ["drwp275"]="利剑符",
    ["drwp276"]="利刀符",
    ["drwp277"]="利棍符",
    ["drwp278"]="韧鞭符",
    ["drwp279"]="暗器符",
    ["drwp280"]="双刃符",
    ["drwp281"]="赤手符",
    ["drwp282"]="阴阳坠",
    ["drwp283"]="忠心之证",
    ["drwp284"]="天选圣瓶",
    ["drwp285"]="醉生香瓶",
    ["drwp286"]="醉生果种子",
    ["drwp287"]="灰黑铁锁",
    ["drwp288"]="私房钱箱",
    ["drwp289"]="唤财铃铛",
    ["drwp290"]="金锁",
    ["drwp291"]="永生之戒",
    ["drwp292"]="窃魂器",
    ["drwp293"]="官印",
    ["drwp294"]="碎银罐",
    ["drwp295"]="聚财罐",
    ["drwp296"]="聚宝盆",
    ["drwp297"]="凝血石",
    ["drwp298"]="凯旋血石",
    ["drwp299"]="凝气石",
    ["drwp3"]="续脉膏",
    ["drwp300"]="凯旋气石",
    ["drwp301"]="聚魂碎石",
    ["drwp302"]="聚魂石块",
    ["drwp303"]="炼血丹",
    ["drwp304"]="炼气丹",
    ["drwp305"]="止痛盈气丹",
    ["drwp306"]="天成卷轴",
    ["drwp307"]="汇气卷轴",
    ["drwp308"]="血脉卷轴",
    ["drwp309"]="真气卷轴",
    ["drwp310"]="阴阳聚宁丹",
    ["drwp311"]="阴阳离合丹",
    ["drwp312"]="沉眠碎石",
    ["drwp313"]="沉眠石块",
    ["drwp314"]="沉眠丹",
    ["drwp315"]="沉眠梦剂",
    ["drwp316"]="阴阳双成丹",
    ["drwp317"]="破旧钱袋",
    ["drwp318"]="锦绣钱袋",
    ["drwp319"]="破损荷包",
    ["drwp320"]="锦绣荷包",
    ["drwp321"]="铁力青玉",
    ["drwp322"]="飞影青玉",
    ["drwp323"]="铭骨青玉",
    ["drwp324"]="三合青玉",
    ["drwp325"]="三合白玉",
    ["drwp326"]="三合红玉",
    ["drwp327"]="三合墨玉",
    ["drwp328"]="混沌血珠",
    ["drwp329"]="青鸾之泪",
    ["drwp330"]="混元之怒",
    ["drwp331"]="怒火神石",
    ["drwp332"]="金刚护腕",
    ["drwp333"]="逆刀锋",
    ["drwp334"]="墨玉坠",
    ["drwp335"]="盈血之扇",
    ["drwp336"]="充沛之瓶",
    ["drwp337"]="御心之镜",
    ["drwp338"]="小还丹",
    ["drwp339"]="源气之镯",
    ["drwp340"]="大还丹",
    ["drwp341"]="附血戒",
    ["drwp342"]="附气戒",
    ["drwp343"]="醒神碎石",
    ["drwp344"]="醒神石块",
    ["drwp345"]="节流之石",
    ["drwp346"]="虚影之石",
    ["drwp347"]="拦天棍",
    ["drwp348"]="背水盾",
    ["drwp349"]="怒火刃",
    ["drwp350"]="气缓丹",
    ["drwp351"]="大化归心丹",
    ["drwp352"]="血缓丹",
    ["drwp353"]="大妙运回丹",
    ["drwp354"]="烟云匕首",
    ["drwp355"]="心剑鞘",
    ["drwp356"]="蚕蛊",
    ["drwp357"]="蛇蛊",
    ["drwp4"]="跌打酒",
    ["drwp5"]="金创药",
    ["drwp501"]="梦碎之玉",
    ["drwp502"]="平心静气丹",
    ["drwp503"]="宁神心安丹",
    ["drwp504"]="怒火中烧丹",
    ["drwp505"]="藏雷石",
    ["drwp506"]="蕴电石",
    ["drwp507"]="暗伤石",
    ["drwp508"]="暗力石",
    ["drwp6"]="水袋",
    ["drwp7"]="云雾茶",
    ["drwp8"]="熊胆",
    ["drwp9"]="黑珍珠",
    ["drxiang01"]="香线",
    ["drxiang02"]="艾香",
    ["drxiang03"]="苏合香",
    ["drxiang04"]="沉香",
    ["drxianglu01"]="暮铁炉",
    ["drxianglu02"]="紫铜炉",
    ["drxianglu03"]="银月炉",
    ["drxianglu04"]="金炽炉",
    ["duantijing1"]="锻体经残篇之一",
    ["duantijing2"]="锻体经残篇之二",
    ["duantijing3"]="锻体经残篇之三",
    ["duantijing4"]="锻体经残篇之四",
    ["duantijing5"]="锻体经残篇之五",
    ["duantishicanye"]="锻体式残页",
    ["duanwubs1"]="灵音宝匣",
    ["duanwubs2"]="东皇印",
    ["duanwubs3"]="青艾桌",
    ["duanwubs4"]="仲夏柜",
    ["duanwubs5"]="七宿椅",
    ["duanwubs6"]="真阳炉",
    ["duanwufood1"]="红油鸭蛋",
    ["duanwufood2"]="烤鸭",
    ["duanwufood3"]="红烧鸡",
    ["duanwufood4"]="雄黄酒",
    ["duanwufood5"]="肉粽食盒",
    ["duanwufood6"]="红豆粽食盒",
    ["duanwufood7"]="豆沙粽食盒",
    ["duanwugift1"]="江湖端午礼",
    ["duanwugift2"]="端午名士礼",
    ["duanwugift3"]="端午倾情礼",
    ["duanwugift4"]="江湖端午礼",
    ["duanwugift5"]="端午名士礼",
    ["duanwujie100"]="粽叶",
    ["duanwujie101"]="生糯米",
    ["duanwujie102"]="清水",
    ["duanwujie103"]="鲜肉",
    ["duanwujie104"]="食盐",
    ["duanwujie105"]="红豆",
    ["duanwujie106"]="豆沙",
    ["duanwujie107"]="香碳",
    ["duanwujie108"]="棕线",
    ["duanwujie109"]="糯米料",
    ["duanwujie110"]="腌制鲜肉",
    ["duanwujie111"]="红豆糯米料",
    ["duanwujie112"]="鲜肉粽",
    ["duanwujie113"]="大半个鲜肉粽",
    ["duanwujie114"]="小半个鲜肉粽",
    ["duanwujie115"]="红豆粽子",
    ["duanwujie116"]="大半个红豆粽",
    ["duanwujie117"]="小半个红豆粽",
    ["duanwujie118"]="豆沙粽子",
    ["duanwujie119"]="大半个豆沙粽",
    ["duanwujie120"]="小半个豆沙粽",
    ["duanwulwy"]="芦苇叶",
    ["duanwurenwu1"]="香药",
    ["duanwurenwu2"]="上好的香囊",
    ["duanwurenwu3"]="特制的香囊",
    ["duanwurenwu4"]="紫熏香囊",
    ["duanwurenwu5"]="端午礼品",
    ["duanwurenwu6"]="端午礼盒",
    ["duanwurenwu7"]="一箱红豆粽",
    ["duanwuzb2"]="蟾宫折桂",
    ["duanwuzb3"]="辟邪",
    ["duanwuzb4"]="流光",
    ["duanwuzongzi1"]="咸肉粽子",
    ["duanwuzongzi2"]="红枣粽子",
    ["duanwuzongzi3"]="豆沙粽子",
    ["duanwuzongzi4"]="蛋黄粽子",
    ["duanyang1"]="端阳护手",
    ["duanyunzhancanye"]="断云斩残页",
    ["duanzaobooks"]="锻造图谱箱",
    ["duanzaobooks2"]="锻造图谱盒",
    ["duanzaocailiao1"]="精铜",
    ["duanzaocailiao10"]="万年寒髓",
    ["duanzaocailiao11"]="云钢",
    ["duanzaocailiao12"]="青云金铁",
    ["duanzaocailiao13"]="赤日铁",
    ["duanzaocailiao14"]="玄铜",
    ["duanzaocailiao15"]="墨金",
    ["duanzaocailiao16"]="云纹钢",
    ["duanzaocailiao17"]="寒铜金精",
    ["duanzaocailiao18"]="乙木",
    ["duanzaocailiao19"]="庚金",
    ["duanzaocailiao2"]="镔铁",
    ["duanzaocailiao20"]="戊土",
    ["duanzaocailiao21"]="壬水",
    ["duanzaocailiao22"]="磁母",
    ["duanzaocailiao3"]="铁木",
    ["duanzaocailiao4"]="海松木",
    ["duanzaocailiao5"]="青金",
    ["duanzaocailiao6"]="百炼寒髓",
    ["duanzaocailiao7"]="百炼寒铁",
    ["duanzaocailiao8"]="铜精",
    ["duanzaocailiao9"]="铁精",
    ["duanzaolu001"]="锻造炉",
    ["duanzaoranliao1"]="古木碳",
    ["duanzaoranliao2"]="云香碳",
    ["duanzaoranliao3"]="无烟煤",
    ["duanzaoranliao4"]="融铁煤",
    ["duanzaotupu1"]="铸造入门",
    ["duanzaotupu10"]="百锻残篇.刀",
    ["duanzaotupu11"]="百锻残篇.棍",
    ["duanzaotupu12"]="百锻残篇.鞭",
    ["duanzaotupu13"]="铸剑奇录",
    ["duanzaotupu14"]="铸刀奇录",
    ["duanzaotupu15"]="铸棍奇录",
    ["duanzaotupu16"]="铸鞭奇录",
    ["duanzaotupu17"]="轩辕铸造术",
    ["duanzaotupu18"]="炼磁录",
    ["duanzaotupu19"]="欧冶子手录(一)",
    ["duanzaotupu2"]="锻造实录",
    ["duanzaotupu20"]="欧冶子手录(二)",
    ["duanzaotupu21"]="欧冶子手录(三)",
    ["duanzaotupu22"]="欧冶子手录(四)",
    ["duanzaotupu23"]="欧冶子手录(五)",
    ["duanzaotupu24"]="欧冶子手录(六)",
    ["duanzaotupu25"]="欧冶子手录(七)",
    ["duanzaotupu26"]="欧冶子手录(八)",
    ["duanzaotupu27"]="西洋兵录（一）",
    ["duanzaotupu28"]="西洋兵录（二）",
    ["duanzaotupu29"]="西洋兵录（三）",
    ["duanzaotupu3"]="冶兵初解",
    ["duanzaotupu30"]="西洋兵录（四）",
    ["duanzaotupu31"]="西洋兵录（五）",
    ["duanzaotupu32"]="西洋兵录（六）",
    ["duanzaotupu33"]="重光宝典（一）",
    ["duanzaotupu34"]="重光宝典（二）",
    ["duanzaotupu35"]="重光宝典（三）",
    ["duanzaotupu36"]="重光宝典（四）",
    ["duanzaotupu37"]="重光宝典（五）",
    ["duanzaotupu38"]="重光宝典（六）",
    ["duanzaotupu39"]="百锻残篇.双兵",
    ["duanzaotupu4"]="基础锻兵",
    ["duanzaotupu40"]="双兵铸造录",
    ["duanzaotupu41"]="百锻残篇.乐器",
    ["duanzaotupu42"]="乐器铸造录",
    ["duanzaotupu43"]="百锻残篇.暗器",
    ["duanzaotupu44"]="暗器铸造录",
    ["duanzaotupu5"]="谢思工铸术",
    ["duanzaotupu6"]="赵氏铸兵集",
    ["duanzaotupu7"]="霍氏锻铁术",
    ["duanzaotupu8"]="广寒冶兵术",
    ["duanzaotupu9"]="百锻残篇.剑",
    ["duanzaotupubox1"]="百锻残篇.剑宝箱",
    ["duanzaotupubox10"]="欧冶子手录(七) 宝箱",
    ["duanzaotupubox11"]="西洋兵录(二) 宝箱",
    ["duanzaotupubox12"]="西洋兵录(三) 宝箱",
    ["duanzaotupubox13"]="西洋兵录(四) 宝箱",
    ["duanzaotupubox14"]="西洋兵录(六) 宝箱",
    ["duanzaotupubox2"]="欧冶子手录(五) 宝箱",
    ["duanzaotupubox3"]="基础锻兵宝箱",
    ["duanzaotupubox4"]="炼磁录宝箱",
    ["duanzaotupubox5"]="欧冶子手录(一) 宝箱",
    ["duanzaotupubox6"]="欧冶子手录(二) 宝箱",
    ["duanzaotupubox7"]="欧冶子手录(三) 宝箱",
    ["duanzaotupubox8"]="欧冶子手录(四) 宝箱",
    ["duanzaotupubox9"]="欧冶子手录(六) 宝箱",
    ["duanzijuecanye"]="断字诀残页",
    ["dulangjuncanye"]="毒郎君残页",
    ["dumentaishoucanye"]="毒门太守残页",
    ["dundifu"]="遁地符",
    ["dunwucanye"]="顿悟残页",
    ["duohunmice"]="夺魂秘册",
    ["duohunmice1"]="夺魂秘册残篇之一",
    ["duohunmice2"]="夺魂秘册残篇之二",
    ["duohunmice3"]="夺魂秘册残篇之三",
    ["duohunmice4"]="夺魂秘册残篇之四",
    ["duohunmice5"]="夺魂秘册残篇之五",
    ["duohunshicanye"]="夺魂势残页",
    ["duomingcanye"]="夺命残页",
    ["duxianyancanye"]="毒仙炎残页",
    ["duyaoyc001"]="三生石",
    ["duyaoyc002"]="甘草",
    ["duyaoyc003"]="水银",
    ["duyaoyc004"]="曼陀罗花",
    ["duyaoyc005"]="阴见",
    ["duyaoyc006"]="防己",
    ["duyaoyc007"]="虞美人",
    ["duyaoyc008"]="半夏",
    ["duyaoyc009"]="千金子",
    ["duyaoyc010"]="白头翁",
    ["duyaoyc011"]="将离泥",
    ["duyaoyc012"]="防风",
    ["duyaoyc013"]="鸡鸣草",
    ["duyaoyc014"]="白附子",
    ["duyaoyc015"]="无根水",
    ["duyaoyc016"]="迷魂灰",
    ["duyaoyc017"]="麝香",
    ["duyaoyc018"]="红矾",
    ["duyaoyc019"]="水蛭",
    ["duyaoyc020"]="使君子",
    ["duyaoyc021"]="毒蝎",
    ["duyaoyc022"]="忍冬",
    ["duyaoyc023"]="七星海棠叶",
    ["duyaoyc024"]="七星海棠根",
    ["duyaoyc025"]="赤练蛇胆",
    ["duyaoyc026"]="艾叶",
    ["duyaoyc027"]="草乌头",
    ["duyaoyc028"]="三虫粉",
    ["duyaoyc029"]="三草汁",
    ["duyaoyc030"]="七虫粉",
    ["duyaoyc031"]="七花膏",
    ["duyaoyc032"]="傀儡白",
    ["duyaoyc033"]="阳见",
    ["duyaoyc034"]="朱砂",
    ["duyaoyc035"]="毒蛇",
    ["duyaoyc036"]="吠日",
    ["duyaoyc037"]="烧夜",
    ["duyaoyc038"]="雪莲花",
    ["duyaoyc039"]="雷公藤",
    ["duyaoyc040"]="梨花落",
    ["duyaoyc041"]="鸩毒",
    ["duyaoyc042"]="化功粉",
    ["duyaoyc043"]="腐神木",
    ["duyaoyc044"]="欢喜酥",
    ["duyaoyc045"]="三息绝",
    ["duyaoyc046"]="毒蛇胆",
    ["duyaoyc047"]="毒蜘蛛",
    ["duyaoyc048"]="秋天",
    ["duyaoyc049"]="天一水",
    ["duyaoyc050"]="金蚕蛊",
    ["duyaoyc051"]="腐骨膏",
    ["duyaoyc052"]="映虹雪蛛",
    ["duyaoyc053"]="软骨粉",
    ["duyaoyc054"]="思凡",
    ["duyaoyc055"]="万年青",
    ["duyaoyc056"]="无常草",
    ["duyaoyc057"]="福寿草",
    ["duyaoyc058"]="阎罗愁",
    ["duyaoyc059"]="彼岸花",
    ["duzhuoyuexiacanye"]="独酌月下残页",
    ["dwzongzi1"]="鲜肉粽",
    ["dwzongzi2"]="大半个鲜肉粽",
    ["dwzongzi3"]="小半个鲜肉粽",
    ["dwzongzi4"]="红豆粽子",
    ["dwzongzi5"]="大半个红豆粽",
    ["dwzongzi6"]="小半个红豆粽",
    ["dwzongzi7"]="豆沙粽子",
    ["dwzongzi8"]="大半个豆沙粽",
    ["dwzongzi9"]="小半个豆沙粽",
    ["dyjiaju001"]="虎皮太师椅",
    ["dyjiaju002"]="猛虎下山图",
    ["dyjiaju003"]="吊睛白额虎",
    ["dyjiaju004"]="鱼纹紫砂壶",
    ["dyjiaju005"]="象牙称",
    ["dyjiaju006"]="聚宝盆",
    ["dyjiaju007"]="牡丹三足炉",
    ["dyjiaju008"]="沉香案",
    ["dyjiaju009"]="三身垫",
    ["dyjiaju010"]="局事帖",
    ["dyjiaju011"]="西洋沙发",
    ["dyjiaju012"]="戒奢屏",
    ["dyjiaju013"]="青铜三足鼎",
    ["dyjiaju014"]="碧玉四方瓶",
    ["dyjiaju015"]="九天玄女像",
    ["dyjiaju016"]="貔貅吞金柜",
    ["dyjiaju017"]="十指钟馗图",
    ["dyjiaju018"]="维摩居士像",
    ["dyjiaju019"]="西洋镜台",
    ["dyjiaju020"]="波斯地毯",
    ["dyjiaju021"]="海棠春睡床",
    ["dyjiaju022"]="食铁兽像",
    ["dyjiaju023"]="双鹤八卦炉",
    ["dyjiaju024"]="稚川移居图",
    ["dyjiaju025"]="青梅煮酒案",
    ["dyjiaju026"]="空谷幽兰图",
    ["dyjiaju027"]="陌上花开垫",
    ["dyjiaju028"]="黄花梨笔筒",
    ["dyjiaju029"]="禅院蒲团",
    ["dyjiaju030"]="木鱼",
    ["dyjiaju031"]="神木王鼎",
    ["dyjiaju032"]="异人图",
    ["dyjiaju033"]="鬼谷子下山像",
    ["dyjiaju034"]="松鹤砚",
    ["dyjiaju035"]="童子拜佛炉",
    ["dyjiaju036"]="伽蓝垫",
    ["dyjiaju037"]="焦尾琴",
    ["dyjiaju038"]="镇墓兽",
    ["dyjiaju039"]="执剑侍卫俑",
    ["dyjiaju040"]="金丝螺钿镜",
    ["dyjiaju041"]="磁刻鸳鸯鼎",
    ["dyjiaju042"]="紫檀鎏金立屏",
    ["dyjiaju043"]="海青石琴桌",
    ["dyjiaju044"]="雕花刺绣椅",
    ["dyjiaju045"]="海天落照图",
    ["dyjiaju046"]="江帆楼阁图",
    ["dyjiaju047"]="云屏青擂案",
    ["dyjiaju048"]="红袖掩霞柜",
    ["dyjiaju049"]="八宝螺钿床",
    ["dyjiaju050"]="九珠启明炉",
    ["dzcailiaobox1"]="锻造材料箱",
    ["eguanmanyingcanye"]="恶贯满盈残页",
    ["eguanmanyinglihe"]="恶贯满盈残页礼盒",
    ["eightGatLtaStaff1"]="八门八煞棍残篇之一",
    ["eightGatLtaStaff2"]="八门八煞棍残篇之二",
    ["eightGatLtaStaff3"]="八门八煞棍残篇之三",
    ["eightGatLtaStaff4"]="八门八煞棍残篇之四",
    ["eightGatLtaStaff5"]="八门八煞棍残篇之五",
    ["eightGatLtaStaffbox1"]="八门八煞棍",
    ["eightGatLtaStaffmiji"]="八门八煞棍秘籍",
    ["eleitem1"]="苟慎诞的家底",
    ["embattledSongcanye"]="四面楚歌残页",
    ["emei1"]="峨眉派低级残页",
    ["emei2"]="峨眉派中级残页",
    ["emei3"]="峨眉派高级残页",
    ["emei4"]="峨眉派顶级残页",
    ["emei5"]="峨眉派中级残页",
    ["emei6"]="峨眉派高级残页",
    ["emei7"]="峨眉派顶级残页",
    ["emeiwupin1"]="无名佛经",
    ["emeiwupin2"]="玉拂尘",
    ["emeixinwu"]="寻意",
    ["endDrawnStrokecanye"]="一笔算尽残页",
    ["endingSoundcanye"]="绝音弄残页",
    ["eq2019chefu1"]="车夫的鞭子",
    ["eq2019chefu2"]="草帽",
    ["eq2019june1"]="百里侯",
    ["eq2019luntan01"]="雨师妾",
    ["eq2019luntan02"]="夸父",
    ["eq2019luntan03"]="桑榆",
    ["eq2019luntan04"]="赤松子",
    ["eq2019luntan05"]="伐檀",
    ["eq2019luntan06"]="蒹葭",
    ["eq2019luntan07"]="卫风",
    ["eq2019luntan08"]="黍离",
    ["eq2019luntan09"]="应龙",
    ["eq2019march1"]="官府腰牌",
    ["eq2019march2"]="僧衣",
    ["eq2019march3"]="鬼脸",
    ["eq2019march4"]="人屠",
    ["eq2019spring1"]="江州司马",
    ["eq2019spring10"]="通天",
    ["eq2019spring11"]="添寿",
    ["eq2019spring12"]="纳福",
    ["eq2019spring13"]="延年",
    ["eq2019spring14"]="吉时",
    ["eq2019spring15"]="未央",
    ["eq2019spring16"]="绣花针",
    ["eq2019spring17"]="天藏剑",
    ["eq2019spring18"]="冰丝银纹祥佩",
    ["eq2019spring19"]="拂云掩面纱",
    ["eq2019spring2"]="下里巴人",
    ["eq2019spring20"]="福星高照",
    ["eq2019spring21"]="金鹏翅羽杖",
    ["eq2019spring22"]="遇难呈祥",
    ["eq2019spring3"]="军师祭酒",
    ["eq2019spring4"]="南阳布衣",
    ["eq2019spring5"]="青州从事",
    ["eq2019spring6"]="大汉将军",
    ["eq2019spring7"]="摸金校尉",
    ["eq2019spring8"]="承恩",
    ["eq2019spring9"]="良辰",
    ["eq2019wabao01"]="巨子",
    ["eq2019wabao02"]="饮马刀",
    ["eq2019wabao03"]="袭月斧",
    ["eq2019wabao04"]="之死靡二",
    ["eq2019wabao05"]="烟波钓客",
    ["eq2019wabao06"]="无咎剑",
    ["eq2019yuanxiao1"]="鸳鸯",
    ["eq2019yuanxiao2"]="蝮蛇",
    ["eq2019yuanxiao3"]="莺啼",
    ["eq2019yuanxiao4"]="鹤啸",
    ["eq2019yuanxiao5"]="鹿鸣",
    ["eq2019yuanxiao6"]="晨霜",
    ["eq2019yuanxiao7"]="夜露",
    ["eq2019yuetehui001"]="丽人行",
    ["eq2020buchang1"]="沁雪",
    ["eq2020cf01"]="喜雨戒",
    ["eq2020cf02"]="迎春巾",
    ["eq2020cf03"]="阳春服",
    ["eq2020cf04"]="春雷裤",
    ["eq2020cf05"]="暖风靴",
    ["eq2020cf06"]="启明护心坠",
    ["eq2020cp01"]="陇头月",
    ["eq2020cp02"]="卷珠帘",
    ["eq2020cp03"]="相思令",
    ["eq2020cp04"]="一方",
    ["eq2020cp05"]="将忘",
    ["eq2020cp06"]="星罗弈",
    ["eq2020cp07"]="当归",
    ["eq2020cp08"]="苦海知崖",
    ["eq2020cp09"]="君莫愁",
    ["eq2020cp10"]="一江同",
    ["eq2020cp11"]="佛霓裳",
    ["eq2020cp12"]="青门引",
    ["eq2020cp13"]="夜飞鹊",
    ["eq2020cp14"]="瑞鹤仙",
    ["eq2020cp15"]="杏花风",
    ["eq2020cp16"]="芙蓉月",
    ["eq2020cp17"]="惜奴娇",
    ["eq2020cp18"]="梦江南",
    ["eq2020cp19"]="绮罗香",
    ["eq2020cp20"]="腊梅花",
    ["eq2020cz01"]="乾坤双月环",
    ["eq2020cz02"]="凝水剑",
    ["eq2020cz03"]="九龙鞭",
    ["eq2020cz04"]="同生琴",
    ["eq2020dwfd01"]="粽叶帽",
    ["eq2020dwfd02"]="翠粽服",
    ["eq2020dwfd03"]="蜜粽链",
    ["eq2020dxcj01"]="飞星棍",
    ["eq2020dy01"]="飞熊剑",
    ["eq2020dy02"]="浮云佩",
    ["eq2020ld01"]="黄牛腰佩",
    ["eq2020ld02"]="钦耕御戒",
    ["eq2020ld03"]="遮阳斗笠",
    ["eq2020ld04"]="白汗小褂",
    ["eq2020ld05"]="凉草轻履",
    ["eq2020ld06"]="丝绸凉裤",
    ["eq2020qm01"]="清明柳",
    ["eq2020qm02"]="柳叶春风刀",
    ["eq2020qm03"]="骤雨棒",
    ["eq2020qm04"]="裁柳细剑",
    ["eq2020qm05"]="寒铁冰锥",
    ["eq2020qm06"]="厉鬼长发",
    ["eq2020qm07"]="鬼门刃",
    ["eq2020qm08"]="魑魅魍魉",
    ["eq2020qx01"]="玉露戒指",
    ["eq2020qx02"]="玉露长袍",
    ["eq2020qx03"]="玉露丝裤",
    ["eq2020qx04"]="玉露护腕",
    ["eq2020qx05"]="玉露银簪",
    ["eq2020qx06"]="玉露短靴",
    ["eq2020qx07"]="玉露腰带",
    ["eq2020qx08"]="玉露腰坠",
    ["eq2020qx09"]="玉露项链",
    ["eq2020qxbc01"]="长相思",
    ["eq2020spring1"]="青蜂钉",
    ["eq2020spring2"]="离别钩",
    ["eq2020spring3"]="羽日袍",
    ["eq2020spring4"]="翠泉链",
    ["eq2020xslb01"]="旋龟",
    ["eq2020xslb02"]="孰湖",
    ["eq2020xslb03"]="鹿蜀",
    ["eq2020xslb04"]="长右",
    ["eq2020xslb05"]="帝江",
    ["eq2020xslb06"]="胜遇",
    ["eq2020xslb07"]="毕方",
    ["eq2020xslb08"]="狸力",
    ["eq2020xslb09"]="虎蛟",
    ["eq2020xslb10"]="天马",
    ["eq2020xslb11"]="穷奇",
    ["eq2020xslb12"]="驳",
    ["eq2020xslb13"]="天狗",
    ["eq2020xslb14"]="狰",
    ["eq2020xslb15"]="数斯",
    ["eq2020xslb16"]="豪彘",
    ["eq2020yuanxiao1"]="天成玉龙戒",
    ["eq2020yuanxiao2"]="鲤跃龙门袍",
    ["eq2020yuanxiao3"]="藏金腕甲",
    ["eq2020yuanxiao4"]="飞云冠",
    ["eq2020yuanxiao5"]="流火之链",
    ["eq2020yuanxiao6"]="腾云快靴",
    ["eq2020yuanxiao7"]="翠蟒腰带",
    ["eq2020yuanxiao8"]="白玉麒麟坠",
    ["eq2020yuanxiao9"]="锦元金丝裤",
    ["eq2020yxy1"]="碧海珍珠链",
    ["eq2020zhd01"]="栉风沐雨",
    ["eq2020zhd02"]="飞熊",
    ["eq2020zhd03"]="骨铃索",
    ["eq2020zhd04"]="犀革缠裹",
    ["eq2020zhd05"]="射天狼",
    ["eq2020zhd06"]="鸟兽率舞",
    ["eq2020zhd07"]="逐日追风",
    ["eq2020zhd08"]="缚虎索",
    ["eq2020zhd09"]="豹雾隐",
    ["eq2020zhd10"]="抓角头巾",
    ["eq2020zhd11"]="素罗袍",
    ["eq2020zhd12"]="水晶环",
    ["eq2020zhd13"]="青玉手镯",
    ["eq2020zhd14"]="青玉戒指",
    ["eq2020zhd15"]="狮蛮玉带",
    ["eq2020zhd16"]="虎魄环坠",
    ["eq2020zhd17"]="平纹素裤",
    ["eq2020zhd18"]="粉底皂靴",
    ["eq2020znqfd01"]="蕴喜坠",
    ["eq2020znqfd02"]="雅庆琴",
    ["eq2020zq01"]="寒月环",
    ["eq2020zq02"]="月轮刃",
    ["eq2020zq03"]="红玉枫叶坠",
    ["eq2020zq04"]="珍珠团圆链",
    ["eq2020zq05"]="婵娟白玉戒",
    ["eq2020zy01"]="招魂铃",
    ["eq2020zy02"]="河灯度孤",
    ["eq2020zy03"]="驭魂佩",
    ["eraseEvilStemIllscanye"]="散殃杜疾残页",
    ["esoterPrimordReturn1"]="玄冥归藏决残篇之一",
    ["esoterPrimordReturn2"]="玄冥归藏决残篇之二",
    ["esoterPrimordReturn3"]="玄冥归藏决残篇之三",
    ["esoterPrimordReturn4"]="玄冥归藏决残篇之四",
    ["esoterPrimordReturn5"]="玄冥归藏决残篇之五",
    ["esoterPrimordReturnbox1"]="玄冥归藏决",
    ["essenceDevoured1"]="万毒蚀魄残篇之一",
    ["essenceDevoured2"]="万毒蚀魄残篇之二",
    ["essenceDevoured3"]="万毒蚀魄残篇之三",
    ["essenceDevoured4"]="万毒蚀魄残篇之四",
    ["essenceDevoured5"]="万毒蚀魄残篇之五",
    ["essenceDevouredbox1"]="万毒蚀魄",
    ["essenceDevouredmiji"]="万毒蚀魄秘籍",
    ["extinguishEvilKarmacanye"]="恶业催灭残页",
    ["extremegreedcanye"]="得寸进尺残页",
    ["extremelystingycanye"]="雁过拔毛残页",
    ["fangchenmigift1"]="实名认证礼",
    ["fangxiangbox1"]="芳香满室礼",
    ["fanshendaocanye"]="回身刀残页",
    ["fanshendaocanyebox1"]="回身刀残页宝箱",
    ["fanyincanye"]="梵音残页",
    ["fb08yshd"]="铁钥匙",
    ["fb41wp001"]="绣花手帕",
    ["fb41wp002"]="密室钥匙",
    ["fb41wp003"]="请帖",
    ["fb41wp004"]="华服",
    ["fb41wp005"]="钱袋",
    ["fb41wp006"]="小包裹",
    ["fb42wp001"]="补药",
    ["fb42wp002"]="破旧草鞋",
    ["fb42wp003"]="无名信件",
    ["fb42wp004"]="腰牌",
    ["fb43wp001"]="四时景",
    ["fb44wp001"]="药方",
    ["fb44wp002"]="药包",
    ["fb44wp003"]="蓝色布包裹",
    ["fb44wp004"]="密信",
    ["fb44wp005"]="醒酒汤药方",
    ["fb44wp006"]="醒酒汤",
    ["fb44wp007"]="红穗",
    ["fb45wp001"]="茶杯",
    ["fb45wp002"]="迷魂散",
    ["fb45wp003"]="沉香木匣",
    ["fb45wp004"]="海生花",
    ["fb46wp001"]="靛蓝玉梳",
    ["fb46wp002"]="银票",
    ["fb46wp003"]="腰牌",
    ["fb46wp004"]="天葵子",
    ["fb47wp001"]="秋露白",
    ["fb47wp002"]="小瓷瓶",
    ["fb47wp003"]="止血草",
    ["fb47wp004"]="解药包",
    ["fb47wp005"]="桂花糕",
    ["fb47wp006"]="木匣",
    ["fb48wp001"]="伏龙衣袍",
    ["fb48wp002"]="药方",
    ["fb48wp003"]="九忧散解药",
    ["fb48wp004"]="一碗水",
    ["fb48wp005"]="武穆遗书",
    ["fb48wp006"]="笔墨纸砚",
    ["fb48wp007"]="九玄续力丹",
    ["fb48wp008"]="生锈的古剑",
    ["fb48wp009"]="伤药",
    ["fb48wp010"]="雄黄粉",
    ["fb48wp011"]="信件",
    ["fb49wp001"]="勾魂草",
    ["fb49wp002"]="热茶",
    ["fb49wp003"]="九息虫蛊解药",
    ["fb49wp004"]="一包药材",
    ["fb50wp001"]="赤练蛇笼",
    ["fb50wp002"]="青瓷瓶",
    ["fb50wp003"]="破旧钱袋",
    ["fb50wp004"]="恭王罪证",
    ["fb50wp005"]="罪证副本",
    ["fb50wp006"]="解毒药丸",
    ["fb50wp007"]="解息丸",
    ["feikufeirongcanye"]="离相寂灭残页",
    ["feiliancanye"]="飞练残页",
    ["feiliancanyebox1"]="飞练残页宝箱",
    ["feilianmiji"]="飞练秘籍",
    ["feilongzaitiancanye"]="龙跃云霄残页",
    ["feixianjianfa"]="飞仙剑法",
    ["feixueliantiancanye"]="雪域围城残页",
    ["feiyingshisanshi"]="飞影十三逝",
    ["feiyingshisanshi1"]="飞影十三逝残篇之一",
    ["feiyingshisanshi2"]="飞影十三逝残篇之二",
    ["feiyingshisanshi3"]="飞影十三逝残篇之三",
    ["feiyingshisanshi4"]="飞影十三逝残篇之四",
    ["feiyingshisanshi5"]="飞影十三逝残篇之五",
    ["fengbaojinxingqu1"]="风暴进行曲残篇之一",
    ["fengbaojinxingqu2"]="风暴进行曲残篇之二",
    ["fengbaojinxingqu3"]="风暴进行曲残篇之三",
    ["fengbaojinxingqu4"]="风暴进行曲残篇之四",
    ["fengbaojinxingqu5"]="风暴进行曲残篇之五",
    ["fengbaojinxingqubox1"]="风暴进行曲",
    ["fengbaomiji"]="风暴秘籍",
    ["fengcelibao001"]="封测心意礼",
    ["fengcelibao002"]="封测心意礼",
    ["fengcelibao003"]="封测心意礼",
    ["fengcelibao004"]="封测心意礼",
    ["fengcelibao005"]="封测心意礼",
    ["fengcelibao006"]="封测心意礼",
    ["fengcelibao007"]="封测心意礼",
    ["fengdingtiannancanye"]="风定天南残页",
    ["fengduitem1"]="五行麻衣",
    ["fenghoucanye"]="封侯残页",
    ["fenghuangsandiantoucanye"]="凤凰三点头残页",
    ["fengleicanye"]="风雷残页",
    ["fengrusongcanye"]="风入松残页",
    ["fenshenfu"]="分身符",
    ["fenshenwuyingcanye"]="分身无影残页",
    ["fenweisanshicanye"]="分威散势残页",
    ["fenxinyihuocanye"]="焚心以火残页",
    ["feslibao01"]="节日福利",
    ["feslibao02"]="节日佳礼",
    ["feslibao03"]="节日豪礼",
    ["feslibao04"]="节日狂欢礼",
    ["feslibao05"]="周年庆礼包",
    ["flameQuenchWindcanye"]="息风长焰残页",
    ["flowCloudsInkSils1"]="流云墨影残篇之一",
    ["flowCloudsInkSils2"]="流云墨影残篇之二",
    ["flowCloudsInkSils3"]="流云墨影残篇之三",
    ["flowCloudsInkSils4"]="流云墨影残篇之四",
    ["flowCloudsInkSils5"]="流云墨影残篇之五",
    ["flowCloudsInkSilsbox1"]="流云墨影",
    ["flute100"]="木笛",
    ["flute200"]="玉竹",
    ["flute300"]="枫语",
    ["flute400"]="清音",
    ["flysandwalkrockcanye"]="飞沙走石残页",
    ["fochencanye"]="佛嗔残页",
    ["foguangpuzhaocanye"]="佛光普照残页",
    ["foldingFlowercanye"]="折花残页",
    ["folunzhuancanye"]="佛转轮残页",
    ["fonddrbingqi001"]="武器",
    ["fonddrbingqi002"]="武器",
    ["fonddrbingqi003"]="武器",
    ["fonddrbingqi004"]="武器",
    ["fonddrbingqi005"]="武器",
    ["fonddrbingqi006"]="武器",
    ["fonddrbingqi007"]="武器",
    ["fonddrbingqi008"]="武器",
    ["fonddrbingqi009"]="武器",
    ["fonddrbingqi010"]="武器",
    ["fonddrbingqi011"]="武器",
    ["fonddrbingqi012"]="武器",
    ["fonddrbingqi013"]="武器",
    ["fonddrbingqi014"]="武器",
    ["fonddrbingqi015"]="武器",
    ["fonddrbingqi016"]="武器",
    ["fonddrbingqi017"]="武器",
    ["fonddrbingqi018"]="武器",
    ["fonddrbingqi019"]="武器",
    ["fonddrbingqi020"]="武器",
    ["fonddrbingqi021"]="武器",
    ["fonddrbingqi022"]="武器",
    ["fonddrbingqi023"]="武器",
    ["fonddrbingqi024"]="武器",
    ["fonddrbingqi025"]="武器",
    ["fonddrbingqi026"]="武器",
    ["fonddrbingqi027"]="武器",
    ["fonddrbingqi028"]="武器",
    ["fonddrwp1"]="馒头",
    ["fonddrwp10"]="灵芝",
    ["fonddrwp11"]="玉滋丹",
    ["fonddrwp12"]="风华玉露丹",
    ["fonddrwp2"]="止血散",
    ["fonddrwp3"]="续脉膏",
    ["fonddrwp4"]="跌打酒",
    ["fonddrwp5"]="金创药",
    ["fonddrwp6"]="水袋",
    ["fonddrwp7"]="云雾茶",
    ["fonddrwp8"]="熊胆",
    ["fonddrwp9"]="黑珍珠",
    ["footballgift1"]="总决赛助力礼",
    ["forbearancePairSword1"]="隐龙出渊剑法残篇之一",
    ["forbearancePairSword2"]="隐龙出渊剑法残篇之二",
    ["forbearancePairSword3"]="隐龙出渊剑法残篇之三",
    ["forbearancePairSword4"]="隐龙出渊剑法残篇之四",
    ["forbearancePairSword5"]="隐龙出渊剑法残篇之五",
    ["fourStarWardMidcanye"]="四星守中残页",
    ["fourwillowxingwu"]="四柳印",
    ["fozaixintoucanye"]="佛在心头残页",
    ["frenzBoneWhip1"]="狂骨鞭法残篇之一",
    ["frenzBoneWhip2"]="狂骨鞭法残篇之二",
    ["frenzBoneWhip3"]="狂骨鞭法残篇之三",
    ["frenzBoneWhip4"]="狂骨鞭法残篇之四",
    ["frenzBoneWhip5"]="狂骨鞭法残篇之五",
    ["frenzBoneWhipbox1"]="狂骨鞭法",
    ["freshgift1"]="萌新助力礼",
    ["fuben11-20"]="副本11-20",
    ["fuben21-30"]="副本21-30",
    ["fuben31-35"]="副本31-35",
    ["fuben36-40"]="副本36-40",
    ["fuben46-50"]="副本46-50",
    ["fucanglongcanye"]="缚苍龙残页",
    ["fuelbox1"]="燧人氏煤炭箱",
    ["fuelbox2"]="融铁煤箱",
    ["fuelbox3"]="无烟煤箱",
    ["fuelbox4"]="云香碳箱",
    ["fuelbox5"]="古木碳箱",
    ["fuguozhizhicanye"]="复国之志残页",
    ["fuhuibaoxiang1"]="福惠宝箱",
    ["fuhuibaoxiang2"]="福惠宝箱",
    ["fuhuibaoxiang3"]="福惠宝箱",
    ["fuhuibaoxiang4"]="福惠宝箱",
    ["fuhuibaoxiang5"]="福惠宝箱",
    ["fujicanye"]="扶乩残页",
    ["furyDeludeAfflictcanye"]="嗔痴乱意残页",
    ["fusuzhifengcanye"]="复苏之风残页",
    ["fusuzhifengcanyebox1"]="复苏之风残页宝箱",
    ["fuxuecanye"]="拂穴残页",
    ["fuyuandan"]="福缘丹",
    ["fuyuandanXiao"]="福缘丹",
    ["fuyuandanlihe1"]="福缘丹礼盒",
    ["fuyuandanlihe2"]="福缘丹宝箱",
    ["fuzhuduanzao1"]="赤日石",
    ["fuzhuduanzao2"]="玄重水",
    ["fuzhuduanzao3"]="精碳",
    ["fuzhuduanzao4"]="寒髓",
    ["fuzhuduanzao5"]="黄铜",
    ["fuzhuduanzao6"]="铁块",
    ["fuzhuduanzao7"]="磁石",
    ["fuzhuduanzao8"]="青金矿",
    ["gaibang1"]="丐帮低级残页",
    ["gaibang2"]="丐帮中级残页",
    ["gaibang3"]="丐帮高级残页",
    ["gaibang4"]="丐帮顶级残页",
    ["gaibang5"]="丐帮高级残页",
    ["gaibangwupin1"]="混元袋",
    ["gaibangwupin2"]="四海钵",
    ["gaibangxinwu"]="逐犬",
    ["ganenjielibao1"]="感恩节礼包",
    ["ganxieyouni1"]="感谢有你礼盒",
    ["gaojibaoxiang1"]="精致的宝箱",
    ["gatekey"]="石门钥匙",
    ["gdnGenDmncanye"]="艮煞镇元残页",
    ["geludaofa"]="问鼎刀法",
    ["geludaofa1"]="问鼎刀法残篇之一",
    ["geludaofa2"]="问鼎刀法残篇之二",
    ["geludaofa3"]="问鼎刀法残篇之三",
    ["geludaofa4"]="问鼎刀法残篇之四",
    ["geludaofa5"]="问鼎刀法残篇之五",
    ["gelumiji"]="问鼎秘籍",
    ["ghstStlHvnStep1"]="窃天鬼步残篇之一",
    ["ghstStlHvnStep2"]="窃天鬼步残篇之二",
    ["ghstStlHvnStep3"]="窃天鬼步残篇之三",
    ["ghstStlHvnStep4"]="窃天鬼步残篇之四",
    ["ghstStlHvnStep5"]="窃天鬼步残篇之五",
    ["ghstStlHvnStepbox1"]="窃天鬼步",
    ["gnitem01"]="饺子",
    ["gnitem02"]="糍粑",
    ["gnitem03"]="春饼",
    ["gnitem04"]="豌豆黄儿",
    ["gnitem05"]="笑口枣",
    ["gnitem06"]="伦教糕",
    ["gnitem07"]="粘豆包",
    ["gnitem08"]="油角",
    ["gnitem09"]="糖葫芦",
    ["gnitem10"]="馄饨",
    ["gnitem11"]="茶汤",
    ["gnitem12"]="猫耳朵",
    ["gnitem13"]="炒米饼",
    ["gnitem14"]="年糕",
    ["gnitem15"]="糖环",
    ["gnitem16"]="野鸡",
    ["gnitem17"]="炮仗",
    ["gnitem18"]="画鸡",
    ["gnitem19"]="松枝",
    ["gnitem20"]="羊",
    ["gnitem21"]="祭酒",
    ["gnitem22"]="煎饼",
    ["gnitem23"]="剪纸",
    ["gnitem24"]="乾坤袋",
    ["gnitem25"]="贺贴",
    ["gnitem26"]="压岁钱",
    ["gnitem27"]="春贴",
    ["gnitem28"]="钱袋",
    ["gnitem29"]="拜年礼",
    ["gnitem30"]="道具",
    ["gnitem31"]="鲤鱼",
    ["gnitem32"]="草鱼",
    ["gnitem33"]="鸡蛋",
    ["gnitem34"]="生菜",
    ["gnjiangitem1"]="精美小盒（静心丸）",
    ["gnjiangitem2"]="精美小盒（天香玉露）",
    ["gnjiangitem3"]="精美小盒（潜能丹）",
    ["gnjiangitem4"]="精美小盒（流云甘露）",
    ["gnzitem1"]="集福帽",
    ["gnzitem10"]="踏春靴",
    ["gnzitem11"]="芳春带",
    ["gnzitem12"]="小灯笼",
    ["gnzitem2"]="鸿富袍",
    ["gnzitem3"]="鸿富裤",
    ["gnzitem4"]="福瑞带",
    ["gnzitem5"]="钱坠子",
    ["gnzitem6"]="福瑞鞋",
    ["gnzitem7"]="迎春帽",
    ["gnzitem8"]="朝春裳",
    ["gnzitem9"]="朝春裤",
    ["goldCrowPulsecanye"]="金乌镇脉诀残页",
    ["gongqibubeicanye"]="攻其不备残页",
    ["gongqibubeimiji"]="攻其不备秘籍",
    ["gongxiandian100"]="宝玉",
    ["gouniandaoju1"]="啸天链",
    ["goupigao"]="狗皮膏",
    ["grabwindtoadhand1"]="蟾影捕风手残篇之一",
    ["grabwindtoadhand2"]="蟾影捕风手残篇之二",
    ["grabwindtoadhand3"]="蟾影捕风手残篇之三",
    ["grabwindtoadhand4"]="蟾影捕风手残篇之四",
    ["grabwindtoadhand5"]="蟾影捕风手残篇之五",
    ["greenWindHuan1"]="青岚环诀残篇之一",
    ["greenWindHuan2"]="青岚环诀残篇之二",
    ["greenWindHuan3"]="青岚环诀残篇之三",
    ["greenWindHuan4"]="青岚环诀残篇之四",
    ["greenWindHuan5"]="青岚环诀残篇之五",
    ["greenWindHuanbox"]="青岚环诀",
    ["guanfu1"]="官府低级残页",
    ["guanfu2"]="官府中级残页",
    ["guanfu3"]="官府高级残页",
    ["guanfu4"]="官府顶级残页",
    ["guanfu5"]="官府中级残页",
    ["guanfu6"]="官府高级残页",
    ["guanfugongwen"]="官府公文",
    ["guanfuwupin1"]="尚方宝剑",
    ["guanfuwupin2"]="海捕文书",
    ["guanfuxinwu"]="敕令",
    ["guanzhanggift1"]="朱馆主的馈赠",
    ["guanzhangthanks1"]="馆主的谢礼",
    ["guanzhangthanks2"]="馆主的谢礼",
    ["guanzhangthanks3"]="馆主的谢礼",
    ["guanzhangthanks4"]="馆主的谢礼",
    ["guanzhangthanks5"]="馆主的谢礼",
    ["guanzhangthanks6"]="馆主的谢礼",
    ["guanzhangthanks7"]="馆主的谢礼",
    ["guanzhangthanks8"]="馆主的谢礼",
    ["guhunyeguijiangli1"]="魂石",
    ["guhunyeguijiangli2"]="紫魂石",
    ["guiguzishuhe1"]="鬼谷子书盒",
    ["guiyekucanye"]="鬼夜哭残页",
    ["guiyuantunacanye"]="归元吐纳残页",
    ["guiyuefudai1"]="桂月福袋",
    ["guizi001"]="木柜",
    ["guizi002"]="铁柜",
    ["guizi003"]="包铜柜",
    ["guizi004"]="多宝格",
    ["guizi005"]="小柜",
    ["guizi006"]="书架",
    ["guizi007"]="品字栏架格",
    ["guizi008"]="描金多宝格",
    ["guizi009"]="云龙方角柜",
    ["guizi010"]="鎏金小柜",
    ["guizi011"]="竹节雕鸟柜",
    ["guizi012"]="杉木直棂架",
    ["guizi013"]="紫檀云纹柜",
    ["guizi014"]="黄梨八宝柜",
    ["gumu1"]="问情宫低级残页",
    ["gumu2"]="问情宫中级残页",
    ["gumu3"]="问情宫高级残页",
    ["gumu4"]="问情宫顶级残页",
    ["gumu5"]="问情宫高级残页",
    ["gumuwupin1"]="寒蜂蜜",
    ["gumuwupin2"]="寒蜂针",
    ["gumuxinwu"]="寒蜂",
    ["gumuyuetehui"]="问情宫(月特惠)",
    ["gun100"]="竹棒",
    ["gun101"]="玉竹棒",
    ["gun102"]="长棍",
    ["gun103"]="铁棒",
    ["gun104"]="齐眉棍",
    ["gun105"]="铁枪",
    ["gun106"]="灵蛇杖",
    ["gun107"]="手杖",
    ["gun108"]="熟铜棍",
    ["gun109"]="盘龙棍",
    ["gun110"]="八卦棍",
    ["gun111"]="静心",
    ["gun112"]="秋风",
    ["gun113"]="断龙",
    ["gun114"]="天绝棍",
    ["gun115"]="地煞棍",
    ["gun116"]="天地棍",
    ["gun117"]="鬼骨",
    ["gun118"]="龙胆亮银枪",
    ["gun119"]="镇铁齐眉棍",
    ["gun120"]="纹筋腾蛇棍",
    ["gun121"]="方天画戟",
    ["gun122"]="八宝陀龙枪",
    ["gun200"]="碧玉擀面棒",
    ["gun300"]="虎头杖",
    ["guoniansongli1"]="字画",
    ["guoniansongli10"]="瓷器",
    ["guoniansongli2"]="锦缎",
    ["guoniansongli3"]="龙井茶",
    ["guoniansongli4"]="宝剑",
    ["guoniansongli5"]="宝刀",
    ["guoniansongli6"]="画扇",
    ["guoniansongli7"]="夜明珠",
    ["guoniansongli8"]="盆景",
    ["guoniansongli9"]="女儿红",
    ["guoqingfudai1"]="国庆福袋",
    ["guzhuaocanye"]="孤竹傲残页",
    ["guzhuaocanyebox1"]="孤竹傲残页宝箱",
    ["guzhuyizhicanye"]="孤注一掷残页",
    ["gzbian001"]="谢秋娘",
    ["haijing1"]="海鲸帮低级残页",
    ["haijing2"]="海鲸帮中级残页",
    ["haijing3"]="海鲸帮高级残页",
    ["haijing4"]="海鲸帮顶级残页",
    ["haijing5"]="海鲸帮中级残页",
    ["haijing6"]="海鲸帮高级残页",
    ["haijing7"]="海鲸帮顶级残页",
    ["haijingbangyuetehui"]="海鲸帮(月特惠)",
    ["haijingwupin1"]="金刚叉",
    ["haijingwupin2"]="怒海令",
    ["haijingxinwu"]="浮水",
    ["hallucinogenicPoisonFogcanye"]="迷心瘴雾残页",
    ["hama"]="蟾蜍",
    ["hanbingguizhua1"]="寒冰鬼抓",
    ["hanbingguizhua2"]="寒冰鬼抓残篇之一",
    ["hanbingguizhua3"]="寒冰鬼抓残篇之二",
    ["hanbingguizhua4"]="寒冰鬼抓残篇之三",
    ["hanbingguizhua5"]="寒冰鬼抓残篇之四",
    ["hantangduhecanye"]="寒塘渡鹤残页",
    ["hanyeshacanye"]="寒夜杀残页",
    ["haolixingcanye"]="蒿里行残页",
    ["hddj0101"]="桂花酿",
    ["hddj0102"]="烧刀子",
    ["hddj0103"]="一袋面粉",
    ["hddj0104"]="兔子灯",
    ["hddj0106"]="鲤鱼灯",
    ["hddj0107"]="钱袋",
    ["heibaitongchi"]="黑白通吃",
    ["heishasishijiuzhua1"]="黑煞四十九爪",
    ["heishasishijiuzhua2"]="黑煞四十九爪残篇之一",
    ["heishasishijiuzhua3"]="黑煞四十九爪残篇之二",
    ["heishasishijiuzhua4"]="黑煞四十九爪残篇之三",
    ["heishasishijiuzhua5"]="黑煞四十九爪残篇之四",
    ["hengsaoqianjuncanye"]="横扫千军残页",
    ["heze1"]="涸泽",
    ["hideEssenceRecedeFormcanye"]="素隐敛形残页",
    ["hidingSkyStride1"]="天藏步残篇之一",
    ["hidingSkyStride2"]="天藏步残篇之二",
    ["hidingSkyStride3"]="天藏步残篇之三",
    ["hidingSkyStride4"]="天藏步残篇之四",
    ["hidingSkyStride5"]="天藏步残篇之五",
    ["hidingSkyStridebox1"]="天藏步",
    ["hidingSkyStridemiji"]="天藏步秘籍",
    ["home3yearbox1"]="迎来送往礼盒",
    ["homebw1"]="精致宝匣",
    ["homebw2"]="上等金器",
    ["homebw3"]="中等玉佩",
    ["homebw4"]="苏杭绸缎",
    ["homegift001"]="龙兴之地礼",
    ["homegift002"]="洞天福地礼",
    ["homemoney1500"]="银票票据(1500)",
    ["homemoney200"]="银票票据(200)",
    ["homemoney2500"]="银票票据(2500)",
    ["homemoney5000"]="银票票据(5000)",
    ["hongdou"]="红豆",
    ["hongdounuomiliao"]="红豆糯米料",
    ["houfaxianzhicanye"]="后发先至残页",
    ["huadiecanye"]="化蝶残页",
    ["huagongcanye"]="七星化功残页",
    ["huagumianzhang1"]="蚀骨掌法",
    ["huakaibingdicanye"]="花开并蒂残页",
    ["huangjin"]="金元宝",
    ["huangtinghuijiancanye"]="黄庭慧剑残页",
    ["huanjianjuecanye"]="幻剑诀残页",
    ["huashan1"]="华山低级残页",
    ["huashan2"]="华山中级残页",
    ["huashan3"]="华山高级残页",
    ["huashan4"]="华山顶级残页",
    ["huashan5"]="华山高级残页",
    ["huashan6"]="华山顶级残页",
    ["huashanwupin1"]="白云剑",
    ["huashanwupin2"]="云华秘籍",
    ["huashanxinwu"]="混元",
    ["huaxuyin1"]="华胥引残篇之一",
    ["huaxuyin2"]="华胥引残篇之二",
    ["huaxuyin3"]="华胥引残篇之三",
    ["huaxuyin4"]="华胥引残篇之四",
    ["huaxuyin5"]="华胥引残篇之五",
    ["huaxuyinbox"]="华胥引",
    ["hucangcanye"]="狐藏残页",
    ["hucangcanyelihe1"]="狐藏残页礼盒",
    ["huimaqiangcanye"]="回马枪残页",
    ["huimengcanye"]="回梦残页",
    ["huirongdan"]="毁容丹",
    ["huiyanfeiwucanye"]="回雁飞舞残页",
    ["hujiadaofa1"]="白衣卿相刀",
    ["hujiadaofa1a"]="白衣卿相刀残篇之一",
    ["hujiadaofa1b"]="白衣卿相刀残篇之二",
    ["hujiadaofa1c"]="白衣卿相刀残篇之三",
    ["hujiadaofa1d"]="白衣卿相刀残篇之四",
    ["hujiadaofa1e"]="白衣卿相刀残篇之五",
    ["hujiadaofabox1"]="子鼠白衣卿相刀盒",
    ["hundLegPiercSoulHook1"]="百足刺魂钩残篇之一",
    ["hundLegPiercSoulHook2"]="百足刺魂钩残篇之二",
    ["hundLegPiercSoulHook3"]="百足刺魂钩残篇之三",
    ["hundLegPiercSoulHook4"]="百足刺魂钩残篇之四",
    ["hundLegPiercSoulHook5"]="百足刺魂钩残篇之五",
    ["hundLegPiercSoulHookbox1"]="百足刺魂钩",
    ["hunduancanye"]="魂断残页",
    ["hunduancanyebox1"]="魂断残页宝箱",
    ["hunduanmiji"]="魂断秘籍",
    ["hunpofeiyangcanye"]="神魂不定残页",
    ["hunranyijiancanye"]="浑然一剑残页",
    ["hunyuanwujicanye"]="混元无极残页",
    ["hushenyouqiancanye"]="护身游潜残页",
    ["hushou001"]="采桑子",
    ["huxinjuecanye"]="护心诀残页",
    ["immolCallMystic1"]="丰沮道藏残篇之一",
    ["immolCallMystic2"]="丰沮道藏残篇之二",
    ["immolCallMystic3"]="丰沮道藏残篇之三",
    ["immolCallMystic4"]="丰沮道藏残篇之四",
    ["immolCallMystic5"]="丰沮道藏残篇之五",
    ["immolCallMysticbox1"]="丰沮道藏",
    ["immolGetAtkcanye"]="化身降神残页",
    ["inchAheadBladecanye"]="寸锋先至残页",
    ["inchGleamStrid1"]="寸芒行残篇之一",
    ["inchGleamStrid2"]="寸芒行残篇之二",
    ["inchGleamStrid3"]="寸芒行残篇之三",
    ["inchGleamStrid4"]="寸芒行残篇之四",
    ["inchGleamStrid5"]="寸芒行残篇之五",
    ["inchGleamStridbox1"]="寸芒行",
    ["indomitablecanye"]="临难不屈残页",
    ["inkSilsProfAuracanye"]="墨影浩气残页",
    ["inkSilsProfAuracanyebox1"]="墨影浩气秘籍",
    ["innatePointSwitch1"]="易天诀残篇之一",
    ["innatePointSwitch2"]="易天诀残篇之二",
    ["innatePointSwitch3"]="易天诀残篇之三",
    ["innatePointSwitch4"]="易天诀残篇之四",
    ["innatePointSwitch5"]="易天诀残篇之五",
    ["innatePointSwitchbox"]="易天诀",
    ["introspectAwakencanye"]="禅因自照残页",
    ["iosfufei1"]="江湖风雨礼",
    ["iosfufei2"]="初窥门径礼盒",
    ["iosfufei3"]="略有小成礼盒",
    ["iosfufei4"]="心领神会礼盒",
    ["iosfufei5"]="豁然贯通礼盒",
    ["iosfufei6"]="傲视群雄礼盒",
    ["iosfufei7"]="一代宗师礼盒",
    ["itavanaBreakBarrier1"]="寒林尊破障残篇之一",
    ["itavanaBreakBarrier2"]="寒林尊破障残篇之二",
    ["itavanaBreakBarrier3"]="寒林尊破障残篇之三",
    ["itavanaBreakBarrier4"]="寒林尊破障残篇之四",
    ["itavanaBreakBarrier5"]="寒林尊破障残篇之五",
    ["item01_01"]="布衣",
    ["item01_02"]="长剑",
    ["item01_03"]="柴刀",
    ["item01_04"]="短剑",
    ["item01_05"]="箱子",
    ["item01_06"]="书信",
    ["item01_07"]="装满水的水桶",
    ["item01_08"]="步辇图",
    ["item01_09"]="沉重的木头",
    ["item01_10"]="钥匙",
    ["item01_11"]="玉带",
    ["item01_12"]="官府推荐信",
    ["item02_01"]="银子",
    ["item02_02"]="侠客江湖旅",
    ["item02_03"]="财物",
    ["item02_04"]="银子",
    ["item02_05"]="凭证",
    ["item02_06"]="破碎的衣服碎片",
    ["item02_07"]="银子",
    ["item02_08"]="陈年女儿香",
    ["item02_09"]="包袱",
    ["item02_10"]="钥匙",
    ["item02_11"]="奇怪的包裹",
    ["item02_12"]="百草经",
    ["item02_13"]="毒方",
    ["item02_14"]="狗肉",
    ["item02_15"]="解药",
    ["item02_16"]="灰烬",
    ["item02_17"]="空的水桶",
    ["item02_18"]="盛满水的桶",
    ["item02_19"]="豌豆",
    ["item02_20"]="窝窝头",
    ["item02_21"]="水晶",
    ["item02_22"]="豆腐脑",
    ["item02_23"]="豌豆炒肉(焦)",
    ["item02_24"]="豌豆炒肉",
    ["item02_25"]="竹篮",
    ["item02_26"]="竹篮",
    ["item02_27"]="竹篮",
    ["item02_28"]="竹篮",
    ["item02_29"]="竹篮",
    ["item02_30"]="竹篮",
    ["item02_31"]="竹篮",
    ["item03_01"]="竹篮",
    ["item03_02"]="鲜鱼",
    ["item03_03"]="皮球",
    ["item03_04"]="红绳",
    ["item03_05"]="古籍",
    ["item03_06"]="金条",
    ["item03_07"]="灯台",
    ["item03_08"]="奇特石头",
    ["item03_09"]="密封的书信",
    ["item03_10"]="密封的书信",
    ["item03_11"]="密封的书信",
    ["item03_12"]="密封的书信",
    ["item03_13"]="密封的书信",
    ["item03_14"]="鼓鼓的荷包",
    ["item03_15"]="鼓鼓的荷包",
    ["item03_16"]="鼓鼓的荷包",
    ["item03_17"]="鼓鼓的荷包",
    ["item03_18"]="鼓鼓的荷包",
    ["item03_19"]="铁钥匙",
    ["item03_20"]="铜钥匙",
    ["item03_200"]="固元丹",
    ["item03_21"]="银钥匙",
    ["item03_22"]="金钥匙",
    ["item03_23"]="玉钥匙",
    ["item03_24"]="龙纹鱼竿",
    ["item04_01"]="商人的货物",
    ["item04_02"]="止血的草药",
    ["item04_03"]="银子",
    ["item04_04"]="银子",
    ["item04_05"]="镖物",
    ["item04_06"]="秘籍",
    ["item04_08"]="纸条",
    ["item04_10"]="书信",
    ["item04_11"]="铁锤",
    ["item04_12"]="木柴",
    ["item04_13"]="徽章",
    ["item04_14"]="铁木盒",
    ["item04_15"]="泛黄的信纸",
    ["item05_01"]="残破的书",
    ["item05_02"]="钱袋",
    ["item05_03"]="银子",
    ["item05_04"]="玉簪",
    ["item05_05"]="银子",
    ["item05_06"]="心斋御虚功",
    ["item05_07"]="书信",
    ["item05_08"]="书信",
    ["item05_09"]="狗肉",
    ["item05_10"]="书信",
    ["item06_01"]="止血草",
    ["item06_02"]="金疮药",
    ["item06_03"]="银子",
    ["item06_05"]="装满水的水桶",
    ["item06_06"]="花雕酒",
    ["item06_07"]="米饭",
    ["item06_08"]="荀书的手书",
    ["item06_09"]="铁匠的宝盒",
    ["item06_200"]="布偶",
    ["item07_01"]="斩魂刀",
    ["item07_02"]="银子",
    ["item07_03"]="尸体",
    ["item07_04"]="陈年汾酒",
    ["item07_05"]="马",
    ["item07_06"]="夺命枪",
    ["item07_07"]="阎王斧",
    ["item07_08"]="散魄鞭",
    ["item07_09"]="佛珠",
    ["item07_10"]="判官笔",
    ["item07_11"]="人皮",
    ["item07_12"]="檀木佛珠",
    ["item07_13"]="烈芒",
    ["item07_14"]="玉筷",
    ["item07_15"]="地图",
    ["item08_01"]="信",
    ["item08_02"]="银子",
    ["item08_04"]="银杏果",
    ["item08_05"]="苦丁茶",
    ["item08_06"]="蜘蛛卵",
    ["item09_03"]="钱袋",
    ["item09_04"]="银子",
    ["item09_05"]="银子",
    ["item09_06"]="玉坠",
    ["item09_07"]="银子",
    ["item09_08"]="松饼",
    ["item09_09"]="万金油",
    ["item09_10"]="雨花石",
    ["item09_11"]="金项链",
    ["item10_01"]="糖葫芦",
    ["item10_02"]="银子",
    ["item10_03"]="缉拿令牌",
    ["item10_04"]="银子",
    ["item10_05"]="书信",
    ["item10_06"]="精钢剑",
    ["item10_07"]="锦帕",
    ["item10_08"]="鸡骨头",
    ["item10_09"]="莲子糕",
    ["item10_10"]="黑龙鞭",
    ["item10_11"]="鬼刀",
    ["item10_12"]="告示",
    ["item10_13"]="青玉杖",
    ["item10_14"]="玉牌",
    ["item11_01"]="玉佩",
    ["item11_02"]="玉珏",
    ["item11_03"]="银子",
    ["item11_04"]="宣纸",
    ["item11_05"]="七殇",
    ["item11_06"]="韩虎的随身物",
    ["item11_07"]="青霜",
    ["item11_08"]="玉佩",
    ["item11_09"]="石头",
    ["item11_10"]="钱袋",
    ["item12_01"]="银枪",
    ["item12_02"]="天峰剑",
    ["item12_03"]="玉香醇",
    ["item12_04"]="喜糖",
    ["item12_05"]="告示",
    ["item12_06"]="令牌",
    ["item12_07"]="令牌",
    ["item13_01"]="令牌",
    ["item13_02"]="银子",
    ["item13_03"]="书信",
    ["item13_04"]="银子",
    ["item13_05"]="抄写好的经书",
    ["item13_06"]="银子",
    ["item13_07"]="银子",
    ["item13_10"]="湛卢",
    ["item13_11"]="馒头",
    ["item13_12"]="硝石粉",
    ["item13_13"]="树苗",
    ["item13_14"]="古董",
    ["item13_15"]="银子",
    ["item13_16"]="银子",
    ["item14_01"]="银子",
    ["item14_02"]="药",
    ["item14_03"]="银子",
    ["item14_04"]="花生糕",
    ["item14_09"]="囚龙棒",
    ["item14_10"]="木钗",
    ["item14_11"]="馒头",
    ["item14_12"]="茶水",
    ["item14_13"]="银子",
    ["item14_14"]="银子",
    ["item15_01"]="银子",
    ["item15_02"]="玉钗",
    ["item15_03"]="断裂的玉佩",
    ["item15_05"]="银子",
    ["item15_06"]="烧鸡",
    ["item15_07"]="断裂的玉佩",
    ["item15_08"]="龙形玉珏",
    ["item15_09"]="步瑶",
    ["item15_10"]="祛湿药",
    ["item15_11"]="青鸾刀",
    ["item15_12"]="钱模",
    ["item15_13"]="碎布",
    ["item15_14"]="书籍",
    ["item15_15"]="人骨",
    ["item15_16"]="春还刀",
    ["item15_17"]="小折扇",
    ["item15_18"]="玉佩",
    ["item15_200"]="铜钥匙",
    ["item15_201"]="守墓人的谢礼",
    ["item16_01"]="酒",
    ["item16_02"]="朱果",
    ["item16_03"]="黄石谱",
    ["item16_04"]="血棋衣",
    ["item16_05"]="洛神赋图",
    ["item16_06"]="书",
    ["item16_07"]="貔貅印",
    ["item16_08"]="秘籍",
    ["item16_09"]="秘籍",
    ["item17_01"]="秘籍",
    ["item17_02"]="银子",
    ["item17_03"]="铲子",
    ["item17_04"]="药盒",
    ["item17_05"]="黄金棍",
    ["item17_06"]="鎏银短刀",
    ["item17_07"]="陈年汾酒",
    ["item17_08"]="陈年汾酒",
    ["item18_01"]="陈年汾酒",
    ["item18_02"]="香囊",
    ["item18_03"]="银子",
    ["item18_04"]="银子",
    ["item18_05"]="银子",
    ["item18_06"]="银子",
    ["item18_07"]="松果",
    ["item18_08"]="木雕",
    ["item18_09"]="寒霜",
    ["item18_10"]="乘风剑",
    ["item18_11"]="龙渊剑",
    ["item18_12"]="金丝雀",
    ["item18_13"]="麻雀",
    ["item18_14"]="八哥",
    ["item18_15"]="杜鹃",
    ["item18_16"]="皮球",
    ["item19_01"]="皮球",
    ["item19_02"]="银子",
    ["item19_03"]="铁锤",
    ["item19_04"]="竹清剑",
    ["item19_05"]="兰心剑",
    ["item19_06"]="雷动剑",
    ["item19_07"]="风鸣剑",
    ["item200_01"]="钱袋",
    ["item200_02"]="盛唐阁地图",
    ["item200_03"]="盛唐阁钥匙",
    ["item201_01"]="肉包子",
    ["item201_02"]="香烛",
    ["item201_03"]="布娃娃",
    ["item201_04"]="彼岸花",
    ["item201_05"]="孟婆汤",
    ["item201_06"]="阴阳镜",
    ["item201_07"]="冥酒",
    ["item201_08"]="铜钱",
    ["item201_09"]="夜游令",
    ["item201_10"]="冥河水",
    ["item201_11"]="瓒枯木",
    ["item201_12"]="剪纸",
    ["item201_13"]="红衣",
    ["item201_14"]="馒头",
    ["item201_15"]="草蚱蜢",
    ["item201_16"]="襁褓",
    ["item201_17"]="废弃的祭品",
    ["item201_17new21"]="祭品",
    ["item201_18"]="鬼身文书",
    ["item201_19"]="傀儡娃娃",
    ["item201_20"]="双鱼玉佩",
    ["item201_21"]="残破的玉佩",
    ["item201_22"]="通行文书",
    ["item201_23"]="潘玉麟糖粥",
    ["item201_24"]="潘玉麟糖粥",
    ["item201_25"]="潘玉麟糖粥",
    ["item204_01"]="潘玉麟糖粥",
    ["item204_02"]="爆鱼面",
    ["item204_03"]="哑巴生煎",
    ["item204_04"]="梅花糕",
    ["item204_05"]="海棠糕",
    ["item204_06"]="糯米汤圆",
    ["item204_07"]="咸蛋肉粽",
    ["item204_08"]="小馄饨",
    ["item204_09"]="鸡头米羹",
    ["item204_10"]="豆腐花",
    ["item204_11"]="梅菜扣肉饼",
    ["item204_12"]="画糖人",
    ["item204_13"]="葱包桧",
    ["item204_14"]="西湖藕粉",
    ["item204_15"]="麻球",
    ["item204_16"]="奖卷(碎银)",
    ["item204_17"]="奖卷(醉梦生)",
    ["item204_18"]="奖卷(静心丸)",
    ["item204_19"]="奖卷(天香玉露)",
    ["item204_20"]="奖卷(潜能丹)",
    ["item204_21"]="奖卷(经脉丹)",
    ["item204_22"]="奖卷(高级残页)",
    ["item204_23"]="奖卷(渡元丹)",
    ["item204_24"]="糖人(鼠)",
    ["item204_25"]="糖人(牛)",
    ["item204_26"]="糖人(虎)",
    ["item204_27"]="糖人(兔)",
    ["item204_28"]="糖人(龙)",
    ["item204_29"]="糖人(蛇)",
    ["item204_30"]="糖人(马)",
    ["item204_31"]="糖人(羊)",
    ["item204_32"]="糖人(猴)",
    ["item204_33"]="糖人(鸡)",
    ["item204_34"]="糖人(狗)",
    ["item204_35"]="糖人(猪)",
    ["item204_36"]="风车",
    ["item204_37"]="拨浪鼓",
    ["item204_38"]="酒葫芦",
    ["item204_39"]="金锁",
    ["item204_40"]="平安符",
    ["item204_41"]="玉扳指",
    ["item204_42"]="高跷",
    ["item204_43"]="舞狮服",
    ["item204_44"]="舞狮裤",
    ["item204_45"]="同心结",
    ["item204_46"]="百花香囊",
    ["item204_47"]="斗笠",
    ["item204_48"]="蓑衣",
    ["item204_49"]="大鹏",
    ["item204_50"]="白虎",
    ["item204_51"]="寿龟",
    ["item204_52"]="银龙",
    ["item204_53"]="锦鲤",
    ["item204_54"]="灵鹿",
    ["item204_55"]="玉兔",
    ["item204_56"]="飞鸢",
    ["item204_57"]="凤凰来仪",
    ["item204_58"]="月饼",
    ["item204_59"]="钱袋",
    ["item204_60"]="孔明灯",
    ["item204_61"]="名士月饼",
    ["item205_01"]="红丝纤绳",
    ["item205_02"]="金缕衣",
    ["item205_03"]="玛瑙金戒",
    ["item205_04"]="五彩霞衣",
    ["item205_05"]="帷帽",
    ["item205_06"]="红腰带",
    ["item205_07"]="侠客履",
    ["item205_08"]="英雄巾",
    ["item205_09"]="朱红大带",
    ["item205_10"]="朱红玄衣",
    ["item205_11"]="朱红蔽膝",
    ["item205_12"]="朱红赤舄",
    ["item205_13"]="盘龙木雕",
    ["item20_02"]="银子",
    ["item20_03"]="金字令牌",
    ["item20_04"]="定制的武器",
    ["item20_05"]="书籍",
    ["item20_06"]="书信",
    ["item20_07"]="补药",
    ["item20_08"]="书信",
    ["item20_09"]="白虎腰带",
    ["item20_10"]="钱袋",
    ["item20_11"]="稀粥",
    ["item20_12"]="即墨老酒",
    ["item20_13"]="肺痨药",
    ["item20_14"]="乌头",
    ["item20_15"]="解药",
    ["item20_16"]="狐狸皮",
    ["item20_200"]="清茶",
    ["item21_01"]="武当秘籍",
    ["item21_02"]="桃子",
    ["item21_03"]="黄金",
    ["item21_04"]="枣糕",
    ["item21_07"]="面具",
    ["item21_08"]="书信",
    ["item21_09"]="云铁",
    ["item21_10"]="尸体",
    ["item21_11"]="解毒药",
    ["item21_12"]="弓箭",
    ["item21_13"]="兔子",
    ["item21_14"]="鹿皮",
    ["item21_15"]="菩斯曲蛇蛇胆",
    ["item21_16"]="菩斯曲蛇蛇胆",
    ["item21_17"]="菩斯曲蛇蛇胆",
    ["item22_01"]="菩斯曲蛇蛇胆",
    ["item22_02"]="菩斯曲蛇蛇胆（极品）",
    ["item22_03"]="木剑",
    ["item22_04"]="兔子",
    ["item22_05"]="野鸡",
    ["item22_200"]="肚兜",
    ["item22_201"]="皱巴巴的纸",
    ["item23_01"]="包裹",
    ["item23_02"]="黄金",
    ["item23_03"]="桂花糕",
    ["item23_04"]="无魂草",
    ["item23_05"]="青色香囊",
    ["item23_06"]="香烟竹炭",
    ["item23_07"]="木牌",
    ["item23_08"]="玉簪",
    ["item23_09"]="玉簪",
    ["item23_10"]="玉簪",
    ["item23_11"]="玉簪",
    ["item23_12"]="玉簪",
    ["item24_01"]="玉簪",
    ["item24_02"]="黄金",
    ["item24_03"]="平安符",
    ["item24_04"]="佛珠",
    ["item24_05"]="书信",
    ["item24_06"]="包袱",
    ["item24_07"]="钥匙",
    ["item24_08"]="黄金",
    ["item24_09"]="黄金",
    ["item24_10"]="黄金",
    ["item24_11"]="黄金",
    ["item24_12"]="黄金",
    ["item25_01"]="黄金",
    ["item25_02"]="陈年女儿红",
    ["item25_03"]="叫花鸡",
    ["item25_04"]="柿子饼",
    ["item25_05"]="莲蓬鸡",
    ["item25_06"]="流苏剑穗",
    ["item25_07"]="宋守仁的佩剑",
    ["item25_08"]="寒铁矿",
    ["item25_09"]="神兵精华",
    ["item25_10"]="诗词",
    ["item25_11"]="飞涧鞭",
    ["item25_12"]="虎符",
    ["item25_13"]="玉烟嘴",
    ["item26_01"]="玉烟嘴",
    ["item26_02"]="黄金",
    ["item26_03"]="猎叉",
    ["item26_04"]="层主的箱子",
    ["item26_05"]="楼顶的箱子",
    ["item26_06"]="武极令",
    ["item26_07"]="钱袋",
    ["item26_08"]="黄金",
    ["item26_09"]="黄金",
    ["item27_01"]="黄金",
    ["item27_02"]="金丝掌套",
    ["item27_03"]="茯苓",
    ["item27_04"]="龟甲",
    ["item27_05"]="龟苓膏",
    ["item27_06"]="佩剑",
    ["item27_07"]="柔铁",
    ["item27_08"]="避毒丹",
    ["item27_09"]="没药",
    ["item27_10"]="马钱子",
    ["item27_11"]="小鹿",
    ["item27_12"]="饭食",
    ["item28_03"]="陨铁玄剑",
    ["item28_04"]="寒蜂针",
    ["item28_05"]="家主令",
    ["item28_06"]="木盒",
    ["item28_07"]="采蜜护具",
    ["item28_08"]="寒蜂浆",
    ["item28_09"]="血书",
    ["item28_10"]="解药",
    ["item29_01"]="解药",
    ["item29_02"]="黄金",
    ["item29_03"]="金背蜈蚣",
    ["item29_04"]="率意帖",
    ["item29_05"]="晨露",
    ["item29_06"]="铃铛",
    ["item29_07"]="柿子",
    ["item29_08"]="少女月下舞剑图",
    ["item29_09"]="断肠草",
    ["item29_10"]="金线蜈蚣的尸体",
    ["item29_11"]="毒蛇",
    ["item29_12"]="解毒丹",
    ["item29_13"]="雷火弹",
    ["item29_14"]="如意算盘",
    ["item29_15"]="玉簪",
    ["item29_16"]="玲珑骰",
    ["item29_17"]="玉镯",
    ["item29_18"]="玉镯",
    ["item30_01"]="玉镯",
    ["item30_02"]="黄金",
    ["item30_03"]="纸笺",
    ["item30_04"]="香囊",
    ["item30_05"]="书信",
    ["item30_06"]="鱼",
    ["item30_07"]="令牌",
    ["item30_08"]="玉符",
    ["item30_09"]="玄铁",
    ["item30_10"]="石锤",
    ["item30_11"]="珠花",
    ["item31_01"]="青玉冠",
    ["item31_02"]="佛珠",
    ["item31_03"]="佛珠",
    ["item32_01"]="青罗衫",
    ["item32_02"]="佛珠",
    ["item32_03"]="纸条",
    ["item33_01"]="锈剑",
    ["item33_02"]="黄精",
    ["item33_03"]="何首乌",
    ["item33_04"]="金疮药",
    ["item33_05"]="龙角草",
    ["item33_06"]="司农帮的信物",
    ["item33_07"]="一小袋银子",
    ["item33_08"]="野生的田七",
    ["item33_09"]="青莲玉佩",
    ["item33_10"]="悲酥纷雨",
    ["item34_01"]="柳玄风的信物",
    ["item34_02"]="檀香",
    ["item34_03"]="护身符",
    ["item34_04"]="无名佛珠",
    ["item34_05"]="令牌",
    ["item34_06"]="漆黑的棍子",
    ["item34_07"]="舍利子",
    ["item34_08"]="手书",
    ["item34_09"]="天蓬尺",
    ["item34_10"]="铁片",
    ["item34_11"]="铁片",
    ["item34_12"]="铁片",
    ["item34_13"]="铁片",
    ["item34_14"]="铁片",
    ["item34_15"]="铁片",
    ["item35_01"]="铁片",
    ["item35_02"]="鹿血",
    ["item35_03"]="童姥的手令",
    ["item35_04"]="李绿芜的鹿血",
    ["item35_05"]="九转熊胆丸",
    ["item36_01"]="令牌",
    ["item36_02"]="乾坤一气膏",
    ["item36_03"]="小罐",
    ["item36_04"]="金鸡纳霜",
    ["item36_05"]="美酒",
    ["item36_06"]="鸠酒",
    ["item36_07"]="铁手尸体",
    ["item36_08"]="瑞安的尸体",
    ["item36_09"]="黄金",
    ["item36_10"]="精铁",
    ["item36_100"]="茯苓花雕猪肉",
    ["item36_101"]="茯苓花雕猪肉",
    ["item36_102"]="茯苓花雕猪肉",
    ["item36_11"]="茯苓花雕猪肉",
    ["item36_12"]="屠猪刀",
    ["item36_13"]="精气丸",
    ["item36_14"]="长生锁",
    ["item36_15"]="玉钗",
    ["item36_16"]="泛黄的白纸",
    ["item36_17"]="银镯",
    ["item36_18"]="牛肉面",
    ["item36_19"]="钱长存头颅",
    ["item36_20"]="羊皮",
    ["item36_21"]="匕首",
    ["item36_22"]="唐赛儿头颅",
    ["item36_23"]="杂草",
    ["item36_24"]="芒草",
    ["item36_25"]="马齿蕨",
    ["item36_26"]="荠荠菜",
    ["item36_27"]="蜕就",
    ["item36_28"]="甘草",
    ["item36_29"]="黄连",
    ["item36_30"]="柴胡",
    ["item36_31"]="蟾皮",
    ["item36_32"]="冬虫夏草",
    ["item36_33"]="龙涎香",
    ["item36_34"]="铁皮石斛",
    ["item36_35"]="贵妃鸡",
    ["item36_36"]="评书抄本",
    ["item36_37"]="残破玉佩",
    ["item36_38"]="平王印信",
    ["item36_39"]="银币",
    ["item36_40"]="官服",
    ["item36_41"]="白面袋",
    ["item36_42"]="山茶花",
    ["item36_43"]="龙井",
    ["item36_44"]="折扇",
    ["item36_45"]="签筒",
    ["item36_46"]="脏馒头",
    ["item36_47"]="香蕉皮",
    ["item36_48"]="肚痛贴",
    ["item36_49"]="玄阳护心镜",
    ["item36_50"]="左右搏虎",
    ["item36_51"]="猫眼石",
    ["item36_52"]="一叶障目",
    ["item36_53"]="一叶障目",
    ["item36_54"]="月移花影",
    ["item36_55"]="共工破山",
    ["item36_56"]="共工破山",
    ["item36_57"]="共工破山",
    ["item36_58"]="粗布匹",
    ["item36_59"]="蜀锦",
    ["item36_60"]="宋锦",
    ["item36_61"]="云锦",
    ["item36_62"]="织金锦",
    ["item36_63"]="莲青斗纹锦",
    ["item36_64"]="龙井",
    ["item36_65"]="大红袍",
    ["item36_66"]="碧螺春",
    ["item36_67"]="黄山毛峰",
    ["item36_68"]="铁观音",
    ["item36_69"]="蒙顶甘露",
    ["item36_70"]="金骏眉",
    ["item36_71"]="君山银针",
    ["item36_72"]="青花瓷",
    ["item36_73"]="玲珑瓷",
    ["item36_74"]="颜色釉瓷",
    ["item36_75"]="汝瓷",
    ["item36_76"]="白扇",
    ["item36_77"]="团扇",
    ["item36_78"]="画扇",
    ["item36_79"]="清风扇",
    ["item36_80"]="伯虎扇",
    ["item36_81"]="鼠药",
    ["item36_82"]="针线",
    ["item36_83"]="木桶",
    ["item36_84"]="扫帚",
    ["item36_85"]="竹篓",
    ["item36_86"]="碧玉簪",
    ["item36_87"]="双衔珠步摇",
    ["item36_88"]="百鸟赤金坠",
    ["item36_89"]="羊脂玉镯",
    ["item36_90"]="环首双貔佩",
    ["item36_91"]="破靴",
    ["item36_92"]="烤鸭",
    ["item36_93"]="书信",
    ["item36_94"]="书信",
    ["item36_95"]="书信",
    ["item36_96"]="书信",
    ["item36_97"]="书信",
    ["item36_98"]="书信",
    ["item36_99"]="书信",
    ["item37_01"]="书信",
    ["item37_02"]="白面馒头",
    ["item37_03"]="纸条",
    ["item37_04"]="令牌",
    ["item37_05"]="胶水",
    ["item37_06"]="银票",
    ["item37_07"]="椅子",
    ["item37_08"]="茶水",
    ["item37_09"]="黑猫",
    ["item37_10"]="骰子",
    ["item37_11"]="金丝软甲",
    ["item37_12"]="肚兜",
    ["item37_13"]="密函",
    ["item37_14"]="令牌",
    ["item37_15"]="步兵营虎符",
    ["item37_16"]="护军营虎符",
    ["item37_17"]="弓箭手头颅",
    ["item37_18"]="盾兵头颅",
    ["item37_19"]="净血丹",
    ["item37_20"]="废铁",
    ["item37_21"]="珠宝",
    ["item37_22"]="夜明暗珠",
    ["item37_23"]="大鱼",
    ["item37_24"]="观音灵签",
    ["item37_25"]="观音灵签",
    ["item37_26"]="观音灵签",
    ["item37_27"]="观音灵签",
    ["item37_28"]="观音灵签",
    ["item37_29"]="观音灵签",
    ["item37_30"]="观音灵签",
    ["item37_31"]="观音灵签",
    ["item37_32"]="观音灵签",
    ["item37_33"]="观音灵签",
    ["item37_34"]="观音灵签",
    ["item37_35"]="观音灵签",
    ["item37_36"]="观音灵签",
    ["item37_37"]="观音灵签",
    ["item37_38"]="观音灵签",
    ["item37_39"]="观音灵签",
    ["item37_40"]="观音灵签",
    ["item37_41"]="观音灵签",
    ["item37_42"]="观音灵签",
    ["item37_43"]="观音灵签",
    ["item37_44"]="观音灵签",
    ["item37_45"]="观音灵签",
    ["item37_46"]="观音灵签",
    ["item37_47"]="观音灵签",
    ["item37_48"]="牛肉残渣",
    ["item37_49"]="破布",
    ["item37_50"]="牛皮纸",
    ["item37_51"]="犀香丸",
    ["item37_52"]="出入令",
    ["item37_53"]="棋子",
    ["item37_54"]="密信",
    ["item37_55"]="宦官服饰",
    ["item37_56"]="长衫",
    ["item37_57"]="香囊",
    ["item37_58"]="保胎丸药方",
    ["item37_59"]="白附子",
    ["item37_60"]="玄阳护手",
    ["item37_61"]="叶底穿蝶",
    ["item37_62"]="萝卜",
    ["item37_63"]="儒学巨作",
    ["item37_64"]="儒学巨作",
    ["item38_01"]="儒学巨作",
    ["item38_02"]="残页",
    ["item38_03"]="包裹",
    ["item38_04"]="尊仁令",
    ["item38_05"]="鱼叉",
    ["item38_06"]="黑鱼",
    ["item38_07"]="清香莲",
    ["item38_08"]="玄铁钥匙",
    ["item38_09"]="铁屑",
    ["item38_10"]="馒头块",
    ["item38_11"]="肚兜",
    ["item38_12"]="桂花酿",
    ["item38_13"]="春回大地",
    ["item38_14"]="真阳剑",
    ["item38_15"]="青莲刀",
    ["item38_16"]="分水鞭",
    ["item38_17"]="龙鸣枪",
    ["item38_18"]="金典",
    ["item39_01"]="金典",
    ["item39_02"]="铁镐",
    ["item39_03"]="泰山玉",
    ["item39_04"]="佛珠",
    ["item39_05"]="金疮药",
    ["item39_06"]="木剑",
    ["item39_07"]="马腿",
    ["item39_08"]="包裹",
    ["item39_09"]="玄阳靴",
    ["item39_10"]="道荷银针",
    ["item39_11"]="先王宝图",
    ["item39_12"]="先王宝图",
    ["item40_01"]="先王宝图",
    ["item40_02"]="红缎锦盒",
    ["item40_03"]="镂空银盒",
    ["item40_04"]="兽耳青玉盒",
    ["item40_05"]="陈旧的木盒",
    ["item40_06"]="粮食",
    ["item40_07"]="人参",
    ["item40_08"]="陀螺",
    ["item40_09"]="斧头",
    ["item40_10"]="毛笔",
    ["item40_11"]="包裹",
    ["item40_12"]="七寸子",
    ["item40_13"]="玉含剑",
    ["item40_14"]="千岁",
    ["item40_15"]="明王铠",
    ["item40_16"]="黄玉腰带",
    ["item40_17"]="玉清玄衣",
    ["item40_18"]="玄阳冠",
    ["jdbgift1"]="江湖多宝礼（一）",
    ["jdbgift2"]="江湖多宝礼（二）",
    ["jdbgift3"]="江湖多宝礼（三）",
    ["jdbgift4"]="江湖多宝礼（四）",
    ["jdbgift5"]="江湖多宝礼（五）",
    ["jdbgift6"]="江湖多宝礼（六）",
    ["jdbgift7"]="江湖多宝礼（七）",
    ["jfbcgift1"]="致歉礼包",
    ["jh77gift1"]="江湖七夕礼",
    ["jh77gift2"]="江湖儿女",
    ["jh77gift3"]="天南地北",
    ["jh77gift4"]="缘定今生",
    ["jh77gift5"]="死生契阔",
    ["jhxslibao1"]="江湖侠士礼包",
    ["jiahui1"]="立花家徽",
    ["jiahui2"]="梅蒂奇家徽",
    ["jiajubox001"]="典藏家具盒",
    ["jiajubox002"]="典藏家具箱",
    ["jiajubox003"]="典藏家具箱",
    ["jiajubox004"]="典藏家具箱",
    ["jiajubox005"]="典藏家具箱",
    ["jiajubox1"]="家具福气箱",
    ["jiajubox2"]="家具喜气箱",
    ["jiajuquan"]="家具券",
    ["jian100"]="竹剑",
    ["jian101"]="短剑",
    ["jian102"]="长剑",
    ["jian103"]="普通匕首",
    ["jian104"]="精钢短剑",
    ["jian105"]="精钢长剑",
    ["jian106"]="细剑",
    ["jian107"]="游龙剑",
    ["jian108"]="湛卢",
    ["jian109"]="龙泉剑",
    ["jian110"]="青锋剑",
    ["jian111"]="玉螣",
    ["jian112"]="流觞",
    ["jian113"]="九华",
    ["jian114"]="潜龙",
    ["jian115"]="清风",
    ["jian116"]="长生",
    ["jian117"]="求败",
    ["jian118"]="青鲤",
    ["jian119"]="展梅",
    ["jian120"]="阴阳",
    ["jian121"]="阳剑",
    ["jian122"]="阴剑",
    ["jian123"]="天罡",
    ["jian124"]="蛊雕",
    ["jian125"]="青冥剑",
    ["jian126"]="白虹",
    ["jian127"]="七星绝命剑",
    ["jian128"]="盘龙剑",
    ["jian129"]="昆吾剑",
    ["jian200"]="玄铁锅铲",
    ["jian201"]="藏剑",
    ["jian202"]="清水",
    ["jianbiqingyecanye"]="坚壁清野残页",
    ["jianghainichaocanye"]="江海逆潮残页",
    ["jianghubuuchangli1"]="江湖补偿礼",
    ["jianghucaijunli1"]="江湖才俊礼",
    ["jianghuchongwenli1"]="江湖崇文礼",
    ["jianghuchongwenli2"]="江湖崇文礼",
    ["jianghuchunfenli1"]="江湖春分礼",
    ["jianghudongzhili1"]="江湖冬至礼",
    ["jianghudujiali1"]="江湖争锋礼",
    ["jianghudujiali2"]="江湖豪侠礼",
    ["jianghudujiali3"]="江湖笑傲礼",
    ["jianghudushu1"]="百毒谱",
    ["jianghudushu2"]="永夜秘术",
    ["jianghudushu3"]="药王神篇",
    ["jianghudushu4"]="结难毒经",
    ["jianghudushubox1"]="药王神篇宝箱",
    ["jianghudushubox2"]="永夜秘术宝箱",
    ["jianghujingyingli1"]="江湖精英礼",
    ["jianghukuanghuan1"]="江湖狂欢礼包",
    ["jianghukuanianli1"]="江湖跨年礼",
    ["jianghulaba1"]="江湖腊八礼",
    ["jianghurelang1"]="江湖热浪礼",
    ["jianghurelang2"]="五月倾情礼",
    ["jianghurexinli1"]="江湖热心礼",
    ["jianghurexinli2"]="江湖热心礼",
    ["jianghutanwulu1"]="江湖谈武录",
    ["jianghuweilibao1"]="江湖微礼包",
    ["jianghuweilibao2"]="江湖关注礼",
    ["jianghuweilibao3"]="江湖风流礼",
    ["jianghuxiaoyaoli"]="江湖逍遥礼",
    ["jianghuxinchunli1"]="春节狂欢礼",
    ["jianghuxingwulu1"]="江湖行武录",
    ["jianghuxinwulu1"]="江湖新武录",
    ["jianghuxinyili1"]="江湖心意礼",
    ["jianghuxinyili2"]="江湖心意礼",
    ["jianghuxinyili3"]="江湖心意礼",
    ["jianghuyanwulu1"]="江湖演武录",
    ["jianghuyingchunli1"]="江湖迎春礼",
    ["jianghuyuandanli1"]="江湖元旦礼",
    ["jianghuzhaoshimiji1"]="江湖招式秘籍",
    ["jiangrenxiang"]="盛唐阁匠人箱",
    ["jiangrenxiang02"]="盛唐阁匠人箱",
    ["jiangrenxiang1"]="昴宿",
    ["jiangrenxiang10"]="劝学",
    ["jiangrenxiang11"]="咏志",
    ["jiangrenxiang12"]="暮寒",
    ["jiangrenxiang13"]="玉月",
    ["jiangrenxiang14"]="德馨",
    ["jiangrenxiang15"]="清乐",
    ["jiangrenxiang16"]="登楼",
    ["jiangrenxiang17"]="新竹",
    ["jiangrenxiang18"]="泛舟",
    ["jiangrenxiang2"]="朱子深衣",
    ["jiangrenxiang3"]="食野之苹",
    ["jiangrenxiang4"]="绸缪",
    ["jiangrenxiang5"]="柏舟",
    ["jiangrenxiang6"]="九歌",
    ["jiangrenxiang7"]="参商",
    ["jiangrenxiang8"]="思齐",
    ["jiangrenxiang9"]="忆长安",
    ["jiangshanbiansecanye"]="江山变色残页",
    ["jiangshibufa1"]="僵尸步法",
    ["jiangshibufa2"]="僵尸步法残篇之一",
    ["jiangshibufa3"]="僵尸步法残篇之二",
    ["jiangshibufa4"]="僵尸步法残篇之三",
    ["jiangshibufa5"]="僵尸步法残篇之四",
    ["jiangshimiji"]="月特惠(僵尸秘籍)",
    ["jiangxingpoegou"]="将行破恶钩",
    ["jiangxingpoegou1"]="将行破恶钩残篇之一",
    ["jiangxingpoegou2"]="将行破恶钩残篇之二",
    ["jiangxingpoegou3"]="将行破恶钩残篇之三",
    ["jiangxingpoegou4"]="将行破恶钩残篇之四",
    ["jiangxingpoegou5"]="将行破恶钩残篇之五",
    ["jianjiyuanmancanye"]="见即愿满残页",
    ["jianmangcanye"]="剑芒残页",
    ["jianzhangwulianhuancanye"]="剑掌五连环残页",
    ["jianzhongzhangcanye"]="剑中掌残页",
    ["jianzhuanqixingcanye"]="剑转七星残页",
    ["jiaozifudai01"]="八方通行福袋",
    ["jiaozipi2018"]="饺子皮",
    ["jiaozixian001"]="猪肉饺子馅",
    ["jiaozixian002"]="蔬菜饺子馅",
    ["jiaozixian003"]="鱼肉饺子馅",
    ["jiaozixian004"]="牛肉饺子馅",
    ["jiaren001"]="干草人偶",
    ["jiaren002"]="木质人偶",
    ["jiaren003"]="青铜假人",
    ["jiaren004"]="十八铜人",
    ["jiaren005"]="鲁班奇偶",
    ["jiaren999"]="损坏的假人",
    ["jiayimiji"]="破立秘籍",
    ["jiayishengong"]="焕衣神功",
    ["jiayishengong1"]="焕衣神功残篇之一",
    ["jiayishengong2"]="焕衣神功残篇之二",
    ["jiayishengong3"]="焕衣神功残篇之三",
    ["jiayishengong4"]="焕衣神功残篇之四",
    ["jiayishengong5"]="焕衣神功残篇之五",
    ["jibendaofa001"]="刀法总纲",
    ["jiedaocanye"]="截道残页",
    ["jiedaocanyebox1"]="截道残页宝箱",
    ["jieshihuanhuncanye"]="借尸还魂残页",
    ["jieshunantaocanye"]="劫数难逃残页",
    ["jiexiabiyuebaoxiang1"]="借霞蔽月宝箱",
    ["jiexiabiyuecanye"]="借霞蔽月残页",
    ["jiexiabiyuecanyelihe1"]="借霞蔽月残页礼盒",
    ["jieyuandan"]="结缘丹",
    ["jiezhi100"]="草戒",
    ["jiezhi101"]="定风波",
    ["jimao"]="鸡毛",
    ["jinchantuoqiaocanye"]="金蝉脱壳残页",
    ["jincuodaofa1"]="金错刀法残篇之一",
    ["jincuodaofa2"]="金错刀法残篇之二",
    ["jincuodaofa3"]="金错刀法残篇之三",
    ["jincuodaofa4"]="金错刀法残篇之四",
    ["jincuodaofa5"]="金错刀法残篇之五",
    ["jindingfoguangcanye"]="金顶佛光残页",
    ["jinengshuye1"]="全新技能书页宝箱",
    ["jing001"]="玉露井",
    ["jingbogunfa"]="惊波棍法",
    ["jingbogunfa1"]="惊波棍法残篇之一",
    ["jingbogunfa2"]="惊波棍法残篇之二",
    ["jingbogunfa3"]="惊波棍法残篇之三",
    ["jingbogunfa4"]="惊波棍法残篇之四",
    ["jingbogunfa5"]="惊波棍法残篇之五",
    ["jinglidan"]="天香玉露",
    ["jingmai100"]="特制檀香",
    ["jingmai101"]="真气丹",
    ["jingmai102"]="醒身丸",
    ["jingmai103"]="经脉丹",
    ["jingmai104"]="春元丹",
    ["jingmai105"]="渡元丹",
    ["jingmai106"]="安神丹",
    ["jingmai107"]="活络丸",
    ["jingmaiyangcheng1"]="经脉提升包",
    ["jingmaiyangcheng2"]="经脉修复包",
    ["jingmaiyangcheng3"]="经脉养成包",
    ["jingshicanye"]="惊世残页",
    ["jingshicanyelihe1"]="惊世残页礼盒",
    ["jingtai001"]="梳妆台",
    ["jingtai002"]="镜台",
    ["jingtai003"]="铜镜",
    ["jingtai004"]="落地镜台",
    ["jingtai005"]="镜匣",
    ["jingtai006"]="镜架",
    ["jingtai007"]="鸡翅木镜台",
    ["jingtai008"]="硬木梳妆台",
    ["jingtai009"]="如意单面镜",
    ["jingtai010"]="凤穿牡丹镜",
    ["jingtai011"]="板雕花卉镜",
    ["jingtai012"]="鸟纹五屏镜",
    ["jingtai013"]="紫檀云纹镜",
    ["jingtai014"]="黄梨八宝镜",
    ["jinguangbirencanye"]="金光逼人残页",
    ["jingxinjing1"]="镜心经残篇之一",
    ["jingxinjing2"]="镜心经残篇之二",
    ["jingxinjing3"]="镜心经残篇之三",
    ["jingxinjing4"]="镜心经残篇之四",
    ["jingxinjing5"]="镜心经残篇之五",
    ["jingxinjing6"]="镜心经残篇之六",
    ["jingxinjing7"]="镜心经残篇之七",
    ["jingxinwan"]="静心丸",
    ["jingxinwan1"]="静心丸(1颗)",
    ["jingyancanye"]="惊雁残页",
    ["jingyandan111"]="虎骨丹",
    ["jingyandan112"]="云纹丹",
    ["jingyandan113"]="火云丹",
    ["jinqianbang1"]="财神帮低级残页",
    ["jinqianbang2"]="财神帮中级残页",
    ["jinqianbang3"]="财神帮高级残页",
    ["jinqianbang4"]="财神帮顶级残页",
    ["jinqianbang5"]="财神帮的金库",
    ["jinqianbang6"]="财神帮高级残页",
    ["jinqianbang7"]="财神帮顶级残页",
    ["jinqianbangtehui1"]="特惠(财神帮)",
    ["jinqianbangxinwu"]="金蟾",
    ["jinqianbangyuetehui"]="财神帮(月特惠)",
    ["jinyujie"]="金玉戒",
    ["jinzhongzhaocanye"]="金钟罩残页",
    ["jirenmoutiancanye"]="畸人侔天残页",
    ["jirentujincanye"]="疾刃突进残页",
    ["jirentujincanyebox1"]="疾刃突进残页宝箱",
    ["jishi"]="鸡屎",
    ["jiu100"]="老白汾",
    ["jiu101"]="桂花酒",
    ["jiu102"]="陈年米酒",
    ["jiu103"]="女儿红",
    ["jiu104"]="陈年黄酒",
    ["jiu105"]="大曲酒",
    ["jiu106"]="醉梦生",
    ["jiu107"]="清风醉",
    ["jiu108"]="十里香",
    ["jiu109"]="九重寒天掌残页",
    ["jiuchonghantianzhangcanye"]="九重寒天掌残页",
    ["jiugonglingyuanpu"]="九宫灵元谱",
    ["jiugongliuhezhang"]="九宫五行掌",
    ["jiugongliuhezhang1"]="九宫五行掌残篇之一",
    ["jiugongliuhezhang2"]="九宫五行掌残篇之二",
    ["jiugongliuhezhang3"]="九宫五行掌残篇之三",
    ["jiugongliuhezhang4"]="九宫五行掌残篇之四",
    ["jiulongbianfa"]="九龙鞭法",
    ["jiulongbianfa1"]="九龙鞭法残篇之一",
    ["jiulongbianfa2"]="九龙鞭法残篇之二",
    ["jiulongbianfa3"]="九龙鞭法残篇之三",
    ["jiulongbianfa4"]="九龙鞭法残篇之四",
    ["jiulongbianfa5"]="九龙鞭法残篇之五",
    ["jiulongshitiancanye"]="九龙噬天残页",
    ["jiulongshitianmiji"]="九龙噬天秘籍",
    ["jiusibuhuicanye"]="九死不悔残页",
    ["jiutianxianglongtui"]="九天翔龙腿",
    ["jiutianxianglongtui1"]="九天翔龙腿残篇之一",
    ["jiutianxianglongtui2"]="九天翔龙腿残篇之二",
    ["jiutianxianglongtui3"]="九天翔龙腿残篇之三",
    ["jiutianxianglongtui4"]="九天翔龙腿残篇之四",
    ["jiutianxianglongtui5"]="九天翔龙腿残篇之五",
    ["jiuyinbaituopian1"]="阴符鸩羽篇之一",
    ["jiuyinbaituopian2"]="阴符鸩羽篇之二",
    ["jiuyinbaituopian3"]="阴符鸩羽篇之三",
    ["jiuyinbaituopian4"]="阴符鸩羽篇之四",
    ["jiuyinbaituopian5"]="阴符鸩羽篇之五",
    ["jiuzhuanjindan"]="九转金丹",
    ["jqbrw1"]="礼盒",
    ["jtai001"]="晶台",
    ["jubaocanye"]="聚宝残页",
    ["jubeiduiyuecanye"]="举杯对月残页",
    ["juejiancanye"]="绝心剑残页",
    ["juejinchan"]="掘金铲",
    ["juhezhancanye"]="居合斩残页",
    ["juhuajiu100"]="一壶菊花酒",
    ["juhuajiu102"]="喝过的菊花酒",
    ["juhuajiu103"]="大半坛菊花酒",
    ["juhuajiu104"]="半坛菊花酒",
    ["juhuajiu105"]="小半坛菊花酒",
    ["juhuajiu106"]="几滴菊花酒",
    ["juhunshepocanye"]="拘魂摄魄残页",
    ["julygift1"]="补偿礼盒",
    ["kaitianpidicanye"]="开天辟地残页",
    ["kanglongyouhuicanye"]="虎步龙行残页",
    ["karmicShackleIgnorcanye"]="业锁无明残页",
    ["kejulibao1"]="进京面圣礼包",
    ["kejulibao10"]="甲等礼包",
    ["kejulibao11"]="乙等礼包",
    ["kejulibao2"]="金榜题名礼包",
    ["kejulibao3"]="甲等礼包",
    ["kejulibao4"]="乙等礼包",
    ["kejulibao5"]="丙等礼包",
    ["kejulibao6"]="丁等礼包",
    ["kejulibao7"]="状元礼包",
    ["kejulibao8"]="榜眼礼包",
    ["kejulibao9"]="探花礼包",
    ["kfneedcg1"]="西洋兵录宝箱",
    ["khyz250note"]="哭魂夜爪秘录",
    ["kongdongcanye"]="空洞残页",
    ["kongkongruyecanye"]="空空如也残页",
    ["kongqianjuehoucanye"]="空前绝后残页",
    ["kongtong1"]="崆峒派低级残页",
    ["kongtong2"]="崆峒派中级残页",
    ["kongtong3"]="崆峒派高级残页",
    ["kongtong4"]="崆峒派顶级残页",
    ["kongtong5"]="崆峒派中级残页",
    ["kongtong6"]="崆峒派顶级残页",
    ["kongtongwupin1"]="武学典籍",
    ["kongtongwupin2"]="飞虹令",
    ["kongtongxinwu"]="崆峒丹",
    ["ku100"]="粗布长裤",
    ["ku101"]="细布长裤",
    ["ku102"]="侠士长裤",
    ["ku103"]="粗皮护腿",
    ["ku104"]="绫罗长裤",
    ["ku105"]="官差布裤",
    ["ku106"]="宁神护腿",
    ["ku107"]="粗布僧裤",
    ["ku108"]="熊皮护腿",
    ["ku109"]="精致皮裤",
    ["ku110"]="云纹长裤",
    ["ku111"]="麻布长裤",
    ["ku112"]="焚香裤",
    ["kuaidaozhanluanmacanye"]="快刀斩乱麻残页",
    ["kuaihuobukuaihuocanye"]="快活不快活残页",
    ["kuaijiancanye"]="快剑残页",
    ["kuaiyienchoucanye"]="快意恩仇残页",
    ["kuangfengershiyishicanye"]="狂风二十一式残页",
    ["kuangfengsaoluoyecanye"]="狂风扫落叶残页",
    ["kuhunyezhuajinjiebox"]="哭魂夜爪谱录",
    ["kuihuawudigongcanye"]="倾日换天残页",
    ["kunlun1"]="昆仑派低级残页",
    ["kunlun2"]="昆仑派中级残页",
    ["kunlun3"]="昆仑派高级残页",
    ["kunlun4"]="昆仑派顶级残页",
    ["kunlun5"]="昆仑派中级残页",
    ["kunlun6"]="昆仑派顶级残页",
    ["kunluntehui1"]="特惠(昆仑派)",
    ["kunlunwupin1"]="七弦琴",
    ["kunlunwupin2"]="五音剑",
    ["kunlunxinwu"]="天罡",
    ["kunxiansuocanye"]="捆仙索残页",
    ["kusangbangfa1"]="啼血棒法",
    ["kusangbangfa2"]="啼血棒法残篇之一",
    ["kusangbangfa3"]="啼血棒法残篇之二",
    ["kusangbangfa4"]="啼血棒法残篇之三",
    ["kusangbangfa5"]="啼血棒法残篇之四",
    ["kwTransform"]="溯源诀",
    ["kwTransform1"]="溯源诀残篇之一",
    ["kwTransform2"]="溯源诀残篇之二",
    ["kwTransform3"]="溯源诀残篇之三",
    ["kwTransform4"]="溯源诀残篇之四",
    ["kwTransform5"]="溯源诀残篇之五",
    ["laba1"]="腊八粥",
    ["laba2"]="有问题的腊八粥",
    ["laba2019box1"]="腊八温情礼",
    ["laba2019box2"]="名士腊八礼",
    ["laba3"]="腊八豆腐",
    ["laba4"]="腊八面",
    ["laba5"]="麦仁饭",
    ["laba6"]="腊八豆",
    ["laba7"]="腊八饭",
    ["laba8"]="腊八蒜",
    ["lababaoxiang1"]="腊八礼盒",
    ["lababaoxiang2"]="腊八礼箱",
    ["labamingshili1"]="腊八名士礼",
    ["labawugongmidian"]="腊八武功秘典",
    ["labawugongmidian2"]="江湖精选秘典",
    ["labazhou2019"]="腊八粥",
    ["laiquwudingcanye"]="来去无定残页",
    ["lajiuhandongli1"]="腊九寒冬礼",
    ["lanzijuecanye"]="岚字诀残页",
    ["lastStringPartBladecanye"]="弦尽出锋残页",
    ["lastStringPartBladeunlock"]="弦尽出锋解锁匣",
    ["legendcanye1"]="江湖传奇残页",
    ["legendcanye2"]="新江湖传奇残页",
    ["leidongjiutiancanye"]="雷动九天残页",
    ["leijiqiandao"]="累计签到宝箱",
    ["leipotianjingcanye"]="雷破天惊残页",
    ["leitingcanye"]="雷霆残页",
    ["leitingpilicanye"]="雷霆霹雳残页",
    ["leitingwanjuncanye"]="雷霆万钧残页",
    ["leitingyijicanye"]="雷霆一击残页",
    ["liandanshumiji"]="炼丹术秘籍",
    ["lianhuanbabucanye"]="连环八步残页",
    ["lianhuanbiaocanye"]="连环镖残页",
    ["lianwoshirencanye"]="星火燎原残页",
    ["liaoyouweiliaocanye"]="了犹未了残页",
    ["libao001"]="限时礼包(乾)",
    ["libao002"]="限时礼包(坤)",
    ["libao003"]="限时礼包(阴)",
    ["libao004"]="限时礼包(阳)",
    ["libao005"]="限时礼包(正)",
    ["libao006"]="限时礼包(奇)",
    ["libao007"]="江湖豪情礼包",
    ["libao008"]="限时礼包(天)",
    ["libao009"]="限时礼包(地)",
    ["libao010"]="限时礼包(玄)",
    ["libao011"]="限时礼包(黄)",
    ["libao012"]="限时礼包(宇)",
    ["libao013"]="限时礼包(宙)",
    ["libao014"]="限时礼包(洪)",
    ["libao015"]="限时礼包(荒)",
    ["libao016"]="名士礼包",
    ["libao017"]="新秀礼包",
    ["libao018"]="限时礼包(日)",
    ["libao019"]="限时礼包(月)",
    ["libao020"]="限时礼包(盈)",
    ["libao021"]="限时礼包(昃)",
    ["libao022"]="名士礼包",
    ["libao023"]="新秀礼包",
    ["libao024"]="限时礼包(辰)",
    ["libao025"]="限时礼包(宿)",
    ["libao026"]="限时礼包(列)",
    ["libao027"]="限时礼包(张)",
    ["libao028"]="名士礼包",
    ["libao029"]="新秀礼包",
    ["libao030"]="每日礼包(风)",
    ["libao031"]="每日礼包(雅)",
    ["libao032"]="每日礼包(颂)",
    ["libao033"]="限时礼包(丽水)",
    ["libao034"]="限时礼包(昆冈)",
    ["libao035"]="限时礼包(巨阙)",
    ["libao036"]="限时礼包(夜光)",
    ["libao037"]="名士礼包（廉贞）",
    ["libao038"]="名士礼包（贪狼）",
    ["libao039"]="新秀礼包(璇)",
    ["libao040"]="新秀礼包(玑)",
    ["libao041"]="每日礼包",
    ["libao042"]="限时礼包(龙师)",
    ["libao043"]="限时礼包(火帝)",
    ["libao044"]="限时礼包(鸟官)",
    ["libao045"]="限时礼包(人皇)",
    ["libao046"]="名士礼包（武曲）",
    ["libao047"]="名士礼包（文昌）",
    ["libao048"]="新秀礼包(玲)",
    ["libao049"]="新秀礼包(珑)",
    ["libao050"]="每日礼包",
    ["libao051"]="限时礼包(问道)",
    ["libao052"]="限时礼包(平章)",
    ["libao053"]="限时礼包(鸣凤)",
    ["libao054"]="限时礼包(白驹)",
    ["libao055"]="名士礼包（天机）",
    ["libao056"]="名士礼包（文曲）",
    ["libao057"]="新秀礼包(琉)",
    ["libao058"]="新秀礼包(璃)",
    ["libao059"]="每日礼包（周年庆）",
    ["libao060"]="限时礼包(元亨)",
    ["libao061"]="限时礼包(利贞)",
    ["libao062"]="限时礼包(革故)",
    ["libao063"]="限时礼包(鼎新)",
    ["libao064"]="名士礼包（天枢）",
    ["libao065"]="新秀礼包(琳)",
    ["libao066"]="新秀礼包(琅)",
    ["libao067"]="每日礼包",
    ["libao068"]="七夕情缘礼",
    ["libao069"]="限时礼包(梦蝶)",
    ["libao070"]="限时礼包(化碧)",
    ["libao071"]="限时礼包(怀桔)",
    ["libao072"]="限时礼包(还珠)",
    ["libao073"]="名士礼包（瑶光）",
    ["libao074"]="新秀礼包(琮)",
    ["libao075"]="新秀礼包(璋)",
    ["libao076"]="每日礼包",
    ["libao077"]="尊师重道礼",
    ["libao078"]="限时礼包(登高)",
    ["libao079"]="限时礼包(采薇)",
    ["libao080"]="限时礼包(献芹)",
    ["libao081"]="限时礼包(抱柱)",
    ["libao082"]="名士礼包(玉衡)",
    ["libao083"]="新秀礼包(璎)",
    ["libao084"]="新秀礼包(珞)",
    ["libao085"]="每日礼包",
    ["libao086"]="限时礼包(金乌)",
    ["libao087"]="限时礼包(青鸟)",
    ["libao088"]="限时礼包(鸿鹄)",
    ["libao089"]="限时礼包(鸳鸯)",
    ["libao090"]="名士礼包(瑶光)",
    ["libao091"]="新秀礼包(瑾)",
    ["libao092"]="新秀礼包(瑜)",
    ["libao093"]="每日礼包",
    ["libao094"]="限时礼包(东篱)",
    ["libao095"]="限时礼包(灞桥)",
    ["libao096"]="限时礼包(晚舟)",
    ["libao097"]="限时礼包(长亭)",
    ["libao098"]="名士礼包(开阳)",
    ["libao099"]="新秀礼包(琼)",
    ["libao100"]="新秀礼包(琚)",
    ["libao1000"]="每日礼包",
    ["libao1001"]="名士礼包(夏至)",
    ["libao1002"]="名士礼包(晚夏)",
    ["libao1003"]="悠悠入梦礼",
    ["libao1004"]="六月幸运福袋",
    ["libao1005"]="武学升级礼包",
    ["libao1006"]="不醉不归礼包",
    ["libao1007"]="经脉调息礼包",
    ["libao1008"]="神兵淬炼礼包",
    ["libao1009"]="限时礼包(伏月)",
    ["libao101"]="每日礼包",
    ["libao1010"]="限时礼包(且月)",
    ["libao1011"]="限时礼包(未月)",
    ["libao1012"]="兵器秘籍礼包",
    ["libao1013"]="拳脚秘籍礼包",
    ["libao1014"]="轻内秘籍礼包",
    ["libao1015"]="新秀礼包",
    ["libao1016"]="每日礼包",
    ["libao1017"]="名士礼包(大暑)",
    ["libao1018"]="名士礼包(小暑)",
    ["libao1019"]="悠悠入梦礼",
    ["libao102"]="限时礼包(北辰)",
    ["libao1020"]="七月幸运福袋",
    ["libao1021"]="武学升级礼包",
    ["libao1022"]="不醉不归礼包",
    ["libao1023"]="经脉调息礼包",
    ["libao1024"]="神兵淬炼礼包",
    ["libao1025"]="限时礼包(兰秋)",
    ["libao1026"]="限时礼包(建中)",
    ["libao1027"]="限时礼包(新秋)",
    ["libao1028"]="兵器秘籍礼包",
    ["libao1029"]="拳脚秘籍礼包",
    ["libao103"]="限时礼包(南浦)",
    ["libao1030"]="轻内秘籍礼包",
    ["libao1031"]="新秀礼包",
    ["libao1032"]="每日礼包",
    ["libao1033"]="名士礼包(立秋)",
    ["libao1034"]="名士礼包(处暑)",
    ["libao1035"]="悠悠入梦礼",
    ["libao1036"]="八月幸运福袋",
    ["libao1037"]="武学升级礼包",
    ["libao1038"]="不醉不归礼包",
    ["libao1039"]="经脉调息礼包",
    ["libao104"]="限时礼包(西楼)",
    ["libao1040"]="神兵淬炼礼包",
    ["libao1041"]="限时礼包(桂秋)",
    ["libao1042"]="限时礼包(商吕)",
    ["libao1043"]="限时礼包(竹春)",
    ["libao1044"]="兵器秘籍礼包",
    ["libao1045"]="拳脚秘籍礼包",
    ["libao1046"]="轻内秘籍礼包",
    ["libao1047"]="新秀礼包",
    ["libao1048"]="每日礼包",
    ["libao1049"]="名士礼包(中秋)",
    ["libao105"]="限时礼包(东床)",
    ["libao1050"]="名士礼包(秋分)",
    ["libao1051"]="悠悠入梦礼",
    ["libao1052"]="九月幸运福袋",
    ["libao1053"]="武学升级礼包",
    ["libao1054"]="不醉不归礼包",
    ["libao1055"]="经脉调息礼包",
    ["libao1056"]="神兵淬炼礼包",
    ["libao1057"]="限时礼包(菊月)",
    ["libao1058"]="限时礼包(柯月)",
    ["libao1059"]="限时礼包(暮秋)",
    ["libao106"]="名士礼包(天璇)",
    ["libao1060"]="兵器秘籍礼包",
    ["libao1061"]="拳脚秘籍礼包",
    ["libao1062"]="轻内秘籍礼包",
    ["libao1063"]="新秀礼包",
    ["libao1064"]="每日礼包",
    ["libao1065"]="名士礼包(重阳)",
    ["libao1066"]="名士礼包(霜降)",
    ["libao1067"]="悠悠入梦礼",
    ["libao1068"]="十月幸运福袋",
    ["libao1069"]="武学升级礼包",
    ["libao107"]="新秀礼包(琥)",
    ["libao1070"]="不醉不归礼包",
    ["libao1071"]="经脉调息礼包",
    ["libao1072"]="神兵淬炼礼包",
    ["libao1073"]="限时礼包(亥月)",
    ["libao1074"]="限时礼包(檀月)",
    ["libao1075"]="限时礼包(初冬)",
    ["libao1076"]="兵器秘籍礼包",
    ["libao1077"]="拳脚秘籍礼包",
    ["libao1078"]="轻内秘籍礼包",
    ["libao1079"]="新秀礼包",
    ["libao108"]="新秀礼包(珀)",
    ["libao1080"]="每日礼包",
    ["libao1081"]="名士礼包(小雪)",
    ["libao1082"]="名士礼包(立冬)",
    ["libao1083"]="悠悠入梦礼",
    ["libao1084"]="十一月幸运福袋",
    ["libao1085"]="武学升级礼包",
    ["libao1086"]="不醉不归礼包",
    ["libao1087"]="经脉调息礼包",
    ["libao1088"]="神兵淬炼礼包",
    ["libao1089"]="限时礼包(葭月)",
    ["libao109"]="每日礼包",
    ["libao1090"]="限时礼包(霞月)",
    ["libao1091"]="限时礼包(长至)",
    ["libao1092"]="兵器秘籍礼包",
    ["libao1093"]="拳脚秘籍礼包",
    ["libao1094"]="轻内秘籍礼包",
    ["libao1095"]="新秀礼包",
    ["libao1096"]="每日礼包",
    ["libao1097"]="名士礼包(大雪)",
    ["libao1098"]="名士礼包(冬至)",
    ["libao1099"]="悠悠入梦礼",
    ["libao110"]="限时礼包(紫薇)",
    ["libao1100"]="十二月幸运福袋",
    ["libao1101"]="武学升级礼包",
    ["libao1102"]="不醉不归礼包",
    ["libao1103"]="经脉调息礼包",
    ["libao1104"]="神兵淬炼礼包",
    ["libao1105"]="限时礼包(寅月)",
    ["libao1106"]="限时礼包(首阳)",
    ["libao1107"]="限时礼包(元月)",
    ["libao1108"]="兵器秘籍礼包",
    ["libao1109"]="拳脚秘籍礼包",
    ["libao111"]="限时礼包(红粟)",
    ["libao1110"]="轻内秘籍礼包",
    ["libao1111"]="新秀礼包",
    ["libao1112"]="每日礼包",
    ["libao1113"]="名士礼包(迎春)",
    ["libao1114"]="名士礼包(待福)",
    ["libao1115"]="悠悠入梦礼",
    ["libao1116"]="一月幸运福袋",
    ["libao1117"]="武学升级礼包",
    ["libao1118"]="不醉不归礼包",
    ["libao1119"]="经脉调息礼包",
    ["libao112"]="限时礼包(绿绮)",
    ["libao1120"]="神兵淬炼礼包",
    ["libao1121"]="限时礼包(新春)",
    ["libao1122"]="限时礼包(迎新)",
    ["libao1123"]="限时礼包(除夕)",
    ["libao1124"]="兵器秘籍礼包",
    ["libao1125"]="拳脚秘籍礼包",
    ["libao1126"]="轻内秘籍礼包",
    ["libao1127"]="新秀礼包",
    ["libao1128"]="每日礼包",
    ["libao1129"]="名士礼包(阖家)",
    ["libao113"]="限时礼包(白马)",
    ["libao1130"]="名士礼包(团圆)",
    ["libao1131"]="悠悠入梦礼",
    ["libao1132"]="二月幸运福袋",
    ["libao1133"]="武学升级礼包",
    ["libao1134"]="不醉不归礼包",
    ["libao1135"]="经脉调息礼包",
    ["libao1136"]="神兵淬炼礼包",
    ["libao1137"]="限时礼包(春分)",
    ["libao1138"]="限时礼包(惊蛰)",
    ["libao1139"]="限时礼包(莺月)",
    ["libao114"]="名士礼包(天权)",
    ["libao1140"]="兵器秘籍礼包",
    ["libao1141"]="拳脚秘籍礼包",
    ["libao1142"]="轻内秘籍礼包",
    ["libao1143"]="新秀礼包",
    ["libao1144"]="每日礼包",
    ["libao1145"]="名士礼包(上春)",
    ["libao1146"]="名士礼包(春日)",
    ["libao1147"]="悠悠入梦礼",
    ["libao1148"]="三月幸运福袋",
    ["libao1149"]="武学升级礼包",
    ["libao115"]="名士礼包(天相)",
    ["libao1150"]="不醉不归礼包",
    ["libao1151"]="经脉调息礼包",
    ["libao1152"]="神兵淬炼礼包",
    ["libao1153"]="限时礼包(清明)",
    ["libao1154"]="限时礼包(槐月)",
    ["libao1155"]="限时礼包(柳月)",
    ["libao1156"]="兵器秘籍礼包",
    ["libao1157"]="拳脚秘籍礼包",
    ["libao1158"]="轻内秘籍礼包",
    ["libao1159"]="新秀礼包",
    ["libao116"]="新秀礼包",
    ["libao1160"]="每日礼包",
    ["libao1161"]="名士礼包(断魂)",
    ["libao1162"]="名士礼包(祭祖)",
    ["libao1163"]="悠悠入梦礼",
    ["libao1164"]="四月幸运福袋",
    ["libao1165"]="武学升级礼包",
    ["libao1166"]="不醉不归礼包",
    ["libao1167"]="经脉调息礼包",
    ["libao1168"]="神兵淬炼礼包",
    ["libao1169"]="限时礼包(呜蜩)",
    ["libao117"]="每日礼包",
    ["libao1170"]="限时礼包(皋月)",
    ["libao1171"]="限时礼包(天中)",
    ["libao1172"]="兵器秘籍礼包",
    ["libao1173"]="拳脚秘籍礼包",
    ["libao1174"]="轻内秘籍礼包",
    ["libao1175"]="新秀礼包",
    ["libao1176"]="每日礼包",
    ["libao1177"]="名士礼包(超夏)",
    ["libao1178"]="名士礼包(劳动)",
    ["libao1179"]="悠悠入梦礼",
    ["libao118"]="元宵特典礼包",
    ["libao1180"]="五月幸运福袋",
    ["libao1181"]="武学升级礼包",
    ["libao1182"]="不醉不归礼包",
    ["libao1183"]="经脉调息礼包",
    ["libao1184"]="神兵淬炼礼包",
    ["libao1185"]="限时礼包(荷月)",
    ["libao1186"]="限时礼包(季夏)",
    ["libao1187"]="限时礼包(杪夏)",
    ["libao1188"]="兵器秘籍礼包",
    ["libao1189"]="拳脚秘籍礼包",
    ["libao119"]="限时礼包(号钟)",
    ["libao1190"]="轻内秘籍礼包",
    ["libao1191"]="新秀礼包",
    ["libao1192"]="每日礼包",
    ["libao1193"]="名士礼包(夏至)",
    ["libao1194"]="名士礼包(晚夏)",
    ["libao1195"]="悠悠入梦礼",
    ["libao1196"]="六月幸运福袋",
    ["libao1197"]="武学升级礼包",
    ["libao1198"]="不醉不归礼包",
    ["libao1199"]="经脉调息礼包",
    ["libao120"]="限时礼包(绕梁)",
    ["libao1200"]="神兵淬炼礼包",
    ["libao1201"]="限时礼包(伏月)",
    ["libao1202"]="限时礼包(且月)",
    ["libao1203"]="限时礼包(未月)",
    ["libao1204"]="兵器秘籍礼包",
    ["libao1205"]="拳脚秘籍礼包",
    ["libao1206"]="轻内秘籍礼包",
    ["libao1207"]="新秀礼包",
    ["libao1208"]="每日礼包",
    ["libao1209"]="名士礼包(大暑)",
    ["libao121"]="限时礼包(焦尾)",
    ["libao1210"]="名士礼包(小暑)",
    ["libao1211"]="悠悠入梦礼",
    ["libao1212"]="七月幸运福袋",
    ["libao1213"]="武学升级礼包",
    ["libao1214"]="不醉不归礼包",
    ["libao1215"]="经脉调息礼包",
    ["libao1216"]="神兵淬炼礼包",
    ["libao1217"]="限时礼包(兰秋)",
    ["libao1218"]="限时礼包(建中)",
    ["libao1219"]="限时礼包(新秋)",
    ["libao122"]="限时礼包(春雷)",
    ["libao1220"]="兵器秘籍礼包",
    ["libao1221"]="拳脚秘籍礼包",
    ["libao1222"]="轻内秘籍礼包",
    ["libao1223"]="新秀礼包",
    ["libao1224"]="每日礼包",
    ["libao1225"]="名士礼包(立秋)",
    ["libao1226"]="名士礼包(处暑)",
    ["libao1227"]="悠悠入梦礼",
    ["libao1228"]="八月幸运福袋",
    ["libao1229"]="武学升级礼包",
    ["libao123"]="名士礼包(天梁)",
    ["libao1230"]="不醉不归礼包",
    ["libao1231"]="经脉调息礼包",
    ["libao1232"]="神兵淬炼礼包",
    ["libao1233"]="限时礼包(桂秋)",
    ["libao1234"]="限时礼包(商吕)",
    ["libao1235"]="限时礼包(竹春)",
    ["libao1236"]="兵器秘籍礼包",
    ["libao1237"]="拳脚秘籍礼包",
    ["libao1238"]="轻内秘籍礼包",
    ["libao1239"]="新秀礼包",
    ["libao124"]="名士礼包(天府)",
    ["libao1240"]="每日礼包",
    ["libao1241"]="名士礼包(中秋)",
    ["libao1242"]="名士礼包(秋分)",
    ["libao1243"]="悠悠入梦礼",
    ["libao1244"]="九月幸运福袋",
    ["libao1245"]="武学升级礼包",
    ["libao1246"]="不醉不归礼包",
    ["libao1247"]="经脉调息礼包",
    ["libao1248"]="神兵淬炼礼包",
    ["libao1249"]="限时礼包(菊月)",
    ["libao125"]="新秀礼包",
    ["libao1250"]="限时礼包(柯月)",
    ["libao1251"]="限时礼包(暮秋)",
    ["libao1252"]="兵器秘籍礼包",
    ["libao1253"]="拳脚秘籍礼包",
    ["libao1254"]="轻内秘籍礼包",
    ["libao1255"]="新秀礼包",
    ["libao1256"]="每日礼包",
    ["libao1257"]="名士礼包(重阳)",
    ["libao1258"]="名士礼包(霜降)",
    ["libao1259"]="悠悠入梦礼",
    ["libao126"]="每日礼包",
    ["libao1260"]="十月幸运福袋",
    ["libao1261"]="武学升级礼包",
    ["libao1262"]="不醉不归礼包",
    ["libao1263"]="经脉调息礼包",
    ["libao1264"]="神兵淬炼礼包",
    ["libao1265"]="限时礼包(亥月)",
    ["libao1266"]="限时礼包(檀月)",
    ["libao1267"]="限时礼包(初冬)",
    ["libao1268"]="兵器秘籍礼包",
    ["libao1269"]="拳脚秘籍礼包",
    ["libao127"]="三月特典礼",
    ["libao1270"]="轻内秘籍礼包",
    ["libao1271"]="新秀礼包",
    ["libao1272"]="每日礼包",
    ["libao1273"]="名士礼包(小雪)",
    ["libao1274"]="名士礼包(立冬)",
    ["libao1275"]="悠悠入梦礼",
    ["libao1276"]="十一月幸运福袋",
    ["libao1277"]="武学升级礼包",
    ["libao1278"]="不醉不归礼包",
    ["libao1279"]="经脉调息礼包",
    ["libao128"]="限时礼包(汗青)",
    ["libao1280"]="神兵淬炼礼包",
    ["libao1281"]="限时礼包(葭月)",
    ["libao1282"]="限时礼包(霞月)",
    ["libao1283"]="限时礼包(长至)",
    ["libao1284"]="兵器秘籍礼包",
    ["libao1285"]="拳脚秘籍礼包",
    ["libao1286"]="轻内秘籍礼包",
    ["libao1287"]="新秀礼包",
    ["libao1288"]="每日礼包",
    ["libao1289"]="名士礼包(大雪)",
    ["libao129"]="限时礼包(寒食)",
    ["libao1290"]="名士礼包(冬至)",
    ["libao1291"]="悠悠入梦礼",
    ["libao1292"]="十二月幸运福袋",
    ["libao1293"]="武学升级礼包",
    ["libao1294"]="不醉不归礼包",
    ["libao1295"]="经脉调息礼包",
    ["libao1296"]="神兵淬炼礼包",
    ["libao1297"]="限时礼包(寅月)",
    ["libao1298"]="限时礼包(首阳)",
    ["libao1299"]="限时礼包(元月)",
    ["libao130"]="限时礼包(阳关)",
    ["libao1300"]="兵器秘籍礼包",
    ["libao1301"]="拳脚秘籍礼包",
    ["libao1302"]="轻内秘籍礼包",
    ["libao1303"]="新秀礼包",
    ["libao1304"]="每日礼包",
    ["libao1305"]="名士礼包(迎春)",
    ["libao1306"]="名士礼包(待福)",
    ["libao1307"]="悠悠入梦礼",
    ["libao1308"]="一月幸运福袋",
    ["libao1309"]="武学升级礼包",
    ["libao131"]="限时礼包(梨园)",
    ["libao1310"]="不醉不归礼包",
    ["libao1311"]="经脉调息礼包",
    ["libao1312"]="神兵淬炼礼包",
    ["libao1313"]="限时礼包(新春)",
    ["libao1314"]="限时礼包(迎新)",
    ["libao1315"]="限时礼包(除夕)",
    ["libao1316"]="兵器秘籍礼包",
    ["libao1317"]="拳脚秘籍礼包",
    ["libao1318"]="轻内秘籍礼包",
    ["libao1319"]="新秀礼包",
    ["libao132"]="名士礼包(周南)",
    ["libao1320"]="每日礼包",
    ["libao1321"]="名士礼包(阖家)",
    ["libao1322"]="名士礼包(团圆)",
    ["libao1323"]="悠悠入梦礼",
    ["libao1324"]="二月幸运福袋",
    ["libao1325"]="武学升级礼包",
    ["libao1326"]="不醉不归礼包",
    ["libao1327"]="经脉调息礼包",
    ["libao1328"]="神兵淬炼礼包",
    ["libao1329"]="限时礼包(春分)",
    ["libao133"]="名士礼包(召南)",
    ["libao1330"]="限时礼包(惊蛰)",
    ["libao1331"]="限时礼包(莺月)",
    ["libao1332"]="兵器秘籍礼包",
    ["libao1333"]="拳脚秘籍礼包",
    ["libao1334"]="轻内秘籍礼包",
    ["libao1335"]="新秀礼包",
    ["libao1336"]="每日礼包",
    ["libao1337"]="名士礼包(上春)",
    ["libao1338"]="名士礼包(春日)",
    ["libao1339"]="悠悠入梦礼",
    ["libao134"]="新秀礼包",
    ["libao1340"]="三月幸运福袋",
    ["libao1341"]="武学升级礼包",
    ["libao1342"]="不醉不归礼包",
    ["libao1343"]="经脉调息礼包",
    ["libao1344"]="神兵淬炼礼包",
    ["libao1345"]="限时礼包(清明)",
    ["libao1346"]="限时礼包(槐月)",
    ["libao1347"]="限时礼包(柳月)",
    ["libao1348"]="兵器秘籍礼包",
    ["libao1349"]="拳脚秘籍礼包",
    ["libao135"]="每日礼包",
    ["libao1350"]="轻内秘籍礼包",
    ["libao1351"]="新秀礼包",
    ["libao1352"]="每日礼包",
    ["libao1353"]="名士礼包(断魂)",
    ["libao1354"]="名士礼包(祭祖)",
    ["libao1355"]="悠悠入梦礼",
    ["libao1356"]="四月幸运福袋",
    ["libao1357"]="武学升级礼包",
    ["libao1358"]="不醉不归礼包",
    ["libao1359"]="经脉调息礼包",
    ["libao136"]="限时礼包(凤池)",
    ["libao1360"]="神兵淬炼礼包",
    ["libao1361"]="限时礼包(呜蜩)",
    ["libao1362"]="限时礼包(皋月)",
    ["libao1363"]="限时礼包(天中)",
    ["libao1364"]="兵器秘籍礼包",
    ["libao1365"]="拳脚秘籍礼包",
    ["libao1366"]="轻内秘籍礼包",
    ["libao1367"]="新秀礼包",
    ["libao1368"]="每日礼包",
    ["libao1369"]="名士礼包(超夏)",
    ["libao137"]="限时礼包(龙泉)",
    ["libao1370"]="名士礼包(劳动)",
    ["libao1371"]="悠悠入梦礼",
    ["libao1372"]="五月幸运福袋",
    ["libao1373"]="武学升级礼包",
    ["libao1374"]="不醉不归礼包",
    ["libao1375"]="经脉调息礼包",
    ["libao1376"]="神兵淬炼礼包",
    ["libao1377"]="限时礼包(荷月)",
    ["libao1378"]="限时礼包(季夏)",
    ["libao1379"]="限时礼包(杪夏)",
    ["libao138"]="限时礼包(虎丘)",
    ["libao1380"]="兵器秘籍礼包",
    ["libao1381"]="拳脚秘籍礼包",
    ["libao1382"]="轻内秘籍礼包",
    ["libao1383"]="新秀礼包",
    ["libao1384"]="每日礼包",
    ["libao1385"]="名士礼包(夏至)",
    ["libao1386"]="名士礼包(晚夏)",
    ["libao1387"]="悠悠入梦礼",
    ["libao1388"]="六月幸运福袋",
    ["libao1389"]="武学升级礼包",
    ["libao139"]="限时礼包(鹊桥)",
    ["libao1390"]="不醉不归礼包",
    ["libao1391"]="经脉调息礼包",
    ["libao1392"]="神兵淬炼礼包",
    ["libao1393"]="限时礼包(伏月)",
    ["libao1394"]="限时礼包(且月)",
    ["libao1395"]="限时礼包(未月)",
    ["libao1396"]="兵器秘籍礼包",
    ["libao1397"]="拳脚秘籍礼包",
    ["libao1398"]="轻内秘籍礼包",
    ["libao1399"]="新秀礼包",
    ["libao140"]="名士礼包(邶风)",
    ["libao1400"]="每日礼包",
    ["libao1401"]="名士礼包(大暑)",
    ["libao1402"]="名士礼包(小暑)",
    ["libao1403"]="悠悠入梦礼",
    ["libao1404"]="七月幸运福袋",
    ["libao1405"]="武学升级礼包",
    ["libao1406"]="不醉不归礼包",
    ["libao1407"]="经脉调息礼包",
    ["libao1408"]="神兵淬炼礼包",
    ["libao1409"]="限时礼包(兰秋)",
    ["libao141"]="名士礼包(王风)",
    ["libao1410"]="限时礼包(建中)",
    ["libao1411"]="限时礼包(新秋)",
    ["libao1412"]="兵器秘籍礼包",
    ["libao1413"]="拳脚秘籍礼包",
    ["libao1414"]="轻内秘籍礼包",
    ["libao1415"]="新秀礼包",
    ["libao1416"]="每日礼包",
    ["libao1417"]="名士礼包(立秋)",
    ["libao1418"]="名士礼包(处暑)",
    ["libao1419"]="悠悠入梦礼",
    ["libao142"]="新秀礼包",
    ["libao1420"]="八月幸运福袋",
    ["libao1421"]="武学升级礼包",
    ["libao1422"]="不醉不归礼包",
    ["libao1423"]="经脉调息礼包",
    ["libao1424"]="神兵淬炼礼包",
    ["libao1425"]="限时礼包(桂秋)",
    ["libao1426"]="限时礼包(商吕)",
    ["libao1427"]="限时礼包(竹春)",
    ["libao1428"]="兵器秘籍礼包",
    ["libao1429"]="拳脚秘籍礼包",
    ["libao143"]="每日礼包",
    ["libao1430"]="轻内秘籍礼包",
    ["libao1431"]="新秀礼包",
    ["libao1432"]="每日礼包",
    ["libao1433"]="名士礼包(中秋)",
    ["libao1434"]="名士礼包(秋分)",
    ["libao1435"]="悠悠入梦礼",
    ["libao1436"]="九月幸运福袋",
    ["libao1437"]="武学升级礼包",
    ["libao1438"]="不醉不归礼包",
    ["libao1439"]="经脉调息礼包",
    ["libao144"]="限时礼包(蓬莱)",
    ["libao1440"]="神兵淬炼礼包",
    ["libao1441"]="限时礼包(菊月)",
    ["libao1442"]="限时礼包(柯月)",
    ["libao1443"]="限时礼包(暮秋)",
    ["libao1444"]="兵器秘籍礼包",
    ["libao1445"]="拳脚秘籍礼包",
    ["libao1446"]="轻内秘籍礼包",
    ["libao1447"]="新秀礼包",
    ["libao1448"]="每日礼包",
    ["libao1449"]="名士礼包(重阳)",
    ["libao145"]="限时礼包(兰溪)",
    ["libao1450"]="名士礼包(霜降)",
    ["libao1451"]="悠悠入梦礼",
    ["libao1452"]="十月幸运福袋",
    ["libao1453"]="武学升级礼包",
    ["libao1454"]="不醉不归礼包",
    ["libao1455"]="经脉调息礼包",
    ["libao1456"]="神兵淬炼礼包",
    ["libao1457"]="限时礼包(亥月)",
    ["libao1458"]="限时礼包(檀月)",
    ["libao1459"]="限时礼包(初冬)",
    ["libao146"]="限时礼包(梁园)",
    ["libao1460"]="兵器秘籍礼包",
    ["libao1461"]="拳脚秘籍礼包",
    ["libao1462"]="轻内秘籍礼包",
    ["libao1463"]="新秀礼包",
    ["libao1464"]="每日礼包",
    ["libao1465"]="名士礼包(小雪)",
    ["libao1466"]="名士礼包(立冬)",
    ["libao1467"]="悠悠入梦礼",
    ["libao1468"]="十一月幸运福袋",
    ["libao1469"]="武学升级礼包",
    ["libao147"]="限时礼包(剑阁)",
    ["libao1470"]="不醉不归礼包",
    ["libao1471"]="经脉调息礼包",
    ["libao1472"]="神兵淬炼礼包",
    ["libao148"]="名士礼包(卫风)",
    ["libao149"]="名士礼包(齐风)",
    ["libao150"]="新秀礼包",
    ["libao151"]="每日礼包",
    ["libao152"]="限时礼包(咏絮)",
    ["libao153"]="限时礼包(磨杵)",
    ["libao154"]="限时礼包(结草)",
    ["libao155"]="限时礼包(点睛)",
    ["libao156"]="名士礼包(郑风)",
    ["libao157"]="名士礼包(秦风)",
    ["libao158"]="新秀礼包",
    ["libao159"]="每日礼包",
    ["libao160"]="七夕登陆礼包",
    ["libao161"]="限时礼包(投鞭)",
    ["libao162"]="限时礼包(折柳)",
    ["libao163"]="限时礼包(凿壁)",
    ["libao164"]="限时礼包(刻舟)",
    ["libao165"]="名士礼包(唐风)",
    ["libao166"]="名士礼包(魏风)",
    ["libao167"]="新秀礼包",
    ["libao168"]="每日礼包",
    ["libao169"]="限时礼包(青衿)",
    ["libao170"]="限时礼包(红袖)",
    ["libao171"]="限时礼包(黛眉)",
    ["libao172"]="限时礼包(金缕)",
    ["libao173"]="名士礼包(陈风)",
    ["libao174"]="名士礼包(曹风)",
    ["libao175"]="新秀礼包",
    ["libao176"]="每日礼包",
    ["libao177"]="限时礼包(国富)",
    ["libao178"]="限时礼包(民强)",
    ["libao179"]="限时礼包(天下)",
    ["libao180"]="限时礼包(大治)",
    ["libao181"]="名士礼包(文)",
    ["libao182"]="名士礼包(武)",
    ["libao183"]="新秀礼包",
    ["libao184"]="每日礼包",
    ["libao185"]="限时礼包(风华)",
    ["libao186"]="限时礼包(绝代)",
    ["libao187"]="限时礼包(沉鱼)",
    ["libao188"]="限时礼包(落雁)",
    ["libao189"]="名士礼包(闭月)",
    ["libao190"]="名士礼包(羞花)",
    ["libao191"]="新秀礼包",
    ["libao192"]="每日礼包",
    ["libao193"]="限时礼包(碎月)",
    ["libao194"]="限时礼包(八风)",
    ["libao195"]="限时礼包(玉茗)",
    ["libao196"]="限时礼包(留客)",
    ["libao197"]="名士礼包（玄微）",
    ["libao198"]="名士礼包（九宇）",
    ["libao199"]="新秀礼包",
    ["libao200"]="每日礼包",
    ["libao201"]="限时礼包(杜宇)",
    ["libao202"]="限时礼包(横云)",
    ["libao203"]="限时礼包(倾杯)",
    ["libao204"]="限时礼包(步月)",
    ["libao205"]="名士礼包(西河)",
    ["libao206"]="名士礼包(乐正)",
    ["libao207"]="新秀礼包",
    ["libao208"]="每日礼包",
    ["libao209"]="限时礼包(踏月)",
    ["libao210"]="限时礼包(春弄)",
    ["libao211"]="限时礼包(乐令)",
    ["libao212"]="限时礼包(湘月)",
    ["libao213"]="限时礼包(露华)",
    ["libao214"]="名士礼包(琴调)",
    ["libao215"]="名士礼包(歌令)",
    ["libao216"]="新秀礼包",
    ["libao217"]="每日礼包",
    ["libao218"]="元宵礼包",
    ["libao219"]="限时礼包(长春)",
    ["libao220"]="限时礼包(多丽)",
    ["libao221"]="限时礼包(相月)",
    ["libao222"]="限时礼包(簇水)",
    ["libao223"]="名士礼包(瑶花)",
    ["libao224"]="名士礼包(催雪)",
    ["libao225"]="新秀礼包",
    ["libao226"]="每日礼包",
    ["libao227"]="限时礼包(芳草)",
    ["libao228"]="限时礼包(阳春)",
    ["libao229"]="限时礼包(佳色)",
    ["libao230"]="限时礼包(绿意)",
    ["libao231"]="限时礼包(春晴)",
    ["libao232"]="名士礼包(孤鸾)",
    ["libao233"]="名士礼包(常夏)",
    ["libao234"]="新秀礼包",
    ["libao235"]="每日礼包",
    ["libao236"]="春雨如酥礼",
    ["libao237"]="如沐春风礼",
    ["libao238"]="梨花飞絮礼",
    ["libao239"]="限时礼包(东仙)",
    ["libao240"]="限时礼包(西施)",
    ["libao241"]="限时礼包(南杨)",
    ["libao242"]="限时礼包(北柳)",
    ["libao243"]="限时礼包(中季)",
    ["libao244"]="名士礼包(八塞)",
    ["libao245"]="名士礼包(入塞)",
    ["libao246"]="新秀礼包",
    ["libao247"]="每日礼包",
    ["libao248"]="限时礼包(河传)",
    ["libao249"]="限时礼包(鸣梭)",
    ["libao250"]="限时礼包(韵令)",
    ["libao251"]="限时礼包(离鸾)",
    ["libao252"]="五月狂欢礼包",
    ["libao253"]="名士礼包(防露)",
    ["libao254"]="名士礼包(露华)",
    ["libao255"]="新秀礼包",
    ["libao256"]="每日礼包",
    ["libao257"]="四方同耕礼",
    ["libao258"]="限时礼包(解红)",
    ["libao259"]="限时礼包(绿腰)",
    ["libao260"]="限时礼包(胜常)",
    ["libao261"]="限时礼包(古记)",
    ["libao262"]="季夏礼包",
    ["libao263"]="名士礼包(品令)",
    ["libao264"]="名士礼包(薄幸)",
    ["libao265"]="新秀礼包",
    ["libao266"]="每日礼包",
    ["libao267"]="八方礼包",
    ["libao268"]="端午龙游礼",
    ["libao269"]="限时礼包(宣情)",
    ["libao270"]="限时礼包(望梅)",
    ["libao271"]="限时礼包(琼台)",
    ["libao272"]="限时礼包(疏影)",
    ["libao273"]="盛夏礼包",
    ["libao274"]="名士礼包(梁令)",
    ["libao275"]="名士礼包(减兰)",
    ["libao276"]="新秀礼包",
    ["libao277"]="每日礼包",
    ["libao278"]="限时礼包(索酒)",
    ["libao279"]="限时礼包(夏州)",
    ["libao280"]="限时礼包(乐世)",
    ["libao281"]="限时礼包(白萱)",
    ["libao282"]="周年庆礼包",
    ["libao283"]="名士礼包(子夜)",
    ["libao284"]="名士礼包(不见)",
    ["libao285"]="新秀礼包",
    ["libao286"]="每日礼包",
    ["libao287"]="限时礼包(酹月)",
    ["libao288"]="限时礼包(镇西)",
    ["libao289"]="限时礼包(哨遍)",
    ["libao290"]="限时礼包(戚氏)",
    ["libao291"]="桂月礼包",
    ["libao292"]="名士礼包(西子)",
    ["libao293"]="名士礼包(西湖)",
    ["libao294"]="新秀礼包",
    ["libao295"]="每日礼包",
    ["libao296"]="永结同心礼",
    ["libao297"]="长相厮守礼",
    ["libao298"]="限时礼包(探春)",
    ["libao299"]="限时礼包(暗香)",
    ["libao300"]="限时礼包(情词)",
    ["libao301"]="限时礼包(凯歌)",
    ["libao302"]="暮秋礼包",
    ["libao303"]="名士礼包(寒姑)",
    ["libao304"]="名士礼包(塞姑)",
    ["libao305"]="新秀礼包",
    ["libao306"]="每日礼包",
    ["libao307"]="限时礼包(排歌)",
    ["libao308"]="限时礼包(留家)",
    ["libao309"]="限时礼包(胡州)",
    ["libao310"]="限时礼包(拜星)",
    ["libao311"]="国庆礼包",
    ["libao312"]="中秋礼包",
    ["libao313"]="名士礼包(垂阳)",
    ["libao314"]="名士礼包(秋霁)",
    ["libao315"]="新秀礼包",
    ["libao316"]="每日礼包",
    ["libao317"]="重阳登高礼",
    ["libao318"]="限时礼包(尾犯)",
    ["libao319"]="限时礼包(招潮)",
    ["libao320"]="限时礼包(侧犯)",
    ["libao321"]="限时礼包(录调)",
    ["libao322"]="冬月礼包",
    ["libao323"]="名士礼包(征招)",
    ["libao324"]="名士礼包(秋水)",
    ["libao325"]="新秀礼包",
    ["libao326"]="每日礼包",
    ["libao327"]="幽香伴梦礼",
    ["libao328"]="清风晓梦礼",
    ["libao329"]="沉香甜梦礼",
    ["libao330"]="限时礼包(花犯)",
    ["libao331"]="限时礼包(出塞)",
    ["libao332"]="限时礼包(红情)",
    ["libao333"]="限时礼包(合欢)",
    ["libao334"]="末冬礼包",
    ["libao335"]="幽香伴梦礼",
    ["libao336"]="清风晓梦礼",
    ["libao337"]="沉香甜梦礼",
    ["libao338"]="名士礼包(竹枝)",
    ["libao339"]="名士礼包(寻梅)",
    ["libao340"]="新秀礼包",
    ["libao341"]="每日礼包",
    ["libao342"]="豪侠牛气礼包",
    ["libao343"]="江湖神兵礼包",
    ["libao344"]="限时礼包(北辰)",
    ["libao345"]="限时礼包(南浦)",
    ["libao346"]="限时礼包(西楼)",
    ["libao347"]="限时礼包(东床)",
    ["libao348"]="幽香伴梦礼",
    ["libao349"]="清风晓梦礼",
    ["libao350"]="沉香甜梦礼",
    ["libao351"]="名士礼包(天璇)",
    ["libao352"]="名士礼包(天权)",
    ["libao353"]="新秀礼包",
    ["libao354"]="每日礼包",
    ["libao356"]="限时礼包(吉星)",
    ["libao357"]="限时礼包(高照)",
    ["libao358"]="限时礼包(吉祥)",
    ["libao359"]="限时礼包(如意)",
    ["libao360"]="寅月礼包",
    ["libao361"]="幽香伴梦礼",
    ["libao362"]="沉香甜梦礼",
    ["libao363"]="清风晓梦礼",
    ["libao364"]="名士礼包(天地)",
    ["libao365"]="名士礼包(人和)",
    ["libao366"]="新秀礼包",
    ["libao367"]="每日礼包",
    ["libao368"]="限时礼包（新日）",
    ["libao369"]="限时礼包（贺春）",
    ["libao370"]="限时礼包（报喜）",
    ["libao371"]="限时礼包(春暖)",
    ["libao372"]="限时礼包(花开)",
    ["libao373"]="限时礼包(百花)",
    ["libao374"]="限时礼包(争艳)",
    ["libao377"]="武林秘籍礼包",
    ["libao378"]="子鼠秘籍礼包",
    ["libao379"]="新秀礼包",
    ["libao380"]="每日礼包",
    ["libao381"]="名士礼包(鸟语)",
    ["libao382"]="名士礼包(花香)",
    ["libao383"]="幽香伴梦礼",
    ["libao384"]="沉香甜梦礼",
    ["libao385"]="清风晓梦礼",
    ["libao386"]="门派信物(一)",
    ["libao387"]="门派信物(二)",
    ["libao388"]="门派信物(三)",
    ["libao389"]="限时礼包(踏青)",
    ["libao390"]="限时礼包(行清)",
    ["libao391"]="限时礼包(仲春)",
    ["libao392"]="限时礼包(暮春)",
    ["libao393"]="武林秘籍礼包",
    ["libao394"]="子鼠秘籍礼包",
    ["libao395"]="新秀礼包",
    ["libao396"]="每日礼包",
    ["libao397"]="名士礼包(吐故)",
    ["libao398"]="名士礼包(纳新)",
    ["libao399"]="幽香伴梦礼",
    ["libao400"]="沉香甜梦礼",
    ["libao401"]="清风晓梦礼",
    ["libao402"]="门派信物(一)",
    ["libao403"]="门派信物(二)",
    ["libao404"]="门派信物(三)",
    ["libao405"]="限时礼包(蒲月)",
    ["libao406"]="限时礼包(天中)",
    ["libao407"]="限时礼包(立夏)",
    ["libao408"]="限时礼包(鸣蜩)",
    ["libao409"]="武林秘籍礼包",
    ["libao410"]="子鼠秘籍礼包",
    ["libao411"]="新秀礼包",
    ["libao412"]="每日礼包",
    ["libao413"]="名士礼包(郁蒸)",
    ["libao414"]="名士礼包(午月)",
    ["libao415"]="幽香伴梦礼",
    ["libao416"]="沉香甜梦礼",
    ["libao417"]="清风晓梦礼",
    ["libao418"]="门派信物(一)",
    ["libao419"]="门派信物(二)",
    ["libao420"]="门派信物(三)",
    ["libao421"]="限时礼包(端午)",
    ["libao422"]="限时礼包(龙舟)",
    ["libao423"]="限时礼包(天中)",
    ["libao424"]="限时礼包(正阳)",
    ["libao425"]="武林秘籍礼包",
    ["libao426"]="子鼠秘籍礼包",
    ["libao427"]="新秀礼包",
    ["libao428"]="每日礼包",
    ["libao429"]="名士礼包(极暑)",
    ["libao430"]="名士礼包(荷月)",
    ["libao431"]="幽香伴梦礼",
    ["libao432"]="沉香甜梦礼",
    ["libao433"]="清风晓梦礼",
    ["libao434"]="门派信物(一)",
    ["libao435"]="门派信物(二)",
    ["libao436"]="门派信物(三)",
    ["libao437"]="六月幸运福袋",
    ["libao438"]="限时礼包(小暑)",
    ["libao439"]="限时礼包(大暑)",
    ["libao440"]="限时礼包(中伏)",
    ["libao441"]="限时礼包(初伏)",
    ["libao442"]="武林秘籍礼包",
    ["libao443"]="子鼠秘籍礼包",
    ["libao444"]="新秀礼包",
    ["libao445"]="每日礼包",
    ["libao446"]="名士礼包(三伏)",
    ["libao447"]="名士礼包(三候)",
    ["libao448"]="幽香伴梦礼",
    ["libao449"]="沉香甜梦礼",
    ["libao450"]="清风晓梦礼",
    ["libao451"]="七月幸运福袋",
    ["libao452"]="武学升级礼包",
    ["libao453"]="内功升级礼包",
    ["libao454"]="经脉调息礼包",
    ["libao455"]="石青礼包",
    ["libao456"]="花青礼包",
    ["libao457"]="限时礼包(立秋)",
    ["libao458"]="限时礼包(七夕)",
    ["libao459"]="限时礼包(处暑)",
    ["libao460"]="武林秘籍礼包",
    ["libao461"]="子鼠秘籍礼包",
    ["libao462"]="新秀礼包",
    ["libao463"]="每日礼包",
    ["libao464"]="名士礼包(末伏)",
    ["libao465"]="名士礼包(出伏)",
    ["libao466"]="幽香伴梦礼",
    ["libao467"]="沉香甜梦礼",
    ["libao468"]="清风晓梦礼",
    ["libao469"]="八月幸运福袋",
    ["libao470"]="武学升级礼包",
    ["libao471"]="内功升级礼包",
    ["libao472"]="经脉调息礼包",
    ["libao473"]="限时礼包(菊月)",
    ["libao474"]="限时礼包(月夕)",
    ["libao475"]="限时礼包(白露)",
    ["libao476"]="武林秘籍礼包",
    ["libao477"]="子鼠秘籍礼包",
    ["libao478"]="新秀礼包",
    ["libao479"]="每日礼包",
    ["libao480"]="名士礼包(授衣)",
    ["libao481"]="名士礼包(青女)",
    ["libao482"]="幽香伴梦礼",
    ["libao483"]="沉香甜梦礼",
    ["libao484"]="清风晓梦礼",
    ["libao485"]="九月幸运福袋",
    ["libao486"]="武学升级礼包",
    ["libao487"]="内功升级礼包",
    ["libao488"]="经脉调息礼包",
    ["libao489"]="限时礼包(阳月)",
    ["libao490"]="限时礼包(重阳)",
    ["libao491"]="限时礼包(霜降)",
    ["libao492"]="武林秘籍礼包",
    ["libao493"]="子鼠秘籍礼包",
    ["libao494"]="新秀礼包",
    ["libao495"]="每日礼包",
    ["libao496"]="名士礼包(阳春)",
    ["libao497"]="名士礼包(露月)",
    ["libao498"]="悠悠入梦礼",
    ["libao501"]="十月幸运福袋",
    ["libao502"]="武学升级礼包",
    ["libao503"]="不醉不归礼包",
    ["libao504"]="经脉调息礼包",
    ["libao505"]="限时礼包(立冬)",
    ["libao506"]="限时礼包(小雪)",
    ["libao507"]="限时礼包(畅月)",
    ["libao508"]="兵器秘籍礼包",
    ["libao509"]="拳脚秘籍礼包",
    ["libao510"]="轻内秘籍礼包",
    ["libao511"]="新秀礼包",
    ["libao512"]="每日礼包",
    ["libao513"]="名士礼包(仲冬)",
    ["libao514"]="名士礼包(子月)",
    ["libao515"]="悠悠入梦礼",
    ["libao516"]="十一月幸运福袋",
    ["libao517"]="武学升级礼包",
    ["libao518"]="不醉不归礼包",
    ["libao519"]="经脉调息礼包",
    ["libao520"]="限时礼包(腊冬)",
    ["libao521"]="限时礼包(冰月)",
    ["libao522"]="限时礼包(清祀)",
    ["libao523"]="兵器秘籍礼包",
    ["libao524"]="拳脚秘籍礼包",
    ["libao525"]="轻内秘籍礼包",
    ["libao526"]="新秀礼包",
    ["libao527"]="每日礼包",
    ["libao528"]="名士礼包(严冬)",
    ["libao529"]="名士礼包(待春)",
    ["libao530"]="悠悠入梦礼",
    ["libao531"]="十二月幸运福袋",
    ["libao532"]="武学升级礼包",
    ["libao533"]="不醉不归礼包",
    ["libao534"]="经脉调息礼包",
    ["libao535"]="限时礼包(寅月)",
    ["libao536"]="限时礼包(首阳)",
    ["libao537"]="限时礼包(元月)",
    ["libao538"]="兵器秘籍礼包",
    ["libao539"]="拳脚秘籍礼包",
    ["libao540"]="轻内秘籍礼包",
    ["libao541"]="新秀礼包",
    ["libao542"]="每日礼包",
    ["libao543"]="名士礼包(迎春)",
    ["libao544"]="名士礼包(待福)",
    ["libao545"]="悠悠入梦礼",
    ["libao546"]="一月幸运福袋",
    ["libao547"]="武学升级礼包",
    ["libao548"]="不醉不归礼包",
    ["libao549"]="经脉调息礼包",
    ["libao550"]="限时礼包(新春)",
    ["libao551"]="限时礼包(迎新)",
    ["libao552"]="限时礼包(除夕)",
    ["libao553"]="兵器秘籍礼包",
    ["libao554"]="拳脚秘籍礼包",
    ["libao555"]="轻内秘籍礼包",
    ["libao556"]="新秀礼包",
    ["libao557"]="每日礼包",
    ["libao558"]="名士礼包(阖家)",
    ["libao559"]="名士礼包(团圆)",
    ["libao560"]="悠悠入梦礼",
    ["libao561"]="二月幸运福袋",
    ["libao562"]="武学升级礼包",
    ["libao563"]="不醉不归礼包",
    ["libao564"]="经脉调息礼包",
    ["libao565"]="虎年信物礼包",
    ["libao566"]="限时礼包(春分)",
    ["libao567"]="限时礼包(惊蛰)",
    ["libao568"]="限时礼包(莺月)",
    ["libao569"]="兵器秘籍礼包",
    ["libao570"]="拳脚秘籍礼包",
    ["libao571"]="轻内秘籍礼包",
    ["libao572"]="新秀礼包",
    ["libao573"]="每日礼包",
    ["libao574"]="名士礼包(上春)",
    ["libao575"]="名士礼包(春日)",
    ["libao576"]="悠悠入梦礼",
    ["libao577"]="三月幸运福袋",
    ["libao578"]="武学升级礼包",
    ["libao579"]="不醉不归礼包",
    ["libao580"]="经脉调息礼包",
    ["libao581"]="限时礼包(清明)",
    ["libao582"]="限时礼包(槐月)",
    ["libao583"]="限时礼包(柳月)",
    ["libao584"]="兵器秘籍礼包",
    ["libao585"]="拳脚秘籍礼包",
    ["libao586"]="轻内秘籍礼包",
    ["libao587"]="新秀礼包",
    ["libao588"]="每日礼包",
    ["libao589"]="名士礼包(断魂)",
    ["libao590"]="名士礼包(祭祖)",
    ["libao591"]="悠悠入梦礼",
    ["libao592"]="四月幸运福袋",
    ["libao593"]="武学升级礼包",
    ["libao594"]="不醉不归礼包",
    ["libao595"]="经脉调息礼包",
    ["libao596"]="限时礼包(呜蜩)",
    ["libao597"]="限时礼包(皋月)",
    ["libao598"]="限时礼包(天中)",
    ["libao599"]="兵器秘籍礼包",
    ["libao600"]="拳脚秘籍礼包",
    ["libao601"]="轻内秘籍礼包",
    ["libao602"]="新秀礼包",
    ["libao603"]="每日礼包",
    ["libao604"]="名士礼包(超夏)",
    ["libao605"]="名士礼包(劳动)",
    ["libao606"]="悠悠入梦礼",
    ["libao607"]="五月幸运福袋",
    ["libao608"]="武学升级礼包",
    ["libao609"]="不醉不归礼包",
    ["libao610"]="经脉调息礼包",
    ["libao611"]="限时礼包(荷月)",
    ["libao612"]="限时礼包(季夏)",
    ["libao613"]="限时礼包(杪夏)",
    ["libao614"]="兵器秘籍礼包",
    ["libao615"]="拳脚秘籍礼包",
    ["libao616"]="轻内秘籍礼包",
    ["libao617"]="新秀礼包",
    ["libao618"]="每日礼包",
    ["libao619"]="名士礼包(夏至)",
    ["libao620"]="名士礼包(晚夏)",
    ["libao621"]="悠悠入梦礼",
    ["libao622"]="六月幸运福袋",
    ["libao623"]="武学升级礼包",
    ["libao624"]="不醉不归礼包",
    ["libao625"]="经脉调息礼包",
    ["libao626"]="限时礼包(伏月)",
    ["libao627"]="限时礼包(且月)",
    ["libao628"]="限时礼包(未月)",
    ["libao629"]="兵器秘籍礼包",
    ["libao630"]="拳脚秘籍礼包",
    ["libao631"]="轻内秘籍礼包",
    ["libao632"]="新秀礼包",
    ["libao633"]="每日礼包",
    ["libao634"]="名士礼包(大暑)",
    ["libao635"]="名士礼包(小暑)",
    ["libao636"]="悠悠入梦礼",
    ["libao637"]="七月幸运福袋",
    ["libao638"]="武学升级礼包",
    ["libao639"]="不醉不归礼包",
    ["libao640"]="经脉调息礼包",
    ["libao641"]="四柳印礼包",
    ["libao642"]="限时礼包(兰秋)",
    ["libao643"]="限时礼包(建中)",
    ["libao644"]="限时礼包(新秋)",
    ["libao645"]="兵器秘籍礼包",
    ["libao646"]="拳脚秘籍礼包",
    ["libao647"]="轻内秘籍礼包",
    ["libao648"]="新秀礼包",
    ["libao649"]="每日礼包",
    ["libao650"]="名士礼包(立秋)",
    ["libao651"]="名士礼包(处暑)",
    ["libao652"]="悠悠入梦礼",
    ["libao653"]="八月幸运福袋",
    ["libao654"]="武学升级礼包",
    ["libao655"]="不醉不归礼包",
    ["libao656"]="经脉调息礼包",
    ["libao657"]="限时礼包(桂秋)",
    ["libao658"]="限时礼包(商吕)",
    ["libao659"]="限时礼包(竹春)",
    ["libao660"]="兵器秘籍礼包",
    ["libao661"]="拳脚秘籍礼包",
    ["libao662"]="轻内秘籍礼包",
    ["libao663"]="新秀礼包",
    ["libao664"]="每日礼包",
    ["libao665"]="名士礼包(中秋)",
    ["libao666"]="名士礼包(秋分)",
    ["libao667"]="悠悠入梦礼",
    ["libao668"]="九月幸运福袋",
    ["libao669"]="武学升级礼包",
    ["libao670"]="不醉不归礼包",
    ["libao671"]="经脉调息礼包",
    ["libao672"]="神兵淬炼礼包",
    ["libao673"]="限时礼包(菊月)",
    ["libao674"]="限时礼包(柯月)",
    ["libao675"]="限时礼包(暮秋)",
    ["libao676"]="兵器秘籍礼包",
    ["libao677"]="拳脚秘籍礼包",
    ["libao678"]="轻内秘籍礼包",
    ["libao679"]="新秀礼包",
    ["libao680"]="每日礼包",
    ["libao681"]="名士礼包(重阳)",
    ["libao682"]="名士礼包(霜降)",
    ["libao683"]="悠悠入梦礼",
    ["libao684"]="十月幸运福袋",
    ["libao685"]="武学升级礼包",
    ["libao686"]="不醉不归礼包",
    ["libao687"]="经脉调息礼包",
    ["libao688"]="神兵淬炼礼包",
    ["libao689"]="限时礼包(亥月)",
    ["libao690"]="限时礼包(檀月)",
    ["libao691"]="限时礼包(初冬)",
    ["libao692"]="兵器秘籍礼包",
    ["libao693"]="拳脚秘籍礼包",
    ["libao694"]="轻内秘籍礼包",
    ["libao695"]="新秀礼包",
    ["libao696"]="每日礼包",
    ["libao697"]="名士礼包(小雪)",
    ["libao698"]="名士礼包(立冬)",
    ["libao699"]="悠悠入梦礼",
    ["libao700"]="十一月幸运福袋",
    ["libao701"]="武学升级礼包",
    ["libao702"]="不醉不归礼包",
    ["libao703"]="经脉调息礼包",
    ["libao704"]="神兵淬炼礼包",
    ["libao705"]="限时礼包(葭月)",
    ["libao706"]="限时礼包(霞月)",
    ["libao707"]="限时礼包(长至)",
    ["libao708"]="兵器秘籍礼包",
    ["libao709"]="拳脚秘籍礼包",
    ["libao710"]="轻内秘籍礼包",
    ["libao711"]="新秀礼包",
    ["libao712"]="每日礼包",
    ["libao713"]="名士礼包(大雪)",
    ["libao714"]="名士礼包(冬至)",
    ["libao715"]="悠悠入梦礼",
    ["libao716"]="十二月幸运福袋",
    ["libao717"]="武学升级礼包",
    ["libao718"]="不醉不归礼包",
    ["libao719"]="经脉调息礼包",
    ["libao720"]="神兵淬炼礼包",
    ["libao721"]="限时礼包(寅月)",
    ["libao722"]="限时礼包(首阳)",
    ["libao723"]="限时礼包(元月)",
    ["libao724"]="兵器秘籍礼包",
    ["libao725"]="拳脚秘籍礼包",
    ["libao726"]="轻内秘籍礼包",
    ["libao727"]="新秀礼包",
    ["libao728"]="每日礼包",
    ["libao729"]="名士礼包(迎春)",
    ["libao730"]="名士礼包(待福)",
    ["libao731"]="悠悠入梦礼",
    ["libao732"]="一月幸运福袋",
    ["libao733"]="武学升级礼包",
    ["libao734"]="不醉不归礼包",
    ["libao735"]="经脉调息礼包",
    ["libao736"]="神兵淬炼礼包",
    ["libao737"]="限时礼包(新春)",
    ["libao738"]="限时礼包(迎新)",
    ["libao739"]="限时礼包(除夕)",
    ["libao740"]="兵器秘籍礼包",
    ["libao741"]="拳脚秘籍礼包",
    ["libao742"]="轻内秘籍礼包",
    ["libao743"]="新秀礼包",
    ["libao744"]="每日礼包",
    ["libao745"]="名士礼包(阖家)",
    ["libao746"]="名士礼包(团圆)",
    ["libao747"]="悠悠入梦礼",
    ["libao748"]="二月幸运福袋",
    ["libao749"]="武学升级礼包",
    ["libao750"]="不醉不归礼包",
    ["libao751"]="经脉调息礼包",
    ["libao752"]="神兵淬炼礼包",
    ["libao753"]="限时礼包(春分)",
    ["libao754"]="限时礼包(惊蛰)",
    ["libao755"]="限时礼包(莺月)",
    ["libao756"]="兵器秘籍礼包",
    ["libao757"]="拳脚秘籍礼包",
    ["libao758"]="轻内秘籍礼包",
    ["libao759"]="新秀礼包",
    ["libao760"]="每日礼包",
    ["libao761"]="名士礼包(上春)",
    ["libao762"]="名士礼包(春日)",
    ["libao763"]="悠悠入梦礼",
    ["libao764"]="三月幸运福袋",
    ["libao765"]="武学升级礼包",
    ["libao766"]="不醉不归礼包",
    ["libao767"]="经脉调息礼包",
    ["libao768"]="神兵淬炼礼包",
    ["libao769"]="限时礼包(清明)",
    ["libao770"]="限时礼包(槐月)",
    ["libao771"]="限时礼包(柳月)",
    ["libao772"]="兵器秘籍礼包",
    ["libao773"]="拳脚秘籍礼包",
    ["libao774"]="轻内秘籍礼包",
    ["libao775"]="新秀礼包",
    ["libao776"]="每日礼包",
    ["libao777"]="名士礼包(断魂)",
    ["libao778"]="名士礼包(祭祖)",
    ["libao779"]="悠悠入梦礼",
    ["libao780"]="四月幸运福袋",
    ["libao781"]="武学升级礼包",
    ["libao782"]="不醉不归礼包",
    ["libao783"]="经脉调息礼包",
    ["libao784"]="神兵淬炼礼包",
    ["libao785"]="限时礼包(呜蜩)",
    ["libao786"]="限时礼包(皋月)",
    ["libao787"]="限时礼包(天中)",
    ["libao788"]="兵器秘籍礼包",
    ["libao789"]="拳脚秘籍礼包",
    ["libao790"]="轻内秘籍礼包",
    ["libao791"]="新秀礼包",
    ["libao792"]="每日礼包",
    ["libao793"]="名士礼包(超夏)",
    ["libao794"]="名士礼包(劳动)",
    ["libao795"]="悠悠入梦礼",
    ["libao796"]="五月幸运福袋",
    ["libao797"]="武学升级礼包",
    ["libao798"]="不醉不归礼包",
    ["libao799"]="经脉调息礼包",
    ["libao800"]="神兵淬炼礼包",
    ["libao801"]="限时礼包(荷月)",
    ["libao802"]="限时礼包(季夏)",
    ["libao803"]="限时礼包(杪夏)",
    ["libao804"]="兵器秘籍礼包",
    ["libao805"]="拳脚秘籍礼包",
    ["libao806"]="轻内秘籍礼包",
    ["libao807"]="新秀礼包",
    ["libao808"]="每日礼包",
    ["libao809"]="名士礼包(夏至)",
    ["libao810"]="名士礼包(晚夏)",
    ["libao811"]="悠悠入梦礼",
    ["libao812"]="六月幸运福袋",
    ["libao813"]="武学升级礼包",
    ["libao814"]="不醉不归礼包",
    ["libao815"]="经脉调息礼包",
    ["libao816"]="神兵淬炼礼包",
    ["libao817"]="限时礼包(伏月)",
    ["libao818"]="限时礼包(且月)",
    ["libao819"]="限时礼包(未月)",
    ["libao820"]="兵器秘籍礼包",
    ["libao821"]="拳脚秘籍礼包",
    ["libao822"]="轻内秘籍礼包",
    ["libao823"]="新秀礼包",
    ["libao824"]="每日礼包",
    ["libao825"]="名士礼包(大暑)",
    ["libao826"]="名士礼包(小暑)",
    ["libao827"]="悠悠入梦礼",
    ["libao828"]="七月幸运福袋",
    ["libao829"]="武学升级礼包",
    ["libao830"]="不醉不归礼包",
    ["libao831"]="经脉调息礼包",
    ["libao832"]="神兵淬炼礼包",
    ["libao833"]="限时礼包(兰秋)",
    ["libao834"]="限时礼包(建中)",
    ["libao835"]="限时礼包(新秋)",
    ["libao836"]="兵器秘籍礼包",
    ["libao837"]="拳脚秘籍礼包",
    ["libao838"]="轻内秘籍礼包",
    ["libao839"]="新秀礼包",
    ["libao840"]="每日礼包",
    ["libao841"]="名士礼包(立秋)",
    ["libao842"]="名士礼包(处暑)",
    ["libao843"]="悠悠入梦礼",
    ["libao844"]="八月幸运福袋",
    ["libao845"]="武学升级礼包",
    ["libao846"]="不醉不归礼包",
    ["libao847"]="经脉调息礼包",
    ["libao848"]="神兵淬炼礼包",
    ["libao849"]="限时礼包(桂秋)",
    ["libao850"]="限时礼包(商吕)",
    ["libao851"]="限时礼包(竹春)",
    ["libao852"]="兵器秘籍礼包",
    ["libao853"]="拳脚秘籍礼包",
    ["libao854"]="轻内秘籍礼包",
    ["libao855"]="新秀礼包",
    ["libao856"]="每日礼包",
    ["libao857"]="名士礼包(中秋)",
    ["libao858"]="名士礼包(秋分)",
    ["libao859"]="悠悠入梦礼",
    ["libao860"]="九月幸运福袋",
    ["libao861"]="武学升级礼包",
    ["libao862"]="不醉不归礼包",
    ["libao863"]="经脉调息礼包",
    ["libao864"]="神兵淬炼礼包",
    ["libao865"]="限时礼包(菊月)",
    ["libao866"]="限时礼包(柯月)",
    ["libao867"]="限时礼包(暮秋)",
    ["libao868"]="兵器秘籍礼包",
    ["libao869"]="拳脚秘籍礼包",
    ["libao870"]="轻内秘籍礼包",
    ["libao871"]="新秀礼包",
    ["libao872"]="每日礼包",
    ["libao873"]="名士礼包(重阳)",
    ["libao874"]="名士礼包(霜降)",
    ["libao875"]="悠悠入梦礼",
    ["libao876"]="十月幸运福袋",
    ["libao877"]="武学升级礼包",
    ["libao878"]="不醉不归礼包",
    ["libao879"]="经脉调息礼包",
    ["libao880"]="神兵淬炼礼包",
    ["libao881"]="限时礼包(亥月)",
    ["libao882"]="限时礼包(檀月)",
    ["libao883"]="限时礼包(初冬)",
    ["libao884"]="兵器秘籍礼包",
    ["libao885"]="拳脚秘籍礼包",
    ["libao886"]="轻内秘籍礼包",
    ["libao887"]="新秀礼包",
    ["libao888"]="每日礼包",
    ["libao889"]="名士礼包(小雪)",
    ["libao890"]="名士礼包(立冬)",
    ["libao891"]="悠悠入梦礼",
    ["libao892"]="十一月幸运福袋",
    ["libao893"]="武学升级礼包",
    ["libao894"]="不醉不归礼包",
    ["libao895"]="经脉调息礼包",
    ["libao896"]="神兵淬炼礼包",
    ["libao897"]="限时礼包(葭月)",
    ["libao898"]="限时礼包(霞月)",
    ["libao899"]="限时礼包(长至)",
    ["libao900"]="兵器秘籍礼包",
    ["libao901"]="拳脚秘籍礼包",
    ["libao902"]="轻内秘籍礼包",
    ["libao903"]="新秀礼包",
    ["libao904"]="每日礼包",
    ["libao905"]="名士礼包(大雪)",
    ["libao906"]="名士礼包(冬至)",
    ["libao907"]="悠悠入梦礼",
    ["libao908"]="十一月幸运福袋",
    ["libao909"]="武学升级礼包",
    ["libao910"]="不醉不归礼包",
    ["libao911"]="经脉调息礼包",
    ["libao912"]="神兵淬炼礼包",
    ["libao913"]="限时礼包(寅月)",
    ["libao914"]="限时礼包(首阳)",
    ["libao915"]="限时礼包(元月)",
    ["libao916"]="兵器秘籍礼包",
    ["libao917"]="拳脚秘籍礼包",
    ["libao918"]="轻内秘籍礼包",
    ["libao919"]="新秀礼包",
    ["libao920"]="每日礼包",
    ["libao921"]="名士礼包(迎春)",
    ["libao922"]="名士礼包(待福)",
    ["libao923"]="悠悠入梦礼",
    ["libao924"]="一月幸运福袋",
    ["libao925"]="武学升级礼包",
    ["libao926"]="不醉不归礼包",
    ["libao927"]="经脉调息礼包",
    ["libao928"]="神兵淬炼礼包",
    ["libao929"]="限时礼包(新春)",
    ["libao930"]="限时礼包(迎新)",
    ["libao931"]="限时礼包(除夕)",
    ["libao932"]="兵器秘籍礼包",
    ["libao933"]="拳脚秘籍礼包",
    ["libao934"]="轻内秘籍礼包",
    ["libao935"]="新秀礼包",
    ["libao936"]="每日礼包",
    ["libao937"]="名士礼包(阖家)",
    ["libao938"]="名士礼包(团圆)",
    ["libao939"]="悠悠入梦礼",
    ["libao940"]="二月幸运福袋",
    ["libao941"]="武学升级礼包",
    ["libao942"]="不醉不归礼包",
    ["libao943"]="经脉调息礼包",
    ["libao944"]="神兵淬炼礼包",
    ["libao945"]="限时礼包(春分)",
    ["libao946"]="限时礼包(惊蛰)",
    ["libao947"]="限时礼包(莺月)",
    ["libao948"]="兵器秘籍礼包",
    ["libao949"]="拳脚秘籍礼包",
    ["libao950"]="轻内秘籍礼包",
    ["libao951"]="新秀礼包",
    ["libao952"]="每日礼包",
    ["libao953"]="名士礼包(上春)",
    ["libao954"]="名士礼包(春日)",
    ["libao955"]="悠悠入梦礼",
    ["libao956"]="三月幸运福袋",
    ["libao957"]="武学升级礼包",
    ["libao958"]="不醉不归礼包",
    ["libao959"]="经脉调息礼包",
    ["libao960"]="神兵淬炼礼包",
    ["libao961"]="限时礼包(清明)",
    ["libao962"]="限时礼包(槐月)",
    ["libao963"]="限时礼包(柳月)",
    ["libao964"]="兵器秘籍礼包",
    ["libao965"]="拳脚秘籍礼包",
    ["libao966"]="轻内秘籍礼包",
    ["libao967"]="新秀礼包",
    ["libao968"]="每日礼包",
    ["libao969"]="名士礼包(断魂)",
    ["libao970"]="名士礼包(祭祖)",
    ["libao971"]="悠悠入梦礼",
    ["libao972"]="四月幸运福袋",
    ["libao973"]="武学升级礼包",
    ["libao974"]="不醉不归礼包",
    ["libao975"]="经脉调息礼包",
    ["libao976"]="神兵淬炼礼包",
    ["libao977"]="限时礼包(呜蜩)",
    ["libao978"]="限时礼包(皋月)",
    ["libao979"]="限时礼包(天中)",
    ["libao980"]="兵器秘籍礼包",
    ["libao981"]="拳脚秘籍礼包",
    ["libao982"]="轻内秘籍礼包",
    ["libao983"]="新秀礼包",
    ["libao984"]="每日礼包",
    ["libao985"]="名士礼包(超夏)",
    ["libao986"]="名士礼包(劳动)",
    ["libao987"]="悠悠入梦礼",
    ["libao988"]="五月幸运福袋",
    ["libao989"]="武学升级礼包",
    ["libao990"]="不醉不归礼包",
    ["libao991"]="经脉调息礼包",
    ["libao992"]="神兵淬炼礼包",
    ["libao993"]="限时礼包(荷月)",
    ["libao994"]="限时礼包(季夏)",
    ["libao995"]="限时礼包(杪夏)",
    ["libao996"]="兵器秘籍礼包",
    ["libao997"]="拳脚秘籍礼包",
    ["libao998"]="轻内秘籍礼包",
    ["libao999"]="新秀礼包",
    ["libaozhuanyong1"]="盛唐阁小福袋",
    ["libaozhuanyong2"]="七宝牛羊锅（满）",
    ["libaozhuanyong3"]="盛唐阁藏书集",
    ["libashanxibox1"]="力拔山兮残页",
    ["libashanxicanye"]="力拔山兮残页",
    ["lidangqunmocanye"]="力荡群魔残页",
    ["lidichengfocanye"]="立地成佛残页",
    ["liehuomiji"]="烈火秘籍",
    ["lietucanye"]="裂土残页",
    ["lijianheyicanye"]="离坚合异残页",
    ["lilianbaoxiang1"]="历练宝箱",
    ["lilianbaoxiang2"]="历练宝箱",
    ["lilianbaoxiang3"]="历练宝箱",
    ["lilianbaoxiang4"]="历练宝箱",
    ["lilianbaoxiang5"]="历练宝箱",
    ["lingdongruyancanye"]="灵动如燕残页",
    ["lingeringSoundcanye"]="余音奏残页",
    ["lingkongzhixuecanye"]="凌空指穴残页",
    ["lingshi1"]="灵石",
    ["lingxiaoxinfa1"]="凌霄心法",
    ["lingxiaoxinfa2"]="凌霄心法残篇之一",
    ["lingxiaoxinfa3"]="凌霄心法残篇之二",
    ["lingxiaoxinfa4"]="凌霄心法残篇之三",
    ["lingxiaoxinfa5"]="凌霄心法残篇之四",
    ["lingxibox1"]="灵羽秘宝",
    ["lingxicpbox1"]="灵羽一指残篇宝箱",
    ["lingxiyizhi"]="灵羽一指",
    ["lingxiyizhi1"]="灵羽一指残篇之一",
    ["lingxiyizhi2"]="灵羽一指残篇之二",
    ["lingxiyizhi3"]="灵羽一指残篇之三",
    ["lingxiyizhi4"]="灵羽一指残篇之四",
    ["lingxiyizhi5"]="灵羽一指残篇之五",
    ["lingyuanjuecanye"]="灵元诀残页",
    ["lingyuanxinfa1"]="灵元心法",
    ["lingzhicao"]="灵智草",
    ["liquidateKharmacanye"]="清业入寂残页",
    ["liuchundai"]="柳春带",
    ["liufenghuixuecanye"]="流风回雪残页",
    ["liuguangpocanye"]="流光破残页",
    ["liumaifumocanye"]="锁脉伏魔残页",
    ["liumaijingshencanye"]="六神倒逆残页",
    ["liuyuefudai1"]="六月福袋",
    ["liuyuejianjuecanye"]="流月剑诀残页",
    ["liuyunganlu"]="流云甘露",
    ["liuyunganlus"]="流云甘露(5瓶)",
    ["liwuxufacanye"]="例无虚发残页",
    ["liyouweidaicanye"]="力有未逮残页",
    ["longchucanghaicanye"]="龙出沧海残页",
    ["longchucanghaimiji"]="龙出沧海秘籍",
    ["longxiangzhilicanye"]="六趣轮回残页",
    ["longyoujianghaicanye"]="龙游江海残页",
    ["longyoujianghaimiji"]="龙游江海秘籍",
    ["longyueyunkaicanye"]="龙跃云开残页",
    ["longzhaoxiaolingcanye"]="龙诏啸令残页",
    ["lotusShineBuddhaLightcanye"]="莲绽佛光残页",
    ["lubanshumiji"]="鲁班术秘籍",
    ["luckTroubleCoexistcanye"]="福祸相生残页",
    ["luckybox1"]="好运宝箱",
    ["luckybox2"]="吉祥宝箱",
    ["luminTemperEdgecanye"]="明焰固锋残页",
    ["luminescenceMidnightcanye"]="子夜明残页",
    ["lunjianbcgift"]="论剑补偿礼",
    ["luohailingbocanye"]="洛神凌波残页",
    ["luohancanye"]="罗汉残页",
    ["luoricanye"]="落日残页",
    ["luoyue1"]="落月山庄低级残页",
    ["luoyue2"]="落月山庄中级残页",
    ["luoyue3"]="落月山庄高级残页",
    ["luoyue4"]="落月山庄顶级残页",
    ["luoyue5"]="落月山庄中级残页",
    ["luoyue6"]="落月山庄高级残页",
    ["luoyue7"]="落月山庄顶级残页",
    ["luoyuebook001"]="剑法总纲",
    ["luoyuejianyicanye"]="落月剑意残页",
    ["luoyuewupin1"]="落月剑",
    ["luoyuewupin2"]="玄月令",
    ["luoyuexinwu"]="月饮",
    ["luwei"]="芦苇",
    ["lvfei001"]="绿肥",
    ["maculuohuacanye"]="马蹴落花残页",
    ["mantianfeixuecanye"]="漫天飞雪残页",
    ["mantianhuayucanye"]="漫天花雨残页",
    ["mao100"]="头巾",
    ["mao101"]="竹笠",
    ["mao102"]="软皮帽",
    ["mao103"]="丝绸虎皮头巾",
    ["mao104"]="侠士方巾",
    ["mao105"]="铁盔",
    ["mao106"]="青布道冠",
    ["mao107"]="明王冠",
    ["mao108"]="云纹冠",
    ["mao109"]="麻布头巾",
    ["mao110"]="临风冠",
    ["maozi001"]="永遇乐",
    ["mapwooden001"]="副本木人",
    ["maskitem01"]="石青",
    ["maskitem02"]="花青",
    ["maskitem03"]="菘蓝",
    ["maskitem04"]="蓼蓝",
    ["meidaxiabox1"]="梅大侠(限时返场)",
    ["meihuazhui"]="梅花坠",
    ["meikaiwuducanye"]="梅开五度残页",
    ["meiluoliuhecanye"]="梅落六合残页",
    ["meirongwan"]="美容丸",
    ["melodiousMelodycanye"]="气动玄音残页",
    ["mengganglihe"]="锰钢礼盒",
    ["mengjingbuchanglibao1"]="补偿礼包",
    ["mengpotang1"]="定魂汤",
    ["mengtianzhang"]="梦天掌",
    ["mengtianzhang1"]="梦天掌残篇之一",
    ["mengtianzhang2"]="梦天掌残篇之二",
    ["mengtianzhang3"]="梦天掌残篇之三",
    ["mengtianzhang4"]="梦天掌残篇之四",
    ["mengtianzhangbox1"]="梦天掌礼盒",
    ["menkecard1"]="沧浪帖",
    ["menpaicanye1"]="门派低级残页",
    ["menpaicanye2"]="门派中级残页",
    ["menpaicanye3"]="门派高级残页",
    ["menpaicanye4"]="门派顶级残页",
    ["meridianConvert1"]="洞元录残篇之一",
    ["meridianConvert2"]="洞元录残篇之二",
    ["meridianConvert3"]="洞元录残篇之三",
    ["meridianConvert4"]="洞元录残篇之四",
    ["meridianConvert5"]="洞元录残篇之五",
    ["meridianConvertbox"]="洞元录",
    ["meteorFallWelkincanye"]="飞星落九霄残页",
    ["mianju1000"]="戏曲面具(嫦娥)",
    ["mianju1001"]="戏曲面具(吴刚)",
    ["mianju1002"]="戏曲面具(姥姥)",
    ["mianju1003"]="戏曲面具(王维)",
    ["mianju1004"]="戏曲面具(郭少侠)",
    ["mianju1005"]="戏曲面具(杨公子)",
    ["mianju1006"]="戏曲面具(穆女侠)",
    ["mianju1007"]="戏曲面具(程姑娘)",
    ["mianju1008"]="戏曲面具(郭小姐)",
    ["mianju1009"]="戏曲面具(苗姑娘)",
    ["mianju1010"]="戏曲面具(华山首徒)",
    ["mianju1011"]="戏曲面具(岳小妹)",
    ["mianju1012"]="戏曲面具(杨大侠)",
    ["mianju1013"]="戏曲面具(古陵掌门)",
    ["mianju1014"]="戏曲面具(李仙姑)",
    ["mianju1015"]="戏曲面具(向先生)",
    ["mianju1016"]="戏曲面具(木姑娘)",
    ["mianju1017"]="戏曲面具(段公子)",
    ["mianju1018"]="戏曲面具(慕容公子)",
    ["mianju1019"]="戏曲面具(丁老仙)",
    ["mianju1020"]="戏曲面具(岳先生)",
    ["mianju1021"]="戏曲面具(黑无常)",
    ["mianju1022"]="戏曲面具(白无常)",
    ["mianju1023"]="戏曲面具(梅大侠)",
    ["mianju1024"]="穿云飞鹰信物",
    ["mianju1025"]="岳老三的信物",
    ["mianju1026"]="戏曲面具(屈原)",
    ["mianju1027"]="戏曲面具(湘夫人)",
    ["mianju1028"]="戏曲面具(黄姑娘)",
    ["mianju1029"]="戏曲面具(盈姑娘)",
    ["mianju1030"]="戏曲面具(钟姑娘)",
    ["mianju1031"]="戏曲面具(青小婉)",
    ["mianju1032"]="戏曲面具(柳玄风)",
    ["mianju1033"]="戏曲面具(洛还君)",
    ["mianju1034"]="戏曲面具(牛郎)",
    ["mianju1035"]="戏曲面具(织女)",
    ["mianju1036"]="戏曲面具(落水鬼)",
    ["mianju1037"]="戏曲面具(无面鬼)",
    ["mianju1038"]="戏曲面具(长发鬼)",
    ["mianju1039"]="戏曲面具(大头鬼)",
    ["mianju1040"]="戏曲面具(鬼王)",
    ["mianju1041"]="戏曲面具(后羿)",
    ["mianju1042"]="戏曲面具(玉兔)",
    ["mianju1043"]="戏曲面具(王真人)",
    ["mianju1044"]="戏曲面具(落英掌门)",
    ["mianju1045"]="戏曲面具(风流盗帅)",
    ["mianju1046"]="戏曲面具(大圣)",
    ["mianju1047"]="戏曲面具(令狐掌门)",
    ["mianju1048"]="戏曲面具(孔明)",
    ["mianju1049"]="戏曲面具(杨玉环)",
    ["mianju1050"]="戏曲面具(姑射龙女)",
    ["mianju1051"]="戏曲面具(杨少侠)",
    ["mianju1052"]="戏曲面具(神僧)",
    ["mianju1053"]="戏曲面具(神教教主)",
    ["mianju1054"]="戏曲面具(浪人忠信)",
    ["mianju1055"]="戏曲面具(伪信者罗兰)",
    ["mianju1056"]="戏曲面具(平遥公主)",
    ["mianju1057"]="戏曲面具(湘君)",
    ["mianju1058"]="戏曲面具(老叫花)",
    ["mianju1059"]="戏曲面具(宋清秋)",
    ["mianju1060"]="戏曲面具(劳伦斯)",
    ["mianju1061"]="戏曲面具(吐蕃国师)",
    ["mianju1062"]="戏曲面具(王家才女)",
    ["mianju1063"]="戏曲面具(边城浪客)",
    ["mianju1064"]="戏曲面具(韩一枫)",
    ["mianju1065"]="戏曲面具(黑市商人)",
    ["mianju1066"]="戏曲面具(丁红蝶)",
    ["mianju1067"]="戏曲面具(章作之)",
    ["mianju1068"]="戏曲面具(桃花仙子)",
    ["mianju1069"]="戏曲面具(牛头)",
    ["mianju1070"]="戏曲面具(马面)",
    ["mianju1071"]="戏曲面具(陆千侯)",
    ["mianju1072"]="戏曲面具(东岛主)",
    ["mianju1073"]="戏曲面具(岳凌薇)",
    ["mianju1074"]="戏曲面具(沈元龙)",
    ["mianju1075"]="戏曲面具(蓉姑娘)",
    ["mianju1076"]="戏曲面具(灶王)",
    ["mianju1077"]="戏曲面具(招财童子)",
    ["mianju1078"]="戏曲面具(狄水清)",
    ["mianju1079"]="戏曲面具(狱中人)",
    ["mianju1080"]="戏曲面具(师太)",
    ["mianju1081"]="戏曲面具(车夫)",
    ["mianju1082"]="戏曲面具(傩)",
    ["mianju1083"]="戏曲面具(赵武德)",
    ["mianju1084"]="戏曲面具(叶妄生)",
    ["mianju1085"]="戏曲面具(余夫人)",
    ["mianju1086"]="面具(武馆老管家)",
    ["mianju1087"]="戏曲面具(余志枭)",
    ["mianju1088"]="戏曲面具(守夜人)",
    ["mianju1089"]="戏曲面具(风流家丁)",
    ["mianju1090"]="戏曲面具(金牌家丁)",
    ["mianju1091"]="戏曲面具(任天南)",
    ["mianju1092"]="戏曲面具(戎装公主)",
    ["mianju1093"]="戏曲面具(卡米尔)",
    ["mianju1094"]="戏曲面具(沐临烟)",
    ["mianju1095"]="戏曲面具(凌云)",
    ["mianju1096"]="戏曲面具(明教圣女)",
    ["mianju1097"]="戏曲面具(萧侠盗)",
    ["mianju1098"]="戏曲面具(杨总管)",
    ["mianju1099"]="戏曲面具(幽冥教主)",
    ["mianju1100"]="戏曲面具(张教主)",
    ["mianju1101"]="戏曲面具(厌胜老祖)",
    ["mianju1102"]="戏曲面具(社神)",
    ["mianju1103"]="戏曲面具(雩)",
    ["mianju1104"]="戏曲面具(钟馗)",
    ["mianju1105"]="戏曲面具(唐不平)",
    ["mianju1106"]="戏曲面具(红衣女子)",
    ["mianju1107"]="戏曲面具(白发老者)",
    ["mianju1108"]="戏曲面具(风天行)",
    ["mianju1109"]="戏曲面具(山鬼)",
    ["mianju1110"]="戏曲面具(蒙古郡主)",
    ["mianju1111"]="戏曲面具(天竞门主)",
    ["mianju1112"]="戏曲面具(司徒迟)",
    ["mianju1113"]="戏曲面具(欧冶子)",
    ["mianju1114"]="戏曲面具(红娘)",
    ["mianju1115"]="戏曲面具(貂蝉)",
    ["mianju1116"]="戏曲面具(移花公子)",
    ["mianju1117"]="戏曲面具(段王)",
    ["mianju1118"]="戏曲面具(丁香)",
    ["mianju1119"]="戏曲面具(惊鸿燕)",
    ["mianju1120"]="戏曲面具(段潇)",
    ["mianju1121"]="戏曲面具(张天师)",
    ["mianju1122"]="戏曲面具(明左使)",
    ["mianju1123"]="戏曲面具(周姑娘)",
    ["mianju1124"]="戏曲面具(石少侠)",
    ["mianju1125"]="戏曲面具(萧楚王)",
    ["mianju1126"]="戏曲面具(朱姑娘)",
    ["mianju1127"]="戏曲面具(胡大侠)",
    ["mianju1128"]="戏曲面具(灵姑娘)",
    ["mianju1129"]="戏曲面具(紫衣姑娘)",
    ["mianju1130"]="戏曲面具(黄师傅)",
    ["mianju1131"]="戏曲面具(宝爷)",
    ["mianju1132"]="戏曲面具(越女青青)",
    ["mianju1133"]="戏曲面具(李魔头)",
    ["mianju1134"]="戏曲面具(素素)",
    ["mianju1135"]="戏曲面具(张真人)",
    ["mianju1136"]="戏曲面具(剑神)",
    ["mianju1137"]="戏曲面具(落英女侠)",
    ["mianju1138"]="戏曲面具(无悔妹妹)",
    ["mianju1139"]="戏曲面具(黑衣侠女)",
    ["mianju1140"]="戏曲面具(黑衣侠士)",
    ["mianju1141"]="戏曲面具(刀马旦)",
    ["mianju1142"]="戏曲面具(俏武生)",
    ["mianju1143"]="戏曲面具(任老魔头)",
    ["mianju1144"]="戏曲面具(幻花剑客)",
    ["mianju1145"]="戏曲面具(骑士莱恩)",
    ["mianju1146"]="戏曲面具(神使清秋)",
    ["mianju1147"]="戏曲面具(神使劳伦斯)",
    ["mianju1148"]="戏曲面具(御敌少年)",
    ["mianju1149"]="戏曲面具(牛郎)",
    ["mianju1150"]="戏曲面具(织女)",
    ["mianju1151"]="戏曲面具(夜叉)",
    ["mianju1152"]="戏曲面具(夜半书生)",
    ["mianju1153"]="戏曲面具(李魔头)",
    ["mianju1154"]="戏曲面具(林少侠)",
    ["mianju1155"]="戏曲面具(拳霸)",
    ["mianju1156"]="戏曲面具(狸奴入梦)",
    ["mianju1157"]="戏曲面具(奎丽尔)",
    ["mianju1158"]="戏曲面具(小二)",
    ["mianju1159"]="戏曲面具(陈撰乾)",
    ["mianju1160"]="戏曲面具(灵丹青)",
    ["mianju1161"]="戏曲面具(沈夜行)",
    ["mianju1162"]="戏曲面具(张胜岱)",
    ["mianju1163"]="戏曲面具(慕容米)",
    ["mianju1164"]="戏曲面具(金三娘)",
    ["mianju1165"]="戏曲面具(丁苓)",
    ["mianju1166"]="戏曲面具(冷菁)",
    ["mianju1167"]="戏曲面具(卡丽娜)",
    ["mianju1168"]="戏曲面具(财神)",
    ["mianju1169"]="戏曲面具(年兽)",
    ["mianju1170"]="戏曲面具(虎虎生威)",
    ["mianju1171"]="戏曲面具(归)",
    ["mianju1172"]="戏曲面具(黑商)",
    ["mianju1173"]="戏曲面具(白剑枫)",
    ["mianju1174"]="戏曲面具(秋月)",
    ["mianju1175"]="戏曲面具(苟酝嬴)",
    ["mianju1176"]="戏曲面具(白罴)",
    ["mianju1177"]="戏曲面具(牧童)",
    ["mianju1178"]="戏曲面具(陈梓祤)",
    ["mianju1179"]="戏曲面具(柳芊芊)",
    ["mianju1180"]="戏曲面具(醉仙)",
    ["mianju1181"]="戏曲面具(柳如烟)",
    ["mianju1182"]="戏曲面具(屈灵均)",
    ["mianju1183"]="戏曲面具(柳慕言)",
    ["mianju1184"]="戏曲面具(柳素素)",
    ["mianju1185"]="戏曲面具(岚兮)",
    ["mianju1186"]="戏曲面具(柳倩雯)",
    ["mianju1187"]="戏曲面具(云逸梦)",
    ["mianju1188"]="戏曲面具(真荣)",
    ["mianju1189"]="戏曲面具(绣女)",
    ["mianju1190"]="戏曲面具(江湖浪客)",
    ["mianju1191"]="戏曲面具(初彤)",
    ["mianju1192"]="戏曲面具(孙玲珑)",
    ["mianju1193"]="戏曲面具(多情浪客)",
    ["mianju1194"]="戏曲面具(天机老人)",
    ["mianju1195"]="戏曲面具(皇帝)",
    ["mianju1196"]="戏曲面具(无名剑客)",
    ["mianju1197"]="戏曲面具(五柳先生)",
    ["mianju1198"]="戏曲面具(花仙子)",
    ["mianju1199"]="戏曲面具(苗石)",
    ["mianju1200"]="戏曲面具(张月)",
    ["mianju1201"]="戏曲面具(秦流)",
    ["mianju1202"]="戏曲面具(苗风)",
    ["mianju1203"]="戏曲面具(苗云)",
    ["mianju1204"]="戏曲面具(公孙易)",
    ["mianju1205"]="戏曲面具(祥云大将军)",
    ["mianju1206"]="戏曲面具(娜娜米)",
    ["mianju1207"]="戏曲面具(元宵姑娘)",
    ["mianju1208"]="戏曲面具(女夷)",
    ["mianju1209"]="戏曲面具(蓉瑾)",
    ["mianju1210"]="戏曲面具(薛慕玲)",
    ["mianju1211"]="戏曲面具(别落原)",
    ["mianju1212"]="戏曲面具(谢子怀)",
    ["mianju1213"]="戏曲面具(安云萧)",
    ["mianju1214"]="戏曲面具(三少爷)",
    ["mianju1215"]="戏曲面具(林姑娘)",
    ["mianju1216"]="戏曲面具(仇穆仲)",
    ["mianju1217"]="戏曲面具(厨娘)",
    ["mianju1218"]="戏曲面具(卜算子)",
    ["mianju1219"]="戏曲面具(蛇母)",
    ["mianju1220"]="戏曲面具(皇后)",
    ["mianju1221"]="戏曲面具(月中仙)",
    ["mianju1222"]="戏曲面具(嵩山韩一枫)",
    ["mianju1223"]="戏曲面具(袁半飞)",
    ["mianju1224"]="戏曲面具(沐言薇)",
    ["mianju1225"]="戏曲面具(瓦尔塔)",
    ["mianju1226"]="戏曲面具(沐言华)",
    ["mianju1227"]="戏曲面具(医圣)",
    ["mianju1228"]="戏曲面具(慕容夫人)",
    ["mianju1229"]="戏曲面具(连翘)",
    ["mianju1230"]="戏曲面具(辰龙)",
    ["mianju1231"]="戏曲面具(飞少侠)",
    ["mianju1232"]="戏曲面具(倩女)",
    ["mianju1233"]="戏曲面具(蜉)",
    ["mianju1234"]="戏曲面具(少年侠客)",
    ["mianju1235"]="戏曲面具(蓝姑娘)",
    ["mianju1236"]="戏曲面具(白家娘子)",
    ["mianju1237"]="戏曲面具(白猿)",
    ["mianju1238"]="戏曲面具(谢大侠)",
    ["mianju1239"]="戏曲面具(侠影)",
    ["mianju1240"]="戏曲面具(青莲居士)",
    ["mianju1241"]="戏曲面具(画皮)",
    ["mianju1242"]="戏曲面具(判官)",
    ["mianju1243"]="戏曲面具(月兔)",
    ["mianju1244"]="戏曲面具(龙渊)",
    ["mianju1245"]="戏曲面具(医祖)",
    ["mianju1246"]="戏曲面具(剑温书)",
    ["mianju1247"]="天工千机臂的信物",
    ["mianju1248"]="戏曲面具(允慕雁)",
    ["mianju1249"]="戏曲面具(花鸽子)",
    ["mianju1250"]="戏曲面具(上官瑶)",
    ["mianju1251"]="戏曲面具(陆玲珑)",
    ["mianju1252"]="戏曲面具(欧阳先生)",
    ["mianju1253"]="戏曲面具(七公子)",
    ["mianju1254"]="戏曲面具(莫灵儿)",
    ["mianju1255"]="戏曲面具(牡丹仙)",
    ["mianju1256"]="天工玄机步的信物",
    ["mianju1257"]="戏曲面具(燕大侠)",
    ["mianju1258"]="戏曲面具(莫念清)",
    ["mianju1259"]="戏曲面具(伍将军)",
    ["mianju1260"]="戏曲面具(明长歌)",
    ["mianju1261"]="L戏曲面具(苍珏)",
    ["mianju1262"]="戏曲面具(相羊道人)",
    ["mianju1263"]="戏曲面具(唐元媛)",
    ["mianju1264"]="戏曲面具(鹊灵)",
    ["mianju1265"]="戏曲面具(飞将)",
    ["mianju1266"]="戏曲面具(鸢缘)",
    ["mianju1267"]="天工衡枢铠的信物",
    ["mianju1268"]="戏曲面具(张少侠)",
    ["mianju1269"]="戏曲面具(飞贼)",
    ["mianju1270"]="戏曲面具(李诗仙)",
    ["mianju1271"]="戏曲面具(真参)",
    ["mianju1272"]="戏曲面具(文澜)",
    ["mianju1273"]="戏曲面具(阿蛮)",
    ["mianju1274"]="L戏曲面具(白朔)",
    ["mianju1275"]="戏曲面具(纪化仙)",
    ["mianju1276"]="戏曲面具(锦鲤)",
    ["mianju1277"]="戏曲面具(洛云)",
    ["mianju1278"]="竹澜多情的信物",
    ["mianju1279"]="戏曲面具(苏伯然)",
    ["mianju1280"]="戏曲面具(问天机)",
    ["mianju1281"]="戏曲面具(灵猴)",
    ["mianju1282"]="戏曲面具(孟婆)",
    ["mianju1283"]="戏曲面具(摘星平遥)",
    ["mianju1284"]="戏曲面具(谢小雅)",
    ["mianjubox001"]="限时特惠(郭夫人)",
    ["mianjufudai"]="面具福袋",
    ["mianjufudai2"]="面具小福袋",
    ["mianjufudai3"]="面具福袋",
    ["mianjufudai4"]="面具福袋",
    ["mianjufudai5"]="面具福袋",
    ["mianxianlinkage"]="朝源始录",
    ["mianzijuecanye"]="绵字诀残页",
    ["miaosuanzhishumiji"]="庙算之术秘籍",
    ["miecichaoshicanye"]="灭此朝食残页",
    ["miejiancanye"]="灭尘剑残页",
    ["miejueshouzha1"]="玄灵手札",
    ["mingbibook1"]="九幽炼化书",
    ["mingbibook2"]="九幽毒龙经",
    ["mingbiflower1"]="彼岸花匣",
    ["mingjiao1"]="明教低级残页",
    ["mingjiao2"]="明教中级残页",
    ["mingjiao3"]="明教高级残页",
    ["mingjiao4"]="明教顶级残页",
    ["mingjiao5"]="明教高级残页",
    ["mingjiao6"]="明教顶级残页",
    ["mingjiaowupin1"]="五行旗",
    ["mingjiaowupin2"]="圣火令",
    ["mingjiaoxinwu"]="光明",
    ["mingjingdan1"]="明境丹",
    ["mingshi51gift1"]="江湖风华礼",
    ["mingshi51gift2"]="名士风华礼",
    ["mingshichunhuali1"]="名士春华礼",
    ["mingshikuanianli1"]="名士跨年礼",
    ["mingwangchushicanye"]="明王出世残页",
    ["mingyubox1"]="天机宝箱",
    ["mingyugongbox1"]="天机宝匣",
    ["mingyuji1"]="天机集",
    ["mingyumiji"]="天机秘籍",
    ["mizong1"]="雪山寺低级残页",
    ["mizong2"]="雪山寺中级残页",
    ["mizong3"]="雪山寺高级残页",
    ["mizong4"]="雪山寺顶级残页",
    ["mizong6"]="雪山寺中级残页",
    ["mizong7"]="雪山寺高级残页",
    ["mizong8"]="雪山寺顶级残页",
    ["mizongbumiji"]="迷踪步秘籍",
    ["mizongxinwu"]="雪魔",
    ["mjhty"]="寒潭鱼",
    ["mjhyt"]="火药桶",
    ["mjtmys"]="铁门钥匙",
    ["mkpqwp1"]="信纸",
    ["modongfudai1"]="末冬福袋",
    ["mojiajiguanshumiji"]="墨家机关术秘籍",
    ["momogift1"]="江湖闯荡礼",
    ["momogift2"]="江湖历练礼",
    ["momogift3"]="江湖叱咤礼",
    ["momolibao1"]="江湖独家礼包(一)",
    ["momolibao2"]="江湖独家礼包(二)",
    ["momolibao3"]="江湖独家礼包(三)",
    ["momolibao4"]="江湖独家礼包(四)",
    ["mooneclipsecanye"]="握云吞月残页",
    ["moqishacanye"]="魔气杀残页",
    ["mortalAnnals1"]="浮世录残篇之一",
    ["mortalAnnals2"]="浮世录残篇之二",
    ["mortalAnnals3"]="浮世录残篇之三",
    ["mortalAnnals4"]="浮世录残篇之四",
    ["mortalAnnals5"]="浮世录残篇之五",
    ["mortalAnnalsbox1"]="浮世录",
    ["moshangyoucanye"]="漠上游残页",
    ["mountComingStormcanye"]="山雨欲来残页",
    ["moxiaojicanye"]="魔笑击残页",
    ["moyeyingyangcanye"]="牧野鹰扬残页",
    ["mrczflxylb"]="幸运礼包",
    ["multiVeilBladecanye"]="叠影藏锋残页",
    ["multipleNecrosiscanye"]="三尸毒残页",
    ["muqiufudai1"]="暮秋福袋",
    ["murong1"]="燕氏皇族低级残页",
    ["murong2"]="燕氏皇族中级残页",
    ["murong3"]="燕氏皇族高级残页",
    ["murong4"]="燕氏皇族顶级残页",
    ["murong5"]="燕氏皇族中级残页",
    ["murong6"]="燕氏皇族高级残页",
    ["murongwupin1"]="燕国玉玺",
    ["murongwupin2"]="追魂剑",
    ["murongxinwu"]="钦珏",
    ["muyunfeicanye"]="暮雨飞残页",
    ["mysticLoseCalmcanye"]="六阴借运残页",
    ["ncjiaju001"]="螺钿紫檀琵琶",
    ["ncjiaju002"]="花想容",
    ["neilidan"]="菩提子",
    ["neilixiqucanye"]="内力吸取残页",
    ["newchapter001"]="留卿",
    ["newchapter002"]="晗光长白",
    ["newchapter003"]="三断青",
    ["newchapter004"]="渡世",
    ["newchapter005"]="蟠龙双环佩",
    ["newchapter006"]="尾生",
    ["newchapter007"]="河清冠",
    ["newchapter008"]="千恒",
    ["newchapter009"]="识途",
    ["newchapter010"]="雪明刀",
    ["newchapter011"]="水碧",
    ["newchapter012"]="长绥佩",
    ["newchapter013"]="鱼肠饮鸩",
    ["newchapter014"]="淡如水",
    ["newchapter015"]="七古嶙峋斧",
    ["newchapter016"]="有悔",
    ["newchapter017"]="渡边",
    ["newchapter018"]="金鳞玄重衣",
    ["newchapter019"]="虹栖剑",
    ["newchapter020"]="千叶檀",
    ["newchapter021"]="渴血狂刀",
    ["newchapter022"]="意难平",
    ["newchapter023"]="满盈",
    ["newchapter024"]="醉四方",
    ["newchapter025"]="透骨生香",
    ["newchapter026"]="楚狂",
    ["newchapter027"]="风雪欺",
    ["newchapter028"]="几渡",
    ["newchapter029"]="后土",
    ["newchapter030"]="譬如朝露",
    ["newchapter031"]="两江清",
    ["newchapterbox1"]="招式秘籍",
    ["newchapterbox2"]="武功秘典",
    ["newdritem01"]="避毒珠",
    ["newfudai1"]="开年小福袋",
    ["newfudai10"]="江湖寄情福袋",
    ["newfudai100"]="江湖霜华福袋",
    ["newfudai101"]="江湖建亥福袋",
    ["newfudai102"]="十一月每日福袋",
    ["newfudai103"]="江湖仲冬福袋",
    ["newfudai104"]="江湖黄钟福袋",
    ["newfudai105"]="十二月每日福袋",
    ["newfudai106"]="江湖初月福袋",
    ["newfudai107"]="江湖新月福袋",
    ["newfudai108"]="一月每日福袋",
    ["newfudai109"]="江湖吉祥福袋",
    ["newfudai11"]="江湖金秋福袋",
    ["newfudai110"]="江湖如意福袋",
    ["newfudai111"]="二月每日福袋",
    ["newfudai112"]="江湖桃月福袋",
    ["newfudai113"]="江湖鹂月福袋",
    ["newfudai114"]="三月每日福袋",
    ["newfudai115"]="江湖行清福袋",
    ["newfudai116"]="江湖踏青福袋",
    ["newfudai117"]="四月每日福袋",
    ["newfudai118"]="江湖仲夏福袋",
    ["newfudai119"]="江湖蒲月福袋",
    ["newfudai12"]="江湖仗义福袋",
    ["newfudai120"]="五月每日福袋",
    ["newfudai121"]="江湖暮夏福袋",
    ["newfudai122"]="江湖荔月福袋",
    ["newfudai123"]="六月每日福袋",
    ["newfudai124"]="江湖林钟福袋",
    ["newfudai125"]="江湖徂署福袋",
    ["newfudai126"]="七月每日福袋",
    ["newfudai127"]="江湖巧月福袋",
    ["newfudai128"]="江湖兰月福袋",
    ["newfudai129"]="八月每日福袋",
    ["newfudai13"]="江湖季冬福袋",
    ["newfudai130"]="江湖桂月福袋",
    ["newfudai131"]="江湖仲秋福袋",
    ["newfudai132"]="九月每日福袋",
    ["newfudai133"]="江湖秋白福袋",
    ["newfudai134"]="江湖季商福袋",
    ["newfudai135"]="十月每日福袋",
    ["newfudai136"]="江湖霜华福袋",
    ["newfudai137"]="江湖建亥福袋",
    ["newfudai138"]="十一月每日福袋",
    ["newfudai139"]="江湖仲冬福袋",
    ["newfudai14"]="江湖暖心福袋",
    ["newfudai140"]="江湖黄钟福袋",
    ["newfudai141"]="十二月每日福袋",
    ["newfudai142"]="江湖初月福袋",
    ["newfudai143"]="江湖新月福袋",
    ["newfudai144"]="一月每日福袋",
    ["newfudai145"]="江湖吉祥福袋",
    ["newfudai146"]="江湖如意福袋",
    ["newfudai147"]="二月每日福袋",
    ["newfudai148"]="江湖桃月福袋",
    ["newfudai149"]="江湖鹂月福袋",
    ["newfudai15"]="江湖新年福袋",
    ["newfudai150"]="三月每日福袋",
    ["newfudai151"]="江湖行清福袋",
    ["newfudai152"]="江湖踏青福袋",
    ["newfudai153"]="四月每日福袋",
    ["newfudai154"]="江湖仲夏福袋",
    ["newfudai155"]="江湖蒲月福袋",
    ["newfudai156"]="五月每日福袋",
    ["newfudai157"]="江湖暮夏福袋",
    ["newfudai158"]="江湖荔月福袋",
    ["newfudai159"]="六月每日福袋",
    ["newfudai16"]="江湖贺年福袋",
    ["newfudai160"]="江湖林钟福袋",
    ["newfudai161"]="江湖徂署福袋",
    ["newfudai162"]="七月每日福袋",
    ["newfudai163"]="江湖巧月福袋",
    ["newfudai164"]="江湖兰月福袋",
    ["newfudai165"]="八月每日福袋",
    ["newfudai166"]="江湖桂月福袋",
    ["newfudai167"]="江湖仲秋福袋",
    ["newfudai168"]="九月每日福袋",
    ["newfudai169"]="江湖秋白福袋",
    ["newfudai17"]="江湖新春福袋",
    ["newfudai170"]="江湖季商福袋",
    ["newfudai171"]="十月每日福袋",
    ["newfudai172"]="江湖霜华福袋",
    ["newfudai173"]="江湖建亥福袋",
    ["newfudai174"]="十一月每日福袋",
    ["newfudai175"]="江湖仲冬福袋",
    ["newfudai176"]="江湖黄钟福袋",
    ["newfudai177"]="十二月每日福袋",
    ["newfudai178"]="江湖初月福袋",
    ["newfudai179"]="江湖新月福袋",
    ["newfudai18"]="江湖新岁福袋",
    ["newfudai180"]="一月每日福袋",
    ["newfudai181"]="江湖吉祥福袋",
    ["newfudai182"]="江湖如意福袋",
    ["newfudai183"]="二月每日福袋",
    ["newfudai184"]="江湖桃月福袋",
    ["newfudai185"]="江湖鹂月福袋",
    ["newfudai186"]="三月每日福袋",
    ["newfudai187"]="江湖行清福袋",
    ["newfudai188"]="江湖踏青福袋",
    ["newfudai189"]="四月每日福袋",
    ["newfudai19"]="江湖齐心福袋",
    ["newfudai190"]="江湖仲夏福袋",
    ["newfudai191"]="江湖蒲月福袋",
    ["newfudai192"]="五月每日福袋",
    ["newfudai193"]="江湖暮夏福袋",
    ["newfudai194"]="江湖荔月福袋",
    ["newfudai195"]="六月每日福袋",
    ["newfudai196"]="江湖林钟福袋",
    ["newfudai197"]="江湖徂署福袋",
    ["newfudai198"]="七月每日福袋",
    ["newfudai199"]="江湖巧月福袋",
    ["newfudai2"]="开年大福袋",
    ["newfudai20"]="江湖同心福袋",
    ["newfudai200"]="江湖兰月福袋",
    ["newfudai201"]="八月每日福袋",
    ["newfudai202"]="江湖桂月福袋",
    ["newfudai203"]="江湖仲秋福袋",
    ["newfudai204"]="九月每日福袋",
    ["newfudai205"]="江湖秋白福袋",
    ["newfudai206"]="江湖季商福袋",
    ["newfudai207"]="十月每日福袋",
    ["newfudai208"]="江湖霜华福袋",
    ["newfudai209"]="江湖建亥福袋",
    ["newfudai21"]="江湖春色福袋",
    ["newfudai210"]="十一月每日福袋",
    ["newfudai211"]="江湖仲冬福袋",
    ["newfudai212"]="江湖黄钟福袋",
    ["newfudai213"]="十二月每日福袋",
    ["newfudai214"]="江湖初月福袋",
    ["newfudai215"]="江湖新月福袋",
    ["newfudai216"]="一月每日福袋",
    ["newfudai217"]="江湖吉祥福袋",
    ["newfudai218"]="江湖如意福袋",
    ["newfudai219"]="二月每日福袋",
    ["newfudai22"]="江湖春意福袋",
    ["newfudai220"]="江湖桃月福袋",
    ["newfudai221"]="江湖鹂月福袋",
    ["newfudai222"]="三月每日福袋",
    ["newfudai223"]="江湖行清福袋",
    ["newfudai224"]="江湖踏青福袋",
    ["newfudai225"]="四月每日福袋",
    ["newfudai226"]="江湖仲夏福袋",
    ["newfudai227"]="江湖蒲月福袋",
    ["newfudai228"]="五月每日福袋",
    ["newfudai229"]="江湖暮夏福袋",
    ["newfudai23"]="江湖春雨福袋",
    ["newfudai230"]="江湖荔月福袋",
    ["newfudai231"]="六月每日福袋",
    ["newfudai232"]="江湖林钟福袋",
    ["newfudai233"]="江湖徂署福袋",
    ["newfudai234"]="七月每日福袋",
    ["newfudai235"]="江湖巧月福袋",
    ["newfudai236"]="江湖兰月福袋",
    ["newfudai237"]="八月每日福袋",
    ["newfudai238"]="江湖桂月福袋",
    ["newfudai239"]="江湖仲秋福袋",
    ["newfudai24"]="江湖踏青福袋",
    ["newfudai240"]="九月每日福袋",
    ["newfudai241"]="江湖秋白福袋",
    ["newfudai242"]="江湖季商福袋",
    ["newfudai243"]="十月每日福袋",
    ["newfudai244"]="江湖霜华福袋",
    ["newfudai245"]="江湖建亥福袋",
    ["newfudai246"]="十一月每日福袋",
    ["newfudai25"]="江湖正义福袋",
    ["newfudai26"]="江湖狂欢福袋",
    ["newfudai27"]="江湖暑月福袋",
    ["newfudai28"]="江湖季夏福袋",
    ["newfudai29"]="江湖龙舟福袋",
    ["newfudai3"]="江湖争先福袋",
    ["newfudai30"]="江湖端午福袋",
    ["newfudai31"]="江湖庆典福袋",
    ["newfudai32"]="江湖周年福袋",
    ["newfudai33"]="江湖金风福袋",
    ["newfudai34"]="江湖秋月福袋",
    ["newfudai35"]="江湖秋白福袋",
    ["newfudai36"]="江湖玄月福袋",
    ["newfudai37"]="江湖中秋福袋",
    ["newfudai38"]="江湖国庆福袋",
    ["newfudai39"]="江湖畅月福袋",
    ["newfudai4"]="三月赏春福袋",
    ["newfudai40"]="江湖幸月福袋",
    ["newfudai41"]="江湖腊月福袋",
    ["newfudai42"]="江湖严月福袋",
    ["newfudai43"]="江湖新岁福袋",
    ["newfudai44"]="江湖末冬福袋",
    ["newfudai45"]="江湖正月福袋",
    ["newfudai46"]="江湖辞旧福袋",
    ["newfudai47"]="江湖仲夏福袋",
    ["newfudai48"]="江湖榴月福袋",
    ["newfudai49"]="江湖季夏福袋",
    ["newfudai5"]="江湖任侠福袋",
    ["newfudai50"]="江湖杪夏福袋",
    ["newfudai51"]="每日福袋",
    ["newfudai52"]="江湖瓜月福袋",
    ["newfudai53"]="江湖巧月福袋",
    ["newfudai54"]="七月每日福袋",
    ["newfudai55"]="江湖仲商福袋",
    ["newfudai56"]="江湖南吕福袋",
    ["newfudai57"]="八月每日福袋",
    ["newfudai58"]="江湖商序福袋",
    ["newfudai59"]="江湖暮商福袋",
    ["newfudai6"]="江湖行侠福袋",
    ["newfudai60"]="九月每日福袋",
    ["newfudai61"]="江湖寒露福袋",
    ["newfudai62"]="江湖子春福袋",
    ["newfudai63"]="十月每日福袋",
    ["newfudai64"]="江湖葭月福袋",
    ["newfudai65"]="江湖辜月福袋",
    ["newfudai66"]="十一月每日福袋",
    ["newfudai67"]="江湖腊月福袋",
    ["newfudai68"]="江湖极月福袋",
    ["newfudai69"]="十二月每日福袋",
    ["newfudai7"]="江湖快意福袋",
    ["newfudai70"]="江湖初月福袋",
    ["newfudai71"]="江湖新月福袋",
    ["newfudai72"]="一月每日福袋",
    ["newfudai73"]="江湖吉祥福袋",
    ["newfudai74"]="江湖如意福袋",
    ["newfudai75"]="二月每日福袋",
    ["newfudai76"]="江湖桃月福袋",
    ["newfudai77"]="江湖鹂月福袋",
    ["newfudai78"]="三月每日福袋",
    ["newfudai79"]="江湖行清福袋",
    ["newfudai8"]="三周年福袋",
    ["newfudai80"]="江湖踏青福袋",
    ["newfudai81"]="四月每日福袋",
    ["newfudai82"]="江湖仲夏福袋",
    ["newfudai83"]="江湖蒲月福袋",
    ["newfudai84"]="五月每日福袋",
    ["newfudai85"]="江湖暮夏福袋",
    ["newfudai86"]="江湖荔月福袋",
    ["newfudai87"]="六月每日福袋",
    ["newfudai88"]="江湖林钟福袋",
    ["newfudai89"]="江湖徂署福袋",
    ["newfudai9"]="江湖消暑福袋",
    ["newfudai90"]="七月每日福袋",
    ["newfudai91"]="江湖巧月福袋",
    ["newfudai92"]="江湖兰月福袋",
    ["newfudai93"]="八月每日福袋",
    ["newfudai94"]="江湖桂月福袋",
    ["newfudai95"]="江湖仲秋福袋",
    ["newfudai96"]="九月每日福袋",
    ["newfudai97"]="江湖秋白福袋",
    ["newfudai98"]="江湖季商福袋",
    ["newfudai99"]="十月每日福袋",
    ["niekongbucanye"]="蹑空步残页",
    ["niekongbumiji"]="蹑空步秘籍",
    ["nixingzhidaocanye"]="逆行之道残页",
    ["niyangong"]="逆焰功",
    ["niyangong1"]="逆焰功残篇之一",
    ["niyangong2"]="逆焰功残篇之二",
    ["niyangong3"]="逆焰功残篇之三",
    ["niyangong4"]="逆焰功残篇之四",
    ["niyangong5"]="逆焰功残篇之五",
    ["niyangonglihe01"]="逆焰功礼盒",
    ["njcckys"]="仓库钥匙",
    ["njcllys"]="牢笼钥匙",
    ["nuomiliao"]="糯米料",
    ["oppolibao1"]="江湖豪侠礼",
    ["orb"]="灵光珠",
    ["ouyezibcbox1"]="欧冶子手录(八)补偿礼盒",
    ["ouyezibox01"]="欧冶子百宝箱",
    ["ouyezibox02"]="欧冶子手录",
    ["panyangyaoyuecanye"]="攀阳邀月残页",
    ["pearlsCastSwinecanye"]="对牛弹琴残页",
    ["pearlsCastSwineunlock"]="对牛弹琴解锁匣",
    ["peripateticismgun1"]="逍遥棍法残篇之一",
    ["peripateticismgun2"]="逍遥棍法残篇之二",
    ["peripateticismgun3"]="逍遥棍法残篇之三",
    ["peripateticismgun4"]="逍遥棍法残篇之四",
    ["peripateticismgun5"]="逍遥棍法残篇之五",
    ["peripateticismgunbox"]="逍遥棍法",
    ["pianruojinghongcanye"]="翩若惊鸿残页",
    ["piaowuzongcanye"]="飘无踪残页",
    ["pikangdaoxucanye"]="批亢捣虚残页",
    ["piliwuxingcanye"]="霹雳无形残页",
    ["pimingcanye"]="批命残页",
    ["pingfeng001"]="木雕屏风",
    ["pingfeng002"]="竹制屏风",
    ["pingfeng003"]="石制屏风",
    ["pingfeng004"]="藤条屏风",
    ["pingfeng005"]="画扇屏风",
    ["pingfeng006"]="绸制屏风",
    ["pingfeng007"]="云蝠纹屏",
    ["pingfeng008"]="莲叶龙纹屏",
    ["pingfeng009"]="云龙嵌玉屏",
    ["pingfeng010"]="白石云屏",
    ["pingfeng011"]="金漆嵌牙屏",
    ["pingfeng012"]="红木雕漆屏",
    ["pingfeng013"]="紫檀六扇屏",
    ["pingfeng014"]="黄梨四扇屏",
    ["pobibaoxiang"]="破壁残页宝箱",
    ["pobicanye"]="破壁残页",
    ["pobinglvshuangcanye"]="破冰履霜残页",
    ["pocaicanye"]="破财残页",
    ["pocaixiaozaicanye"]="破财消灾残页",
    ["poerhoulicanye"]="破而后立残页",
    ["poison001"]="忘三生",
    ["poison002"]="曼陀罗",
    ["poison003"]="虞美人",
    ["poison004"]="将离散",
    ["poison005"]="鸡鸣露",
    ["poison006"]="销魂绵绵散",
    ["poison007"]="倩女愁",
    ["poison008"]="赤蝎尾粉",
    ["poison009"]="七星海棠",
    ["poison010"]="赤练",
    ["poison011"]="千僵百麻散",
    ["poison012"]="缠丝七虫膏",
    ["poison013"]="药发傀儡",
    ["poison014"]="百步僵",
    ["poison015"]="吠日散",
    ["poison016"]="红莲烧",
    ["poison017"]="暴雨梨花",
    ["poison018"]="满星鸩",
    ["poison019"]="化功散",
    ["poison020"]="神木香",
    ["poison021"]="悲酥纷雨",
    ["poison022"]="三息摧心散",
    ["poison023"]="五毒五殇散",
    ["poison024"]="蛇缠藤",
    ["poison025"]="天水穿肠",
    ["poison026"]="金蚕蛊毒",
    ["poison027"]="融骨化心膏",
    ["poison028"]="映虹雪蛛毒",
    ["poison029"]="九转软骨散",
    ["poison030"]="烈女恨",
    ["poison031"]="阳关曲",
    ["poison032"]="万蛇噬心散",
    ["poison033"]="无常露",
    ["poison034"]="朱笔勾魂膏",
    ["poison035"]="阎王帖",
    ["poison036"]="曼殊沙华",
    ["poison037"]="接引贴",
    ["poison038"]="一日香",
    ["poison039"]="孔雀蓝",
    ["poison040"]="少年游",
    ["poison041"]="黑木三奇露",
    ["poison042"]="百草三尸丹",
    ["poison1000"]="闷棍",
    ["poison1001"]="唐门少爷",
    ["poison1002"]="魏王散",
    ["pokongbox1"]="破空残页",
    ["pokongcanye"]="破空残页",
    ["pokongmiji"]="破空秘籍",
    ["pokongzhangcanye"]="剑寒九州残页",
    ["polangxingcanye"]="破浪行残页",
    ["poqizhencanye"]="破气针残页",
    ["poshancanye"]="破山残页",
    ["pozhaocanye"]="破招残页",
    ["primBindAsceDrag1"]="太初缚龙诀残篇之一",
    ["primBindAsceDrag2"]="太初缚龙诀残篇之二",
    ["primBindAsceDrag3"]="太初缚龙诀残篇之三",
    ["primBindAsceDrag4"]="太初缚龙诀残篇之四",
    ["primBindAsceDrag5"]="太初缚龙诀残篇之五",
    ["primBindAsceDragbox1"]="太初缚龙诀",
    ["primBindAsceDragmiji"]="太初缚龙诀秘籍",
    ["primordialReturncanye"]="置虚归元残页",
    ["prstCngldSoulcanye"]="凝魂追索残页",
    ["pudutianxiacanye"]="普渡天下残页",
    ["purifyHellAxe1"]="罗刹诛罪斧残篇之一",
    ["purifyHellAxe2"]="罗刹诛罪斧残篇之二",
    ["purifyHellAxe3"]="罗刹诛罪斧残篇之三",
    ["purifyHellAxe4"]="罗刹诛罪斧残篇之四",
    ["purifyHellAxe5"]="罗刹诛罪斧残篇之五",
    ["purifyHellAxebox1"]="罗刹诛罪斧",
    ["purifyMind1"]="焚净经残篇之一",
    ["purifyMind2"]="焚净经残篇之二",
    ["purifyMind3"]="焚净经残篇之三",
    ["purifyMind4"]="焚净经残篇之四",
    ["purifyMind5"]="焚净经残篇之五",
    ["purifyMindbox1"]="焚净经",
    ["putibenwushucanye"]="菩提本无树残页",
    ["putizi1"]="菩提子",
    ["putongbaoxiang1"]="破烂的宝箱",
    ["putuan001"]="草垫",
    ["putuan002"]="树墩",
    ["putuan003"]="布垫",
    ["putuan004"]="布团",
    ["putuan005"]="皮垫",
    ["putuan006"]="棉垫",
    ["putuan007"]="禅修垫",
    ["putuan008"]="清心垫",
    ["putuan009"]="筑元垫",
    ["putuan010"]="归元垫",
    ["putuan011"]="金纹罗汉垫",
    ["putuan012"]="碧月三清垫",
    ["pyfb1wp09"]="登楼牌",
    ["pyfb1wp10"]="令牌碎片",
    ["pyfb1wp11"]="酥油饼",
    ["pyfb1wp13"]="如意糕",
    ["pyfb1wp14"]="桂花糕",
    ["pyfb1wp16"]="衔月令牌",
    ["pyfb1wp17"]="乌木令牌",
    ["pyfb1wp18"]="星纹令牌",
    ["pyfb1wp19"]="鎏金令牌",
    ["pyfb1wp31"]="新登楼牌",
    ["qhl250note"]="千魂裂秘录",
    ["qiandao1"]="资源宝箱",
    ["qiandao11"]="天香玉露1瓶",
    ["qiandao14"]="酒",
    ["qiandao15"]="资源宝箱",
    ["qiandao18"]="天香玉露2瓶",
    ["qiandao21"]="酒",
    ["qiandao22"]="资源宝箱",
    ["qiandao25"]="天香玉露2瓶",
    ["qiandao28"]="酒",
    ["qiandao29"]="资源宝箱",
    ["qiandao32"]="天香玉露2瓶",
    ["qiandao35"]="酒",
    ["qiandao36"]="资源宝箱",
    ["qiandao39"]="天香玉露3瓶",
    ["qiandao4"]="天香玉露1瓶",
    ["qiandao42"]="酒",
    ["qiandao43"]="资源宝箱",
    ["qiandao46"]="天香玉露3瓶",
    ["qiandao49"]="酒",
    ["qiandao7"]="酒",
    ["qiandao8"]="资源宝箱",
    ["qiangbi001"]="墙壁",
    ["qiangdingqiankuncanye"]="枪定乾坤残页",
    ["qianhuanshenjuecanye"]="千幻神诀残页",
    ["qianhunlie"]="千魂裂",
    ["qianhunlie1"]="千魂裂残篇之一",
    ["qianhunlie2"]="千魂裂残篇之二",
    ["qianhunlie3"]="千魂裂残篇之三",
    ["qianhunlie4"]="千魂裂残篇之四",
    ["qianhunlie5"]="千魂裂残篇之五",
    ["qianhunliecanyebox1"]="千魂裂残篇礼盒",
    ["qianhunliejinjiebox"]="千魂裂谱录",
    ["qianhunluoyicanye"]="扭转乾坤残页",
    ["qianjinsanjincanye"]="千金散尽残页",
    ["qianjinzhuicanye"]="千斤坠残页",
    ["qianjizhanglicanye"]="牵机掌力残页",
    ["qianjunchunyangcanye"]="千钧纯阳残页",
    ["qiankungundingcanye"]="棍定乾坤残页",
    ["qiankunyizhicanye"]="乾坤一掷残页",
    ["qianlibuliuxingcanye"]="千里不留行残页",
    ["qianlongfeidun"]="潜龙飞遁",
    ["qianlongfeidun1"]="潜龙飞遁残篇之一",
    ["qianlongfeidun2"]="潜龙飞遁残篇之二",
    ["qianlongfeidun3"]="潜龙飞遁残篇之三",
    ["qianlongfeidun4"]="潜龙飞遁残篇之四",
    ["qianlongfeidun5"]="潜龙飞遁残篇之五",
    ["qiannengdan"]="潜能丹",
    ["qianshechudongcanye"]="千蛇出洞残页",
    ["qianyeposuocanye"]="千叶婆娑残页",
    ["qianzhuangbox1"]="钱庄箱子",
    ["qianzhuangyp"]="钱庄银票",
    ["qianzhuangyp1"]="钱庄银票",
    ["qianzhuwanducanye"]="九重毒蛛残页",
    ["qibafangbox1"]="起八方残页宝箱",
    ["qibafangcanye"]="起八方残页",
    ["qibafangmiji"]="起八方秘籍",
    ["qibaosexiangzhencanye"]="七宝色相阵残页",
    ["qiegouzhezhucanye"]="窃钩者诛残页",
    ["qiguanzhoushencanye"]="气贯周身残页",
    ["qihanyunxiaocanye"]="气撼云霄残页",
    ["qihuangzhishumiji"]="岐黄之术秘籍",
    ["qingdishengong1"]="青帝神功残篇之一",
    ["qingdishengong2"]="青帝神功残篇之二",
    ["qingdishengong3"]="青帝神功残篇之三",
    ["qingdishengong4"]="青帝神功残篇之四",
    ["qingdishengong5"]="青帝神功残篇之五",
    ["qinghunyincanye"]="青魂引残页",
    ["qingmingdan1"]="青冥膏",
    ["qingminghuodong1"]="黄纸",
    ["qingminghuodong2"]="金元宝",
    ["qingminghuodong3"]="纸人",
    ["qingmingitem1"]="杏花酒",
    ["qingmingjs"]="招魂铃",
    ["qingmingjs1"]="柳枝",
    ["qingmingjs2"]="金元宝",
    ["qingmingjs3"]="素酒",
    ["qingmingjs4"]="纸花",
    ["qingmingjs5"]="香烛",
    ["qingmingjs6"]="摄魂十三酿",
    ["qingmingzhuangbei1"]="哭丧棒",
    ["qingmingzhuangbei10"]="无常鞋（黑）",
    ["qingmingzhuangbei11"]="护身符",
    ["qingmingzhuangbei12"]="腰牌",
    ["qingmingzhuangbei13"]="女鬼的指甲",
    ["qingmingzhuangbei14"]="判官服",
    ["qingmingzhuangbei15"]="判官靴",
    ["qingmingzhuangbei16"]="判官帽",
    ["qingmingzhuangbei17"]="天师袍",
    ["qingmingzhuangbei18"]="天师冠",
    ["qingmingzhuangbei19"]="天师靴",
    ["qingmingzhuangbei2"]="招魂幡",
    ["qingmingzhuangbei20"]="判官令",
    ["qingmingzhuangbei3"]="血钢叉",
    ["qingmingzhuangbei4"]="锁灵链",
    ["qingmingzhuangbei5"]="无常高帽（白）",
    ["qingmingzhuangbei6"]="无常高帽（黑）",
    ["qingmingzhuangbei7"]="无常白衣",
    ["qingmingzhuangbei8"]="无常青衣",
    ["qingmingzhuangbei9"]="无常鞋（白）",
    ["qingmingzhuanyong1"]="武林秘藏",
    ["qingshenyao"]="轻身药",
    ["qingshuangjinrancanye"]="青霜尽染残页",
    ["qingshui"]="清水",
    ["qinjianshuangjuecanye"]="琴剑双绝残页",
    ["qinlonggong"]="御龙功",
    ["qinlonggong1"]="御龙功残篇之一",
    ["qinlonggong2"]="御龙功残篇之二",
    ["qinlonggong3"]="御龙功残篇之三",
    ["qinlonggong4"]="御龙功残篇之四",
    ["qinlonggong5"]="御龙功残篇之五",
    ["qinlueruhuocanye"]="侵掠如火残页",
    ["qiqinshengtiancanye"]="七禽升天残页",
    ["qiriqingyuan1"]="良人礼盒",
    ["qiriqingyuan2"]="苟氏礼盒",
    ["qiriqingyuan3"]="陈酿女儿红",
    ["qiriqingyuan4"]="陈酿花雕酒",
    ["qiriqingyuan5"]="媒婆的谢礼",
    ["qiriqingyuan6"]="苟慎诞的谢礼",
    ["qiruoyousicanye"]="气若游丝残页",
    ["qishadaofa1"]="七杀刀法",
    ["qisheyuncanye"]="气慑云残页",
    ["qixianwuxingyincanye"]="七弦无形音残页",
    ["qixibuchangdaoju1"]="七夕美酒",
    ["qixiitem1"]="荷包",
    ["qixiitem2"]="情书",
    ["qixijiangli1"]="华山拳经",
    ["qixijiangli2"]="连城宝藏",
    ["qixilihe0"]="七夕补偿礼盒",
    ["qixilihe1"]="七夕补偿礼盒",
    ["qixilihe2"]="七夕补偿礼盒",
    ["qixilihe3"]="七夕补偿礼盒",
    ["qixilihe4"]="七夕补偿礼盒",
    ["qixilihe5"]="七夕补偿礼盒",
    ["qixinglianxincanye"]="七星连心残页",
    ["qixingmizongbu1"]="七星迷踪步残篇之一",
    ["qixingmizongbu2"]="七星迷踪步残篇之二",
    ["qixingmizongbu3"]="七星迷踪步残篇之三",
    ["qixingmizongbu4"]="七星迷踪步残篇之四",
    ["qixingmizongbu5"]="七星迷踪步残篇之五",
    ["qixingmizongbubox1"]="七星迷踪步",
    ["qixiqifu1"]="纸带(财)",
    ["qixiqifu10"]="纸带(师)",
    ["qixiqifu11"]="纸带(誉)",
    ["qixiqifu12"]="纸带(脉)",
    ["qixiqifu13"]="布带(财)",
    ["qixiqifu14"]="布带(武)",
    ["qixiqifu15"]="布带(貌)",
    ["qixiqifu16"]="布带(精)",
    ["qixiqifu17"]="布带(招)",
    ["qixiqifu18"]="布带(酒)",
    ["qixiqifu19"]="布带(器)",
    ["qixiqifu2"]="纸带(武)",
    ["qixiqifu20"]="布带(食)",
    ["qixiqifu21"]="布带(学)",
    ["qixiqifu22"]="布带(师)",
    ["qixiqifu23"]="布带(誉)",
    ["qixiqifu24"]="布带(脉)",
    ["qixiqifu25"]="丝带(财)",
    ["qixiqifu26"]="丝带(武)",
    ["qixiqifu27"]="丝带(貌)",
    ["qixiqifu28"]="丝带(精)",
    ["qixiqifu29"]="丝带(招)",
    ["qixiqifu3"]="纸带(貌)",
    ["qixiqifu30"]="丝带(酒)",
    ["qixiqifu31"]="丝带(器)",
    ["qixiqifu32"]="丝带(食)",
    ["qixiqifu33"]="丝带(学)",
    ["qixiqifu34"]="丝带(师)",
    ["qixiqifu35"]="丝带(誉)",
    ["qixiqifu36"]="丝带(脉)",
    ["qixiqifu4"]="纸带(精)",
    ["qixiqifu5"]="纸带(招)",
    ["qixiqifu6"]="纸带(酒)",
    ["qixiqifu7"]="纸带(器)",
    ["qixiqifu8"]="纸带(食)",
    ["qixiqifu9"]="纸带(学)",
    ["qixiqiyuan1"]="纸带",
    ["qixiqiyuan2"]="布带",
    ["qixiqiyuan3"]="丝带",
    ["qixishiwu1"]="乞巧果子",
    ["qixishiwu2"]="七夕饺子",
    ["qixishiwu3"]="七夕云面",
    ["qiyuefudai1"]="七月福袋",
    ["qmitem1"]="柳枝",
    ["qmjiaju01"]="藏春柜",
    ["qmjiaju02"]="寒食桌",
    ["qmjiaju03"]="细雨屏",
    ["qmjiaju04"]="青玉案",
    ["qmjiaju05"]="凌霄炉",
    ["qmjiaju06"]="地藏谛听图",
    ["quanjiaoshuangjuequancanye"]="拳腿双绝(拳)残页",
    ["quanjiaoshuangjuetuicanye"]="拳腿双绝(腿)残页",
    ["quanxinwugong1"]="全新武功宝箱",
    ["quanzhen1"]="全真教低级残页",
    ["quanzhen2"]="全真教中级残页",
    ["quanzhen3"]="全真教高级残页",
    ["quanzhen4"]="全真教顶级残页",
    ["quanzhen5"]="全真教中级残页",
    ["quanzhen6"]="全真教高级残页",
    ["quanzhenwupin1"]="无名经书",
    ["quanzhenwupin2"]="武学抄本",
    ["quanzhenxinwu"]="三清",
    ["queqiaoxian1"]="鹊桥仙",
    ["queqiaoxian2"]="灵元心法残篇之一",
    ["queqiaoxian3"]="灵元心法残篇之二",
    ["queqiaoxian4"]="灵元心法残篇之三",
    ["queqiaoxian5"]="灵元心法残篇之四",
    ["qugaoheguacanye"]="曲高和寡残页",
    ["qunmoluanwucanye"]="群魔乱舞残页",
    ["qunxiebiyicanye"]="群邪辟易残页",
    ["qunxingcuicancanye"]="群星璀璨残页",
    ["qxchenghaobuchang"]="月老再世",
    ["qxchenghaobuchang2"]="成人之美",
    ["qxchenghaobuchang3"]="棒打鸳鸯",
    ["qxchenghaobuchang4"]="丧尽天良",
    ["rebirthFireLicanye"]="离火焕生残页",
    ["rendingshengtiancanye"]="人定胜天残页",
    ["renmaheyicanye"]="人马合一残页",
    ["renyannianxingwu"]="卷云纹玉虎",
    ["renyuanyibiecanye"]="人猿揖别残页",
    ["resurgentSelfcanye"]="渡己复生残页",
    ["reward1"]="拜访奖励",
    ["reward10"]="拜访奖励",
    ["reward1001"]="拜访奖励",
    ["reward1002"]="拜访奖励",
    ["reward1003"]="拜访奖励",
    ["reward1004"]="拜访奖励",
    ["reward1005"]="拜访奖励",
    ["reward1006"]="拜访奖励",
    ["reward1007"]="拜访奖励",
    ["reward1008"]="拜访奖励",
    ["reward1009"]="拜访奖励",
    ["reward1010"]="拜访奖励",
    ["reward1011"]="拜访奖励",
    ["reward1012"]="拜访奖励",
    ["reward1013"]="拜访奖励",
    ["reward1014"]="拜访奖励",
    ["reward1015"]="拜访奖励",
    ["reward1016"]="拜访奖励",
    ["reward1017"]="拜访奖励",
    ["reward1018"]="拜访奖励",
    ["reward1019"]="拜访奖励",
    ["reward1020"]="拜访奖励",
    ["reward1021"]="拜访奖励",
    ["reward1022"]="拜访奖励",
    ["reward1023"]="拜访奖励",
    ["reward1024"]="拜访奖励",
    ["reward11"]="拜访奖励",
    ["reward12"]="拜访奖励",
    ["reward13"]="拜访奖励",
    ["reward14"]="拜访奖励",
    ["reward15"]="拜访奖励",
    ["reward16"]="拜访奖励",
    ["reward17"]="拜访奖励",
    ["reward18"]="拜访奖励",
    ["reward19"]="拜访奖励",
    ["reward2"]="拜访奖励",
    ["reward20"]="拜访奖励",
    ["reward2001"]="拜访奖励",
    ["reward2002"]="拜访奖励",
    ["reward2003"]="拜访奖励",
    ["reward2004"]="拜访奖励",
    ["reward21"]="拜访奖励",
    ["reward22"]="拜访奖励",
    ["reward23"]="拜访奖励",
    ["reward24"]="拜访奖励",
    ["reward25"]="拜访奖励",
    ["reward252"]="拜访奖励",
    ["reward253"]="拜访奖励",
    ["reward254"]="拜访奖励",
    ["reward26"]="拜访奖励",
    ["reward27"]="拜访奖励",
    ["reward28"]="拜访奖励",
    ["reward29"]="拜访奖励",
    ["reward3"]="拜访奖励",
    ["reward30"]="拜访奖励",
    ["reward31"]="拜访奖励",
    ["reward32"]="拜访奖励",
    ["reward33"]="拜访奖励",
    ["reward34"]="拜访奖励",
    ["reward35"]="拜访奖励",
    ["reward36"]="拜访奖励",
    ["reward37"]="拜访奖励",
    ["reward38"]="拜访奖励",
    ["reward39"]="拜访奖励",
    ["reward4"]="拜访奖励",
    ["reward40"]="拜访奖励",
    ["reward41"]="拜访奖励",
    ["reward42"]="拜访奖励",
    ["reward43"]="拜访奖励",
    ["reward44"]="拜访奖励",
    ["reward45"]="拜访奖励",
    ["reward46"]="拜访奖励",
    ["reward47"]="拜访奖励",
    ["reward48"]="拜访奖励",
    ["reward49"]="拜访奖励",
    ["reward5"]="拜访奖励",
    ["reward50"]="拜访奖励",
    ["reward51"]="拜访奖励",
    ["reward52"]="拜访奖励",
    ["reward53"]="拜访奖励",
    ["reward54"]="拜访奖励",
    ["reward55"]="拜访奖励",
    ["reward56"]="拜访奖励",
    ["reward57"]="拜访奖励",
    ["reward58"]="拜访奖励",
    ["reward59"]="拜访奖励",
    ["reward6"]="拜访奖励",
    ["reward60"]="拜访奖励",
    ["reward61"]="拜访奖励",
    ["reward62"]="拜访奖励",
    ["reward63"]="拜访奖励",
    ["reward64"]="拜访奖励",
    ["reward65"]="拜访奖励",
    ["reward66"]="拜访奖励",
    ["reward67"]="拜访奖励",
    ["reward68"]="拜访奖励",
    ["reward69"]="拜访奖励",
    ["reward7"]="拜访奖励",
    ["reward70"]="拜访奖励",
    ["reward71"]="拜访奖励",
    ["reward72"]="拜访奖励",
    ["reward73"]="拜访奖励",
    ["reward74"]="拜访奖励",
    ["reward75"]="拜访奖励",
    ["reward76"]="拜访奖励",
    ["reward77"]="拜访奖励",
    ["reward78"]="拜访奖励",
    ["reward79"]="拜访奖励",
    ["reward8"]="拜访奖励",
    ["reward80"]="拜访奖励",
    ["reward81"]="拜访奖励",
    ["reward82"]="拜访奖励",
    ["reward83"]="拜访奖励",
    ["reward84"]="拜访奖励",
    ["reward85"]="拜访奖励",
    ["reward86"]="拜访奖励",
    ["reward87"]="拜访奖励",
    ["reward88"]="拜访奖励",
    ["reward89"]="拜访奖励",
    ["reward9"]="拜访奖励",
    ["reward90"]="拜访奖励",
    ["reward91"]="拜访奖励",
    ["reward92"]="拜访奖励",
    ["reward93"]="拜访奖励",
    ["reward94"]="拜访奖励",
    ["reward95"]="拜访奖励",
    ["reward96"]="拜访奖励",
    ["reward97"]="拜访奖励",
    ["rifSpineShredcanye"]="裂脊撕魂残页",
    ["rippleLightFancyDreamcanye"]="漪光幻梦残页",
    ["riyueshenjiao1"]="拜日教低级残页",
    ["riyueshenjiao2"]="拜日教中级残页",
    ["riyueshenjiao3"]="拜日教高级残页",
    ["riyueshenjiao4"]="拜日教顶级残页",
    ["riyueshenjiao5"]="拜日教低级残页",
    ["riyueshenjiao6"]="拜日教高级残页",
    ["riyueshenjiao7"]="拜日教顶级残页",
    ["riyueshenjiaoxinwu"]="逐阳",
    ["riyueshenjiaoyuetehui"]="拜日教(月特惠)",
    ["riyuewupin1"]="黑木石",
    ["riyuewupin2"]="教主语录",
    ["ronglianlu001"]="熔炼炉",
    ["ronglianlu002"]="石炉",
    ["ronglianlu003"]="铜鼎",
    ["ronglianlu004"]="玄铁炉",
    ["ronglianlu005"]="赤金炉",
    ["ronglianlu006"]="金刚炉",
    ["ronglianlu007"]="龙凤金炉",
    ["ronglianlu008"]="蝉翼雕炉",
    ["ronglianlu009"]="丹心炉",
    ["ronglianlu010"]="云纹百花炉",
    ["ronglianlu011"]="碧云精晶炉",
    ["ronglianlu012"]="海源双兽炉",
    ["rongliianshibai1"]="废铁",
    ["rongliianshibai2"]="灰烬",
    ["rongliianshibai3"]="黑矿",
    ["rongliianshibai4"]="腐毒镖残页",
    ["rongliianshibai5"]="腐毒镖残页",
    ["rongliianshibai6"]="腐毒镖残页",
    ["rongliianshibai7"]="腐毒镖残页",
    ["rongliianshibai8"]="腐毒镖残页",
    ["rongliianshibai9"]="腐毒镖残页",
    ["rotPoisonDartscanye"]="腐毒镖残页",
    ["rouyuechuankongcanye"]="柔月穿空残页",
    ["rufengsibicanye"]="如封似闭残页",
    ["runongerluancanye"]="入弄而乱残页",
    ["ruqirusucanye"]="如泣如诉残页",
    ["ruqirusucanyebox1"]="如泣如诉残页宝箱",
    ["ruyilianhuandaocanye"]="如意连环刀残页",
    ["ruyingruhuancanye"]="如影如幻残页",
    ["rybr1item1"]="钥匙",
    ["rybr1item2"]="贡茶",
    ["rybr2item1"]="银杯",
    ["rybr2item2"]="半满的银杯",
    ["rybr2item3"]="全满的银杯",
    ["safeSwapDangercanye"]="安危相易残页",
    ["sancaidan"]="三才丹",
    ["sanfahunyuancanye"]="三法混元残页",
    ["sanheyouxiangbox1"]="三合幽香礼",
    ["sanhuahuasanqingcanye"]="三元化三清残页",
    ["sanhuantaoyuecanye"]="三环套月残页",
    ["sanhuatu"]="散花图",
    ["sanjiaoqinicanye"]="逆脉夺形残页",
    ["sanjuecard1"]="三绝帖",
    ["sanmengling"]="散盟令",
    ["sanren1"]="江湖浪人低级残页",
    ["sanren2"]="江湖浪人中级残页",
    ["sanren3"]="江湖浪人高级残页",
    ["sanren4"]="江湖浪人顶级残页",
    ["sanren5"]="散人低级残页",
    ["sanren6"]="散人中级残页",
    ["sanren7"]="散人高级残页",
    ["sanren8"]="散人顶级残页",
    ["sanshoubapu1"]="散手八扑",
    ["sanwusanbushoucanye"]="暗影飞扬残页",
    ["sanyinduzhuacanye"]="三阴毒爪残页",
    ["sc001"]="雌雄双环",
    ["sc002"]="寒铁环",
    ["sc003"]="黑白无常",
    ["sc004"]="新月",
    ["sc005"]="谛听",
    ["sc006"]="飞燕",
    ["sc007"]="北斗",
    ["sc008"]="蝶恋花",
    ["seadevouringbreathcanye"]="吞海之气残页",
    ["sealedGatecanye"]="闭门谢客残页",
    ["seaviewDragoncanye"]="游蛟望海残页",
    ["seizeEverFibcanye"]="疯缠百骸残页",
    ["seizeopportunitycanye"]="观衅而动残页",
    ["setThingsRightcanye"]="拨乱反正残页",
    ["sevenfoldChokecanye"]="七煞封窍残页",
    ["shaluoshuangshucanye"]="沙罗双树残页",
    ["shaolin1"]="少林派低级残页",
    ["shaolin2"]="少林派中级残页",
    ["shaolin3"]="少林派高级残页",
    ["shaolin4"]="少林派顶级残页",
    ["shaolin5"]="少林派低级残页",
    ["shaolin6"]="少林派中级残页",
    ["shaolin7"]="少林派顶级残页",
    ["shaolin8"]="少林派高级残页",
    ["shaolinwupin1"]="金丝袈裟",
    ["shaolinwupin2"]="玛瑙佛珠",
    ["shaolinxinwu"]="禅心",
    ["shehunzhuacanye"]="摄魂爪残页",
    ["shenbing100box1"]="神兵百宝箱",
    ["shenbing100box2"]="神兵煤炭箱",
    ["shenbing100box3"]="神兵锻造礼盒",
    ["shenbingbox1"]="神兵精炼箱(剑)",
    ["shenbingbox2"]="神兵精炼箱(刀)",
    ["shenbingbox3"]="枪棍精炼箱",
    ["shenbingbox4"]="神鞭精炼箱",
    ["shenbingbox5"]="神兵精炼箱(双持)",
    ["shenbingbox6"]="乐器精炼箱",
    ["shenbingbox7"]="暗器精炼箱",
    ["shenbingsuiji"]="淬炼秘匣",
    ["shencangshenyumingcanye"]="深藏身与名残页",
    ["shenchiqishuaicanye"]="神驰气衰残页",
    ["shengdangdingshicanye"]="生当鼎食残页",
    ["shenghuoguangmingcanye"]="圣火光明残页",
    ["shengnuomi"]="生糯米",
    ["shengongguifu1"]="神工鬼斧",
    ["shengongguifu2"]="神工鬼斧残篇之一",
    ["shengongguifu3"]="神工鬼斧残篇之二",
    ["shengongguifu4"]="神工鬼斧残篇之三",
    ["shengsifucanye"]="阴阳符残页",
    ["shengsijiecanye"]="生死劫残页",
    ["shengtangchenziling1"]="盛唐辰字令",
    ["shengtangdiziling1"]="盛唐地字令",
    ["shengtangge1"]="盛唐阁礼盒",
    ["shengtangtianziling1"]="盛唐天字令",
    ["shengtangxingziling1"]="盛唐星字令",
    ["shengyangjingxiecanye"]="升阳净邪残页",
    ["shengyangjingxiecanyebox1"]="升阳净邪残页宝箱",
    ["shenitem1"]="贺礼",
    ["shenitem2"]="唐门密令",
    ["shenitem3"]="染血手绢",
    ["shenitem4"]="解毒药",
    ["shenitem5"]="神僧手札",
    ["shenlishan"]="神力散",
    ["shensengchip"]="神僧手札",
    ["shenshu1"]="胡家寨巨变",
    ["shenshu10"]="虫谷异闻",
    ["shenshu100"]="无字神书",
    ["shenshu101"]="放置江湖",
    ["shenshu102"]="古典武侠精品",
    ["shenshu103"]="柳玄风集上册",
    ["shenshu104"]="柳玄风集下册",
    ["shenshu105"]="侠客志上册",
    ["shenshu106"]="侠客志下册",
    ["shenshu107"]="周天秘事",
    ["shenshu108"]="侠侣三部曲",
    ["shenshu109"]="重光系列",
    ["shenshu11"]="大理奇侠行",
    ["shenshu110"]="邪侠系列",
    ["shenshu111"]="兴唐传奇",
    ["shenshu12"]="普光阴云",
    ["shenshu13"]="武当疑案",
    ["shenshu14"]="云崖无踪",
    ["shenshu15"]="龙渊豪侠传",
    ["shenshu16"]="五湖龙王奇闻",
    ["shenshu17"]="章作之传",
    ["shenshu18"]="水清照枫影",
    ["shenshu19"]="惊鸿见惊鸿",
    ["shenshu2"]="苏杭一叹",
    ["shenshu20"]="潇郞与柔烟",
    ["shenshu21"]="玲珑清秋",
    ["shenshu22"]="无名剑客传",
    ["shenshu23"]="落月还君传",
    ["shenshu24"]="青面阎王志",
    ["shenshu25"]="武德守孤",
    ["shenshu26"]="苦海觉远",
    ["shenshu27"]="神使劳伦斯传",
    ["shenshu28"]="凌家双神捕",
    ["shenshu29"]="侠客江湖旅",
    ["shenshu3"]="崆峒往事",
    ["shenshu30"]="天都誓盟",
    ["shenshu31"]="神兵奇造",
    ["shenshu32"]="决战天山",
    ["shenshu33"]="周天恩仇录",
    ["shenshu34"]="京城秘宝风云",
    ["shenshu35"]="折掌镇海",
    ["shenshu36"]="藏锋破阵",
    ["shenshu37"]="绿牡丹",
    ["shenshu38"]="三侠五义",
    ["shenshu39"]="七剑十三侠",
    ["shenshu4"]="火燎藏经阁",
    ["shenshu40"]="罗通扫北",
    ["shenshu41"]="说唐演义全传",
    ["shenshu42"]="四望亭全传",
    ["shenshu5"]="石壁周天",
    ["shenshu6"]="黄河遗冢",
    ["shenshu7"]="衡阳扫恶",
    ["shenshu8"]="唐门惊乱",
    ["shenshu9"]="血涤峨眉山",
    ["shenxingbaibian1"]="神行天步残篇之一",
    ["shenxingbaibian2"]="神行天步残篇之二",
    ["shenxingbaibian3"]="神行天步残篇之三",
    ["shenxingbaibian4"]="神行天步残篇之四",
    ["shenxingbaibian5"]="神行天步残篇之五",
    ["shenxingbaibianbox1"]="神行天步",
    ["shenxingbaibiancanye"]="婆娑天步残页",
    ["shenyoucanye"]="神游残页",
    ["shenyoumiji"]="神游秘籍",
    ["shenzhidianxuecanye"]="神指点穴残页",
    ["shewucanye"]="蛇舞残页",
    ["shibujueshacanye"]="十步绝杀残页",
    ["shiguzhoucanye"]="尸蛊咒残页",
    ["shihe001"]="食盒",
    ["shimenbuff2"]="江湖令",
    ["shimenwupin1"]="木棍",
    ["shimenwupin10"]="伤药",
    ["shimenwupin11"]="七弦琴",
    ["shimenwupin12"]="木人",
    ["shimenwupin13"]="软鞭",
    ["shimenwupin14"]="毒草",
    ["shimenwupin15"]="奇香草",
    ["shimenwupin16"]="木斧",
    ["shimenwupin17"]="铁砂",
    ["shimenwupin18"]="铁锅",
    ["shimenwupin19"]="上等绸缎",
    ["shimenwupin2"]="香烛",
    ["shimenwupin20"]="书籍",
    ["shimenwupin21"]="飞镖",
    ["shimenwupin22"]="箫",
    ["shimenwupin23"]="笛子",
    ["shimenwupin24"]="银针",
    ["shimenwupin25"]="长绳",
    ["shimenwupin26"]="木刀",
    ["shimenwupin27"]="木剑",
    ["shimenwupin28"]="铁链",
    ["shimenwupin29"]="幼蛇",
    ["shimenwupin3"]="纸张",
    ["shimenwupin30"]="笼子",
    ["shimenwupin31"]="大袋大米",
    ["shimenwupin32"]="军情密函",
    ["shimenwupin33"]="黑木崖令",
    ["shimenwupin34"]="财物",
    ["shimenwupin35"]="船夫贡品",
    ["shimenwupin36"]="江湖贡品",
    ["shimenwupin37"]="美酒",
    ["shimenwupin4"]="香炉",
    ["shimenwupin5"]="佛龛",
    ["shimenwupin6"]="蒲团",
    ["shimenwupin7"]="香薰炉",
    ["shimenwupin8"]="道袍",
    ["shimenwupin9"]="粮食",
    ["shipingxiang001"]="饰品箱",
    ["shipodaoju"]="桃花水镜",
    ["shiwuchoujiang1"]="限量版抱枕卷",
    ["shiwuchoujiang2"]="限量版鼠标垫",
    ["shiwuchoujiang3"]="限量版雨伞",
    ["shiwuchoujiang4"]="纪念茶具礼盒",
    ["shiyan"]="食盐",
    ["shizherusicanye"]="逝者如斯残页",
    ["shizihoucanye"]="狮子吼残页",
    ["shizileichacanye"]="十字肋差残页",
    ["shockmountaintoadleg1"]="地蟾镇山腿残篇之一",
    ["shockmountaintoadleg2"]="地蟾镇山腿残篇之二",
    ["shockmountaintoadleg3"]="地蟾镇山腿残篇之三",
    ["shockmountaintoadleg4"]="地蟾镇山腿残篇之四",
    ["shockmountaintoadleg5"]="地蟾镇山腿残篇之五",
    ["shou100"]="旧皮手套",
    ["shou101"]="侠少护腕",
    ["shou102"]="丝质护腕",
    ["shou103"]="革护腕",
    ["shou104"]="硬皮护腕",
    ["shou105"]="铜护腕",
    ["shou108"]="束皮护腕",
    ["shou109"]="精致护手",
    ["shou110"]="云纹护手",
    ["shou111"]="麻布护手",
    ["shoufalibao1"]="江湖风起礼",
    ["shouyangguicanye"]="首阳归残页",
    ["shouyangguicanyebox1"]="首阳归残页宝箱",
    ["shu100"]="谏逐客书",
    ["shu101"]="诸病源候论",
    ["shu102"]="中藏经",
    ["shuan001"]="书案",
    ["shuan002"]="平头案",
    ["shuan003"]="翘头案",
    ["shuan004"]="长书案",
    ["shuan005"]="条案",
    ["shuan006"]="雕花案",
    ["shuan007"]="如意案",
    ["shuan008"]="黄杨木书案",
    ["shuan009"]="榉木镶红案",
    ["shuan010"]="瓜棱腿书案",
    ["shuan011"]="紫衫霸王案",
    ["shuan012"]="卷云翘头案",
    ["shuan013"]="紫檀云纹案",
    ["shuan014"]="黄梨八宝案",
    ["shuang11daoju1"]="真气丹(10颗)",
    ["shuang11daoju10"]="灵元诀宝箱",
    ["shuang11daoju11"]="遁地符(10张)",
    ["shuang11daoju12"]="流云甘露(10瓶)",
    ["shuang11daoju13"]="如意(5个)",
    ["shuang11daoju14"]="三才丹(2颗)",
    ["shuang11daoju15"]="霸王宝箱",
    ["shuang11daoju16"]="太岁宝箱",
    ["shuang11daoju17"]="灵元宝箱",
    ["shuang11daoju18"]="破立宝箱",
    ["shuang11daoju19"]="无痕宝箱",
    ["shuang11daoju2"]="经脉丹(5颗)",
    ["shuang11daoju20"]="无相宝箱",
    ["shuang11daoju21"]="天地乱序宝箱",
    ["shuang11daoju22"]="止杀宝箱",
    ["shuang11daoju23"]="弦音宝箱",
    ["shuang11daoju24"]="白猿宝箱",
    ["shuang11daoju25"]="扶乩宝箱",
    ["shuang11daoju26"]="千均纯阳宝箱",
    ["shuang11daoju27"]="以杀证道宝箱",
    ["shuang11daoju28"]="玉人无双宝箱",
    ["shuang11daoju29"]="行功散(2颗)",
    ["shuang11daoju3"]="醉梦生(5瓶)",
    ["shuang11daoju30"]="分身符(10张)",
    ["shuang11daoju31"]="清风醉宴礼盒",
    ["shuang11daoju32"]="重光令牌礼盒",
    ["shuang11daoju33"]="龙出沧海宝箱",
    ["shuang11daoju34"]="攻其不备宝箱",
    ["shuang11daoju35"]="龙游江海宝箱",
    ["shuang11daoju36"]="恶贯满盈宝箱",
    ["shuang11daoju37"]="锁天笼地宝箱",
    ["shuang11daoju38"]="千里不留行宝箱",
    ["shuang11daoju39"]="深藏身与名宝箱",
    ["shuang11daoju4"]="洗颜水(5瓶)",
    ["shuang11daoju40"]="神游宝箱",
    ["shuang11daoju41"]="弦犹在耳宝箱",
    ["shuang11daoju42"]="乘风天穹宝箱",
    ["shuang11daoju43"]="九龙噬天宝箱",
    ["shuang11daoju44"]="旋风腿宝箱",
    ["shuang11daoju45"]="以血为誓宝箱",
    ["shuang11daoju46"]="倒刃夺锋宝箱",
    ["shuang11daoju47"]="往生极乐宝箱",
    ["shuang11daoju48"]="惊世宝箱",
    ["shuang11daoju5"]="菩提子(5颗)",
    ["shuang11daoju6"]="苟氏宝箱",
    ["shuang11daoju7"]="五行拳笔记",
    ["shuang11daoju8"]="灵元诀心得",
    ["shuang11daoju9"]="太岁宝箱",
    ["shuang11wup1"]="叶如悔自传",
    ["shuang11wup2"]="拳术宗师自传",
    ["shuang11wup3"]="王真一的收藏",
    ["shuang11wup4"]="道家讲武录",
    ["shuang12fudai"]="江湖风云福袋",
    ["shuang12libao"]="江湖豪情礼包",
    ["shuangjianhebicanye"]="双剑合璧残页",
    ["shuangrenbcbox1"]="霜刃残页补偿礼盒",
    ["shuangrencanye"]="霜刃残页",
    ["shuangshiyiwp1"]="优惠券",
    ["shuangshiyiwp2"]="优惠券",
    ["shuangshiyiwp3"]="优惠券",
    ["shuangyingshicanye"]="双影逝残页",
    ["shuangyingshicanyebox1"]="双影逝残页宝箱",
    ["shugui001"]="书柜",
    ["shuilongyincanye"]="水龙吟残页",
    ["shuishangpiaocanye"]="点水飞掠残页",
    ["shuiyuzhengfengcanye"]="谁与争锋残页",
    ["shuniurou"]="两斤熟牛肉",
    ["shunxiqianlicanye"]="一瞬千里残页",
    ["shuqingfengcanye"]="数青峰残页",
    ["shutongbox1"]="书童的藏书箱",
    ["shuye1"]="封山剑法上篇",
    ["shuye10"]="寒雪鞭法中篇",
    ["shuye100"]="八卦刀法残篇之三",
    ["shuye101"]="八卦刀法残篇之四",
    ["shuye102"]="七杀刀法残篇之一",
    ["shuye103"]="七杀刀法残篇之二",
    ["shuye104"]="七杀刀法残篇之三",
    ["shuye105"]="七杀刀法残篇之四",
    ["shuye106"]="七杀刀法残篇之五",
    ["shuye107"]="五行遁法残篇",
    ["shuye108"]="反天常刀法残篇之一",
    ["shuye109"]="反天常刀法残篇之二",
    ["shuye11"]="寒雪鞭法下篇",
    ["shuye110"]="反天常刀法残篇之三",
    ["shuye111"]="反天常刀法残篇之四",
    ["shuye12"]="醉八仙棍法残篇之一",
    ["shuye13"]="醉八仙棍法残篇之二",
    ["shuye14"]="醉八仙棍法残篇之三",
    ["shuye15"]="醉八仙棍法残篇之四",
    ["shuye16"]="飞仙剑法残篇之一",
    ["shuye17"]="飞仙剑法残篇之二",
    ["shuye18"]="飞仙剑法残篇之三",
    ["shuye19"]="飞仙剑法残篇之四",
    ["shuye2"]="封山剑法下篇",
    ["shuye20"]="弦音刀法残篇之一",
    ["shuye21"]="弦音刀法残篇之二",
    ["shuye22"]="弦音刀法残篇之三",
    ["shuye23"]="弦音刀法残篇之四",
    ["shuye24"]="弦音刀法残篇之五",
    ["shuye25"]="逍遥无相剑残篇之一",
    ["shuye26"]="逍遥无相剑残篇之二",
    ["shuye27"]="逍遥无相剑残篇之三",
    ["shuye28"]="逍遥无相剑残篇之四",
    ["shuye29"]="逍遥无相剑残篇之五",
    ["shuye3"]="杨家枪法上篇",
    ["shuye30"]="燕双飞上篇",
    ["shuye31"]="燕双飞中篇",
    ["shuye32"]="燕双飞下篇",
    ["shuye33"]="清风步法上篇",
    ["shuye34"]="清风步法中篇",
    ["shuye35"]="清风步法下篇",
    ["shuye36"]="流石陨星身法上篇",
    ["shuye37"]="流石陨星身法中篇",
    ["shuye38"]="流石陨星身法下篇",
    ["shuye39"]="烟云缥缈步法残篇之一",
    ["shuye4"]="杨家枪法中篇",
    ["shuye40"]="烟云缥缈步法残篇之二",
    ["shuye41"]="烟云缥缈步法残篇之三",
    ["shuye42"]="烟云缥缈步法残篇之四",
    ["shuye43"]="鸳鸯连环腿上篇",
    ["shuye44"]="鸳鸯连环腿下篇",
    ["shuye45"]="散手八扑上篇",
    ["shuye46"]="散手八扑下篇",
    ["shuye47"]="棋经剑掌上篇",
    ["shuye48"]="棋经剑掌中篇",
    ["shuye49"]="棋经剑掌下篇",
    ["shuye5"]="杨家枪法下篇",
    ["shuye50"]="天竺无量指上篇",
    ["shuye51"]="天竺无量指中篇",
    ["shuye52"]="天竺无量指下篇",
    ["shuye53"]="蚀骨掌法上篇",
    ["shuye54"]="蚀骨掌法中篇",
    ["shuye55"]="蚀骨掌法下篇",
    ["shuye56"]="夜冥霜掌残篇之一",
    ["shuye57"]="夜冥霜掌残篇之二",
    ["shuye58"]="夜冥霜掌残篇之三",
    ["shuye59"]="夜冥霜掌残篇之四",
    ["shuye6"]="五虎断门刀上篇",
    ["shuye60"]="五煞神掌残篇之一",
    ["shuye61"]="五煞神掌残篇之二",
    ["shuye62"]="五煞神掌残篇之三",
    ["shuye63"]="五煞神掌残篇之四",
    ["shuye64"]="太玄经残篇之一",
    ["shuye65"]="太玄经残篇之二",
    ["shuye66"]="太玄经残篇之三",
    ["shuye67"]="太玄经残篇之四",
    ["shuye68"]="太玄经残篇之五",
    ["shuye69"]="小夜叉棍法残篇之一",
    ["shuye7"]="五虎断门刀中篇",
    ["shuye70"]="小夜叉棍法残篇之二",
    ["shuye71"]="小夜叉棍法残篇之三",
    ["shuye72"]="小夜叉棍法残篇之四",
    ["shuye73"]="小夜叉棍法残篇之五",
    ["shuye74"]="虚空踏步残篇之一",
    ["shuye75"]="虚空踏步残篇之二",
    ["shuye76"]="虚空踏步残篇之三",
    ["shuye77"]="虚空踏步残篇之四",
    ["shuye78"]="虚空踏步残篇之五",
    ["shuye79"]="烈火鞭法残篇之一",
    ["shuye8"]="五虎断门刀下篇",
    ["shuye80"]="烈火鞭法残篇之二",
    ["shuye81"]="烈火鞭法残篇之三",
    ["shuye82"]="烈火鞭法残篇之四",
    ["shuye83"]="烈火鞭法残篇之五",
    ["shuye84"]="傲梅诀残篇之一",
    ["shuye85"]="傲梅诀残篇之二",
    ["shuye86"]="傲梅诀残篇之三",
    ["shuye87"]="傲梅诀残篇之四",
    ["shuye88"]="傲梅诀残篇之五",
    ["shuye89"]="花零流水掌残篇之一",
    ["shuye9"]="寒雪鞭法上篇",
    ["shuye90"]="花零流水掌残篇之二",
    ["shuye91"]="花零流水掌残篇之三",
    ["shuye92"]="花零流水掌残篇之四",
    ["shuye93"]="长生诀残篇",
    ["shuye94"]="玉菩萨（喜）",
    ["shuye95"]="玉菩萨（怒）",
    ["shuye96"]="玉菩萨（哀）",
    ["shuye97"]="玉菩萨（乐）",
    ["shuye98"]="八卦刀法残篇之一",
    ["shuye99"]="八卦刀法残篇之二",
    ["sierbujiangcanye"]="死而不僵残页",
    ["sijisanhuacanye"]="四季散花残页",
    ["silverIlluminationcanye"]="银辉映残页",
    ["sixiangbaguacanye"]="四象八卦残页",
    ["sizuiruchicanye"]="似醉如痴残页",
    ["sjgun001"]="清平调",
    ["skySunderPunctcanye"]="霆罡破穴残页",
    ["smeq0001bt"]="鸩羽长袍",
    ["smeq0001dl"]="棉布袈裟",
    ["smeq0001em"]="海青",
    ["smeq0001gb"]="百衲衣",
    ["smeq0001gf"]="飞鱼服",
    ["smeq0001gm"]="素衣常服",
    ["smeq0001hj"]="短打上衣",
    ["smeq0001hs"]="华山常服",
    ["smeq0001jq"]="掌柜长袍",
    ["smeq0001kl"]="昆仑常服",
    ["smeq0001kt"]="崆峒猎装",
    ["smeq0001ly"]="庄客衫",
    ["smeq0001mj"]="暗焰",
    ["smeq0001mr"]="龙城常服",
    ["smeq0001qz"]="全真道袍",
    ["smeq0001ry"]="流光裳",
    ["smeq0001sl"]="灰袍僧衣",
    ["smeq0001thd"]="碧涛袍",
    ["smeq0001tjm"]="秋来冠",
    ["smeq0001tm"]="唐家堡服",
    ["smeq0001ts"]="灵鹫常服",
    ["smeq0001tz"]="铁字皮甲",
    ["smeq0001wd"]="武当道袍",
    ["smeq0001wdu"]="彩蜘上衣",
    ["smeq0001xss"]="雪山僧袍",
    ["smeq0001xx"]="归心袍",
    ["smeq0001ym"]="幽冥深衣",
    ["smeq0001yyl"]="夜枭袍",
    ["smeq0002bt"]="特制皮裤",
    ["smeq0002dl"]="棉布僧裤",
    ["smeq0002em"]="素衣长裤",
    ["smeq0002gb"]="叫花裤",
    ["smeq0002gf"]="祥云裤",
    ["smeq0002gm"]="宽松长裤",
    ["smeq0002hj"]="鲨鱼水靠",
    ["smeq0002hs"]="入云裤",
    ["smeq0002jq"]="行商长裤",
    ["smeq0002kl"]="练功裤",
    ["smeq0002kt"]="崆峒猎裤",
    ["smeq0002ly"]="庄客裤",
    ["smeq0002mj"]="劫灰",
    ["smeq0002mr"]="丝绸长裤",
    ["smeq0002qz"]="出云裤",
    ["smeq0002ry"]="神教行军裤",
    ["smeq0002sl"]="练功长裤",
    ["smeq0002thd"]="棉布长裤",
    ["smeq0002tjm"]="不落袍",
    ["smeq0002tm"]="束腿长裤",
    ["smeq0002ts"]="观星裤",
    ["smeq0002tz"]="锻体",
    ["smeq0002wd"]="粗布长裤",
    ["smeq0002wdu"]="三花裙",
    ["smeq0002xss"]="雪山僧裤",
    ["smeq0002xx"]="归心裤",
    ["smeq0002ym"]="束腿长裤",
    ["smeq0002yyl"]="乌骓裤",
    ["smeq0003bt"]="遮阳斗笠",
    ["smeq0003dl"]="僧伽帽",
    ["smeq0003em"]="尼姑帽",
    ["smeq0003gb"]="叫花帽",
    ["smeq0003gf"]="凤翅兜鍪",
    ["smeq0003gm"]="头带",
    ["smeq0003hj"]="斗笠",
    ["smeq0003hs"]="紫霞",
    ["smeq0003jq"]="瓜皮帽",
    ["smeq0003kl"]="鹿皮帽",
    ["smeq0003kt"]="庄子巾",
    ["smeq0003ly"]="燕居巾",
    ["smeq0003mj"]="八方巾",
    ["smeq0003mr"]="大礼冠",
    ["smeq0003qz"]="重阳冠",
    ["smeq0003ry"]="黑木崖斗笠",
    ["smeq0003sl"]="知客僧帽",
    ["smeq0003thd"]="越人巾",
    ["smeq0003tjm"]="浅墨裤",
    ["smeq0003tm"]="离火",
    ["smeq0003ts"]="青君冠",
    ["smeq0003tz"]="特制皮帽",
    ["smeq0003wd"]="南华巾",
    ["smeq0003wdu"]="银帽",
    ["smeq0003xss"]="鸡冠帽",
    ["smeq0003xx"]="风尘冠",
    ["smeq0003ym"]="无常冠",
    ["smeq0003yyl"]="夜行斗笠",
    ["smeq0004bt"]="牧首",
    ["smeq0004dl"]="小檀木念珠",
    ["smeq0004em"]="沉香念珠",
    ["smeq0004gb"]="套狗绳",
    ["smeq0004gf"]="长乐坊",
    ["smeq0004gm"]="幽篁",
    ["smeq0004hj"]="鱼骨项链",
    ["smeq0004hs"]="飞燕",
    ["smeq0004jq"]="西洋怀表",
    ["smeq0004kl"]="混元",
    ["smeq0004kt"]="霜华",
    ["smeq0004ly"]="望海潮",
    ["smeq0004mj"]="业火",
    ["smeq0004mr"]="凤凰台",
    ["smeq0004qz"]="三才护心镜",
    ["smeq0004ry"]="黑铁长链",
    ["smeq0004sl"]="通达念珠",
    ["smeq0004thd"]="忘筌",
    ["smeq0004tjm"]="天音妙",
    ["smeq0004tm"]="雪凝",
    ["smeq0004ts"]="不死莲",
    ["smeq0004tz"]="归元",
    ["smeq0004wd"]="龟蛇将军链",
    ["smeq0004wdu"]="银项圈",
    ["smeq0004xss"]="玉骨",
    ["smeq0004xx"]="朱雀泪",
    ["smeq0004ym"]="兽骨链",
    ["smeq0004yyl"]="流火",
    ["smeq0005bt"]="总管腰带",
    ["smeq0005dl"]="武功带",
    ["smeq0005em"]="黄玉腰带",
    ["smeq0005gb"]="粗布腰带",
    ["smeq0005gf"]="虎纹护腰",
    ["smeq0005gm"]="白束带",
    ["smeq0005hj"]="鲨皮腰带",
    ["smeq0005hs"]="犀皮腰带",
    ["smeq0005jq"]="暖玉护腰",
    ["smeq0005kl"]="雪漫",
    ["smeq0005kt"]="兽皮护腰",
    ["smeq0005ly"]="渔家傲",
    ["smeq0005mj"]="银背护腰",
    ["smeq0005mr"]="流苏护腰",
    ["smeq0005qz"]="烟霞抱丹带",
    ["smeq0005ry"]="辟邪束带",
    ["smeq0005sl"]="元气带",
    ["smeq0005thd"]="青鲤",
    ["smeq0005tjm"]="姬跖藏",
    ["smeq0005tm"]="兽皮护腰",
    ["smeq0005ts"]="将隐",
    ["smeq0005tz"]="藏气",
    ["smeq0005wd"]="纯阳",
    ["smeq0005wdu"]="银菩萨",
    ["smeq0005xss"]="罗汉带",
    ["smeq0005xx"]="火龙护腰",
    ["smeq0005ym"]="兽皮腰带",
    ["smeq0005yyl"]="长天一色",
    ["smeq0006bt"]="鸩羽腰牌",
    ["smeq0006dl"]="天龙腰牌",
    ["smeq0006em"]="醒神香囊",
    ["smeq0006gb"]="长老布袋",
    ["smeq0006gf"]="值夜腰牌",
    ["smeq0006gm"]="问情宫腰牌",
    ["smeq0006hj"]="海鲸腰牌",
    ["smeq0006hs"]="思过",
    ["smeq0006jq"]="财神帮腰牌",
    ["smeq0006kl"]="昆仑腰牌",
    ["smeq0006kt"]="崆峒腰牌",
    ["smeq0006ly"]="落月腰牌",
    ["smeq0006mj"]="光明腰牌",
    ["smeq0006mr"]="龙城腰牌",
    ["smeq0006qz"]="蓝玉锦囊",
    ["smeq0006ry"]="拜日腰牌",
    ["smeq0006sl"]="达摩堂腰牌",
    ["smeq0006thd"]="蓬莱岛腰牌",
    ["smeq0006tjm"]="无遗履",
    ["smeq0006tm"]="唐门腰牌",
    ["smeq0006ts"]="虚渺宫腰牌",
    ["smeq0006tz"]="伏龙山腰牌",
    ["smeq0006wd"]="真武殿腰牌",
    ["smeq0006wdu"]="万灵腰牌",
    ["smeq0006xss"]="雪山腰牌",
    ["smeq0006xx"]="天狼腰牌",
    ["smeq0006ym"]="幽冥腰牌",
    ["smeq0006yyl"]="永夜腰牌",
    ["smeq0007bt"]="绿丑",
    ["smeq0007dl"]="真言护手",
    ["smeq0007em"]="通臂手镯",
    ["smeq0007gb"]="叫花手套",
    ["smeq0007gf"]="黑铁护手",
    ["smeq0007gm"]="白玉手镯",
    ["smeq0007hj"]="珊瑚手环",
    ["smeq0007hs"]="太华",
    ["smeq0007jq"]="算盘饰带",
    ["smeq0007kl"]="金雕护手",
    ["smeq0007kt"]="麒麟",
    ["smeq0007ly"]="红玉手镯",
    ["smeq0007mj"]="明尊护手",
    ["smeq0007mr"]="紫星护手",
    ["smeq0007qz"]="万寿护手",
    ["smeq0007ry"]="黑虎护手",
    ["smeq0007sl"]="粗布护手",
    ["smeq0007thd"]="扶乩手套",
    ["smeq0007tjm"]="天择琴",
    ["smeq0007tm"]="赤珈护手",
    ["smeq0007ts"]="驯鹰手套",
    ["smeq0007tz"]="炙心手套",
    ["smeq0007wd"]="丹阳护手",
    ["smeq0007wdu"]="银蛇吐珠",
    ["smeq0007xss"]="密宗护手",
    ["smeq0007xx"]="熔炉",
    ["smeq0007ym"]="无垢",
    ["smeq0007yyl"]="水陆道场",
    ["smeq0008bt"]="梁父吟",
    ["smeq0008dl"]="铁扳指",
    ["smeq0008em"]="登堂戒",
    ["smeq0008gb"]="辽人扳指",
    ["smeq0008gf"]="红玉扳指",
    ["smeq0008gm"]="守宫戒",
    ["smeq0008hj"]="珍珠戒指",
    ["smeq0008hs"]="玉生烟",
    ["smeq0008jq"]="鸡血石戒",
    ["smeq0008kl"]="无极",
    ["smeq0008kt"]="命数",
    ["smeq0008ly"]="忘言",
    ["smeq0008mj"]="除魔",
    ["smeq0008mr"]="白玉扳指",
    ["smeq0008qz"]="仿掌教戒",
    ["smeq0008ry"]="霁月",
    ["smeq0008sl"]="禅心戒",
    ["smeq0008thd"]="临渊",
    ["smeq0008tjm"]="凌鹏剑",
    ["smeq0008tm"]="凝神一心戒",
    ["smeq0008ts"]="沧海",
    ["smeq0008tz"]="铁骨",
    ["smeq0008wd"]="正心戒",
    ["smeq0008wdu"]="银蟾攀藤",
    ["smeq0008xss"]="欢喜戒",
    ["smeq0008xx"]="伏灵戒",
    ["smeq0008ym"]="独醒",
    ["smeq0008yyl"]="卧冰戒",
    ["smeq0009bt"]="神驼疾行靴",
    ["smeq0009dl"]="芒鞋",
    ["smeq0009em"]="履霜靴",
    ["smeq0009gb"]="叫花绑腿",
    ["smeq0009gf"]="登霞靴",
    ["smeq0009gm"]="忘机履",
    ["smeq0009hj"]="黑帆",
    ["smeq0009hs"]="戏猴靴",
    ["smeq0009jq"]="富贵靴",
    ["smeq0009kl"]="踏雪",
    ["smeq0009kt"]="追风",
    ["smeq0009ly"]="辩机",
    ["smeq0009mj"]="特制草鞋",
    ["smeq0009mr"]="青丘狐",
    ["smeq0009qz"]="采药屐",
    ["smeq0009ry"]="惊鸿",
    ["smeq0009sl"]="芒鞋",
    ["smeq0009thd"]="涉江靴",
    ["smeq0009tjm"]="飘零链",
    ["smeq0009tm"]="穿林",
    ["smeq0009ts"]="逍遥靴",
    ["smeq0009tz"]="渡河",
    ["smeq0009wd"]="十方鞋",
    ["smeq0009wdu"]="银铃步履",
    ["smeq0009xss"]="不空",
    ["smeq0009xx"]="赤蝎",
    ["smeq0009ym"]="踏露靴",
    ["smeq0009yyl"]="幽魂履",
    ["smeq0010bt"]="众生披靡",
    ["smeq0010em"]="金顶流云剑",
    ["smeq0010gb"]="打狗棒",
    ["smeq0010gf"]="马槊",
    ["smeq0010gm"]="崖刻",
    ["smeq0010hj"]="破冰",
    ["smeq0010hs"]="轩辕秋狩剑",
    ["smeq0010jq"]="贵人剑",
    ["smeq0010kl"]="百里炎",
    ["smeq0010ly"]="玉壶流光剑",
    ["smeq0010mj"]="孤烟",
    ["smeq0010mr"]="明德",
    ["smeq0010qz"]="云空钢剑",
    ["smeq0010ry"]="日月如梭",
    ["smeq0010sl"]="真言棍",
    ["smeq0010thd"]="知北游",
    ["smeq0010tjm"]="蕴海戒",
    ["smeq0010tm"]="白雀",
    ["smeq0010ts"]="蚀影",
    ["smeq0010wd"]="无量",
    ["smeq0010wdu"]="狗尾草",
    ["smeq0010xss"]="灌顶",
    ["smeq0010xx"]="中行独复",
    ["smeq0010ym"]="阿堵物",
    ["smeq0010yyl"]="广陵散",
    ["smeq0011gf"]="裂尘戟",
    ["smeq0011gm"]="终南",
    ["smeq0011hj"]="斩浪",
    ["smeq0011jq"]="陶朱公",
    ["smeq0011kl"]="尸解",
    ["smeq0011mj"]="乞活",
    ["smeq0011mr"]="参合陂",
    ["smeq0011qz"]="拔苦",
    ["smeq0011ry"]="逐鹿",
    ["smeq0011sl"]="达摩剑",
    ["smeq0011thd"]="松涛",
    ["smeq0011tm"]="毒龙",
    ["smeq0011ts"]="灭魂",
    ["smeq0011wdu"]="蜈蚣",
    ["smeq0011xss"]="金鹏翅羽杖",
    ["smeq0011xx"]="黑犬",
    ["smeq0011ym"]="莫须有",
    ["smeq0011yyl"]="鹰",
    ["smeq0012gf"]="仿古陌刀",
    ["smeq0012gm"]="残雪",
    ["smeq0012jq"]="条顿千户剑",
    ["smeq0012mr"]="投鹿侯",
    ["smeq0012sl"]="戒刀",
    ["smeq0012thd"]="飞琼流韵",
    ["smeq0012tm"]="唐不归",
    ["smeq0012wdu"]="火鸡",
    ["smeq0012xss"]="大圆生根棒",
    ["smeq0012xx"]="寸心",
    ["smeq0012ym"]="温柔乡",
    ["smeq0012yyl"]="九州月华",
    ["smeq0013gf"]="恶来",
    ["smeq0013gm"]="白袍将",
    ["smeq0013jq"]="春雷",
    ["smeq0013mr"]="幼蛟",
    ["smeq0013sl"]="菩提醒身鞭",
    ["smeq0013wdu"]="饮鸩",
    ["smeq0013xx"]="下弦月",
    ["smeq0014gf"]="子虚乌有枪",
    ["smeq0014mr"]="折冲",
    ["smeq0014xx"]="无间斧",
    ["smeq0015mr"]="天之罚",
    ["smfriend01"]="朝廷邸报",
    ["smfriend02"]="跌打药",
    ["smfriend03"]="纸张",
    ["smfriend04"]="檀香",
    ["smfriend05"]="驱蚊药",
    ["smfriend06"]="佛经",
    ["smfriend07"]="木剑",
    ["smfriend08"]="磨剑石",
    ["smfriend09"]="琴弦",
    ["smfriend10"]="毒虫粉",
    ["smfriend11"]="铁砂",
    ["smfriend12"]="胭脂",
    ["smfriend13"]="唐卡",
    ["smfriend14"]="铜锭",
    ["smfriend15"]="蛇膏",
    ["smfriend16"]="武学抄本",
    ["smfriend17"]="布匹",
    ["smfriend18"]="飞鸿",
    ["smfriend19"]="曲谱",
    ["smfriend20"]="银针",
    ["smfriend21"]="跌打药",
    ["smfriend22"]="食盐",
    ["smfriend23"]="符纸",
    ["smfriend24"]="硝石",
    ["smfriend25"]="葫芦",
    ["smfriend26"]="算盘",
    ["smfriend27"]="迷烟",
    ["smfriend28"]="折扇",
    ["songshiyunquancanye"]="松石云泉残页",
    ["soulBreakInFlash1"]="三息断魂残篇之一",
    ["soulBreakInFlash2"]="三息断魂残篇之二",
    ["soulBreakInFlash3"]="三息断魂残篇之三",
    ["soulBreakInFlash4"]="三息断魂残篇之四",
    ["soulBreakInFlash5"]="三息断魂残篇之五",
    ["soulBreakInFlashbox"]="三息断魂",
    ["soulSevFixSun1"]="断魂定巽指残篇之一",
    ["soulSevFixSun2"]="断魂定巽指残篇之二",
    ["soulSevFixSun3"]="断魂定巽指残篇之三",
    ["soulSevFixSun4"]="断魂定巽指残篇之四",
    ["soulSevFixSun5"]="断魂定巽指残篇之五",
    ["soulSevFixSunbox"]="断魂定巽指",
    ["soulStepStride1"]="踏魂虚渡步残篇之一",
    ["soulStepStride2"]="踏魂虚渡步残篇之二",
    ["soulStepStride3"]="踏魂虚渡步残篇之三",
    ["soulStepStride4"]="踏魂虚渡步残篇之四",
    ["soulStepStride5"]="踏魂虚渡步残篇之五",
    ["soulStepStridebox1"]="踏魂虚渡步",
    ["soulwardAegiscanye"]="玄御拒敌残页",
    ["spark"]="烟火信",
    ["spewFlameBegetWindcanye"]="吐焰生风残页",
    ["spiritBindCircles1"]="三魂归阴环残篇之一",
    ["spiritBindCircles2"]="三魂归阴环残篇之二",
    ["spiritBindCircles3"]="三魂归阴环残篇之三",
    ["spiritBindCircles4"]="三魂归阴环残篇之四",
    ["spiritBindCircles5"]="三魂归阴环残篇之五",
    ["spiritBindCirclesbox1"]="三魂归阴环",
    ["springfood1"]="青团子",
    ["springfood2"]="子推馍",
    ["springfood3"]="油炸撒子",
    ["srf001"]="小重山",
    ["ss001wp"]="百纳布鞋",
    ["ss002wp"]="金刚环",
    ["ss008wp"]="夜影针",
    ["ss011wp"]="水龙衿",
    ["ss026wp"]="如墨环",
    ["ss028wp"]="含影伪",
    ["ss029wp"]="伏魔圈",
    ["ss031wp"]="水离剑",
    ["ss033wp"]="鸢尾剑",
    ["ss03jj1"]="月落乌啼",
    ["ss042wp"]="流云袖",
    ["ss044wp"]="天行剑",
    ["ss04wp1"]="纸笔",
    ["ss04wp2"]="状子",
    ["ss05jj1"]="虎皮挂饰",
    ["ss05wp1"]="弓箭",
    ["ss07jj1"]="竹马",
    ["ss10jj1"]="碧晶笔",
    ["ss12jj1"]="龙凤图",
    ["ss15jj1"]="寿山石雕罗汉",
    ["ss18wp1"]="银环蛇",
    ["ss19wp1"]="圆雕黄玉虎",
    ["ss20jj1"]="玉晶水仙",
    ["ss20wp1"]="桐木",
    ["ss21jj1"]="定窑瓷碗",
    ["ss21wp1"]="紫蔻",
    ["ss21wp2"]="肉桂",
    ["ss21wp3"]="丁香",
    ["ss23jj1"]="云石虎雕",
    ["ss23wp1"]="青石料",
    ["ss24jj1"]="草编凳",
    ["ss29wp1"]="太和酒",
    ["ss30jj1"]="古铜钱",
    ["ss31wp1"]="卖身契",
    ["ss32jj1"]="木桃",
    ["ss34jj1"]="明珠",
    ["ss35jj1"]="早春图",
    ["ss36jj1"]="卷体玉兽",
    ["ss38jj1"]="墨玉葫芦",
    ["ss38jj2"]="酒葫芦",
    ["ss39jj1"]="陶环",
    ["ss40jj1"]="牧牛澄泥砚",
    ["ss41jj1"]="桐木胡琴",
    ["ss41wp1"]="卖身契",
    ["ss44wp1"]="灵犀角",
    ["ss45jj1"]="铜钱剑",
    ["ss52wp1"]="玉佩",
    ["ssmkwp1"]="鸡血石扳指",
    ["ssmkwp2"]="独山玉坠",
    ["ssmkwp3"]="琥珀扣",
    ["ssmkwp4"]="孤星剑",
    ["ssmkwp5"]="孤煞",
    ["ssmkwp6"]="鸾星",
    ["ssmkwp7"]="弦玉",
    ["ssmkwp8"]="酥饼",
    ["ssybfwz1"]="财神帮物资",
    ["ssyqbwz1"]="财神帮物资",
    ["startleSpiritcanye"]="震声惊魂残页",
    ["sthuangziling1"]="盛唐黄字令",
    ["stlBrthHeavencanye"]="窃天一息残页",
    ["stretchExchangecanye"]="绵延幻武残页",
    ["stxuanziling1"]="盛唐玄字令",
    ["stygSoulGraspClaw1"]="催魂冥爪残篇之一",
    ["stygSoulGraspClaw2"]="催魂冥爪残篇之二",
    ["stygSoulGraspClaw3"]="催魂冥爪残篇之三",
    ["stygSoulGraspClaw4"]="催魂冥爪残篇之四",
    ["stygSoulGraspClaw5"]="催魂冥爪残篇之五",
    ["stygSoulGraspClawbox1"]="催魂冥爪",
    ["stygSoulGraspClawmiji"]="催魂冥爪秘籍",
    ["styuziling1"]="盛唐宇字令",
    ["styuziling2"]="盛唐宙字令",
    ["suffocatedSmogcanye"]="胧雾锁息残页",
    ["suifengruyecanye"]="随风入夜残页",
    ["suiqiongluanyucanye"]="碎琼乱玉残页",
    ["suiyin100"]="一袋银两",
    ["summer8gift1"]="八月消暑礼",
    ["summergift1"]="江湖四月礼",
    ["summergift2"]="清明礼包",
    ["suohunshicanye"]="锁魂势残页",
    ["suolinglianlihe"]="锁灵链装备礼盒",
    ["suolongjuecanye"]="锁龙诀残页",
    ["suotianlongdicanye"]="锁天笼地残页",
    ["suoyoushuji1"]="所有书籍",
    ["suqinbeijiancanye"]="苏秦背剑残页",
    ["swalGlyphReturcanye"]="燕字回时残页",
    ["swalTailGrazStreamcanye"]="燕尾点水残页",
    ["swalVanish1"]="燕不留痕残篇之一",
    ["swalVanish2"]="燕不留痕残篇之二",
    ["swalVanish3"]="燕不留痕残篇之三",
    ["swalVanish4"]="燕不留痕残篇之四",
    ["swalVanish5"]="燕不留痕残篇之五",
    ["swalVanishbox1"]="燕不留痕",
    ["swordToppleMountaincanye"]="剑拔山河残页",
    ["sydundifu5"]="遁地符(5张)",
    ["syfenshenfu5"]="分身符(5张)",
    ["syiteams01"]="杜康酒",
    ["syiteams02"]="木土康酒",
    ["syiteams03"]="枣木",
    ["syiteams04"]="一堆枣子",
    ["syiteams05"]="香辣土法烧鸡",
    ["syiteams06"]="杜鹃花",
    ["syiteams07"]="锦衣",
    ["syiteams08"]="一堆狼牙",
    ["szjdj1"]="鲜花",
    ["szjdj2"]="信笺",
    ["szjdj3"]="牢房钥匙",
    ["szjdj4"]="杜鹃花",
    ["szjdj5"]="干枯的花朵",
    ["szjnote1"]="灵照经注",
    ["taijizhengangcanye"]="太极真罡残页",
    ["taisuicanye"]="太岁残页",
    ["taisuimiji"]="太岁秘籍",
    ["taixuangongmiji"]="太玄经秘籍",
    ["tangbook1"]="唐门秘术新解",
    ["tangmen1"]="唐门低级残页",
    ["tangmen2"]="唐门中级残页",
    ["tangmen3"]="唐门高级残页",
    ["tangmen4"]="唐门顶级残页",
    ["tangmen5"]="唐门顶级残页",
    ["tangmen6"]="唐门中级残页",
    ["tangmen7"]="唐门高级残页",
    ["tangmenwupin1"]="破气针",
    ["tangmenwupin2"]="无形镖",
    ["tangmenxinwu"]="千机",
    ["tangrendaoju1"]="双凤齐飞",
    ["tangyuan2019"]="一碗汤圆",
    ["tanhuamiji"]="探花秘籍",
    ["tanhuamiji1"]="月特惠(探花秘籍)",
    ["taohuadao1"]="蓬莱岛低级残页",
    ["taohuadao2"]="蓬莱岛中级残页",
    ["taohuadao3"]="蓬莱岛高级残页",
    ["taohuadao4"]="蓬莱岛顶级残页",
    ["taohuadao5"]="蓬莱岛顶级残页",
    ["taohuadao6"]="蓬莱岛中级残页",
    ["taohuadao7"]="蓬莱岛高级残页",
    ["taohuadaoxinwu"]="桃凝",
    ["taohuadaoyuetehui"]="蓬莱岛(月特惠)",
    ["taohuafeiwucanye"]="桃花飞舞残页",
    ["taohuawupin1"]="桃花酿",
    ["taohuawupin2"]="五行诀",
    ["taptap2gift"]="TapTap两周年礼",
    ["taptapceshi1"]="江湖两周年tap专属礼",
    ["taqingfood1"]="踏青美食包",
    ["taqingwine1"]="踏青小酒囊",
    ["tehui10yue001"]="月特惠(落月山庄)",
    ["tehui10yue002"]="月特惠(蓬莱岛)",
    ["tehui11yue001"]="月特惠(武当派)",
    ["tehui11yue002"]="月特惠(华山)",
    ["tehui11yue003"]="月特惠(峨眉派)",
    ["tehui9yue001"]="月特惠(财神帮)",
    ["tehui9yue002"]="月特惠(虚渺宫)",
    ["tehui9yue003"]="月特惠(问情宫)",
    ["tehui9yue004"]="月特惠(全真教)",
    ["tehuimask001"]="月特惠(东岛主)",
    ["tehuimask002"]="月特惠(洪老帮主)",
    ["tehuiwugong001"]="小夜叉棍法(特惠)",
    ["tehuiwugong002"]="五行拳(特惠)",
    ["tehuiwugong003"]="七杀刀法(特惠)",
    ["temperReservcanye"]="藏器固劲残页",
    ["teshutanxiang1"]="特殊檀香宝箱",
    ["testitem"]="测试物品",
    ["testitem2"]="测试物品2",
    ["tezhitanxaingbox1"]="特制檀香宝箱",
    ["tezhitanxaingbox2"]="特制檀香盒",
    ["thunderAttackcanye"]="雷声贯耳残页",
    ["tiancandiquecanye"]="天残地缺残页",
    ["tiancanmiji"]="天残秘籍",
    ["tiancantuifa"]="天残腿法",
    ["tiancantuifa1"]="天残腿法残篇之一",
    ["tiancantuifa2"]="天残腿法残篇之二",
    ["tiancantuifa3"]="天残腿法残篇之三",
    ["tiancantuifa4"]="天残腿法残篇之四",
    ["tiancantuifa5"]="天残腿法残篇之五",
    ["tiancantuifamj"]="天残腿法秘籍",
    ["tianchan001"]="萝卜",
    ["tianchan002"]="青菜",
    ["tianchan003"]="土豆",
    ["tiandirenmocanye"]="天地人魔残页",
    ["tiandironglucanye"]="天地熔炉残页",
    ["tianditongrencanye"]="天地同仁残页",
    ["tiandiwuzhuancanye"]="天地五转残页",
    ["tiangongshi1"]="天工石",
    ["tiangongshi5s"]="天工石（5颗）",
    ["tianhuojianglincanye"]="天火降临残页",
    ["tianjiling001"]="天机令",
    ["tianjiling002"]="地机令",
    ["tianjingmen1"]="天竞门低级残页",
    ["tianjingmen2"]="天竞门中级残页",
    ["tianjingmen3"]="天竞门高级残页",
    ["tianjingmen4"]="天竞门顶级残页",
    ["tianjingmen5"]="天竞门中级残页",
    ["tianjingmen6"]="天竞门高级残页",
    ["tianjingmen7"]="天竞门顶级残页",
    ["tianjingmenxinwu"]="百流鉴",
    ["tianjingmenyuetehui"]="月特惠（天竞门）",
    ["tianleipo1"]="天雷破",
    ["tianleipo2"]="天雷破残篇之一",
    ["tianleipo3"]="天雷破残篇之二",
    ["tianleipo4"]="天雷破残篇之三",
    ["tianleiyijicanye"]="天雷一击残页",
    ["tianlongchangong1"]="天龙禅功残篇之一",
    ["tianlongchangong2"]="天龙禅功残篇之二",
    ["tianlongchangong3"]="天龙禅功残篇之三",
    ["tianlongchangong4"]="天龙禅功残篇之四",
    ["tianlongchangong5"]="天龙禅功残篇之五",
    ["tianlongsiyuetehui"]="天龙寺(月特惠)",
    ["tianlongwupin1"]="碧玉蒲团",
    ["tianlongwupin2"]="天竺檀香",
    ["tianluodiwangcanye"]="天网恢恢残页",
    ["tianmaxingkongcanye"]="天马行空残页",
    ["tianmingzaiwocanye"]="天命在我残页",
    ["tianmojieticanye"]="天魔解体残页",
    ["tianmozhi1"]="天魔指残篇之一",
    ["tianmozhi2"]="天魔指残篇之二",
    ["tianmozhi3"]="天魔指残篇之三",
    ["tianmozhi4"]="天魔指残篇之四",
    ["tianmozhi5"]="天魔指残篇之五",
    ["tiannvsanhuashou"]="天女散花手",
    ["tiannvsanhuashou1"]="天女散花手残篇之一",
    ["tiannvsanhuashou2"]="天女散花手残篇之二",
    ["tiannvsanhuashou3"]="天女散花手残篇之三",
    ["tianshan1"]="虚渺宫低级残页",
    ["tianshan2"]="虚渺宫中级残页",
    ["tianshan3"]="虚渺宫高级残页",
    ["tianshan4"]="虚渺宫顶级残页",
    ["tianshan5"]="虚渺宫顶级残页",
    ["tianshanwupin1"]="心斋御虚功",
    ["tianshanwupin2"]="天玄独尊功",
    ["tianshanxinwu"]="灵鹫",
    ["tianshendaoxuancanye"]="天绅倒悬残页",
    ["tianshifucanye"]="天师符残页",
    ["tianwangbuxinzhenfa"]="阎罗刺魂针法",
    ["tianwangbuxinzhenfa1"]="阎罗刺魂针法残篇之一",
    ["tianwangbuxinzhenfa2"]="阎罗刺魂针法残篇之二",
    ["tianwangbuxinzhenfa3"]="阎罗刺魂针法残篇之三",
    ["tianwangbuxinzhenfa4"]="阎罗刺魂针法残篇之四",
    ["tianwangbuxinzhenfa5"]="阎罗刺魂针法残篇之五",
    ["tianwangbuxinzhenfabox1"]="神衣织云密藏",
    ["tianxiangyulu1"]="天香玉露",
    ["tianxiawugoucanye"]="天下无忧残页",
    ["tianyanxinjing1"]="天衍心经残篇之一",
    ["tianyanxinjing2"]="天衍心经残篇之二",
    ["tianyanxinjing3"]="天衍心经残篇之三",
    ["tianyanxinjing4"]="天衍心经残篇之四",
    ["tianyanxinjing5"]="天衍心经残篇之五",
    ["tianyanxinjingbox1"]="天衍心经",
    ["tie100"]="寒铁",
    ["tie101"]="夜明珠",
    ["tie102"]="千年神木",
    ["tie103"]="海底金母",
    ["tie104"]="寒丝羽竹",
    ["tie105"]="废铁",
    ["tie106"]="补天石",
    ["tie107"]="宝箱",
    ["tie108"]="宝箱",
    ["tie109"]="宝箱",
    ["tie110"]="银宝箱",
    ["tie111"]="金宝箱",
    ["tie112"]="失窃的包裹",
    ["tie113"]="江湖礼包",
    ["tie114"]="名士礼盒",
    ["tie115"]="失窃的包裹",
    ["tie116"]="失窃的包裹",
    ["tie117"]="虎威山寨宝箱",
    ["tie118"]="虎威山寨宝箱",
    ["tie119"]="虎威山寨宝箱",
    ["tie120"]="急公好义宝箱",
    ["tie121"]="急公好义宝箱",
    ["tie122"]="急公好义宝箱",
    ["tie123"]="大慈恩寺宝箱",
    ["tieshankaocanye"]="贴山靠残页",
    ["tiexueshijian"]="铁血誓剑",
    ["tiexueshijian1"]="铁血誓剑残篇之一",
    ["tiexueshijian2"]="铁血誓剑残篇之二",
    ["tiexueshijian3"]="铁血誓剑残篇之三",
    ["tiexueshijian4"]="铁血誓剑残篇之四",
    ["tiexueshijian5"]="铁血誓剑残篇之五",
    ["tiexueshijianlihe"]="铁血誓剑礼盒",
    ["tiezhang1"]="伏龙山低级残页",
    ["tiezhang2"]="伏龙山中级残页",
    ["tiezhang3"]="伏龙山高级残页",
    ["tiezhang4"]="伏龙山顶级残页",
    ["tiezhang5"]="伏龙山低级残页",
    ["tiezhang6"]="伏龙山中级残页",
    ["tiezhang7"]="伏龙山高级残页",
    ["tiezhangbangyuetehui"]="伏龙山(月特惠)",
    ["tiezhangwupin1"]="玄铁斧",
    ["tiezhangwupin2"]="伏龙令",
    ["tiezhangxinwu"]="铁啸",
    ["tiezhuasuohoucanye"]="铁爪锁喉残页",
    ["tingfengjing"]="听风经",
    ["tingfengjing1"]="听风经残篇之一",
    ["tingfengjing2"]="听风经残篇之二",
    ["tingfengjing3"]="听风经残篇之三",
    ["tingyuan001"]="湖心亭",
    ["tiyunzongcanye"]="借岳步云残页",
    ["tlyaos"]="木箱钥匙",
    ["tonglixieqicanye"]="同力协契残页",
    ["toulianghuanzhucanye"]="偷梁换柱残页",
    ["toutianhuanricanye"]="偷天换日残页",
    ["toweringTurbidWavecanye"]="浊浪滔天残页",
    ["truenamegift1"]="实名认证礼",
    ["tsbian1"]="秋意鞭",
    ["tsdao1"]="夜沉刀",
    ["tsdao2"]="横刀",
    ["tsdao3"]="白羽刀",
    ["tsdao4"]="春渐刀",
    ["tsgun1"]="黑齿棒",
    ["tsgun2"]="追风棍",
    ["tsgun3"]="伽蓝棍",
    ["tsjian1"]="天弓剑",
    ["tsjian2"]="知为剑",
    ["tsjian3"]="折柳剑",
    ["tsjian4"]="金乌剑",
    ["tsshoe1"]="神行靴",
    ["tudi01"]="土地",
    ["tz01001"]="染血的僧服",
    ["tz01002"]="海鲸腰牌",
    ["tz01003"]="发簪",
    ["tz03001"]="重光令牌",
    ["tz03002"]="灵解散",
    ["tz03003"]="避毒散",
    ["tzbox01001"]="沙弥的谢礼",
    ["tzbox01002"]="真参的谢礼",
    ["tzbox01003"]="真悟的谢礼",
    ["tzbox01004"]="沙弥的助礼",
    ["tzbox01005"]="真参的助礼",
    ["tzbox01006"]="真悟的助礼",
    ["tzbox02001"]="初识迷山匣",
    ["tzbox02002"]="再入迷山盒",
    ["tzbox02003"]="又探迷山箱",
    ["tzbox02004"]="迷山真凶匣",
    ["tzbox02005"]="迷山真凶盒",
    ["tzbox02006"]="迷山真凶箱",
    ["tzbox03001"]="信玄的谢礼",
    ["tzbox03002"]="沙千里的谢礼",
    ["tzbox03003"]="丁红蝶的谢礼",
    ["tzbox03004"]="信玄的助礼",
    ["tzbox03005"]="沙千里的助礼",
    ["tzbox03006"]="丁红蝶的助礼",
    ["tzhdbox01001"]="简朴的包裹",
    ["tzhdbox02001"]="茱萸礼盒",
    ["tzhddj0201"]="金丝菊",
    ["tzhddj0202"]="桃花菊",
    ["tzhddj0203"]="木香菊",
    ["tzhddj0204"]="干净的金丝菊",
    ["tzhddj0205"]="干净的桃花菊",
    ["tzhddj0206"]="干净的木香菊",
    ["tzhddj0301"]="响箭",
    ["tzhddj0401"]="安泰酒",
    ["tzhddj0402"]="庆福坊糖糕",
    ["tzhddj0403"]="花鸟册",
    ["tzhddj0404"]="鸿富烧鸡",
    ["tzhddj0405"]="大花灯",
    ["tzhddj0406"]="转鹭灯",
    ["tzhddj0407"]="鲤鱼灯",
    ["tzhddj0408"]="兔子灯",
    ["tzhddj0409"]="梅花灯",
    ["tzhddj0410"]="轻纱",
    ["tzhddj0411"]="长明烛",
    ["tzhddj0501"]="鸡蛋",
    ["tzhddj0502"]="一瓢鸡食",
    ["tzhddj0503"]="春分礼盒",
    ["tzhddj0504"]="上乘鸡蛋",
    ["tzhddj0505"]="苋菜",
    ["tzhddj0506"]="蕨菜",
    ["tzhddj0507"]="水芹",
    ["tzmopupbox01"]="破旧的袋子",
    ["tzmopupbox02"]="简陋的袋子",
    ["tzmopupbox03"]="简朴的匣子",
    ["tzmopupbox04"]="普通的匣子",
    ["tzmopupbox05"]="雅致的礼匣",
    ["tzmopupbox06"]="精致的礼匣",
    ["tzn01001"]="古寺拜帖其二",
    ["tzn01002"]="古寺拜帖其三",
    ["tzn01003"]="古寺拜帖其四",
    ["tzn01004"]="古寺拜帖其五",
    ["tzn01005"]="古寺拜帖其六",
    ["tzn01006"]="古寺拜帖其七",
    ["tzn01007"]="古寺拜帖其八",
    ["tzn01008"]="古寺拜帖其九",
    ["tzn02001"]="迷山残图其二",
    ["tzn02002"]="迷山残图其三",
    ["tzn02003"]="迷山残图其四",
    ["tzn02004"]="迷山残图其五",
    ["tzn02005"]="迷山残图其六",
    ["tzn02006"]="迷山残图其七",
    ["tzn02007"]="迷山残图其八",
    ["tzn02008"]="迷山残图其九",
    ["tzn03001"]="重光信物其二",
    ["tzn03002"]="重光信物其三",
    ["tzn03003"]="重光信物其四",
    ["tzn03004"]="重光信物其五",
    ["tzn03005"]="重光信物其六",
    ["tzn03006"]="重光信物其七",
    ["tzn03007"]="重光信物其八",
    ["tzn03008"]="重光信物其九",
    ["tzzqrwwp01"]="追月牌",
    ["tzzqrwwp02"]="桂花板栗糕",
    ["tzzqrwwp05"]="椰奶月饼",
    ["tzzqrwwp06"]="蛋黄月饼",
    ["tzzqrwwp07"]="火腿月饼",
    ["tzzqrwwp08"]="葱包桧",
    ["tzzqrwwp09"]="西湖藕粉",
    ["tzzqrwwp10"]="麻球",
    ["unstoppableforcecanye"]="势不可遏残页",
    ["vastBlade1"]="溟涨刀法残篇之一",
    ["vastBlade2"]="溟涨刀法残篇之二",
    ["vastBlade3"]="溟涨刀法残篇之三",
    ["vastBlade4"]="溟涨刀法残篇之四",
    ["vastBlade5"]="溟涨刀法残篇之五",
    ["vastBladebox"]="溟涨刀法",
    ["vitalEmbercanye"]="血焰馈元残页",
    ["volume_2"]="声震武林卷",
    ["volume_3"]="柳玄风卷(上)",
    ["volume_4"]="柳玄风卷(下)",
    ["volume_5"]="章作之卷",
    ["volume_6"]="折掌镇海卷",
    ["volume_7"]="藏锋破阵卷",
    ["vote2eq01"]="风月无边",
    ["vote2item1"]="冰糖团子",
    ["vote2item2"]="永夜羹",
    ["vote2item3"]="桃夭糕",
    ["vote2thanks1"]="卡米尔的答谢",
    ["vote2thanks2"]="沐临烟的答谢",
    ["vote2thanks3"]="凌云的答谢",
    ["vote2thanks4"]="凌云的赠礼",
    ["vote3thanks1"]="丁香的答谢",
    ["vote3thanks2"]="丁香的馈赠",
    ["vote3thanks3"]="惊鸿燕的答谢",
    ["vote3thanks4"]="段潇的答谢",
    ["vote3thanks5"]="段潇的馈赠",
    ["vote4daxiebox1"]="黑商的答谢",
    ["vote4daxiebox2"]="秋月的答谢",
    ["vote4daxiebox3"]="白剑枫的答谢",
    ["vote4daxiebox4"]="白剑枫的答谢",
    ["vote4npcxing01"]="秋月的书信",
    ["vote4npcxing02"]="湿漉漉的书信",
    ["voteaward1"]="投票回执",
    ["voteitem1"]="江湖风云令",
    ["voteitem2"]="江湖扬名令",
    ["voteitem3"]="平遥公主手札",
    ["voteitem4"]="江湖风云令(10个)",
    ["voteitem5"]="戎装公主手札",
    ["voteitem6"]="蒙古郡主手札",
    ["voteitem7"]="狄水清手札",
    ["voteitem8"]="五柳先生手札",
    ["voteitem9"]="张教主手札",
    ["votethanks1"]="黑市商人的答谢",
    ["votethanks2"]="丁红蝶的答谢",
    ["votethanks3"]="章作之的答谢",
    ["votethanks4"]="丁掌门的馈赠",
    ["wabaoduancai"]="锻造礼包",
    ["wabaojiangli1"]="百年人参",
    ["wabaojiangli2"]="陈年黄酒",
    ["wabaojiangli3"]="江湖杂记",
    ["wabaojiangli4"]="善恶令",
    ["wabaojiangli5"]="道具5",
    ["waiguan0"]="普通挂饰",
    ["waiguan1"]="藤木坠",
    ["waiguan10"]="逍遥扇",
    ["waiguan11"]="酣畅酒壶",
    ["waiguan12"]="玉韵青笛",
    ["waiguan13"]="珠玑笔",
    ["waiguan14"]="对牛弹琴",
    ["waiguan15"]="鎏金龙牌",
    ["waiguan16"]="幻花吊坠",
    ["waiguan17"]="飞火·满江红",
    ["waiguan18"]="牛郎挂饰",
    ["waiguan19"]="织女挂饰",
    ["waiguan2"]="竹编斗笠",
    ["waiguan20"]="八卦盘",
    ["waiguan21"]="威虎指",
    ["waiguan22"]="白罴吊坠",
    ["waiguan23"]="壶觞",
    ["waiguan24"]="踏风符",
    ["waiguan25"]="吞云",
    ["waiguan26"]="海笛",
    ["waiguan27"]="演武-斩将",
    ["waiguan28"]="演武-魁元",
    ["waiguan29"]="演武-问鼎",
    ["waiguan3"]="铁手环",
    ["waiguan30"]="演武-片玉",
    ["waiguan31"]="演武-逐鹿",
    ["waiguan32"]="演武-折桂",
    ["waiguan33"]="灵蛇傩面",
    ["waiguan34"]="金刚恫面",
    ["waiguan35"]="北冥玄面",
    ["waiguan36"]="撼山腕",
    ["waiguan37"]="辰灵-云螭",
    ["waiguan38"]="卯灵-月精",
    ["waiguan39"]="戌灵-乌龙",
    ["waiguan4"]="银带钩",
    ["waiguan40"]="巳灵-玉京子",
    ["waiguan41"]="未灵-胡髯郎",
    ["waiguan42"]="子灵-社君",
    ["waiguan43"]="亥灵-乌金",
    ["waiguan44"]="酉灵-司晨",
    ["waiguan45"]="寅灵-山君",
    ["waiguan46"]="申灵-王孙",
    ["waiguan47"]="午灵-追风",
    ["waiguan48"]="丑灵-八百里",
    ["waiguan49"]="缚魂铃",
    ["waiguan5"]="同心结",
    ["waiguan6"]="丝绸腕带",
    ["waiguan7"]="春晓披风",
    ["waiguan8"]="黄铜铃铛",
    ["waiguan9"]="浮云伞",
    ["wangchuanjiu1"]="忘川酒",
    ["wanghunguizhuacanye"]="亡魂鬼爪残页",
    ["wangshenggong"]="往生功",
    ["wangshenggong1"]="往生功残篇之一",
    ["wangshenggong2"]="往生功残篇之二",
    ["wangshenggong3"]="往生功残篇之三",
    ["wangshenggong4"]="往生功残篇之四",
    ["wangshenggong5"]="往生功残篇之五",
    ["wangshengjilecanye"]="往生极乐残页",
    ["wangshengjilemiji"]="往生极乐秘籍",
    ["wangweideshuxiang1"]="王维的书箱",
    ["wannianlingzhi"]="万年灵芝",
    ["wannianxuelian"]="万年雪莲",
    ["wanxiangcanye"]="万象残页",
    ["warHardEverywherecanye"]="鏖战十方残页",
    ["waveCrashingSandcanye"]="大浪淘沙残页",
    ["wcgbooks"]="文昌阁藏书箱",
    ["weibieeryicanye"]="惟别而已残页",
    ["weiwoduzuncanye"]="唯我独尊残页",
    ["weixingift1"]="微信端午礼",
    ["wenrouyijiancanye"]="温柔一剑残页",
    ["whistlingMelodycanye"]="灵化妙韵残页",
    ["widespreadFogcanye"]="障目符残页",
    ["winByWeakcanye"]="以弱制强残页",
    ["windBreathcanye"]="风息残页",
    ["windqicloudyongcanye"]="风起云涌残页",
    ["windsShiningBladecanye"]="气行剑芒残页",
    ["wjgift1"]="热心问卷礼",
    ["wjgift2"]="江湖问卷礼",
    ["wjldj1"]="钱袋",
    ["wjldj2"]="络云香",
    ["wlbgg250note"]="五郎八卦棍秘录",
    ["wlbggjinjiebox"]="五郎八卦棍谱录",
    ["wldhdj1"]="钱袋",
    ["wldhdj2"]="请帖",
    ["wldhdj3"]="信",
    ["wooden001"]="永久木人",
    ["wpshowgift1"]="神兵礼盒",
    ["writeaward001"]="江湖崇文礼",
    ["wuchenguo1"]="无尘果",
    ["wudang1"]="武当派低级残页",
    ["wudang2"]="武当派中级残页",
    ["wudang3"]="武当派高级残页",
    ["wudang4"]="武当派顶级残页",
    ["wudang5"]="武当派高级残页",
    ["wudang6"]="武当派顶级残页",
    ["wudangpaiyuetehui"]="武当派(月特惠)",
    ["wudangwupin1"]="天仙洞衣",
    ["wudangwupin2"]="真武剑",
    ["wudangxinwu"]="无极",
    ["wudu1"]="万灵谷低级残页",
    ["wudu2"]="万灵谷中级残页",
    ["wudu3"]="万灵谷高级残页",
    ["wudu4"]="万灵谷顶级残页",
    ["wudu5"]="万灵谷中级残页",
    ["wudu6"]="万灵谷高级残页",
    ["wudubag1"]="万灵锦囊",
    ["wudubooks1"]="五仙书心得",
    ["wuduwupin1"]="粹毒缠",
    ["wuduwupin2"]="粹毒刺",
    ["wuduxinwu"]="五仙",
    ["wufangwudicanye"]="五方五帝残页",
    ["wuhenjin1"]="无痕劲残篇之一",
    ["wuhenjin2"]="无痕劲残篇之二",
    ["wuhenjin3"]="无痕劲残篇之三",
    ["wuhenjin4"]="无痕劲残篇之四",
    ["wuhenjinbox"]="月特惠(无痕劲)",
    ["wuhenjinbox2"]="无痕劲",
    ["wuhenzhifengcanye"]="无痕之风残页",
    ["wuhenzhifengcanyebox1"]="无痕之风残页宝箱",
    ["wujiancanye"]="无剑残页",
    ["wulangbaguagun1"]="五郎八卦棍残篇之一",
    ["wulangbaguagun2"]="五郎八卦棍残篇之二",
    ["wulangbaguagun3"]="五郎八卦棍残篇之三",
    ["wulangbaguagun4"]="五郎八卦棍残篇之四",
    ["wulangbaguagun5"]="五郎八卦棍残篇之五",
    ["wulangbaguagunbox1"]="五郎八卦棍",
    ["wuliangxuecanye"]="无量血残页",
    ["wulinmengitem01"]="云中雀",
    ["wulinmengitem02"]="云中粟",
    ["wulinyiwenlu"]="武林轶闻录",
    ["wuluoqingyancanye"]="月胧轻纱残页",
    ["wumuyishumiji"]="武穆遗书秘籍",
    ["wuqingyoucanye"]="无情游残页",
    ["wushihuowangcanye"]="无时或忘残页",
    ["wuxiangmiji"]="无相秘籍",
    ["wuxinghuanyingcanye"]="无形幻影残页",
    ["wuxingquan1"]="五行拳",
    ["wuxingquan2"]="五行拳残篇之一",
    ["wuxingquan3"]="五行拳残篇之二",
    ["wuxingquan4"]="五行拳残篇之三",
    ["wuxingquan5"]="五行拳残篇之四",
    ["wuxingwuxiangcanye"]="无形无相残页",
    ["wuxubox1"]="戊戌宝箱",
    ["wuxudaofa"]="戊戌刀法",
    ["wuxudaofa1"]="戊戌刀法残篇之一",
    ["wuxudaofa2"]="戊戌刀法残篇之二",
    ["wuxudaofa3"]="戊戌刀法残篇之三",
    ["wuxudaofa4"]="戊戌刀法残篇之四",
    ["wuxumiji"]="戊戌秘籍",
    ["wuyucanye"]="雨雾残页",
    ["wuyuefudai1"]="五月福袋",
    ["wuzhidaocanye"]="五指刀残页",
    ["wuzuoshumiji"]="仵作术秘籍",
    ["wwbooks1"]="王维的枕边书",
    ["wx2yeargift1"]="关注周年礼",
    ["wxdfnote1"]="戊戌随笔",
    ["wxmeiridatigift1"]="江湖问道礼",
    ["wxmrgift1"]="关注每日礼",
    ["wxtranstwxplus"]="妙法秘录",
    ["x7gift01"]="小七畅玩礼",
    ["xcjiaju001"]="红苑锦鲤垫",
    ["xcjiaju002"]="碧禧麒麟",
    ["xhj"]="药酒",
    ["xiakedujiali1"]="侠客独家礼（一）",
    ["xiakedujiali2"]="侠客独家礼（二）",
    ["xiakedujiali3"]="侠客独家礼（三）",
    ["xiakedujiali4"]="侠客独家礼（四）",
    ["xiandan"]="仙丹",
    ["xianfazhiren"]="先发制人",
    ["xiangl001"]="子夜歌",
    ["xianglu001"]="香炉",
    ["xiangmashu1"]="相马术残篇",
    ["xiangmashumiji"]="相马术秘籍",
    ["xiangmianshumiji"]="相面术秘籍",
    ["xiangmozhangfa"]="镇恶杖法",
    ["xiangmozhangfa1"]="镇恶杖法残篇之一",
    ["xiangmozhangfa2"]="镇恶杖法残篇之二",
    ["xiangmozhangfa3"]="镇恶杖法残篇之三",
    ["xiangmozhangfa4"]="镇恶杖法残篇之四",
    ["xiangmozhangfa5"]="镇恶杖法残篇之五",
    ["xiangtan"]="香炭",
    ["xianrou"]="鲜肉",
    ["xianshilibao"]="限时礼包",
    ["xianshilibaoleiji1"]="武林秘传（二）",
    ["xianshilibaoleiji11"]="武学秘典（二）",
    ["xianshilibaoleiji12"]="武学秘典（三）",
    ["xianshilibaoleiji13"]="武学秘典（四）",
    ["xianshilibaoleiji14"]="武学秘典（五）",
    ["xianshilibaoleiji2"]="武林秘传（三）",
    ["xianshilibaoleiji21"]="武密典籍（二）",
    ["xianshilibaoleiji22"]="武密典籍（三）",
    ["xianshilibaoleiji23"]="武密典籍（四）",
    ["xianshilibaoleiji24"]="武密典籍（五）",
    ["xianshilibaoleiji3"]="武林秘传（四）",
    ["xianshilibaoleiji4"]="武林秘传（五）",
    ["xiantiandan"]="先天丹",
    ["xiantianzhiqicanye"]="先天之气残页",
    ["xianwaizhiyincanye"]="弦外之音残页",
    ["xianxunrou"]="咸熏肉",
    ["xianyindaofa1"]="弦音刀法",
    ["xianyouzaiercanye"]="弦犹在耳残页",
    ["xianyouzaiermiji"]="弦犹在耳秘籍",
    ["xiaogushacanye"]="销骨煞残页",
    ["xiaogushacanyebox1"]="销骨煞残页宝箱",
    ["xiaogushacanyebox2"]="销骨煞残页礼盒",
    ["xiaolifeidao"]="探花飞刀",
    ["xiaolifeidao1"]="探花飞刀残篇之一",
    ["xiaolifeidao2"]="探花飞刀残篇之二",
    ["xiaolifeidao3"]="探花飞刀残篇之三",
    ["xiaolifeidao4"]="探花飞刀残篇之四",
    ["xiaolifeidao5"]="探花飞刀残篇之五",
    ["xiaomicanye"]="消弭残页",
    ["xiaoquanquancanye"]="小拳拳残页",
    ["xiaoyaowuxiangjian1"]="逍遥无相剑",
    ["xiaoyaoyiguncanye"]="一棍逍遥残页",
    ["xiaozaicanye"]="消灾残页",
    ["xiaozhoutiancanye"]="小周天残页",
    ["xiaozixiansuncanye"]="孝子贤孙残页",
    ["xiayingjiuxiaocanye"]="霞盈九霄残页",
    ["xie100"]="粗布鞋",
    ["xie101"]="布鞋",
    ["xie102"]="厚布鞋",
    ["xie103"]="麻布鞋",
    ["xie104"]="绫罗鞋",
    ["xie105"]="狼皮靴",
    ["xie106"]="登云靴",
    ["xie107"]="僧履",
    ["xie108"]="锦鞋",
    ["xie109"]="缎鞋",
    ["xie110"]="麻鞋",
    ["xie111"]="云纹履",
    ["xie112"]="煮酒靴",
    ["xiezi001"]="少年游",
    ["xiguerchuicanye"]="析骨而炊残页",
    ["xikuangyijuan1"]="西狂遗卷残篇之一",
    ["xikuangyijuan2"]="西狂遗卷残篇之二",
    ["xikuangyijuan3"]="西狂遗卷残篇之三",
    ["xikuangyijuan4"]="西狂遗卷残篇之四",
    ["xikuangyijuan5"]="西狂遗卷残篇之五",
    ["xin100"]="朱帆的信",
    ["xin101"]="李先生的信",
    ["xin102"]="秋月的信",
    ["xin103"]="妙真的信",
    ["xin104"]="汪恒的信",
    ["xin105"]="茶博士的信",
    ["xin106"]="王厨子的信",
    ["xin107"]="王铁牛的信",
    ["xin108"]="李忠的信",
    ["xin109"]="老渔翁的信",
    ["xin110"]="严石楼的信",
    ["xin111"]="李二牛的信",
    ["xin112"]="钟石头的信",
    ["xin113"]="李麻子的信",
    ["xin114"]="王小二的信",
    ["xin115"]="李四的信",
    ["xin116"]="青云的信",
    ["xin117"]="荀书的信",
    ["xin118"]="汪云的信",
    ["xin119"]="沈运昌的信",
    ["xin120"]="王绝的信",
    ["xin121"]="鲍通明的信",
    ["xin122"]="店小二的信",
    ["xin123"]="李通玄的信",
    ["xin124"]="莫子悠的信",
    ["xin125"]="薛子叹的信",
    ["xin126"]="武器店老板的信",
    ["xin127"]="穆守财的信",
    ["xin128"]="秦方好的信",
    ["xin129"]="仇好石的信",
    ["xin130"]="杨万萧的信",
    ["xin131"]="笑莫问的信",
    ["xin132"]="何员外的信",
    ["xin133"]="韩一枫的信",
    ["xin134"]="船夫的信",
    ["xin135"]="大汉的信",
    ["xin136"]="江耀亭的信",
    ["xin137"]="店小二的信",
    ["xin138"]="云奇的信",
    ["xin139"]="李长生的信",
    ["xin140"]="罗枫的信",
    ["xin141"]="智远的信",
    ["xin142"]="觉寂的信",
    ["xin143"]="觉欲的信",
    ["xin144"]="觉志的信",
    ["xin145"]="慧觉禅师的信",
    ["xin146"]="慧相禅师的信",
    ["xin147"]="赵良栋的信",
    ["xin148"]="王公子的信",
    ["xin149"]="李友贤的信",
    ["xin150"]="谢文韵的信",
    ["xin151"]="司马瑞的信",
    ["xin152"]="刘远的信",
    ["xin153"]="颜奇的信",
    ["xin154"]="吕一山的信",
    ["xin155"]="宋思明的信",
    ["xin156"]="魏思明的信",
    ["xin157"]="库昆峰的信",
    ["xin158"]="赏温书的信",
    ["xin159"]="王迩的信",
    ["xin160"]="张三的信",
    ["xin161"]="王不谓的信",
    ["xin162"]="唐不离的信",
    ["xin163"]="唐西的信",
    ["xin164"]="唐啼的信",
    ["xin165"]="闵爽的信",
    ["xin166"]="柳柔的信",
    ["xin167"]="谢依依的信",
    ["xin168"]="茶博士的信",
    ["xin169"]="吴学究的信",
    ["xin170"]="李青峰的信",
    ["xin171"]="马老板的信",
    ["xin172"]="顾清流的信",
    ["xin173"]="齐志明的信",
    ["xin174"]="李先生的信",
    ["xin175"]="潘成达的信",
    ["xin176"]="洪血衣的信",
    ["xin177"]="白髯老者的信",
    ["xin178"]="任千山的信",
    ["xin179"]="李安的信",
    ["xin180"]="李大妈的信",
    ["xin181"]="王大妈的信",
    ["xin182"]="素雪凝的信",
    ["xin183"]="真如的信",
    ["xin184"]="真言的信",
    ["xin185"]="真慧的信",
    ["xin186"]="白眉大师的信",
    ["xin187"]="宋思量的信",
    ["xin188"]="赵影瞻的信",
    ["xin189"]="卫影棋的信",
    ["xin190"]="葛影月的信",
    ["xin191"]="段天遐的信",
    ["xin192"]="菊剑的信",
    ["xin193"]="兰剑的信",
    ["xin194"]="竹剑的信",
    ["xin195"]="梅剑的信",
    ["xinbawangqiangfa"]="霸王枪法",
    ["xinbawangqiangfa1"]="霸王枪法残篇之一",
    ["xinbawangqiangfa2"]="霸王枪法残篇之二",
    ["xinbawangqiangfa3"]="霸王枪法残篇之三",
    ["xinbawangqiangfa4"]="霸王枪法残篇之四",
    ["xinbawangqiangfa5"]="霸王枪法残篇之五",
    ["xinchunfudai1"]="新春福袋",
    ["xinchunhongbao1"]="新春红包",
    ["xinchunmeishibao1"]="新春美食包",
    ["xinchunweixinli1"]="新春微信礼",
    ["xinfudai1"]="江湖结缘福袋",
    ["xinfudai2"]="江湖群英福袋",
    ["xinfudai3"]="岁末福袋",
    ["xinggongsan"]="行功散",
    ["xingguangdiandiancanye"]="星光点点残页",
    ["xingjiangjiumucanye"]="行将就木残页",
    ["xingshenwanbuchang1"]="醒身丸补偿礼包",
    ["xingxiu1"]="天狼教低级残页",
    ["xingxiu2"]="天狼教中级残页",
    ["xingxiu3"]="天狼教高级残页",
    ["xingxiu4"]="天狼教顶级残页",
    ["xingxiu5"]="天狼教中级残页",
    ["xingxiu6"]="天狼教顶级残页",
    ["xingxiu7"]="天狼教高级残页",
    ["xingxiuwupin1"]="谀词集",
    ["xingxiuwupin2"]="神木王鼎",
    ["xingxiuxinwu"]="摘星",
    ["xingyidouzhuancanye"]="星移斗转残页",
    ["xinmingyugong"]="天机诀",
    ["xinmingyugong1"]="天机诀残篇之一",
    ["xinmingyugong2"]="天机诀残篇之二",
    ["xinmingyugong3"]="天机诀残篇之三",
    ["xinmingyugong4"]="天机诀残篇之四",
    ["xinshoulibao1"]="新手礼包",
    ["xinwowumingcanye"]="心我无明残页",
    ["xinwu200_01"]="北落师门的折扇",
    ["xinwu200_02"]="十八的纯金算盘",
    ["xinwu200_03"]="何虚名的私藏品",
    ["xinwu200_04"]="王真一的天藏剑",
    ["xinwu200_05"]="天蚕的八步判官",
    ["xinwu200_06"]="柳如烟的相思绢",
    ["xinwu200_07"]="剑客的断刃残剑",
    ["xinwu200_08"]="肖老的千斤铁锤",
    ["xinwu200_09"]="唐长老的鬼娃娃",
    ["xinwu200_10"]="雨珊的鸳鸯纸鸢",
    ["xinwu200_11"]="“如来”的玉玺",
    ["xinwu200_12"]="秋珊灵的丹青图",
    ["xinwugongmidian"]="新武功秘典",
    ["xinxiujinnang"]="新秀锦囊",
    ["xinyantongcanye"]="心眼通残页",
    ["xinyantongmiji"]="心眼通秘籍",
    ["xinyilibao1"]="心意礼包",
    ["xinyuanyimacanye"]="心猿意马残页",
    ["xinzhaoshimiji"]="新招式秘籍",
    ["xinzhisuozhicanye"]="心之所至残页",
    ["xinzhongcicanye"]="心中刺残页",
    ["xionghuangjiu"]="雄黄酒",
    ["xiongnianequancanye"]="凶年恶犬残页",
    ["xiqieq1"]="木棒",
    ["xiqieq2"]="西子捧心",
    ["xiqieq3"]="冷月",
    ["xiqieq4"]="无心海棠",
    ["xiqieq5"]="定情",
    ["xiqieq6"]="断剑",
    ["xisuidan"]="洗髓丹",
    ["xisuidan01"]="臂力洗髓丹",
    ["xisuidan02"]="根骨洗髓丹",
    ["xisuidan03"]="身法洗髓丹",
    ["xisuidan04"]="悟性洗髓丹",
    ["xisuidan05"]="臂力洗髓丹(小)",
    ["xisuidan06"]="根骨洗髓丹(小)",
    ["xisuidan07"]="身法洗髓丹(小)",
    ["xisuidan08"]="悟性洗髓丹(小)",
    ["xisuitest1"]="洗髓匣",
    ["xiyanlingcanye"]="吸焰令残页",
    ["xiyanshui"]="洗颜水",
    ["xiyanshui1"]="洗颜水(1瓶)",
    ["xlfdbox"]="月特惠(探花飞刀)",
    ["xuan1"]="悬赏告示",
    ["xuan10"]="悬赏告示",
    ["xuan11"]="悬赏告示",
    ["xuan12"]="悬赏告示",
    ["xuan13"]="悬赏告示",
    ["xuan14"]="悬赏告示",
    ["xuan15"]="悬赏告示",
    ["xuan16"]="悬赏告示",
    ["xuan17"]="悬赏告示",
    ["xuan18"]="悬赏告示",
    ["xuan19"]="悬赏告示",
    ["xuan2"]="悬赏告示",
    ["xuan20"]="悬赏告示",
    ["xuan21"]="悬赏告示",
    ["xuan22"]="悬赏告示",
    ["xuan23"]="悬赏告示",
    ["xuan24"]="悬赏告示",
    ["xuan25"]="悬赏告示",
    ["xuan26"]="悬赏告示",
    ["xuan27"]="悬赏告示",
    ["xuan28"]="悬赏告示",
    ["xuan29"]="悬赏告示",
    ["xuan3"]="悬赏告示",
    ["xuan30"]="悬赏告示",
    ["xuan31"]="悬赏告示",
    ["xuan32"]="悬赏告示",
    ["xuan33"]="悬赏告示",
    ["xuan34"]="悬赏告示",
    ["xuan35"]="悬赏告示",
    ["xuan36"]="悬赏告示",
    ["xuan37"]="悬赏告示",
    ["xuan38"]="悬赏告示",
    ["xuan39"]="悬赏告示",
    ["xuan4"]="悬赏告示",
    ["xuan40"]="悬赏告示",
    ["xuan41"]="悬赏告示",
    ["xuan42"]="悬赏告示",
    ["xuan43"]="悬赏告示",
    ["xuan44"]="悬赏告示",
    ["xuan45"]="悬赏告示",
    ["xuan46"]="悬赏告示",
    ["xuan47"]="悬赏告示",
    ["xuan48"]="悬赏告示",
    ["xuan49"]="悬赏告示",
    ["xuan5"]="悬赏告示",
    ["xuan50"]="悬赏告示",
    ["xuan51"]="悬赏告示",
    ["xuan6"]="悬赏告示",
    ["xuan7"]="悬赏告示",
    ["xuan8"]="悬赏告示",
    ["xuan9"]="悬赏告示",
    ["xuanfengmiji"]="旋风秘籍",
    ["xuanfengtuicanye"]="旋风腿残页",
    ["xuanhuangziqingdan"]="玄黄紫清丹",
    ["xuanmingshenzhang1"]="夜冥霜掌",
    ["xuanzijuecanye"]="玄字诀残页",
    ["xubaojichu1"]="残破包裹",
    ["xubaojichu1a"]="残破暗器",
    ["xubaojichu1b"]="残破长鞭",
    ["xubaojichu1c"]="残破腰带",
    ["xubaojichu1d"]="残破长刀",
    ["xubaojichu1e"]="残破长棍",
    ["xubaojichu1f"]="残破长剑",
    ["xubaojichu1g"]="残破长裤",
    ["xubaojichu1h"]="残破帽子",
    ["xubaojichu1i"]="残破护手",
    ["xubaojichu1j"]="残破长靴",
    ["xubaojichu1k"]="残破衣物",
    ["xubaojichu2"]="陈旧包裹",
    ["xubaojichu2a"]="陈旧长鞭",
    ["xubaojichu2b"]="陈旧长刀",
    ["xubaojichu2c"]="陈旧长剑",
    ["xubaojichu2d"]="陈旧武器",
    ["xubaojichu2e"]="陈旧暗器",
    ["xuejinzhantiecanye"]="削金斩铁残页",
    ["xuelianqiecanye"]="血莲切残页",
    ["xuelongmulihe"]="血龙木礼盒",
    ["xueluokunluncanye"]="雪落昆仑残页",
    ["xueshanwupin1"]="宝光袈裟",
    ["xueshanwupin2"]="金环锡杖",
    ["xueshanyuetehui"]="雪山寺(月特惠)",
    ["xueshazhumocanye"]="血煞诛魔残页",
    ["xunbaoluopan1"]="寻龙罗盘",
    ["xunshanyechacanye"]="巡山夜叉残页",
    ["yadan"]="鸭蛋",
    ["yangchunbaixuecanye"]="阳春白雪残页",
    ["yanhuoliaoyuancanye"]="焰火燎原残页",
    ["yansuochitangliucanye"]="烟锁池塘柳残页",
    ["yanyupanguancanye"]="炎狱判官残页",
    ["yanzhixianrou"]="腌制鲜肉",
    ["yao100"]="创伤膏",
    ["yao101"]="止血散",
    ["yao102"]="金疮药",
    ["yao103"]="化腐生肌散",
    ["yao104"]="凝萃断续膏",
    ["yao105"]="精力丹",
    ["yao106"]="内力丹",
    ["yao107"]="虎啸丹",
    ["yao108"]="玉真丹",
    ["yao109"]="济世丹",
    ["yaochixingdongcanye"]="瑶池星动残页",
    ["yaod001"]="如梦令",
    ["yaodingqingshancanye"]="咬定青山残页",
    ["yaolu001"]="炼丹炉",
    ["yaolu002"]="铁炉",
    ["yaolu003"]="铜炉",
    ["yaolu004"]="精钢炉",
    ["yaolu005"]="银炉",
    ["yaolu006"]="鎏金炉",
    ["yaolu007"]="月长炉",
    ["yaolu008"]="莲花炉",
    ["yaolu009"]="黑曜炉",
    ["yaolu010"]="透花雕玉炉",
    ["yaolu011"]="望日金蟾炉",
    ["yaolu012"]="兜率炉",
    ["yaoz002"]="如烟玲珑骰",
    ["yaoz003"]="金鱼袋",
    ["yaoz004"]="银鱼袋",
    ["yashi"]="鸭屎",
    ["yazi"]="鸭子",
    ["ybritem1"]="染血字条",
    ["ybritem6"]="贡茶",
    ["ybritem7"]="贡茶",
    ["ybritem8"]="贡茶",
    ["yditem1"]="石磨肠粉",
    ["yditem10"]="乌栗豆腐",
    ["yditem11"]="米粉羹",
    ["yditem12"]="江米灌藕",
    ["yditem13"]="炒鳝面",
    ["yditem14"]="槐叶冷淘",
    ["yditem15"]="重阳糕",
    ["yditem16"]="鱼",
    ["yditem17"]="钱袋",
    ["yditem18"]="韭菜",
    ["yditem19"]="水饺",
    ["yditem2"]="酱香烧饼",
    ["yditem20"]="花灯",
    ["yditem21"]="鞭炮",
    ["yditem3"]="臭豆腐",
    ["yditem4"]="爆炒田螺",
    ["yditem5"]="葱泼兔",
    ["yditem6"]="割肉胡饼",
    ["yditem7"]="金丝翅肚羹",
    ["yditem8"]="酒蟹",
    ["yditem9"]="脆筋巴子",
    ["year2bag1"]="二周年福袋",
    ["year2eq1"]="称心",
    ["year2eq2"]="守一",
    ["year2eq3"]="采菱",
    ["year2eq4"]="伏波",
    ["year2eq5"]="降妖",
    ["year2eq6"]="含蕊",
    ["year2eq7"]="摩云",
    ["year2eq8"]="擎荷",
    ["year2eq9"]="踏浪",
    ["year2gift1"]="周年庆小礼盒",
    ["year2gift2"]="江湖周年礼",
    ["year2gift3"]="名士周年礼",
    ["year2gift4"]="重光锦囊",
    ["year2gift5"]="拜日礼盒",
    ["year2gift6"]="重光礼盒",
    ["year2gift7"]="日月重光礼盒",
    ["year2gift8"]="日月重光教宝盒",
    ["year2jifen1"]="啸云刀",
    ["year2jifen2"]="斩钢剑",
    ["year2jifen3"]="修罗棍",
    ["year2jifen4"]="赤日鞭",
    ["year2jifen5"]="落霞针",
    ["year2jifen6"]="红烟袍",
    ["year2jifen7"]="云天冠",
    ["year2jifen8"]="避水靴",
    ["year3cloth1"]="三周年纪念衫",
    ["year3gift1"]="江湖周年礼",
    ["year3gift2"]="名士周年礼",
    ["year3gift3"]="江湖周年礼",
    ["year3gzgift1"]="周年回馈礼",
    ["year3gzgift2"]="周年感谢礼",
    ["year4box1"]="两仪锦帛箱",
    ["year4box2"]="顿悟禅饰箱",
    ["year4box3"]="楠木清居箱",
    ["year4eq1"]="两仪丝带",
    ["year4eq2"]="两仪鹤袍",
    ["year4eq3"]="两仪褶裤",
    ["year4eq4"]="两仪墨腕",
    ["year4eq5"]="两仪银腰",
    ["year4eq6"]="两仪风靴",
    ["year4eq7"]="浮世心结",
    ["year4eq8"]="众生劫链",
    ["year4eq9"]="红尘忧戒",
    ["year4gift1"]="名士周年礼",
    ["year4gift2"]="江湖周年礼",
    ["year4jiaju1"]="楠木金丝椅",
    ["year4jiaju2"]="楠木玛瑙镜",
    ["year4jiaju3"]="楠木碧海屏",
    ["year4shiwu1"]="怀墨醉歌礼盒",
    ["year4shiwu2"]="风荷藏签礼盒",
    ["year4shiwu3"]="师门聚义礼盒",
    ["yecai"]="野菜",
    ["yechamiji"]="夜叉秘籍",
    ["yeji"]="野鸡",
    ["yelicanye"]="业力残页",
    ["yeshushuji1"]="论语",
    ["yeshushuji10"]="山海经",
    ["yeshushuji11"]="齐民要术",
    ["yeshushuji12"]="道德经",
    ["yeshushuji13"]="金瓶梅",
    ["yeshushuji14"]="太平广记",
    ["yeshushuji15"]="昭明文选",
    ["yeshushuji16"]="资治通鉴",
    ["yeshushuji17"]="孙子兵法",
    ["yeshushuji18"]="黄帝内经",
    ["yeshushuji19"]="汉书",
    ["yeshushuji2"]="大学",
    ["yeshushuji20"]="韩非子",
    ["yeshushuji21"]="世说新语",
    ["yeshushuji22"]="李太白集",
    ["yeshushuji23"]="史记",
    ["yeshushuji24"]="鬼谷子",
    ["yeshushuji25"]="茶经",
    ["yeshushuji26"]="三国志",
    ["yeshushuji27"]="虬髯客传",
    ["yeshushuji28"]="吕氏春秋",
    ["yeshushuji29"]="水经注",
    ["yeshushuji3"]="中庸",
    ["yeshushuji30"]="白蛇传",
    ["yeshushuji31"]="西厢记",
    ["yeshushuji32"]="黄庭经",
    ["yeshushuji33"]="茅山志",
    ["yeshushuji34"]="搜神记",
    ["yeshushuji35"]="王右丞集",
    ["yeshushuji36"]="维摩诘经",
    ["yeshushuji37"]="苟氏家训",
    ["yeshushuji38"]="平安镇志",
    ["yeshushuji39"]="玄兵稗志",
    ["yeshushuji4"]="诗经",
    ["yeshushuji40"]="毒论",
    ["yeshushuji41"]="神农本草经",
    ["yeshushuji42"]="孝经",
    ["yeshushuji43"]="楚辞",
    ["yeshushuji44"]="菜根谭",
    ["yeshushuji45"]="封神演义",
    ["yeshushuji46"]="文心雕龙",
    ["yeshushuji47"]="战国策",
    ["yeshushuji48"]="管子",
    ["yeshushuji49"]="墨子",
    ["yeshushuji5"]="春秋",
    ["yeshushuji50"]="九章算术",
    ["yeshushuji51"]="唐律疏议",
    ["yeshushuji52"]="高常侍集",
    ["yeshushuji53"]="孟浩然集",
    ["yeshushuji54"]="风陵夜话",
    ["yeshushuji55"]="重阳全真集",
    ["yeshushuji56"]="大唐西域记",
    ["yeshushuji57"]="天工开物",
    ["yeshushuji58"]="东京梦华录",
    ["yeshushuji59"]="聂隐娘",
    ["yeshushuji6"]="尚书",
    ["yeshushuji60"]="抱朴子",
    ["yeshushuji61"]="神仙传",
    ["yeshushuji62"]="营造法式",
    ["yeshushuji63"]="金刚经",
    ["yeshushuji64"]="景德传灯录",
    ["yeshushuji65"]="喻世明言",
    ["yeshushuji66"]="警世通言",
    ["yeshushuji67"]="醒世恒言",
    ["yeshushuji68"]="难经",
    ["yeshushuji69"]="梦溪笔谈",
    ["yeshushuji7"]="礼记",
    ["yeshushuji70"]="杜工部集",
    ["yeshushuji71"]="蓬莱志",
    ["yeshushuji72"]="觅毒览药志",
    ["yeshushuji73"]="干将锻火残篇",
    ["yeshushuji74"]="千金方",
    ["yeshushuji75"]="汜胜之书",
    ["yeshushuji76"]="浮生六记",
    ["yeshushuji77"]="锻兵小札",
    ["yeshushuji78"]="御毒宝典",
    ["yeshushuji79"]="笑林广记",
    ["yeshushuji8"]="周易",
    ["yeshushuji80"]="伤寒杂病论",
    ["yeshushuji81"]="计然篇",
    ["yeshushuji82"]="陈敷农书",
    ["yeshushuji83"]="算学启蒙",
    ["yeshushuji84"]="淮南子",
    ["yeshushuji85"]="人物志",
    ["yeshushuji86"]="武备志",
    ["yeshushuji87"]="晏子春秋",
    ["yeshushuji88"]="左传",
    ["yeshushuji89"]="经史助文册",
    ["yeshushuji9"]="孟子",
    ["yeshushuji90"]="三字经",
    ["yeshushuji91"]="千字文",
    ["yeshushuji92"]="江湖游玩记",
    ["yezhanbafangcanye"]="夜战八方残页",
    ["yi100"]="布衣",
    ["yi101"]="灰袍",
    ["yi102"]="短布袍",
    ["yi103"]="短打劲装",
    ["yi104"]="护心",
    ["yi105"]="军服",
    ["yi106"]="青色道袍",
    ["yi107"]="灰布僧袍",
    ["yi108"]="紫绸宽袍",
    ["yi109"]="青衫",
    ["yi110"]="云纹长袍",
    ["yi111"]="麻布上衣",
    ["yi112"]="望雪衣",
    ["yi113"]="破布",
    ["yidaigold2"]="一盒黄金",
    ["yidaoliu"]="一刀流",
    ["yidaoliu1"]="一刀流残篇之一",
    ["yidaoliu2"]="一刀流残篇之二",
    ["yidaoliu3"]="一刀流残篇之三",
    ["yidaoliu4"]="一刀流残篇之四",
    ["yidaoliu5"]="一刀流残篇之五",
    ["yidefurencanye"]="以德服人残页",
    ["yigui001"]="衣柜",
    ["yiheyuebing"]="一盒月饼",
    ["yijianhuasanqingcanye"]="一剑寒九州残页",
    ["yijianxilaicanye"]="天外闪剑残页",
    ["yikuaidakuaicanye"]="以快打快残页",
    ["yilanshizhang"]="猗兰十章",
    ["yilanshizhang1"]="猗兰十章残篇之一",
    ["yilanshizhang2"]="猗兰十章残篇之二",
    ["yilanshizhang3"]="猗兰十章残篇之三",
    ["yilanshizhang4"]="猗兰十章残篇之四",
    ["yilanshizhang5"]="猗兰十章残篇之五",
    ["yimengnankecanye"]="一梦南柯残页",
    ["yinfengyuhuozhoucanye"]="饮风浴火咒残页",
    ["yinfengzhua1"]="哭魂夜爪残篇之一",
    ["yinfengzhua2"]="哭魂夜爪残篇之二",
    ["yinfengzhua3"]="哭魂夜爪残篇之三",
    ["yinfengzhua4"]="哭魂夜爪残篇之四",
    ["yinfengzhuabox1"]="哭魂夜爪",
    ["yinpiao1"]="银票",
    ["yinpiao2"]="一叠银票",
    ["yinyangbox1"]="阴阳归一环礼盒",
    ["yinyangdaoluanren"]="天地乱序刃法",
    ["yinyangdaoluanren1"]="天地乱序刃法残篇之一",
    ["yinyangdaoluanren2"]="天地乱序刃法残篇之二",
    ["yinyangdaoluanren3"]="天地乱序刃法残篇之三",
    ["yinyangdaoluanren4"]="天地乱序刃法残篇之四",
    ["yinyangguiyihuan"]="阴阳归一环",
    ["yinyangguiyihuan1"]="阴阳归一环残篇之一",
    ["yinyangguiyihuan2"]="阴阳归一环残篇之二",
    ["yinyangguiyihuan3"]="阴阳归一环残篇之三",
    ["yinyangguiyihuan4"]="阴阳归一环残篇之四",
    ["yinyangguiyihuan5"]="阴阳归一环残篇之五",
    ["yinyanghuanzhenbaoxiang"]="阴阳环阵宝箱",
    ["yinyanghuanzhencanye"]="阴阳环阵残页",
    ["yinyanghuanzhencanyelihe1"]="阴阳环阵残页礼盒",
    ["yinyangtiaohecanye"]="阴阳调和残页",
    ["yiqigongbooks1"]="注解一气功",
    ["yiqududai1"]="江湖异趣福袋",
    ["yiqududai2"]="江湖异趣福袋",
    ["yiqududai3"]="江湖异趣福袋",
    ["yirongshu"]="易容术",
    ["yirongshu1"]="易容术残篇",
    ["yirongshubox1"]="易容术(限时返场)",
    ["yishazhengdaocanye"]="以杀证道残页",
    ["yishazhengdaomiji"]="以杀证道秘籍",
    ["yishazhishacanye"]="以杀止杀残页",
    ["yishidulibox1"]="遗世独立残页",
    ["yishidulicanye"]="遗世独立残页",
    ["yitannverhong"]="一坛女儿红",
    ["yitianjianjuecanye"]="太上剑诀残页",
    ["yitiantulongcanye"]="凤翥龙骧残页",
    ["yiweidujiangcanye"]="一苇渡江残页",
    ["yixiangsuiyin1"]="一箱碎银",
    ["yixiantiancanye"]="一线天残页",
    ["yixiehuanxiecanye"]="以血还血残页",
    ["yixueweishicanye"]="以血为誓残页",
    ["yixueweishimiji"]="以血为誓秘籍",
    ["yizhiqiankuncanye"]="一指乾坤残页",
    ["yizhounianjinian1"]="密函",
    ["yizhounianjinian10"]="无名剑客的剑穗",
    ["yizhounianjinian11"]="柳玄风的布包",
    ["yizhounianjinian12"]="天精石",
    ["yizhounianjinian13"]="天精石",
    ["yizhounianjinian2"]="江湖纪年戒",
    ["yizhounianjinian3"]="天精石",
    ["yizhounianjinian4"]="紫晶链",
    ["yizhounianjinian5"]="觉远的念珠",
    ["yizhounianjinian6"]="刘奇的匕首",
    ["yizhounianjinian7"]="中年道士的玉佩",
    ["yizhounianjinian8"]="狄水清的耳坠",
    ["yizhounianjinian9"]="韩一枫的手书",
    ["yizi001"]="太师椅",
    ["yizi002"]="木凳",
    ["yizi003"]="交椅",
    ["yizi004"]="文椅",
    ["yizi005"]="小方凳",
    ["yizi006"]="竹椅",
    ["yizi007"]="圆后背交椅",
    ["yizi008"]="雕花靠背椅",
    ["yizi009"]="扇面官帽椅",
    ["yizi010"]="透雕背圈椅",
    ["yizi011"]="珐琅心方凳",
    ["yizi012"]="乌木扶手椅",
    ["yizi013"]="紫檀云纹椅",
    ["yizi014"]="黄梨八宝凳",
    ["yizijuecanye"]="移字诀残页",
    ["ylg250note"]="御龙功秘录",
    ["yongyelou1"]="永夜楼低级残页",
    ["yongyelou2"]="永夜楼中级残页",
    ["yongyelou3"]="永夜楼高级残页",
    ["yongyelou4"]="永夜楼顶级残页",
    ["yongyelou5"]="永夜楼中级残页",
    ["yongyelou6"]="永夜楼高级残页",
    ["yongyelou7"]="永夜楼顶级残页",
    ["yongyelouxinwu"]="晦月",
    ["youhuabuchanglihe1"]="优化补偿礼盒",
    ["youmengwuchangcanye"]="幽梦无常残页",
    ["youming1"]="幽冥教低级残页",
    ["youming2"]="幽冥教中级残页",
    ["youming3"]="幽冥教高级残页",
    ["youming4"]="幽冥教顶级残页",
    ["youming5"]="幽冥教中级残页",
    ["youmingbag1"]="炼毒药袋",
    ["youmingwupin1"]="鬼王旗",
    ["youmingwupin2"]="黄泉经",
    ["youmingxinwu"]="蛊烛",
    ["youmingyuetehui"]="幽冥教(月特惠)",
    ["youshengyuwucanye"]="有生于无残页",
    ["youziniang"]="游子酿",
    ["yu100"]="鱼饵",
    ["yuandan1"]="开元太真丸",
    ["yuandan2"]="盛唐天宝丹",
    ["yuandan3"]="吉祥炒面",
    ["yuandan4"]="平安糕",
    ["yuandan5"]="平安镇伴手礼",
    ["yuandan6"]="盛唐阁小福袋",
    ["yuandan7"]="侠侣套餐",
    ["yuandanbuchangli1"]="元旦补偿礼",
    ["yuanxiaodengmili1"]="元宵灯谜礼",
    ["yuanxiaoleiji1"]="烈火鞭法",
    ["yuanxiaoleiji2"]="花零流水掌",
    ["yuanxiaoleiji3"]="长生诀（金）",
    ["yuanxiaoleiji4"]="五行遁法",
    ["yuanxiaoleiji5"]="反天常刀法",
    ["yuanxiaotuanyuanli1"]="元宵团圆礼",
    ["yuebing"]="月饼",
    ["yuebing100"]="咬过的月饼",
    ["yuebing101"]="大半块月饼",
    ["yuebing102"]="半个月饼",
    ["yuebing103"]="小半个月饼",
    ["yuebing104"]="一口月饼",
    ["yuegouxichencanye"]="月钩西沉残页",
    ["yueguangruyingcanye"]="月光如影残页",
    ["yueminsha"]="月铭砂",
    ["yueminsha50"]="月铭砂礼盒",
    ["yuenvjianfa1"]="越女剑法残篇之一",
    ["yuenvjianfa2"]="越女剑法残篇之二",
    ["yuenvjianfa3"]="越女剑法残篇之三",
    ["yuenvjianfa4"]="越女剑法残篇之四",
    ["yuenvjianfa5"]="越女剑法残篇之五",
    ["yuenvjianfabox1"]="越女剑法",
    ["yuenvjianfamiji"]="越女秘籍",
    ["yuezijuecanye"]="月字诀残页",
    ["yufengxiaoyaocanye"]="乘风天穹残页",
    ["yufengxiaoyaomiji"]="乘风天穹秘籍",
    ["yugan100"]="精铁鱼竿",
    ["yuhuanyuanyangquancanye"]="玉环鸳鸯拳残页",
    ["yujianliuwuzang"]="御剑流武藏",
    ["yulonggongjinjiebox"]="御龙功谱录",
    ["yulujingshui1"]="玉露井水",
    ["yumi"]="玉米",
    ["yunbuchangkongcanye"]="云步长空残页",
    ["yunlongyouchunlv1"]="云龙游春履",
    ["yunqilongxiangcanye"]="云起龙骧残页",
    ["yunqishuiyongcanye"]="云起水涌残页",
    ["yuntaijicanye"]="运太极残页",
    ["yunvsuxincanye"]="天女清心残页",
    ["yunvwuqingcanye"]="天女无心残页",
    ["yunvxinjingbook1"]="玉女心经讲解",
    ["yunxiahuanshengcanye"]="云霞幻生残页",
    ["yurenwushuangcanye"]="玉人无双残页",
    ["yurenwushuangmiji"]="玉人无双秘籍",
    ["yutianbigaocanye"]="与天比高残页",
    ["yuxianjue"]="羽仙诀",
    ["yuxianjue1"]="羽仙诀残篇之一",
    ["yuxianjue2"]="羽仙诀残篇之二",
    ["yuxianjue3"]="羽仙诀残篇之三",
    ["yuxianjue4"]="羽仙诀残篇之四",
    ["yuxianmiji"]="羽仙秘籍",
    ["yuxiaoshengqicanye"]="玉箫声起残页",
    ["yxequip1"]="碧海蟾宫",
    ["yxitem1"]="素元宵",
    ["yxitem10"]="花生元宵",
    ["yxitem11"]="竹签",
    ["yxitem12"]="棉线",
    ["yxitem13"]="浆糊",
    ["yxitem14"]="双鱼灯",
    ["yxitem15"]="落梅灯",
    ["yxitem16"]="金龙探云灯",
    ["yxitem17"]="莲花灯",
    ["yxitem18"]="山水走马灯",
    ["yxitem19"]="百鸟朝凤灯",
    ["yxitem2"]="木材",
    ["yxitem3"]="芝麻元宵",
    ["yxitem4"]="豆沙元宵",
    ["yxitem5"]="黄桂元宵",
    ["yxitem6"]="果仁元宵",
    ["yxitem7"]="枣泥元宵",
    ["yxitem8"]="三色元宵",
    ["yxitem9"]="酒酿元宵",
    ["yxjbox1"]="羽仙诀残篇（一）",
    ["yxjbox2"]="羽仙诀残篇（二）",
    ["yxjbox3"]="羽仙诀残篇（三）",
    ["yxjbox4"]="羽仙诀残篇（四）",
    ["yxxslibao1"]="元宵侠士礼包",
    ["yxyjiaju001"]="轻奢梳妆台",
    ["yybgift1"]="应用宝礼包",
    ["zgwine1"]="周公酒箱",
    ["zhaixingchencanye"]="摘星辰残页",
    ["zhanji001"]="破阵子",
    ["zhanxingshumiji"]="占星术秘籍",
    ["zhaotai001"]="灶台",
    ["zhehexingfucanye"]="折合行复残页",
    ["zhemeiwenyuancanye"]="折梅问缘残页",
    ["zhenbao001"]="白瓷花瓶",
    ["zhenbao002"]="陶土花盆",
    ["zhenbao003"]="金丝鸟笼",
    ["zhenbao004"]="寒泉漱石琴",
    ["zhenbao005"]="龙泉五管瓶",
    ["zhenbao006"]="玉爵杯",
    ["zhenbao007"]="哥窑双耳炉",
    ["zhenbao008"]="青花龙纹盘",
    ["zhenbao009"]="五彩凤尾瓶",
    ["zhenbao010"]="粉彩墨盒",
    ["zhenbao011"]="百鸟朝凤图",
    ["zhenbao012"]="白玉雕和尚",
    ["zhenbao013"]="龙泉三足炉",
    ["zhenbao014"]="凤首壶",
    ["zhenbao015"]="太湖石山子",
    ["zhenbao016"]="三孔有銎钺",
    ["zhenbao017"]="青花葫芦瓶",
    ["zhengaoxuanjing"]="振槁玄经",
    ["zhengaoxuanjing1"]="振槁玄经残篇之一",
    ["zhengaoxuanjing2"]="振槁玄经残篇之二",
    ["zhengaoxuanjing3"]="振槁玄经残篇之三",
    ["zhengaoxuanjing4"]="振槁玄经残篇之四",
    ["zhengaoxuanjing5"]="振槁玄经残篇之五",
    ["zhenhunwucanye"]="镇魂舞残页",
    ["zhenwutaguishecanye"]="真武踏龟蛇残页",
    ["zhi100"]="宣纸",
    ["zhijianshacanye"]="指间砂残页",
    ["zhiqianlibao1"]="江湖心意礼",
    ["zhiqianlibao2"]="江湖心意礼",
    ["zhitiao"]="小纸条",
    ["zhongqiumingyueli1"]="中秋名士礼",
    ["zhongqiushicai1"]="面粉",
    ["zhongqiushicai10"]="桂花馅",
    ["zhongqiushicai11"]="未烤的豆沙月饼",
    ["zhongqiushicai12"]="一个豆沙月饼",
    ["zhongqiushicai13"]="未烤的桂花月饼",
    ["zhongqiushicai14"]="一个五仁月饼",
    ["zhongqiushicai15"]="未烤的五仁月饼",
    ["zhongqiushicai16"]="一个桂花月饼",
    ["zhongqiushicai17"]="香炭",
    ["zhongqiushicai18"]="大块豆沙月饼",
    ["zhongqiushicai19"]="半个豆沙月饼",
    ["zhongqiushicai2"]="清水",
    ["zhongqiushicai20"]="小块豆沙月饼",
    ["zhongqiushicai21"]="大块桂花月饼",
    ["zhongqiushicai22"]="半个桂花月饼",
    ["zhongqiushicai23"]="小块桂花月饼",
    ["zhongqiushicai24"]="大块五仁月饼",
    ["zhongqiushicai25"]="半个五仁月饼",
    ["zhongqiushicai26"]="小块五仁月饼",
    ["zhongqiushicai3"]="香油",
    ["zhongqiushicai4"]="豆沙",
    ["zhongqiushicai5"]="桂花",
    ["zhongqiushicai6"]="饴糖",
    ["zhongqiushicai7"]="五仁料",
    ["zhongqiushicai8"]="饼皮",
    ["zhongqiushicai9"]="豆沙馅",
    ["zhongyuanfudai01"]="中元小福袋",
    ["zhongyuanfudai02"]="中元大福袋",
    ["zhongyuanlazhu1"]="白蜡烛",
    ["zhongyuannuomi1"]="黑糯米",
    ["zhongyuantaomujian1"]="桃木剑",
    ["zhongyuantaotongqian1"]="古铜钱",
    ["zhongyuuangouyuan1"]="黑狗血",
    ["zhongzhi001"]="萝卜种子",
    ["zhongzhi002"]="青菜种子",
    ["zhongzhi003"]="土豆种子",
    ["zhongzhi004"]="甘草种子",
    ["zhongzhi005"]="曼陀罗花种子",
    ["zhongzhi006"]="阴见种子",
    ["zhongzhi007"]="防己种子",
    ["zhongzhi008"]="虞美人种子",
    ["zhongzhi009"]="半夏种子",
    ["zhongzhi010"]="千金子种子",
    ["zhongzhi011"]="白头翁种子",
    ["zhongzhi012"]="防风种子",
    ["zhongzhi013"]="鸡鸣草种子",
    ["zhongzhi014"]="白附子种子",
    ["zhongzhi015"]="使君子种子",
    ["zhongzhi016"]="忍冬种子",
    ["zhongzhi017"]="七星海棠种子",
    ["zhongzhi018"]="艾叶种子",
    ["zhongzhi019"]="草乌头种子",
    ["zhongzhi020"]="阳见种子",
    ["zhongzhi021"]="雪莲花种子",
    ["zhongzhi022"]="雷公藤种子",
    ["zhongzhi023"]="万年青种子",
    ["zhongzhi024"]="无常草种子",
    ["zhongzhi025"]="福寿草种子",
    ["zhongzhi026"]="阎罗愁种子",
    ["zhongzhi027"]="彼岸花种子",
    ["zhougonupitem1"]="庄蝶",
    ["zhougonupitem2"]="净露",
    ["zhougonupitem3"]="昼丸",
    ["zhougonupitem4"]="金霜",
    ["zhouhuodongbg"]="百家姓",
    ["zhouhuodongtx1"]="斗酒将行称号",
    ["zhouhuodongtx1lb"]="斗酒将行称号礼包",
    ["zhouhuodongtx2"]="破军论剑称号",
    ["zhouhuodongtx3"]="名藏五岳称号",
    ["zhouhuodongtx4"]="侠心未济称号",
    ["zhouhuodongtx5"]="天涯不老称号",
    ["zhouhuodongwjl1"]="天铭寒铁",
    ["zhounianqidaoju1"]="潜能丹(5颗)",
    ["zhounianqidaoju2"]="洗颜水(10瓶)",
    ["zhounianqidaoju3"]="静心丸(10瓶)",
    ["zhounianqidaoju4"]="天香玉露(10瓶)",
    ["zhounianqinbuchang1"]="补偿礼包",
    ["zhounianqinfudai1"]="周年庆福袋",
    ["zhounianqinganqi1"]="飞星镖",
    ["zhounianqingbian1"]="赤火鞭",
    ["zhounianqingdao1"]="风云刀",
    ["zhounianqinggun1"]="无音棍",
    ["zhounianqingjian1"]="疾影剑",
    ["zhounianqinlibao"]="周年庆活动礼盒",
    ["zhouyukuangfengfu"]="骤雨狂风斧",
    ["zhouyukuangfengfu1"]="骤雨狂风斧残篇之一",
    ["zhouyukuangfengfu2"]="骤雨狂风斧残篇之二",
    ["zhouyukuangfengfu3"]="骤雨狂风斧残篇之三",
    ["zhouyukuangfengfu4"]="骤雨狂风斧残篇之四",
    ["zhuangbeigift1"]="收藏家的装备箱",
    ["zhui100"]="青玉坠",
    ["zhui101"]="铁牌",
    ["zhuibozhulangcanye"]="追波逐浪残页",
    ["zhuiyingsuifengqiang"]="追影随风枪",
    ["zhuiyingsuifengqiang1"]="追影随风枪残篇之一",
    ["zhuiyingsuifengqiang2"]="追影随风枪残篇之二",
    ["zhuiyingsuifengqiang3"]="追影随风枪残篇之三",
    ["zhuiyingsuifengqiang4"]="追影随风枪残篇之四",
    ["zhuizongshumiji"]="追踪术秘籍",
    ["zhulianlinchicanye"]="兰芷芳室残页",
    ["zhuligift1"]="江湖助力礼（一）",
    ["zhuligift2"]="江湖助力礼（二）",
    ["zhuligift3"]="江湖助力礼（三）",
    ["zhuligift4"]="江湖助力礼（四）",
    ["zhuligift5"]="江湖助力礼（五）",
    ["zhuligift6"]="江湖助力礼（六）",
    ["zhuligift7"]="江湖助力礼（七）",
    ["zhuoxiangcanye"]="着相残页",
    ["zhuozi001"]="书桌",
    ["zhuozi002"]="小几",
    ["zhuozi003"]="方桌",
    ["zhuozi004"]="八仙桌",
    ["zhuozi005"]="罗锅桌",
    ["zhuozi006"]="画案",
    ["zhuozi007"]="八方香几",
    ["zhuozi008"]="香樟平头案",
    ["zhuozi009"]="卡子花方桌",
    ["zhuozi010"]="青松翘头案",
    ["zhuozi011"]="紫衫束腰桌",
    ["zhuozi012"]="红木牙琴桌",
    ["zhuozi013"]="紫檀云纹桌",
    ["zhuozi014"]="黄梨八宝桌",
    ["zhuxianqinyin1"]="朱弦琴音残篇之一",
    ["zhuxianqinyin2"]="朱弦琴音残篇之二",
    ["zhuxianqinyin3"]="朱弦琴音残篇之三",
    ["zhuxianqinyin4"]="朱弦琴音残篇之四",
    ["zhuxianqinyin5"]="朱弦琴音残篇之五",
    ["zhuxianqinyinbox1"]="朱弦琴音",
    ["zhuyingjianqicanye"]="竹影剑气残页",
    ["zhuyingjianqicanyebox1"]="竹影剑气残页宝箱",
    ["zihua001"]="山水图",
    ["zihua002"]="落梅图",
    ["zihua003"]="仕女图",
    ["zihua004"]="行书字帖",
    ["zihua005"]="草书字帖",
    ["zihua006"]="金刚经文",
    ["zihua007"]="白衣剑侠图",
    ["zihua008"]="罗汉图",
    ["zihua009"]="嫦娥执桂图",
    ["zihua010"]="达摩面壁图",
    ["zihua011"]="不空金刚",
    ["zihua012"]="簪花仕女图",
    ["zihua013"]="匡庐图",
    ["zihua014"]="寒林重汀",
    ["zihua015"]="潇湘图",
    ["zihua016"]="小寒林图",
    ["zihua017"]="晴峦萧寺",
    ["zihua018"]="萧翼赚兰亭",
    ["zihua019"]="溪山兰若",
    ["zihua020"]="溪山行旅",
    ["zihua021"]="章圣天临殿记",
    ["zihua022"]="神策军碑",
    ["zihua023"]="肚痛帖",
    ["zihua024"]="自叙帖",
    ["zihua025"]="秋郊饮马图",
    ["zihua026"]="岁寒三友图",
    ["zihua027"]="墨梅图",
    ["zihua028"]="湘君湘夫人图",
    ["zihua029"]="葡萄图",
    ["zihua030"]="草书千字文",
    ["zihua031"]="富春山居图",
    ["zihua032"]="祭侄文稿",
    ["zihua033"]="黄州寒食帖",
    ["zihua034"]="快雪时晴帖",
    ["zihua035"]="洛神赋图",
    ["zihua036"]="千里江山图",
    ["ziqidonglaicanye"]="紫气东来残页",
    ["zishenximi1"]="资深戏迷",
    ["zixiahuticanye"]="紫气护体残页",
    ["ziyunhushou"]="紫云护手",
    ["znq3fcwp1"]="无间铁令",
    ["znq3fcwp2"]="无名信件",
    ["znq3fcwp3"]="残破铁牌",
    ["znq3fcwp4"]="碎纸",
    ["znq3fcwp5"]="残破地图",
    ["znq3fcwp6"]="羊皮地图",
    ["znq3fcwp7"]="官府密件",
    ["znq3wj1"]="名单",
    ["znq3wj2"]="地图",
    ["znq3wj3"]="玉佩",
    ["znq3wj4"]="令牌",
    ["znq3wj5"]="钥匙",
    ["znq3zgxjrw1"]="残破玄经",
    ["znqdaoju1"]="紫金针",
    ["znqdaoju10"]="天启令",
    ["znqdaoju11"]="药杵",
    ["znqdaoju12"]="断玉",
    ["znqdaoju2"]="断剑",
    ["znqdaoju3"]="短剑",
    ["znqdaoju4"]="雪花蟹斗",
    ["znqdaoju5"]="泥块",
    ["znqdaoju6"]="石头",
    ["znqdaoju7"]="香囊",
    ["znqdaoju8"]="汾酒",
    ["znqdaoju9"]="酒壶",
    ["znqjndj1"]="金牛帖",
    ["znqjndj2"]="金牛帖",
    ["znshuye1"]="落雪集",
    ["znshuye2"]="四海记",
    ["zongxian"]="粽线",
    ["zongye"]="粽叶",
    ["zongzigift1"]="甜粽子礼盒",
    ["zongzigift2"]="咸粽子礼盒",
    ["zouxuejingbox1"]="走穴经(限时返场)",
    ["zouxueshisijing1"]="走穴十四经（上篇）",
    ["zouxueshisijing2"]="走穴十四经（下篇）",
    ["zouxuezhenfa1"]="走穴十四经",
    ["zqbox001"]="玉匣子",
    ["zqbox002"]="玉匣子",
    ["zqbox003"]="铁匣子",
    ["zqbox004"]="郭大侠的馈赠",
    ["zqbox005"]="黄姑娘的馈赠",
    ["zqbox006"]="洪老帮主的馈赠",
    ["zqbox007"]="令狐少侠的馈赠",
    ["zqbox008"]="任大小姐的馈赠",
    ["zqbox009"]="岳小妹的馈赠",
    ["zqbox010"]="杨大侠的馈赠",
    ["zqbox011"]="龙仙姑的馈赠",
    ["zqbox012"]="郭小姐的馈赠",
    ["zqbox013"]="王掌门的馈赠",
    ["zqbox014"]="林掌门的馈赠",
    ["zqbox015"]="岳先生的馈赠",
    ["zuibaxiangunfabox1"]="醉八仙棍法",
    ["zuihuayin1"]="醉花阴",
    ["zuihuayinbaoxiang1"]="醉花阴(戒指)",
    ["zuobi1"]="蜡烛",
    ["zuobi2"]="笔杆",
    ["zuobi3"]="砚台",
    ["zuoyouhubo1"]="福禄寿酒",
    ["zuoyouhubo2"]="周公酒",
    ["zuoyouhubo3"]="左右经络丸",
    ["zuoyouhubo4"]="曲径通幽丸",
    ["zzzgift1"]="章作之的谢礼",
}

--  上面这块代码是物品检索的代码

-- 模糊检索：精确（名字/Id 全等） > 前缀 > 包含；同级按名字、Id 排序

local function findItemsByName(keyword)
    local exact, prefix, other = {}, {}, {}
    for id, nm in pairs(ITEM_NAME_DB) do
        if nm == keyword or id == keyword then
            exact[#exact + 1] = {id = id, name = nm}
        elseif nm:find(keyword, 1, true) == 1 or id:find(keyword, 1, true) == 1 then
            prefix[#prefix + 1] = {id = id, name = nm}
        elseif nm:find(keyword, 1, true) or id:find(keyword, 1, true) then
            other[#other + 1] = {id = id, name = nm}
        end
    end
    local function cmp(a, b)
        if a.name == b.name then return a.id < b.id end
        return a.name < b.name
    end
    table.sort(exact, cmp)
    table.sort(prefix, cmp)
    table.sort(other, cmp)
    local ret = {}
    for _, v in ipairs(exact) do ret[#ret + 1] = v end
    for _, v in ipairs(prefix) do ret[#ret + 1] = v end
    for _, v in ipairs(other) do ret[#ret + 1] = v end
    return ret
end

-- 上面这块代码是物品检索的代码配置


function TestFuncLayer:playerSkillModify()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:playerSkillButtons()
        end
    )

    self:addButton(
        "增加所有技能",
        function()
            if self.__gmSkillBusy then
                PopText("正在批量处理技能，请稍候")
                return
            end
            local role = User:getRole()
            local okMap, skills = pcall(function() return Skill:getSkillMap() end)
            if not okMap or type(skills) ~= "table" then
                PopText("技能表读取失败，已中止")
                return
            end
            -- ★ 2026-12-03（玩家反馈「用获取全部武学会闪退，进不去游戏了网络异常」）：
            --   旧实现一帧内对 700+ 门未学技能 setSkill：
            --     · skillMap 同时用 id 和中文名做键 ⇒ 重复 set；
            --     · Role_Skill:setSkill 每门都 RichPrint 一条，PrintUI 每次全文重排
            --       ⇒ 单帧 700+ 条富文本重排，真机 ANR/被系统杀进程（闪退）；
            --     · 任何一门抛错就中断整个循环，留下半截 skills 表。
            --   现在按 id 去重、逐门 pcall、分帧执行（每帧 40 门），
            --   批量期间临时静音 RichPrint、暂停自动上传，结束后校验脏 key 再同步。
            local ids, seen = {}, {}
            for _, skill in pairs(skills) do
                local sid = type(skill) == "table" and skill.id or nil
                if type(sid) == "string" and sid ~= "" and not seen[sid] then
                    seen[sid] = true
                    ids[#ids + 1] = sid
                end
            end

            self.__gmSkillBusy = true
            self.__gmSkillAdded = 0
            self.__gmSkillSkipped = 0
            self.__gmSkillFailed = 0
            self.__gmSkillFirstError = nil
            self.__gmSkillIndex = 0
            local finished = false

            local function finishBatch()
                if finished then
                    return
                end
                finished = true
                self.__gmSkillBusy = false
                if self.__gmSkillHandle then
                    self:unschedule(self.__gmSkillHandle)
                    self.__gmSkillHandle = nil
                end
                -- 落档前只清「中文名/别名重复键」这一种确定脏条目（与
                -- 「清洗武学存档」同一保守口径）。不能按 Skill:getSkill(k)==nil
                -- 全删：门派心法/活动/废案技能可能不在 skill.lua，但存档合法。
                local dirty = 0
                local owned = role:getAttr("skills")
                if type(owned) == "table" then
                    local bad = {}
                    for k, v in pairs(owned) do
                        local info = skills[k]
                        if type(k) ~= "string" or type(v) ~= "table"
                            or (type(info) == "table"
                                and type(info.id) == "string" and info.id ~= k) then
                            bad[#bad + 1] = k
                        end
                    end
                    for _, k in ipairs(bad) do
                        pcall(function() owned[k] = nil end)
                        dirty = dirty + 1
                    end
                end
                local tip = "增加所有技能：新增 " .. self.__gmSkillAdded ..
                    " 门（已有 " .. self.__gmSkillSkipped .. " 门"
                if self.__gmSkillFailed > 0 then
                    tip = tip .. "，失败 " .. self.__gmSkillFailed .. " 门"
                    if self.__gmSkillFirstError then
                        tip = tip .. "（首条：" .. tostring(self.__gmSkillFirstError) .. "）"
                    end
                end
                if dirty > 0 then
                    tip = tip .. "，清理脏条目 " .. dirty .. " 条"
                end
                PopText(tip .. "）")
                self:syncRoleToServer(false)
            end

            local function stepBatch()
                -- 只在本帧内静音/暂停自动上传，函数返回前立刻恢复：
                -- 即使玩家中途关掉 GM 层、调度被销毁，也不会把全局状态永久改坏。
                local oldRichPrint = RichPrint
                local oldSyncBusy = GM_SYNC_BUSY
                RichPrint = function() end
                GM_SYNC_BUSY = true
                local okStep, errStep = pcall(function()
                    local n = 0
                    while self.__gmSkillIndex < #ids and n < 40 do
                        self.__gmSkillIndex = self.__gmSkillIndex + 1
                        local sid = ids[self.__gmSkillIndex]
                        if role:getSkill(sid) ~= nil then
                            self.__gmSkillSkipped = self.__gmSkillSkipped + 1
                        else
                            local okOne, errOne = pcall(function()
                                if Skill:getSkill(sid) == nil then
                                    error("资源里没有这门技能")
                                end
                                role:setSkill(sid, {id = sid, exp = 1})
                            end)
                            if okOne then
                                self.__gmSkillAdded = self.__gmSkillAdded + 1
                            else
                                self.__gmSkillFailed = self.__gmSkillFailed + 1
                                self.__gmSkillFirstError = self.__gmSkillFirstError
                                    or (sid .. "：" .. tostring(errOne))
                            end
                        end
                        n = n + 1
                    end
                end)
                RichPrint = oldRichPrint
                GM_SYNC_BUSY = oldSyncBusy
                if not okStep then
                    self.__gmSkillFailed = self.__gmSkillFailed + 1
                    self.__gmSkillFirstError = self.__gmSkillFirstError or tostring(errStep)
                end
                if self.__gmSkillIndex >= #ids then
                    finishBatch()
                end
            end

            local okSched, errSched = pcall(function()
                self.__gmSkillHandle = self:schedule(stepBatch, 0)
            end)
            if not okSched then
                finishBatch()
                PopText("批量技能调度失败：" .. tostring(errSched))
            end
        end
    )
    self:addButton(
        "清除所有技能",
        function()
            User:getRole():setAttr("skills", {})
            PopText("清除所有技能")
        end
    )

    self:addButton(
        "所有已拥有武学满级",
        function()
            local role = User:getRole()

            ---------------------------------------------------------------
            -- ① 先识别武学栏：一次扫全量技能表，产出互斥的两栏
            ---------------------------------------------------------------
            local okMap, skillMap = pcall(function() return Skill:getSkillMap() end)
            if not okMap or type(skillMap) ~= "table" then
                PopText("技能表读取失败，已中止")
                return
            end

            -- 配置里明确登记为「知识」的技能 id（兜底，不靠猜字段名）
            local knowledgeIds = {
                dushushizi     = true,  -- 读书识字
                duanzaozhishu  = true,  -- 锻造之术
                zhougongzhishu = true,  -- 周公之术
                changshengjue = true,  -- 长生诀
                changshengjueyang = true,  -- 长生诀(阳)
                changshengjueyin = true,  -- 长生诀(阴)
                shenzhaojing003 = true,  -- 灵照经
                wuxingdunfa= true,  -- 五行遁法
                zouxueshisijing = true,  -- 走穴十四经
                yirongshu = true,   -- 易容术
                zhengaoxuanjing = true,    --振槁玄经
                dankuixuangong = true, --丹匮玄功
                meridianConvert = true, --洞元录
                innatePointSwitch = true, --易天诀
                kwTransform = true, --溯源诀

            --下面是门派中的
                wuxianshu = true, --五仙书
                wudujing = true, --万灵经
                jiaohuajuehuo = true, --叫花绝活
                tiezhangbanggui = true, --伏龙山规
                daoxuexinfa = true, --道学心法
                zhengqijue = true, --正气诀
                tangmenmishu = true, --唐门秘术
                jiguananqi = true, --机关暗器
                chanzongxinfa = true, --禅宗心法
                stGammaSutra = true, --楞严宗典
                xingxiududian = true, --天狼毒典
                shenghuolingfa = true, --神教教义
                xingyunlu = true, --星陨录
                xiyudujing = true, --西域毒经
                shenmidushu = true, --神秘毒术
                sifangzalu = true, -- 四方杂录
                bingfazhance = true, --兵法战策
                dachengboregong = true, --大般若心法
                yangsheshu = true, --养蛇术
                yangxinjue = true, --养心决
                youmingjiaoyi = true, --幽冥教义
                shengsibu = true, --生死簿
                qinqishuhua = true, --琴棋书画
                mingjiaojiaoyi = true, --明教教义
                shalangjue = true, --杀浪决
                meirongshu = true, --美容术
                luoyuezhuanggui = true, --落月庄规
                guanxingshu = true, --观星术
                qimenwuxing = true, --奇门五行
                yongyemishu = true, -- 大梦心术
                luoyuejiaxun = true, -- 明心诀
                qufengshu = true, -- 驯蜂心术
                mizongxinfa = true, -- 禅学心法
                kuihuaxinfa=true, -- 向日心法
                dislodgeDistracting=true, -- 清净心经

            --下面是江湖中的没什么实际用处的
                liandanshu = true, -- 炼丹术
                lubanshu = true, -- 鲁班术
                qihuangzhishu = true, --岐黄之术
                mojiajiguanshu = true, -- 墨家机关术
                miaosuanzhishu = true, -- 庙算之术
                zhongzhizhishu = true, --种植之术
                zhuizongshu = true, --追踪术
                zhanxingshu = true, --占星术
                xiangmashu = true, --相马术
                xiangmianshu = true, --相面术
                wuzuoshu = true, --仵作术
                wumuyishu = true, --武穆遗书



                -- xisuijing   = true,  -- 洗髓经：按档里的实际 id 补
            }
            pcall(function()
                local SkillConst = require("app.models.skill.SkillConst")
                local ids = {
                    SkillConst:getZhiShiSkillParamContent("skillID_pointSwitch"),       -- 易天诀
                    SkillConst:getZhiShiSkillParamContent(SkillConst.ZhiShiSkillParams.SKILLID_TRANSFORM), -- 溯源诀
                }
                for _, id in ipairs(ids) do
                    if type(id) == "string" and id ~= "" then knowledgeIds[id] = true end
                end
            end)
            pcall(function()
                local pf = require("script.others.poisonformula")["peifang"]
                if type(pf) == "table" then
                    for _, row in pairs(pf) do
                        if row.type == 1 and type(row.belong) == "string" then
                            knowledgeIds[row.belong] = true   -- 毒药知识
                        end
                    end
                end
            end)

            -- 唯一需要按项目真名微调的地方：UI 分栏用的字段名
            local function inKnowledgeTab(sid, info)
                if type(info) ~= "table" then return knowledgeIds[sid] == true end
                -- ★ 2026-11-16：skill.lua 的真实分栏优先；wxclassify=zhishi 共 64 门。
                if info.wxclassify == "zhishi" then return true end
                local tab = info.type or info.skillType or info.tab or info.category
                if tab == "知识" then return true end
                if tab == "武学" then return false end
                -- 知识类特有 getMaxLv()（经验表只有 600 级）；普通武学走突破上限
                if type(info.getMaxLv) == "function" then return true end
                return knowledgeIds[sid] == true
            end

            local martialIds, knowledgeCount, martialCount = {}, 0, 0
            for key, info in pairs(skillMap) do
                -- skillMap 同时用 id 和中文名做键，只认值里的真 id
                local sid = type(info) == "table" and info.id or nil
                if type(sid) == "string" and sid ~= "" and martialIds[sid] == nil and knowledgeIds[sid] == nil then
                    local ok, isKn = pcall(inKnowledgeTab, sid, info)
                    if ok and isKn then
                        knowledgeIds[sid] = true
                        knowledgeCount = knowledgeCount + 1
                    else
                        martialIds[sid] = true
                        martialCount = martialCount + 1
                    end
                end
            end

            -- 自创武学不在 skillMap 里，但属于武学栏，补进白名单
            local owned = role:getSkills()
            for k, v in pairs(owned) do
                local sid = (type(v) == "table" and v.id) or k
                if type(sid) == "string" and string.find(sid, "userid_", 1, true) then
                    if martialIds[sid] == nil then
                        martialIds[sid] = true
                        martialCount = martialCount + 1
                    end
                end
            end

            -- 分栏识别失败时宁可不执行，避免把知识栏一起抬满
            if martialCount == 0 then
                PopText("武学栏识别为 0 门，已中止（请检查分栏字段名）")
                return
            end

            ---------------------------------------------------------------
            -- ② 只遍历「已拥有 ∩ 武学栏」，知识栏直接跳过
            ---------------------------------------------------------------
            local done, failed, skipped = 0, 0, 0
            for k, skill in pairs(owned) do
                local sid = (type(skill) == "table" and skill.id) or k
                if not martialIds[sid] then
                    skipped = skipped + 1
                else
                    local ok = pcall(function()
                        local maxLv = SkillHelper:getSkillLvLimit(role, sid)
                        maxLv = math.min(role:getLv(), maxLv)
                        local exp = SkillHelper:getExp(sid, maxLv)
                        SkillHelper:setSkillExp(role, sid, exp)
                    end)
                    if ok then done = done + 1 else failed = failed + 1 end
                end
            end
            PopText("武学栏满级：" .. done .. " 门"
                .. "（识别 " .. martialCount .. " 门，跳过知识栏 " .. skipped .. " 门）"
                .. (failed > 0 and ("，失败 " .. failed .. " 门") or ""))
        end
    )

    --[[--  第二种写法，利用上面那块知识类武学检索
    self:addButton(
        "所有已拥有武学满级",
        function()
            local role = User:getRole()
            local skills = role:getSkills()

            -- ① 先识别分栏：知识栏 = wxclassify=="zhishi"（skill.lua 实测 64 门）
            local knowledge, knCount = {}, 0
            for sid in pairs(KNOWLEDGE_SKILL_IDS) do
                knowledge[sid] = true
                knCount = knCount + 1
            end
            -- 运行时按真实字段再扫一遍，兜住索引外 / 后加的知识技能
            pcall(function()
                if type(Skill) == "table" and type(Skill.getSkillMap) == "function" then
                    local map = Skill:getSkillMap()
                    if type(map) == "table" then
                        for k, info in pairs(map) do
                            local sid = type(info) == "table" and info.id or nil
                            if type(sid) == "string" and type(info) == "table"
                               and info.wxclassify == "zhishi" and not knowledge[sid] then
                                knowledge[sid] = true
                                knCount = knCount + 1
                            end
                        end
                    end
                end
            end)

            -- ② 只处理武学栏；知识栏在这一步直接跳过，不再进 getExp
            local done, failed, skipped = 0, 0, 0
            for k, skill in pairs(skills) do
                if skill then
                    local sid = (type(skill) == "table" and skill.id) or k
                    if type(sid) ~= "string" then sid = tostring(sid) end
                    if knowledge[sid] then
                        skipped = skipped + 1
                    else
                        -- ★ 2026-10-28 保留：逐门 pcall，任何一门异常不影响后面
                        local ok = pcall(function()
                            local maxLv = SkillHelper:getSkillLvLimit(role, sid)
                            maxLv = math.min(role:getLv(), maxLv)
                            local exp = SkillHelper:getExp(sid, maxLv)
                            SkillHelper:setSkillExp(role, sid, exp)
                        end)
                        if ok then done = done + 1 else failed = failed + 1 end
                    end
                end
            end
            PopText("所有已拥有武学满级：" .. done .. " 门"
                .. "（跳过知识栏 " .. skipped .. " 门，识别知识 " .. knCount .. " 门）"
                .. (failed > 0 and ("，失败 " .. failed .. " 门") or ""))
        end
    )
    ]]--

    --[[--  原来的写法会把知识类武学也算进去
    self:addButton(
        "所有已拥有武学满级",
        function()
            local role = User:getRole()
            local skills = role:getSkills()
            local done, failed = 0, 0
            for k, skill in pairs(skills) do
                if skill then
                    -- ★ 2026-10-28：逐门 pcall。易天诀等知识类的经验表只有
                    --   600 级，旧写法一旦某门 getExp 抛错，整个循环中断，
                    --   后面的武学全部拿不到经验。
                    local ok = pcall(function()
                        local maxLv = SkillHelper:getSkillLvLimit(role, skill.id)
                        maxLv = math.min(role:getLv(), maxLv)
                        local exp = SkillHelper:getExp(skill.id, maxLv)
                        SkillHelper:setSkillExp(role, skill.id, exp)
                    end)
                    if ok then done = done + 1 else failed = failed + 1 end
                end
            end
            PopText("所有已拥有武学满级：" .. done .. " 门"
                .. (failed > 0 and ("（失败 " .. failed .. " 门）") or ""))
        end
    )
    ]]--

    self:addButton("打印自创武学对应id",function()
        local role = User:getRole()
        local selfCreatedSkillData = role:getSelfCreatedSkillSystem():getCreatedSkillData()
        print("--------自创武学id-------")
        for skillDataId, v in pairs(selfCreatedSkillData) do
            print(v.name, SkillHelper:selfCreatedSkillDataIdToSkillId(role:getAttr("userid"),skillDataId))
        end
    end)

    self:addEditor(
        "删除技能",
        "技能ID#技能ID",
        function(editBox, text)
            if text == "" then
                PopText("请输入正确字符！！")
                return
            end
            
            local player = User:getRole()

            local skillInfoArray = string.split(text, "#")

            for i, skillId in ipairs(skillInfoArray) do
                if player:getSkill(skillId) then 
                    local isTure = player:removeSkill(skillId)
                    if isTure then
                        PopText(skillId.."删除成功")
                    end
                else
                    PopText("没有技能"..skillId)
                end
            end
        end
    )

    -- ★ 三个技能编辑器共用：中文名/Id 检索 → 候选 → 输入数值 → 执行
    local function applySkillOp(mode, skillId, n)
        local role = User:getRole()
        local nm = SKILL_NAME_DB[skillId] or skillId
        if mode == "exp" then
            SkillHelper:setSkillExp(role, skillId, n)
            PopText("设置经验：" .. nm .. " [" .. skillId .. "] " .. n)
        elseif mode == "lv" then
            SkillHelper:setSkillLv(role, skillId, n)
            PopText("设置等级：" .. nm .. " [" .. skillId .. "] " .. n)
        elseif mode == "addExp" then
            if n < 0 then
                PopText("增加经验值不可小于0")
                return
            end
            SkillHelper:addSkillExp(role, skillId, n)
            PopText("增加经验：" .. nm .. " [" .. skillId .. "] +" .. n)
        end
    end

    local SKILL_CAP = 60
    local openSkillValueInput

    local function showSkillCandidates(keyword, defaultVal, mode, label, allowRaw)
        local hits = findSkillsByName(keyword)
        if #hits == 0 then
            self.ListView:removeAllItems()
            self:addButton("← 返回（重新输入）", function()
                self:playerSkillModify()
            end)
            if allowRaw then
                self:addButton(
                    "无匹配，按原Id执行 " .. label .. " " .. defaultVal,
                    function() applySkillOp(mode, keyword, defaultVal) end
                )
            else
                self:addButton("没有匹配「" .. keyword .. "」的武学，请换关键字或填武学 Id", function() end)
            end
            return
        end

        self.ListView:removeAllItems()
        self:addButton("← 返回（重新输入）", function()
            self:playerSkillModify()
        end)
        self:addButton(
            label .. "：匹配「" .. keyword .. "」共 " .. #hits .. " 条，预填 " .. defaultVal
                .. "；点候选输入数值"
                .. (#hits > SKILL_CAP and ("，先列前 " .. SKILL_CAP .. " 条，请缩小关键字") or ""),
            function() end
        )
        for i = 1, math.min(#hits, SKILL_CAP) do
            local h = hits[i]
            self:addButton(h.name .. "  [" .. h.id .. "]", function()
                openSkillValueInput(h, defaultVal, mode, label, keyword)
            end)
        end
    end

    openSkillValueInput = function(h, defaultVal, mode, label, keyword)
        local hint = "输入" .. label .. "：默认 " .. defaultVal .. "，留空用默认"
        self.ListView:removeAllItems()
        self:addButton("← 返回候选列表", function()
            showSkillCandidates(keyword, defaultVal, mode, label, false)
        end)
        self:addButton("← 返回（重新输入）", function()
            self:playerSkillModify()
        end)
        self:addButton(
            "武学：" .. h.name .. "  [" .. h.id .. "]  ｜ " .. label .. "，执行后留在本页",
            function() end
        )
        self:addEditor(
            "输入" .. label .. "：" .. h.name,
            hint,
            function(editBox, text)
                -- addEditor 第二参数可能是占位提示，也可能是默认填入文本，两种都兼容
                local s = tostring(text or "")
                local n = defaultVal
                if s ~= "" and s ~= hint then n = tonumber(s) end
                if n == nil then
                    PopText("请输入正确数值：" .. s)
                    return
                end
                applySkillOp(mode, h.id, n)
            end
        )
    end

    local function onSkillSearch(text, mode, label)
        if text == nil or text == "" then
            PopText("请输入正确参数")
            return
        end
        local parts = string.split(tostring(text):gsub("＃", "#"), "#")
        local keyword = (parts[1] or ""):gsub("^%s+", ""):gsub("%s+$", "")
        local rawVal = tonumber(parts[2])
        if keyword == "" then
            PopText("请输入正确参数：" .. tostring(text))
            return
        end
        local isId = SKILL_NAME_DB[keyword] ~= nil
        local asciiId = (not isId) and keyword:match("^[A-Za-z0-9_]+$") ~= nil
        -- ① 直接填 Id + 数值：老行为，立即执行（含自创武学 userid_xxx）
        if (isId or asciiId) and rawVal ~= nil then
            applySkillOp(mode, keyword, rawVal)
            return
        end
        -- ② 中文名 / 模糊：列候选 → 点候选 → 输入数值
        showSkillCandidates(keyword, rawVal or 1, mode, label, isId or asciiId)
    end

    self:addEditor(
        "设置玩家技能经验",
        "中文名或Id#经验，如 明王圣法#15005001（只填名字列候选）",
        function(editBox, text) onSkillSearch(text, "exp", "技能经验") end
    )

    self:addEditor(
        "设置玩家技能等级",
        "中文名或Id#等级，如 明王圣法#500",
        function(editBox, text) onSkillSearch(text, "lv", "技能等级") end
    )

    self:addEditor(
        "增加玩家技能经验",
        "中文名或Id#增加经验，如 明王圣法#10000（不可为负）",
        function(editBox, text) onSkillSearch(text, "addExp", "增加经验") end
    )
end

    --[[-- 原来的写法只能输代码
    self:addEditor(
        "设置玩家技能经验",
        "技能ID#技能经验",
        function(editBox, text)
            if text == "" then
                PopText("请输入正确字符！！")
                return
            end

            local skillInfoArray = string.split(text, "#")

            local skillId = skillInfoArray[1]

            local exp = tonumber(skillInfoArray[2])

            SkillHelper:setSkillExp(User:getRole(), skillId, exp)
        end
    )

    self:addEditor(
        "设置玩家技能等级",
        "技能ID#技能等级",
        function(editBox, text)
            if text == "" then
                PopText("请输入正确字符！！")
                return
            end

            local skillInfoArray = string.split(text, "#")

            local skillId = skillInfoArray[1]

            local lv = tonumber(skillInfoArray[2])

            SkillHelper:setSkillLv(User:getRole(), skillId, lv)
        end
    )

    self:addEditor(
        "增加玩家技能经验",
        "技能ID#增加技能经验",
        function(editBox, text)
            if text == "" then
                PopText("请输入正确字符！！")
                return
            end

            local skillInfoArray = string.split(text, "#")

            local skillId = skillInfoArray[1]

            local addExp = tonumber(skillInfoArray[2])

            if addExp < 0 then
                error("增加经验值不可小于0")
            end
            
            SkillHelper:addSkillExp(User:getRole(), skillId, addExp)
        end
    )
end
]]--

function TestFuncLayer:playerSkillZhaoModify()
    self.ListView:removeAllItems()
    
    self:addButton(
        "返回",
        function()
            self:playerSkillButtons()
        end
    )

    self:addEditor(
        "设置招式熟练度",
        "招式id;熟练度(为修改后的值，0代表删除)",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local str = string.split(text, ";")
            local zhaoId = str[1]
            local value = tonumber(str[2])
        
            if zhaoId == nil then
                PopText("请输入正确的招式id")
                return
            end

            Skill:getActiveZhao(zhaoId)

            if value == nil or value < 0 then
                PopText("请输入正确的熟练度值")
                return
            end

            local role = User:getRole()
            local activeZhaos = role:getAttr("activeZhaos")

            if value == 0 then
                activeZhaos[zhaoId] = nil
                PopText("成功删除当前招式！")
                return
            end

            local maxLv = role:getSkillBreakThroughSystem():getZhaoLvLimit(zhaoId)
            local maxExp = role:getZhaoExpLimit(zhaoId, maxLv)
            value = math.min(value, maxExp)
            value = math.max(value, 1)

            activeZhaos[zhaoId] = {id = zhaoId, exp = value}
            PopText("成功设置当前招式熟练度为"..tostring(value))
        end
    )

    self:addButton(
        "所有已拥有武学主动技能招式满级",
        function()
            local role = User:getRole()
            local done, failed, firstError = 0, 0, nil
            -- ★ 2026-11-23（玩家反馈仍然"点了没反应"）：
            --   1) `role:getSkills()` / 取表本身也可能抛错，原先在 pcall 之外
            --      ⇒ 整个按钮回调中断，连 PopText 都没有。现在整体 pcall。
            --   2) 招式上限以突破系统为准（`getSkillBreakThroughSystem`
            --      才是 11 重口径），普通 `getZhaoLvLimit` 在武学等级低时只给 0~5。
            --   3) 写满后立刻上传，避免下次自动同步用服务端旧档覆盖。
            local okAll, errAll = pcall(function()
                local skills = role:getSkills() or {}
                for skillId, _ in pairs(skills) do
                    local ok = pcall(function()
                        local zhaoList = Skill:getSkillZhaoList(skillId)
                        for _, zhao in ipairs(zhaoList or {}) do
                            local zhaoId = zhao:getId()
                            local maxLv = role:getSkillBreakThroughSystem():getZhaoLvLimit(zhaoId)
                            maxLv = math.max(tonumber(maxLv) or 0,
                                tonumber(role:getZhaoLvLimit(zhaoId)) or 0, 1)
                            local maxExp = math.max(
                                tonumber(role:getZhaoExpLimit(zhaoId, maxLv)) or 0, 1)
                            role:setSkillZhao(zhaoId, {id = zhaoId, exp = maxExp})
                            done = done + 1
                        end
                    end)
                    if not ok then
                        failed = failed + 1
                    end
                end
            end)
            if not okAll then
                firstError = tostring(errAll)
            end
            pcall(function() role:updateActiveZhaoStatus() end)
            PopText("主动技能招式已满级：" .. tostring(done) .. " 个"
                .. (failed > 0 and ("，失败 " .. tostring(failed) .. " 门") or "")
                .. (firstError and ("；错误：" .. firstError) or ""))
            self:syncRoleToServer(false)
        end
    )
end


function TestFuncLayer:playerModify()
    self.ListView:removeAllItems()

    self:addButton(
        "功绩+10000",
        function()
            HttpManagerEx:updateCurrencyByType(
                "add",
                "zjjifen",
                10000,
                nil,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if Helper:getDef(data.zjjifen, 0) == 0 then
                            PopText("您今日所得功绩已达上限")
                        else
                            PopText("功绩+" .. tostring(data.zjjifen))
                        end
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "功绩-10000",
        function()
            HttpManagerEx:updateCurrencyByType(
                "remove",
                "zjjifen",
                10000,
                nil,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if Helper:getDef(data.zjjifen, 0) == 0 then
                            PopText("您今日所得功绩已达上限")
                        else
                            PopText("功绩-" .. tostring(data.zjjifen))
                        end
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "美容丸初始化记录清除",
        function()
            HttpManagerEx:testDeleteMeiRongWanInit(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("清除成功")
                    else
                        PopText("清除失败")
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "增加神照经道具",
        function()
            local role = User:getRole()
            if role:getAttr("weight") - #role:getItems() < 1 then
                PopText("背包已满，无法获取")
                return
            end
            HttpManagerEx:testExchangeGoods(
                "szjdj2", 1,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        role:addItemCount("szjdj2", 1)
                        PopText("获得信笺道具")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "一键增加武学突破相关货币各1000",
        function()
            HttpManagerEx:testAddMartialCurrency(User:getRole():getCurrencyVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data.currencyVersion then
                            User:getRole():setCurrencyVersion(data.currencyVersion)
                        end
                        PopText("添加成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "一键增加招式突破相关道具各1000",
        function()
            HttpManagerEx:testAddZhaoBreItems(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("添加成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    -- ★ 2026-10-25（一键满材料）：锻造/淬炼各一套 ×99，服务端 test_exchange_goods
    --   的特殊 id（forge_all / refine_all）一次发齐。
    local function fillMaterials(itemId, label)
        HttpManagerEx:testExchangeGoods(itemId, 1, function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                PopText(label .. "已发齐：" .. tostring(data and data.granted or "?") .. " 种 ×99")
            else
                PopText(errmsg or "添加失败")
            end
        end, IS_SHOW_WAITING)
    end

    self:addButton(
        "一键添加满锻造材料",
        function()
            fillMaterials("forge_all", "锻造材料")
        end
    )

    self:addButton(
        "一键添加满淬炼材料",
        function()
            fillMaterials("refine_all", "淬炼材料")
        end
    )

    self:addButton(
        "一键师门建设满级+最高名位",
        function()
            HttpManagerEx:testExchangeGoods("sectbuild_max", 1, function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    PopText("师门建设已满级：" .. tostring(data and data.buildings or "?") .. " 建筑，名位全满")
                else
                    PopText(errmsg or "操作失败")
                end
            end, IS_SHOW_WAITING)
        end
    )

    -- ★ 2026-10-25（GM「一键去除武学限制」）按钮已放到「武学相关」分类
    --   （TestFuncLayer:playerSkillButtons）——那边才是武学功能该待的地方。

    local function addCurrency(id, num, action)
        local currencyVersion = User:getRole():getCurrencyVersion()
        HttpManagerEx:testCurrency(id, num, action, currencyVersion, function(status, errcode, errmsg, data, isEncrypted)
                if status == 200 and errcode == 0 then
                    if data.dataVer then
                        User:getRole():setCurrencyVersion(data.dataVer)
                    end
                    -- ★★ 2026-11-07（GM 改元宝后存档对账 409）：
                    --   这个面板以前只改服务端钱包，角色档仍是旧值；下次上传
                    --   就被判「客户端与服务器同时改同一币种」。服务端回传
                    --   balance 后立刻写回本地（setAttr 同时递增 walletSync
                    --   sequence），两边从源头保持一致。
                    local balance = tonumber(data.balance)
                    local changedId = data.currencyId or id
                    local role = User:getRole()
                    if balance ~= nil and role and changedId then
                        role:setAttr(changedId, balance)
                    end

                    PopText("修改成功！")
                end
            end,
        IS_SHOW_WAITING)
    end

    self:addButton("货币管理资源",function()
        self.ListView:removeAllItems()

        self:addButton(
            "返回",
            function()
                self:playerModify()
            end
        )
        local list = CurrencyUtil:getCurrencyList()

        for __, currencyId in ipairs(list) do
            self:addEditor(
                "修改"..CurrencyUtil:getCurrencyName(currencyId).."数量",
                "数量#加（add）减(remove)（50#add、50#remove）",
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数" .. text)
                        return
                    end

                    local info = string.split(text, "#")
                    if (tonumber(info[1]) == nil or tonumber(info[1]) == 0) or (info[2] ~= "add" and info[2] ~= "remove") then
                        PopText("请输入正确参数" .. text)
                        return
                    end

                    addCurrency(currencyId, tonumber(info[1]), info[2])
                end
            )
        end
    end)

    local currencyVersion = User:getRole():getCurrencyVersion()
    self:addEditor(
        "修改货币版本",
        "当前版本:"..tostring(currencyVersion),
        function(editBox, text)
            if text == nil or text == "" or tonumber(text) == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            User:getRole():setCurrencyVersion(tonumber(text))
            PopText("货币版本修改成功！")
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:playerSkillButtons()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    -- ★ 2026-10-25（GM「一键去除武学限制」）==========================================
    --   老板诉求：「一键去除所有武学主动技能的限制（比如迷之剑法这类，武学有许多
    --   特殊和废案武学，限制主要都在这上面）」。
    --
    --   武学的限制实际分四层，各层归属（客户端判定，全部由 GmSkillLimit 统一短路）：
    --     ① 招式学习条件  ActiveZhao:learnCondition
    --        —— 武功等级 / 属性 / 门派 / 是否已准备 / 备用武器，
    --           以及「此招式只能通过书页习得」(learnMethod==1，1947 条)的硬限制
    --        → client_fz/.../models/skill/ActiveZhao.lua
    --     ② 主动技使用条件  BasicFightActiveSkill:isMeetUseCondition
    --        —— 属性门槛 / 门派匹配 / 装备技能 / 使用武学 / 前置武学等级 / 武器类型
    --           （这一处是「战斗释放」与「准备武学」面板的**共同入口**，改一处覆盖两层）
    --        → client_ink/.../FightSkill/BasicFightActiveSkill.lua
    --     ③ 准备武学的门派/外门/心法等级限制  RolePrepareSkill:skillCanEquipByFamily
    --        —— 外门武学（既非江湖武学也非本门武学 ⇒ 迷之剑法这类废案武学就是这类）
    --           要论武堂名位 + 外门数量上限 + 门派心法等级才准装备
    --        → client_ink/.../RolePrepareSkill/RolePrepareSkill.lua
    --     ④ 登录时强制卸下外门武学  RolePrepareSkill:repairPrepareSkill
    --        —— 官方会在登录时把不合规的外门武学全部卸掉（ControllLayer:2829 调用），
    --           这是废案武学用不了的**头号原因**
    --        → 同 ③
    --
    --   开关状态存在 role._flags（**存档里已有的字段**）⇒ 天然持久，重登仍生效；
    --   关掉开关就完全恢复官方行为。
    local GmSkillLimit = require("app.models.skill.GmSkillLimit")

    self:addButton(
        "武学限制：点击切换（开/关）",
        function()
            local on = GmSkillLimit:toggle()
            PopText(on and "已开启：所有武学限制解除" or "已关闭：恢复官方武学限制")
        end
    )


    -- ★ 2026-10-25：一次性清洗**旧存档**里已经被写坏的中文名脏条目。
    --   判据：`role.skills` 的键 K 若能在 skillMap 查到、但查到的对象 `info.id ~= K`
    --        ⇒ K 是**中文名/别名**（不是真技能 id）⇒ 一定是脏条目，删掉。
    --   注意：自创武学（id 形如 "userid_xxx"）不在 skillMap 里 ⇒ 查不到 ⇒ **保留**。
    self:addButton(
        "清洗武学存档（删中文名重复条目）",
        function()
            local role = User:getRole()
            if role == nil then
                PopText("取不到角色")
                return
            end

            local okSkill, Skill = pcall(function()
                return require("app.models.skill.Skill")
            end)
            if not okSkill or Skill == nil then
                PopText("技能模块加载失败")
                return
            end

            local okMap, skillMap = pcall(function()
                return Skill:getSkillMap()
            end)
            if not okMap or type(skillMap) ~= "table" then
                PopText("技能表读取失败")
                return
            end

            local skills = role.skills
            if type(skills) ~= "table" then
                PopText("存档里没有 skills 字段")
                return
            end

            local junk, kept, realCount = {}, 0, 0
            for k, v in pairs(skills) do
                local info = skillMap[k]
                if type(info) == "table" and type(info.id) == "string" and info.id ~= k then
                    -- ★ K 是中文名/别名键，不是真技能 id ⇒ 脏条目
                    junk[#junk + 1] = k
                else
                    kept = kept + 1
                    if type(info) == "table" and type(info.id) == "string" and info.id == k then
                        realCount = realCount + 1
                    end
                end
            end

            if #junk == 0 then
                PopText("无需清洗：当前存档 " .. tostring(kept) .. " 条技能，没有中文名脏条目")
                return
            end

            -- 逐条删（不走 setSkill，避免触发等级提示与存档安全表的写入钩子）
            local removed = 0
            for _, k in ipairs(junk) do
                if pcall(function()
                    skills[k] = nil
                end) then
                    removed = removed + 1
                end
            end

            PopText(
                "清洗完成：删除中文名脏条目 " .. tostring(removed) .. " 条；"
                .. "剩余真实武学 " .. tostring(realCount) .. " 门"
            )
        end
    )

    self:addButton("取消准备武学时师门相关限制条件",function()
        local role = User:getRole()
        local RolePrepareSkill = require("app.views.layer.DebugLayer.RolePrepareSkill.TestRolePrepareSkill")
		role.__prepareSkillModel = RolePrepareSkill:create(role)
        PopText("成功取消准备武学时师门相关限制条件")
    end)

    self:addButton("恢复准备武学时师门相关限制条件",function()
        local role = User:getRole()
        local RolePrepareSkill = require("app.models.RolePrepareSkill.RolePrepareSkill")
		role.__prepareSkillModel = RolePrepareSkill:create(role)
        PopText("成功恢复准备武学时师门相关限制条件")
    end)

    self:addButton(
        "清除基本武学修复标记",
        function()
            User:getRole():setInheritFlag("__repairRoleSkillData", nil)
        end
    )

    self:addButton("模拟自创武学旧版练功",function()
        local role = User:getRole()
        local isLianGong = role:getLianGongSystem():isLianGonging()
        if isLianGong then
            PopText("请先停止练功")
            return
        end
    
        self:simulateOldLianGong()
    end)
    
    self:addButton("模拟自创武学旧版修炼",function()
        local role = User:getRole()
        local isXiuLianing = role:getXiuLianSystem():isXiuLianing()
        if isXiuLianing then
            PopText("请先停止修炼")
            return
        end
        self:simulateOldXiuLian()
    end)

    local SkillConst = require("app.models.skill.SkillConst")
    local baseNaturalSkill = Skill:getSkill(SkillConst:getZhiShiSkillParamContent("skillID_pointSwitch"))
    local naturalSkillName = baseNaturalSkill.name
    self:addButton(
        tostring(naturalSkillName) .. "相关",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "清除玩家存档方案",
                function()
                    local role = User:getRole()
                    role:setAttr("naturalAttrPlan", nil)
                    assert(role.naturalAttrPlan == nil, "清除失败")
                    PopText("清除成功")
                end
            )

            self:addButton(
                "先天属性分配方案UI展示",
                function()
                    local NaturalAttrUtil = require("app.models.role.attr.NaturalAttributePlan.NaturalAttrUtil")
                    NaturalAttrUtil:showPlayerCurrentNaturalAdjustmentPlanLayer()
                end
            )

            self:addButton(
                "返回",
                function()
                    self:playerSkillButtons()
                end
            )
        end
    )


    self:addButton(
        "修改玩家武学",
        function()
            self:playerSkillModify()
        end
    )

    self:addButton(
        "修改玩家主动技能",
        function()
            self:playerSkillZhaoModify()
        end
    )

    self:addEditor(
        "武学详情界面测试",
        "武学id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            PopupLayerController:showLayer(
                "BasicSkillDetailPresenter",
                function(layer)
                    layer:showLayer(User:getRole(), text)
                end
            )
        end
    )

    self:addButton(
        "学会周公之术",
        function()
            local role = User:getRole()
            local roleSkill = role:getSkill("zhougongzhishu")

            if MapIsEmpty(roleSkill) == false then
                PopText("已经学会周公之术")
                return
            end
            local success = role:addZhouGongZhiShuExp(1)
            if success then
                PopText("学会周公之术")
            else
                PopText("有问题")
            end
        end
    )

    self:addButton(
        "周公之术突破",
        function()
            local role = User:getRole()
            local success = role:breakZhouGongZhiShuLvLimit()
            if success then
                PopText("周公之术突破成功")
            else
                PopText("未满足周公之术突破条件")
            end
        end
    )

    self:addButton(
        "周公之术经验添加10000",
        function()
            local role = User:getRole()
            local success = role:addZhouGongZhiShuExp(10000)
            if success then
                PopText("周公之术经验添加成功")
            end
        end
    )

    self:addEditor(
        "周公之术经验增加",
        "exp",
        function(editBox, text)
            local exp = tonumber(text)

            local role = User:getRole()
            local success = role:addZhouGongZhiShuExp(exp)
            if success then
                PopText("周公之术经验添加成功")
            end
        end
    )

    self:addButton(
        "学会溯源诀",
        function()
            local role = User:getRole()
            local SkillConst = require("app.models.skill.SkillConst")
            local skillId = SkillConst:getZhiShiSkillParamContent(SkillConst.ZhiShiSkillParams.SKILLID_TRANSFORM)
            local roleSkill = role:getSkill(skillId)

            if MapIsEmpty(roleSkill) == false then
                PopText("已经学会溯源诀")
            else
                roleSkill = {id = skillId, exp = 1}
                PopText("学会溯源诀")
            end
        end
    )

    self:addEditor(
        "溯源诀经验设置",
        "exp",
        function(editBox, text)
            local role = User:getRole()
            local SkillConst = require("app.models.skill.SkillConst")
            local skillId = SkillConst:getZhiShiSkillParamContent(SkillConst.ZhiShiSkillParams.SKILLID_TRANSFORM)
            local roleSkill = role:getSkill(skillId)
            local exp = tonumber(text)

            roleSkill.exp = exp
        end
    )

    self:addButton(
        "易容术冷却时间置为0",
        function()
            local role = User:getRole()
            role.polymorph.cdTime = 0
            role.polymorph.endTime = 0
        end
    )

    self:addButton(
        "易容术阴阳嬗变冷却时间置为0",
        function()
            local role = User:getRole()
            role.polymorph.genderTransCdTime = 0
        end
    )

    
    self:addButton(
        "走穴十四经",
        function()
            self:setZouXue()
        end
    )

    self:addButton(
        "重置神照经",
        function()
            local role = User:getRole()
            role:setDayFlag("benrichuangong", 0)
            role:setInheritFlag("chuangongcishu", 0)
            role:setInheritFlag("szjqzrw", 0)
            role:setInheritFlag("jinbixiaomen", 0)
            role:setInheritFlag("szjwb", 0)
            role:setInheritFlag("szjhlel", 0)
            role:setInheritFlag("szjcgwc", 0)
            role:setInheritFlag("szjsw", 0)
            role:setInheritFlag("szjqzrwts", 0)
            role:setInheritFlag("szjtspd", 0)
            role:setInheritFlag("szjmrts", 0)
            role:removeSkill("shenzhaojing001")
            role:removeSkill("shenzhaojing002")
            role:removeSkill("shenzhaojing003")
            PopText("重置成功")
        end
    )

    self:addButton(
        "清除长生决阴阳交换CD",
        function()
            User:getRole():setFlag("阴阳交换时间", 0)
            PopText("清除成功")
        end
    )

    self:addButton(
        "清除技能系统版本",
        function()
            local role = User:getRole()
            role:setAttr("skillSysVer", 0)
        end
    )
end

function TestFuncLayer:simulateOldLianGong()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:playerSkillButtons()
        end
    )

    local role = User:getRole()
    local selfCreatedSkillData = role:getSelfCreatedSkillSystem():getCreatedSkillData()
    for id, v in pairs(selfCreatedSkillData) do
        self:addButton(
            v.name,
            function()
                self.ListView:removeAllItems()

                self:addButton(
                    "返回",
                    function()
                        self:simulateOldLianGong()
                    end
                )
                self:addEditor(
                    "设置练功时长",
                    "time",
                    function(editBox, text)
                        role:setFlag("当前武功", tostring(v.id))
                        role:setFlag("练功时间", GetTime() - tonumber(text))
                        role:setRoleCurrState(ROLE_CURR_STATE_LIANGONG)
                        role:setInheritFlag("stopOldLianGong", 0)

                        local selfCreatingSkill = role:getSelfCreatedSkillSystem():getCreatedSkillBySkillDataId(v.id)

                        if selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_QUANJIAO then
                            role.skillPrepare["quanjiao1"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_JIAN then
                            role.skillPrepare["jianfa"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_DAO then
                            role.skillPrepare["daofa"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_GUN then
                            role.skillPrepare["gunfa"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_ANQI then 
                            role.skillPrepare["anqi"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_BIANFA then 
                            role.skillPrepare["bianfa"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_SHUANGCHI then 
                            role.skillPrepare["shuangchi"] =v.id
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_QIN then 
                            role.skillPrepare["qinfa"] =v.id
                        end

                        PopText("设置成功，重启游戏即可结算")
                    end
                )

                self:addButton(
                    "模拟结束",
                    function()
                        SkillHelper:changeRoleSelfCreatedSkillId(role)
                        role:lianGong()
                        role:stopLianGong()
                        role:setInheritFlag("stopOldLianGong", 1)
                    end
                )

                self:addButton("生成BUG_1007885所需数据",function ()
                    local InitSomeOldRoleData = require("app.views.layer.DebugLayer.TestData.InitSomeOldRoleData")

                    InitSomeOldRoleData.initRoleData_Bug1007885(role,v.id)
                end)
            end
        )
    end
end

function TestFuncLayer:simulateOldXiuLian()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:playerSkillButtons()
        end
    )

    local role = User:getRole()
    local selfCreatedSkillData = role:getSelfCreatedSkillSystem():getCreatedSkillData()
    for id, v in pairs(selfCreatedSkillData) do
        self:addButton(
            v.name,
            function()
                self.ListView:removeAllItems()

                self:addButton(
                    "返回",
                    function()
                        self:simulateOldXiuLian()
                    end
                )
                self:addEditor(
                    "设置时长",
                    "time",
                    function(editBox, text)
                        local xiuLianData = {}
                        xiuLianData.skillId = v.id
                        xiuLianData.startTime = GetTime() - tonumber(text)
                        xiuLianData.endTime = GetTime() + 900000
                        xiuLianData.jjId = "jiaren005"
                        xiuLianData.durable = 9999
                        role:setAttr("xiuLianData", xiuLianData)
                        role:setRoleCurrState(ROLE_CURR_STATE_XIULIAN)

                        local selfCreatingSkill = role:getSelfCreatedSkillSystem():getCreatedSkillBySkillDataId(v.id)

                        if selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_QUANJIAO then
                            role:setFlag("武功修炼类型","quanjiao1")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_JIAN then
                            role:setFlag("武功修炼类型","jianfa")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_DAO then
                            role:setFlag("武功修炼类型","daofa")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_GUN then
                            role:setFlag("武功修炼类型","gunfa")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_ANQI then 
                            role:setFlag("武功修炼类型","anqi")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_BIANFA then 
                            role:setFlag("武功修炼类型","bianfa")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_SHUANGCHI then 
                            role:setFlag("武功修炼类型","shuangchi")
                        elseif selfCreatingSkill:getMethods() == SKILL_METHOD_TYPE_QIN then 
                            role:setFlag("武功修炼类型","qinfa")
                        end

                        PopText("设置成功，模拟结束即可结算")
                    end
                )

                self:addButton(
                    "模拟结束",
                    function()
                        role:setInheritFlag("stopOldXiuLian", 0)
                        SkillHelper:changeRoleSelfCreatedSkillId(role)
                        role:setInheritFlag("stopOldXiuLian", 1)
                        role:xiuLian()
                    end
                )
            end
        )
    end
end

function TestFuncLayer:breakSkillButtons()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addEditor(
        "清除武学突破数据",
        "武学id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local role = User:getRole()

            local skillBreakData = role:getAttr("skillBreakData")

            skillBreakData[text] = nil
        end
    )
end

function TestFuncLayer:departFromFamily()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )



    -- ★ 2026-10-26：一键恢复「游侠（无门派）」——私服测试误拜师时用
    --   只 setAttr 不会立刻写服务端；顺手触发一次存档上传，避免重登被打回。
    self:addButton("设置门派为游侠（无门派）", function()
        local role = User:getRole()
        role:setAttr("family", {name = "youxia"})
        if Account and Account.uploadUserData then
            Account:uploadUserData(EMPTY_FUNC, false, false)
        end
        PopText("已设为游侠（无门派），已上传存档")
    end)

    self:addButton("开始叛师任务",function()
        local DepartFromFamily = require("app.models.departFromFamily.DepartFromFamily")
        local departFromFamily = DepartFromFamily:create()
        departFromFamily:setRole(User:getRole())
        departFromFamily:startLeaveTask()
        PopText("开始叛师任务")
    end)

    self:addButton("播放叛师任务结局动画",function()
        local DepartFromFamily = require("app.models.departFromFamily.DepartFromFamily")
        local departFromFamily = DepartFromFamily:create()
        departFromFamily:setRole(User:getRole())
        local anims = departFromFamily:getLeaveAnim()

        if MapIsEmpty(anims) == false then
            PopupLayerController:showLayer("DepartFromFamilyTextAnimLayer",function(layer)
                layer:setAnimInfo(anims)
                layer:showLayer()
            end)
        end
    end)

    self:addButton("重置叛师任务开始标记",function()
        local role = User:getRole()
        local flag = GameConst:getConfigValue("departFromFamilyTask_startFlag")
        role:setFlag(flag, nil)
        PopText("重置成功")
    end)

    self:addEditor(
                "设置叛师结局",
                "结局标记值（2,3,4,5...）",
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数" .. text)
                        return
                    end

                    local role = User:getRole()
                    local flag = GameConst:getConfigValue("departFromFamilyTask_startFlag")
                    role:setFlag(flag, tonumber(text))
                    PopText("设置成功")
                end
            )
    
    
end

function TestFuncLayer:decorativeBoxFunc()
    self.ListView:removeAllItems()

    local MaskResManager = require("app.models.mask.MaskResManager")

    self:addButton(
        "一键添加所有面具",
        function()
            local role = User:getRole()
            local list = MaskResManager:getAllMaskIdAndMaxLv()
            local count = #list

            role:setAttr("decorativeLimit",count+1)

            for i,v in ipairs(list) do
                role:addDecorative(v.id,1)

                for i=1,v.lv - 1 do
                    if not role:getMaskSystem():addMaskLv(v.id) then
                        break
                    end
                end
            end

            PopText("添加成功 共添加"..count.."个面具")
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:cheatHelper()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton("角色潜能丹记录清空",function()
        local QianNengDanUseRecord = require("app.models.Record.QianNengDanUseRecord.QianNengDanUseRecord")
        QianNengDanUseRecord:testClearBaseData(User:getRole())
        PopText("成功清空！！！")
    end)

    self:addTimeEditor(
        "修改角色潜能丹调整节点时间",
        function(item)            
            local year = Helper:getDef(tonumber(item:getChildByTag(770):getText()), tonumber(item:getChildByTag(770):getPlaceHolder()))
            local month = Helper:getDef(tonumber(item:getChildByTag(771):getText()), tonumber(item:getChildByTag(771):getPlaceHolder()))
            local day = Helper:getDef(tonumber(item:getChildByTag(772):getText()), tonumber(item:getChildByTag(772):getPlaceHolder()))
            local hour = Helper:getDef(tonumber(item:getChildByTag(773):getText()), tonumber(item:getChildByTag(773):getPlaceHolder()))
            local minute = Helper:getDef(tonumber(item:getChildByTag(774):getText()), tonumber(item:getChildByTag(774):getPlaceHolder()))
            
            local time = {
                year = year,
                month = month,
                day = day,
                hour = hour,
                min = minute
            }

            local QianNengDanUseRecord = require("app.models.Record.QianNengDanUseRecord.QianNengDanUseRecord")
            QianNengDanUseRecord:testClearBaseData(User:getRole())
            QianNengDanUseRecord:testSetStartRecordTime(os.time(time))
            QianNengDanUseRecord:initBaseData(User:getRole())
            
            Helper:print_lua_table(time)
            print(os.time(time))
            
            PopText("角色潜能丹调整节点时间设置成功" .. Helper:date("%x %X", os.time(time)));
            PopText("角色潜能丹记录清空！")
        end
    )
end

function TestFuncLayer:lunJianHelper()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton("指定论剑锦囊",function()
        self.ListView:removeAllItems()

        self:addButton(
            "返回",
            function()
                self:lunJianHelper()
            end
        )
        local cards = BiWu:getCardTab()
        for i = 1, #cards, 1 do
            self:addButton(
                cards[i],
                function()
                    DebugHelper:setLunJianJinNangId(i)
                    PopText("已指定论剑锦囊"..cards[i])
                end
            )
        end
    end)

    self:addButton("取消指定论剑锦囊",function()
        DebugHelper:setLunJianJinNangId(nil)
        PopText("取消成功！")
    end)
end

function TestFuncLayer:playerAttrModify()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton("战斗：体力上限/回复/自动阈值 ×5（点击切换）", function()
        local role = User:getRole()
        local cur = role:getFlag("GM_体力上限五倍")
        local on = cur ~= nil and (cur == true or tostring(cur) == "1")
        local nextOn = not on
        role:setFlag("GM_体力上限五倍", nextOn and "1" or "0")
        self:syncRoleToServer(false)
        PopText(nextOn
            and "体力 ×5 已开启：上限 750 / 自动阈值 500 / 回复 ×5"
            or "体力 ×5 已关闭：恢复官方 150 / 100 / 65")
    end)

    self:addButton(
        "一键增加人物属性",
        function()
            local role = User:getRole()
            role:setAttr("exp", 9999999) --经验
            role:setAttr("money", 9999999) --碎银
            role:setAttr("str", 10000) -- 臂力
            role:setAttr("int", 10000) -- 悟性
            role:setAttr("con", 10000) -- 根骨
            role:setAttr("dex", 10000) -- 身法
            role:setAttr("zhengqi", 1000) --正气
            role:setAttr("weiwang", 1000) --威望

            PopText("经验 " .. 99999999)
            PopText("金钱 " .. 99999999)
            PopText("臂力 " .. 10000)
            PopText("悟性 " .. 10000)
            PopText("根骨 " .. 10000)
            PopText("身法 " .. 10000)
            PopText("正气 " .. 1000)
            PopText("威望 " .. 1000)

            -- ★★ 2026-10-24（「背包升级显示碎银不足（实际充足）」）：
            --   上面的加钱是**纯本地**的（只进存档），而服务端扣费读**钱包**
            --   —— 两本账不同步 ⇒ 背包/仓库升级报「碎银不足」。
            --   用 set 语义把服务端钱包对齐到同一个数（服务端 test_currency
            --   已支持 action=set），加完钱马上升级也认。
            HttpManagerEx:testCurrency(
                "money",
                9999999,
                "set",
                User:getRole():getCurrencyVersion(),
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        if data and data.dataVer then
                            User:getRole():setCurrencyVersion(data.dataVer)
                        end
                        PopText("钱包已同步")
                    else
                        PopText("钱包同步失败:" .. tostring(errmsg))
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "修改门派",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:playerAttrModify()
                end
            )

            local Family = require("app.models.family.Family")
            local familys = Family:getFamilys() 
            local addMaps = {}
            for k, v in pairs(familys) do
                local familyName = v.name
                local familyId = v.id

                if not addMaps[familyId] and (familyId ~= "youxia" and familyId ~= GameConst:getDefaultValue("seclusion_family_id")) then
                    addMaps[familyId] = true
                    self:addButton(familyName,function()
                        local role = User:getRole()
    
                        local roleFamilyId = role:getFamilyId()
                        if not roleFamilyId then
                            PopText("当前未加入门派")
                            return
                        end
    
                        if roleFamilyId == "youxia" or roleFamilyId == GameConst:getDefaultValue("seclusion_family_id") then
                            PopText("当前未加入门派")
                            return
                        end
    
                        local defaultTeacherId = v.defaultTeacher
                        local teacher = Npc:getNpc(defaultTeacherId)
    
                        local tcFmlLv = assert(teacher:getFamilyLevel())
                        local tcFmlId = assert(teacher:getFamilyId())
    
                        local family = {
                            name = tcFmlId,
                            level = tcFmlLv + 1
                        }
    
                        HttpManagerEx:testUpdateUserFamily(familyId,function(status, errcode, errmsg, data, isEncrypted)
                                if status == 200 and errcode == 0 then
                                    role:setAttr("family", family)
                                    role:setAttr("teacherName", teacher:getName())
                                    role:setAttr("teacherId", teacher:getAttr("id"))
    
                                    PopText("成功更换为"..familyName)
                                end
                            end,
                        IS_SHOW_WAITING)
    
                    end)
                end
            end

        end
    )

    self:addEditor("修改角色名称（只涉及修改本地存档，谨慎使用）",User:getRole():getAttr("name"),function(editBox, text)
            if text == nil or text == "" then
                PopText("名字不能为空")
                return
            end

            if not Helper:isChinese(text) then
                PopText("名字必须是中文")
                return
            end

            if string.len(text) > 4 * 3 then
                PopText("名字最多四个字")
                return
            end

            if Helper:isMaskOff(text) then
                PopText(tostring(text) .. " 是非法词汇，请更换后再试。")
                return
            end
            
            local role = User:getRole()
            role:setAttr("name",text)

            local inheritHistory = role:getAttr("inheritHistory")

            for i,v in ipairs(inheritHistory) do
                if i == #inheritHistory then
                    v.inheritName = text
                end
            end

            -- The rename must reach the server before the archive panel can
            -- render it; otherwise getArchiveList keeps the old name until the
            -- next periodic upload. This is the same upload path used by the
            -- other GM mutations above.
            if Account and Account.uploadUserData then
                Account:uploadUserData(EMPTY_FUNC, false, false)
            end

            PopText("姓名设置成功")
    end)


    local list = {"exp", "pot", "money", "str", "int", "con", "dex", "zhengqi", "weiwang", "looks", "luck", "qi", "jing", "pijuan", "gold" , "kill" , "meili"}
    for i = 1, 99 do
        if list[i] then
            local attrId = list[i]
            local name = User:getRole():getCHAttrName(attrId)
            local currValue = User:getRole():getAttr(attrId)
            self:addEditor(
                name,
                currValue,
                function(editBox, text)
                    text = tonumber(text)
                    if type(text) ~= "number" then
                        PopText("请输入正确参数" .. tostring(text))
                        return
                    end

                    local NaturalAttrAdjustmentConst = require("app.models.role.attr.NaturalAttributePlan.NaturalAttrAdjustmentConst")
                    if attrId == "jing" then
                        -- ★ 2026-10-27：`RoleDefaultModule:checkAttr` 会把 jing
                        --   夹回 `getJingMax()`。GM 设 300 而 jingMax 仍是 100 时，
                        --   客户端会当场夹回 100 再上传（"实际只有原来的100精力"）。
                        --   先把 jingMax 抬到目标值，再写 jing，保证 GM 设置真正生效。
                        local gmRole = User:getRole()
                        local curMax = tonumber(gmRole:getAttr("jingMax")) or 0
                        if text > curMax then
                            gmRole:setAttr("jingMax", text)
                        end
                        gmRole:setAttr("jing", text)
                    elseif table.keyof(NaturalAttrAdjustmentConst.ATTR_TYPE, attrId) then
                        local NaturalAttrUtil = require("app.models.role.attr.NaturalAttributePlan.NaturalAttrUtil")
                        local naturalAttrAdjustmentPlan = NaturalAttrUtil:getPlayerCurrentNaturalAdjustmentPlan()
                        local plan = naturalAttrAdjustmentPlan:getUsagePlan()
                        plan:setNaturalPlanAttr(attrId, text)
                        naturalAttrAdjustmentPlan:useAttrAdjustmentPlanType(plan:getNaturalPlanType())
                    else
                        User:getRole():setAttr(attrId, text)
                    end

                    PopText("【" .. name .."】修改成功")
                    -- ★ 2026-10-27：GM 改属性只改客户端；立即上传后服务端
                    --   `_role_attr` 才能看到新精力/属性（心神提升按它判定）。
                    self:syncRoleToServer(false)
                end
            )
        else
            break
        end
    end
end

function TestFuncLayer:playerFlags()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "清空人物标记",
        function()
            PopText("清空人物标记")
            User:setRoleAttr("_flags", {})
        end
    )

    self:addButton(
        "清除当天限制标记",
        function()
            local role = User:getRole()
            role._dayFlags.flags = {}
            PopText("清除限制成功")
        end
    )

    self:addEditor(
        "设置人物标记",
        "标记Id#标记值",
        function(editBox, text)
            if text == "" or text == nil then
                PopText("请输入正确参数" .. text)
                return
            end
            local name = string.split(text, "#")[1]
            local value = tonumber(string.split(text, "#")[2])

            if name == nil or value == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            User:getRole():setFlag(name,value)
        end
    )

    self:addEditor(
        "设置人物当日标记",
        "标记Id#标记值",
        function(editBox, text)
            if text == "" or text == nil then
                PopText("请输入正确参数" .. text)
                return
            end
            local name = string.split(text, "#")[1]
            local value = tonumber(string.split(text, "#")[2])

            if name == nil or value == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            User:getRole():setDayFlag(name,value)
        end
    )

    self:addEditor(
        "设置人物传承标记",
        "标记Id#标记值",
        function(editBox, text)
            if text == "" or text == nil then
                PopText("请输入正确参数" .. text)
                return
            end
            local name = string.split(text, "#")[1]
            local value = tonumber(string.split(text, "#")[2])

            if name == nil or value == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            User:getRole():setInheritFlag(name,value)
        end
    )
end

function TestFuncLayer:playerItems()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "设置背包倒计时限时道具剩余时间",
        function()
            local role = User:getRole()
            local items = role:getItems()
            local limitItems = {}
            for i = 1, #items, 1 do
                if items[i].time then
                    local itemAttr = role:getOneItemByKey(items[i].itemId)
                    if type(itemAttr.timeend) == "number" then
                        table.insert(limitItems, items[i])
                    end
                end
            end

            if #limitItems == 0 then
                PopText("背包无倒计时限时道具！")
                return
            end

            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:playerItems()
                end
            )

            for i = 1, #limitItems, 1 do
                local itemAttr = role:getOneItemByKey(limitItems[i].itemId)
                self:addEditor(
                    itemAttr.name,
                    "设置剩余时间（单位为秒，如30）",
                    function(editBox, text)
                        if text == "" or text == nil or tonumber(text) == nil then
                            PopText("请输入正确参数" .. text)
                            return
                        end
                        local time = tonumber(text)
                        local isTrue = false
                        for j = 1, #items, 1 do
                            if items[j].id == limitItems[i].id then
                                items[j].time = GetTime() + time
                                PopText("修改成功！")
                                isTrue = true
                                break
                            end
                        end

                        if isTrue == false then
                            PopText("道具已消失，请重新进入")
                            self:playerItems()
                        end
                    end
                )
            end

        end
    )

    self:addButton(
        "清空背包物品",
        function()
            PopText("清空背包物品")
            -- ★ 2026-11-20（玩家反馈：清空前拿了神兵，清空后战斗里仍在手上、
            --   打铁改不了、玄兵洞还能看到）：items 只是背包占位，装备栏
            --   equips / 备用武器 / 神兵本体 shenBingItems 是独立账本。
            --   清空背包必须一起清掉这些引用，否则变成"有武器没有物品"。
            User:setRoleAttr("items", {})
            User:setRoleAttr("equips", {})
            User:setRoleAttr("equipsBox", {})
            User:setRoleAttr("prepareWeapon", {})
            User:setRoleAttr("shenBingItems", {})
            User:setRoleAttr("defaultShenBingItemId", nil)
            User:setRoleAttr("_shenbingCache", nil)
        end
    )

    self:addButton(
        "清空书箱",
        function()
            PopText("清空书箱")
            User:setRoleAttr("shuxiang", {})
        end
    )

    self:addButton(
        "清空残页",
        function()
            PopText("清空残页")
            User:setRoleAttr("zhaoShuXiang", {})
        end
    )

    -- 真正加/减物品：原 GM 逻辑原封搬过来，只是把 itemId/num 变成参数
    local function doAddItem(itemId, num)
        local role = User:getRole()
        local item = role:getOneItemByKey(itemId)
        if item == nil then
            PopText("没有该物品的资源：" .. tostring(itemId))
            return
        end

        if num > 0 then
            if role:checkCanBuyTwoOrMoreThings({[itemId] = num}, true) == false then
                return
            end
        else
            local itemCount = role:getItemCount(itemId)
            if itemCount + num < 0 then
                PopText("背包道具数量不足")
                return
            end
        end

        local function roleAddItem(n)
            if n > 0 then
                PopText("获得" .. item.name .. "X" .. tostring(n))
            else
                PopText("减少" .. item.name .. "X" .. tostring(math.abs(n)))
            end
            role:addItemCount(itemId, n)
        end

        if Item:isServerOnlyCheckItem(itemId) then
            if num > 0 then
                HttpManagerEx:testExchangeGoods(
                    itemId, num,
                    function(status, errcode, errmsg, data)
                        if status == 200 and errcode == 0 then
                            roleAddItem(num)
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING
                )
            else
                HttpManagerEx:detectionGoods(itemId,
                    function(status, errcode, errmsg, data)
                        if status == 200 and errcode == 0 then
                            if data and tonumber(data.numbers) > 0 then
                                roleAddItem(num)
                            else
                                PopText("物品不曾购买")
                            end
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING)
            end
        elseif Item:isServerCheckAndUseItem(itemId) then
            if num > 0 then
                HttpManagerEx:testExchangeGoods(
                    itemId, num,
                    function(status, errcode, errmsg, data)
                        if status == 200 and errcode == 0 then
                            roleAddItem(num)
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING
                )
            else
                HttpManagerEx:checkItemIsCanUse(itemId, math.abs(num), function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            roleAddItem(num)
                        else
                            PopText("物品未通过正品检测，请购买正品")
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
                )
            end
        else
            roleAddItem(num)
        end
    end

    -- ★ 候选 → 输入数量：点候选不再直接按固定数量执行，也不靠连点累加。
    --   搜索时的 #数量 只作为「预填默认值」，真正加多少在数量页里输。
    local CAP = 60
    local openQtyInput          -- 前向声明，两个函数互相引用

    local function showCandidates(keyword, defaultNum)
        local hits = findItemsByName(keyword)
        if #hits == 0 then
            PopText("没有匹配「" .. keyword .. "」的物品，换个关键字或直接填物品 Id")
            return
        end

        self.ListView:removeAllItems()
        self:addButton("返回（重新搜索）", function()
            self:playerItems()
        end)
        self:addButton(
            "匹配「" .. keyword .. "」共 " .. #hits .. " 条，预填数量 " .. defaultNum
                .. "；点候选输入数量"
                .. (#hits > CAP and ("，先列前 " .. CAP .. " 条，请缩小关键字") or ""),
            function() end
        )
        for i = 1, math.min(#hits, CAP) do
            local h = hits[i]
            self:addButton(
                h.name .. "  [" .. h.id .. "]",
                function()
                    openQtyInput(h, defaultNum, keyword)
                end
            )
        end
    end

    openQtyInput = function(h, defaultNum, keyword)
        local hint = "输入数量：默认 " .. defaultNum .. "，正数增加/负数减少，留空用默认"
        self.ListView:removeAllItems()
        self:addButton("← 返回候选列表", function()
            showCandidates(keyword, defaultNum)
        end)
        self:addButton("返回（重新搜索）", function()
            self:playerItems()
        end)
        self:addButton(
            "物品：" .. h.name .. "  [" .. h.id .. "]  ｜ 执行后留在本页，可改数量再确定",
            function() end
        )
        self:addEditor(
            "获取数量：" .. h.name,
            hint,
            function(editBox, text)
                -- addEditor 的第二参数在不同实现里可能是占位提示、也可能是默认文本；
                -- 两种情况都兼容：只有能转成数字的输入才覆盖默认值。
                local s = tostring(text or "")
                local n = defaultNum
                if s ~= "" and s ~= hint then
                    n = tonumber(s)
                end
                if n == nil or n == 0 then
                    PopText("请输入正确数量：" .. s)
                    return
                end
                doAddItem(h.id, n)
            end
        )
    end

    self:addEditor(
        "修改物品数量",
        "中文名或Id#预填数量，如 醉梦生#99（只填名字也行）",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数")
                return
            end

            -- 兼容全角＃、首尾空格；# 后面的数只是「预填默认值」，不写默认 +1
            local parts = string.split(tostring(text):gsub("＃", "#"), "#")
            local keyword = (parts[1] or ""):gsub("^%s+", ""):gsub("%s+$", "")
            local num = tonumber(parts[2]) or 1
            if keyword == "" or num == 0 then
                PopText("请输入正确参数：" .. tostring(text))
                return
            end

            -- ① 直接填 Id：保留老行为，按 #数量 立即执行
            if User:getRole():getOneItemByKey(keyword) ~= nil then
                doAddItem(keyword, num)
                return
            end

            -- ② 中文名 / Id 模糊检索 → 列候选 → 点候选进数量输入页
            showCandidates(keyword, num)
        end
    )
end

--[[--  原来的写法只能输代码
    self:addEditor(
        "修改物品数量",
        "物品Id#物品数量",
        function(editBox, text)
            if text == "" or text == nil then
                PopText("请输入正确参数" .. text)
                return
            end
            local itemId = string.split(text, "#")[1]
            local num = tonumber(string.split(text, "#")[2])

            if itemId == nil or num == nil or num == 0 then
                PopText("请输入正确参数" .. text)
                return
            end

            local item = User:getRole():getOneItemByKey(itemId)

            if item == nil then
                PopText("没有该物品的资源" .. tostring(itemId))
            else
                local role = User:getRole()

                if num > 0 then
                    if role:checkCanBuyTwoOrMoreThings({[itemId] = num},true) == false then
                        return
                    end
                else
                    local itemCount = role:getItemCount(itemId)
                    if itemCount + num < 0 then
                        PopText("背包道具数量不足")
                        return
                    end
                end
                
                local function roleAddItem(num)
                    if num > 0 then
                        PopText("获得"..item.name.."X"..tostring(num))
                    else
                        PopText("减少"..item.name.."X"..tostring(math.abs(num)))
                    end

                    role:addItemCount(itemId, num)
                end

                if Item:isServerOnlyCheckItem(itemId)then
                    if num > 0 then
                        HttpManagerEx:testExchangeGoods(
                            itemId, num,
                            function(status, errcode, errmsg, data)
                                if status == 200 and errcode == 0 then
                                    roleAddItem(num)
                                else
                                    PopText(errmsg)
                                end
                            end,
                            IS_SHOW_WAITING
                        )
                    else
                        HttpManagerEx:detectionGoods(itemId,
                            function(status, errcode, errmsg, data)
                                if status == 200 and errcode == 0 then
                                    if data and tonumber(data.numbers) > 0 then
                                        roleAddItem(num)
                                    else
                                        PopText("物品不曾购买")
                                    end
                                else
                                    PopText(errmsg)
                                end
                            end,
                        IS_SHOW_WAITING)
                    end
                elseif Item:isServerCheckAndUseItem(itemId) then
                    if num > 0 then
                        HttpManagerEx:testExchangeGoods(
                            itemId, num,
                            function(status, errcode, errmsg, data)
                                if status == 200 and errcode == 0 then
                                    roleAddItem(num)
                                else
                                    PopText(errmsg)
                                end
                            end,
                            IS_SHOW_WAITING
                        )
                    else
                        HttpManagerEx:checkItemIsCanUse(itemId, math.abs(num),function(status, errcode, errmsg, data)
                                if status == 200 then
                                    if errcode == 0 then
                                        roleAddItem(num)
                                    else
                                        PopText("物品未通过正品检测，请购买正品")
                                    end
                                else
                                    PopText(errmsg)
                                end
                            end,
                            IS_SHOW_WAITING
                        )
                    end
                else
                    roleAddItem(num)
                end
            end
        end
    )
end
]]--

function TestFuncLayer:selfCreatedZhaoAnim()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    local SelfCreatedSkillConstants = require("app.models.SelfCreatedSkillSystem.SelfCreatedSkillConstants")

    local weapon_type_List = {
        [SelfCreatedSkillConstants.SkillThirdType.JIAN_FA] = {"jian", "jianfa", "剑"},
        [SelfCreatedSkillConstants.SkillThirdType.DAO_FA] = {"dao", "daofa", "刀"},
        [SelfCreatedSkillConstants.SkillThirdType.GUN_FA] = {"gun", "gunfa", "棍"},
        [SelfCreatedSkillConstants.SkillThirdType.BIAN_FA] = {"bian", "bianfa", "鞭"},
        [SelfCreatedSkillConstants.SkillThirdType.AN_QI] = {"anqi", "anqi", "暗器"},
        [SelfCreatedSkillConstants.SkillThirdType.SHUANG_CHI] = {"shuangchi", "shuangchi", "双持"},
        [SelfCreatedSkillConstants.SkillThirdType.QIN_FA] = {"qin", "qinfa", "乐器"}
    }

    self:addEditor(
        "招式id",
        "zhaoid",
        function(editBox, text)
            local zhaoTemplate = require("script.selfCreatedSkill.zhaoTemplates")["招式"]

            local zhaoMap = {}
            for zhaoId, zhaoData in pairs(zhaoTemplate) do
                zhaoMap[zhaoId] = zhaoData
            end

            for __index, zhao in pairs(zhaoMap) do
                if tonumber(text) == zhao.id then
                    PopupLayerController:showLayer(
                        "TuJianSkillInFoPopLayer",
                        function(layer)
                            local weapon, weaponName = weapon_type_List[zhao.type]
                            if not weapon then
                                weaponName = "拳脚"
                            else
                                weaponName = weapon[3]
                            end
                            layer:setName(zhao.id)
                            layer:setSkillDetailDsc("当前招式武器为" .. weaponName .. "  玩家准备武器为" .. User:getRole():getCurrWeaponType())
                            layer:setActiveZhaoList(nil)
                            layer:playZhaoAnim_GM(zhao)
                            layer:showLayer()
                        end
                    )
                end
            end
        end
    )
end

function TestFuncLayer:setVisitTaskBtn()
    self.ListView:removeAllItems()

    self:addEditor(
        "选择拜访任务",
        "任务ID",
        function(editBox, text)
            local VisitTask = require("app.models.task.visitTask.VisitTask")
            VisitTask:createTask(text)
        end
    )

    self:addButton(
        "任务型",
        function()
            local visitTaskInfo = assert(require("script.others.bfrw"))
            local visitTaskContent = visitTaskInfo["拜访任务"]
            local list = {}
            for k, v in pairs(visitTaskContent) do
                if v.type == "任务型" then
                    table.insert(list, k)
                end
            end

            table.sort(
                list,
                function(a, b)
                    local numA = tonumber(string.sub(a, 3))
                    local numb = tonumber(string.sub(b, 3))
                    return a < b
                end
            )

            self:setVisitTaskButtonList(list)
        end
    )
    self:addButton(
        "消费型",
        function()
            local visitTaskInfo = assert(require("script.others.bfrw"))
            local visitTaskContent = visitTaskInfo["拜访任务"]
            local list = {}
            for k, v in pairs(visitTaskContent) do
                if v.type == "消费型" then
                    table.insert(list, k)
                end
            end

            table.sort(
                list,
                function(a, b)
                    local numA = tonumber(string.sub(a, 3))
                    local numb = tonumber(string.sub(b, 3))
                    return a < b
                end
            )

            self:setVisitTaskButtonList(list)
        end
    )
    self:addButton(
        "免费型",
        function()
            local visitTaskInfo = assert(require("script.others.bfrw"))
            local visitTaskContent = visitTaskInfo["拜访任务"]
            local list = {}
            for k, v in pairs(visitTaskContent) do
                if v.type == "免费型" then
                    table.insert(list, k)
                end
            end

            table.sort(
                list,
                function(a, b)
                    local numA = tonumber(string.sub(a, 3))
                    local numb = tonumber(string.sub(b, 3))
                    return a < b
                end
            )

            self:setVisitTaskButtonList(list)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:setVisitTaskButtonList(list)
    self.ListView:removeAllItems()

    for k, v in pairs(list) do
        self:addButton(
            v,
            function()
                local VisitTask = require("app.models.task.visitTask.VisitTask")
                VisitTask:createTask(v)
            end
        )
    end

    self:addButton(
        "返回",
        function()
            self:setVisitTaskBtn()
        end
    )
end

function TestFuncLayer:setZouXue()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "走穴冷却时间置为0",
        function()
            local role = User:getRole()
            local XingZhen = require("app.models.XingZhenEffects.XingZhenEffects")
            XingZhen:setXingZhen("行针走穴CD时间", 0)
            XingZhen:setXingZhen("行针走穴结束时间", 0)
            XingZhen:setXingZhen("散针的效果CD", 0)
            XingZhen:setXingZhen("行针失败2分钟CD", 0)
            XingZhen:setXingZhen("停针10分钟CD", 0)
            role:setDayFlag("停针次数", 0)
        end
    )

    local xueweiTable = {
        {name = "头维穴"},
        {name = "发际穴"},
        {name = "阳白穴"},
        {name = "下关穴"},
        {name = "鸠尾穴"},
        {name = "水分穴"},
        {name = "天枢穴"},
        {name = "曲池穴"},
        {name = "阳池穴"},
        {name = "神门穴"},
        {name = "少冲穴"},
        {name = "天宗穴"},
        {name = "志室穴"},
        {name = "太溪穴"},
        {name = "伏兔穴"},
        {name = "长强穴"},
        {name = "照海穴"},
        {name = "灵道穴"},
        {name = "环跳穴"},
        {name = "然谷穴"}
    }

    for i, v in pairs(xueweiTable) do
        self:addButton(
            xueweiTable[i].name,
            function()
                self:setXueWeiEffect(xueweiTable[i].name)
            end
        )
    end
end

function TestFuncLayer:setXueWeiEffect(name)
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
    local XingZhen = require("app.models.XingZhenEffects.XingZhenEffects")
    local role = User:getRole()
    if name == nil then
        return
    end
    if name == "头维穴" then
        local effrct1 = {
            {name = "真气增加1000", effrctId = "effect1000"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "打坐速度略微增加", effrctId = "effect1014"},
            {name = "打坐速度略微降低", effrctId = "effect1015"},
            {name = "后天悟性略微增加", effrctId = "effect1018"},
            {name = "后天悟性略微降低", effrctId = "effect1019"}
        }
        local nums = table.nums(effrct1)
        for i = 1, nums do
            self:addButton(
                effrct1[i].name,
                function()
                    XingZhen:ceShiXingZhenEffects(role, effrct1[i].effrctId)
                end
            )
        end
    elseif name == "发际穴" then
        local effrct2 = {
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "体力上限略微减少", effrctId = "effect1017"},
            {name = "后天悟性略微增加", effrctId = "effect1018"},
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"},
            {name = "无法进行打坐", effrctId = "effect1028"}
        }
        local nums = table.nums(effrct2)
        for i = 1, nums do
            self:addButton(
                effrct2[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct2[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct2[i].effrctId)
                end
            )
        end
    elseif name == "阳白穴" then
        local effrct3 = {
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "后天身法略微降低", effrctId = "effect1013"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "体力上限略微减少", effrctId = "effect1017"},
            {name = "下次自行淬炼时成功率略微增加", effrctId = "effect1021"},
            {name = "挂机获得的经验收益略微增加", effrctId = "effect1022"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct3)
        for i = 1, nums do
            self:addButton(
                effrct3[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct3[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct3[i].effrctId)
                end
            )
        end
    elseif name == "下关穴" then
        local effrct4 = {
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "后天身法略微提高", effrctId = "effect1012"},
            {name = "后天身法略微降低", effrctId = "effect1013"},
            {name = "打坐速度略微增加", effrctId = "effect1014"},
            {name = "打坐速度略微降低", effrctId = "effect1015"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1025"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct4)
        for i = 1, nums do
            self:addButton(
                effrct4[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct4[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct4[i].effrctId)
                end
            )
        end
    elseif name == "鸠尾穴" then
        local effrct5 = {
            {name = "体力上限略微增加", effrctId = "effect1016"},
            {name = "体力上限略微减少", effrctId = "effect1017"},
            {name = "后天悟性略微增加", effrctId = "effect1018"},
            {name = "后天悟性略微降低", effrctId = "effect1019"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"},
            {name = "无法进行打坐", effrctId = "effect1028"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1026"}
        }
        local nums = table.nums(effrct5)
        for i = 1, nums do
            self:addButton(
                effrct5[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct5[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct5[i].effrctId)
                end
            )
        end
    elseif name == "水分穴" then
        local effrct6 = {
            {name = "下次自行淬炼时成功率略微增加", effrctId = "effect1021"},
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "潜能增加1000", effrctId = "effect1003"},
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "真气增加1000", effrctId = "effect1000"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"}
        }
        local nums = table.nums(effrct6)
        for i = 1, nums do
            self:addButton(
                effrct6[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct6[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct6[i].effrctId)
                end
            )
        end
    elseif name == "天枢穴" then
        local effrct7 = {
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "后天身法略微提高", effrctId = "effect1012"},
            {name = "潜能增加1000", effrctId = "effect1003"},
            {name = "打坐速度略微增加", effrctId = "effect1014"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "后天悟性略微降低", effrctId = "effect1019"},
            {name = "体力上限略微增加", effrctId = "effect1016"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct7)
        for i = 1, nums do
            self:addButton(
                effrct7[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct7[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct7[i].effrctId)
                end
            )
        end
    elseif name == "曲池穴" then
        local effrct8 = {
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1026"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"}
        }
        local nums = table.nums(effrct8)
        for i = 1, nums do
            self:addButton(
                effrct8[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct8[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct8[i].effrctId)
                end
            )
        end
    elseif name == "阳池穴" then
        local effrct9 = {
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "后天身法略微降低", effrctId = "effect1013"},
            {name = "潜能增加750", effrctId = "effect1004"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "无法进行打坐", effrctId = "effect1028"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"}
        }
        local nums = table.nums(effrct9)
        for i = 1, nums do
            self:addButton(
                effrct9[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct9[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct9[i].effrctId)
                end
            )
        end
    elseif name == "神门穴" then
        local effrct10 = {
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "后天悟性略微增加", effrctId = "effect1018"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "打坐速度略微降低", effrctId = "effect1015"},
            {name = "真气增加1000", effrctId = "effect1000"},
            {name = "潜能增加1000", effrctId = "effect1003"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct10)
        for i = 1, nums do
            self:addButton(
                effrct10[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct10[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct10[i].effrctId)
                end
            )
        end
    elseif name == "少冲穴" then
        local effrct11 = {
            {name = "打坐速度略微降低", effrctId = "effect1015"},
            {name = "打坐速度略微降低", effrctId = "effect1015"},
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "潜能增加1000", effrctId = "effect1003"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "体力上限略微减少", effrctId = "effect1017"},
            {name = "无法进行打坐", effrctId = "effect1028"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1026"}
        }
        local nums = table.nums(effrct11)
        for i = 1, nums do
            self:addButton(
                effrct11[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct11[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct11[i].effrctId)
                end
            )
        end
    elseif name == "天宗穴" then
        local effrct12 = {
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "打坐速度略微增加", effrctId = "effect1014"},
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "消耗精神", effrctId = "effect1008"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "下次自行淬炼时成功率略微增加", effrctId = "effect1021"},
            {name = "挂机获得的经验收益略微增加", effrctId = "effect1022"}
        }
        local nums = table.nums(effrct12)
        for i = 1, nums do
            self:addButton(
                effrct12[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct12[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct12[i].effrctId)
                end
            )
        end
    elseif name == "志室穴" then
        local effrct13 = {
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "潜能增加1000", effrctId = "effect1003"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "后天身法略微提高", effrctId = "effect1012"},
            {name = "体力上限略微增加", effrctId = "effect1016"},
            {name = "挂机获得的经验收益略微增加", effrctId = "effect1023"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct13)
        for i = 1, nums do
            self:addButton(
                effrct13[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct13[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct13[i].effrctId)
                end
            )
        end
    elseif name == "太溪穴" then
        local effrct14 = {
            {name = "后天悟性略微增加", effrctId = "effect1018"},
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "后天身法略微降低", effrctId = "effect1013"},
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1025"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1026"}
        }
        local nums = table.nums(effrct14)
        for i = 1, nums do
            self:addButton(
                effrct14[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct14[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct14[i].effrctId)
                end
            )
        end
    elseif name == "伏兔穴" then
        local effrct15 = {
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "后天身法略微提高", effrctId = "effect1012"},
            {name = "后天身法略微降低", effrctId = "effect1013"},
            {name = "潜能增加750", effrctId = "effect1004"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "无法进行挂机", effrctId = "effect1027"},
            {name = "无法进行打坐", effrctId = "effect1028"}
        }
        local nums = table.nums(effrct15)
        for i = 1, nums do
            self:addButton(
                effrct15[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct15[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct15[i].effrctId)
                end
            )
        end
    elseif name == "长强穴" then
        local effrct16 = {
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "体力上限略微增加", effrctId = "effect1016"},
            {name = "体力上限略微减少", effrctId = "effect1017"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"},
            {name = "无法进行打坐", effrctId = "effect1028"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct16)
        for i = 1, nums do
            self:addButton(
                effrct16[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct16[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct16[i].effrctId)
                end
            )
        end
    elseif name == "照海穴" then
        local effrct17 = {
            {name = "真气增加1000", effrctId = "effect1000"},
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "后天身法略微提高", effrctId = "effect1012"},
            {name = "潜能增加1000", effrctId = "effect1003"},
            {name = "潜能增加750", effrctId = "effect1004"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "下次自行淬炼时成功率略微增加", effrctId = "effect1021"},
            {name = "无法进行挂机", effrctId = "effect1027"}
        }
        local nums = table.nums(effrct17)
        for i = 1, nums do
            self:addButton(
                effrct17[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct17[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct17[i].effrctId)
                end
            )
        end
    elseif name == "灵道穴" then
        local effrct18 = {
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "消耗精神", effrctId = "effect1008"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "挂机获得的经验收益略微增加", effrctId = "effect1022"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1026"},
            {name = "后天臂力略微提高", effrctId = "effect1010"}
        }
        local nums = table.nums(effrct18)
        for i = 1, nums do
            self:addButton(
                effrct18[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct18[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct18[i].effrctId)
                end
            )
        end
    elseif name == "环跳穴" then
        local effrct19 = {
            {name = "后天臂力略微降低", effrctId = "effect1011"},
            {name = "后天身法略微降低", effrctId = "effect1013"},
            {name = "经脉经验增加750", effrctId = "effect1005"},
            {name = "精神微量回复", effrctId = "effect1007"},
            {name = "精神上限增加", effrctId = "effect1009"},
            {name = "后天臂力略微提高", effrctId = "effect1010"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"},
            {name = "挂机获得的经验收益略微降低", effrctId = "effect1025"}
        }
        local nums = table.nums(effrct19)
        for i = 1, nums do
            self:addButton(
                effrct19[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct19[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct19[i].effrctId)
                end
            )
        end
    elseif name == "然谷穴" then
        local effrct20 = {
            {name = "真气增加750", effrctId = "effect1002"},
            {name = "打坐速度略微增加", effrctId = "effect1014"},
            {name = "经脉经验增加1250", effrctId = "effect1006"},
            {name = "后天悟性略微增加", effrctId = "effect1018"},
            {name = "真气增加1000", effrctId = "effect1000"},
            {name = "真气减少500", effrctId = "effect1001"},
            {name = "下次冲穴时成功率略微增加", effrctId = "effect1020"}
        }
        local nums = table.nums(effrct20)
        for i = 1, nums do
            self:addButton(
                effrct20[i].name,
                function()
                    -- XingZhen:setXingZhen("行针走穴Effects",effrct20[i].effrctId)
                    XingZhen:ceShiXingZhenEffects(role, effrct20[i].effrctId)
                end
            )
        end
    end
end

function TestFuncLayer:setChenHaoBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton("添加新版头衔",function()
        self.ListView:removeAllItems()
        self:addButton(
            "返回",
            function()
                self:setChenHaoBtn()
            end
        )

        local RoleTitleResManager = require("app.models.role.titleSystem.RoleTitleResManager")
        local basicTitleGroupMap = RoleTitleResManager:getBasicTitleGroupMap()
        for k, group in pairs(basicTitleGroupMap) do
            self:addButton(
                group:getName(),
                function()
                    self.ListView:removeAllItems()
                    
                    self:addButton(
                        "返回",
                        function()
                            self:setChenHaoBtn()
                        end
                    )

                    for i, titleId in ipairs(group:getTitleIdList()) do
                        local title = RoleTitleResManager:getBasicTitleClassById(titleId)

                        self:addButton(
                            title:getText(),
                            function()
                                local titleId = title:getId()
                                local role =  User:getRole()
                                if role:hasBasicTitle(titleId) then
                                    PopText("已拥有当前称号")
                                else
                                    role:addBasicTitle(titleId)
                                    PopText(title:getColorName().."添加成功")
                                end
                            end
                        )
                    end
                end
        )
        end
    end)

    self:addButton("清空新版头衔",function()
        local role = User:getRole()
        role.basicTitleData = {
            titleId = nil,
            titleList = {}
        }
        
        PopText("清除成功！！")
    end)

    self:addButton("添加旧版头衔测试",function()
        self.ListView:removeAllItems()
        self:addButton(
            "返回",
            function()
                self:setChenHaoBtn()
            end
        )
        local role = User:getRole()
        local RoleTitleResManager = require("app.models.role.titleSystem.RoleTitleResManager")

        self:addButton("声望称号添加", function()
            if role:hasFamily() == false then
                PopText("当前没有加入门派")
                return
            end

            self.ListView:removeAllItems()
            self:addButton(
                "返回",
                function()
                    self:setChenHaoBtn()
                end
            )

            local function addPrestigeTitle(titleId)
                local list = Helper:getDef(role:getAttr("extraTitle"), {}) 
                local prestigeTitles = list["16"]
                if not prestigeTitles then
                    prestigeTitles = {{}}
                    list["16"] = {{}}
                end
                local prestigeTitleIds = prestigeTitles[1].title
    
                if not prestigeTitleIds then
                    prestigeTitleIds = titleId
                else
                    prestigeTitleIds = prestigeTitleIds .. ";" .. titleId
                end
    
                list["16"][1].title = prestigeTitleIds

                role:setAttr("extraTitle",list)
    
                role:setInheritFlag("已转换称号相关结构", 0)

    
                role:getTitleSystem():__repair()
            end

            local prestigeTitles = assert(clone(RoleTitleResManager:getPrestigeTitle()))
            local roleFamilyId = role:getFamilyId()

            for k, v in pairs(prestigeTitles) do
                if v.family == roleFamilyId then
                    self:addButton(v.text, function()
                        local titleId= string.gsub(v.title, "touxian", "")
                        titleId = tostring(tonumber(titleId))

                        addPrestigeTitle(titleId)
                        PopText("获得"..v.text.."称号")
                    end)
                end
            end
        end)

        local function addTitle(titleType, titleId)
            local list = Helper:getDef(role:getAttr("extraTitle"), {}) 
            list[tostring(titleType)] = Helper:getDef(list[tostring(titleType)],{})

            local tab = {
                id = titleId
            }

            table.insert(list[tostring(titleType)],tab)

            role:setAttr("extraTitle",list)

            role:setInheritFlag("已转换称号相关结构", 0)

            role:getTitleSystem():__repair()
        end

        local titles = {
            {name ="HIW资深戏迷", id = 1,titleType = 11},
            {name ="RED侠骨丹心", id = 1,titleType = 12},
            {name ="HIR红尘一梦", id = 1,titleType = 13},
            {name ="PNK宴风尘", id = 1,titleType = 14},
            {name ="DWT不离不弃", id = 1,titleType = 15},
            {name ="BLU我武惟扬", id = 1,titleType = 17},
            {name ="PNK宴四海", id = 1,titleType = 19},
            {name ="YEL笑纳珍宝", id = 1,titleType = 20},
            {name ="BLU技会群英", id = 2,titleType = 20},
            {name ="HIG鲤含青钩", id = 3,titleType = 20},
            {name ="CYN绿野鸢飞", id = 4,titleType = 20},
            {name ="HIM神风铁面", id = 5,titleType = 20},
            {name ="HIR巧敏谜思", id = 6,titleType = 20},
            {name ="MAG秀字藏客", id = 7,titleType = 20},
            {name ="YEL以武会侠", id = 8,titleType = 20},
            {name ="PNK斗酒将行", id = 9,titleType = 20},
            {name ="MAG破军论剑", id = 10,titleType = 20},
            {name ="HIR名藏五岳", id = 11,titleType = 20},
            {name ="HIY侠心未济", id = 12,titleType = 20},
            {name ="HIB天涯不老", id = 13,titleType = 20},
            {name ="HIG碧木之息", id = 14,titleType = 20},
            {name ="HIB侠者无畏", id = 15,titleType = 20},
            {name ="HIB纵酒传灯", id = 1,titleType = 21},
            {name ="HIR一 线 牵", id = 1,titleType = 22},
            {name ="HIR宴岁暮", id = 1,titleType = 23},
            {name ="HIR戍卫中原", id = 1,titleType = 24},
            {name ="YEL良缘天赐", id = 2,titleType = 13},
            {name ="RED恭贺新春", id = 1,titleType = 25},
            {name ="HIM乱世枭雄", id = 1,titleType = 26},
            {name ="HIC巧夺天工", id = 2,titleType = 22},
            {name ="RED万家灯火", id = 1,titleType = 27},
            {name ="ALS天纵之才", id = 1,titleType = 28},
            {name ="PNK红尘鹊仙", id = 3,titleType = 22},
            {name ="HIY邪不犯正", id = 1,titleType = 29},
        }

        for i = 1, #titles, 1 do
            self:addButton(titles[i].name, function()
                addTitle(titles[i].titleType, titles[i].id)
                PopText("添加"..titles[i].name.."称号成功！")
            end)
        end
    end)

    self:addEditor(
        "添加称号",
        "称号id",
        function(editBox, text)
            local role = User:getRole()
            local id = text

            if role:hasBasicTitle(id) == false then
                role:addBasicTitle(id)
                PopText("添加成功")
            end
        end
    )

    self:addEditor(
        "删除称号",
        "称号id",
        function(editBox, text)
            local role = User:getRole()
            local id = text

            if role:hasBasicTitle(id) then
                role:deleteBasicTitle(id)
                PopText("删除成功")
            end
        end
    )

    self:addButton(
        "删除新版转换标记",
        function()
            local role = User:getRole()
            role:setInheritFlag("已转换称号相关结构", nil)
            PopText("删除成功")
        end
    )

    self:addButton(
        "删除转换标记",
        function()
            local role = User:getRole()
            role:setInheritFlag("已转换称号相关结构", nil)
            PopText("删除成功")
        end
    )

    self:addButton("添加八方游历称号标记",function()
        local role = User:getRole()
        role:setInheritFlag("weekbgsq_gameTimes",100)
        role:setInheritFlag("weekxqdm_gameTimes",100)
        role:setInheritFlag("weekslcd_gameTimes",100)
        role:setInheritFlag("weekxzzy_gameTimes",100)
        role:setInheritFlag("weekhztc_gameTimes",100)
        role:setInheritFlag("mijingtanxianchenghao",100)
        role:setInheritFlag("gushuzhixichenghao",100)
        role:setInheritFlag("wjss",100)
        role:setInheritFlag("zxccbj1",100)
        PopText("添加成功！！")
    end)

    self:addButton("添加八方游历称号",function()
        local ActivityCalendarUtils = require("app.models.Action.ActivityCalendarUtils")

        self.ListView:removeAllItems()
        self:addButton(
            "返回",
            function()
                self:setChenHaoBtn()
            end
        )

        self:addButton(
            "侠纵纸鸢称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekhztc")
            end
        )
        
        self:addButton(
            "汇字天成称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekxzzy")
            end
        )

        self:addButton(
            "钓鱼称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekslcd")
            end
        )

        self:addButton(
            "登门携宝称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekdmxb")
            end
        )

        self:addButton(
            "灯谜称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekxqdm")
            end
        )

        self:addButton(
            "宝阁失窃称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekbgsq")
            end
        )

        self:addButton(
            "武境三试称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekwjss")
            end
        )

        self:addButton(
            "无间会武称号",
            function()
                ActivityCalendarUtils:getSpecialTitle("weekwjhw")
            end
        )
    end)
end

function TestFuncLayer:setInheritBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "领养孩子",
        function()
            Inherit:LingYang()
        end
    )

    self:addButton(
        "传承",
        function()
            Inherit:testInherit()
        end
    )

    -- ★ 新按钮：完美模板。参数全用 `InheritPerfect.DEFAULTS`
    --   （女 / 散人 / 70 岁 / 华山村），武学池塞**全部**非门派武学。
    self:addButton(
        "用完美模板生成上一任（全武学）",
        function()
            local role = User:getRole()
            role:setAttr("yueli", 99999)
            role:setAttr("jindu", 36)
            Inherit:insertPerfectHistory({perfect = true})
        end
    )

    -- ★ 原「添加上一代传承角色(华山村)」改走**参数表单**：
    --   性别 / 门派 / 名称 / 年龄 / 具体传承时间 全部可填。
    --   不填的行保持默认，行为等价于原按钮（武学池沿用"当前角色学过的"）。
    self:addButton(
        "添加上一代传承角色…（性别/门派/名称/年龄/时间）",
        function()
            local role = User:getRole()
            role:setAttr("yueli", 99999)
            role:setAttr("jindu", 36)
            self:setInheritCustomBtn()
        end
    )

    self:addButton(
        "小孩恢复疲劳",
        function()
            local role = User:getRole()

            local inherit = role:getAttr("inherit")
            inherit.endurance = 1000
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

-- 上一任的**自定义参数表单**
--
-- 为什么做成"一行一个输入框 + 每行自带确定键"：
--   客户端 GM 面板本来就有 `addEditor(name, 默认值, 回调)`（`TestLayer.lua:11125`）
--   和 `addTimeEditor(name, 回调)`（`:11244`）两个现成控件，都是
--   `pushBackCustomItem` 进同一个 ListView 的。复用它们就不用新造 UI 层。
--   每行必须按一次「确定」才会写进 `form`；没按的行保持默认值。
function TestFuncLayer:setInheritCustomBtn()
    self.ListView:removeAllItems()

    local InheritPerfect = require("app.models.inherit.InheritPerfect")

    -- 表单当前值。`time` 为 nil = 用 `GetTime()`（当场时间）
    local form = {
        name     = nil,
        sex      = InheritPerfect.DEFAULTS.sex,
        familyId = InheritPerfect.DEFAULTS.familyId,
        age      = InheritPerfect.DEFAULTS.age,
        time     = nil,
    }

    self:addEditor(
        "上一任姓名",
        "留空 = <当前名>+<次数+1>（如 季盼雁1）",
        function(editBox, text)
            if text == nil or text == "" then
                form.name = nil
                PopText("姓名 = 默认（当前名 + 次数）")
            else
                form.name = text
                PopText("姓名 = " .. text)
            end
        end
    )

    self:addEditor(
        "性别（填 男 或 女）",
        "女",
        function(editBox, text)
            if text == "男" or text == "女" then
                form.sex = text
                PopText("性别 = " .. text)
            else
                PopText("只能填「男」或「女」，已保持 " .. form.sex)
            end
        end
    )

    self:addEditor(
        "门派（填 id 或中文名）",
        "youxia=散人 tianshan=虚渺宫 shaolin=少林派…",
        function(editBox, text)
            local id, name = InheritPerfect:resolveFamily(text)
            form.familyId = id
            PopText("门派 = " .. name .. "（" .. id .. "）")
        end
    )

    self:addEditor(
        "年龄（数字）",
        tostring(InheritPerfect.DEFAULTS.age),
        function(editBox, text)
            local n = tonumber(text)
            if n == nil then
                PopText("请填数字，已保持 " .. tostring(form.age))
                return
            end
            -- 只做合理区间钳制：面板年龄描述表最高档是「七十多岁」，
            -- 再大也只是同一档文案；负数会让 `getAgeDsc` 落到"看不出年龄"。
            if n < 0 then n = 0 end
            if n > 200 then n = 200 end
            form.age = n
            PopText("年龄 = " .. tostring(n))
        end
    )

    self:addTimeEditor(
        "具体传承时间",
        function(item)
            -- 与 `TestFuncLayer:gameTimeModify`（`TestLayer.lua:8613-8630`）同一套读法：
            -- 年/月/日/时/分 = tag 770/771/772/773/774，空输入回落到占位符文本。
            local function pick(tag)
                local box = item:getChildByTag(tag)
                if box == nil then return nil end
                return Helper:getDef(tonumber(box:getText()), tonumber(box:getPlaceHolder()))
            end
            local t = {
                year = pick(770), month = pick(771), day = pick(772),
                hour = pick(773), min = pick(774),
            }
            if t.year == nil or t.month == nil or t.day == nil then
                PopText("时间需要年、月、日")
                return
            end
            local stamp = os.time(t)
            if stamp == nil then
                PopText("时间不合法，请检查月/日/时/分")
                return
            end
            form.time = stamp
            PopText("传承时间 = " .. Helper:date("%y年%m月%d日 %H:%M", stamp))
        end
    )

    self:addButton(
        "★ 生成（武学池沿用当前所学）",
        function()
            local ok, res = Inherit:insertPerfectHistory({
                perfect  = false,
                name     = form.name,
                sex      = form.sex,
                familyId = form.familyId,
                age      = form.age,
                time     = form.time,
            })
            if ok == false then
                PopText(tostring(res))
            end
        end
    )

    self:addButton(
        "★ 生成（武学池 = 全部非门派武学）",
        function()
            local ok, res = Inherit:insertPerfectHistory({
                perfect  = true,
                name     = form.name,
                sex      = form.sex,
                familyId = form.familyId,
                age      = form.age,
                time     = form.time,
            })
            if ok == false then
                PopText(tostring(res))
            end
        end
    )

    self:addButton(
        "返回",
        function()
            self:setInheritBtn()
        end
    )
end

function TestFuncLayer:setExamBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "乡试",
        function()
            PopupLayerController:showLayer(
                "VillageExamLayer",
                function(layer)
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "省试",
        function()
            PopupLayerController:showLayer(
                "ProvinceExamLayer",
                function(layer)
                    layer:showLayer(true)
                end
            )
        end
    )

    self:addButton(
        "殿试",
        function()
            PopupLayerController:showLayer(
                "PalaceExamLayer",
                function(layer)
                    layer:showLayer("1")
                end
            )
        end
    )

    self:addButton(
        "殿试跳转",
        function()
            PopupLayerController:showLayer(
                "PalaceExamJumpLayer",
                function(layer)
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "殿试入场",
        function()
            PopupLayerController:showLayer(
                "PalaceExamEntranceLayer",
                function(layer)
                    layer:showLayer("1")
                end
            )
        end
    )

    self:addButton(
        "乡试发榜",
        function()
            local role = User:getRole()
            if role:getTimeLimitFlag("乡试") == 0 then
                PopText("本周还未参加乡试")
            else
                PopupLayerController:showLayer(
                    "ExamScoreLayer",
                    function(layer)
                        layer:showLayer("乡试")
                    end
                )
            end
        end
    )

    self:addButton(
        "省试发榜",
        function()
            local role = User:getRole()
            HttpManagerEx:getExamPoint(
                1,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            if data and data.flag ~= nil then
                                if data.cheat == 0 then
                                    PopupLayerController:showLayer(
                                        "ExamScoreLayer",
                                        function(layer)
                                            layer:showLayer("省试", data)
                                        end
                                    )
                                elseif data.cheat == 1 then
                                    PopText("尔等考场作弊，有辱斯文，竟然还有脸来看发榜？")
                                end
                            end
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "殿试发榜",
        function()
            local role = User:getRole()
            HttpManagerEx:getExamPoint(
                2,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            if data and data.flag ~= nil then
                                PopupLayerController:showLayer(
                                    "ExamScoreLayer",
                                    function(layer)
                                        layer:showLayer("殿试", data)
                                    end
                                )
                            end
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "结算省试成绩奖励",
        function()
            HttpManagerEx:generateExamReward(
                1,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("结算成功")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "结算殿试成绩奖励",
        function()
            HttpManagerEx:generateExamReward(
                2,
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("结算成功")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "重置乡试",
        function()
            local role = User:getRole()

            role:setTimeLimitFlag("乡试", 0, 0)
        end
    )

    self:addButton(
        "重置省试殿试",
        function()
            HttpManagerEx:delUserPoint(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            print("重置成功")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )

            HttpManagerEx:delUserRankReward(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            print("重置成功")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "删除辞官记录",
        function()
            HttpManagerEx:delOfficialLimit(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            print("删除成功")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "删除所有记录(进京赶考 官员)",
        function()
            HttpManagerEx:delExamAllData(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            print("删除成功")
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    -- cankao1 cankao2
    self:addButton(
        "省试道具",
        function()
            local role = User:getRole()

            role:addItemCount("cankao1", 99)
            role:addItemCount("cankao2", 99)
            role:addItemCount("zuobi1", 99)
            role:addItemCount("zuobi2", 99)
            role:addItemCount("zuobi3", 99)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:setOfficialBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "检测是否有官职",
        function()
            HttpManagerEx:getUserOfficial(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            if data then
                                local role = User:getRole()
                                role:setAttr("officialType", data.guanzhi)
                                role:setAttr("officialAchievement", data.zhengji)
                            end
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "辞官",
        function()
            HttpManagerEx:officialResignation(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            local role = User:getRole()
                            role:setAttr("officialType", 0)
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "添加政绩(50)",
        function()
            local role = User:getRole()
            local officialType = role:getAttr("officialType")
            if officialType ~= 0 and officialType ~= nil then
                HttpManagerEx:uploadOfficialAchievement(
                    50,
                    officialType,
                    function(status, errcode, errmsg, data)
                        if status == 200 then
                            if errcode == 0 then
                                if data then
                                    local role = User:getRole()
                                    if role:getAttr("officialType") ~= 0 then
                                        role:setAttr("officialAchievement", data.zhengji)
                                    end
                                end
                            else
                                PopText(errmsg)
                            end
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING
                )
            end
        end
    )

    self:addButton(
        "减少政绩(-50)",
        function()
            local role = User:getRole()
            local officialType = role:getAttr("officialType")
            if officialType ~= 0 and officialType ~= nil then
                HttpManagerEx:uploadOfficialAchievement(
                    -50,
                    officialType,
                    function(status, errcode, errmsg, data)
                        if status == 200 then
                            if errcode == 0 then
                                if data then
                                    local role = User:getRole()
                                    if role:getAttr("officialType") ~= 0 then
                                        role:setAttr("officialAchievement", data.zhengji)
                                    end
                                end
                            else
                                PopText(errmsg)
                            end
                        else
                            PopText(errmsg)
                        end
                    end,
                    IS_SHOW_WAITING
                )
            end
        end
    )

    self:addButton(
        "结算政绩",
        function()
            HttpManagerEx:calaOfficialAchievement(
                function(status, errcode, errmsg, data)
                    if status == 200 then
                        if errcode == 0 then
                            if data then
                                print("结算成功")
                            end
                        else
                            PopText(errmsg)
                        end
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:setLiteraryBtn()
    self.ListView:removeAllItems()
    local BookLiterary = require("app.models.book.BookLiterary")

    self:addButton(
        "百家典籍",
        function()
            PopupLayerController:showLayer(
                "BookLiteraryLayer",
                function(layer)
                    layer:showLayer(true)
                end
            )
        end
    )

    self:addButton(
        "添加文学典籍(背包)",
        function()
            local role = User:getRole()
            for i = 1, 29 do
                role:addItemCount("yeshushuji" .. i, 1)
            end
            role:addItemCount("shenshu100", 1)
        end
    )

    self:addButton(
        "添加文学典籍(书箱)",
        function()
            local role = User:getRole()
            for i = 1, 29 do
                role:addLiteraryBox("yeshushuji" .. i, 1)
            end
            role:addLiteraryBox("shenshu100", 1)
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
        end
    )

    self:addButton(
        "文学典籍 100级",
        function()
            local role = User:getRole()

            local literaryBox = role:getAttr("literaryBox")

            for i, v in ipairs(literaryBox) do
                literaryBox[i].exp = BookLiterary:getExp(100)
            end
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
        end
    )

    self:addButton(
        "文学典籍 200级",
        function()
            local role = User:getRole()

            local literaryBox = role:getAttr("literaryBox")

            for i, v in ipairs(literaryBox) do
                literaryBox[i].exp = BookLiterary:getExp(200)
            end
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
        end
    )

    self:addButton(
        "文学典籍 300级",
        function()
            local role = User:getRole()

            local literaryBox = role:getAttr("literaryBox")

            for i, v in ipairs(literaryBox) do
                literaryBox[i].exp = BookLiterary:getExp(300)
            end
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
        end
    )

    self:addButton(
        "文学典籍 400级",
        function()
            local role = User:getRole()

            local literaryBox = role:getAttr("literaryBox")

            for i, v in ipairs(literaryBox) do
                literaryBox[i].exp = BookLiterary:getExp(400)
            end
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
        end
    )
    self:addButton(
        "文学典籍 500级",
        function()
            local role = User:getRole()

            local literaryBox = role:getAttr("literaryBox")

            for i, v in ipairs(literaryBox) do
                literaryBox[i].exp = BookLiterary:getExp(500)
            end
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
        end
    )

    self:addButton(
        "读书识字400级",
        function()
            local role = User:getRole()
            local skill = Skill:getSkill("dushushizi")
            role:setSkill("dushushizi", {id = "dushushizi", exp = skill:getExp(400)})
        end
    )

    self:addButton(
        "读书识字500级",
        function()
            local role = User:getRole()
            local skill = Skill:getSkill("dushushizi")
            role:setSkill("dushushizi", {id = "dushushizi", exp = skill:getExp(500)})
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end


function TestFuncLayer:hiddenMeridianSysTest()
    self.ListView:removeAllItems()
    self:addButton(
        "返回",
        function()
            self:setMeridianBtn()
        end
    )
    self:addButton(
        "清除隐脉数据(清除后重启)",
        function()
            local role = User:getRole()
            role:setAttr("hiddenMeridianData",nil)
        end
    )
    
    self:addEditor(
        "修改隐脉图等级(修改后重启)",
        "等级",
        function(editBox, text)
            text = tonumber(text)
            if text == nil then
                PopText("填写非数字")
                return
            end

            local role = User:getRole()
            
            local sys = role:getHiddenMeridianSystem()
            
            local chartId = sys:getHiddenMeridianChartByLv(text):getId()
            
            local roleHiddenMeridianData = role:getAttr("hiddenMeridianData")

            roleHiddenMeridianData.currHiddenMeridianChartId = chartId

            role:setAttr("hiddenMeridianData",roleHiddenMeridianData)
        end
    )
    self:addEditor(
        "修改养真丹数量(负数为减)",
        "数量",
        function(editBox, text)
            text = tonumber(text)
            if text == nil then
                PopText("填写非数字")
                return
            end
            
            HttpManagerEx:testTeacherBuildAction(
                17,
                text,
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("修改成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )
    self:addEditor(
        "获取玄络(多个用#隔开)",
        "玄络id#玄络id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("填写不能为空")
                return
            end

            local buffIds = string.split(text, "#")

            local sys = User:getRole():getHiddenMeridianSystem()
            
            if not MapIsEmpty(buffIds) then
                for i,buffId in ipairs(buffIds) do
                    if sys.__buffMap[buffId] == nil then
                        sys.__buffMap[buffId] = {}
                    end
                end
    
                sys:__saveRoleData()
            end
        end
    )
end


-- 经脉系统
function TestFuncLayer:setMeridianBtn()
    self.ListView:removeAllItems()

    self:addButton(
        "20250306隐脉功能测试",
        function()
            self:hiddenMeridianSysTest()
        end
    )

    self:addButton(
        "左右互搏",
        function()
            PopupLayerController:showLayer(
                "LeftRightFightGameLayer",
                function(layer)
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "20250121版本经脉相关",
        function()
            local MeridianDebugLayer = require("app.views.layer.DebugLayer.MeridianDebug.MeridianDebugLayer")
            MeridianDebugLayer:showui(self, function ()
                self:setMeridianBtn()
            end)
        end
    )


    self:addButton(
        "经脉重置",
        function()
            local role = User:getRole()
            local meridian = {
                -- meridianCount 已经激活的经脉数量
                -- acupointCount 当前经脉已经激活的穴道数量
                -- alreadyDisease 当前穴道是否已经暗疾
                -- alreadyDisorder 当前穴道是否已经絮乱
                -- acupointState 0 未开启 1 待冲穴 2 待固本 3 完成 4 发现暗疾 5 真气紊乱 6 激活属性 7 培元
                meridianCount = 0,
                acupointCount = 0,
                acupointState = 1,
                alreadyDisease = 0,
                alreadyDisorder = 0,
                attrList = {},
                attrTotal = {
                    ["qiMax"] = 0, -- 气血上限
                    ["neiLiLimit"] = 0, -- 内力上限
                    ["atk"] = 0, -- 攻击力
                    ["dodge"] = 0, -- 闪躲力
                    ["def"] = 0, -- 防御力
                    ["damage"] = 0, -- 伤害力
                    ["protect"] = 0 -- 防护力
                }
            }
            role:setFlag("冲穴真气", 0)
            role:setAttr("meridian", meridian)
            role:setAttr("leftRightFightExp", 0)
            role:setFlag("左右互搏入门贴获取", 0)
            role:setAttr("m_meridianImprintings" , nil)
            role:reInitMeridianSystem()
        end
    )

    self:addButton(
        "增加真气值100000",
        function()
            local role = User:getRole()
            role:addAttr("breathVal", 100000)
        end
    )

    self:addEditor(
        "修改真气值",
        "数值",
        function(editBox, text)
            local bVal = tonumber(text)

            if type(bVal) ~= "number" then
                PopText("请输入正确参数")
                return
            end

            local role = User:getRole()

            role:addAttr("breathVal", bVal)

            if bVal > 0 then
                PopText("增加真气值"..bVal)
            else
                PopText("减少真气值"..bVal)
            end
        end
    )

    self:addButton(
        "清空真气值",
        function()
            local role = User:getRole()
            role:setAttr("breathVal", 0)
        end
    )

    self:addButton(
        "经脉印记",
        function()
            self:setImprinting()
        end
    )

    self:addButton(
        "增加经脉经验 1000",
        function()
            local role = User:getRole()
            role:addAttr("meridianExp", 1000)
        end
    )

    self:addButton(
        "增加经脉道具",
        function()
            local role = User:getRole()

            role:addItemCount("jingmai100", 99)
            role:addItemCount("jingmai101", 99)
            role:addItemCount("jingmai102", 99)
            role:addItemCount("jingmai103", 99)
            role:addItemCount("jingmai104", 99)
            role:addItemCount("jingmai105", 99)
            role:addItemCount("jingmai106", 99)
        end
    )

    self:addButton(
        "打通经脉",
        function()
            self:setMeridianOpen()
        end
    )

    self:addButton(
        "重置化元次数",
        function()
            local mSkillUseRecord = User:getRole():getMSkillUseRecord()
            mSkillUseRecord.time = 0
            PopText("重置成功")
        end
    )

    self:addButton(
        "重置化元CD时间",
        function()
            local mSkillUseRecord = User:getRole():getMSkillUseRecord()
            mSkillUseRecord.firstUseTime = Helper:mathFloor(GetTime())
            PopText("重置成功")
        end
    )

    self:addButton(
        "打印加成属性",
        function()
            local role = User:getRole()
            Helper:print_lua_table_ChunWai(role._roleBuff)
        end
    )

    self:addButton(
        "打印经脉数据",
        function()
            local role = User:getRole()
            local meridian = role:getAttr("meridian")
            local leftRightFightExp = role:getAttr("leftRightFightExp")

            Helper:print_lua_table_ChunWai(meridian)
            print("leftRightFightExp = " .. leftRightFightExp)
            role:getMeridianSystem():__printMeridianData()
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

-- 打通经脉
function TestFuncLayer:setMeridianOpen()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMeridianBtn()
        end
    )

    for i = 1, 8 do
        local MeridianAcupoint = Meridian:getAcupointList(i)
        self:addButton(
            "打通" .. MeridianAcupoint[1].meridian,
            function()
                local role = User:getRole()
                local meridian = role:getAttr("meridian")
                meridian.meridianCount = i - 1
                meridian.acupointCount = #MeridianAcupoint
                meridian.attrList = {}
                for acupointIndex, v in ipairs(MeridianAcupoint) do
                    table.insert(meridian.attrList, {meridianIndex = i, acupointIndex = acupointIndex, selectNum = 3})
                end
                meridian.acupointState = 7
                role:setAttr("meridian", meridian)
            end
        )
    end
end

-- 经脉印记
function TestFuncLayer:setImprinting()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMeridianBtn()
        end
    )

    self:addButton(
        "获取所有经脉印记",
        function()
            local role = User:getRole()
            --@RefType [src.app.models.Meridian.System.IMeridianRoleSystem#IMeridianRoleSystem]
            local meridianSys = role:getMeridianSystem()
            meridianSys:clearAllMeridianImprinting()
            local resList = MeridianResources:getAllMeridianImprintingRes()
            for i, v in ipairs(resList) do
                meridianSys:addMeridianImprinting(v:getImprintingId())
            end
            role:updateRoleBuff()
            -- ★ 2026-10-30：立即上传。只改内存的话 60 秒自动上传前读备份/从服务端
            --   拉档会把刚加的天赋打回空档（老板实测「读了备份天赋就没了」）。
            self:syncRoleToServer(false)
            PopText("添加所有经脉印记成功（已同步服务端）")
        end
    )

    self:addButton(
        "清空经脉印记",
        function()
            local role = User:getRole()
            --@RefType [src.app.models.Meridian.System.IMeridianRoleSystem#IMeridianRoleSystem]
            local meridianSys = role:getMeridianSystem()
            meridianSys:clearAllMeridianImprinting()
            role:updateRoleBuff()
            -- ★ 2026-10-30：清空同样立即上传。`__updateSaveData` 会把 `_rev` +1，
            --   服务端据此认作「主动清空」，不会再用镜像把天赋补回来。
            self:syncRoleToServer(false)
            PopText("清空经脉印记成功（已同步服务端）")
        end
    )

    self:addButton("当前经脉页印记置换",function ()
        PopupLayerController:showLayer(
			"replaceMeridianImprintingDebugLayer",
			function(layer)
				layer:showLayer()
			end
		)
    end)

    self:addButton("添加经脉印记",function ()
        PopupLayerController:showLayer(
			"addMeridianImprintingDebugLayer",
			function(layer)
				layer:showLayer()
			end
		)
    end)





    -- local role = User:getRole()
    -- local allImprinting = MeridianResources:getAllMeridianImprintingRes()

    -- --@RefType [src.app.models.Meridian.System.IMeridianRoleSystem#IMeridianRoleSystem]
    -- local sys = role:getMeridianSystem()

    -- for k, v in pairs(Meridian:getImprinting()) do
    --     local role = User:getRole()
    --     local meridianImprinting = role:getAttr("meridianImprinting")

    --     if role:isHaveImprintingId(v.imprintingId) ~= true then
    --         self:addButton(
    --             "添加" .. v.name,
    --             function()
    --                 table.insert(meridianImprinting, {imprintingId = v.imprintingId})
    --                 role:setAttr("meridianImprinting", meridianImprinting)
    --                 role:updateRoleBuff()
    --                 self:setImprinting()
    --             end
    --         )
    --     else
    --         self:addButton(
    --             "移除" .. v.name,
    --             function()
    --                 for i, imprinting in ipairs(meridianImprinting) do
    --                     if v.imprintingId == imprinting.imprintingId then
    --                         table.remove(meridianImprinting, i)
    --                         role:setAttr("meridianImprinting", meridianImprinting)
    --                         role:updateRoleBuff()
    --                         break
    --                     end
    --                 end
    --                 self:setImprinting()
    --             end
    --         )
    --     end
    -- end
end

-- 副本功能测试
function TestFuncLayer:setMapBtn()
    self.ListView:removeAllItems()

    self:addButton(
        "编辑器副本NPC拳脚准备检查",
        function()
            local failMap = {}

            local defaultMap = Map:getDefaultMapById("fb41")

            local mapInfos = require("script.newmap.map.mapInfo")

            for i, v in ipairs(mapInfos) do
                local mapId = v.id

                local mapData = require("script.newmap.map.maps." .. mapId)

                local skillRes = require("script.newbattle.demo.skillRes")["武学"]

                local SkillFactory = require("app.FightSystem.Factory.FightSkillFactory.SkillFactory")

                if table.getn(mapData.unitList) > 0 then
                    for _, unitInfo in ipairs(mapData.unitList) do
                        if table.getn(unitInfo.behaviourStageList) > 0 then
                            for stageNum, stage in ipairs(unitInfo.behaviourStageList) do
                                if table.getn(stage.skillPrepare) > 0 then
                                    for k, v in pairs(stage.skillPrepare) do
                                        if v.preSkillType == 0 or v.preSkillType == 1 then
                                            local skillId = v.skillId
                                            if skillRes[skillId] ~= nil then
                                                local fightSkill = SkillFactory:createSkill(skillId, 1)

                                                if not fightSkill:isQuanJiaoSkill() then
                                                    table.insert(
                                                        failMap,
                                                        {
                                                            mapId = mapId,
                                                            name = unitInfo.name,
                                                            unitId = unitInfo.id,
                                                            stageId = unitInfo.stageId
                                                        }
                                                    )
                                                end
                                            else
                                                assert(false, "技能id不存在")
                                            end
                                        end
                                    end
                                end
                            end
                        end
                    end
                end
            end

            if table.getn(failMap) > 0 then
                print(tabel.tostring(failMap))
            else
                PopText("检查完毕，无错误")
            end
        end
    )

    self:addButton(
        "选择通关章节",
        function()
            self.ListView:removeAllItems()
            self:addButton(
                "返回",
                function()
                    self:setMapBtn()
                end
            )
            self:addEditor(
                "章节序列（如第十章 填10）",
                40,
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数")
                        return
                    end

                    local index = tonumber(text)

                    local role = User:getRole()
                    local MapList = Map:getMapListWithFilter()
                    for i, v in pairs(MapList) do
                        if i <= index then
                            role:setMapCompleted(v.id)
                        end
                    end
                    PopText("已通关前" .. text .. "章节")
                end
            )
        end
    )

    self:addButton(
        "清除章节通关记录",
        function()
            self.ListView:removeAllItems()
            self:addButton(
                "返回",
                function()
                    self:setMapBtn()
                end
            )
            self:addEditor(
                "章节序列（如第十章 填10）",
                40,
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数")
                        return
                    end

                    local index = tonumber(text)

                    local role = User:getRole()
                    local MapList = Map:getMapListWithFilter()
                    for i, v in pairs(MapList) do
                        if i <= index then
                            local mapState = role:getMapState(v.id)
                            mapState.isCompleted = false
                        end
                    end
                    PopText("已清除前" .. text .. "章节通关记录")
                end
            )
        end
    )

    self:addButton(
        "赌场",
        function()
            PopupLayerController:showLayer(
                "GamblingHouseLayer",
                function(layer)
                    layer:showLayer(
                        function()
                        end,
                        ""
                    )
                end
            )
        end
    )

    self:addButton(
        "刘寻山洗髓",
        function()
            local AttrPointRemovePresenters = require("app.presenters.AttrPointRemove.AttrPointRemovePresenters"):create()
            local AttrPointRemoveLayer = PopupLayerController:getLayer("AttrPointRemoveLayer")
            local AttrPointRemove = require("app.models.AttrPointRemove.AttrPointRemove")
            AttrPointRemovePresenters:setDataModel(AttrPointRemove)
            AttrPointRemovePresenters:setViewModel(AttrPointRemoveLayer)
            AttrPointRemovePresenters:setRole(User:getRole())
            AttrPointRemovePresenters:showLayer()
        end
    )

    self:addButton(
        "赛龙舟",
        function()
            PopupLayerController:showLayer(
                "DragonBoatLayer",
                function(layer)
                    layer:showLayer(nil, false)
                end
            )
        end
    )

    self:addButton(
        "放风筝不刮风模式",
        function()
            PopupLayerController:showLayer(
                "KiteLayer",
                function(layer)
                    local data = User:getRole():getFlag("风筝刮风测试数据")
                    local height = User:getRole():getFlag("风筝刮风随机高度")
                    if data ~= 0 then
                        layer:setTestWindyLevel(data)
                    end

                    if height ~= 0 then
                        layer:setRandomHeight(height)
                    end

                    layer:setTestWindyClose()
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "放风筝正常模式",
        function()
            PopupLayerController:showLayer(
                "KiteLayer",
                function(layer)
                    local data = User:getRole():getFlag("风筝刮风测试数据")
                    local height = User:getRole():getFlag("风筝刮风随机高度")
                    if data ~= 0 then
                        layer:setTestWindyLevel(data)
                    end

                    if height ~= 0 then
                        layer:setRandomHeight(height)
                    end

                    layer:setTestWindyOpen()
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "设置放风筝刮风频率参数",
        function()
            self.ListView:removeAllItems()
            self:addButton(
                "返回",
                function()
                    self:setMapBtn()
                end
            )
            self:addEditor(
                "刮风频率参数",
                "5;5;4.5;4;3",
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数")
                        return
                    end

                    local str = string.split(text, ";")
                    table.sort(
                        str,
                        function(a, b)
                            if a > b then
                                return true
                            else
                                return false
                            end
                        end
                    )

                    local data = {}
                    local index = 1
                    for k, v in pairs(str) do
                        data[index] = tonumber(v)
                        index = index + 1
                    end

                    User:getRole():setFlag("风筝刮风测试数据", data)
                end
            )
        end
    )

    self:addButton(
        "设置放风筝刮风随机高度",
        function()
            self.ListView:removeAllItems()
            self:addButton(
                "返回",
                function()
                    self:setMapBtn()
                end
            )
            self:addEditor(
                "刮风随机高度",
                20,
                function(editBox, text)
                    if text == nil or text == "" then
                        PopText("请输入正确参数")
                        return
                    end

                    local height = tonumber(text)

                    User:getRole():setFlag("风筝刮风随机高度", height)
                end
            )
        end
    )

    self:addButton(
        "清除放风筝测试数据",
        function()
            User:getRole():setFlag("风筝刮风测试数据", nil)
            User:getRole():setFlag("风筝刮风随机高度", nil)
        end
    )

    self:addButton(
        "控制副本状态",
        function()
            self:setMapState()
        end
    )

    self:addButton(
        "完成平安小镇前置",
        function()
            User:getRole():setFlag("完成平安前置", 1)
        end
    )

    self:addButton(
        "完成武林盟前置",
        function()
            User:getRole():setFlag("完成武林盟前置", 1)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:setMapState()
    self.ListView:removeAllItems()
    local role = User:getRole()
    local MapList = Map:getMapListWithFilter()
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
    for i, v in pairs(MapList) do
        local mapId = v.id
        local mapState = role:getMapState(mapId)
        if mapState.isCompleted == false then
            self:addButton(
                "设置" .. v.name .. "通关",
                function()
                    mapState.isCompleted = true
                    PopText("通关成功")
                    self:setMapState()
                end
            )
        else
            self:addButton(
                "重置" .. v.name .. "副本",
                function()
                    mapState.isCompleted = false
                    PopText("重置成功")
                    self:setMapState()
                end
            )
        end
    end
end

function TestFuncLayer:setRecharge()
    self.ListView:removeAllItems()

    local function recharge(r_type)
        HttpManagerEx:testChongzhi(
            r_type,
            function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    PopText("充值成功")
                else
                    PopText(errmsg)
                end
            end,
            IS_SHOW_WAITING
        )
    end

    self:addButton(
        "6元",
        function()
            recharge(1)
        end
    )

    self:addButton(
        "18元",
        function()
            recharge(2)
        end
    )

    self:addButton(
        "60元",
        function()
            recharge(3)
        end
    )

    self:addButton(
        "168元",
        function()
            recharge(4)
        end
    )

    self:addButton(
        "江湖名士",
        function()
            recharge(5)
        end
    )

    self:addButton(
        "珍品阁五连抽礼包",
        function()
            recharge("1/com.mkjump.fzjha.product103")
        end
    )

    self:addButton(
        "拳脚武学礼包",
        function()
            recharge("1/com.mkjump.fzjha.product104")
        end
    )

    self:addButton(
        "内功武学礼包",
        function()
            recharge("1/com.mkjump.fzjha.product111")
        end
    )

    self:addButton(
        "兵器武学礼包",
        function()
            recharge("1/com.mkjump.fzjha.product118")
        end
    )

    self:addButton(
        "轻功武学礼包",
        function()
            recharge("1/com.mkjump.fzjha.product125")
        end
    )

    self:addEditor(
        "充值礼包",
        "对应充值key",
        function(editBox, text)
            local key = "1/" .. text
            recharge(key)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:gameTimeModify()
    self.ListView:removeAllItems()
    self:addTimeEditor(
        "修改时间",
        function(item)            
            local year = Helper:getDef(tonumber(item:getChildByTag(770):getText()), tonumber(item:getChildByTag(770):getPlaceHolder()))
            local month = Helper:getDef(tonumber(item:getChildByTag(771):getText()), tonumber(item:getChildByTag(771):getPlaceHolder()))
            local day = Helper:getDef(tonumber(item:getChildByTag(772):getText()), tonumber(item:getChildByTag(772):getPlaceHolder()))
            local hour = Helper:getDef(tonumber(item:getChildByTag(773):getText()), tonumber(item:getChildByTag(773):getPlaceHolder()))
            local minute = Helper:getDef(tonumber(item:getChildByTag(774):getText()), tonumber(item:getChildByTag(774):getPlaceHolder()))
            
            local time = {
                year = year,
                month = month,
                day = day,
                hour = hour,
                min = minute
            }

            local SyncWebTime = require("app.models.syncWebTime.SyncWebTime")
            SyncWebTime:setOpen(false)
            
            Helper:print_lua_table(time)
            print(os.time(time))
            WEB_TIME = os.time(time)
            print(WEB_TIME)
            PopText("时间设置成功" .. Helper:date("%x %X", WEB_TIME));
        end
    )

    self:addEditor(
        "提前游戏时间",
        "填写小时数（确定后游戏将重启）",
        function(editBox, text)
            local hour = tonumber(text)
            if hour == nil then
                PopText("请填写正确的数字")
                return
            end
            local time = hour * 3600

            local role = User:getRole()
            local currGameTime = role:getFlag("游戏时间")

            role:setFlag("游戏时间", math.max(currGameTime - time))

            Game:restart()
        end
    )

    self:addEditor(
        "设置游戏时间",
        "填秒（游戏时长6天为玩家角色1岁，初始为14岁）",
        function(editBox, text)
            local sec = tonumber(text)
            if sec == nil then
                PopText("请填写正确的数字")
                return
            end

            if sec <= 0 then
                PopText("请填写大于0的数字")
                return
            end

            local role = User:getRole()

            role:setAttr("gamingTime", sec)
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:shenBingGM()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:playerWeaponButtons()
        end
    )

    local godweaponTemplate = require("script.others.godweaponTemplate")
    if MapIsEmpty(godweaponTemplate) then
        PopText("不存在策划资源模板")
        return
    end

    local shenBingTemplateList = godweaponTemplate["Sheet1"]

    if MapIsEmpty(shenBingTemplateList) then
        PopText("暂无神兵模板")
        return
    end

    for k, data in pairs(shenBingTemplateList) do
        if data.open == 1 then
            self:addButton(
                data.name,
                function()
                    local DialogALayer = require("app.views.layer.DialogLayer.DialogALayer")
                    local dialog = DialogALayer:getInstance()
                    dialog:setWeChatVisible(false)
                    dialog:show("确定使用模板数据替换当前神兵数据？")
                    dialog:setButton1(
                        "确定",
                        function()
                            local role = User:getRole()
                            local shenBingweapons =
                                role:getItems(
                                function(item)
                                    return item.type == "神兵"
                                end
                            )

                            if MapIsEmpty(shenBingweapons) == false then
                                local shenBingweapon = role:getOneItemByKey(shenBingweapons[1].itemId)
                                shenBingweapon.typeDesc = string.gsub(shenBingweapon.typeDesc, shenBingweapon.bType, data.bType)

                                shenBingweapon.wanhaodu = data.wanhaodu
                                shenBingweapon.bType = data.bType
                                shenBingweapon.rendu = data.rendu
                                shenBingweapon.damage = data.damage
                                shenBingweapon.yindu = data.yindu
                                shenBingweapon.type = data.type
                                shenBingweapon.weight = data.weight
                                shenBingweapon.cuilianCount = data.cuilianCount
                                shenBingweapon.effctNum = data.effctNum
                                shenBingweapon.equipDescId = nil
                                shenBingweapon.equipDescId = ShenBingDesc:getRandomWeaponWeardes(shenBingweapon)

                                shenBingweapon.desc = ShenBingDesc:getShenBingDesc(shenBingweapon)
                                local effectList = ShenBingEffct:getShenBingTypeEffect(data.bType)
                                shenBingweapon.effct1 = effectList[1]
                                shenBingweapon.effct2 = effectList[2]
                                shenBingweapon.effct3 = effectList[3]

                                if data.effctNum < 100 then
                                    shenBingweapon.effct2 = ""
                                    shenBingweapon.effct3 = ""
                                elseif data.effctNum >= 100 and data.effctNum < 200 then
                                    shenBingweapon.effct3 = ""
                                end

                                local ShenBingDuanZao = require("app.models.ShenBing.DuanZao.ShenBingDuanZao")
                                ShenBingDuanZao:updateShenBingInfo(shenBingweapon, role)

                                if role._shenbingCache and role._shenbingCache[shenBingweapons[1].itemId] then
                                    role._shenbingCache[shenBingweapons[1].itemId] = nil
                                end
                                PopText("转化成功！！")
                            else
                                PopText("当前无神兵！！")
                            end
                        end
                    )
                    dialog:setButton2(
                        "取消",
                        function()
                        end
                    )
                end
            )
        end
    end
end

--@desc: 奖励策略测试
--@author:Seven
--@time:2023-06-21 14:53:49
function TestFuncLayer:addRewardManager()
    self.ListView:removeAllItems()
    self:addEditor(
        "副本玩家属性变化测试",
        "属性名;属性值;func(add|set)",
        function(editBox, text)
            local tab = string.split(tostring(text),";")
            assert(tab[1] and tab[2] and tab[3],"输入格式错误")
            local attrName = tab[1]
            local addValue = tonumber(tab[2])
            local func = tab[3]
            local AttrRecord = require("app.models.Record.UserAttrRecord.AttrRecord")
            local AttrDoChange = require("app.models.role.attr.AttrDoChange")

            --@RefType [src.app.models.role.attr.AttrDoChange#AttrDoChange]
            local doChangeAttr =
                AttrDoChange:create(
                User:getRole(),
                AttrRecord.R_TYPE.MAP_RESULT,
                attrName,
                addValue,
                {
                    mapid = "fb01",
                    npcid = "dafda",
                    func = func,
                    rlt = "玩家属性变化"
                }
            )

            doChangeAttr:doAttrGet(function (attrName,value)
                PopText("属性变化记录成功，具体信息查看控制台")
            end)
        end
    )

    self:addEditor(
        "物品直接奖励测试",
        "请输入物品id",
        function(editBox, text)
            local itemid = tostring(text)
            local UseItemDirectRewardGet = require("app.models.reward.UseItemDirectRewardGet")
            local item = Item:getOneItemByKey(itemid)
            local role = User:getRole()

            local rewardGet = UseItemDirectRewardGet:create(item,role)
            rewardGet:doGetReward(function (rewardArray)
                PopText("物品直接奖励打开成功，具体信息查看控制台")
            end)
        end
    )

    self:addEditor(
        "副本打开奖励测试",
        "请输入奖励策略id",
        function(editBox, text)
            local rewardId = tostring(text)
            local ARewardRecord = require("app.models.Record.Reward.ARewardRecord")
            local openRewardGet =
                require("app.models.reward.OpenRewardGet"):create(
                User:getRole(),
                string.split(rewardId, ";"),
                ARewardRecord.RTYPE.MAP_RESULT,
                "mapRewardArrayWithRewardSchemeArray",
                {
                    mapid = "fb01",
                    npcid = "dddd",
                    rlt = "策略奖励"
                }
            )

            openRewardGet:doGetReward(
                function(rewards)
                    PopText("副本奖励打开成功，具体信息查看控制台")
                end
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:playerWeaponButtons()
    self.ListView:removeAllItems()

    self:addButton(
        "神兵",
        function()
            self:shenBingWeapon()
        end
    )

    self:addButton(
        "神兵模板",
        function()
            local role = User:getRole()
            local shenBingItems = role:getAttr("shenBingItems")
            if #shenBingItems < 1 then
                PopText("背包中暂无神兵，无法使用该功能！")
                return
            end

            self:shenBingGM()
        end
    )

    self:addButton(
        "神兵重铸",
        function()
            -- ★ 2026-10-25（修复 GM 神兵重铸）：ShenBingRemakeLayer:showLayer 第一行
            --   assert(self._currWeapon) —— GM 直接打开时没有选中神兵 ⇒ 断言炸、面板
            --   开不出来。这里自动选背包里的第一把神兵（与 NPC 入口 fb18sbcz 同流程），
            --   npcType 取 1（干将）。
            local weapons = User:getRole():getAttr("shenBingItems") or {}
            local first = nil
            for _, w in pairs(weapons) do
                first = w
                break
            end
            if first == nil then
                PopText("背包中暂无神兵，无法使用该功能！")
                return
            end
            PopupLayerController:showLayer(
                "ShenBingRemakeLayer",
                function(layer)
                    layer:setCurrWeapon(first)
                    layer._npcType = 1
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "干将莫邪",
        function()
            local Item = require("app.models.item.Item")
            local item = Item:getOneItemByKey("dundifu")
            User:getRole():initMapById("fb18")
            User:getRole():setFlag("fb18", User:getRole():getFlag("fb18") - MAP_REFRESH_INTERVAL)
            item:useDunDiFu(
                User:getRole(),
                "fb18",
                "fb18_82",
                function()
                    self:setVisible(false)
                end
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:activityButtons()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "大侠成长之路进度清空",
        function()
            local role = User:getRole()
            for i = 1, 100, 1 do
                role:setInheritFlag("jhhyl" .. i, nil)
            end

            PopText("清空成功！")
        end
    )

    self:addButton("商品预览查看",function()
        self:viewGoodsList()
    end)

    self:addEditor(
        "多个商品组合预览查看",
        "商品表id;商品表id;......",
        function(editBox, text)
            if text == nil then
                PopText("请输出参数！！")
                return
            end

            local goodsList = {}
            local list = string.split(text, ";")
            for i, v in ipairs(list) do
                if not shoplistRes[tostring(v)] then
                    PopText("商品id异常, id:"..tostring(v))
                    return
                end

                table.insert(goodsList, {id = v})
            end

            PopupLayerController:showLayer("GoodsInfoMainPresenter",function(layer)
                layer:showLayer(goodsList)
            end)
        end
    )
end

function TestFuncLayer:viewGoodsList()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:activityButtons()
        end
    )

    local maskList = {}
    local appearanceList = {}
    local normalList = {}
    local skillList = {}
    local boxList = {}

    for id, goodsInfo in pairs(shoplistRes) do
        local goodsViewType = goodsInfo.viewtype
        switch(goodsViewType,
                {
                    [Goods.Const.VIEWTYPE.MASK] = function()
                        table.insert(maskList, id)
                    end,
                    [Goods.Const.VIEWTYPE.APPEARANCE] = function()
                        table.insert(appearanceList, id)
                    end,
                    [Goods.Const.VIEWTYPE.SKILL] = function()
                        table.insert(skillList, id)
                    end,
                    [Goods.Const.VIEWTYPE.BOX] = function()
                        table.insert(boxList, id)
                    end,
                    default = function()
                        table.insert(normalList, id)
                    end,
                }
            )
    end

    self:addButton(
        "查看面具类商品预览",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:viewGoodsList()
                end
            )

            for i = 1, #maskList, 1 do
                local goods = GoodsHelper:getGoodsResClass(maskList[i])
                self:addButton(goods:getName(),function()
                    PopupLayerController:showLayer("GoodsInfoMainPresenter",function(layer)
                        layer:showLayer({{id = maskList[i]}})
                    end)
                end)
            end
        end
    )

    self:addButton(
        "查看挂饰类商品预览",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:viewGoodsList()
                end
            )

            for i = 1, #appearanceList, 1 do
                local goods = GoodsHelper:getGoodsResClass(appearanceList[i])
                self:addButton(goods:getName(),function()
                    PopupLayerController:showLayer("GoodsInfoMainPresenter",function(layer)
                        layer:showLayer({{id = appearanceList[i]}})
                    end)
                end)
            end
        end
    )

    self:addButton(
        "查看武学类商品预览",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:viewGoodsList()
                end
            )

            for i = 1, #skillList, 1 do
                local goods = GoodsHelper:getGoodsResClass(skillList[i])
                self:addButton(goods:getName(),function()
                    PopupLayerController:showLayer("GoodsInfoMainPresenter",function(layer)
                        layer:showLayer({{id = skillList[i]}})
                    end)
                end)
            end
        end
    )

    self:addButton(
        "查看宝箱类商品预览",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:viewGoodsList()
                end
            )

            for i = 1, #boxList, 1 do
                local goods = GoodsHelper:getGoodsResClass(boxList[i])
                self:addButton(goods:getName(),function()
                    PopupLayerController:showLayer("GoodsInfoMainPresenter",function(layer)
                        layer:showLayer({{id = boxList[i]}})
                    end)
                end)
            end
        end
    )

    self:addButton(
        "查看普通类商品预览",
        function()
            self.ListView:removeAllItems()

            self:addButton(
                "返回",
                function()
                    self:viewGoodsList()
                end
            )

            for i = 1, #normalList, 1 do
                local goods = GoodsHelper:getGoodsResClass(normalList[i])
                self:addButton(goods:getName(),function()
                    PopupLayerController:showLayer("GoodsInfoMainPresenter",function(layer)
                        layer:showLayer({{id = normalList[i]}})
                    end)
                end)
            end
        end
    )
end

function TestFuncLayer:taskButtons()
    self.ListView:removeAllItems()

    self:addButton(
        "主动任务",
        function()
            self:setTakBtn()
        end
    )

    self:addButton(
        "拜访任务",
        function()
            self:setVisitTaskBtn()
        end
    )

    self:addButton(
        "师门任务",
        function()
            self:setTeacherTaskBtn()
        end
    )

    self:addButton(
        "神书任务",
        function()
            self:setShenShuBtn()
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:setTeacherTaskBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "重置刷新任务次数",
        function()
            TeacherTask:setTeacherTaskAttr("refreshCount", 0)
             --任务刷新次数
            PopText("任务刷新次数已重置")
            print("refreshCount", tonumber(TeacherTask:getTeacherTaskAttr("refreshCount")))
        end
    )
    self:addButton(
        "重置任务完成次数",
        function()
            HttpManagerEx:resetTeacherTask(
                5,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            TeacherTask:setTeacherTaskAttr("dCount", 0)
                            PopText("师门任务接取次数已重置")
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "放弃任务时间",
        function()
            TeacherTask:setTeacherTaskAttr("giveUpTime", GetTime())
            PopText("放弃任务时间已重置")
        end
    )
    self:addButton(
        "重置贡献点",
        function()
            HttpManagerEx:resetTeacherTask(
                4,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("师门任务获得的贡献点已经重置")
                            TeacherTask:setTeacherTaskAttr("ContributionPoint", 0)
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "重置刷新指派次数",
        function()
            TeacherTask:setTeacherTaskAttr("appointRefreshCount", 0)
             --指派任务刷新次数
            HttpManagerEx:resetTeacherTask(
                2,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("师门任务指派次数已重置")
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "重置指派次数",
        function()
            TeacherTask:setTeacherTaskAttr("appointCount", 0)
             --指派任务刷新次数
            HttpManagerEx:resetTeacherTask(
                3,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("师门任务指派次数已重置")
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "重置领取次数",
        function()
            -- TeacherTask:setTeacherTaskAttr("appointRefreshCount",0)--指派任务刷新次数
            HttpManagerEx:resetTeacherTask(
                1,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("指派奖励领取次数")
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "重置领取状态",
        function()
            -- TeacherTask:setTeacherTaskAttr("appointRefreshCount",0)--指派任务刷新次数
            HttpManagerEx:resetTeacherTask(
                0,
                function(status, errcode, errmsg, data, isEncrypted)
                    if status == 200 then
                        if errcode == 0 then
                            PopText("重置指派奖励领取状态")
                        end
                    end
                end
            )
        end
    )
    self:addButton(
        "重置领取任务",
        function()
            TeacherTask:setTeacherTaskAttr("receiveTask", 0)
        end
    )
    self:addButton(
        "重置接取次数",
        function()
            TeacherTask:setTeacherTaskAttr("count", 0)
        end
    )
    self:addButton(
        "返回",
        function()
            self:taskButtons()
        end
    )
end

--主动任务
function TestFuncLayer:setTakBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "完成飞贼一次",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task16"]
            User:getRole():setAttr("currTaskId", "task16")
            task_task16.state = Helper:getDef(task_task16.state, TASK_STATE_ACCEPT)
            task_task16.state = TASK_STATE_TO_SUBMIT
            task["task16"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("飞贼任务完成一次")
        end
    )
    self:addButton(
        "重置飞贼任务",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task16"]
            User:getRole():setAttr("currTaskId", nil)
            task_task16.dCount = Helper:getDef(task_task16.dCount, 0)
            task_task16.cCount = Helper:getDef(task_task16.cCount, 50)
            task_task16.dCount = 0
            task_task16.cCount = 50
            task_task16.state = TASK_STATE_ACCEPT
            task["task16"] = task_task16
            User:setRoleAttr("tasks", task)
            User:getRole():setDayFlag("飞贼任务奖励", 0)
            PopText("飞贼任务次数已重置")
        end
    )
    self:addButton(
        "重置南阳次数",
        function()
            local role = User:getRole()
            local roleTask = role:getTask("task17")
            roleTask.dCount = 0
            if roleTask.state == TASK_STATE_COMPLETE then
                roleTask.state = TASK_STATE_IDLE
            end
        end
    )
    self:addButton(
        "完成历练一次",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task15"]
            User:getRole():setAttr("currTaskId", "task15")
            task_task16.state = Helper:getDef(task_task16.state, TASK_STATE_ACCEPT)
            task_task16.state = TASK_STATE_TO_SUBMIT
            task["task15"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("历练任务完成一次")
        end
    )
    self:addButton(
        "重置历练任务",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task15"]
            User:getRole():setAttr("currTaskId", nil)
            task_task16.dCount = Helper:getDef(task_task16.dCount, 0)
            task_task16.cCount = Helper:getDef(task_task16.cCount, 5)
            task_task16.dCount = 0
            task_task16.cCount = 5
            task_task16.state = TASK_STATE_ACCEPT
            task["task15"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("历练任务次数已重置")
        end
    )
    self:addButton(
        "完成匪乱一次",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task17"]
            User:getRole():setAttr("currTaskId", "task17")
            task_task16.state = Helper:getDef(task_task16.state, TASK_STATE_ACCEPT)
            task_task16.state = TASK_STATE_TO_SUBMIT
            task["task17"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("匪乱任务完成一次")
        end
    )
    self:addButton(
        "重置匪乱任务",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task17"]
            User:getRole():setAttr("currTaskId", nil)
            task_task16.dCount = Helper:getDef(task_task16.dCount, 0)
            task_task16.cCount = Helper:getDef(task_task16.cCount, 3)
            task_task16.dCount = 0
            task_task16.cCount = 3
            task_task16.state = TASK_STATE_ACCEPT
            task["task17"] = task_task16
            User:setRoleAttr("tasks", task)
            User:getRole():setDayFlag("南阳匪贼任务奖励", 0)
            PopText("匪乱任务次数已重置")
        end
    )
    self:addButton(
        "完成送信一次",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task19"]
            User:getRole():setAttr("currTaskId", "task19")
            task_task16.state = Helper:getDef(task_task16.state, TASK_STATE_ACCEPT)
            task_task16.state = TASK_STATE_TO_SUBMIT
            task["task19"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("送信任务完成一次")
        end
    )
    self:addButton(
        "重置送信任务",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task19"]
            User:getRole():setAttr("currTaskId", nil)
            task_task16.dCount = Helper:getDef(task_task16.dCount, 0)
            task_task16.cCount = Helper:getDef(task_task16.cCount, 50)
            task_task16.dCount = 0
            task_task16.cCount = 50
            task_task16.state = TASK_STATE_ACCEPT
            task["task19"] = task_task16
            User:setRoleAttr("tasks", task)
            User:getRole():setDayFlag("信使任务奖励", 0)
            PopText("送信任务次数已重置")
        end
    )
    self:addButton(
        "完成缉拿一次",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task20"]
            User:getRole():setAttr("currTaskId", "task20")
            task_task16.state = Helper:getDef(task_task16.state, TASK_STATE_ACCEPT)
            task_task16.state = TASK_STATE_TO_SUBMIT
            task["task20"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("缉拿任务完成一次")
        end
    )
    self:addButton(
        "重置缉拿任务",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task20"]
            User:getRole():setAttr("currTaskId", nil)
            task_task16.dCount = Helper:getDef(task_task16.dCount, 0)
            task_task16.cCount = Helper:getDef(task_task16.cCount, 50)
            task_task16.dCount = 0
            task_task16.cCount = 50
            task_task16.state = TASK_STATE_ACCEPT
            task["task20"] = task_task16
            User:setRoleAttr("tasks", task)
            User:getRole():setDayFlag("缉拿任务奖励", 0)
            PopText("缉拿任务次数已重置")
        end
    )
    self:addButton(
        "完成限时任务一次",
        function()
            User:getRole():setInheritFlag("腊八施粥", 2)
            PopText("限时任务完成一次")
        end
    )
    self:addButton(
        "完成古寺一次",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task21"]
            User:getRole():setAttr("currTaskId", "task20")
            task_task16.state = Helper:getDef(task_task16.state, TASK_STATE_ACCEPT)
            task_task16.state = TASK_STATE_TO_SUBMIT
            task["task21"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("古寺任务完成一次")
        end
    )
    self:addButton(
        "重置古寺任务",
        function()
            local task = User:getRoleAttr("tasks")
            local task_task16 = task["task21"]
            User:getRole():setAttr("currTaskId", nil)
            task_task16.dCount = Helper:getDef(task_task16.dCount, 0)
            task_task16.cCount = Helper:getDef(task_task16.cCount, 50)
            task_task16.dCount = 0
            task_task16.cCount = 1
            task_task16.state = TASK_STATE_ACCEPT
            task["task21"] = task_task16
            User:setRoleAttr("tasks", task)
            PopText("古寺任务次数已重置")
        end
    )
    self:addButton(
        "重置师门孝敬次数",
        function()
            HttpManagerEx:resetDailyRecord(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("师门孝敬每日次数已重置")
                    else
                        PopText("网络异常")
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )
    self:addButton(
        "重置限时任务腊八次数",
        function()
            local player = User:getRole()
            local roletask = player:getTask("task18")
            roletask.dCount = 0
            roletask.zCount = 0
            roletask.cCount = 1
            roletask.state = 3
            PopText("重置限时任务完成")
        end
    )
    self:addButton(
        "返回",
        function()
            self:taskButtons()
        end
    )
end

function TestFuncLayer:setShenShuBtn()
    self.ListView:removeAllItems()
    self:addButton(
        "添加神书",
        function()
            for i = 1, 42 do
                User:getRole():addItemCount("shenshu" .. tostring(i), 1)
            end
            PopText("添加神书")
        end
    )
    self:addButton(
        "重置神书任务",
        function()
            local role = User:getRole()
            local ShenShuHelper = require("app.models.shenshu.shenshu")
            ShenShuHelper:resetTask(role)
            PopText("重置神书任务成功")
        end
    )

    self:addButton("使用旧版神书",function()
        DebugHelper:setShenShuVersion(0)
        PopText("设置成功，已设置为旧版神书")
    end)

    self:addButton("使用新版神书",function()
        DebugHelper:setShenShuVersion(1)
        PopText("设置成功，已设置为新版神书")
    end)

    self:addButton(
        "结束神书任务",
        function()
            local role = User:getRole()
            local shenShuTask = role:getAttr("shenShuTask")
            local task = shenShuTask.task
            if task.startTime == -1 then
                PopText("未开启神书任务")
                return
            end

            task.startTime = task.startTime - 3600
            PopText("结束神书任务成功")
        end
    )

    self:addButton(
        "结束神书送礼",
        function()
            local role = User:getRole()
            local shenShuSongLiInfo = role:getAttr("shenShuSongLiInfo")
            
            if shenShuSongLiInfo.startTime == -1 then
                PopText("未开启神书送礼")
                return
            end

            shenShuSongLiInfo.startTime = shenShuSongLiInfo.startTime - 3600 * 24
            PopText("结束神书送礼成功")
        end
    )

    self:addEditor(
        "设置灵石开始时间",
        "格式20250613",
        function(editBox, text)
            local stringDate = text

            if stringDate == nil or string.len(stringDate) ~= 8 or tonumber(stringDate) == nil then
                PopText("请输入正确的时间格式")
                return
            end

            local time = Helper:getTimeStampWithStringDate(stringDate, 0)
            local role = User:getRole()
            local shenShuTask = role:getAttr("shenShuTask")
            if shenShuTask.startTime == -1 then
                PopText("未开启神书任务")
                return
            end

            shenShuTask.startTime = time

            PopText("设置成功")
        end
    )

    self:addEditor(
        "自定义时间检测是否满足周重置",
        "自定义当前时间#自定义周期第一次开启神书时间，例：20250613;01#20250613;12",
        function(editBox, text)
            local stringDate = text

            local stringList = string.split(stringDate, "#")
            if #stringList ~= 2 then
                PopText("请输入正确的时间格式")
                return
            end

            local currentTime = stringList[1]
            local firstTime = stringList[2]

            local currentTimeList = string.split(currentTime, ";")
            local firstTimeList = string.split(firstTime, ";")

            if #currentTimeList ~= 2 or #firstTimeList ~= 2 then
                PopText("请输入正确的时间格式")
                return
            end

            local currentDate = currentTimeList[1]
            local currentHour = tonumber(currentTimeList[2])

            local firstDate = firstTimeList[1]
            local firstHour = tonumber(firstTimeList[2])
            
            -- local time = Helper:getTimeStampWithStringDate(stringDate, 0)
            local curretnt_timestamp = Helper:getTimeStampWithStringDate(currentDate, currentHour)
            local first_timestamp = Helper:getTimeStampWithStringDate(firstDate, firstHour)

            if curretnt_timestamp == nil or first_timestamp == nil then
                PopText("请输入正确的时间格式")
                return
            end

            if first_timestamp > curretnt_timestamp then
                PopText("自定义的第一次神书时间不能大于当前时间")
                return 
            end

            local ShenShuVersionFuncHelper = require("app.models.shenshu.ShenShuVersionFuncHelper")
            local isTrue = ShenShuVersionFuncHelper:checkNeedResetTask(
                curretnt_timestamp,
                first_timestamp,
                1
            )
            
            if isTrue then
                PopText("当前时间神书周信息需刷新")
            else
                PopText("当前时间神书周信息不需刷新")
            end
        end
    )

    self:addButton(
        "重置神书传承与神书移除修复标记",
        function()
            local role = User:getRole()
            role.repairShenShu = 2
            PopText("重置成功！")
        end
    )
    
    self:addButton(
        "返回",
        function()
            self:taskButtons()
        end
    )
end

function TestFuncLayer:shenBingWeapon()
    self.ListView:removeAllItems()
    local role = User:getRole()
    self:addButton(
        "清空神兵",
        function()
            local shenBingItems = role:getAttr("shenBingItems")
            for k, weapon in pairs(shenBingItems) do
                role:addItemCount(weapon.id, -1)
            end
            role:setAttr("shenBingItems", {})
        end
    )
    self:addButton(
        "清空补领标记",
        function()
            User:getRole():setFlag("神兵锻造", 0)
        end
    )

    self:addButton(
        "清空暗器修复标记",
        function()
            User:getRole():setAttr("repairXuanBingDong", 1)
        end
    )

    self:addButton(
        "清除神兵淬炼属性异常修复标记",
        function()
            if User:getRole():getAttr("repairXuanBingDong") > 7 then
                User:getRole():setAttr("repairXuanBingDong", 7)
            end
        end
    )

    self:addButton(
        "读书识字等级+10",
        function()
            User:getRole():addSkillLv("dushushizi", 10)
            PopText("读书识字等级+10")
        end
    )
    self:addButton(
        "清空服务器玄兵洞数据",
        function()
            HttpManagerEx:delCkItems(
                "xuanbingdong",
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        User:getRole():setAttr("weaponScore", 0)
                        User:getRole():setAttr("collectScore", 0)
                        PopText("悬兵洞数据已经清空")
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "清空服务器藏衣阁数据",
        function()
            HttpManagerEx:delCkItems(
                "cangyige",
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        User:getRole():setAttr("armorScore", 0)
                        User:getRole():setAttr("collectScore", 0)
                        PopText("藏衣阁数据已经清空")
                    else
                        PopText(errmsg)
                    end
                end
            )
        end
    )

    self:addButton(
        "增加每日淬炼锻造熔炼上限经验",
        function()
            --@RefType [app.models.role.Role#Role]
            local role = User:getRole()

            role:setDayFlag("ronglian", RONGLIAN_EXP_MAX_DAY - 100)
            role:setDayFlag("淬炼经验", MAX_CUILIAN_DAY_EXP - 100)
            role:setDayFlag("duanzao", DUANZAO_EXP_MAX_DAY - 100)

            PopText("今日熔炼经验设置为" .. RONGLIAN_EXP_MAX_DAY - 100)
            PopText("今日淬炼经验设置为" .. MAX_CUILIAN_DAY_EXP - 100)
            PopText("今日锻造经验设置为" .. DUANZAO_EXP_MAX_DAY - 100)
        end
    )

    self:addButton(
        "解锁特性二",
        function()
            local items =
                User:getRole():getItems(
                function(item)
                    if item.type == "神兵" then
                        return true
                    else
                        return false
                    end
                end
            )
            if MapIsEmpty(items) == true then
                PopText("背包中没有神兵")
                return
            end
            local weapon = Item:getOneItemByKey(items[1].itemId)
            if weapon ~= nil then
                weapon.effctNum = 101
            end
            weapon.effct2 = ShenBingDuanZao:getWeapenSpecialId(weapon)
            local ShenBingDuanZao = require("app.models.ShenBing.DuanZao.ShenBingDuanZao")
            ShenBingDuanZao:updateShenBingInfo(weapon)
        end
    )
    self:addButton(
        "解锁特性三",
        function()
            local items =
                User:getRole():getItems(
                function(item)
                    if item.type == "神兵" then
                        return true
                    else
                        return false
                    end
                end
            )
            if MapIsEmpty(items) == true then
                PopText("背包中没有神兵")
                return
            end
            local weapon = Item:getOneItemByKey(items[1].itemId)
            if weapon ~= nil then
                weapon.effctNum = 201
            end
            weapon.effct3 = ShenBingDuanZao:getWeapenSpecialId(weapon)
            local ShenBingDuanZao = require("app.models.ShenBing.DuanZao.ShenBingDuanZao")
            ShenBingDuanZao:updateShenBingInfo(weapon)
        end
    )
    self:addButton(
        "清除开始神兵任务标记",
        function()
            User:getRole():setInheritFlag("开始神兵任务", 0)
            User:getRole():setInheritFlag("可进入苏州水底", 0)
        end
    )
    self:addButton(
        "完成开始神兵任务标记",
        function()
            User:getRole():setInheritFlag("开始神兵任务", 2)
            User:getRole():setInheritFlag("可进入苏州水底", 1)
        end
    )
    self:addButton(
        "锻造知识",
        function()
            local role = User:getRole()
            -- ★ 2026-10-27：31-44 才是高等级图谱（西洋兵录五/重光宝典五等）；
            --   只发 1-30 会让赤日铁缺战戟/刺剑/链枷等选项。
            for i = 1, 44 do
                local iid = "duanzaotupu" .. i
                role:addItemCount(iid, 1)
                role:addLiteraryBox(iid, 1)
                local lit = BookLiterary:getLiteraryByItemId(iid)
                if lit then
                    local cur = tonumber(role:getLiteraryExp(lit.id)) or 0
                    local targetExp = BookLiterary:getExp(1000)
                    if targetExp > cur then
                        role:addLiteraryExp(lit.id, targetExp - cur)
                    end
                end
            end
            local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if ForgeSkill and ForgeSkill.refresh then ForgeSkill:refresh() end
            PopText("锻造图谱 44 本已入书匣并满级")
        end
    )
    self:addButton(
        "锻造之术等级 + 100级",
        function()
            local role = User:getRole()
            role:addSkillLv("duanzaozhishu", 100)
            PopText("锻造之术等级 + 100级")
        end
    )
    self:addButton(
        "当前神兵属性调整",
        function()
            self:setShenBingAttrBtn()
        end
    )
    self:addButton(
        "普通兵器完好度设为0",
        function()
            local weaponData = role:getEquipByName("weapon")
            if weaponData == nil then
                return
            end
            local weapon = role:getOneItemByKey(weaponData.itemId)
            if weapon == nil then
                return
            end
            role:getItemWithOnlyId(weaponData.id).wanhaodu = 0
            role:setEquipByName("weapon", nil)
            PopText("普通兵器完好度设为0")
        end
    )
    self:addButton(
        "普通兵器完好度设为100",
        function()
            local weaponData = role:getEquipByName("weapon")
            if weaponData == nil then
                return
            end
            local weapon = role:getOneItemByKey(weaponData.itemId)
            if weapon == nil then
                return
            end
            role:getItemWithOnlyId(weaponData.id).wanhaodu = 0
            role:setEquipByName("weapon", nil)
            PopText("普通兵器完好度设为100")
        end
    )
    self:addButton(
        "淬炼材料添加",
        function()
            local role = User:getRole()
            for i = 1, 14 do
                local item = Item:getOneItemByKey("cuiliancailiao" .. i)
                if item ~= nil then
                    role:addItemCount(item.id, 1)
                    print("-------------------------:", item.name)
                end
            end
            PopText("添加材料成功")
        end
    )
    self:addButton(
        "黄金 + 500",
        function()
            User:addRoleAttr("gold", 500)
            PopText("黄金 + 500")
        end
    )
    self:addButton(
        "内力上限 + 1000",
        function()
            local role = User:getRole()
            print("neiLiLimit=", role:getAttr("neiLiLimit"), "neiliMax=", role:getAttr("neiliMax"))
            role:addAttr("neiLiLimit", 2000)
            role:addAttr("neiliMax", 1000)
            PopText("内力上限 + 1000")
        end
    )
    self:addButton(
        "每日锻造经验设为 11000",
        function()
            role:setDayFlag("duanzao", 11000)
            PopText("设置成功")
        end
    )
    self:addButton(
        "每日熔炼经验设为 11000",
        function()
            role:setDayFlag("ronglian", 11000)
            PopText("设置成功")
        end
    )
    self:addButton(
        "每日淬炼经验设为 39000",
        function()
            role:setDayFlag("淬炼经验", 39000)
            PopText("设置成功")
        end
    )
    self:addButton(
        "返回",
        function()
            self:weaponButtons()
        end
    )
end

function TestFuncLayer:mapButtons()
    self.ListView:removeAllItems()

    self:addButton(
        "通关所有章节",
        function()
            local role = User:getRole()
            local MapList = Map:getMapListWithFilter()
            for i, v in pairs(MapList) do
                role:setMapCompleted(v.id)
            end
            PopText("已通关所有章节")
        end
    )

    self:addButton(
        "开通所有分组",
        function()
            local role = User:getRole()
            local group = Map:getMapVolume()
            Helper:print_lua_table(group)

            local m_volume = role:getAttr("m_volume")

            for i,v in ipairs(group) do
                local volumeId = v.id

                m_volume[volumeId] = true
            end
        end
    )

    self:addButton("副本npc武学验证日志",function()
        local mapRoleBase = require("script.map.mapRoleBase")
        for mapId, roleBaseInfo in pairs(mapRoleBase) do
            for roleId, roleInfo in pairs(roleBaseInfo) do
                local npcRole = roleInfo

                local prepareList = {"quanjiao1","quanjiao2", "neigong", "qinggong", "zhaojia", "jianfa", "daofa", "gunfa", "anqi", "shuangchi","bianfa","qinfa"}
                
                for i, v in ipairs(prepareList) do
                    if npcRole[v] then
                        local skill = Skill:getSkill(npcRole[v])
                        if not skill then
                            print(mapId, roleId, v, npcRole[v])
                        end
                    end
                end

                for i = 1, 20 do
                    if npcRole["skill" .. tostring(i)] ~= nil then
                        local skill = Skill:getSkill(npcRole["skill" .. tostring(i)])
                        if not skill then
                            print(mapId, roleId, "skill" .. tostring(i), npcRole["skill" .. tostring(i)])
                        end
                    end
                end
            end
        end
    end)

    self:addEditor(
        "NPC测试",
        "npcId#副本id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end
            local npcId = string.split(text, "#")[1]

            local mapId = string.split(text, "#")[2]

            if npcId == nil or mapId == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            local mapRoleBase = MapResHelper:getMapNpcBaseRes(mapId)

            if mapRoleBase == nil then
                PopText("请输入正确副本id" .. mapId)
                return
            end
            
            if mapRoleBase[npcId] == nil then
                PopText("请输入正确npcId" .. npcId)
                return
            end
            
            local npcRole = mapRoleBase[npcId]

            local mapRole_fb = MapResHelper:getMapRoleRes(mapId)
            for k,v in pairs(mapRole_fb) do 
                if v.baseId == npcRole.id then
                    npcRole = Helper:tableCover(npcRole,v)
                end
            end
            local map = User:getRole():getMapById(mapId)
            local maplayer = MainControllLayer:getLayer("MapLayer")
            if map ~= nil then
                local entryRoomId = map:getDefaultRoomId()
                if entryRoomId ~= nil then
                    map = User:getRole():initMapById(map.id)
                    map:setCallBackAndConnect(function()
                        -- map:enterMap()
                        map._isComingIn = true

                        local ControllLayer = MainControllLayer
                        local layer = ControllLayer:getLayer("MapLayer")
                        layer:setMap(map)
                        map:setCurrRoomId(entryRoomId) -- 遁地符传送到指定的房间
                        layer:replaceRoom(entryRoomId)
                        ControllLayer:pushLayer("MapLayer")

                        User:setRoleAttr("currMapId", map.id)
                        local role = npcRole
                        role.type = "role"
                        map:createRole(role)
                        map:addRoomRole(entryRoomId,role.id)
                        layer:setNeedRefreshMap()
                        local titleLayer = ControllLayer:getLayer("TitleLayer")
                        titleLayer:hide(true)

                        local MapRoleLayer = ControllLayer:getLayer("MapRoleLayer")
                        MapRoleLayer:show()
                        MapRoleLayer:onResume()
                        MapRoleLayer:maxZ()

                        local layer = ControllLayer:getLayer("PrintLayer")
                        layer:show(true)
                        layer:setLocalZOrder(10)
                        Audio:stopMusic()
                        self:hide()
                        self:destroyInstance()
                    end)
                end
            end	
        end
    )

    self:addEditor(
        "NPC战斗测试",
        "npcId#副本id",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end
            local npcId = string.split(text, "#")[1]

            local mapId = string.split(text, "#")[2]

            if npcId == nil or mapId == nil then
                PopText("请输入正确参数" .. text)
                return
            end

            local mapRoleBase = MapResHelper:getMapNpcBaseRes(mapId)

            if mapRoleBase == nil then
                PopText("请输入正确副本id" .. mapId)
                return
            end
            
            if mapRoleBase[npcId] == nil then
                PopText("请输入正确npcId" .. npcId)
                return
            end
            
            local npcRole = mapRoleBase[npcId]
            local FightLayer = require("app.views.layer.FightLayer.FightLayer")
            FightLayer:startMapFight({clone(User:getRole())}, {npcRole}, function(fightLayer, eventType,...)
                local fight = fightLayer:getFight()
                if eventType == FightLayer.EVENT_TYPE_FIGHT_READY then
                    -- 战斗开始的时候设置下玩家
                    local role = fight:getRoleByTeamIdAndInTeamId(1, 1)
                    fight:setPlayer(role)
                    -- fight:start()
                    fightLayer:printRolePrologue(1, "切磋")
                elseif eventType == FightLayer.EVENT_TYPE_FIGHT_START then
                    PopText("战斗开始!!!")
                elseif eventType == FightLayer.EVENT_TYPE_FIGHT_FINISH then
                    local winTeamId, teams = ...
                    -- 隐藏按钮区域
                    fightLayer:callUIMemFunc("setButtonAreaVisble", false)
                    -- 显示战斗结束文本区域
                    fightLayer:callUIMemFunc("showFightEndTextArea")

                    -- 设置战斗结束文本区域的文本
                    if winTeamId == 1 then
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 1, "胜利")
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 2, "你战胜了" .. npcRole.name)
                    else
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 1, "失败")
                        fightLayer:callUIMemFunc("setFightEndTextAreaText", 2, "你被" .. npcRole.name .. "打趴在地")
                    end
                    
                    fightLayer:callUIMemFunc("setFightEndTextAreaReleaseFunc", function()
                        fightLayer:hide(function()
                            fightLayer:destroyInstance()
                        end)
                    end)
                elseif eventType == FightLayer.EVENT_TYPE_FIGHT_RUNAWAY then
                    fightLayer:hide(function()
                        fightLayer:destroyInstance()
                    end)
                end
            end)
        end
    )

    self:addButton(
        "副本寻宝重置宝藏信息",
        function()
            local role = User:getRole()
            role:setTimeLimitFlag("BaoZangXinXiList", 0)
            role:setFlag("BaoZangOpenTime", GetTime() - 8 * 3600)
            PopText("重置成功")
        end
    )

    self:addButton(
        "重阳酆都玩法",
        function()
            self:fengduButton()
        end
    )

    self:addButton(
        "佣兵测试",
        function()
            self:yongbing()
        end
    )

    self:addButton(
        "无间林活动",
        function()
            self:addWuJianLin()
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:fengduButton()
    self.ListView:removeAllItems()

    self:addButton(
        "清除抓鬼次数限制",
        function()
            User:getRole():setFlag("捉鬼奖励", 0)
            PopText("抓鬼限制已清除")
        end
    )
    self:addButton(
        "清除奈何桥次数限制",
        function()
            User:getRole():setFlag("奈何桥玩法", 0)
            PopText("奈何桥限制已清除")
        end
    )
    self:addButton(
        "清除生死簿次数限制",
        function()
            User:getRole():setFlag("生死簿玩法", 0)
            PopText("生死簿限制已清除")
        end
    )
    self:addButton(
        "返回",
        function()
            self:mapButtons()
        end
    )
end

function TestFuncLayer:addWuJianLin()
    self.ListView:removeAllItems()
    self:addButton(
        "添加名单道具",
        function()
            local role = User:getRole()
            role:addItemCount("znq3wj1", 1)
            role:setInheritFlag("znq3bj1", role:getInheritFlag("znq3bj1") + 1)
        end
    )
    self:addButton(
        "添加地图道具",
        function()
            local role = User:getRole()
            role:addItemCount("znq3wj2", 1)
            role:setInheritFlag("znq3bj2", role:getInheritFlag("znq3bj2") + 1)
        end
    )
    self:addButton(
        "添加玉佩道具",
        function()
            local role = User:getRole()
            role:addItemCount("znq3wj3", 1)
            role:setInheritFlag("znq3bj3", role:getInheritFlag("znq3bj3") + 1)
        end
    )
    self:addButton(
        "添加令牌道具",
        function()
            local role = User:getRole()
            role:addItemCount("znq3wj4", 1)
            role:setInheritFlag("znq3bj4", role:getInheritFlag("znq3bj4") + 1)
        end
    )
    self:addButton(
        "添加钥匙道具",
        function()
            local role = User:getRole()
            role:addItemCount("znq3wj5", 1)
            role:setInheritFlag("znq3bj5", role:getInheritFlag("znq3bj5") + 1)
        end
    )
    self:addButton(
        "清除无间林道具相关标记",
        function()
            local role = User:getRole()
            role:setInheritFlag("znq3bj1", 0)
            role:setInheritFlag("znq3bj2", 0)
            role:setInheritFlag("znq3bj3", 0)
            role:setInheritFlag("znq3bj4", 0)
            role:setInheritFlag("znq3bj5", 0)
        end
    )
    self:addButton(
        "返回",
        function()
            self:mapButtons()
        end
    )
end

function TestFuncLayer:oldFightButtons()
    self.ListView:removeAllItems()

    self:addButton("生成战斗测试配置文件",function ()
        if device.platform ~= "windows" then
            PopText("该功能仅限于windows平台使用")
            return 
        end

        local fileName = "FightTestGMConfig.json"
        local fileUtil = cc.FileUtils:getInstance()
        local fullPath = fileUtil:getWritablePath() .. fileName

        -- 检查完整路径的文件是否存在
        if fileUtil:isFileExist(fullPath) then
            PopText("战斗系数测试配置文件已存在，若需重新生成，请先删除该文件")
            return
        end

        local FightConfig = require("app.models.fight.FightConfig")

        FightConfig:clearTestServerGMConfig()

        local template = {
            ["战斗GM系数"]=  {
                ["enabled"]= false,
                ["目标战斗闪躲值扩大倍数"] = 1,
                ["目标战斗招架值扩大倍数"] = 1
            }
        }

        local str = json.encode(template)

        local file = io.open(fullPath, "w+b")
        if file then
            file:write(str)
            file:close()
            PopText("生成战斗系数测试配置文件成功，路径：" .. fullPath)
        else
            PopText("生成战斗系数测试配置文件失败")
        end
        
    end)

    self:addButton("删除战斗测试配置文件",function ()
        if device.platform ~= "windows" then
            PopText("该功能仅限于windows平台使用")
            return 
        end

        local fileName = "FightTestGMConfig.json"
        local fileUtil = cc.FileUtils:getInstance()
        local fullPath = fileUtil:getWritablePath() .. fileName

        -- 检查完整路径的文件是否存在
        if not fileUtil:isFileExist(fullPath) then
            PopText("战斗系数测试配置文件不存在，无需删除")
            return
        end

        local success = os.remove(fullPath)
        
        if success then
            local FightConfig = require("app.models.fight.FightConfig")
            
            FightConfig:clearTestServerGMConfig()
            PopText("删除战斗测试配置文件成功")
        else
            PopText("删除战斗测试配置文件失败，请手动删除：" .. fullPath)
        end
    end)

    self:addButton("重新加载",function ()
        local FightConfig = require("app.models.fight.FightConfig")

        FightConfig:clearTestServerGMConfig()

        PopText("重新加载战斗测试配置文件成功")
    end)

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:challengeMapButtons()
    self.ListView:removeAllItems()
    local ChallengeMapResource = require("app.models.ChallengeMap.ChallengeMapResource")
    local ChallengeMapSystem = require("app.models.ChallengeMap.ChallengeMapSystem")
    local StatusTagsResourceHelper = require("app.models.RoleStatusTags.StatusTagsResourceHelper")

    self:addEditor(
        "修改轶闻副本玩家状态标识",
        "id;value",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local mapLayer = MainControllLayer:getLayerWithoutCreate("NewMapLayer")

            if not mapLayer then
                PopText("非轶闻副本内不能使用！")
                return
            end

            local role = mapLayer:getPlayer()

            local values = string.split(text, ";")

            role:setRoleStatusTags(values[1], tonumber(values[2]))

            PopText("修改成功 : " .. values[1] .. " : " .. values[2])
        end
    )

    self:addEditor(
        "修改轶闻副本玩家传承状态标识",
        "id;value",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local mapLayer = MainControllLayer:getLayerWithoutCreate("NewMapLayer")

            if not mapLayer then
                PopText("非轶闻副本内不能使用！")
                return
            end

            local role = mapLayer:getPlayer()

            local values = string.split(text, ";")

            role:setInheritRoleStatusTags(values[1], tonumber(values[2]))

            PopText("修改成功 : " .. values[1] .. " : " .. values[2])
        end
    )

    self:addEditor(
        "修改轶闻副本玩家时间状态标识",
        "id;value",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local mapLayer = MainControllLayer:getLayerWithoutCreate("NewMapLayer")

            if not mapLayer then
                PopText("非轶闻副本内不能使用！")
                return
            end

            local role = mapLayer:getPlayer()

            local values = string.split(text, ";")

            role:setTimeStatusTags(values[1], tonumber(values[2]))

            PopText("修改成功 : " .. values[1] .. " : " .. values[2])
        end
    )

    self:addEditor(
        "修改轶闻副本玩家时间传承状态标识",
        "id;value",
        function(editBox, text)
            if text == nil or text == "" then
                PopText("请输入正确参数" .. text)
                return
            end

            local mapLayer = MainControllLayer:getLayerWithoutCreate("NewMapLayer")

            if not mapLayer then
                PopText("非轶闻副本内不能使用！")
                return
            end

            local role = mapLayer:getPlayer()

            local values = string.split(text, ";")

            role:setInheritTimeStatusTags(values[1], tonumber(values[2]))

            PopText("修改成功 : " .. values[1] .. " : " .. values[2])
        end
    )

    self:addButton("轶闻副本通关结算",function()
        local mapLayer = MainControllLayer:getLayerWithoutCreate("NewMapLayer")

        if not mapLayer then
            PopText("非轶闻副本内不能使用！")
            return
        end

        ChallengeMapSystem:getInstance():clearTheMap(mapLayer._currMap,
            function(ok, arg1, arg2)
                if ok then
                    local itemList = arg1
                    local tips = arg2 or "若背包已满，则可通过江湖邮驿获取此次奖励。"
                    PopupLayerController:showLayer(
                        "ChallengeMapFinishPresenter",
                        function(layer)
                            layer:setRole(mapLayer._currMap:getPlayer())
                            layer:setButtonLeave(
                                "离开",
                                function()
                                    mapLayer._currMap:quit()
                                    layer:hideLayer()
                                end
                            )
                            layer:showLayer(itemList)
                            layer:setTextTips(tips)
                        end
                    )
                else
                    local errmsg = arg1
                    PopText(errmsg)
                end
            end)
    end)

    self:addButton(
        "通关轶闻副本标记(重启失效)",
        function ()
            local all = ChallengeMapResource:getInstance():getMapInfosByType(1)
            local list = {}
            for id,_ in pairs(all) do
                table.insert( list,id )
            end

            for i,v in ipairs(all) do
                ChallengeMapSystem:getInstance():initCompletedMapIds(list)
            end

            PopText("通关轶闻副本标记设置成功")
        end
    )

    self:addEditor(
        "通关指定轶闻副本标记(重启失效)",
        "副本id",
        function(editBox, text)
            local mapId = text
            if mapId == nil then
                PopText("请输入正确的副本ID")
                return
            end

            local mapInfo = ChallengeMapResource:getInstance():getMapInfoById(mapId)
            if mapInfo.type ~= 1 then
                PopText("该副本非轶闻副本类型")
                return
            end

            ChallengeMapSystem:getInstance():setCompletedMapId(mapId)

            PopText("【".. mapInfo.name .."(".. mapInfo.gradeName.. ")】通关标记设置成功")
        end
    )

    self:addButton(
        "恢复轶闻值",
        function()
            HttpManagerEx:revertAnecdote(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        PopText("恢复轶闻值成功")
                    else
                        PopText(errmsg)
                    end
                end,
                IS_SHOW_WAITING
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:merchantButtons()
    self.ListView:removeAllItems()

    self:addEditor("商品重复购买检测测试","输入商品id",function (editBox, text)
        local goodsId = text
        if not goodsId then
            PopText("商品ID无效")
            return
        end
        local GoodsHelper = require("app.models.Store.GoodsHelper")

        local isDuplicate = GoodsHelper:checkDuplicatePurchase(User:getRole(), goodsId)
        
        if isDuplicate then
            PopText("商品重复购买检测：条件通过，不可被购买")
        else
            PopText("商品重复购买检测：条件不通过，可以被购买")
        end
    end)

    self:addButton(
        "功绩商人",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "zjsr"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "获取声望商人列表",
        function()
            self.ListView:removeAllItems()
            self:addButton(
                "返回",
                function()
                    self:merchantButtons()
                end
            )
            for i = 1, 26 do
                self:addButton(
                    "声望商人" .. tostring(i),
                    function()
                        local Chapman = require("app.models.Chapman.Chapman")
                        local npc = Role:create()
                        npc.canSale = 1
                        local npcIndex = tostring(i)
                        if i < 10 then
                            npcIndex = "0" .. tostring(i)
                        end
                        npc.id = "shengwang" .. npcIndex
                        Chapman:getPrestigeChapmanStoreList(npc)
                    end
                )
            end
        end
    )

    self:addButton(
        "梦呓商人",
        function()
            PopupLayerController:showLayer(
                "DreamStoreLayer",
                function(layer)
                    layer:showLayer()
                end
            )
        end
    )

    self:addButton(
        "黑市商人",
        function()
            PopupLayerController:showLayer("BlackStorePresenter",function(layer)
                layer:setRole(User:getRole())
                layer:showLayer()
            end)
        end
    )
    self:addButton(
        "冥币商人",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "npc201_65"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "银票商人",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "npc201_999"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "周年礼券商人",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "zhounianqingsc"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "香囊商人",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "21xiangnangnpc"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "续卷商人",
        function()
            PopupLayerController:showLayer(
                "XuJuanStorePresent",
                function(layer)
                    layer:showLayer()
                    layer:setNpcName("墨无锋")
                end
            )
        end
    )

    self:addButton(
        "续卷回收商人1",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "22breakyichusrnpc"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "续卷回收商人2",
        function()
            local Chapman = require("app.models.Chapman.Chapman")
            local npc = Role:create()
            npc.canSale = 1
            npc.baseId = "22breakyichusrnpc02"
            Chapman:getNpcChapman(npc)
        end
    )

    self:addButton(
        "选择新商人",
        function()
            self:addEditor(
                "输入新商人id",
                "商店表中的npcId",
                function(editBox, text)
                    local npcId = text
                    if npcId == nil then
                        PopText("请输入正确的npcid")
                        return
                    end
                    local Chapman = require("app.models.Chapman.Chapman")
                    local npc = Role:create()
                    npc.canSale = 1
                    npc.baseId = npcId

                    Chapman:getNpcChapman(npc)
                end
            )
        end
    )

    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )
end

function TestFuncLayer:setShenBingAttrBtn()
    self.ListView:removeAllItems()

    -- damage = 0,		-- 伤害值
    -- yindu = 0, 		-- 硬度值
    -- rendu = 0, 		-- 韧度值
    -- weight = 0,		-- 重量值
    -- wanhaodu         -- 完好度
    local role = User:getRole()
    local items =
        role:getItems(
        function(item)
            if item.type == "神兵" then
                return true
            else
                return false
            end
        end
    )
    if MapIsEmpty(items) == true then
        PopText("背包中没有神兵")
        return
    end
    Helper:print_lua_table(items)
    local weapon = Item:getOneItemByKey(items[1].itemId)
    if weapon == nil then
        return
    end
    local ShenBingDuanZao = require("app.models.ShenBing.DuanZao.ShenBingDuanZao")
    self:addButton(
        "神兵伤害值 + 10",
        function()
            weapon.damage = weapon.damage + 10
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("神兵伤害值 + 10")
        end
    )
    self:addButton(
        "神兵硬度值 + 10",
        function()
            weapon.yindu = weapon.yindu + 10
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("神兵硬度值 + 10")
        end
    )
    self:addButton(
        "神兵韧度值 + 10",
        function()
            weapon.rendu = weapon.rendu + 10
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("神兵韧度值 + 10")
        end
    )
    self:addButton(
        "神兵重量值 + 10",
        function()
            weapon.weight = weapon.weight + 10
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("神兵重量值 + 10")
        end
    )
    self:addButton(
        "神兵完好度设为100",
        function()
            weapon.wanhaodu = 100
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("神兵完好度设为100")
        end
    )
    self:addButton(
        "神兵完好度设为0",
        function()
            weapon.wanhaodu = 0
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            role:setEquipByName("weapon", nil)
            PopText("神兵完好度设为0")
        end
    )
    self:addButton(
        "淬炼次数次数 + 50",
        function()
            weapon.cuilianCount = weapon.cuilianCount + 50
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("淬炼次数 + 50")
        end
    )
    self:addButton(
        "淬炼次数次数 + 20",
        function()
            weapon.cuilianCount = weapon.cuilianCount + 20
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("淬炼次数 + 20")
        end
    )
    self:addButton(
        "淬炼次数次数 + 1",
        function()
            weapon.cuilianCount = weapon.cuilianCount + 1
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            PopText("淬炼次数 + 1")
        end
    )
    self:addButton(
        "神兵特性值 + 10",
        function()
            weapon.effctNum = weapon.effctNum + 10
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            print("神兵特性值 = ", weapon.effctNum)
            PopText("神兵特性值 + 10")
        end
    )
    self:addButton(
        "神兵特性值 + 1",
        function()
            weapon.effctNum = weapon.effctNum + 1
            ShenBingDuanZao:updateShenBingInfo(weapon, role)
            print("神兵特性值 = ", weapon.effctNum)
            PopText("神兵特性值 + 1")
        end
    )
    self:addButton(
        "收藏积分-100",
        function()
            User:getRole():addAttr("collectScore", -100)
        end
    )
    self:addButton(
        "返回",
        function()
            self:weapon()
        end
    )
end

--@desc 毒药相关
function TestFuncLayer:poison()
    self.ListView:removeAllItems()
    --@RefType [app.models.role.Role#Role]
    local role = User:getRole()
    
    self:addButton(
        "返回",
        function()
            self:setMainBtn()
        end
    )

    self:addButton(
        "开启药囊",
        function()
            local flag = role:getInheritFlag("毒药系统")
            if flag < 1 then
                role:setInheritFlag("毒药系统", 1)
            end
            PopText("开启药囊")
        end
    )

    self:addButton(
        "关闭药囊",
        function()
            local flag = role:getInheritFlag("毒药系统")
            if flag >= 1 then
                role:setInheritFlag("毒药系统", 0)
            end
            PopText("关闭药囊")
        end
    )

    self:addButton(
        "开启淬毒",
        function()
            local flag = role:getInheritFlag("毒药系统")
            if flag < 2 then
                role:setInheritFlag("毒药系统", 2)
            end
            PopText("开启淬毒")
        end
    )

    self:addButton(
        "关闭淬毒",
        function()
            local flag = role:getInheritFlag("毒药系统")
            if flag >= 2 then
                role:setInheritFlag("毒药系统", 1)
            end
            PopText("关闭淬毒")
        end
    )
    self:addButton(
        "制药材料添加",
        function()
            local role = User:getRole()
            for i = 1, 59 do
                local item = {}
                if i < 10 then
                    item = Item:getOneItemByKey("duyaoyc00" .. i)
                else
                    item = Item:getOneItemByKey("duyaoyc0" .. i)
                end
                if item ~= nil then
                    role:addItemCount(item.id, 10)
                end
            end
            PopText("制药材料添加成功")
        end
    )
end

function TestFuncLayer:yongbing()
    self.ListView:removeAllItems()

    self:addButton(
        "返回",
        function()
            self:mapButtons()
        end
    )

    self:addButton(
        "清空技能熟练度",
        function()
            local role = User:getRole()
            local mapNpcAttrModify = Helper:getDef(role:getAttr("mapNpcAttrModify"), {})
            for k, v in pairs(mapNpcAttrModify) do
                v.activeZhaos = {}
            end
            role:setAttr("mapNpcAttrModify", mapNpcAttrModify)
            PopText("清空技能熟练度")
        end
    )

    self:addButton(
        "熟练度加100",
        function()
            local role = User:getRole()
            local mapNpcAttrModify = Helper:getDef(role:getAttr("mapNpcAttrModify"), {})
            for k, v in pairs(mapNpcAttrModify) do
                role:addMapNpcZhaoExp(v.npcId, 100)
            end
            role:setAttr("mapNpcAttrModify", mapNpcAttrModify)
            PopText("熟练度加100")
        end
    )

    self:addButton(
        "熟练度加1000",
        function()
            local role = User:getRole()
            local mapNpcAttrModify = Helper:getDef(role:getAttr("mapNpcAttrModify"), {})
            for k, v in pairs(mapNpcAttrModify) do
                role:addMapNpcZhaoExp(v.npcId, 1000)
            end
            role:setAttr("mapNpcAttrModify", mapNpcAttrModify)
            PopText("熟练度加1000")
        end
    )

    self:addButton(
        "熟练度加10000",
        function()
            local role = User:getRole()
            local mapNpcAttrModify = Helper:getDef(role:getAttr("mapNpcAttrModify"), {})
            for k, v in pairs(mapNpcAttrModify) do
                role:addMapNpcZhaoExp(v.npcId, 1000)
            end
            role:setAttr("mapNpcAttrModify", mapNpcAttrModify)
            PopText("熟练度加10000")
        end
    )
end

function TestFuncLayer:uiSkinTest()
    self.ListView:removeAllItems()

    self:addButton(
        "删除所有已购买皮肤",
        function()
            HttpManagerEx:testDeleteAllUiThemes(
                function(status, errcode, errmsg, data)
                    if status == 200 and errcode == 0 then
                        local HouseSkin = require("app.models.ChangeHouseSkin.HouseSkin")
                        HouseSkin:setSkinId("default")
                        PopText("删除成功")
                    else
                        print(status, errcode, errmsg)
                        PopText("删除失败")
                    end
                end
            )
        end
    )
    
    self:addButton("返回", function()
        self:setMainBtn()
    end)
end

function TestFuncLayer:addEditor(name, defaultText, btnFunc)
    if name then
		if GameChannelContext:checkGMIsOpen(name) == false then
			return
		end
	else
		return 
	end

    local panel = self.Panel_1:clone()

    Helper:convertUIByParent(panel)

    if btnFunc == nil then
        return
    end

    if defaultText == nil then
        defaultText = "请输入"
    end

    panel.Text_desc:setString(gmShortLabel(name))
    local size = panel.Image_num:getContentSize()
    local editBox = ccui.EditBox:create(size, defaultText)
    editBox:setInputMode(1)
    editBox:setInputFlag(3)
    editBox:setReturnType(1)
    editBox:setFontSize(48)
    editBox:addTo(panel)
    editBox:setPosition(panel.Image_num:getPositionX(), panel.Image_num:getPositionY())
    editBox:setTag(999)

    editBox:onEditHandler(
        function(event)
            if event.name == "return" then
            end
        end
    )

    panel.Button_back:releaseFunc(
        function()
            if btnFunc ~= nil then
                btnFunc(editBox, editBox:getText())
            end
        end
    )

    self.ListView:pushBackCustomItem(panel)

    return editBox
end

function TestFuncLayer:addTextEditor(name, defaultText)
    if name then
		if GameChannelContext:checkGMIsOpen(name) == false then
			return
		end
	else
		return 
	end

    local panel = self.Panel_2:clone()

    Helper:convertUIByParent(panel)

    if defaultText == nil then
        defaultText = "请输入"
    end

    panel.Text_desc:setString(gmShortLabel(name))
    local size = panel.Image_num:getContentSize()
    local editBox = ccui.EditBox:create(size, defaultText)
    editBox:setInputMode(1)
    editBox:setInputFlag(3)
    editBox:setReturnType(1)
    editBox:setFontSize(48)
    editBox:addTo(panel)
    editBox:setPosition(panel.Image_num:getPositionX(), panel.Image_num:getPositionY())
    editBox:setTag(999)

    editBox:onEditHandler(
        function(event)
            if event.name == "return" then
            end
        end
    )

    panel.editBox = editBox

    self.ListView:pushBackCustomItem(panel)
end

function TestFuncLayer:addButton(name, func)
    if name then
		if GameChannelContext:checkGMIsOpen(name) == false then
			return
		end
	else
		return 
	end

    local panel = self.Panel:clone()
    Helper:convertUIByParent(panel)

    if func == nil then
        return
    end

    panel.Text_button_1:setString(gmShortLabel(name))
    panel.Button_1:releaseFunc(
        function()
            func()
        end
    )
    panel.Button_1:setSize(800, 100)

    self.ListView:pushBackCustomItem(panel)
end

function TestFuncLayer:addTimeEditor(name, func)
    local row = self.Panel_time:clone()
	Helper:convertUIByParent(row)

    self:createTimeEditBox(row)
    self.ListView:pushBackCustomItem(row)

	row.Text_desc:setString(gmShortLabel(name))
	row.Button_ok:releaseFunc(
        function()
            func(row)
        end
    )
end

function TestFuncLayer:statusTags()
    self.ListView:removeAllItems()

    local RoleStatusTagsTest = require("app.views.layer.DebugLayer.RoleStatusTag.RoleStatusTagsTest")

    RoleStatusTagsTest:showTest(self)

    self:addButton("返回", function()
        self:setMainBtn()
    end)
end

function TestFuncLayer:createTimeEditBox(row)
	local size = row.Image_year:getContentSize()
	local year = ccui.EditBox:create(size, os.date("%Y", os.date(WEB_TIME)))
	year:setInputMode(1)
	year:setInputFlag(3)
	year:setReturnType(1)
	year:setFontSize(48)
	year:setTag(770)
	year:addTo(row)
	year:setPosition(row.Image_year:getPositionX(), row.Image_year:getPositionY())
	
	local size = row.Image_mon:getContentSize()
	local month = ccui.EditBox:create(size, os.date("%m", os.date(WEB_TIME)))
	month:setInputMode(1)
	month:setInputFlag(3)
	month:setReturnType(1)
	month:setFontSize(48)
	month:setTag(771)
	month:addTo(row)
	month:setPosition(row.Image_mon:getPositionX(), row.Image_mon:getPositionY())
	
	local size = row.Image_date:getContentSize()
	local day = ccui.EditBox:create(size, os.date("%d", os.date(WEB_TIME)))
	day:setInputMode(1)
	day:setInputFlag(3)
	day:setReturnType(1)
	day:setFontSize(48)
	day:setTag(772)
	day:addTo(row)
	day:setPosition(row.Image_date:getPositionX(), row.Image_date:getPositionY())
	
	local size = row.Image_hour:getContentSize()
	local hour = ccui.EditBox:create(size, os.date("%H", os.date(WEB_TIME)))
	hour:setInputMode(1)
	hour:setInputFlag(3)
	hour:setReturnType(1)
	hour:setFontSize(48)
	hour:setTag(773)
	hour:addTo(row)
	hour:setPosition(row.Image_hour:getPositionX(), row.Image_hour:getPositionY())
	
	local size = row.Image_min:getContentSize()
	local minute = ccui.EditBox:create(size, os.date("%M", os.date(WEB_TIME)))
	minute:setInputMode(1)
	minute:setInputFlag(3)
	minute:setReturnType(1)
	minute:setFontSize(48)
	minute:setTag(774)
	minute:addTo(row)
	minute:setPosition(row.Image_min:getPositionX(), row.Image_min:getPositionY())
end

function TestFuncLayer:setButton()
    self.Text_return:releaseFunc(
        function()
            self:hide(
                function()
                    self:removeFromParent(true)
                end
            )
        end
    )
end

-- ★ 2026-10-23：私服 GM 一键能力合集。
--   #7  武学满级方案：**加经验**到 1000 级（不是直接写等级）⇒ 触发毒药配方解锁
--   #10 毒药：学知识 / 解锁全部配方 / 发全部制药材料
--   #11 获得所有书籍 + 背包/仓库 500 格
--   #13 所有书籍入书匣并满级 1000
--   #21 装饰箱 + 所有武学云境
--   #25 获得所有头衔
--   #26 心神上限一键突破（服务端逐级升，补足精力）
function TestFuncLayer:gmOneKeyFunc()
    self.ListView:removeAllItems()

    self:addButton("返回", function()
        self:setMainBtn()
    end)

    -- ★ 2026-10-26：放在最上面，免去在长列表里翻找
    self:addButton("存档导出（完整备份）", function()
        self:gmSaveExport()
    end)

    self:addButton("存档导入（选择备份）", function()
        self:gmSaveImportList()
    end)

    -- ★ 2026-10-27：完整重置当前角色（账号资产保留）。
    --   服务端 create_role 现在只重置**当前 slot 的 role_id**：
    --   元宝/月卡/已购存档位/皮肤保留，角色进度/家园/神兵/传承次数清空并归档。
    self:addButton("重置当前角色（保留账号资产）", function()
        local DialogALayer = require("app.views.layer.DialogLayer.DialogALayer")
        local dialog = DialogALayer:getInstance()
        dialog:hide()
        dialog:show("确定重置当前角色吗？\n元宝、月卡、已购存档位、皮肤会保留；\n角色进度、家园、神兵、传承次数将清空并归档。")
        dialog:setBack(false)
        dialog:setButton2("取消", function() end)
        dialog:setButton1("确定重置", function()
            HttpManagerEx:createRole(function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    if Account and Account.deleteLocalData then
                        Account:deleteLocalData()
                    end
                    if DataBase then
                        DataBase:resetRoleData()
                    end
                    PopText("角色已重置，正在重启…")
                    if Game and Game.restart then
                        Game:restart()
                    end
                else
                    PopText(errmsg or "重置失败")
                end
            end, IS_SHOW_WAITING)
        end)
    end)

    -- ★ 2026-10-26：导入后客户端本地还是旧档时，用它强制拉服务端档
    self:addButton("强制下载服务端存档（清本地重登）", function()
        if Account and Account.deleteLocalData and Account.downloadUserData and DataBase then
            Account:deleteLocalData()
            Account:downloadUserData(function(eventName, roleData)
                if eventName == "有存档" and roleData then
                    DataBase:setRoleData(roleData)
                    PopText("已下载服务端存档，正在重启游戏…")
                    if Game and Game.restart then
                        Game:restart()
                    end
                else
                    PopText("下载服务端存档失败，请重启后重试")
                end
            end)
        else
            PopText("当前客户端没有下载存档接口")
        end
    end)

    self:addButton("一键解锁全部锻造图谱（44本满级）", function()
        self:gmForgeAll()
    end)

    self:addButton("修改神兵描述/特效（逐把编辑）", function()
        self:gmShenBingEditList()
    end)

    self:addButton("武学满级方案（先补全武学，再逐个加经验）", function()
        local role = User:getRole()
        local skills = Skill:getSkillMap()
        local added, done, failed = 0, 0, 0
        local firstError = nil
        -- ★ 2026-12-03：与「增加所有技能」同源风险 —— 这批循环会让
        --   Role_Skill:setSkill 对每门技能 RichPrint 一条，PrintUI 全文重排
        --   700+ 次，真机可能 ANR/闪退。批量期间临时静音，结束后立即恢复。
        local oldRichPrint = RichPrint
        RichPrint = function() end
        -- ★ 2026-10-27：批量加技能期间暂停 60 秒自动上传，避免把半截 skills 传上去。
        GM_SYNC_BUSY = true
        local okLoop, errLoop = pcall(function()
            -- ★★ 2026-10-28（老板反馈「武学只获得几个 / 已超最大等级 600」）：
            --   旧实现**边加武学边加经验**，循环到易天诀（innatePointSwitch）时
            --   `SkillHelper:getExp(sid, 1000)` 命中它的 600 级经验表，抛
            --   「已超最大等级 600」⇒ 整个循环中断 ⇒ 只有前几门武学落袋。
            --   现在拆成两阶段：
            --     ① 先把所有武学补到 exp=1（只认 skill.id，中文名/别名去重）；
            --     ② 再逐门加经验，每门单独 pcall + 按该武学自身上限夹取。
            --   这样任何一门（含易天诀）失败都不会影响其他武学。
            local ids, seen = {}, {}
            for _k, skill in pairs(skills) do
                -- ★ 只认「值里的真 id」：skillMap 同时用 id 和中文名做键，
                --   拿表键当 id 会把 700+ 门武学写成 1500+ 条脏数据。
                local sid = type(skill) == "table" and skill.id or nil
                if type(sid) == "string" and sid ~= "" and not seen[sid] then
                    seen[sid] = true
                    ids[#ids + 1] = sid
                    if role:getSkill(sid) == nil then
                        local okOne = pcall(function()
                            role:setSkill(sid, {id = sid, exp = 1})
                        end)
                        if okOne then
                            added = added + 1
                        else
                            failed = failed + 1
                            firstError = firstError or (sid .. " 无法添加")
                        end
                    end
                end
            end

            -- ★★ 2026-11-15（「自动添加武学有些门派心法没有添加」）：
            --   门派心法记在 `script.family.family` 的 `familySkill`（28 个门派），
            --   个别热更/副本表里它们不在 `skill.lua["skills"]` ⇒ 上面的循环漏掉。
            --   这里按门派表再补一遍（`seen` 去重，找不到对应 Skill 的跳过）。
            pcall(function()
                local fam = require("script.family.family")
                local depth = 0
                local function walk(o)
                    if type(o) ~= "table" or depth > 6 then
                        return
                    end
                    depth = depth + 1
                    local fs = o.familySkill
                    if type(fs) == "string" and fs ~= "" and not seen[fs] then
                        seen[fs] = true
                        ids[#ids + 1] = fs
                        if role:getSkill(fs) == nil then
                            local okOne = pcall(function()
                                if Skill:getSkill(fs) == nil then
                                    error("资源里没有这门心法")
                                end
                                role:setSkill(fs, {id = fs, exp = 1})
                            end)
                            if okOne then
                                added = added + 1
                            else
                                failed = failed + 1
                                firstError = firstError or (fs .. " 无法添加")
                            end
                        end
                    end
                    for _, v in pairs(o) do
                        if type(v) == "table" then
                            walk(v)
                        end
                    end
                    depth = depth - 1
                end
                walk(fam)
            end)

            for _, sid in ipairs(ids) do
                local okOne, errOne = pcall(function()
                    local skill = Skill:getSkill(sid)
                    if skill == nil then
                        error("技能不存在")
                    end
                    -- 每门武学自己的等级上限：易天诀/周公之术/洗髓经等知识类
                    -- 有 getMaxLv()（经验表只有 600 级）；普通武学走突破上限。
                    local cap = nil
                    if type(skill.getMaxLv) == "function" then
                        local okMax, v = pcall(function() return skill:getMaxLv() end)
                        if okMax then cap = tonumber(v) end
                    end
                    if cap == nil then
                        local okLimit, v = pcall(function()
                            return SkillHelper:getSkillLvLimit(role, sid)
                        end)
                        if okLimit then cap = tonumber(v) end
                    end
                    cap = math.max(1, math.min(1000, tonumber(cap) or 1000))
                    local target = nil
                    local okExp, v = pcall(function() return SkillHelper:getExp(sid, cap) end)
                    if okExp then target = tonumber(v) end
                    -- 经验表比 cap 更短时逐级回退（最多 64 次），避免死循环。
                    local lv, guard = cap, 0
                    while target == nil and lv > 1 and guard < 64 do
                        lv = lv - 1
                        guard = guard + 1
                        local ok2, v2 = pcall(function() return SkillHelper:getExp(sid, lv) end)
                        if ok2 then target = tonumber(v2) end
                    end
                    if target == nil then
                        error("经验表取不到目标值")
                    end
                    local have = tonumber(role:getSkillExp(sid)) or 0
                    local delta = target - have
                    if delta > 0 then
                        -- ★ 只走"加经验"：`__addSkillExpUnchecked` 是她的加经验实现
                        --   （会按 exp→lv 换算并触发属性重算），**不**直接写等级。
                        --   不用 `addSkillExpBySkillId` 是因为它会按角色等级逐门弹
                        --   「缺乏实战经验」，GM 一键会刷屏几百条。
                        role:__addSkillExpUnchecked(sid, delta)
                    end
                end)
                if okOne then
                    done = done + 1
                else
                    failed = failed + 1
                    firstError = firstError or (sid .. "：" .. tostring(errOne))
                end
            end
        end)
        GM_SYNC_BUSY = false
        RichPrint = oldRichPrint
        if not okLoop then
            PopText("武学满级执行失败：" .. tostring(errLoop))
        end
        -- 技能等级变化后重扫毒药配方 / 锻造知识
        pcall(function()
            require("app.models.Poison.PoisonFormula"):init()
        end)
        pcall(function()
            local F = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if F and F.refresh then F:refresh() end
        end)
        local tip = "武学满级完成：" .. done .. " 门（经验方式，新增 "
            .. added .. " 门）"
        if failed > 0 then
            tip = tip .. "；失败 " .. failed .. " 门"
            if firstError then
                tip = tip .. "（首条：" .. tostring(firstError) .. "）"
            end
        end
        PopText(tip)
        RichPrint("main", "HIY" .. tip)
        -- ★ 循环结束后上传完整角色档，覆盖可能发生过的半截上传。
        self:syncRoleToServer(false)
    end)

    -- ★★ 2026-11-15（「怎么输入添加武学」）：单门武学输入添加。
    --   自动补全走的是 skill.lua 全表；想只加某一门（含门派心法/自创式别名），
    --   在这里填「名称或ID」，可选「;等级」（默认只给 1 经验，避免一次顶满）。
    self:addEditor(
        "按名称或ID添加单门武学（如 云龙心法 / yunlongxinfa；可填 ;等级）",
        "武学名称或ID;等级(可空)",
        function(editBox, text)
            local raw = tostring(text or ""):match("^%s*(.-)%s*$") or ""
            if raw == "" then
                PopText("请填写武学名称或ID")
                return
            end
            local parts = string.split(raw, ";")
            local key = tostring(parts[1] or ""):match("^%s*(.-)%s*$") or ""
            local wantLv = tonumber(parts[2])
            local role = User:getRole()
            local skill = nil
            if key ~= "" then
                skill = Skill:getSkill(key)
                if skill == nil then
                    local dict = Skill:getSkillsNameDict()
                    skill = dict[key]
                end
            end
            if skill == nil or skill.id == nil then
                PopText("找不到这门武学：" .. tostring(key))
                return
            end
            local sid = skill.id
            local before = role:getSkill(sid) ~= nil
            local ok, err = pcall(function()
                role:setSkill(sid, {id = sid, exp = 1})
            end)
            if not ok then
                PopText("添加失败：" .. tostring(err))
                return
            end
            if wantLv and wantLv > 1 then
                pcall(function()
                    local target = SkillHelper:getExp(sid, math.floor(wantLv))
                    local have = tonumber(role:getSkillExp(sid)) or 0
                    if target and target > have then
                        role:__addSkillExpUnchecked(sid, target - have)
                    end
                end)
            end
            PopText((before and "已更新：" or "已添加：") .. tostring(skill.name or sid))
            self:syncRoleToServer(false)
        end
    )

    -- ★ 2026-11-15（「自创相关的修改功能想多一点」）：
    --   三个整包级 GM 操作，全部落在她自己的自创表/账本里（见服务端 gm_test）。
    self:addButton("自创：一键解锁全部颜料/名字后缀/描述系列", function()
        HttpManagerEx:testSelfSkillUnlockAll(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                User:getRole():getSelfCreatedSkillSystem():downloadData()
                PopText("自创样式已全部解锁")
            else
                PopText(errmsg or "解锁失败")
            end
        end, IS_SHOW_WAITING)
    end)

    self:addButton("自创：全部招式升为神通品质（6 条满词缀）", function()
        HttpManagerEx:testSelfSkillMaxZhaos(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                User:getRole():getSelfCreatedSkillSystem():downloadData()
                PopText("自创招式已神通化")
            else
                PopText(errmsg or "神通化失败")
            end
        end, IS_SHOW_WAITING)
    end)

    self:addButton("自创：把所有书籍招式补满 6 招（可直接成书）", function()
        HttpManagerEx:testSelfSkillFillZhaos(6, function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                User:getRole():getSelfCreatedSkillSystem():downloadData()
                PopText("自创招式已补满")
            else
                PopText(errmsg or "补齐失败")
            end
        end, IS_SHOW_WAITING)
    end)

    self:addButton("自创：新建品质模式（顶配/随机，点击切换）", function()
        HttpManagerEx:testSetSelfSkillQuality("toggle", function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                local mode = data and data.qualityMode or ""
                PopText(mode == "random"
                    and "自创：随机品质（可刷词条，神通约 3%）"
                    or "自创：顶配品质（固定神通/6 词缀）")
            else
                PopText(errmsg or "品质模式切换失败")
            end
        end, IS_SHOW_WAITING)
    end)

    self:addButton("毒药一键（知识+配方+材料）", function()
        local role = User:getRole()
        local pf = require("script.others.poisonformula")["peifang"]
        local Items = require("script.map.mapItemAttr.Items")

        -- 1) 毒药知识：配方 type=1 的 belong 技能
        local learned = 0
        for _, row in pairs(pf) do
            if row.type == 1 and row.belong and role:getSkill(row.belong) == nil then
                role:setSkill(row.belong, {id = row.belong, exp = SkillHelper:getExp(row.belong, 1000)})
                learned = learned + 1
            end
        end
        -- 毒术书籍（type=0 配方的载体）
        for iid, r in pairs(Items) do
            if type(r) == "table" and r.type == "毒术书籍" then
                role:addItemCount(iid, 1)
            end
        end

        -- 2) 解锁全部配方
        local PoisonFormula = require("app.models.Poison.PoisonFormula")
        if PoisonFormula.unlockAllFormulas then
            PoisonFormula:unlockAllFormulas()
        else
            PoisonFormula:init()
        end

        -- 3) 全部毒药材料（制药材料）
        local mat = 0
        for iid, r in pairs(Items) do
            if type(r) == "table" and r.type == "制药材料" then
                role:addItemCount(iid, 99)
                mat = mat + 1
            end
        end

        role:setInheritFlag("毒药系统", 2)
        PopText("毒药：知识 " .. learned .. " 门，材料 " .. mat .. " 种，配方已全解锁")
    end)

    self:addButton("获得所有书籍", function()
        local role = User:getRole()
        local Items = require("script.map.mapItemAttr.Items")
        local n = 0
        for iid, r in pairs(Items) do
            if type(r) == "table" and (r.type == "书籍" or r.type == "毒术书籍" or r.type == "神书") then
                role:addItemCount(iid, 1)
                n = n + 1
            end
        end
        PopText("获得书籍 " .. n .. " 种")
    end)

    -- ★ 2026-10-26（玩家建议「书箱的书籍能修改的等级多一些」）：
    --   原按钮把目标写死 1000；抽成 fillLiterary(target)，再给一个可输入目标的编辑器。
    local function fillLiterary(target)
        target = tonumber(target) or 1000
        if target < 1 then
            target = 1
        end
        local role = User:getRole()
        local Items = require("script.map.mapItemAttr.Items")
        local BookLiterary = require("app.models.book.BookLiterary")
        -- ★ 2026-10-28（玩家「书匣满级后全部书读不了」）：
        --   研读条件已经改成「书等级 ≤ 读书识字+1」，但保险起见把两门
        --   知识技能也抬到目标等级；旧代码只在技能缺失时设 1000，
        --   填 3000/5000 时书等级远高于技能，仍会被拦。
        local function ensureSkillLv(sid, lv)
            local cur = role:getSkill(sid)
            local curExp = cur and tonumber(cur.exp) or 0
            local targetExp = tonumber(SkillHelper:getExp(sid, lv))
            if not targetExp then error(sid .. " 无法计算目标经验") end
            if targetExp > curExp then
                local updated = {}
                if cur then for k, v in pairs(cur) do updated[k] = v end end
                updated.id, updated.exp = sid, targetExp
                role:setSkill(sid, updated)
            end
            if not role:getSkill(sid) or (tonumber(role:getSkill(sid).exp) or 0) < targetExp then
                error(sid .. " 未能升级")
            end
        end
        local okSkills, skillErr = pcall(function()
            ensureSkillLv("dushushizi", target)
            ensureSkillLv("duanzaozhishu", target)
        end)
        if not okSkills then
            PopText("书匣升级失败：" .. tostring(skillErr))
            return
        end
        local n = 0
        -- ★ 2026-10-28：批量写书匣期间暂停 60 秒自动上传，结束后统一上传完整档。
        GM_SYNC_BUSY = true
        local okFill, errFill = pcall(function()
            -- 第一遍：先把所有书加进书匣（不在这里加经验，避免半途中断只加了几本）
            local litIds = {}
            for iid, r in pairs(Items) do
                if type(r) == "table" and (r.type == "书籍" or r.type == "毒术书籍"
                        or r.type == "锻造图谱") then
                    local lit = BookLiterary:getLiteraryByItemId(iid)
                    if lit then
                        role:addLiteraryBox(iid, 1)
                        litIds[#litIds + 1] = lit.id
                        n = n + 1
                    end
                end
            end
            -- 第二遍：逐本加经验到目标等级（以"增加经验"方式，不直接写终值）
            local targetExp = BookLiterary:getExp(target)
            for _, lid in ipairs(litIds) do
                local cur = tonumber(role:getLiteraryExp(lid)) or 0
                if targetExp > cur then
                    role:addLiteraryExp(lid, targetExp - cur)
                    if (tonumber(role:getLiteraryExp(lid)) or 0) < targetExp then
                        error(lid .. " 未能升级")
                    end
                end
            end
        end)
        GM_SYNC_BUSY = false
        if not okFill then
            PopText("书匣批量写入中断：" .. tostring(errFill))
        end
        pcall(function()
            require("app.models.Poison.PoisonFormula"):init()
        end)
        pcall(function()
            local F = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
            if F and F.refresh then F:refresh() end
        end)
        if okFill then
            PopText("书匣 " .. n .. " 本，全部 " .. target .. " 级（经验方式）")
        end
        self:syncRoleToServer(false)
    end

    self:addButton("所有书籍入书匣并满级1000", function()
        fillLiterary(1000)
    end)

    self:addEditor("书匣满级目标（默认1000，可填3000/5000）", "等级", function(editBox, text)
        local target = tonumber(text)
        if target == nil or target < 1 then
            PopText("请输入正确等级")
            return
        end
        fillLiterary(target)
    end)

    -- ★ 2026-10-26（玩家建议「一键开启隐脉」）：
    --   服务端写角色档 hiddenMeridianData + `GM_隐脉全开` 标记；客户端
    --   HiddenMeridianSystem 的 isUnlocked/deleteHMBuffByNodal 已短路。
    self:addButton("一键开启隐脉（全图/全窍/全玄络）", function()
        local role = User:getRole()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                if data and data.hiddenMeridianData then
                    role:setAttr("hiddenMeridianData", data.hiddenMeridianData)
                    -- ★ 同步内存标记：isUnlocked 立即为真，面板当场初始化；
                    --   否则要等下次登录从存档 _flags 读回来才生效。
                    role:setFlag("GM_隐脉全开", 1)
                    role.__hiddenMeridianSystem = nil
                    role:getHiddenMeridianSystem()
                end
                PopText("隐脉已全开：窍关 " .. tostring(data and data.acupoints or "?")
                    .. "，玄络 " .. tostring(data and data.buffs or "?"))
            else
                PopText(errmsg or "隐脉全开失败")
            end
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_meridian_all", {}, nil,
            callback, IS_SHOW_WAITING)
    end)

    -- ★ 2026-10-26（玩家建议「一键获得 26 把神兵」）：
    --   28 个可锻造 bType 去掉古琴/笛子；服务端写角色档 shenBingItems + items。
    self:addButton("一键获得26把神兵（28类去古琴/笛子）", function()
        local role = User:getRole()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                if data and data.shenBingItems then
                    role:setShenBingItems(data.shenBingItems)
                    role._shenbingCache = {}
                end
                -- 服务端会把被 ShenBingRepair 删掉的背包条目一并补回。
                -- ★ 2026-10-28：按 id 合并，不能整体 setAttr —— 否则服务端
                --   旧档会覆盖掉客户端本地刚获得、尚未上传的物品。
                if data and data.items then
                    local cur = role:getAttr("items") or {}
                    local byId = {}
                    for _, v in ipairs(cur) do
                        if type(v) == "table" and v.id ~= nil then
                            byId[v.id] = v
                        end
                    end
                    for _, v in ipairs(data.items) do
                        if type(v) == "table" and v.id ~= nil and byId[v.id] == nil then
                            table.insert(cur, v)
                            byId[v.id] = v
                        end
                    end
                    role:setAttr("items", cur)
                end
                if data and data.limit then
                    role:setAttr("bagShenBingNumLimit", data.limit)
                    role:setAttr("shenBingNumLimit", data.limit)
                end
                PopText("神兵：" .. tostring(data and data.count or "?")
                    .. " 把（本次 +" .. tostring(data and #(data.granted or {}) or 0)
                    .. "，刷新 " .. tostring(data and data.updated or 0)
                    .. "，补背包 " .. tostring(data and data.repaired or 0) .. "）")
            else
                PopText(errmsg or "神兵发放失败")
            end
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_shenbing_all", {}, nil,
            callback, IS_SHOW_WAITING)
    end)

    -- ★ 2026-10-26（老板：提高神兵持有上限，最高 500）：
    --   服务端写 bagShenBingNumLimit / shenBingNumLimit；客户端回调同步内存 attr，
    --   神兵面板「携带神兵数量：26/500」立刻生效（重登也不会被 99 打回）。
    local function gmSetShenBingLimit(target)
        target = tonumber(target) or 500
        if target < 1 then target = 1 end
        if target > 500 then target = 500 end
        local role = User:getRole()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                local lim = tonumber(data and data.limit) or target
                role:setAttr("bagShenBingNumLimit", lim)
                role:setAttr("shenBingNumLimit", lim)
                PopText("神兵持有上限已设为 " .. lim .. " 把")
            else
                PopText(errmsg or "神兵上限设置失败")
            end
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_shenbing_limit", {limit = target}, nil,
            callback, IS_SHOW_WAITING)
    end

    self:addButton("神兵持有上限→500（背包+拥有）", function()
        gmSetShenBingLimit(500)
    end)

    self:addEditor("神兵持有上限（1–500，默认500）", "上限", function(editBox, text)
        local target = tonumber(text)
        if target == nil or target < 1 or target > 500 then
            PopText("请输入 1–500 的整数")
            return
        end
        gmSetShenBingLimit(target)
    end)

    -- ★ 2026-12-06（老板）：「添加 GM 神兵修改重量的功能」。
    --   重量在客户端是 BaseItem.weight，战斗按它算攻速/击飞；神兵实体在
    --   role.shenBingItems。服务端 gm_shenbing_weight 写档并打 gmWeight，
    --   收档时 role_data 会防止旧客户端实体把重量冲回去。
    local function gmSetAllShenBingWeight(target)
        target = tonumber(target)
        if target == nil or target ~= target then
            PopText("请输入正确重量")
            return
        end
        if target < 0 then target = 0 end
        if target > 100000 then target = 100000 end
        local role = User:getRole()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                if data and data.shenBingItems then
                    role:setShenBingItems(data.shenBingItems)
                    role._shenbingCache = {}
                end
                PopText("神兵重量已设为 " .. tostring(data and data.weight or target)
                    .. "（" .. tostring(data and data.changed or 0) .. " 把）")
            else
                PopText(errmsg or "神兵重量设置失败")
            end
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_shenbing_weight",
            {weight = target}, nil, callback, IS_SHOW_WAITING)
    end

    self:addEditor("神兵重量（全部神兵统一设置，0–100000）", "重量", function(editBox, text)
        local target = tonumber(text)
        if target == nil or target < 0 or target > 100000 then
            PopText("请输入 0–100000 的数字")
            return
        end
        gmSetAllShenBingWeight(target)
    end)

    self:addButton("背包/仓库扩容到500格", function()
        local role = User:getRole()
        role:setAttr("weight", 500)
        role:setAttr("baseCkLimit", 500)
        local ck = tonumber(role:getAttr("ckLimit")) or 0
        role:setAttr("ckLimit", math.max(ck, 500))
        role:setAttr("wUpCount", 1094 - 1000)
        role:setAttr("ckUpCount", 1094 - 1000)
        PopText("背包/仓库已扩到 500 格")
    end)

    self:addButton("获得所有武学云境（装饰箱）", function()
        local role = User:getRole()
        local app = require("script.map.mapItemAttr.appearance")
        local list = {}
        for iid, _ in pairs(app) do
            if iid ~= "waiguan0" then
                table.insert(list, iid)
            end
        end
        role:setAttr("decorativeLimit", (tonumber(role:getDecorativeLimit()) or 20) + #list)
        local n = 0
        for _, iid in ipairs(list) do
            if role:addDecorative(iid, 1) then
                n = n + 1
            end
        end
        PopText("武学云境 +" .. n .. "（装饰箱第 2 页）")
    end)

    self:addButton("获得所有头衔", function()
        local role = User:getRole()
        local mgr = require("app.models.role.titleSystem.RoleTitleResManager")
        local map = mgr:getBasicTitleGroupMap()
        local n = 0
        for _, group in pairs(map) do
            local ids = group.getTitleIdList and group:getTitleIdList() or {}
            for _, tid in ipairs(ids) do
                if tid then
                    role:addBasicTitle(tid)
                    n = n + 1
                end
            end
        end
        PopText("获得头衔 " .. n .. " 个")
    end)

    self:addEditor(
        "设置打坐/读书加速倍率（0=默认100）",
        "例：1000",
        function(editBox, text)
            local n = tonumber(text)
            if n == nil or n ~= n or n == math.huge or n == -math.huge or n < 0 then
                PopText("请输入非负有限数字")
                return
            end
            -- ★ 2026-11-23：倍率过高会把打坐/读书值推到 inf，进而闪退/坏档；
            --   与 Role.FZ_PRACTICE_MAX_MULT 保持一致。
            n = math.min(math.floor(n), 10000)
            User:getRole():setInheritFlag("打坐读书加速倍率", n)
            PopText("打坐/读书加速倍率已设为 " .. n .. "（0=默认100）")
        end
    )

    self:addButton("心神上限一键突破", function()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                PopText("心神上限已突破：" .. tostring(data.level or "?") ..
                    " 级（上限 " .. tostring(data.max or "?") .. "）")
            else
                PopText(errmsg or "突破失败")
            end
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_xinshen_max", {}, nil,
            callback, IS_SHOW_WAITING)
    end)
end

-- ★ 2026-10-26：一键解锁 44 本锻造图谱（服务端写 literaryBox + 技能）
function TestFuncLayer:gmForgeAll()
    local role = User:getRole()
    local BookLiterary = require("app.models.book.BookLiterary")
    local function rowMeta(v)
        if type(v) ~= "table" then return nil end
        local meta = type(v.itemId) == "string" and BookLiterary:getLiteraryByItemId(v.itemId) or nil
        if not meta and type(v.literaryId) == "string" then
            meta = BookLiterary:getLiteraryById(v.literaryId)
        end
        return meta
    end

    GM_SYNC_BUSY = true
    local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
        local okAll, errAll = pcall(function()
            if status == 200 and errcode == 0 then
                -- 服务端带上角色身份；不一致说明拿到的是别的角色档，丢弃。
                local myUid = tonumber(role:getAttr("userid"))
                if data and data.userid and myUid
                        and myUid ~= tonumber(data.userid) then
                    PopText("服务端返回的角色不一致，已取消合并")
                    return
                end
                local old = role:getAttr("literaryBox")
                if old ~= nil and type(old) ~= "table" then
                    error("书匣数据格式异常，未修改本地书匣")
                end
                local merged, byLit, usedIds = old or {}, {}, {}
                for _, row in ipairs(merged) do
                    if type(row) == "table" then
                        if row.id ~= nil then usedIds[row.id] = true end
                        local meta = rowMeta(row)
                        if meta then
                            row.literaryId = meta.id
                            byLit[meta.id] = byLit[meta.id] or {}
                            table.insert(byLit[meta.id], row)
                        end
                    end
                end
                local added = 0
                local rows = (data and (data.atlasBox or data.literaryBox)) or {}
                for _, source in ipairs(rows) do
                    if type(source) == "table" and type(source.itemId) == "string"
                            and string.find(source.itemId, "duanzaotupu", 1, true) == 1 then
                        local meta = rowMeta(source)
                        if meta then
                            local existing = byLit[meta.id]
                            if existing then
                                for _, row in ipairs(existing) do
                                    row.exp = math.max(tonumber(row.exp) or 0, tonumber(source.exp) or 0)
                                end
                            else
                                local row = {}
                                for k, v in pairs(source) do row[k] = v end
                                row.literaryId = meta.id
                                repeat row.id = role:getItemOnlyId() until not usedIds[row.id]
                                usedIds[row.id] = true
                                table.insert(merged, row)
                                byLit[meta.id] = {row}
                                added = added + 1
                            end
                        end
                    end
                end
                role:setAttr("literaryBox", merged)
                if data and data.skills then
                    for sid, exp in pairs(data.skills) do
                        local cur = role:getSkill(sid)
                        local curExp = cur and tonumber(cur.exp) or 0
                        local targetExp = tonumber(SkillHelper:getExp(sid, 1000))
                        if not targetExp then error(sid .. " 无法计算目标经验") end
                        local updated = {}
                        if cur then for k, v in pairs(cur) do updated[k] = v end end
                        updated.id, updated.exp = sid, math.max(curExp, targetExp)
                        role:setSkill(sid, updated)
                        local saved = role:getSkill(sid)
                        if not saved or (tonumber(saved.exp) or 0) < updated.exp then
                            error(sid .. " 未能升级")
                        end
                    end
                end
                -- 重建锻造知识缓存（pfSkill/unpfSkill）
                local ForgeSkill = require("app.models.ShenBing.ForgeSkill.ForgeSkill")
                if ForgeSkill.clear then ForgeSkill:clear() end
                if ForgeSkill.initUserFoegeKnowledge then
                    ForgeSkill:initUserFoegeKnowledge()
                end
                PopText("锻造图谱 " .. tostring(data and data.atlases or "?")
                    .. " 本已满级，知识全解锁（补入 " .. added
                    .. " 本，原有 " .. #merged .. " 本）")
            else
                PopText(errmsg or "锻造图谱解锁失败")
            end
        end)
        GM_SYNC_BUSY = false
        if not okAll then
            PopText("锻造图谱回调异常：" .. tostring(errAll))
        end
        -- 合并结果立即上传，避免下次自动同步用旧档覆盖。
        self:syncRoleToServer(false)
    end)
    HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_forge_all", {}, nil,
        callback, IS_SHOW_WAITING)
end

-- ★ 2026-10-26：神兵描述/特效编辑——先列本体，再进表单
function TestFuncLayer:gmShenBingEditList()
    self.ListView:removeAllItems()
    self:addButton("返回", function()
        self:gmOneKeyFunc()
    end)
    local role = User:getRole()
    local list = role.shenBingItems
    if MapIsEmpty(list) then
        list = role:getAttr("shenBingItems")
    end
    local n = 0
    if MapIsEmpty(list) == false then
        for _, w in ipairs(list) do
            if type(w) == "table" and w.id then
                n = n + 1
                local wid = w.id
                local label = tostring(w.name or wid) .. "  [" .. tostring(wid) .. "]"
                self:addButton(label, function()
                    self:gmShenBingEditForm(wid)
                end)
            end
        end
    end
    if n == 0 then
        PopText("没有神兵，先点「一键获得26把神兵」")
    end
end

function TestFuncLayer:gmShenBingEditForm(wid)
    self.ListView:removeAllItems()
    self:addButton("返回列表", function()
        self:gmShenBingEditList()
    end)

    local role = User:getRole()
    local list = role.shenBingItems or role:getAttr("shenBingItems") or {}
    local weapon = nil
    for _, w in ipairs(list) do
        if type(w) == "table" and w.id == wid then
            weapon = w
            break
        end
    end
    if weapon == nil then
        PopText("找不到神兵 " .. tostring(wid))
        return
    end

    local draft = {
        desc = weapon.gmDesc or "",
        effct1 = weapon.gmEffct1 or weapon.effct1 or "",
        effct2 = weapon.gmEffct2 or weapon.effct2 or "",
        effct3 = weapon.gmEffct3 or weapon.effct3 or "",
        effctNum = tostring(weapon.effctNum or 0),
        weight = "",
    }

    local function bind(name, hint, key)
        local eb = self:addEditor(name, hint, function(editBox, text)
            draft[key] = text or ""
            PopText("已记录，点下方「保存修改」生效")
        end)
        if eb then
            eb:setText(tostring(draft[key] or ""))
        end
    end

    bind("描述（留空=恢复自动生成）", "描述", "desc")
    bind("特效1（specialXXX 或任意文字）", "特效1", "effct1")
    bind("特效2（specialXXX 或任意文字）", "特效2", "effct2")
    bind("特效3（specialXXX 或任意文字）", "特效3", "effct3")
    bind("特性值 0–300（留空=不改）", "特性值", "effctNum")
    bind("重量 0–100000（留空=不改）", tostring(weapon.weight or 0), "weight")

    self:addButton("保存修改", function()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status == 200 and errcode == 0 then
                if data and data.shenBingItems then
                    role:setShenBingItems(data.shenBingItems)
                    role._shenbingCache = {}
                end
                PopText("神兵 " .. tostring(wid) .. " 的描述/特效/重量已更新")
            else
                PopText(errmsg or "修改失败")
            end
        end)
        local body = {
            id = wid,
            desc = draft.desc,
            effct1 = draft.effct1,
            effct2 = draft.effct2,
            effct3 = draft.effct3,
            effctNum = draft.effctNum,
        }
        if draft.weight ~= nil and tostring(draft.weight) ~= "" then
            body.weight = draft.weight
        end
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "gm_shenbing_edit", body, nil, callback, IS_SHOW_WAITING)
    end)
end

-- ★ 2026-10-26：完整存档导出 / 导入（跨安装包继承进度）
function TestFuncLayer:gmSaveExport()
    local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
        if status == 200 and errcode == 0 then
            local paths = (data and data.paths) or {}
            local p = (data and data.path) or paths[1] or "?"
            local lines = {tostring(p)}
            for i = 2, #paths do
                lines[#lines + 1] = tostring(paths[i])
            end
            PopText("存档已导出：\n" .. table.concat(lines, "\n") .. "\n" ..
                tostring(data and data.files or "?") .. " 个文件\n可在备份列表中分享或删除。")
            RichPrint("main", "HIC存档导出：" .. tostring(p))
        else
            PopText(errmsg or "存档导出失败")
        end
        return status == 200
    end)
    self:syncRoleToServer(false, function(ok, err)
        if not ok then
            PopText("保存当前角色失败，未导出：" .. tostring(err or "服务端未确认保存"))
            return
        end
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "save_export", {}, nil,
            callback, IS_SHOW_WAITING)
    end)
end

local function gmSaveNative(method, args, signature)
    local loaded, luaj = pcall(require, "cocos.cocos2d.luaj")
    if not loaded or not luaj then return "ERR:当前设备不支持文件分享" end
    local called, ok, result = pcall(luaj.callStaticMethod,
        "com/xhtt/app/fzjh/FzSaveShare", method, args, signature)
    if not called or not ok then return "ERR:无法调用系统文件界面" end
    return tostring(result or "ERR:系统未返回结果")
end

local function gmSaveStamp(v)
    local stamp = tostring(v.createdAt or "")
    if stamp == "" then
        stamp = os.date("%Y-%m-%d %H:%M:%S", tonumber(v.mtime) or 0) .. "（文件时间）"
    else
        stamp = stamp:gsub("T", " "):gsub("Z$", " UTC")
    end
    return stamp
end

local function gmSaveDescription(v)
    local roles = {}
    for _, r in ipairs(v.roles or {}) do
        roles[#roles + 1] = "档位" .. tostring(r.slotIndex or "?") .. " 角色" ..
            tostring(r.displayUserid or r.roleId or "?") .. (r.active and "（当前）" or "")
    end
    local kind = v.auto and "导入前自动备份" or "手动导出/共享导入"
    local who = #roles > 0 and table.concat(roles, "、") or
        ("旧版角色 " .. tostring(v.userid or v.canonicalKey or "未知"))
    return kind .. "\n" .. gmSaveStamp(v) .. "\n" .. who
end

local function gmSaveShortLabel(v)
    local kind = v.auto and "自动" or "备份"
    local stamp = gmSaveStamp(v):sub(6, 16)
    local roles = v.roles or {}
    local who = #roles > 0 and (" " .. tostring(#roles) .. "角色") or " 旧版"
    return kind .. " " .. stamp .. who .. " #" .. tostring(v.sha256 or ""):sub(1, 4)
end

function TestFuncLayer:gmSaveImportList(pickedName)
    self.ListView:removeAllItems()
    self:addButton("返回", function() self:gmOneKeyFunc() end)
    self:addButton("选择共享存档文件", function() self:gmSavePick() end)
    local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
        if status == 200 and errcode == 0 then
            local list = (data and data.list) or {}
            local picked = nil
            for _, v in ipairs(list) do
                local row = v
                self:addButton(gmSaveShortLabel(row), function() self:gmSaveBackupMenu(row) end)
                if pickedName and row.name == pickedName then picked = row end
            end
            if pickedName then
                if picked then self:gmSaveBackupMenu(picked)
                else PopText("选择的文件未出现在备份列表，请刷新后重试") end
            elseif #list == 0 then
                PopText("没有找到备份，可先导出或选择共享存档文件")
            end
        else
            PopText(errmsg or "读取备份列表失败")
        end
    end)
    HttpManagerEx:retryPostWithHeader(DOMAIN .. "save_import_list", {}, nil, callback, IS_SHOW_WAITING)
end

function TestFuncLayer:gmSavePick()
    if self.__savePickHandle then PopText("请先完成当前文件选择") return end
    local result = gmSaveNative("pickSave", {}, "()Ljava/lang/String;")
    if result ~= "OK" then PopText(result:gsub("^ERR:", "选择文件失败：")) return end
    local scheduler = cc.Director:getInstance():getScheduler()
    self.__savePickHandle = scheduler:scheduleScriptFunc(function()
        local value = gmSaveNative("pollPickedSave", {}, "()Ljava/lang/String;")
        if value == "PENDING" then return end
        scheduler:unscheduleScriptEntry(self.__savePickHandle)
        self.__savePickHandle = nil
        if value == "CANCELLED" then
            PopText("已取消选择存档")
        elseif value:sub(1, 3) == "OK:" and #value > 3 then
            self:gmSaveImportList(value:sub(4))
        else
            PopText("选择存档失败：" .. value:gsub("^ERR:", ""))
        end
    end, 0.5, false)
end

function TestFuncLayer:gmSaveBackupMenu(row)
    local name, digest = tostring(row.name), tostring(row.sha256 or "")
    self.ListView:removeAllItems()
    self:addButton("返回备份列表", function() self:gmSaveImportList() end)
    self:addButton("查看备份详情", function()
        local dialog = require("app.views.layer.DialogLayer.DialogALayer"):getInstance()
        dialog:show(gmSaveDescription(row) .. "\n文件：" .. name .. "\n大小：" ..
            tostring(row.size) .. " 字节\n内容标识：" .. digest:sub(1, 12))
        dialog:setBack(false)
        dialog:setButton2("关闭", function() end)
        dialog:setButton1("关闭", function() end)
    end)
    self:addButton("分享这份备份", function()
        local dialog = require("app.views.layer.DialogLayer.DialogALayer"):getInstance()
        dialog:show("分享的存档可能包含全部角色、账号钱包和权益及角色进度，请只分享给信任的人。\n" .. name)
        dialog:setBack(false)
        dialog:setButton2("取消", function() end)
        dialog:setButton1("选择分享方式", function()
            local result = gmSaveNative("shareSave", {tostring(row.path or "")}, "(Ljava/lang/String;)Ljava/lang/String;")
            if result ~= "OK" then PopText("分享失败：" .. result:gsub("^ERR:", "")) end
        end)
    end)
    self:addButton("导入这份备份", function() self:gmSaveImportConfirm(row) end)
    self:addButton("删除这份备份", function()
        local dialog = require("app.views.layer.DialogLayer.DialogALayer"):getInstance()
        dialog:show("确定删除这份备份？\n" .. name .. "\n将删除 " .. tostring(row.copies or 1) .. " 份同名同内容副本，删除后无法恢复。")
        dialog:setBack(false)
        dialog:setButton2("取消", function() end)
        dialog:setButton1("确定删除", function()
            local cb = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
                if status == 200 and errcode == 0 then
                    PopText("已删除 " .. tostring(data and data.count or 0) .. " 份副本")
                    self:gmSaveImportList()
                else PopText(errmsg or "删除备份失败，请刷新列表") end
            end)
            HttpManagerEx:retryPostWithHeader(DOMAIN .. "save_delete", {name = name, sha256 = digest}, nil, cb, IS_SHOW_WAITING)
        end)
    end)
end

function TestFuncLayer:gmSaveImportConfirm(row)
    local dialog = require("app.views.layer.DialogLayer.DialogALayer"):getInstance()
    dialog:show("确定导入并覆盖当前存档？\n" .. gmSaveDescription(row) .. "\n" .. tostring(row.name) ..
        "\n备份可能包含全部角色、账号钱包和权益及角色进度。导入前会自动备份当前数据。")
    dialog:setBack(false)
    dialog:setButton2("取消", function() end)
    dialog:setButton1("确定导入", function()
        local callback = HttpManagerEx:createGetResponseFunction(function(status, errcode, errmsg, data)
            if status ~= 200 or errcode ~= 0 then PopText(errmsg or "存档导入失败") return end
            GM_SYNC_BUSY = true
            if not Account or not Account.downloadUserData or not DataBase or not DataBase.setRoleDataAtomic then
                PopText("服务端已导入，本地未修改；请重启游戏恢复存档")
                return
            end
            Account:downloadUserData(function(eventName, roleData)
                if eventName ~= "有存档" then
                    PopText("服务端已导入，但下载失败；原本地存档已保留，请重启游戏重试")
                    return
                end
                local ok, err = DataBase:setRoleDataAtomic(roleData)
                if not ok then
                    PopText("服务端已导入，但本地保存失败；原本地存档已保留，请重启游戏重试：" .. tostring(err))
                    return
                end
                PopText("存档导入完成，正在重启游戏…")
                if Game and Game.restart then
                    Game:restart(function() GM_SYNC_BUSY = false end)
                else
                    PopText("存档已保存，请重启游戏")
                end
            end)
        end)
        HttpManagerEx:retryPostWithHeader(DOMAIN .. "save_import",
            {name = tostring(row.name), sha256 = tostring(row.sha256 or "")}, nil, callback, IS_SHOW_WAITING)
    end)
end

Helper:classDefNodeGetInstance(TestFuncLayer)

return TestFuncLayer
