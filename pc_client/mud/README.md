# pc_client/mud —— 原版风格文字 MUD 客户端（PC 自适应）

对照原版运行截图 `fzjh_re/tupian/`（ditu / 对话 / duizhan* / zhuye）与战斗录屏
`tupian/Screenrecording_*.mp4`、`tupian/zhoudoulupin.mp4` 做界面与交互。

## 界面（PC 窗口自适应，默认 1120x780，可自由缩放）

**主界面**（ditu.png / 对话.png / zhuye.png 风格）
- 顶栏：`状态` · 房间名 · `离开`
- 房间描述（青色宋体，行距 150%），内容区限宽 960 居中
- 「这里有以下出口:」出口节点图：当前房间青框青字居中，相邻房间灰框白字 + 连线
  （左水平 / 右水平 / 右上斜 / 右下斜），尺寸随窗口宽高缩放，点击即可走
- 「这里有:」NPC 黄绿按钮（原版 `btn-brown` 底图九宫格 + 白色粗描边字）
- 任务引导行（接取 / 交还，黄绿按钮）
- 底部滚动日志（原版配色）
- 对话浮层：压暗 + 居中 NPC 名 + 描述/台词 + 竖排黄绿按钮（切磋 / 告辞）
- 状态面板：水墨月夜底图 + 头像 + 属性列表 + 当前任务

**战斗画面 v3**（duizhan*.png 风格，默认 1120x760，可缩放）
- 顶部 HUD：左右各一（名字 + 红气血条白字数值 + 黄内力条），数值**平滑过渡**
- 中部舞台：
  - **60fps 时间驱动**（16ms 定时器 + 真实 dt），位移用缓动曲线，不再是逻辑帧阶跃
  - 动作编排：`idle`（呼吸微动）→ `run`（冲锋 4 帧循环 @18fps，ease-out）→ `attack`
    （起手 attack2 → 推掌 attack → 收招）→ `back`（回位）→ `idle`；受击 `hit` 打断并后滑再回位；
    0 血 `down` 倒地。相向冲锋会在对手身前保持间距不重叠
  - **延迟命中**：冲刺中检测到的掉血挂起，到出拳帧（attack 0.12s）才落地为受击/飘字/扣血；
    8 帧内的连续伤害算连击，第二击在 0.26s 连击帧落地
  - **打击反馈**：hit-stop 顿帧 45ms + 舞台震动 + 白色拳风线 + 红色星爆（放大淡出）
    + 白字黑描边飘字（弹入 1.5x→1x、上浮、淡出）+ 受击人形红闪 + 抖动
- 下部战报：原版战斗打印文字（RED/HIY…NOR 按 colors.lua 着色），宋体逐条滚动
- 底部按钮：加速 1x/2x/3x / 跳过 / 退出（黄绿原版按钮）；结束显示
  胜利 / 败北 / 平局 / 脱身 遮罩（不遮底部按钮）

## 启动

```
D:/software/python/python pc_client\mud\app.py
```

或双击 `pc_client\mud\启动文字版.bat`。

## 自检（无头）

```
set QT_QPA_PLATFORM=offscreen
set QT_QPA_FONTDIR=C:/Windows/Fonts
D:/software/python/python pc_client\mud\widgets.py
D:/software/python/python pc_client\mud\fight_view.py --smoke
D:/software/python/python pc_client\mud\app.py --smoke
```

## 文件

| 文件 | 说明 |
|---|---|
| `app.py` | 主窗口（自适应）+ MapGraph 出口节点图 + DialogOverlay / StatusOverlay |
| `engine.py` | 引擎：房间/NPC/台词/任务链（原版配表）；`room_view()` 结构化视图；`_load_npcs` 用 baseId 补齐描述 |
| `widgets.py` | `YuButton`（btn_brown 九宫格+描边字）、`YuBar`（血条/内力条，`tick_value` 平滑过渡）、`rich_html`、素材加载 |
| `fight.py` | 跑原版 FightSystem 完整版：全帧 `frames_data`（1851）+ 带帧号 `event_log`（msg/jump/back） |
| `headless_fight.lua` | 无头战斗驱动（EventSink 保留全量事件） |
| `fight_view.py` | v3：FighterHud / Arena（时间驱动动作编排 + 连击 + 特效）/ ResultOverlay |

## 素材

- `pc_client/assets/ui/`：`btn_brown.png`、`bg_cloud.png`、`paper_moon.png`、`shadow.png` 等（取自原版 APK）
- `pc_client/assets/fight/scene/`：原版战斗场景图；`head/`：原版头像
- `pc_client/assets/fight/xiaoren/`：黄色武人动作帧（`idle_r/l`、`run_r1..4 / run_l1..4`、
  `attack_r/l`、`attack2_r/l`、`hit_l/r`、`down`），由 `pc_client/tools/make_youxia.py`
  从 `tupian/zhoudoulupin.mp4` 抽帧抠取（需 ffmpeg，自动找常见路径；`down.png` 沿用旧录屏）
