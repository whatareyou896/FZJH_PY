# CORE-08 · core：合并剩余 3 条 PENDING shim（mod_biwu / mod_meridian / mod_fight）

- 波次：W5　估时：0.8 人日　可选：False
- 依赖：CORE-06I
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/*.lua`
- `pc_client/core/boot.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- mod_biwu：Layer/PartUI/PartUI.lua 哑层（package.preload 或 10_cc）、HttpManager.isNeedNewEncript 桩 + mixed-key json.encode 清洗（BaseHttp.lua:200/236）
- mod_meridian：Audio / XingZhenEffects 静默哑对象（10_cc 或 boot）、Record 写档链 DataBase:getLuaTable/setLuaTable + HttpManagerEx:addRecordCount 上报桩
- mod_fight：AnimResManager 无头桩（查 script.newbattle.demo.animRes 建三张索引，固定合成时长/事件/位移）合入公共层（10_cc 或 boot），probes/fight 可去掉本地 installAnimResStub 依赖或标注可选
- pm.py shim-done mod_biwu mod_meridian mod_fight；相关探针删本地兜底或加「boot/shim 注入生效」断言；更新 pc_client/shims/README 缺口区

## 验收

- run_tests.py 全量 PASS rc=0（行为零回归）
- probes/boot、probes/meridian、probes/fight、probes/biwu 均 PASS
- pm.py shims 0 条 PENDING；shims/README 同步

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 把剩下 3 条 PENDING shim 合并进公共层（10_cc.lua / boot.py 等，按各请求文件 pc_client/shims/requests/mod_{biwu,meridian,fight}.lua 的「期望行为/建议落点」实现）：① mod_biwu：Resource.lua:397 需要的 Layer/PartUI/PartUI.lua 哑层（create()["root"] 返回可被 convertUI 的哑节点）、HttpManagerEx/HttpManager.isNeedNewEncript 返回 false 桩、BaseHttp.lua:236 上报前清洗 function/userdata 键；② mod_meridian：全局 Audio 静默表（stopAllEffects/playEffect 空函数）、XingZhenEffects:removeZouxueEffectByKey 桩、Record.lua:13 所需 DataBase:getLuaTable/setLuaTable 内存实现、HttpManagerEx:addRecordCount 桩；③ mod_fight：AnimResManager:initAnimResInfo 无头分支（spine38==nil 时用 script.newbattle.demo.animRes["动画资源"] 建索引，时长 0.5s / 单 Hurt 事件 CHEST / 位移 100）。合并后 pm.py shim-done mod_biwu mod_meridian mod_fight，更新 pc_client/shims/README.md 缺口区；各探针原先的本地兜底删除或保留但加「注入生效」断言。改动仅限 pc_client/shims/*.lua 与 pc_client/core/boot.py（归 CORE-* 公共层，不占模块 shims/requests）。验收 run_tests.py 全量 PASS rc=0。

## 总头检视备注

- 2026-12-20 10:15 总头依据 QA 审计 R14/§6 开卡：剩余 3 条 PENDING shim 合并（R24）。依赖 CORE-06I（同改 boot.py）。

## 收尾（照做）

1. `python pm/pm.py claim CORE-08 --agent <你的名字>`
2. 写 `pm/progress/CORE-08.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-08`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
