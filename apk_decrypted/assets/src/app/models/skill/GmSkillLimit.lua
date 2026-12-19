--[[
    ★ 2026-10-25 · GM「一键去除武学限制」开关模块

    背景：游戏里大量武学（尤其**特殊/废案武学**，如迷之剑法这类
    归属「重光教」等不存在门派、wxclassify 为空的条目）平时被三层限制卡住：

      ① 招式学习条件  ActiveZhao:learnCondition
         —— 武功等级 / 属性 / 门派 / 是否已准备（+「只能书页习得」硬限制）
      ② 主动技使用条件  BasicFightActiveSkill:isMeetUseCondition
         —— 属性门槛 / 门派匹配 / 装备技能 / 使用武学 / 武学等级 / 武器类型
      ③ 武学本身没学会（role.skills 里没有这一条）

    本模块只负责**开关的存取**，判定放行由各调用点自己做（最小侵入）：
      - 开关状态存在 role 的 `_flags` 里 —— 那是**已在存档中**的字段
        （存档是 role 的全量 dict），所以天然持久，重登仍生效
      - 不依赖服务端，端游/私服通用
      - 关闭开关即完全恢复官方行为

    用法：
        local GmSkillLimit = require("app.models.skill.GmSkillLimit")
        if GmSkillLimit:isNoLimit() then ... end
]]

local GmSkillLimit = {}

-- ★ 状态存两处，读时任一为真即生效：
--   ① role._flags 里的标记 —— **实测这条真正落盘**（2026-10-25 真机验证：
--      存档 saves/<key>.json 的 _flags 里能看到 "GM_无武学限制":"1"，
--      重启游戏后开关仍是开的）。官方 flag 机制，天然持久。
--   ② 顶层 attr `gmNoSkillLimit` —— 留作兜底（与 money 同机制想当然），
--      但**实测不落盘**（setAttr 对未知 key 不进存档，存档顶层查不到该字段）。
--      读取时两边都认，写入时两边都写，哪边生效算哪边。
local ATTR_NAME = "gmNoSkillLimit"
local FLAG_NAME = "GM_无武学限制"

-- 取玩家角色（任何上下文都可能没有，统统 pcall 保护）
local function _role()
    local ok, role = pcall(function()
        return User:getRole()
    end)
    if not ok or role == nil then
        return nil
    end
    return role
end

--- 是否处于「解除所有武学限制」模式
function GmSkillLimit:isNoLimit()
    local role = _role()
    if role == nil then
        return false
    end

    -- ① 顶层 attr
    local ok1, v1 = pcall(function()
        return role:getAttr(ATTR_NAME)
    end)
    if ok1 and v1 ~= nil and v1 ~= false and v1 ~= 0 and tostring(v1) ~= "0" then
        return true
    end

    -- ② role._flags
    local ok2, v2 = pcall(function()
        return role:getFlag(FLAG_NAME)
    end)
    if ok2 and v2 ~= nil and (v2 == true or tostring(v2) == "1") then
        return true
    end

    return false
end

--- 设置开关
function GmSkillLimit:setNoLimit(on)
    local role = _role()
    if role == nil then
        return false
    end
    local v = on and 1 or 0
    pcall(function()
        role:setAttr(ATTR_NAME, v)
    end)
    pcall(function()
        role:setFlag(FLAG_NAME, on and "1" or "0")
    end)
    return true
end

--- 切换开关，返回切换后的状态
function GmSkillLimit:toggle()
    local cur = self:isNoLimit()
    self:setNoLimit(not cur)
    return not cur
end

--- 状态文案（给 GM 面板显示）
function GmSkillLimit:statusText()
    if self:isNoLimit() then
        return "已开启：所有武学限制解除"
    end
    return "已关闭：恢复官方限制"
end


return GmSkillLimit
