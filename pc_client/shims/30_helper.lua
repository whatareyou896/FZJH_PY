--[[
30_helper.lua —— 全局 Helper 工具表（owner: core，CORE-04 已并入原版 app.Helper 2176 行）

设计：
  1. 不抄写、不重写：直接 `Helper = require("app.Helper")` 加载原版 2176 行 / 84 个方法
     （含全局函数 requireWithEncrypt / createEncryptTable / cloneWithIgnore / isTable /
      getWeightArray / getRandomArray / switch / DoFuncWithInterval / defVars / isTrue / try）。
  2. 只补“无头 Lua 5.1 与原版 LuaJIT/Cocos 行为差异”的极小兼容点（见文件内标注）。
  3. 原版 Helper.lua 顶层 `require("third.tableProxy.TableProxy")`，会同时注册
     pairs / ipairs / table.insert / table.remove / table.getn / clone / createSafeTable
     的原版覆盖实现（与真机一致；40_storage 之后只再覆盖 createSafeTable/createEncryptTable
     为明文恒等，不再动 pairs/table.*）。

原版加载依赖（均已实测可在当前 shim 下直接 require）：
  third.tableProxy.TableProxy（→ third.encryptedTable / third.dataValidationTable / third.confuse）
  third.tree.Trie 、 app.models.Const.MaskWordsConfig（→ pcall 可选加载 res/script/others/officalMaskWordsN）

兼容补丁清单（仅 4 处，全部是原版依赖引擎/LuaJIT 行为之处）：
  P1 Helper:isNan —— 原版按 tostring 比对 "nan"/"1.#INF"/"-1.#IND"（LuaJIT/MSVC 口径）；
     lupa Lua5.1 下 tostring(0/0) == "-nan(ind)"、tostring(1/0) == "inf"，原判断会漏。
     改为数值语义（v ~= v 判 NaN、±math.huge 判无穷）+ 保留原字符串兜底。
  P2 Helper:mathCeil / mathRound —— 原版只有 Helper:mathFloor；补此前 shim 暴露过的两个方法。
  P3 全局别名 mathFloor / mathCeil / mathRound / getRange —— 此前 shim 暴露的全局函数，保持可用。
  P4 Helper:getValueFromScript —— 原版方法名为 GetValueFromScript（大写 G）；补旧 shim 的小写别名。

依赖：00_env.lua、20_third.lua（require 链）。其他 agent 只读。
]]

-- ===== 1. 原版 Helper（2176 行）=====
Helper = require("app.Helper")

-- ===== 2. 兼容补丁 =====

-- P1: isNan 数值语义（原版 tostring 口径在 lupa Lua5.1 下匹配不到 "-nan(ind)"/"inf"）
do
    local raw_isNan = Helper.isNan
    function Helper:isNan(v)
        if type(v) ~= "number" then return false end
        if v ~= v then return true end              -- NaN
        if v == math.huge or v == -math.huge then return true end  -- ±inf（原版 "1.#INF" 判 true）
        if raw_isNan then return raw_isNan(self, v) end
        return false
    end
end

-- P2: 原版没有的方法（旧 shim 接口保留）
if Helper.mathCeil == nil then
    function Helper:mathCeil(num)
        if num == nil or type(num) ~= "number" then return num end
        if self:isNan(num) then return 0 end
        return math.ceil(num - 0.000000000001)
    end
end
if Helper.mathRound == nil then
    function Helper:mathRound(num)
        if num == nil or type(num) ~= "number" then return num end
        if self:isNan(num) then return 0 end
        return math.floor(num + 0.5)
    end
end

-- P3: 全局别名（旧 shim 暴露给公式层）
function mathFloor(num) return Helper:mathFloor(num) end
function mathCeil(num) return Helper:mathCeil(num) end
function mathRound(num) return Helper:mathRound(num) end
getRange = function(value, min, max) return Helper:getRange(value, min, max) end

-- P4: 小写别名（原版只有 Helper:GetValueFromScript）
if Helper.getValueFromScript == nil then
    Helper.getValueFromScript = Helper.GetValueFromScript
end

return true
