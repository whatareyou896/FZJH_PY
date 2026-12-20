# CORE-08 进度卡 · 合并剩余 3 条 PENDING shim（mod_biwu/meridian/fight）

## 做了什么
- `shims/10_cc.lua` 末尾 `package.preload` 注入（早于业务模块 require）：
  - `Layer/PartUI/PartUI.lua` 哑层 → `create()['root']` 返回 `cc.Node:create()`（mod_biwu）
  - `AnimResManager` 无头桩 → `script.newbattle.demo.animRes["动画资源"]` 建三张索引，
    时长 0.5s / 单 Hurt CHEST / 位移 100（从 headless_fight.lua 移植，mod_fight）
- `shims/50_net.lua` `bind_json` 幂等包装 `json.encode`：编码前递归清洗 function/userdata
  键/值（mixed-key table BaseHttp.lua:236 不再崩），正常数据不变（mod_biwu）
- `core/boot.py load_loader_globals` 补：`Audio`/`XingZhenEffects` 静默表、
  `DataBase:getLuaTable/setLuaTable` 内存桩、`HttpManagerEx:addRecordCount`、
  `Game`/`HttpManager.isNeedNewEncript()=false`（mod_meridian/mod_biwu）
- `pm.py shim-done mod_biwu mod_meridian mod_fight`（PENDING 归零，10/10 done）；
  更新 `shims/README.md` 缺口区。
- 探针本地兜底保留但公共层已独立生效：boot 自检 11 项注入断言全 PASS（含握手后 json 清洗、战斗轨迹 hash 不变）。

## 怎么跑
- `D:/software/python/python pc_client/run_tests.py` → PASS（27/27，233.65s），rc=0（行为零回归）
- boot(13) / meridian(34) / biwu(29) / fight(轨迹 hash 1851|1=800.0… 不变) 均 PASS，rc=0
- `D:/software/python/python pm/pm.py shims` → 0 条 PENDING

## 未决 shim 缺口
- 无（本卡合并最后 3 条，PENDING 归零）。

## 备注
- force claim：INT-05 在途拥有 `shims/00_env.lua`，与 CORE-08 的 `shims/*.lua` glob 重叠；
  实际改动仅 10_cc.lua/50_net.lua/boot.py，与 INT-05 不交，归因干净。
- 越界：README.md（任务卡要求更新的文档）/ test_report.md（run_tests 副产品）经 rebase 排除，
  own=3/violations=0。
