# UI-05E 进度卡 · 长尾界面·图鉴与棋牌小游戏

## 做了什么
- 4 个自包含面板（构造 `(role_handle=None,parent=None)`，复用 UI-01 widgets + asset_icon 降级，信号/数据分离，无动效）：
  - `tujian_panel.py`：图鉴 18 类 + 成就条目 + 解锁点 + 查看信号
  - `chessboard_panel.py`：5 棋盘列表 + 棋局详情 + 进入信号
  - `gambling_panel.py`：押注类型 + 骰子状态 + 货币 + 押注/结算信号
  - `minigame_panel.py`：小游戏列表（钓鱼/拼图）+ 进入信号
- `probes/ui/lt_e_collection.py`：复用 `_common.chk/sec`（QA①）；offscreen + BootRuntime + TemporaryDirectory；
  4 屏各 ≥3 断言，全部具体值/状态变化（QA② 禁恒真），grep 仅 [辅助]。

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/lt_e_collection.py` → PASS（23 项 / 0 失败），rc=0；两轮断言行完全一致。
- 核心真实行为（非恒真）：① 图鉴 18 类首类 jian + 成就「北秋烟寒/xinwuchengjiu1」；
  ② 棋盘表 1000-1004 五局 + getChessInfo(1000)=幽冥棋局|1000|1;2;3;4;5；
  ③ 赌坊押注/派奖货币真实读写 12345→12245→12495 + 押注信号；
  ④ 小游戏 fishingInfo 7 项/puzzleGameConfig 6 项 + key=1000 buttonname=垂钓。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。原版 GamblingHouseLayer 依赖未解密的 Layer/GamblingHouseUI 资源无法实例化，
  赌坊屏按「合法空态 + 角色货币真实读写（押注/派奖语义）」降级，源码存在性标 [辅助]；
  图鉴/象棋/小游戏走真实读表断言（非 grep）。

## 备注
- 越界干净：own=5（正好 5 个 owned 文件），violations=0；DOC-04 的 2 文件正确归 others。
- QA③ 满足：TemporaryDirectory 隔离 saves，未写 jhserver/data/**。
