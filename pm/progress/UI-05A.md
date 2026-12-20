# UI-05A 进度卡 · 长尾界面·武学养成（神兵/自创/拳脚/练功打坐）

## 做了什么
- 4 个自包含面板（构造 `(role_handle=None,parent=None)`，复用 UI-01 widgets + asset_icon 降级，信号/数据分离，无动效）：
  - `shenbing_panel.py`：godweapon 84 特效表 + 已装备神兵 + 装备/卸下信号
  - `self_created_panel.py`：SkillCreator 两类 + ZhaoCreator 招式表 + 创建信号
  - `fistfoot_panel.py`：FistFootSystem 天赋字段 + 5 类分支 + 加点信号
  - `practice_panel.py`：在线练功/打坐/招式练习三入口 + 状态回填
- `probes/ui/lt_a_cultivation.py`：offscreen + BootRuntime（TemporaryDirectory 隔离，静默层由 boot 提供），
  4 屏各 ≥3 断言（打开/读原版数据/真实模型可观测变化），grep 只标 [辅助]。

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/lt_a_cultivation.py` → PASS（26 项 / 0 失败），rc=0；两轮断言行完全一致。
- 每屏核心真实行为：① 神兵装备写 `_shenbingCache` → `final_attr(atk)` 533.74→597.41 上升；
  ② ZhaoCreator setters → 招式名读回；③ FistFootSystem `setAccpoint(99)` → `getAccpoint()` 变化；
  ④ LianGong/XiuLianSystem `setSelectLv/isLianGonging` 状态变化 + 官方配置表可读。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。官方 APK 无领悟境界/残页表（仅解剖版 apk_decrypted 有），
  练功屏改用官方存在的 `activeZhao`/`liangongParamsConf` 配置表作真实断言，境界表标 [辅助]。

## 备注
- 越界干净：own=5（正好 5 个 owned 文件），violations=0；UI-05B 在途但改不同文件，无干扰。
