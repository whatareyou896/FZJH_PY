# 进度卡 · CORE-06H · boot 补 Observable 全局（热修）

- agent: mod-04（按总头指示）　状态: 完成

## 做了什么
- `core/boot.py` 的 `load_loader_globals`（loadBase 段，scheduler 后）补
  `_try('Observable', 'app.extends.observable.Observable', None)`；对应原版 `Loader.lua:256`。
- `probes/task/run.py` 删本地 `g.Observable` 兜底，新增「由 boot 注入」断言（33 → 34 项）。
- `shims/requests/mod_task.lua` 缺口 1 标已落地并同步 `pm/shim_requests/`。

## 怎么跑
- `D:/software/python/python pc_client/probes/task/run.py` → 34 项 PASS，退出码 0（两轮一致；师门任务全 OK）。
- `D:/software/python/python pc_client/probes/boot/run.py` → 13 项 PASS，退出码 0。

## 未决 shim 缺口
- 无新增；`mod_task.lua` 剩余缺口 2（PopText 走 UI）与缺口 3（getCurrMap 依赖 MOD-05）仍由 MOD-04 探针本地兜底。
