--[[
    author:Seven
    time:2022-09-22 16:40:30
    desc: 主动技能配置
]]
--@region 主动招式组合初始资源
local activeRes = require("script.newbattle.demo.activeZhaoComb")["主动招式组合"]
local active_comb_group = {}
local function initActiveCombGroup()
    for a_zhaoId, res in pairs(activeRes) do
        if active_comb_group[res.activeId] == nil then
            active_comb_group[res.activeId] = {}
        end
        if active_comb_group[res.activeId][res.activeLevel] ~= nil then
            assert(false, "主动招式组合 - 招式编号： " .. res.id .. "等级填写重复。请检查。")
        end
        active_comb_group[res.activeId][res.activeLevel] = res
    end
end
initActiveCombGroup()
--@endregion

local ActiveZhaoInfo_Res = require("script.newbattle.demo.activeZhaoInfo")["主动招式"]

-- ★ 2026-10-25：**表必须先建，方法才能挂上去**。
--   下面 getLegacyZhaoInfoRes / isNotDeployedZhaoId 等方法都写在
--   `function ActiveSkillConf:xxx` 形式 ⇒ 若 `local ActiveSkillConf = {}`
--   出现在它们**之后**，载入这个文件时就会
--   `attempt to index a nil value (local 'ActiveSkillConf')`
--   ⇒ 整个游戏载入异常（客户端会弹「游戏载入出现了异常」/「反馈已提交」循环）。
--   2026-10-25 真机事故就是这么来的。
local ActiveSkillConf = {}
local getLegacyActiveResMap

-- ★ 2026-10-25：必须**先**建表再挂方法 —— 下面的 getLegacyActiveRes 等方法
--   是在这张表上挂的（ActiveSkillConf:getXxx），表若还没建就是 index a nil value。
-- ★ 2026-10-25（废案武学）：旧战斗表里没有「动画/音效」这套字段，
--   而 BasicZhaoInfo:__init 会 assert(animResId==0 ⇒ animHurtTimes 必须为 0)，
--   直接把旧表行丢过去会崩。这里合成一份**安全值**（详情界面不显示这些字段，
--   它们只用于战斗特效 —— 而未投放的招式本来就不进战斗）。
function ActiveSkillConf:getLegacyZhaoInfoRes(zhao_id)
    local z = getLegacyActiveResMap()[zhao_id]
    if z == nil then
        return nil
    end
    return {
        id = z.id,
        name = z.name,
        desc = z.desc,
        hurtWeight = 0,
        animResId = 0,
        animHurtTimes = 0,
        animHurtWeight = "",
        soundStart = 0,
        soundId = 0,
        soundType = 0,
    }
end

-- ★ 2026-10-25（废案武学）：判断某个主动技是否属于「新战斗未投放」。
--   判据：① 新战斗的招式组合表里没有它；② 旧战斗表（script.skill.activeZhao）里有它
--   —— 也就是「废案武学」的招式（如迷之剑法的神之右手/神之左手）：
--   旧版有完整数据，但新战斗没移植 ⇒ 界面能看，**战斗里不能用**。
function ActiveSkillConf:isNotDeployedZhaoId(zhao_id)
    if zhao_id == nil or zhao_id == "" then
        return false
    end
    if active_comb_group[zhao_id] ~= nil then
        return false
    end
    return getLegacyActiveResMap()[zhao_id] ~= nil
end

-- ★ 2026-10-25：旧战斗招式表（懒加载 + 缓存）。
--   背景：官方自己留了坑 —— 「由于旧版主动技能未完全移植，可能出现旧版主动技能投放
--   但新版未投放的情况」（见 findActiveSkillRes 的注释）。
--   我们这边因为 GM 能把 774 门武学全塞进存档（含 122 门「新战斗未实装」的废案），
--   玩家点到这些武学的主动技时，新战斗表里查不到 → 原实现直接 assert(false) 崩掉，
--   表现就是「主动技在界面上点击后无法正常打开」。
--   旧战斗表（script.skill.activeZhao 的 ActiveZhao）里这些招式的数据仍然完整
--   （名字/描述/消耗/条件离散字段），这里拿来回退合成一份「仅供查看」的数据。
local legacy_active_res = nil
getLegacyActiveResMap = function()
    if legacy_active_res == nil then
        local ok, res = pcall(function()
            return requireWithEncrypt("script.skill.activeZhao")["ActiveZhao"]
        end)
        legacy_active_res = (ok and type(res) == "table") and res or {}
    end
    return legacy_active_res
end

-- 把旧战斗表的离散条件字段拼成**纯文本**（不走新战斗的条件类，避免类型对不上）：
--   旧表 use_type_N=属性 / use_id_N=currStr / use_logic_N=大于等于 / use_value_N=9999
local function legacyConditionText(z, prefix)
    local parts = {}
    for i = 1, 6 do
        local t = z["use_type_" .. tostring(i)]
        if t ~= nil then
            local id = z["use_id_" .. tostring(i)]
            local logic = z["use_logic_" .. tostring(i)]
            local value = z["use_value_" .. tostring(i)]
            table.insert(parts, tostring(id) .. " " .. tostring(logic) .. " " .. tostring(value))
        end
    end
    if #parts == 0 then
        return ""
    end
    return "\n【使用条件】" .. table.concat(parts, "；")
end

-- ★ 未在新战斗投放的招式 → 用旧战斗表合成一份「可查看」的数据。
--   ★ 条件字段一律给 nil：新战斗的 useConditions/learnConditions 是
--     "类型#参数#..." 的字符串，走条件类需要精确的类型码映射；
--     映射错了会让界面显示错误条件（旧表属性名 currStr 在新战斗里已改名）。
--     这里改为把条件**拼成纯文本**放进 desc —— 信息不丢、也不会算错。
function ActiveSkillConf:getLegacyActiveRes(active_id)
    if active_id == nil then
        return nil
    end
    local z = getLegacyActiveResMap()[active_id]
    if z == nil then
        return nil
    end
    local dsc = tostring(z.desc or "")
    local cond = legacyConditionText(z)
    if cond ~= "" then
        dsc = dsc .. cond
    end
    dsc = dsc .. "\n【该主动技未在新版战斗投放，仅供查看，不可实战】"

    return {
        id             = z.id,
        activeId       = z.id,
        activeLevel    = 1,
        activeName     = z.name,
        desc           = dsc,
        actionText     = "",
        activeType     = z.type or "",
        learnMethod    = 0,          -- 走"条件学习"分支，避免官方 getLearnConditionTexts 的 nil bug
        methods        = z.methods or "",
        cd             = z.cd or 0,
        tiliCost       = z.cost or 0,
        neiliCost      = 0,
        switchTargets  = 0,
        isJumpAttack   = 0,
        hurtPosClass   = "default",
        completionUseAuto = 0,
        -- ★ 战斗相关字段：旧战斗表没有这套结构（只有 effects 这类老结构），
        --   战斗里会崩，故置空并在战斗侧靠 __notDeployed 拦住。
        attackList     = "",
        readyZhao      = nil,
        addBuff        = "",
        buffLauncherAdd = "",
        enteredLauncherAdd = "",
        carryBuff      = "",
        -- ★ 标记：这份数据只够"看"，不够"打"
        __notDeployed  = true,
        -- learnConditions / useConditions / useHideConditions 保持 nil
    }
end

-- ★ 连旧战斗表也查不到时的最小占位 —— **绝不返回 nil**。
--   返回 nil 的话，调用方（BasicActiveSkill 等）访问 res.xxx 会直接崩，
--   那就又回到"点开打不开"的老问题。
function ActiveSkillConf:getEmptyActiveRes(active_id)
    return {
        id             = tostring(active_id),
        activeId       = tostring(active_id),
        activeLevel    = 1,
        activeName     = tostring(active_id),
        desc           = "【该主动技没有任何配置数据】",
        actionText     = "",
        activeType     = "",
        learnMethod    = 0,
        methods        = "",
        cd             = 0,
        tiliCost       = 0,
        neiliCost      = 0,
        switchTargets  = 0,
        isJumpAttack   = 0,
        hurtPosClass   = "default",
        completionUseAuto = 0,
        attackList     = "",
        addBuff        = "",
        buffLauncherAdd = "",
        enteredLauncherAdd = "",
        carryBuff      = "",
        __notDeployed  = true,
    }
end

function ActiveSkillConf:getActiveCombGroupRes()
    return active_comb_group
end

function ActiveSkillConf:getActiveCombGroupList(active_id)
    local active_group = active_comb_group[active_id]
    if active_group == nil then
        -- ★ 2026-10-25：原来这里 assert(false) 直接崩。
        --   旧版主动技能未完全移植到新战斗，玩家学会「废案武学」后点它的主动技
        --   就会走到这里 ⇒ 界面打不开。改为返回空表，由调用方按「未投放」处理。
        return {}
    end
    return active_group
end

function ActiveSkillConf:getActiveSkillResByAIdAndLevel(active_id, level)
    local group = self:getActiveCombGroupList(active_id)

    local active_res = group[level]
    if active_res == nil then
        -- ★ 2026-10-25：不再 assert 崩溃，改走**旧战斗表回退**：
        --   旧表里这些招式的数据还在（名字/描述/消耗/条件），
        --   回退合成一份「仅供查看」的数据 ⇒ 界面能正常打开查看。
        local legacy = self:getLegacyActiveRes(active_id)
        if legacy ~= nil then
            return legacy
        end
        return self:getEmptyActiveRes(active_id)
    end

    return active_res
end

--@desc: 查找主动技能是否存在（由于旧版主动技能未完全移植，可能出现旧版主动技能投放但新版未投放的情况，因此该方法拿来判断该技能是否已投放）
--@author:Seven
--@time:2022-09-22 17:09:53
--@active_id: 主动技能id
--@return: true | false
function ActiveSkillConf:findActiveSkillRes(active_id)
    return active_comb_group[active_id] ~= nil
end

function ActiveSkillConf:getActiveZhaoInfo(zhao_info_id)
    local res = ActiveZhaoInfo_Res[zhao_info_id]

    if res == nil then
        -- ★ 2026-10-25：原来这里 assert(false) 直接崩。
        --   废案武学的招式在新战斗的 activeZhaoInfo 里没有 ⇒ 回退到旧战斗表合成安全值。
        local legacy = self:getLegacyZhaoInfoRes(zhao_info_id)
        if legacy ~= nil then
            return legacy
        end
        return nil
    end

    return res
end

function ActiveSkillConf:getActiveSkillResByCombId(active_comb_id)
    return assert(activeRes[tostring(active_comb_id)], "ActiveSkillConf:getActiveSkillResByCombId 无法找到 id " .. tostring(active_comb_id))
end

return ActiveSkillConf
