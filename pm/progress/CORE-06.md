# CORE-06 · 启动/登录链进度卡

## 做了什么

- `core/boot.py`（新）：`BootRuntime` 按原版 `Loader.lua` 顺序注入 32 个全局
  （loadBase: Definition/scheduler/GameChannelContext/Decorator/Collection/HttpManagerEx +
  loadCustom requireTab: Skill/Item/Role/Map/ShenBingEffct/…），完整 `User:loadRole`
  （原版 `Role:init`，不再裁剪）跑通；支持本地档 / 网络下载双模式。
- 补 3 处公共 shim（缺口的最终落点）：`60_bus.lua` 的 `Game:getDomain/getPlatformId/…`
  + `socket` 进 `package.loaded`；`10_cc.lua` 的 `device` 全局；`00_env.lua` 的 `EMPTY_FUNC`。
- `probes/boot/run.py`（新）：13 项 PASS（Loader 全局 0 缺口 / 本地启动链 / 网络握手+闸门 /
  连跑 3 次稳定）。
- 合并 mod_role/mod_skill 的 6 条 shim 缺口（`shim-done`），`reports/shim_gaps.md` 汇总。

## 怎么跑

```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/boot/run.py   # 13 项 PASS，退出码 0
D:/software/python/python pc_client/core/boot.py         # 单条启动到 Role 摘要
```

## 未决 shim 缺口（详见 reports/shim_gaps.md，不阻塞 headless 启动链）

1. `FubenClient` 缺 `getIdfv`（iOS 设备标识，headless 无）→ UI/业务层
2. `app.Resource` 缺 `Layer/PartUI/PartUI.lua`（UI 资源不在官方 assets）→ UI 层
