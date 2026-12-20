# fzjh_tool-master ↔ fzjh_re 官方表 冲突清单

> 对照基准：`E:/PythonProject/fzjh_re/jhserver/client_fz/res/script/**`（官方解密 Lua 表，fzjh_re 的权威数据源）。
> 对照对象：`E:/PythonProject/fzjh_tool-master/fzjh_tool-master/data/**` 与 Python 数据模块。
> 结论：工具数据大部分是官方表的子集/较早快照（共有部分几乎逐值一致）；**真正需要按官方修正的冲突集中在 神兵初始属性 / 淬炼 / 特性映射 / 经脉印记 2 个值 / 装备 18 个值 / activeZhao 旧快照**。明细见本目录 `01..14*.csv`（UTF-8-SIG，Excel 可直接开）。

## 0. 冲突总表（按严重度排序）

| 优先级 | 数据集 | 官方表 | 工具表 | 冲突性质 | 规模 | 明细文件 |
|---|---|---|---|---|---|---|
| P0 | 神兵·坯子初始属性 | `others/godweapon/itemOfFurnaceInfo.lua`（348 条，28 坯子×12 材=336 + 12 特殊） | `forge_db.BLANKS + MATERIALS + init_stats` | **模型不一致**：官方是逐 (坯子×材料) 显式值；工具是「坯子基准 + 材料增量」估算 | 336/336 组合，**5 个字段全部不同**（伤害/重量/硬度/韧度/特性各 336） | `10_forge_init_stats_diff.csv` |
| P0 | 神兵·淬炼 | `others/godweapon/cuiLianOfWepon.lua`（84 条 = 28×3 材） | `forge_db.QUENCH`（28×3×5 项） | 同构，个别数值抄错/串行 | 420 项中 **17 项不同**（笛子 14、弯刀 1、狼牙棒 1、锥形暗器 1、针形暗器 1） | `11_forge_quench_diff.csv` |
| P0 | 主动技能 | `skill/activeZhao.lua`（8 子表） | `data/data_activeZhao.json.gz` | **工具是旧快照**：官方明显更新更多条目；共有条目中 184+2+10 条实值不同 | 缺 1705 条（ActiveZhao 795 / Anim 826 / Effect 63 / passiveEffect 11 / Animation 5 / skillRelation 5）；值不同 903 个字段 | `04_activezhao_missing_in_tool.csv`、`05_activezhao_field_diff.csv` |
| P1 | 经脉·印记（天赋） | `meridian/meridianImprinting.lua`（95 条） | `meridian_db.TALENTS`（36 条精选） | 同名 35 条里 33 一致；2 条数值冲突 + 1 条工具独有；6 条容貌为社区估算 | 冲突 3 条（2 值 + 1 缺） | `09_meridian_talent_compare.csv` |
| P1 | 装备 | `map/mapItemAttr/equipment.lua`（1525 条） | `data/equip.json`（992 条，名称匹配 908） | 量差（缺 580 官方装备、工具独有 84 条）+ 匹配行 18 处数值不同 | 保护力 3、伤害力 9、收藏分/武藏评分 6 | `06_equip_tool_only.csv`、`07_equip_official_only.csv`、`08_equip_field_diff.csv` |
| P1 | 神兵·特性 | `others/godweapon/weaponSpecials.lua`（84 条 = 28×3） | `forge_db.TRAITS`（28×3） | 名称/解锁一致；kind 映射与公式丢失 | 6 条 `DAMAGE`→工具 `wdmg` 不一致；33 条官方带数值公式被工具当 combat 丢弃 expr | `12_forge_traits_diff.csv`、`13_forge_traits_dropped_formula.csv` |
| P2 | 武学主表 | `skill/skill.lua`（774 条） | `data/skills_coef.json` / `site_skill.json`（772 条） | 共有 772 条 24 列**逐值一致**；仅工具缺 2 条官方条目（另有 1 条字段类型为字符串） | 缺 2 条 | `01_skills_official_only.csv`、`02_skills_field_diff.csv`（0 行） |
| P2 | 武学招式 | `skill/skillAuto.lua`（461 门 / 4583 招） | `data/data_skillAuto.json.gz`（459 门 / 4565 招） | 共有 459 门 **0 字段差异**；仅缺官方 2 门（18 招） | 缺 2 门 / 18 招 | `03_skillauto_official_only.csv` |
| — | 燃料 | `others/godweapon/temperatureItems.lua`（4 条有温度） | `forge_db.FUELS`（4 条） | **一致**（热量 100/100/60/50，适用上限 1200/1600/2300/15000） | 0 | — |

> 无官方表可对（属社区推算，不算冲突，填充时单独标注来源）：`formulas.py` 全部公式 + 57 档称号 + 8 项收菜；`forge_db` 的锻打概率 `HAMMER_PROB_TABLE`、重铸 `RECAST`、`HAMMER_RANGE`；`artifact_db.py`；`character_data.py` 默认值；`meridian_db` 固本 8 项（`ATTR_KEYS`）。
> 官方有、工具无（仅覆盖缺口，非冲突）：官方印记额外 60 条（`14_meridian_official_only.csv`）；`neiLiToTemperatureConfig.lua` 6 条内力加温（3000/5000/8000/10000/12000/16000 分档，增温 40~10）。

---

## 1. 神兵·坯子初始属性（P0，必须重填）

- **官方**：`jhserver/client_fz/res/script/others/godweapon/itemOfFurnaceInfo.lua`，每条含 `forgingid / forgingweapon / Forgingdamage / Forgingweight / Forginghardness / Forgingtoughness / Forgingcharacteristics / ronglianmax / itemid / forginglevel / type`。
- **工具**：`forge_db.BLANKS`（28 坯子 `d0/w0/h0/t0/tr0`）+ `forge_db.MATERIALS`（12 锻材 `dmg/wt/hard/tough/cap`）+ `init_stats()` 相加。
- **冲突**：336 个 (坯子×材料) 组合，**伤害、重量、硬度、韧度、特性 5 项 336/336 全部与官方不符**；只有 `cap == ronglianmax` 一致。工具的「基准+增量」模型不成立，不能拿来算初始属性。
- **例**：
  - 长剑/镔铁：工具 伤害5 / 重16 / 硬45 / 韧45 / 特性5；官方 2 / 15 / 45 / 45 / 10。
  - 三节棍/镔铁：工具 5 / 14 / 45 / 45 / 5；官方 2 / 15 / 30 / 30 / 42。
  - 三节棍/百炼寒铁：工具 17 / 17.8 / 52 / 57 / 5；官方 12 / 18 / 36 / 35 / 56。
- **改法**：`10_forge_init_stats_diff.csv` 共 336 行（列：坯子/材料/itemid/forgingid + 工具·官方 5 对值 + cap 对照）。直接按 `forgingweapon`（中文名）→ 工具 `BLANKS` 键、`itemid`→材料键（映射见下）替换 `init_stats` 或落成 `forge_initial_stats[(blank, material)]` 表。

| 官方 itemid | 材料 | 工具 key | | 官方 itemid | 材料 | 工具 key |
|---|---|---|---|---|---|---|
| duanzaocailiao2 | 镔铁 | bintie | | duanzaocailiao7 | 百炼寒铁 | bailian |
| duanzaocailiao1 | 精铜 | jingtong | | duanzaocailiao22 | 磁母 | cimu |
| duanzaocailiao5 | 青金 | qingjin | | duanzaocailiao12 | 青云金铁 | qingyun |
| duanzaocailiao11 | 云钢 | yungang | | duanzaocailiao13 | 赤日铁 | chiri |
| duanzaocailiao9 | 铁精 | tiejing | | duanzaocailiao15 | 墨金 | mojin |
| duanzaocailiao8 | 铜精 | tongjing | | duanzaocailiao17 | 寒铜金精 | hantong |

（官方 348 = 336 常规 + 12 条 `tie102/tie103/tie104` 特殊条目，特殊条目工具无对应，需一并收录。）

---

## 2. 神兵·淬炼（P0/P1，17 项修正）

- **官方** `cuiLianOfWepon.lua`：84 条，每条 5 个公式字段 `cuilianHurt / cuilianweight / Cuilianhardness / cuilianTenacity / cuilianspecial`（如 `math.min( 0.4, math.max(0, 150-hardness))`）。
- **工具** `forge_db.QUENCH`：28 坯子 × 3 淬材 × 5 项 `(增幅, 上下限)`；420 项中 403 项一致（含家族/淬材对应关系：`cuiliancailiao1..3`=剑、4..6=刀、7..9=棍、10..12=鞭、13..15=双持、16..18=乐器、19..21=暗器，顺序同 `FAMILY_QUENCH`）。
- **17 项不同**（明细 `11_forge_quench_diff.csv`）：
  - **弯刀**×秘银 `tough` 下限：工具 -0.15/40 → 官方 -0.15/20（`math.max(-0.15, math.min(0, 20-Tenacity))`）
  - **狼牙棒**×降龙木 `weight` 增幅：工具 0.025 → 官方 **0.25**（`math.min( 0.25, math.max(0, 60-weight))`）
  - **锥形暗器**×金晶钢 `dmg` 增幅：工具 1.28 → 官方 **1.16**
  - **针形暗器**×金晶钢 `dmg` 增幅：工具 1.29 → 官方 **1.17**
  - **笛子** × 3 材（泡桐/凤栖/古云杉）共 14 项：工具整组数值像是错抄（例如 泡桐 dmg 1.1→官方 0.95、wt 0.04→0.033、hard 0.25/95→0.15/85、tough -0.1/15→-0.11/20；凤栖/古云杉同理，逐项见 CSV）。
- **改法**：按 `11_forge_quench_diff.csv` 的「工具增幅/上下限 → 官方增幅/上下限」直接改 `forge_db.QUENCH`。或更彻底：仿官方公式生成（`min(g, max(0, bound-cur))` / `max(-g, min(0, bound-cur))` 语义）。

---

## 3. 主动技能 activeZhao（P0，整表建议用官方重建）

官方 `skill/activeZhao.lua` vs 工具 `data/data_activeZhao.json.gz`：

| 子表 | 官方 | 工具 | 工具缺（官方独有） | 工具多 | 共有条目值不同 |
|---|---|---|---|---|---|
| `ActiveZhao` | 8119 | 7324 | **795** | 0 | **184** |
| `ActiveZhaoAnim` | 8130 | 7304 | **826** | 0 | 0 |
| `Animation` | 589 | 584 | 5 | 0 | 2（duration：Wqgneigong2 24 vs 21、Wqgjineng1 42 vs 33） |
| `Effect` | 2534 | 2471 | **63** | 0 | 10 |
| `EffectAnim` | 27 | 27 | 0 | 0 | 0 |
| `enterEffect` | 119 | 119 | 0 | 0 | 0 |
| `passiveEffect` | 253 | 242 | 11 | 0 | 0 |
| `skillRelation` | 731 | 726 | 5 | 0 | 0 |

- 共有不同里最集中的字段（ActiveZhao 888 个字段差异）：`cd` 118、`pvpcd` 118、`desc` 110、`learn_value_1/use_*` 各 74、`effects` 66、`use_id_3` 26。
- 典型样例：`MindGuardCenter4` effects 第三/四参不同（官方 `{"ZJS",0.66,4.2,0};{"QZJ",1,1.…}` vs 工具 `{"ZJS",0.66,4.9,0}`）；`ResonantBlade8` `cd` 官方 29 vs 工具 11。
- **改法**：`04_activezhao_missing_in_tool.csv`（1705 行：子表,key,名称,type,cd,cost,level）先补缺；`05_activezhao_field_diff.csv`（903 行：子表,key,字段,官方值,工具值）逐字段改；更省事是直接从 `skill/activeZhao.lua` 重新导出 json.gz 覆盖工具快照。

---

## 4. 经脉·印记（天赋）（P1，3 条冲突）

官方 `meridian/meridianImprinting.lua`（Sheet1，95 条）vs 工具 `meridian_db.TALENTS`（36 条）：

| 工具 id | 名称 | 工具描述 | 官方 value | 判定 |
|---|---|---|---|---|
| `yishou` | 以守克攻 | 空手时面板防护 **+32%** | **0.15**（+15%） | ❌ 数值冲突，改为 0.15 |
| `zhangfeng` | 掌风凌厉 | 空手时面板伤害 **+32%** | **0.25**（+25%） | ❌ 数值冲突，改为 0.25 |
| `mingqin` | 鸣琴而治 | 持乐器时面板攻击 +5% | 官方无同名条目 | ⚠️ 工具独有（官方表中无此印记，建议删或按官方口径降级） |

- 其余 33 条同名一致（武器 6 条 5%~6%、拳脚其余 4 条、散人 7 条 `0.03;0.06` 等、面具 6 条、后天 4 条）。
- **待核对 6 条（容貌类）**：官方仅给 `value=1`（占位），只有 `玉容拦击` 给公式串 `8000|1@1000@3#1001@2000@2#2001@9999999@1`（=上限 8000；1-1000 段 ×3、1001-2000 段 ×2、2001+ 段 ×1）；工具 6 条分段函数（水月镜花/貌比刀剑/貌不可摧/貌似利刃/姣容护体/玉容拦击）无法用该表逐值验证，需对游戏代码/实测。
- 官方另有 **60 条**印记工具未收录（`14_meridian_official_only.csv`），属覆盖缺口。
- **改法**：`09_meridian_talent_compare.csv`（36 行，含每行状态/官方值/说明）。

---

## 5. 装备（P1，18 处值冲突 + 884 条量差）

官方 `map/mapItemAttr/equipment.lua` 字段：`id/name/type/bType/damage/protect/wuzang/shoucang/buyPrice/...`；工具 `data/equip.json` 字段：`名称/部位/类型/二级类型/武器类型/伤害力/保护力/收藏分/买入价格/获取方式`。
**字段口径**：官方 `protect`→工具「保护力」，官方 `damage`→工具「伤害力」，官方 `wuzang`→工具「收藏分」（官方 `shoucang` 是 0/1 标记，**不是**收藏分）。

- 官方 1525 条，工具 992 条；按清理颜色码后的名称匹配 **908** 条；工具独有 **84** 条（`06_equip_tool_only.csv`）；官方独有 **580** 条（`07_equip_official_only.csv`）。
- 匹配行中 **18 处值不同**（`08_equip_field_diff.csv`）：

| 名称 | 部位 | 字段 | 工具值 | 官方值 | 官方 ID |
|---|---|---|---|---|---|
| 兽皮护腰 | belt | 保护力 | 40 | 36 | smeq0005tm |
| 粗布长裤 | lower | 保护力 | 35 | 4 | ku100 |
| 芒鞋 | shoes | 保护力 | 48 | 36 | smeq0009sl |
| 云剑 | weapon | 伤害力 | 80 | 120 | cgbossweapon5 |
| 板斧 | weapon | 伤害力 | 14 | 45 | ChallengewuqiA0206 |
| 梅花袖箭 | weapon | 伤害力 | 130 | 150 | cgbossweapon12 |
| 残雪 | weapon | 伤害力 | 124 | 65 | anqi112 |
| 洛迦 | weapon | 伤害力 | 80 | 120 | cgbossweapon10 |
| 皮鞭 | weapon | 伤害力 | 6 | 9 | bian101 |
| 短刀 | weapon | 伤害力 | 6 | 40 | ChallengewuqiA0105 |
| 碎颅 | weapon | 伤害力 | 80 | 120 | cgbossweapon6 |
| 细剑 | weapon | 伤害力 | 15 | 50 | ChallengewuqiA0303 |
| 残雪 | weapon | 收藏分(武藏评分) | 120 | 140 | anqi112 |
| 粗布长裤 / 云剑 / 梅花袖箭 / 洛迦 / 碎颅 | — | 收藏分 | 120 或 200 | 官方无 wuzang | ku100 / cgbossweapon5/12/10/6 |

> 口径提醒：① 官方 `equipment.lua` 存在同名多条（如 `板斧`、`云剑` 等），CSV 按 `type/bType` 匹配取首条，若同名多条请按官方 id 人工复核；② 工具「收藏分」对应官方 `wuzang`（武藏评分），官方 `shoucang` 是 0/1 标记别拿错。③ 工具 992 条中的 84 条在官方 1525 表中找不到同名（旧版/已删素材，如 姬跖裤、悔悟腰带、新竹…），以官方 1525 条为准重建最稳，工具「获取方式」列可作补充保留。

---

## 6. 神兵·特性（P1，kind 映射 + 33 条公式被丢）

官方 `others/godweapon/weaponSpecials.lua`（84 条 = 28 坯子×3，`specialget` 0/100/200）vs 工具 `forge_db.TRAITS`：

- 名称、解锁阈值、`formula` 表达式（`math.floor(currStr*37+21*CN+100)` ↔ `str*37+q*21+100`）基本一致；差异两类：
  1. **DAMAGE 类映射不一致（6 条）**：官方 `specialnumber=DAMAGE`，工具 6 条标成 `wdmg`（重剑·无锋、长刀·重伤、长棍·力沉、三节棍·断脊、长枪·捅刺、古琴·万籁），另 2 条同样 `DAMAGE` 却标成 `dmg`（双钩·摄魄、圆形暗器·骤雨）。应统一按官方 `specialnumber` 映射（`DAMAGE`→伤害）。→ `12_forge_traits_diff.csv`
  2. **33 条官方带数值公式被工具丢弃**：官方 `conditiontype=2/3` 的战斗类特性带 `formula`（如 `(CN+100)/1000`、`(CN+currDex*2)/1600`），工具统一置 `kind=combat, expr=''`（58 条 combat 中 33 条有非平凡公式）。需按官方补齐公式与 `specialnumber` 编码（CXLX2/GJJSB2/FYJSB2…）。→ `13_forge_traits_dropped_formula.csv`
  3. 3 条 `DDDF1`（惜武，三暗器 200 解锁，formula=1）工具标 combat 属非数值效果，可保留。
- **改法**：以官方 `weaponSpecials.lua` 为准重建 `TRAITS`：`kind` 取 `specialnumber`（HIT/ATK/DODGE/DAMAGE/PARRY 为面板项，其余为战斗效果编码 + formula）。

---

## 7. 武学主表 / 招式（P2，仅补缺）

- **武学 `skill.lua`**：774 条；工具 `site_skill.json` / `skills_coef.json` 772 条；共有 772 条**所有可比字段完全一致**（0 差异）；工具缺 2 条：`chronStartlString`、`inchGleamStrid`（`01_skills_official_only.csv`）。另 1 条类型注意：`closeShaveMagic(天幸承仙术)` 官方 `def/parry` 为字符串 `"70"`，工具为数字 `70`（数值相同，非冲突）。
- **招式 `skillAuto.lua`**：官方 461 门 / 4583 招，工具 459 门 / 4565 招；共有 459 门 0 字段差异；工具缺同上 2 门（18 招，`03_skillauto_official_only.csv`）。
- **改法**：把 2 条 skill 与 18 招从官方表补进 `site_skill.json` / `skills_coef.json` / `data_skillAuto.json.gz`（或标注「工具快照 772 条，官方 774 条，缺 2 条」）。

---

## 8. 复核方法（可重跑）

```text
官方表根：E:/PythonProject/fzjh_re/jhserver/client_fz/res/script
关键官方文件：
  skill/skill.lua, skill/skillAuto.lua, skill/activeZhao.lua
  map/mapItemAttr/equipment.lua
  meridian/meridianImprinting.lua
  others/godweapon/itemOfFurnaceInfo.lua, cuiLianOfWepon.lua,
  weaponSpecials.lua, itemOfFurnaceWeaponType.lua, temperatureItems.lua
工具根：E:/PythonProject/fzjh_tool-master/fzjh_tool-master
```

| 文件 | 内容 | 行数 |
|---|---|---|
| `01_skills_official_only.csv` | 官方 skill.lua 有、工具无 | 2 |
| `02_skills_field_diff.csv` | 共有武学字段数值差异 | 0 |
| `03_skillauto_official_only.csv` | 官方 skillAuto 有、工具无（含招式数） | 2 |
| `04_activezhao_missing_in_tool.csv` | activeZhao 各子表官方独有条目 | 1705 |
| `05_activezhao_field_diff.csv` | activeZhao 共有条目字段级差异 | 903 |
| `06_equip_tool_only.csv` | 工具装备在官方 equipment.lua 无同名 | 84 |
| `07_equip_official_only.csv` | 官方装备工具未收录 | 580 |
| `08_equip_field_diff.csv` | 装备匹配行数值差异（保护/伤害/收藏分↔wuzang） | 18 |
| `09_meridian_talent_compare.csv` | 36 天赋与官方印记对照（含状态） | 36 |
| `10_forge_init_stats_diff.csv` | 336 组合坯子初始属性（工具 vs 官方） | 336 |
| `11_forge_quench_diff.csv` | 淬炼公式差异 | 17 |
| `12_forge_traits_diff.csv` | 特性 DAMAGE kind 映射差异 | 6 |
| `13_forge_traits_dropped_formula.csv` | 特性战斗公式被工具丢弃 | 33 |
| `14_meridian_official_only.csv` | 官方印记工具未收录 | 60 |
