# 进度卡 · CORE-02 · cc.* 无头核心桩 + 调度器 + UI 静默开关

- agent: core　状态: 完成　提交: 2026-12-19

## 做了什么

- 重写 `pc_client/shims/10_cc.lua`（~700 行）：调度器（`_PC_CC.schedule/tick/unschedule`，cocos 语义 delay=0 时首触发等一个 interval）、`cc.Director`/scheduler/`cc.p*`/size/rect/c3b、枚举常量（TextAlignment/KeyCode/Handler/ccui.*/display）、哑对象树（`cc.Node` 真维护 addChild/getChildren/getChildByTag/getParent；30+ 子类 Layer/Scene/Sprite/Label/Menu/ccui.* 均经 `__super` 继承；未知方法返回 self、setter 链式返回 self）、监听记账（registerScriptHandler/addTouchEventListener/addClickEventListener → `cc._rt.listeners`）、未知 cc/ccui/ccexp 符号自动缓存 stub、默认 `cc.FileUtils`（内存虚拟 FS；40_storage 真实模式会覆盖）、`display` 全局别名。
- 新建 `pc_client/core/cc_runtime.py`：`CCRuntime(L)` 控制面 —— `tick(dt)/step(n)/run_for(sec)`、`schedule()/schedule_once()/cancel()/pending()`、`silent(flag)/silent()`、`on_add_child(fn)`、`listeners()/reset_listeners()/stats()/clear()`。
- 新建 `pc_client/probes/cc/run.py`：41 项断言（调度器 17 / 树+静默 19 / 常量 5 / 抽样 require 1）。

## 怎么跑

`D:/software/python/python pc_client/probes/cc/run.py` → 通过 41/41，RESULT: PASS
（`--full` 全量 846 models：780 可 require = 92.2%，约 40s）

## 关键结论 / 踩坑

1. lupa 注入的 Python 可调用对象在 Lua 里 `type()=="userdata"` → 调度器用 `is_callable = function or userdata`。
2. lupa 的 `L.eval` 只能表达式、`L.execute` 才能执行语句块；两个 `_LuaTable` 代理对象的 `==` 在 Python 侧是代理身份比较，判等要用 Lua 侧 `a == b` 函数。
3. 游戏 `cc.Node` 被 `app.extends.NodeEx` 直接打补丁（`local Node = cc.Node; function Node:schedule(...)`）→ 实例 `__index` 必须**动态**查 class 表，不能把方法表拷贝进实例。
4. `Node:onUpdate(fn)` 回调签名单参 `fn(dt)`（NodeEx 的 `Node:schedule` 建在其上）；已实现真实 tick。
5. 调度语义：delay=0 时首个触发等一个 interval（interval=0 → 每帧）；repeat_n=9 → 共 10 次（cocos `repeat=首次后重复次数`）。

## 未决 / 交接给 CORE-03/04/06 的缺口（全量 846 models 失败 66 个的归因）

- Helper 方法缺失（CORE-04）：`getTimeStampWithStringDate` 等（`app.Helper` 2176 行未并入 30_helper.lua）。
- Loader 期全局缺失（CORE-06 boot）：`Game` / `Task` / `Decorator` / `OperationFactory` / `defVars` / `AttrName` / `scheduler` 等。
- `app/views/layer/DialogLayer/DialogALayer.lua:97 classDefNodeGetInstance`、`app/Resource.lua:397 require("Layer/PartUI/PartUI.lua")`：视图层/资源加载链，待 CORE-06 + UI 层。
- `socket` 模块（lua-nginx?）个别 models 顶层 require，未设 shim（CORE-03/05）。
- `class("XxxLayer", cc.Layer)` 用原版 `class()` 继承哑 cc 类的行为尚未实测（CORE-06 启动链第一关）。
