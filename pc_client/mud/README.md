# pc_client/mud —— 原版风格文字 MUD 客户端（PC 自适应）

对照原版运行截图 `fzjh_re/tupian/`（ditu / 对话 / duizhan* / zhuye）与战斗录屏
`tupian/Screenrecording_20261220_211109_com.xhtt.app.fzjh.mp4` 做界面与交互。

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

**战斗画面**（duizhan*.png 风格，可自由缩放，默认 1120x760）
- 顶部 HUD：左右各一（名字 + 红气血条白字数值 + 黄内力条），占满两侧半宽
- 中部舞台：原版水墨场景图铺满 + 地面 + 武人动作帧
  - 站位：我方 20% / 敌方 80%（宽屏拉开），出招时沿地面**冲刺到对手身前**、攻击、再**退回原位**
  - 动作帧（2x 贴图，统一缩放基准 REF_H=156）：
    `idle_r/l` 待机、`run_r/l1/2` 移动 2 帧循环、`attack_r/l` 突刺、
    `hit_l/r` 受击后仰、`down` 倒地
  - 受击：人形红闪 + 抖动 + 头顶伤害飘字（红字黑描边，上浮渐隐）
- 下部战报：原版战斗打印文字（RED/HIY…NOR 颜色标记按 colors.lua 着色），宋体逐条滚动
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
| `widgets.py` | `YuButton`（btn_brown 九宫格+描边字）、`YuBar`（血条/内力条）、`rich_html`（原版颜色标记）、素材加载 |
| `fight.py` | 跑原版 FightSystem 完整版：全帧 `frames_data`（1851）+ 带帧号 `event_log`（msg/jump/back） |
| `headless_fight.lua` | 无头战斗驱动（EventSink 保留全量事件） |
| `fight_view.py` | FighterHud / Arena（移动打击动画+飘字+红闪）/ ResultOverlay |

## 素材

- `pc_client/assets/ui/`：`btn_brown.png`、`bg_cloud.png`、`paper_moon.png`、`shadow.png` 等（取自原版 APK）
- `pc_client/assets/fight/scene/`：原版战斗场景图；`head/`：原版头像
- `pc_client/assets/fight/xiaoren/`：黄色武人动作帧（`idle_r/l`、`run_r/l1/2`、`attack_r/l`、`hit_l/r`、`down`），
  由 `pc_client/tools/make_youxia.py` 从原版战斗录屏 mp4 抽帧抠取（需 ffmpeg，自动找常见路径）
