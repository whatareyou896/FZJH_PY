-- 完美上一任模板（GM 专用）
--
-- 背景
-- ----
-- 官方客户端里「上一任角色」**不是一个角色对象**，而是 `inheritHistory` 数组里的
-- 一条**记录**（见 `app/models/inherit/Inherit.lua:240-287` 的 `insertInheritHistory`）。
-- 一条记录只被四处消费：
--   ① `RoleDefaultModule.lua:119-136`  资料面板那句
--      「公元XX年XX月XX日 <parentName>将衣钵传与<inheritName>，遂隐退于<retireMap>。」
--   ② `inherit_skin.py:_other_skill_pool`  「向上一任请教」的可学武学池 = `parentSkills`
--   ③ `inherit_skin.py:_get_chuanchen_user_info`  「论道」继承的正气 = `zhengqi`（另见 `zhengqiState`）
--   ④ `Inherit.lua:createSeniorRole`  退隐地图上那个可交谈/请教/决斗的 NPC = `retireMap`+`parentName`+`parentDsc`
--
-- 记录里**没有**属性字段（str/int/con/dex 无处可放），所以「上一任的基础属性 1000」
-- 只能落在两处：`parentDsc` 的武功评价文本，以及本模块额外挂的 `parentAttr` 扩展键
-- （服务端 `_history` 是把整条记录原样递给消费方的，多余键不报错，只有将来自己用得到）。
--
-- 因此本模块做三件事：
--   1. `parentSkills` 塞**全部非门派武学**，经验取模板的「满值」
--   2. `parentDsc` 按 性别/年龄/门派 现场生成（词表与 `Role_Attr:getInheritDsc` 同源）
--   3. `inheritTime` / `parentName` / `retireMap` 由参数直给
local InheritPerfect = {}

local Role_Attr = require("app.models.role.Role_Attr")
local BookSkills = require("app.models.book.BookSkills")
local Skill = require("app.models.skill.Skill")


-- ---------------------------------------------------------------------------
-- 门派表
-- ---------------------------------------------------------------------------
--: 与**服务端** `fz_api/misc_extra.py:_families()` 逐项对齐的 30 门派（30 项，实测同源）。
--  客户端自己那份在 `res/script/script.family` 里，键名一致；这里内置一份是为了
--  让「完美上一任」在**没有联网/表没加载**时也能生成描述文本。
InheritPerfect.FAMILIES = {
    ["youxia"]        = "散人",
    ["seclusion"]     = "归隐",
    ["shaolin"]       = "少林派",
    ["wudang"]        = "武当派",
    ["emei"]          = "峨眉派",
    ["huashan"]       = "华山",
    ["gaibang"]       = "丐帮",
    ["quanzhen"]      = "全真教",
    ["gumu"]          = "问情宫",
    ["kunlun"]        = "昆仑派",
    ["kongtong"]      = "崆峒派",
    ["tangmen"]       = "唐门",
    ["mingjiao"]      = "明教",
    ["murong"]        = "燕氏皇族",
    ["xingxiu"]       = "天狼教",
    ["wudu"]          = "万灵谷",
    ["tianshan"]      = "虚渺宫",
    ["tiezhang"]      = "伏龙山",
    ["dali"]          = "天龙寺",
    ["mizong"]        = "雪山寺",
    ["haijing"]       = "海鲸帮",
    ["jinqianbang"]   = "财神帮",
    ["taohuadao"]     = "蓬莱岛",
    ["luoyue"]        = "落月山庄",
    ["yongyelou"]     = "永夜楼",
    ["youming"]       = "幽冥教",
    ["baituoshan"]    = "鸩羽山",
    ["riyueshenjiao"] = "拜日教",
    ["tianjingmen"]   = "天竞门",
    ["guanfu"]        = "官府",
}

--: 门派 id -> 显示名；传中文名/未知 id 时**原样回传**（GM 想写「天山派」也随他）
function InheritPerfect:familyName(idOrName)
    local s = tostring(idOrName or "")
    if s == "" then
        return "散人"
    end
    return self.FAMILIES[s] or s
end

--: 把玩家在输入框里敲的东西解析成 `(id, 显示名)`。
--  三种都认：门派 id（`youxia`）/ 中文名（`散人`）/ 其它任意文本（当作自定义门派，原样显示）。
--  中文名反查走一遍 `FAMILIES`（30 项，O(n) 无所谓）。
function InheritPerfect:resolveFamily(text)
    local s = tostring(text or "")
    s = string.gsub(s, "^%s*(.-)%s*$", "%1")          -- 去首尾空白（Lua 没有 trim）
    if s == "" then
        return self.DEFAULTS.familyId, self:familyName(self.DEFAULTS.familyId)
    end
    if self.FAMILIES[s] then
        return s, self.FAMILIES[s]
    end
    for id, name in pairs(self.FAMILIES) do
        if name == s then
            return id, name
        end
    end
    return s, s
end


-- ---------------------------------------------------------------------------
-- 默认参数
-- ---------------------------------------------------------------------------
InheritPerfect.DEFAULTS = {
    name      = nil,      -- nil = 「<当前角色名><inheritCount+1>」（与官方 GM 按钮同款）
    sex       = "女",
    familyId  = "youxia",
    age       = 70,
    time      = nil,      -- nil = GetTime()
    retireMap = 5,        -- 5 = 华山村（与 `Inherit:doInherit` 的 addr 表同源）
}

--: 退隐地点表（`Inherit.lua:557-580` 的 addr 表，id 与之一致）
InheritPerfect.RETIRE_MAPS = {
    {name = "牛家村", id = 3},  {name = "华山村", id = 5},  {name = "逍遥林", id = 6},
    {name = "青城山", id = 8},  {name = "金陵城", id = 9},  {name = "扬州城", id = 10},
    {name = "南阳",   id = 11}, {name = "汝州",   id = 12}, {name = "嵩山",   id = 13},
    {name = "苏州城", id = 15}, {name = "华山",   id = 18}, {name = "太行谷", id = 19},
    {name = "襄阳城", id = 20}, {name = "武当山", id = 21}, {name = "落英谷", id = 22},
    {name = "峨眉山", id = 24}, {name = "长安城", id = 25}, {name = "武功镇", id = 26},
    {name = "终南山", id = 27}, {name = "大理城", id = 30}, {name = "长恨谷", id = 32},
}


-- ---------------------------------------------------------------------------
-- 描述词表：与 `Role_Attr` 同源，但**不依赖 self 状态**
-- ---------------------------------------------------------------------------
--: 与 `Role_Attr.lua:11-26` 的 `ageDsc` 逐项一致
local AGE_DSC = {
    {age = 0,  dsc = "十多岁"},   {age = 20, dsc = "二十来岁"},
    {age = 25, dsc = "二十多岁"}, {age = 30, dsc = "三十来岁"},
    {age = 35, dsc = "三十多岁"}, {age = 40, dsc = "四十来岁"},
    {age = 45, dsc = "四十多岁"}, {age = 50, dsc = "五十来岁"},
    {age = 55, dsc = "五十多岁"}, {age = 60, dsc = "六十来岁"},
    {age = 65, dsc = "六十多岁"}, {age = 70, dsc = "七十来岁"},
    {age = 75, dsc = "七十多岁"},
}

function InheritPerfect:ageDsc(age)
    local a = tonumber(age) or 0
    for i = #AGE_DSC, 1, -1 do
        if a >= AGE_DSC[i].age then
            return AGE_DSC[i].dsc
        end
    end
    return "看不出年龄"
end

--: 与 `Role_Attr.lua:261-283` 的 `getJialiDsc` 同款分支（这里直接给百分比）
function InheritPerfect:jialiDsc(percent)
    local p = tonumber(percent) or 0
    if p <= 0 then
        return "HIG极轻"
    elseif p <= 20 then
        return "HIG很轻"
    elseif p <= 40 then
        return "HIG不轻"
    elseif p <= 60 then
        return "HIG不重"
    elseif p <= 80 then
        return "HIG很重"
    elseif p <= 100 then
        return "HIG极重"
    end
    return "HIG很微妙"
end

--: 与 `Role_Attr.lua:29-43` 的 `qiDsc` 同源（取最高档 = 「气血充盈」）
function InheritPerfect:qiDsc(percent)
    local p = tonumber(percent) or 100
    if p >= 100 then return "HIG气血充盈，并没有受伤" end
    if p >= 95  then return "HIG似乎受了点轻伤，不过光从外表看不大出来" end
    if p >= 90  then return "HIY看起来可能受了点轻伤" end
    return "HIY受了几处伤，不过似乎并不碍事"
end


-- ---------------------------------------------------------------------------
-- ★★ 满值策略 ★★
-- ---------------------------------------------------------------------------
-- 四项已按客户端本树的**真实档位**定死，可逐条复核：
--
--   attr         = 1000   记录里**没有**对应字段（见文件头注释），只写进扩展键
--                         `parentAttr`，不参与任何公式。活存档四维是 19/21/19/21，
--                         写 1000 纯为「看起来满」，零平衡影响。
--   kongfu       = 1100   `res/script/skill/kongfuDesc.lua` 最高档 = 1100「盖世无双」，
--                         `getKongfuDesc` 降序扫描，给再多也只落这一档。
--   jialiPercent = 100    `Role_Attr:getJialiDsc`（`Role_Attr.lua:262-283`）档位是
--                         (0,20,40,60,80,100]。★ 只能**正好** 100 ——
--                         写 101 会掉进 `else` 变成「很微妙」，多一分反而掉档。
--   looks        = 80     `res/script/role/looksDesc.lua` 最高阈值就是 80，
--                         `getJiangHuFaceDsc` 降序扫描 ⇒ 写 1000 与写 80 是同一句话。
--
-- ★ 剩下 `skillLv` 一项要你拍板，因为它**不是「填多少就是多少」**。
--
--   `Skill:getExp(lv)`（`Skill.lua:909-921`）：lv<8 → lv；否则 ceil(0.015*lv^3 + 1)。
--   换算出的 exp 逐门写进 `parentSkills`，而**请教层会对它折半，且是两处独立折半**：
--
--     门槛  `InheritConsultLayer:initLocalSkillList`   skill_info.exp / 2
--           —— 现有经验不到前辈的一半，这门武学才出现在可请教列表里
--     入账  `InheritConsultLayer:setButton`           ceil(exp / 2)
--           —— 学完入账的也只有一半
--
--   ⇒ 前辈的 `exp` 实际是「继承者能拿到的经验」的 **两倍**。两个候选的精确值
--     （`getLv` 同样在 `Skill.lua:923-939`，注意反解里是 `(exp-1)/0.015`，与 `getExp` 的 `+1` 对称）：
--        lv = 1000 → getExp = 15,000,001 → 折半入账  7,500,001 → getLv =  793 级
--        lv = 1260 → getExp = 30,005,641 → 折半入账 15,002,821 → getLv = 1000 级 ← 真满级
--
--   1000 是 `app/Definition.lua:191` 的 `SKILL_LEVEL_LIMIT`，官方自认的上限
--   （全树只此一处定义、零使用点 —— 它是文档性常量，真实封顶在服务端）。
--
--   ★ 1260 是**刚好够用的最小值**，不是随手取的大数：
--       要 getLv(ceil(getExp(lv)/2)) >= 1000，等价于 getExp(lv) > 30,000,000，
--       即 lv^3 > 1,999,999,933，而 1,999,999,933 的立方根 = 1259.92 ⇒ lv 最小 1260。
--     而且**不存在**能两全的值 —— 想让列表里显示 <=1000 级需要 exp < getExp(1001) = 15,045,047，
--     想让请教后到 1000 级需要 exp >= 30,000,001，两个区间不相交。折半把这条路封死了。
--
-- ✔ 已定：skillLv = 1260（你拍的板）。取「结果优先」这一支 —— 你要的是继承人真摸到满级。
--   唯一的代价是**观感**：请教列表里 `InheritConsultLayer` 用 `skill:getLv(v.exp)` 显示
--   前辈这一档，会显示「1260级」（`InheritConsultLayer.lua:406-411`）。
--   功能上无副作用：`parentLv` 没有任何地方校验，它只是文本与经验池的输入。
local function _perfect_stats()
    local stats = {
        attr         = 1000,   -- 只进扩展键 parentAttr，不进任何公式
        skillLv      = 1260,   -- getExp(1260)=30,005,641 → 折半入账 15,002,821 → getLv=1000
        kongfu       = 1100,   -- kongfuDesc 顶格「盖世无双」
        jialiPercent = 100,    -- ★ 必须正好 100，>100 会掉出档位变成「很微妙」
        looks        = 80,     -- looksDesc 顶格；写 1000 是同一句话
    }
    return stats
end


-- ---------------------------------------------------------------------------
-- 组装
-- ---------------------------------------------------------------------------
--: 描述文本 —— 逐字符复刻 `Role_Attr:getInheritDsc`（`Role_Attr.lua:408-434`）。
--  色标 token 与 `$N` 换行都由客户端的富文本渲染器处理，原样保留即可。
--  实测比对样本（现役存档 `inheritHistory[0].parentDsc`）：
--    "WHT她曾经看起来约十多岁，她WHT生得CYN鲜艳妍媚，肌肤莹透，引人遐思WHT。$N..."
function InheritPerfect:buildParentDsc(opts, stats)
    local sex = (opts.sex == "男") and "他" or "她"
    local cl = "WHT"
    local face = Role_Attr:getJiangHuFaceDsc(opts.sex, stats.looks or 1000) or "看不出长相"

    local d = cl .. sex .. "曾经看起来约" .. self:ageDsc(opts.age)
    d = d .. "，" .. sex .. cl .. "生得" .. face .. cl .. "。$N"
    d = d .. cl .. sex .. "的武功看来" .. Role_Attr:getKongfuDesc(stats.kongfu) .. cl
        .. "，出手似乎" .. self:jialiDsc(stats.jialiPercent) .. cl .. "。$N"
    -- ★ 门派是**模板自己加的一句**：官方 `getInheritDsc` 里没有门派。
    --   放在「武功看来…」之后，面板读起来是「她出身于XX。」，不破坏原有三句结构。
    local famName = self:familyName(opts.familyId)
    d = d .. cl .. sex .. "出身于" .. famName .. cl .. "。$N"
    d = d .. cl .. sex .. "看起来" .. self:qiDsc(100) .. "。$N"
    return d
end

--: 全部**非门派**武学（`belong ~= 1`），经验取模板的满值。
--  与 `Inherit.lua:201-215` 同一套过滤（那边是「保留角色**所学**的江湖技能」，
--  这边是「把**所有**江湖技能都塞进去」——这正是"完美模板"与官方按钮的差别）。
function InheritPerfect:buildParentSkills(stats)
    local pool = {}
    local ok, data = pcall(function()
        return BookSkills:getbookSkill()
    end)
    if not ok or type(data) ~= "table" then
        return pool
    end

    local exp = Skill:getExp(stats.skillLv) or stats.skillLv
    local seen = {}
    for _, rec in pairs(data) do
        local sid = rec and rec.skillId
        if sid and rec.belong ~= 1 and not seen[sid] and Skill:getSkill(sid) then
            seen[sid] = true
            table.insert(pool, {id = sid, exp = exp})
        end
    end
    table.sort(pool, function(a, b) return a.id < b.id end)
    return pool
end

--: 组装一条 `inheritHistory` 记录（形状 = `Inherit.lua:226-235` + 本模块的扩展键）
function InheritPerfect:buildEntry(role, opts)
    opts = opts or {}
    local o = {
        name      = opts.name or self.DEFAULTS.name,
        sex       = opts.sex or self.DEFAULTS.sex,
        familyId  = opts.familyId or self.DEFAULTS.familyId,
        age       = opts.age or self.DEFAULTS.age,
        time      = opts.time or self.DEFAULTS.time or GetTime(),
        retireMap = opts.retireMap or self.DEFAULTS.retireMap,
    }
    if o.sex ~= "男" and o.sex ~= "女" then
        o.sex = "女"
    end

    local stats = _perfect_stats()
    local cnt = tonumber(role:getAttr("inheritCount")) or 0
    local inheritName = role:getAttr("name")

    -- parentName：官方 GM 按钮是「名字 + (次数+1)」（`Inherit.lua:275`），
    -- 传了 `name` 就完全听玩家的。
    local parentName = o.name
    if parentName == nil or parentName == "" then
        parentName = tostring(inheritName) .. tostring(cnt + 1)
    end

    local entry = {
        parentName   = parentName,
        inheritName  = inheritName,
        inheritTime  = o.time,
        retireMap    = o.retireMap,
        parentDsc    = self:buildParentDsc(o, stats),
        parentSkills = self:buildParentSkills(stats),
        zhengqiState = 1,

        -- ↓↓↓ 扩展键：客户端不读，服务端 `_history` 原样透传，留给以后（面板/工具/回访）
        perfect      = true,
        parentSex    = o.sex,
        parentFamily = self:familyName(o.familyId),
        parentFamilyId = o.familyId,
        parentAge    = tonumber(o.age) or 0,
        parentLv     = stats.skillLv,
        parentAttr   = {str = stats.attr, int = stats.attr, con = stats.attr, dex = stats.attr},
        parentKongfu = stats.kongfu,
    }
    return entry, stats
end

--: 给 `PopText` 用的一句话摘要（口径全部从 `entry` 上读，不看 `stats`，
--  这样「参数可控版」把 `parentSkills` 换掉之后，摘要依然如实）
function InheritPerfect:summary(entry)
    return string.format("上一任《%s》：%s · %s · %s，可请教武学 %d 门",
        tostring(entry.parentName), tostring(entry.parentSex),
        tostring(entry.parentFamily), self:ageDsc(entry.parentAge),
        #(entry.parentSkills or {}))
end

return InheritPerfect