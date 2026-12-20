-- probes/fight/headless_fight.lua —— MOD-06 无头战斗驱动（demo）
-- HeadlessUpdater：复刻 LocalUpdater 逻辑帧语义（LOGIC_FPS=10），由宿主逐帧 step；
-- EventSink：替代 FightMainView 的事件回收站（addViewEvent 收集，供 UI-04 消费）；
-- newRun：仿 FightRunner.newRun，但不建任何 View/cc 节点；
-- runUntilFinish：帧上限内推进到 FINISH，收尾走 fight:fightEnd()（destory 链）。
local newClass = require("third.class.NewClass")

-- ============================================================
-- AnimResManager 无头桩（必须在任何 FightSystem 模块 require 之前 install）
-- 原版 initAnimResInfo 依赖 spine38（无头为 nil）直接 return，动画表全空；
-- 这里用 animRes 数据表直查（spine 只提供时长/事件/位移表现数据）：
--   时长=0.5s、Hurt 事件合成单条（ stringValue=HIT_POS.CHEST ）、位移=100。
-- 这些只影响表现参数（位移/入场等待），伤害与命中走数据表，确定性不受影响。
-- ============================================================
local function installAnimResStub()
    local key = "app.FightSystem.ResourceManager.AnimResManager"
    if package.loaded[key] ~= nil or package.preload[key] ~= nil then
        return
    end
    local animResMap = require("script.newbattle.demo.animRes")["动画资源"]
    local FightCommons = require("app.FightSystem.FightCommons")
    local attack_anim, other_anim, other_weapon_anim = {}, {}, {}
    for _, res in pairs(animResMap) do
        if res.animType == 1 then
            attack_anim[tostring(res.animResId) .. "|" .. res.weaponModule] = res
        elseif res.animType == 0 then
            other_anim[tostring(res.animResId)] = res
        elseif res.animType == 2 then
            other_weapon_anim[tostring(res.animResId) .. "|" .. res.weaponModule] = res
        end
    end
    local DEFAULT_TIME, DEFAULT_OFFSET = 0.5, 100
    local stub = {}

    local function hurtEvent()
        return {
            name = "Hurt",
            stringValue = FightCommons.HIT_POS.CHEST,
            time = 0.25,
            floatValue = 0,
            intValue = 0
        }
    end

    function stub:getAttackAnimName(animResId, weaponModule)
        local r = attack_anim[tostring(animResId) .. "|" .. weaponModule]
        assert(r, "AnimResStub: attack anim 未找到 " .. tostring(animResId) .. "|" .. tostring(weaponModule))
        return r.anim
    end

    function stub:getOtherAnimName(animResId)
        local r = other_anim[tostring(animResId)]
        assert(r, "AnimResStub: other anim 未找到 " .. tostring(animResId))
        return r.anim
    end

    function stub:getOtherAnimNameByWeapon(animResId, weaponModule)
        local r = other_weapon_anim[tostring(animResId) .. "|" .. weaponModule]
        assert(r, "AnimResStub: other weapon anim 未找到 " .. tostring(animResId))
        return r.anim
    end

    function stub:getAnimTime(animName)
        return DEFAULT_TIME
    end

    function stub:getAnimEvents(animName)
        return {hurtEvent()}
    end

    function stub:getAnimHurtEvents(animName)
        return {hurtEvent()}
    end

    function stub:getAttackAnimOffset(animName)
        return DEFAULT_OFFSET
    end

    function stub:getAnimResInfo()
        return {
            attack_anim = attack_anim,
            other_anim = other_anim,
            other_weapon_anim = other_weapon_anim,
            anim_event_info = {},
            anim_time = {},
            atk_offset = {}
        }
    end

    package.preload[key] = function()
        return stub
    end
end

installAnimResStub()

local FightCommons = require("app.FightSystem.FightCommons")
local FightUtil = require("app.FightSystem.FightUtil.FightUtil")

-- ============================================================
-- EventSink：实现 FightMainView 被战斗核心用到的最小接口
-- ============================================================
local EventSink = {}

function EventSink:create()
    return EventSink.new()
end

function EventSink:ctor()
    self.events = {}          -- 收集到的 ViewEvent 对象（战斗事件流）
    self.eventCount = 0
    self.finishTexts = nil    -- showfinishFightView 的结果文本
end

function EventSink:addViewEvent(event)
    self.eventCount = self.eventCount + 1
    -- mud 演出需要全量事件流（原版 2000 上限会让后半场战报缺失）
    if #self.events < 20000 then
        table.insert(self.events, event)
    end
end

function EventSink:showFightStart(fight, isOnline, callback)
    -- 无 UI：直接放行进入 ENTER 状态
    if callback then
        callback()
    end
end

function EventSink:showfinishFightView(texts)
    self.finishTexts = texts
end

function EventSink:showReadyPanel() end
function EventSink:hideReadyPanel() end
function EventSink:updateView(ft) end

-- ============================================================
-- HeadlessUpdater：实现 IFightUpdater / LocalUpdater 被 Fight 用到的接口
-- ============================================================
local HeadlessUpdater = {}

function HeadlessUpdater:create()
    return HeadlessUpdater.new()
end

function HeadlessUpdater:ctor()
    self.__logic_frame_index = 0
    self.__logic_frames = {}
    self.__isFinish = false
    self.__isDestoryed = false
end

function HeadlessUpdater:isOnline()
    return false
end

function HeadlessUpdater:finish()
    self.__isFinish = true
end

function HeadlessUpdater:fightEnd() end

function HeadlessUpdater:destory()
    self.__isDestoryed = true
end

function HeadlessUpdater:setFight(fight)
    self.__fight = fight
end

function HeadlessUpdater:setView(view)
    self.__view = view
end

-- 对应 LocalUpdater:startFight 的第 0 帧（不挂调度器，由宿主驱动）
function HeadlessUpdater:startFight()
    self.__logic_frames[tostring(0)] = {frameIndex = 0, data = {}}
    self.__logic_frame_index = 1
    self.__logic_frames[tostring(1)] = {frameIndex = 1, data = {}}
    self.__fight:setLogicIndex(1)
end

function HeadlessUpdater:getLogicIndex()
    return self.__logic_frame_index
end

function HeadlessUpdater:isFinish()
    return self.__isFinish
end

function HeadlessUpdater:isDestoryed()
    return self.__isDestoryed
end

function HeadlessUpdater:sendPlayerPrepOperation(data)
    local f = self.__logic_frames[tostring(self.__logic_frame_index)]
    if f then
        table.insert(f.data, data)
    end
end

-- 一个逻辑帧（语义 = LocalUpdater:update 的逻辑帧分支）
function HeadlessUpdater:step()
    local frameData = self.__logic_frames[tostring(self.__logic_frame_index - 1)]
    if self.__logic_frame_index <= 1 then
        frameData = {}
    end
    self.__fight:putCurrentFrameData(frameData and frameData.data or {})

    self.__fight:update(1 / FightCommons.LOGIC_FPS)

    self.__logic_frame_index = self.__logic_frame_index + 1
    self.__fight:setLogicIndex(self.__logic_frame_index)
    self.__logic_frames[tostring(self.__logic_frame_index)] = {
        frameIndex = self.__logic_frame_index,
        data = {}
    }
    return self.__logic_frame_index
end

-- ============================================================
-- HeadlessFightRunner
-- ============================================================
local M = {}

-- 仿 FightRunner:newRun（去掉 FightMainView / cc.Director / Game:schedule）
-- role：原版 Role 对象（lupa 侧）；seed：随机种子（可复现）
function M:newRun(role, seed, enemyName)
    ENEMY_NAME = enemyName or "对手"
    local FightFinishCallback = require("app.FightSystem.Fight.FightFinishCallback")
    local finishCb = FightFinishCallback:create()

    local fight = require("app.FightSystem.Fight.BattleSystem"):create(
        require("app.FightSystem.Fight.SystemConfig.BasicBattleSystemConfig"), finishCb)

    local Builder = require("app.FightSystem.FightCharacterBuilder.LocalPlayerFightCharacterBuilder")

    local c1 = Builder:create(role):buildCharacter()
    c1:setTeamId("team_1")
    c1:setPosIndex(1)
    fight:addCharacter(c1)

    local c2 = Builder:create(role):buildCharacter()
    c2:setAttr("name", ENEMY_NAME or "对手")
    c2:setAttr("id", "mud_enemy")
    c2:setTeamId("team_2")
    c2:setPosIndex(4)
    fight:addCharacter(c2)

    fight:setPlayerId(c1:getId())

    local updater = HeadlessUpdater:create()
    local sink = EventSink:create()
    fight:setFightOutput(sink)

    -- 固定种子（必须在 fight:start 之前：ENTER 阶段入场 Buff 走随机）
    FightUtil:setRandomSeed(seed or 1)

    fight:start(updater)

    return {
        fight = fight,
        updater = updater,
        sink = sink,
        finishCb = finishCb,
        player = c1,
        enemy = c2
    }
end

-- 推进到结束（帧上限保护）；onFrame(frameIndex) 每逻辑帧回调
function M:runUntilFinish(h, maxFrames, onFrame)
    maxFrames = maxFrames or 5000
    local frames = 0
    while (not h.updater:isFinish()) and frames < maxFrames do
        h.updater:step()
        frames = frames + 1
        if onFrame then
            onFrame(frames)
        end
    end
    -- 收尾：走完 destory 链（finishCallback:runDestoryFunc + updater:destory）
    if h.updater:isFinish() and (not h.updater:isDestoryed()) then
        pcall(function()
            h.fight:fightEnd()
        end)
    end
    return frames
end

-- 战场快照（逐角色 qi/qiMax/neili/tili）
function M:snapshot(h)
    local t = {}
    for _, c in ipairs(h.fight:getCharacters()) do
        table.insert(t, {
            id = c:getId(),
            name = c:getAttr("name"),
            qi = c:getAttr("qi"),
            qiMax = c:getAttr("qiMax"),
            neili = c:getAttr("neili"),
            neiliMax = c:getAttr("neiliMax"),
            tili = c:getAttr("tili")
        })
    end
    return t
end

-- 结算结果字符串
function M:resultText(h)
    local FINISH_STATE = FightCommons.FINISH_STATE
    local r = h.fight:getFightFinishResult()
    local nameOf = {
        [tostring(FINISH_STATE.WIN)] = "WIN",
        [tostring(FINISH_STATE.LOSE)] = "LOSE",
        [tostring(FINISH_STATE.RUNAWAY)] = "RUNAWAY",
        [tostring(FINISH_STATE.NO_WINNER)] = "NO_WINNER"
    }
    return nameOf[tostring(r)] or ("UNKNOWN:" .. tostring(r))
end

-- PvE 结算写回 Role（demo：把战斗后状态写回存档角色）
function M:writeBack(role, playerCharacter)
    role:setAttr("qi", playerCharacter:getAttr("qi"))
    role:setAttr("neili", playerCharacter:getAttr("neili"))
    role:setAttr("tili", playerCharacter:getAttr("tili"))
    return true
end

-- class 化（newClass 提供 .new：new(data) → inherit 代理 + ctor()）
EventSink = newClass("EventSink", {}, EventSink)
HeadlessUpdater = newClass("HeadlessUpdater", {}, HeadlessUpdater)

return M
