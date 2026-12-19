# pc_client · Python 宿主 + 原版 Lua 逻辑（基座 CORE-00/01/02/04 已完成）

> 目标：验证"用 Python 跑原版游戏逻辑"的可行性。**不重写 Lua**，用 lupa 内嵌 **Lua 5.2** 直接执行解密后的原版模块（Lua 5.1 专有 API 由 `00_env.lua` 第 0 节垫片补齐，`PC_LUA_RUNTIME=51` 可回退对照，见 `pm/decisions/0002-lua52-runtime.md`）。

## 已完成

### 第一步：公式 / 技能曲线（`lua_host.py`）

- ✅ 用 **Lua 5.2**（lupa 2.9 内置 `lua52`；5.1 专有 API 有垫片）加载原版 `RoleFormula.lua`、`Skill.lua`
- ✅ 23 个角色公式可调用（qiMax / lv / exp / kongfu / hitRate / neiLiLimit / neiLiSpeed …）
- ✅ 技能经验↔等级曲线（`Skill:getExp` / `Skill:getLv`）
- ✅ 与 `角色属性系统.md` 报告公式逐项吻合

### 第二步：最小角色存档 → Role 对象 → 完整属性链（`role_host.py`）

- ✅ 通过**真实 `require` 链**加载原版 `app.models.role.Role`（含 `Role_Item` / `Role_Skill` / `Role_ActiveZhao` / `Role_Attr` / `Role_Flag` / `Role_Item` / `Role_Title` 等全部混入方法）
- ✅ 构造**最小角色存档**（纯数据 dict）→ `Role.new(data)` → 裁剪版 init（`role_bootstrap.lua`）→ 原版 `role:getFinalAttr(name)`
- ✅ 走通完整属性链：`getFinalAttr` → RoleModule 子模块责任链（GetDefault / GetAtk / GetDef / GetDodge / GetParry / GetFangHu / GetDamage / GetEffectAttr / GetTotalAttr） → `Role_Skill:getSkillLvAndFactor` / `Role_Weapon:getCurrTypeByWeapon` / `Role_Attr:getEffectStr` / `Role_Attr:getJiaLiAtk` → `Skill:getLv` 等
- ✅ **手算 9/9 校验通过**（atk / def / dodge / parry / effectStr / effectDex / Skill 等级 / setAttr 重算）

## 文件

| 文件                   | 作用                                                                                                                                                                              |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lua_host.py`        | 第一步宿主：`GameLua`（公式 `calc()` / 技能 `skill_exp/lv` / `demo()`）；运行时由 `core.loader.create_runtime()` 装配                                                                       |
| `role_host.py`       | **第二步宿主**：`RoleHost` / `RoleHandle`（`create_role(save)` / `final_attr(name)` / `set_attr()` / `summary()` / `demo()`）；`DEFAULT_SAVE` 最小存档模板                                     |
| `core/loader.py`     | **shim 注册表 + 运行时装配**：`SHIM_ORDER`（7 个 shim 的唯一权威顺序）、`create_runtime()`（lupa `lua52`，`LUA_RUNTIME`/`PC_LUA_RUNTIME=51` 可回退）、`build_pkg_path()`；`python core/loader.py` 自检、`--list` 看列表                   |
| `shims/00_env.lua`   | 第 0 节 **Lua 5.1 专有 API 垫片**（`unpack/loadstring/math.mod/table.maxn/table.getn/setfenv/getfenv/module/debug.traceback` 参数转置）；目录全局 / `constants.lua` / 基础全局函数 / 时间 / `printTable` / 原版 `extends` 三件套 + `cocos2d/functions.lua`；**pairs 认 `__pairs`**（CORE-00H）、**require 兼容 `.lua` 后缀模块名**（CORE-00I） |
| `shims/10_cc.lua`    | **cocos 无头 shim**（CORE-02）：调度器 `_PC_CC` / `cc.Director` / 哑对象树 `cc.Node`+30 余子类 / `ccui.*` / 常量枚举 / 静默开关+监听收集 / 未知符号自动 stub / 默认 `cc.FileUtils`、`display` 全局 |
| `shims/20_third.lua` | `inherit/assertIsInstance/NewClass/class/abstract` / `requireWithEncrypt`（CORE-03 扩展）                                                                                          |
| `shims/30_helper.lua`| **CORE-04**：`Helper = require("app.Helper")`（原版 2176 行 / 84 方法原样并入）+ 4 处无头补丁（`isNan` 数值语义、补 `mathCeil/mathRound`、全局 `mathFloor/mathCeil/mathRound/getRange` 别名、`getValueFromScript` 别名） |
| `shims/40_storage.lua`| **双模式**（CORE-01）：无 `_PC.storage` → 内存桩；有 → 原版 `app.DataBase` + 原版 `md5`/`tableToString`，`cc.UserDefault`/`cc.FileUtils`/`JMForLua` 接 `core/storage.py`                                                                                                          |
| `core/storage.py`    | **真实存档层**（CORE-01）：`Storage(saves_dir)`（`saves/userdefault.json` + `saves/luaTablePath/<md5>`）、`jm_encrypt/jm_decrypt`（复用 `jhserver/fz_crypto.py` JHHU02 容器）、`export_zip/import_zip`（PC 备份包 / 官服账号 v2 包 / 裸包）、`open_runtime()`、`lua_to_py/py_to_lua/norm_json` |
| `core/cc_runtime.py` | **cocos 控制面**（CORE-02）：`CCRuntime(L)` → `tick(dt)/step(n)/run_for(sec)`、`schedule()/schedule_once()/cancel()/pending()`、`silent(flag)`、`on_add_child(fn)`、`listeners()/stats()/clear()` |
| `probes/storage/run.py` | CORE-01 自检：父进程造档落盘导出 → **子进程**读档重建比对（29 项） |
| `probes/cc/run.py`   | CORE-02 自检：调度器 17 项 + 对象树/静默 19 项 + 常量 5 项 + 抽样 models require（41 项；`--full` 跑全量 846） |
| `shims/50_net.lua`   | `HttpManager` 空桩（CORE-05 真实化）                                                                                                                                               |
| `shims/60_bus.lua`   | **CORE-04**：`MainCoroutinePool`/`BlockCoroutinPool`（`CoroutinePool:create()`）、`CoroutineStack`、`MessageCenter`、`socket` 兼容（`gettime/sleep`）、`Game` 钩子桩（`addBlockAsyncFunc/schedule/unschedule/setLogicLoop/setRenderLoop/…`）、`MainControllLayer` 钩子桩、`_PC_BUS.step(dt)` 帧推进；`_PC_BUS` 全局 |
| `core/loop.py`       | **主循环控制面**（CORE-04）：`MainLoop(L)` → `tick(dt)/step(n)/run_for/run_until/drain/add_block/add_coroutine/add_async/set_logic_loop/set_render_loop/count/pool_count/pending/stats/errors`、`cc` 属性 |
| `probes/bus/run.py`  | CORE-04 自检（67 项）：运行时 5.2 + yield 跨 xpcall、Block 栈/嵌套/错误隔离、协程池、scheduler、MessageCenter、原版 Helper 方法、垫片兼容、抽样 models require（`--full` 跑全量 846） |
| `shims/README.md`    | **shim 所有权表 + 加载顺序 + 缺口提交流程**（改 shim 前先读）                                                                                                                        |
| `bootstrap.lua`      | **兼容入口**：仍可按序 dofile 7 个 shim（新代码用 `core/loader.py`）                                                                                                                |
| `role_bootstrap.lua` | 裁剪版 `Role:init()`：执行属性计算相关前半段（真实模块 create/init），跳过 UI 重依赖的挂机/边框/突破系统                                                                                                            |
| `constants.lua`      | 从 `Definition.lua` 自动提取的 167 个全局常量                                                                                                                                              |

> 架构约定（CORE-00 起）：**运行时装配一律走 `core/loader.py`，不要各自 dofile `bootstrap.lua`**；shim 分层与所有权见 `shims/README.md`。

## 运行

```bash
cd E:/PythonProject/fzjh_re/pc_client
D:/software/python/python lua_host.py     # 第一步自检：公式 + 技能曲线
D:/software/python/python role_host.py    # 第二步自检：最小存档 → Role → 属性链 + 手算校验
D:/software/python/python core/loader.py  # shim 装配自检（7/7 shim、关键全局 14/14）；--list 看列表
D:/software/python/python core/loader.py --list
D:/software/python/python probes/storage/run.py   # CORE-01：真实存档往返 + zip 导入导出（父子进程）
D:/software/python/python probes/cc/run.py        # CORE-02：调度器/哑对象/静默开关/抽样 models require
D:/software/python/python probes/bus/run.py       # CORE-04：协程池/栈/调度器/MessageCenter/Helper/垫片（67 项；--full 跑全量 models）
D:/software/python/python core/storage.py         # 存储层冒烟（DataBase 为原版、JMForLua 往返）
D:/software/python/python core/cc_runtime.py      # cc 控制面冒烟
D:/software/python/python core/loop.py            # 主循环冒烟（addBlockAsyncFunc yield 3 次，drain 5 帧 PASS）
```

作为模块用：

```python
from role_host import RoleHost, make_save

h = RoleHost()
role = h.create_role()                          # 默认最小存档
print(role.final_attr('atk'))                   # 580.4919...
print(role.final_attrs(['atk', 'def', 'dodge', 'parry']))

# 自定义存档（浅覆盖默认）
role2 = h.create_role(save=make_save(name='小明', lv=10, exp=0, skills={}, skillPrepare={}))
print(role2.final_attr('atk'))

# 改字段立即重算（走原版 setAttr/checkAttr）
role.set_attr('secStr', 30)
print(role.effect_str(), role.final_attr('atk'))
```

最小存档字段（其余走 Role 类默认值）：`userid/name/sex/age/lv/exp/str/dex/con/int/sec*/neili*/qi*/jing*/money/skills/skillPrepare/equips/items/family`。  
`skills` 结构 `{skillId: {id, exp}}`；`skillPrepare` 结构 `{类型: skillId}`（如 `quanjiao1 -> haotianzhang`）。

## 第二步实测结果（默认存档）

存档：`测试侠客 lv=50 exp=15748 age=30`；技能 `jibenquanjiao(15000)` `jibenzhaojia(8000)` `jibenqinggong(6000)` `jibenneigong(9000)` `haotianzhang(12000)`；准备 `quanjiao1=haotianzhang`；无装备。

| 属性                 |            getFinalAttr 结果 | 校验       |
| ------------------ | -------------------------: | -------- |
| atk                |                580.4919479 | ✅ 公式复算一致 |
| def                |                207.8444331 | ✅        |
| dodge              |                 104.021728 | ✅        |
| parry              |                    151.875 | ✅        |
| effectStr          | 35（str 30 + 0.5×secStr 10） | ✅        |
| effectDex          |                       22.5 | ✅        |
| getLv() / getExp() |                 50 / 15748 | ✅        |

`setAttr('secStr', 30)` 后：effectStr 45、atk 648.7851182，均与手算一致（9/9）。

## 关键设计 / 踩坑

1. **模块必须走 `require`**：`dofile` 绕过 `package.loaded`，同一模块会被执行两次（`Skill.lua` 二次执行会因表被就地修改而崩）。
2. **`User:getRole()` 必须提前挂**：原版 `User:loadRole` 先设 `_role` 再 `init()`；`RoleBuff:update` 在 init 期间就会调 `getFinalAttr`，而 `getSkillLvWithRoleLvLimit` 会读 `User:getRole().onlyId`。`RoleHandle` 每次访问前也会切回本角色。
3. **`cc.exports = _G`**：原版 Loader 用 `cc.exports.Skill = require(...)` 等设置全局；`Role_Attr` 等处直接引用全局 `Skill`。
4. **`init()` 尾部会拉 UI**：`HangUpTaskSystem` → `RoleTaskControllor` → `DialogALayer` 等。`role_bootstrap.lua` 只执行 `Role:init()` 属性相关的前半段，跳过的 4 个系统与属性计算无关。
5. **先天属性不能直接 setAttr**：`Role_Attr:setAttr` 对当前玩家的 `str/dex/con/int` 直接 `return`（只能走分配流程）；测试要改 `secStr` 等后天属性。
6. **属性链游戏规则**：`getFinalAttr` = 基础属性（子模块责任链，先匹配到 `atk` 的是 `RoleModule_GetBaseAttr_GetAtk`） + `getBuffAttr` 累加（RoleBuff / 神兵 / 拳脚特效等） + `_buffManager` 效果。

## CORE-01 存储层（真实存档）

- **不重写 DataBase**：`Storage.attach(L)` 注入 `_PC.storage` 后重载 `40_storage.lua`，走原版 `require("app.DataBase")`（`User:saveRole()` → `trimRoleData` → `DataBase:setRoleData` → `luaTableEncode` → `JMForLua:encrypt`）。
- 落盘：`pc_client/saves/luaTablePath/<md5("RoleData")>`（`4f75b5f9bee488fcb0a552652e053765`，JHHU02 hex 密文）+ `pc_client/saves/userdefault.json`。
- 读档重建（等价 `User:loadRole` 的数据段）：`Role.new()` → `Helper:tableCover(role, data)` → `role.id="wanjia"` → `User:setRole(role)` → `role_bootstrap.minimalInit(role)`；新运行时记得 `g.Skill = g.require("app.models.skill.Skill")`。
- 实测：默认存档 RoleData **179 字段**，跨进程读回逐字段深度相等，属性 atk/def/dodge/parry/effectStr/effectDex/lv/exp 全一致。
- zip：`export_zip` 产出 `fzjh_save_<ts>.zip`（`manifest.json` + `RoleData.lua` + `userdefault.json`）；`import_zip` 识别 PC 备份包 / 官服账号 v2 包（`roles/<rid>/save.json`）/ 裸包。**仓库里没有真实客户端导出的存档 zip**，v2 包是探针合成的最小样本。

```python
from role_host import RoleHost
from core.storage import Storage, open_runtime, lua_to_py
h = RoleHost(); role = h.create_role()
st = Storage('E:/PythonProject/fzjh_re/pc_client/saves'); st.attach(h.L)
h.L.globals().User['saveRole'](h.L.globals().User)
# 另开运行时读档：
L, st2 = open_runtime(saves_dir='E:/PythonProject/fzjh_re/pc_client/saves')
L.globals().Skill = L.globals().require('app.models.skill.Skill')
data = st2.get_role_data(L)
```

> 坑：`pairs()` 必须尊重 `__pairs`（`third.inherit` 实例字段在 `rawget(self,"__inherit").values`），已在 `00_env.lua` 打补丁（CORE-00H），否则 `trimRoleData` 只输出 `__inherit`。

## CORE-02 cc 无头运行时

- `10_cc.lua` 纯 Lua 实现调度器/对象树/静默开关，状态挂在全局 `_PC_CC`（同时是 `cc._rt`）；`core/cc_runtime.py` 的 `CCRuntime(L)` 是唯一 Python 控制面。
- 调度语义（cocos）：`schedule(fn, interval, repeat_n, delay)`；`delay=0` 时首触发等一个 `interval`（`interval=0` → 每帧）；`repeat_n=9` = 共 10 次；`repeat_n=-1` 无限。回调签名：script → `fn(dt)`；`node:onUpdate` → `fn(dt)`（NodeEx 的 `Node:schedule` 建在它之上）；`node:scheduleUpdateWithPriorityLua` → `fn(dt, node)`。
- 静默开关：`cc.silent()` 默认 `True`；`registerScriptHandler / registerScriptKeypadHandler / addTouchEventListener / addClickEventListener` 统一记到 `cc.listeners()`（`{node, node_id, event, has_fn, silent}`）。`cc.silent(False)` 时 `addChild` 会调 `_PC_CC.on_add_child`（供 UI 桥）。
- 哑对象：`cc.Node:create()` / `cc.Layer:create()` / `ccui.Button:create()` … 真实维护 `addChild/getChildren/getChildByTag/getParent/removeChild` 与 position/size/scale/visible/tag getter；其余方法返回 `self`（setter 链式安全）；实例 `__index` **动态**查 class 表，因此 `app.extends.NodeEx` 的 `local Node = cc.Node; function Node:xxx()` 打补丁直接生效。
- 未知 `cc.X` / `ccui.X` / `ccexp.X` 自动懒生成并缓存 stub；全大写未知常量返回稳定字符串（可 `==`）。
- 覆盖率实测：全量 846 个 `app.models.*` 逐模块独立运行时 `require` → **780 通过（92.2%）**；剩余失败均为非 cc 层缺口（见 `pm/progress/CORE-02.md`）。

## CORE-04 协程/事件底座与原版 Helper

- **运行时 Lua 5.2**：原版 `third/coroutine/CoroutineStack.lua` 与 `third/async/AsyncFunction.lua` 在 `xpcall` 包裹体里 `coroutine.yield()`（真机 LuaJIT 支持），标准 5.1 报 `attempt to yield across metamethod/C-call boundary`；5.2 支持 yield 跨 xpcall 且保持纯 double 模型。`loader.py` 默认 `lua52`，`PC_LUA_RUNTIME=51` 可回退对照（见 `pm/decisions/0002-lua52-runtime.md`）。`00_env.lua` 第 0 节补 5.1 专有 API 垫片。
- **`30_helper.lua` 并入原版 `app.Helper`（2176 行 / 84 方法）**：`Helper = require("app.Helper")`，附带原版 `TableProxy` 的全局副作用（`pairs/ipairs/table.insert/remove/getn/clone/createSafeTable` 覆写，与真机一致）。4 处无头补丁：`isNan` 数值语义、`mathCeil/mathRound`、全局别名、`getValueFromScript` 别名。
- **`60_bus.lua` 真实化**：原版 `CoroutinePool`/`CoroutineStack`/`AsyncFunction`/`MessageCenter`/`scheduler` 直接 require 复用；`socket.gettime/sleep` 兼容；`Game` 钩子桩（`addBlockAsyncFunc`→`CoroutineStack:push`、`schedule` 走原版 scheduler 并登记 `__schedulerHandleList`、`setLogicLoop/setRenderLoop`、`setTime/getTime`）与最小 `MainControllLayer` 桩；`_PC_BUS.step(dt)` 复刻 `Game:load` 每帧回调（`_PC_CC.tick` → `CoroutineStack:resume()` 占用则跳过逻辑循环 → `Game.__logicLoop` 或默认 `MainCoroutinePool:update + BlockCoroutinPool:update` → `__renderLoop`）。
- **`core/loop.py`**：`MainLoop(L)` 主循环控制面（`tick/step/run_for/run_until/drain`、`add_block/add_coroutine/add_async`、`set_logic_loop/set_render_loop`、`count/pool_count/pending/stats/errors`、`cc`）。
- 实测：`probes/bus/run.py` **67/67 PASS**（yield 跨 xpcall、阻塞栈嵌套/错误隔离、协程池队首语义、scheduler、MessageCenter、Helper 方法、垫片兼容、抽样 models 30/30）；`core/loop.py` 冒烟 PASS。

## 待办（下一步）

- CORE-03：`third.*` 其余库 shim（rx / async / coroutine / encryptor / json / http / module / cache / Random / dotween / tableProxy / class；很多原版纯 Lua 已可直接 `require`，逐个实测只补缺口）。
- CORE-05：网络层（`cc.XMLHttpRequest` 线程池 + JMForLua + 签名 + 握手，接私服 `127.0.0.1:7900`；Http 层走 `MainCoroutinePool:addAsync` / `AsyncFunction`）。
- CORE-06：启动/登录链（`app/views/layer/MainLayer`、加载原版 `Game` 替换钩子桩、Loader 期全局 `GetColorList/Task/Decorator/OperationFactory/AttrName` 等、`class("XxxLayer", cc.Layer)` 继承哑类实测）。
- 数值/模块层其余：MOD-01..10、UI-01..05、INT-01..04（见 `pm/board.json`）。
- 真实存档 zip 样本到位后给 `Storage.import_zip` 加分支。

## 依赖

- `lupa 2.9`（已安装，`D:/software/python/python`）
- `PyQt5 5.15`（已安装，后续 UI 用）

