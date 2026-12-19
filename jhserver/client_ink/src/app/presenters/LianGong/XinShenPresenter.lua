local XinShenPresenter = class("XinShenPresenter", cc.Layer)

function XinShenPresenter:create()
    local p = XinShenPresenter.new()
    p:__init()
    return p
end

function XinShenPresenter:__init()
    self.__ui = require("app.views.ui.LianGongUI.XinShenUI"):create()

    self.__ui:addTo(self)
end

-- ★ 2026-10-26：分段保护。未满级的角色（level < maxLevel）会走 `setXinShenMaxUi`
--   的 if 分支，原版在那里抛异常 ⇒ `createGetResponseFunction` 的 xpcall 失败
--   ⇒ 玩家看到「网络错误, 请重试」，且后面的 setButton1/2/3 全都没执行，
--   「提升上限」按钮点了没反应。现在每段独立 pcall，失败只记 flag，不再中断整条链。
function XinShenPresenter:__guard(tag, fn, ...)
    local ok, err = pcall(fn, ...)
    if ok then
        return true
    end
    -- ★ 2026-10-26：只 print，**不再写角色 flag**。
    --   上一版把错误信息（含 `\'` 转义）写进 `_flags`，客户端 json 库生成的
    --   存档因此不是合法 JSON，整份被服务端隔离 → 服务端精力/背包全部停在旧值。
    --   诊断目的已达到（根因是多返回值 + 口径），不再需要落盘。
    print("[XinShenPresenter] " .. tostring(tag) .. ": " .. tostring(err))
    return false
end

function XinShenPresenter:showLayer()
    self:__guard("getXinShenSystem", function()
        self.__xinShenSystem = User:getRole():getXinShenSystem()
    end)
    if self.__xinShenSystem == nil then
        PopText("心神系统数据异常，请重新登录")
        return
    end

    self:__guard("getPlayer", function()
        self.__player = self.__xinShenSystem:getPlayer()
    end)

    self:__guard("getBaseXinShenMax", function()
        self.__baseXinShenMax = self.__xinShenSystem:getBaseXinShenMax()
    end)
    self.__baseXinShenMax = tonumber(self.__baseXinShenMax) or 0

    self:__guard("getMaxLevel", function()
        self.__maxLevel = self.__xinShenSystem:getMaxLevel()
    end)
    self.__maxLevel = tonumber(self.__maxLevel) or 1

    -- ★ 2026-10-26：别的入口直接开面板时 `__recoverTime` 可能从未赋值，
    --   下面 `GetTime() - self.__recoverTime` 会拿 nil 做减法直接抛。
    self.__recoverTime = self.__recoverTime or 0

    self:__guard("nextRecoverTime", function()
        local interval = tonumber(self.__xinShenSystem:getXinShenRecoverInterval()) or 10
        if interval <= 0 then
            interval = 10
        end
        self.__nextRecoverTime = math.max(0, math.floor(
            interval - (GetTime() - self.__recoverTime) % interval))
    end)
    if self.__nextRecoverTime == nil then
        self.__nextRecoverTime = 0
    end

    self:__guard("setTitle", self.setTitle, self)
    self:__guard("setCurrXinShenText", self.setCurrXinShenText, self)
    self:__guard("setCurrXinShenMaxText", self.setCurrXinShenMaxText, self)
    self:__guard("setXinShenRecover", self.setXinShenRecover, self)

    -- 兜底：任何一段失败后，后续按钮/定时器仍拿到数字，不再 nil 比较。
    self.__xinshen = tonumber(self.__xinshen) or 0
    self.__xinshenMax = tonumber(self.__xinshenMax) or 0

    self:__guard("setXinShenMaxUi", self.setXinShenMaxUi, self)
    self:__guard("setButton1", self.setButton1, self)
    self:__guard("setButton2", self.setButton2, self)
    self:__guard("setButton3", self.setButton3, self)
    self:__guard("showUI", function() self.__ui:showUI() end)

    if self._handle then
        self:unschedule(self._handle)
        self._handle = nil
    end

    self:__guard("createHandle", self.createHandle, self)
end

function XinShenPresenter:createHandle()
    if self._handle then
        return
    end
    
    self._handle =
        self:schedule(
        function(ft)
            if self.__xinshen >= self.__xinshenMax then
                self:unschedule(self._handle)
                self._handle = nil
                return
            end

            self.__nextRecoverTime = math.max(0,math.floor(self.__xinShenSystem:getXinShenRecoverInterval() - (GetTime() - self.__recoverTime) % self.__xinShenSystem:getXinShenRecoverInterval()))

            if self.__nextRecoverTime <= 0 then
                local newXinShen = math.min(self.__xinshen + self.__xinShenSystem:getXinShenRecoverValue(),self.__xinshenMax)

                self:setXinShen(newXinShen)

                self:setCurrXinShenText()
            end

            self:setXinShenRecover()
        end,
        1
    )
end

function XinShenPresenter:setRecoverTime(time)
    self.__recoverTime = time
end

function XinShenPresenter:setXinShen(xinshen)
    self.__xinshen = xinshen
end

function XinShenPresenter:setXinShenMax(xinshenMax)
    self.__xinshenMax = xinshenMax
end

function XinShenPresenter:setXinShenMaxLevel(level)
    self.__level = level
end

function XinShenPresenter:setTitle()
    self.__ui:setTitle("心神")
end

function XinShenPresenter:setCurrXinShenText()
    self.__ui:setCurrXinShenText(self.__xinshen)
end

function XinShenPresenter:setCurrXinShenMaxText()
    self.__ui:setCurrXinShenMaxText(self.__xinshenMax)
end

function XinShenPresenter:setXinShenRecover()
    local text = ""

    if self.__xinshen >= self.__xinshenMax then
        text = "当前心神已达到心神上限"
    else
        local hour,min,sec = Helper:sec2timeDsc(self.__nextRecoverTime)

        local recoverValue = self.__xinShenSystem:getXinShenRecoverValue()

        text = min.."分钟"..sec.."秒后恢复"..recoverValue.."点心神"
    end

    self.__ui:setXinShenRecover(text)
end

function XinShenPresenter:setXinShenMaxUi()
    -- ★ 2026-10-26：`__level` 没被 setXinShenMaxLevel 赋值时是 nil，
    --   `nil < number` 直接抛 —— 未满级角色第一次开面板就走这条路。
    if type(self.__level) ~= "number" then
        self.__level = 1
    end
    if type(self.__maxLevel) ~= "number" then
        self.__maxLevel = 0
    end
    if self.__level < self.__maxLevel then
        local currXinShenData = self.__xinShenSystem:getXinShenMaxUpgradeDataByLevel(self.__level)
        local nextXinShenData = self.__xinShenSystem:getXinShenMaxUpgradeDataByLevel(self.__level + 1)
        if not currXinShenData or not nextXinShenData then
            -- ★ 表里取不到这一级（stage 字段不是整数、或超出表范围）→
            --   按「已达上限」展示，不再抛；按钮保持可用。
            self.__ui:setXinShenUpgrade("")
            self.__ui:setXinShenCondition("")
            self.__ui:setXinFaText("")
            self.__ui:setXinShenCost("")
            self.__ui:setXinShenIsMaxVisible(true)
            self.__ui:setSubTitle5Visible(false)
            self.__ui:setSubTitle6Visible(false)
            self.__ui:setSubTitle7Visible(false)
            return
        end

        local xinfaText = ""
        local maxXfLv = 0
        local skills = self.__player:getSkills()
        for skillId,v in pairs(skills) do
            local skill = Skill:getSkill(skillId)
            if skill ~= nil then
                if skill.type == SKILL_TYPE_SPECIAL then
                    if self.__player:getSkillLv(skillId) > maxXfLv then
                        maxXfLv = self.__player:getSkillLv(skillId)
                    end

                    if xinfaText == "" then
                        xinfaText = skill:getNoColorName()
                    else
                        xinfaText = xinfaText.."、"..skill:getNoColorName()
                    end
                end
            end
        end
        if xinfaText == "" then
            xinfaText = "无"
        end

        local levelStepText = ""
        if maxXfLv >= nextXinShenData.level then
            levelStepText = "(已达成)"
        else
            levelStepText = "("..maxXfLv.."/"..nextXinShenData.level..")"
        end

        self.__ui:setXinShenUpgrade(self.__baseXinShenMax + currXinShenData.maxMind.."→"..self.__baseXinShenMax + nextXinShenData.maxMind)
        self.__ui:setXinShenCondition("任意心法达到"..nextXinShenData.level.."级"..levelStepText)
        self.__ui:setXinFaText(xinfaText)
        -- ★ 2026-10-23（#12）：消耗不超过当前精力上限，否则永远升不动
        -- ★ 2026-10-26：与服务端 `_jing_max()` 同口径 —— 读存档里的**基础** jingMax，
        --   不含月卡/奇遇/行针加成（那些只影响面板显示的上限，不参与扣费）。
        --   括号强制只取 getJingMax() 的第一个返回值（它还会返回明细表）。
        local _jingMax = tonumber(self.__player:getAttr("jingMax"))
            or (self.__player:getJingMax())
        local _needJing = math.min(nextXinShenData.deplete, _jingMax)
        self.__ui:setXinShenCost(_needJing.."精力")
        self.__ui:setXinShenIsMaxVisible(false)
        self.__ui:setSubTitle5Visible(true)
        self.__ui:setSubTitle6Visible(true)
        self.__ui:setSubTitle7Visible(true)
    else
        self.__ui:setXinShenUpgrade("")
        self.__ui:setXinShenCondition("")
        self.__ui:setXinFaText("")
        self.__ui:setXinShenCost("")
        self.__ui:setXinShenIsMaxVisible(true)
        self.__ui:setSubTitle5Visible(false)
        self.__ui:setSubTitle6Visible(false)
        self.__ui:setSubTitle7Visible(false)
    end
end

function XinShenPresenter:setButton1()
    local isEnabled = true
    -- ★ 2026-10-26：`__level` / `__maxLevel` 可能是 nil，比较会抛
    if type(self.__level) == "number" and type(self.__maxLevel) == "number"
        and self.__level >= self.__maxLevel then
        isEnabled = false
    end

    self.__ui:setButton1(
        "提升上限",
        function()
            local skills = self.__player:getSkills()
            local maxXfLv = 0
            for skillId,v in pairs(skills) do
                local skill = Skill:getSkill(skillId)
                if skill ~= nil then
                    if skill.type == SKILL_TYPE_SPECIAL and self.__player:getSkillLv(skillId) > maxXfLv then
                        maxXfLv = self.__player:getSkillLv(skillId)
                    end
                end
            end

            local nextXinShenData = self.__xinShenSystem:getXinShenMaxUpgradeDataByLevel(self.__level + 1)
            if not nextXinShenData then
                PopText("心神上限数据异常，请重开面板")
                return
            end
            
            if maxXfLv < nextXinShenData.level then
                PopText("未满足提升心神上限的条件")
                return
            end

            local jing = self.__player:getAttr("jing")

            -- ★ 2026-10-26：同口径 —— 基础 jingMax（与服务端 _jing_max 一致）
            local _jingMax = tonumber(self.__player:getAttr("jingMax"))
                or (self.__player:getJingMax())
            local needJing = math.min(nextXinShenData.deplete, _jingMax)
            if jing < needJing then
                PopText("心神上限升级消耗的资源不足（需要" .. tostring(needJing)
                    .. "，当前" .. tostring(jing) .. "）")
                return
            end

            self.__xinShenSystem:upgradeXinShenLevel(function(ok, data)
                if ok then
                    PopText("提升成功")
                    
                    self.__level = self.__level + 1
                    
                    self.__player:addAttr("jing", -needJing)

                    if self.__xinshen >= self.__xinshenMax then
                        self:setRecoverTime(GetTime())
                        self:createHandle()
                    end

                    self:setXinShen(data.curr)
                    self:setXinShenMax(data.max)
                    self:__guard("setButton1", self.setButton1, self)
                    self:__guard("setXinShenMaxUi", self.setXinShenMaxUi, self)
                    self:setCurrXinShenMaxText()
				else
					local msg = data
					PopText(msg)
				end
			end)
        end,
        isEnabled
    )
end

function XinShenPresenter:setButton2()
    self.__ui:setButton2(
        "关闭",
        function()
            self:hideLayer()
        end
    )
end

function XinShenPresenter:setButton3()
    self.__ui:setButton3(
        "回复心神",
        function()
            self.__xinShenSystem:getItemMap(function(ok, data)
                if ok then
                    PopupLayerController:showLayer("XinShenRecoveryPresenter",function(layer)
                        layer:setXinShen(self.__xinshen)
                        layer:setXinShenMax(self.__xinshenMax)
                        layer:setRecoverTime(self.__recoverTime)
                        layer:setRecoverItemMap(data.itemMap)
                        layer:setCallBack(function(xinshenNum)
                            self:setXinShen(xinshenNum)
                            self:setCurrXinShenText()
                            self:setXinShenRecover()
                        end)
                        layer:showLayer()
                    end)    
                else
                    PopText(data)
                end
            end)
        end
    )
end

function XinShenPresenter:hideLayer()
    PopupLayerController:hideLayer(
        "XinShenPresenter",
        function(layer)
            if self._handle then
                self:unschedule(self._handle)
                self._handle = nil
            end
            self.__ui:hideUI()
        end
    )
end

Helper:classDefNodeGetInstance(XinShenPresenter)
return XinShenPresenter
