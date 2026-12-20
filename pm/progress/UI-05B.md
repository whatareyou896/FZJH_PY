# UI-05B · 长尾界面·家园生活（家园 / 装修皮肤 / 生活产出派遣）

## 做了什么

- `pc_client/ui/panels/homeland_panel.py`：家园多 tab（`QTabWidget`：地皮/家具/仆人/门客）+ `HomelandAttr` 摘要（fq mid/status、dq、dinner）+ 列表选中详情 + 单按钮按 tab 切动作文本；信号 `land_claim_requested(dpId)` / `furniture_requested(jjId)` / `servant_requested(jobType)` / `guest_requested(mobanId)`；`AssetIcons` 缺资源纯文本降级；构造 `(role_handle=None, parent=None)`。
- `pc_client/ui/panels/house_skin_panel.py`：皮肤列表（已购/在售/使用中）+ 当前皮肤/货币（苍黄令）+ 详情（品质/价格/背景层配置）；`use_requested(skinId)` / `buy_requested(skinId)`；`AssetIcons` 降级。
- `pc_client/ui/panels/homeland_life_panel.py`：食盒（rate/lv/times）+「生活产出（食盒）」按钮 → `dinner_requested()`；派遣任务列表（`DispatchTaskManager:initTaskData` 字段）+「派遣」→ `dispatch_requested(taskId)`；管家/门客候选字段区 + 详情；`AssetIcons` 降级。
- `pc_client/probes/ui/lt_b_homeland.py`：offscreen + `BootRuntime(saves_dir=TemporaryDirectory)`（不写 jhserver、不启私服）；每屏 ≥3 断言，真实模型核心变化：
  1. 家园：`HomelandAttr` + 地皮配置（`DiQiModel:getDpInfoById`）+ 家具类别（`FurnitureModel:getItypeCN`）+ `GuanJiaModel`/`MenKeModel` 本地候选；按钮调 `DiQiModel:getDiQi` → `dq_changan129` 0→1 且 `HomelandAttr.dq` 写入。
  2. 皮肤：`ChangeHouseSkin:fetchSkinThemeData` 解析 2 套（1 已购/1 在售，货币 888）→ `useUI` 后 `HouseSkin:getSkinId()` default→uijiemian1 + `getBackgroundLayerConfig('MainLayer')` 可读 → `buyUI` 实扣 888→688、在售 0/已购 2。
  3. 生活：`DispatchTaskManager:initTaskData(renwu007)` 字段注入；`GuanJiaModel`/`MenKeModel` 候选；`FurnitureModel:dinner` 实测角色 jing 上升（增量==value）、食盒 times 2→1、结果「精力增加」；派遣发 `renwu007`。
- 模型可用性自判：上述模型在 headless 全可 require/真实调用，**未打 7917 私服**（无 jhserver 状态污染）。皮肤 3 个 HTTP 端点传输层按 UI-03 B4 先例临时桩并还原（回调/写回真实模型逻辑全量执行）；grep/方法存在仅 `[辅助]` 不计失败。

## 怎么跑

`D:/software/python/python pc_client/probes/ui/lt_b_homeland.py`（rc=0；2 轮 `RESULT: PASS（36 项通过 / 0 项失败）` 输出逐字节一致）。

## 未决 shim 缺口

本卡未改 shim；`pm.py shims` 当前 0 条 PENDING（无新增缺口）。未改 `panels/__init__.py`、`probes/ui/run.py`、`run_tests.py`、widgets/theme/main_window。
