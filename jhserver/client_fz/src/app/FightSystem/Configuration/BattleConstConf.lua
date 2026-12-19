local battleConfRes = require("script.newbattle.demo.battleConst")["战斗通用参数"]
local BattleConstConf = {}

-- ★ 2026-11-17 · 战斗体力上限 ×5 功能开关（只放大玩家，不动 NPC）
--   开关状态存在角色 `_flags["GM_体力上限五倍"]`（官方 flag 机制，随存档持久）。
--   这里**不再全局修改任何战斗表值**：NPC 仍 150/100/65；
--   玩家的上限、自动阈值、回复分别由 PlayerAttr / FightBattleState / UI 读取本倍数。
local TILI_FLAG = "GM_体力上限五倍"
local TILI_MULT = 5

--- 当前是否开启战斗体力 ×5
function BattleConstConf:isTiliX5()
    local ok, role = pcall(function()
        return User:getRole()
    end)
    if not ok or role == nil then
        return false
    end
    local ok2, v = pcall(function()
        return role:getFlag(TILI_FLAG)
    end)
    if not ok2 or v == nil then
        return false
    end
    return v == true or tostring(v) == "1"
end

--- 缩放倍数：关=1，开=5。只给玩家属性/玩家 UI 用。
function BattleConstConf:getTiliMultiplier()
    return self:isTiliX5() and TILI_MULT or 1
end

--- 按开关放大一个玩家体力值（NPC 不要调用）
function BattleConstConf:scaleTiliValue(value)
    local n = tonumber(value)
    if n == nil then
        return value
    end
    return n * self:getTiliMultiplier()
end

function BattleConstConf:get(key)
    local info = battleConfRes[key]

    if info == nil then
        assert(false, "没有 id 为 ：" .. key .. " 的战斗配置参数！")
    end

    return info.content
end

return BattleConstConf