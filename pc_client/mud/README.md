# pc_client/mud —— 原版风格文字 MUD 客户端

对照原版运行截图 `fzjh_re/tupian/`（ditu / 对话 / duizhan / duizhan1 / duizhan3 / zhuye）做界面与交互：

- 主界面（ditu.png / 对话.png / zhuye.png 风格）
  - 顶栏：`状态` · 房间名 · `离开`
  - 房间描述（青色宋体，行距 150%）
  - 「这里有以下出口:」出口节点图：当前房间青框青字居中，相邻房间灰框白字 + 连线（点击即可走）
  - 「这里有:」NPC 黄绿按钮（原版 `btn-brown` 底图九宫格 + 白色粗描边字）
  - 任务引导行（接取 / 交还，黄绿按钮）
  - 底部滚动日志（原版配色）
  - 对话浮层：压暗 + 居中 NPC 名 + 描述/台词 + 竖排黄绿按钮（切磋 / 告辞）
  - 状态面板：水墨月夜底图 + 头像 + 属性列表（精力/气血/内力/经验/潜能/等级/金钱）+ 当前任务
- 战斗画面（duizhan*.png 风格）
  - 顶部：双方名字 + 红气血条（白字黑描边数值）+ 黄内力条
  - 中部：原版战斗场景图（水墨剪影）+ 黄色武人（贴图抠自原版截图）+ 出招/受击红闪 + 伤害飘字
  - 下部：原版战斗事件文字战报（RED/HIY 等颜色标记按原版 colors.lua 着色）
  - 底部：加速 / 跳过 / 退出 黄绿按钮；结束显示 胜利 / 败北 遮罩

## 启动

```
D:\software\python\python pc_client\mud\app.py
```

或双击 `pc_client\mud\启动文字版.bat`。

## 自检（无头）

```
set QT_QPA_PLATFORM=offscreen
set QT_QPA_FONTDIR=C:/Windows/Fonts
D:\software\python\python pc_client\mud\widgets.py
D:\software\python\python pc_client\mud\fight_view.py --smoke
D:\software\python\python pc_client\mud\app.py --smoke
```

## 文件

| 文件 | 说明 |
|---|---|
| `app.py` | 主窗口 + MapGraph 出口节点图 + DialogOverlay / StatusOverlay |
| `engine.py` | 引擎：房间/NPC/台词/任务链（原版配表）；`room_view()` 给 UI 结构化数据；`_load_npcs` 用 baseId 补齐 NPC 描述 |
| `widgets.py` | 原版风格控件：`YuButton`（btn_brown 九宫格 + 描边字）、`YuBar`（血条/内力条）、`rich_html`（原版颜色标记）、素材加载 |
| `fight.py` | 跑原版 FightSystem 完整版：全帧 `frames_data` + 带帧号的 `event_log`（`msg` 原版打印 / `jump`/`back` 出招回位） |
| `headless_fight.lua` | 无头战斗驱动（EventSink 保留全量事件，供演出消费） |
| `fight_view.py` | 战斗画面：FighterHud / Arena（武人+飘字+红闪）/ ResultOverlay |

## 素材

- `pc_client/assets/ui/`：`btn_brown.png`（原版黄绿按钮）、`bg_cloud.png`（水墨云纹）、`paper_moon.png`（水墨月夜）、`shadow.png`、`red_mesh.png`、`btn_white_cloud.png`
- `pc_client/assets/fight/scene/`：原版战斗场景图；`head/`：原版头像；`xiaoren/`：黄色武人剪影（`stand_r/l`、`attack_r/l`、`down_l`，由 `tools/make_youxia.py` 从 `tupian/` 截图抠取）
- 颜色标记表取自原版 `res/script/others/colors.lua`
