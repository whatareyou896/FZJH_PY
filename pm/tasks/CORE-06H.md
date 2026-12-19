# CORE-06H · boot 热修：load_loader_globals 补 Observable 全局

- 波次：W2　估时：0.2 人日　（热修卡，总头 2026-12-19 登记）
- 依赖：无　owner：core

## 背景
任务链（`teacherTask.lua:379 getRoomName → role:getMapById → Map:initMapById → MapFactory:createMap
→ BaseMap:ctor`）需要全局 `Observable`；原版 `Loader.lua:256`（loadBase）本应挂
`Observable = require("app.extends.observable.Observable")`，但 `core/boot.py` 的
`load_loader_globals` 漏了这一条（MOD-04 探针里靠本地兜底 `g.Observable = g.require(...)` 绕过）。

## 改动
- `pc_client/core/boot.py`：`load_loader_globals` 的 loadBase 段新增
  `_try('Observable', 'app.extends.observable.Observable', None)`（位于 scheduler 之后、GameChannelContext 之前）。
- `pc_client/probes/task/run.py`：去掉本地 `g.Observable` 兜底，主流程前新增断言
  「Loader 全局 Observable 由 boot.load_loader_globals 注入（无缺口）」（33 → 34 项）。
- `pc_client/shims/requests/mod_task.lua`：缺口 1 标「已落地 core/boot.py」（同步 `pm/shim_requests/`）。

## 验收
- `D:/software/python/python pc_client/probes/task/run.py` → 34 项 PASS，退出码 0（含师门任务接/交全链）
- `D:/software/python/python pc_client/probes/boot/run.py` → 13 项 PASS，退出码 0（回归，3 次 atk=533.741948 稳定）
