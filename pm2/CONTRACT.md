# 接缝契约 v1（冻结）· CONTRACT

> 本文件是 **DEV-A 与 DEV-B 的唯一接口依据**。实现可以更丰富，但「名字 / 参数 / 返回键」不能擅自改；
> 要改 → 写 `pm2/decisions/NNN-*.md`（ADR）→ QA 验收时检查 → lead 确认。**先按契约写，别等对方**（契约就是"对方会提供"的承诺）。

## 0. 文件所有权地图（M1）

```
pc_client/mud/
├─ app.py                    [B] 薄入口：QApplication + MainWindow + --smoke
├─ main_window.py            [B] 壳：顶栏菜单 / 屏幕栈 / 底部日志 / 快捷键 / 战斗弹窗（host）
├─ widgets.py                [B] 原版控件库（YuButton / YuBar / rich_html …；B 可扩展）
├─ screens/
│  ├─ __init__.py            [B] SCREEN_SPECS 注册表 + create_screen()
│  ├─ world_screen.py        [A] 世界屏（房间名/描述/出口节点图/NPC/任务行/对话浮层）
│  ├─ status_screen.py       [B] 角色属性
│  ├─ bag_screen.py          [B] 背包/装备
│  ├─ skill_screen.py        [B] 武学/技能
│  ├─ quest_screen.py        [B] 任务
│  └─ save_screen.py         [B] 存读档
├─ engine.py                 [A] MudEngine：状态 / 动作 / 视图数据
├─ world_data.py dialogue.py quest.py fight.py save.py   [A]（M1 新增，见各卡）
├─ fight_view.py             [A] FightWindow 战斗窗口（v3 演出）
├─ headless_fight.lua        [A]
├─ tests/test_*.py           [A]（如 test_world_screen.py / test_dialogue.py …）
├─ tests_ui/test_*.py        [B]（test_shell.py / test_widgets.py …）
└─ saves/                    运行产物（ignore，不进 git）
```

原版只读数据：`apk_official_decrypted/assets/res/script/**`（房间/角色/对话/任务/物品…）。
一期资产（`pc_client/core|shims|ui|probes|packaging` 等）：**M1 默认不改**，需要另开卡。

## 1. Screen 插件协议

- 每个屏幕：`pc_client/mud/screens/<key>_screen.py` → 类 `XxxScreen(QWidget)`，构造 `__init__(self, engine, host, parent=None)`。
- 必须实现：
  - `refresh(self)` —— 可见时重绘：读 `engine` 最新数据；壳在「切换到本屏」与「每次 `host.notify`」时调用
  - `on_leave(self)` —— 可选（离开时清理/停止定时器等）
- 可选：`KEY = 'world'` 常量。
- 屏幕键固定 6 个：`world` `status` `bag` `skill` `quest` `save`。
- `screens/__init__.py`（B 维护）：
  ```python
  SCREEN_SPECS = {
      'world':  ('mud.screens.world_screen', 'WorldScreen'),
      'status': ('mud.screens.status_screen', 'StatusScreen'),
      'bag':    ('mud.screens.bag_screen', 'BagScreen'),
      'skill':  ('mud.screens.skill_screen', 'SkillScreen'),
      'quest':  ('mud.screens.quest_screen', 'QuestScreen'),
      'save':   ('mud.screens.save_screen', 'SaveScreen'),
  }
  def create_screen(key, engine, host, parent=None): ...  # 模块/类不存在 → 返回 None（壳容错：菜单置灰）
  ```
  开发中某屏还没写出来时，壳不得崩（返回 None 或占位 QLabel）。

## 2. host（MainWindow 提供；传给所有 Screen 与 WorldScreen）

```python
class MainWindow(QWidget):        # B 实现（main_window.py）
    engine: MudEngine
    # —— host 接口（Screen 只依赖这些）——
    def append_log(self, lines: list[str]) -> None      # 追加到底部日志栏（原版配色）
    def notify(self, lines: list[str] | None = None) -> None
        # 世界状态可能变化后的统一入口：append_log(lines) + 刷新当前屏 + 更新顶栏(房间名/状态摘要)
    def open_screen(self, key: str) -> None            # 切到 'world'|'status'|'bag'|'skill'|'quest'|'save'
    def open_battle(self, fight_result: dict, scene: str = '城镇室外',
                    player_name: str = '') -> None     # 弹出战斗窗口（B 建 FightWindow，A 的类）
    def current_key(self) -> str                        # 当前屏 key
```
- 顶栏菜单（B）：`江湖 | 角色 | 背包 | 武学 | 任务 | 存档`；底部固定日志栏（`append_log` 写这里）+ 房间名显示。
- `MainWindow(engine=None, parent=None)`；`app.py` 只做：创建 QApplication → MainWindow → show → exec；`--smoke` 走壳自检。

## 3. WorldScreen（A 提供，B 挂载）

`mud.screens.world_screen.WorldScreen(engine, host, parent=None)`：
- 自带：房间标题（可选）、青色描述、「这里有以下出口:」+ `MapGraph` 节点图、「这里有:」NPC 黄绿按钮、任务行（接取/交还）、**对话浮层**（NPC 名/描述/台词/选项按钮）。
- 交互：点击出口/NPC/任务/对话选项 → `lines = engine.act(key)` → `host.notify(lines)`。
- 战斗触发：`key` 为 `fight:...` 且 `engine.last_fight` 非空时 → `host.open_battle(engine.last_fight, engine.last_fight.get('scene','城镇室外'), engine.snapshot().get('name',''))`。
- 世界屏**不画**顶栏菜单/日志栏（那是壳的）。
- `refresh()` 读 `engine.room_view()` / `engine.dialog` / `engine.options()` / `engine.quests_view()`（有则用，无则退回 `room_view()['quest']`）重绘。

## 4. MudEngine 契约（A 实现；B 只读/调用）

> 现有已实现：`room_view()` `options()` `act(key)` `snapshot()` `look()` `dialog` `last_fight` `quest_state` `room_id` `rooms` `npcs`。
> 下表标 **M1** 的是本期必须新增/扩展的（由 `A-07` / `A-03` / `A-05` 落地）。

### 4.1 `act(key) -> list[str]`（返回给日志的文字；永不抛异常；失败返回 `['（……）']`）
副作用后必须 `state_version += 1`。

| key 形式 | 含义 | 卡 |
|---|---|---|
| `go:<dir>` | 出口移动（现有） | 已有 |
| `talk:<nid>` | 与 NPC 对话（现有；A-02 起返回对话树状态） | 已有/A-02 |
| `dlg:<opt_key>` | 对话选项：`dlg:leave` 告辞 / `dlg:fight:<nid>` 切磋 / `dlg:quest:<...>` 等（A-02 定义具体 key，UI 只按 `engine.dialog['options']` 显示） | A-02 |
| `fight:<nid>` | 与 NPC 战斗（现有；A-04 接真实数据） | 已有/A-04 |
| `quest:accept[:<qid>]` | 接任务（无 qid 时兼容旧行为：第一条可接） | 已有/A-03 |
| `quest:turnin[:<qid>]` | 交任务领奖（无 qid 兼容旧） | 已有/A-03 |
| `use:<item_id>` | 使用物品（消耗品生效/数量-1） | A-07 |
| `equip:<item_id>` | 装备物品 | A-07 |
| `unequip:<slot>` | 卸下装备槽（slot 见 4.3） | A-07 |
| `skill_equip:<skill_id>` | 准备/装备武学（原版准备位） | A-07 |
| `skill_unequip:<skill_id>` | 卸下武学 | A-07 |

### 4.2 视图数据（dict/list，键名固定）

- `room_view() -> dict`（现有）
  `{'id','name','dsc','exits':[{'dir','id','name'}],'npcs':[{'id','name','desc','can_fight'}],'quest': {'name','target','state','reward'} | None}`
- `snapshot() -> dict` —— 扩展为至少：
  ```
  name, lv, exp, exp_next, pot, qi, qiMax, neili, neiliMax, jing, jingMax,
  money, yuanbao, atk, def, dodge, parry
  ```
  （现有 name/lv/exp/pot/qi/qiMax/neili/neiliMax/jing/jingMax/money/yuanbao 已能取；atk/def/dodge/parry 来自 `rh.summary()`；`exp_next` = 升到下一级所需经验，取不到时用 `exp + 差值` 或任意可展示的合理值并写明）。
- **M1** `bag_view() -> dict`：
  ```python
  {'items': [{'id','name','count','kind','desc','usable': bool,
              'equip_slot': str|None,      # 可装备时：'weapon'|'armor'|...（与 unequip:<slot> 一致）
              'equipped': bool}],
   'capacity': int, 'money': int}
  ```
  `kind` ∈ `'equip'|'med'|'misc'|'quest'`（取不到分类时用 'misc'）。
- **M1** `skills_view() -> list[dict]`：
  ```python
  [{'id','name','lv','kind','equipped': bool,'desc','effect'}]
  ```
- **M1** `quests_view() -> list[dict]`（A-03）：
  ```python
  [{'id','name','state':'available'|'active'|'ready'|'done',
    'desc','target','progress': str, 'reward': {'exp':int,'pot':int,'money':int}}]
  ```
  同时旧 `room_view()['quest']` 保持兼容（可为第一条 active 的摘要）。
- **M1** `state_version: int`（初始 0；任何状态改变 +1）。
- **M1** 存档：
  ```python
  save_slots() -> [{'slot':1|2|3,'exists':bool,'name':str,'lv':int,'room':str,'time':str}]
  save_slot(slot:int) -> bool
  load_slot(slot:int) -> bool
  delete_slot(slot:int) -> bool
  new_game(slot:int) -> bool        # 开新档（默认起始状态覆盖该槽）
  ```
  落盘 `pc_client/mud/saves/slot{1,2,3}.json`；`saves/` 忽略进 git。

### 4.3 装备槽 slot 字符串
`weapon` / `armor`（护甲）/ `hat` / `shoes` / `accessory` … 以 A-07 实际实现为准，写进 `bag_view()` 的 `equip_slot` 里；B **不硬编码**这些值，只展示/回传。

## 5. FightWindow（A 提供；B 的 `open_battle` 创建）

```python
from mud.fight_view import FightWindow
FightWindow(fight_result: dict, scene='城镇室外', player_name='', parent=None)
    .start()             # 开始播放（QTimer 16ms）
    .skip()              # 立刻到结算
    .toggle_speed()      # 1x/2x/3x
    .finished            # pyqtSignal(dict) —— 播放结束时发出 result_data（含 'result'、'rewards'（A-04 后））
```
`fight_result` 键：`frames` `frames_data` `result` `events` `report` `event_log` `ids` `enemy_name` `scene`（`rewards` 由 A-04 增加：`{'exp','pot','money','items':[...]}`）。
B 的 `open_battle`：建窗口（parent=self）、`show()`、`start()`、连 `finished` → `self.notify([])`（刷新世界屏）。**不要**阻塞等待。

## 6. 存档格式 v1（A 定义，B 不需要读）

`pc_client/mud/saves/slot{n}.json`，顶层至少含：
```json
{"version": 1, "saved_at": "…", "room_id": "fb01_02",
 "role": {…}, "bag": [{"id": "…", "count": 1}], "skills": {…},
 "quests": {…}, "extra": {…}}
```
A 可增字段；读档遇到缺 version / 损坏时 `load_slot` 返回 False 不崩。

## 7. 契约变更流程（ADR）

1. 谁要改接口 → 在 `pm2/decisions/NNN-<slug>.md` 写：背景 / 提案（旧→新）/ 影响方（A/B/QA）/ 兼容性 / 是否需双方配合。
2. `pm2/requests/REQ-<from>-<to>-<NN>.md` 通知对方与 QA（一行：要什么、卡 ID、期望完成哪一轮）。
3. QA 验收时检查契约一致性（多了/少了/改名都算不通过）；lead 确认后才生效。
4. **契约未改前，以 `pm2/CONTRACT.md` 为准**：A 按 4.x 实现，B 按 4.x 调；任何一方没做出来 = 对应卡没过；**不要**用私有字段绕过。
