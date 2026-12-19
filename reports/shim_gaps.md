# shim 缺口汇总（CORE-06 启动链）

> 生成：`core/boot.py` 按原版 `Loader.lua` 顺序注入全局，逐条 `require` 记录结果。
> 自检：`D:/software/python/python pc_client/probes/boot/run.py`（13 项 PASS）。

## 已解决（CORE-06 落地）

| 缺口 | 落点 | 说明 |
|---|---|---|
| `Game:getDomain` 等启动方法 | `shims/60_bus.lua` | `getDomain/getPlatformId/getVersion/getChannelId/getPackageId/isTesting`，原版 `BaseHttp.init()`/`HttpManager` 在 require 期就调 `Game:getDomain()` |
| `socket` 进 `package.loaded` | `shims/60_bus.lua` | 原版 `app/Definition.lua:1` `require("socket")` |
| `device` 全局 | `shims/10_cc.lua` | 原版 `Definition.lua:695` 读 `device.platform` |
| `EMPTY_FUNC` | `shims/00_env.lua` | 基础常量段 `EMPTY_FUNC = function() end`（mod_role + mod_skill 两条请求） |
| `HttpManagerEx` / `Item` / `Skill` / `Role` / `Map` / `ShenBingEffct` / … | `core/boot.py` `load_loader_globals` | 按 `Loader.lua` 的 `loadBase` + `loadCustom`（requireTab）顺序注入 32 个全局，全部成功 |
| `Role._skillBreakThroughSys` | `core/boot.py` | 走原版 `User:loadRole`（完整 `Role:init`，不再用 `role_bootstrap.minimalInit` 裁剪），`Role.lua:1438` 的 `SkillBreakThroughSystem:create` 自然执行 |

## 剩余未实现（不阻塞 headless 启动链，UI/业务层）

| # | 模块 | 触发点 | 缺什么 |
|---|---|---|---|
| 1 | `app.models.FuBenClient.FubenClient` | `FubenClient.lua:74` | `getIdfv`（设备 IDFV，iOS 标识；headless 无） |
| 2 | `app.Resource` | `Resource.lua:397` | `require("Layer/PartUI/PartUI.lua")`（UI 层资源，`res/Layer/` 不在官方 assets） |

> 说明：这两个属 UI/视图层依赖，`headless 进游戏`（启动→握手→下载→loadRole→Role 就绪）
> 不经过它们；由后续 UI-* / MOD-* 任务按需补齐。
