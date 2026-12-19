# fzjh 更新包 vs APK 差异对照表

> 对比对象：**`更新包-25.08.28`**（301 个热更 Lua，路径 `fzjh-resources-main/更新包/更新包-25.08.28/luaTablePath/`）
> vs **APK 12.12 解密客户端**（`fzjh_re/jhserver/client_fz/`，最新基线）。
> 方法：按相对路径逐一比对，换行统一为 LF 后判"相同/差异/APK 无"；行数按 LF 统计。
> 结论先行：**更新包早于 APK 4 个月**，171/301 个文件内容有差异，14 个文件 APK 已不存在；差异以"内容缩减/逻辑回退"为主，少量为更新包独有内容。

---

## 表 1 · 总览（按游戏逻辑域分类）

| 域 | 对照主题 | 差异 | 相同 | APK 无(更新包独有) | 小计 |
|---|---|---:|---:|---:|---:|
| A | 角色与属性 | 6 | 0 | 0 | 6 |
| B | 战斗 | 27 | 12 | 0 | 39 |
| C | 武学/技能/拳脚/心神 | 11 | 15 | 1 | 27 |
| D | 经济/物品/商店 | 13 | 6 | 2 | 21 |
| E | 任务/地图/挂机 | 60 | 50 | 0 | 110 |
| F | 活动/长线 | 28 | 16 | 2 | 46 |
| — | 其他（UI/网络/基础设施） | 26 | 17 | 9 | 52 |
| **合计** | | **171** | **116** | **14** | **301** |

> 差异率 56.8%（171/301）。E（地图/任务）域文件最多且差异最大（60 个），是更新包改动最集中的区域。

---

## 表 2 · 核心逻辑文件差异（行数变化 ≥30 或 APK 无）

> "更新包 / APK"为行数；`↓` 表示更新包比 APK 少（APK 后扩充/修正），`↑` 表示更新包比 APK 多（后被删减），`APK无` 表示该 UI 文件只在更新包/本地包存在。

### A 角色与属性

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `src/app/models/role/Role.lua` | 5532 | 5585 | ↓53 | 角色核心；APK 版补入存档修复/钱包同步等后续逻辑 |
| `src/app/models/fight/FightRole.lua` | 5089 | 5539 | ↓450 | 战斗角色（属性派生），APK 大幅扩充 |
| `src/app/models/pvp1/PVPRole.lua` | 5073 | 5491 | ↓418 | PvP 角色，APK 大幅扩充 |

### B 战斗

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `res/script/newbattle/demo/skillRes.lua` | 15582 | 2083 | ↑13499 | ★ 更新包含全量新战斗技能资源表，APK 版精简为 2083 行 |
| `src/app/models/fight/Fight.lua` | 6627 | 6926 | ↓299 | 旧战斗主循环 |
| `src/app/models/pvp1/PVPFight.lua` | 5394 | 5777 | ↓383 | PvP 战斗 |
| `src/app/views/layer/FightLayer/FightLayer.lua` | 5636 | 5757 | ↓121 | 战斗 UI |
| `src/app/FightSystem/FightFormula.lua` | 1381 | 1486 | ↓105 | ★ 伤害公式，APK 版扩充（详见《战斗系统》） |
| `src/app/models/pvp1/PVPFightLayer.lua` | 4231 | 4317 | ↓86 | PvP UI |
| `src/app/FightSystem/FightSkill/HurtDegree.lua` | 866 | 904 | ↓38 | 伤害程度 |
| `src/app/FightSystem/FightSkill/HurtDegreeGroup.lua` | 165 | 216 | ↓51 | 伤害程度组 |
| `src/app/models/fight/FightConfig.lua` | 484 | 526 | ↓42 | 战斗配置 |

### C 武学/技能/拳脚/心神

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `res/script/skill/activeZhao.lua` | 3874 | 4279 | ↓405 | ★ 招式表；更新包独有 2 个雪尚功变体招式 |
| `src/app/models/skill/BaseSkill.lua` | 1354 | 1420 | ↓66 | ★ APK 版补入旧武学 `dsc` 回退修正 |
| `src/app/presenters/Skill/SkillInfo/MySelfSkillInfoPresenter.lua` | 494 | 594 | ↓100 | 技能详情面板 |
| `src/app/models/FistFootSystem/FistFootSystem.lua` | 1335 | 1412 | ↓77 | 拳脚系统 |
| `res/Layer/LianGongUI/LianGongInfoUI.lua` | 502 | 0 | APK无 | 练功信息 UI（更新包/本地包独有） |

### D 经济/物品/商店

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `src/app/models/role/Role_Item.lua` | 1968 | 1670 | ↑298 | ★ 唯一"更新包更长"的核心逻辑：含 `addGongFuBook`/`addItemCount_old` 等热更过渡函数 |
| `src/app/models/Store/Store.lua` | 1359 | 1183 | ↑176 | ★ 更新包新增 9 个藏衣阁/玄兵洞/货架刷新函数 |
| `src/app/views/layer/MapLayer/MapBagLayer.lua` | 2398 | 3168 | ↓770 | 地图背包 UI，APK 大幅扩充 |
| `src/app/views/layer/StoreLayer/YaShiLayer.lua` | 266 | 420 | ↓154 | 雅士 UI |
| `src/app/presenters/Store/StorePresenter.lua` | 288 | 438 | ↓150 | 商店 Presenter |
| `src/app/models/Currency/CurrencyUtil.lua` | 96 | 195 | ↓99 | ★ 货币工具，APK 版近翻倍 |
| `src/app/models/Store/StoreHelper.lua` | 192 | 144 | ↑48 | 商店助手（更新包更长） |
| `src/app/views/layer/MapLayer/NpcMapBagLayer.lua` | 1418 | 1453 | ↓35 | NPC 商店 UI |
| `res/Layer/MapUI/MapBagUI.lua` | 835 | 0 | APK无 | 地图背包 UI |
| `res/Layer/StoreUI/YaShiUI.lua` | 651 | 0 | APK无 | 雅士 UI |

### E 任务/地图/挂机

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `res/script/challengeMap/mapInfo.lua` | 5092 | 5748 | ↓656 | ★ 挑战副本表 134 vs 155 张；更新包独有 hdfb 节庆副本 |
| `src/app/models/ChallengeMap/result/ChallengeMapResults.lua` | 1140 | 1423 | ↓283 | 副本结果逻辑 |
| `src/app/models/map/MapHandle/Modules/CommonModule/CommonResults.lua` | 4228 | 4373 | ↓145 | 地图通用结果 |
| `src/app/models/ChallengeMap/ChallengeMapSystem.lua` | 582 | 652 | ↓70 | ★ 副本进入/领奖逻辑，APK 版扩充 |
| `src/app/models/map/MapHandle/Modules/HomelandModule/GuanJiaModule.lua` | 787 | 827 | ↓40 | 家园管家 |
| `src/app/views/layer/ShenShu/DunDiFuLayer.lua` | 230 | 139 | ↑91 | 神农/遁地符 UI（更新包更长） |

### F 活动/长线

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `src/app/views/layer/ShenBingLayer/CangYiGe.lua` | 827 | 594 | ↑233 | 藏衣阁 UI（更新包更长） |
| `src/app/models/Meridian/HiddenMeridianSystem/HiddenMeridianSystem.lua` | 1159 | 1248 | ↓89 | ★ 隐脉；APK 版补入余炁玄络 `__yuQiBuffIds` 逻辑 |
| `src/app/models/HomelandModel/DispatchTaskModel/DispatchTaskUtils.lua` | 1024 | 1122 | ↓98 | 家园派遣 |
| `src/app/models/ShenBing/XuanBingDongModel.lua` | 560 | 684 | ↓124 | 玄兵洞 |
| `src/app/models/BiGuan/BiGuanModel.lua` | 566 | 484 | ↑82 | 闭关（更新包更长） |
| `src/app/models/Action/LimitedTimeExperience.lua` | 463 | 427 | ↑36 | 限时历练（更新包更长） |
| `res/Layer/CommercialTimeUI/CommercialTimeUI.lua` | 946 | 0 | APK无 | ★ 商业化时间 UI（更新包独有活动形态） |
| `res/Layer/CommercialTimeUI/CommercialTimePrivilegeUI.lua` | 543 | 0 | APK无 | 尊享卡 UI |

### 其他（基础设施）

| 文件 | 更新包 | APK | 变化 | 说明 |
|---|---:|---:|---:|---|
| `src/app/extends/Http/HttpManager.lua` | 5837 | 6327 | ↓490 | ★ 接口封装，APK 版多约 30 个接口 |
| `src/app/views/layer/ActionLayer/ActionLayer.lua` | 1299 | 1440 | ↓141 | 活动主面板 |
| `src/app/views/layer/MainLayer.lua` | 1157 | 1072 | ↑85 | 主界面 |
| `src/app/views/layer/ControllLayer.lua` | 3147 | 3063 | ↑84 | 控制层 |
| `src/app/extends/Http/BaseHttp.lua` | 405 | 443 | ↓38 | HTTP 基类（签名校验相关） |
| `src/app/Helper.lua` | 2144 | 2177 | ↓33 | 通用工具 |
| `res/script/others/threefriends.lua` | 370 | 449 | ↓79 | 三友活动配表 |
| `res/Layer/ActionUI/CangJingGeUI.lua` | 1385 | 0 | APK无 | 藏经阁 UI |
| `res/Layer/ActionUI/DrinkMoreUI.lua` | 1113 | 0 | APK无 | 饮酒活动 UI |
| `res/Layer/SetupUI.lua` | 1741 | 0 | APK无 | 设置 UI |
| `res/Layer/Dialog/SelectNumberItemUI.lua` | 702 | 0 | APK无 | 数量选择 UI |
| `res/Layer/Dialog/DialogUI.lua` | 424 | 0 | APK无 | 对话框 UI |
| `res/Layer/ActionUI/RedeemActivityUI.lua` | 375 | 0 | APK无 | 兑换活动 UI |
| `res/Layer/StoreUI/StoreUI.lua` | 1323 | 0 | APK无 | 商店 UI |
| `res/Layer/SkillUI/MapActivePracticeUI.lua` | 946 | 0 | APK无 | 招式地图练习 UI |

---

## 表 3 · 关键配表条目数变化（键集合对比）

| 配表 | 更新包条目 | APK 条目 | 新增 | 减少 | 说明 |
|---|---:|---:|---:|---:|---|
| `res/script/skill/skill.lua` | 809 | 840 | 0 | 31 | 武学定义，APK 新增 31 门 |
| `res/script/skill/activeZhao.lua` | 9804 | 11156 | 2 | 1354 | ★ 新增 2 个雪尚功变体；APK 增 1354 条目 |
| `res/script/store/storeConfig.lua` | 67 | 70 | 0 | 3 | APK 增 `24jhwxupnpc03`/`25huiyuecyshop`/`26jxlshop` |
| `res/script/rewardScheme.lua` | 1805 | 1949 | 0 | 144 | 奖励策略，APK 增 144 个 |
| `res/script/others/weekactivity.lua` | 35 | 35 | 0 | 0 | 条目数同、内容换批（10 个 `week*` 活动窗口不同） |
| `res/script/map/mapItemAttr/Items.lua` | 7550 | 8034 | 1 | 485 | APK 增 485 个物品/属性条目 |

> `activeZhao` 新增的 2 个键：`1Xueshangunfaneigong`、`1Xueshangunfaqinggong`（雪尚功·内功/轻功变体），APK 12.12 已移除。

---

## 表 4 · 更新包独有内容（APK 已不存在，共 14 项）

| 类别 | 文件/内容 | 规模 |
|---|---|---|
| 地图 | `res/script/newmap/map/maps/fb601–fb629`（28 张） | 戈壁·鸩羽山庄、翠竹林等，APK 已移除 |
| 招式 | `activeZhao` 雪尚功变体 2 个 | 内功/轻功 |
| 副本 | `challengeMap` 的 `hdfb0301–0707`、`hdrole*/hdroom*/hditem*`、`tzfb0101–0106` | 梅山庙会/中秋等节庆副本 |
| 活动 | `activity/fistFoot/*` 6 张、`Monthlycardysgift`(20 档)、`viewingHallactivity`、`week*` 10 个 | 拳脚商店活动化、观景阁、周活动 |
| UI | `res/Layer/*` 14 个（StoreUI/ActionUI/Dialog/CommercialTimeUI 等） | 完整 UI 层，`client_fz` 未收录 |

---

## 总结口径

1. **差异方向**：整体是 **APK 12.12 在更新包基础上扩充/修正**（多数文件 APK 行数更多），仅 `Role_Item`、`Store`、`skillRes`、`CangYiGe`、`BiGuan`、`LimitedTimeExperience` 等少数文件更新包更长（后被删减/重构）。
2. **契约取值**：接口契约、配表数值**一律以 APK 12.12 为准**（私服 `fz_api` 已按此实现）。更新包/本地包仅用于**历史版本对照、查漏被删内容、定位"某图/某活动为何进不去"**。
3. **配套报告**：各域详细分析见 `角色属性系统.md`(A)、`战斗系统.md`(B)、`武学技能系统.md`(C)、`经济物品系统.md`(D)、`任务地图挂机系统.md`(E)、`活动与长线系统.md`(F)；版本差异专章见各报告末节及 `游戏逻辑总览.md §7.1`。
