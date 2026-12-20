# UI-05D 进度卡 · 长尾界面·挑战/梦境/传承/师门/科举

## 做了什么
- 5 个自包含面板（构造 `(role_handle=None,parent=None)`，复用 UI-01 widgets + asset_icon 降级，信号/数据分离，无动效）：
  - `challenge_map_panel.py`：挑战图房间列表 + 入口房间 + 查房间信号
  - `dream_panel.py`：梦境楼层/房间 + 切层信号
  - `inherit_panel.py`：传承信息 + nextRole 档案 + 创建传承角色信号
  - `teacher_build_panel.py`：师门建设字段 + 建设/捐献信号
  - `exam_panel.py`：科举场次/配置展示 + 开始答题信号
- `probes/ui/lt_d_challenge.py`：offscreen + BootRuntime（TemporaryDirectory 隔离，静默层由 boot 提供），
  5 屏各 ≥3 断言（打开/读原版数据/真实模型变化），grep 只标 [辅助]。

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/lt_d_challenge.py` → PASS（27 项 / 0 失败），rc=0；两轮断言行完全一致。
- 每屏核心真实行为：① 建图 hdfb0505 86 房 + getRoom 入口；② createMap(1) 7 房 + createMap(2) 可建 + MAX_FLOOR/楼层经验表；
  ③ Inherit:createSeniorRole + nextRole setAttr 写回读回；④ TeacherBuildSystem:create + familyId=youxia + setGbpoint(42) 写回；
  ⑤ Exam 配置表 5 sheet + getExamStyle(1) 读表。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。科举仅验证模型读表（无完整运行时流程），按任务卡「合法空态 + 真实读表」断言。

## 备注
- 越界干净：own=6（正好 6 个 owned 文件），violations=0；UI-05B 的 4 文件正确归为 others（信息项）。
