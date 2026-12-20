# fzjh_tool-master 数值资产归纳（供 fzjh_re Python 重构填充）

> 归纳对象：`E:/PythonProject/fzjh_tool-master/fzjh_tool-master`（放置江湖社区公式/数值工具，约 184 MB，其中 1016 PNG / 15 GIF 为肖像与脚本素材，数值集中在下列 Python 模块与 data 目录）。
> 性质：**社区整理 + 非官方**（README 明示“以游戏内实际表现为准”）；数据版本 `2026.08.14`（`data/data_version.json`），武学系数源 `buzhidao159.netlify.app`、装备/神兵/经脉源于 BWIKI。
> 用途定位：**留待填充 fzjh_re** —— 可作纯 Python 计算器/公式层、UI 面板数据源、私服端点校验基线；与 fzjh_re 现有官方 Lua 表（`jhserver/client_fz/res/script/**`）重复的部分优先以官方表为准，工具数据只作补充/对照。

---

## 0. 总览（文件 → 数值内容 → 规模）

| 文件 | 类型 | 规模 | 数值内容 | 建议 fzjh_re 落点 |
|---|---|---|---|---|
| `formulas.py` | Python 常量+函数 | 1053 行 | 评分称号表 57 档、收菜表 8 项、全部面板/战斗/成长/神兵判定公式与常量 | `pc_client`/`jhserver` 共用纯 Python 公式模块（或 `probes` 对拍基准） |
| `character_data.py` + `character.json` | Python + JSON | 802 行 / 1 个示例档 | 角色存档字段默认值（约 80 个数值字段）、部位/武器类型枚举、示例角色（糖小萌 Lv457） | 角色存档 schema 参照 / 默认值 |
| `meridian_db.py` | Python 数据表 | 304 行 | 经脉天赋 36 条（6 组）、武器天赋 7 条、容貌分段函数 6 条、固本 8 项 | 经脉面板 / `jhserver/fz_api/meridian.py` 对照 |
| `forge_db.py` | Python 数据表 | 1047 行 | 燃料 4、锻材 12、淬炼材料 21、坯子 28、淬炼表 28×3×5、特性 28×3（含表达式）、重铸 28×7、锻打概率 6 档、锻造公式 | 神兵/锻造面板、`shenbing` 相关计算器 |
| `artifact_db.py` | Python | 286 行 | 自定义神兵状态默认值（技能 50、炉温 800、硬度/韧度 80 等）与规范化 | 神兵存档 schema / 面板默认值 |
| `equipment_db.py` + `data/equip.json` | Python + JSON | 137 行 / 992 条 | 10 部位装备表：名称/类型/武器类型/伤害力/保护力/收藏分/获取方式 | 装备图鉴/背包/商店数据 |
| `skills_db.py` + `data/skills_coef.json/.csv` | Python + JSON/CSV | 772 条 × 24 列 | 武学全系数（攻/防/招/闪/速/命/内/血/加力/招式均值/潜能转化/减伤参数） | 武学面板、战斗公式、`skill` 校验 |
| `data/skills_coef_en.json` | JSON | 657 条 × 20 字段 | 上表的英文字段子集（早期版本） | 兼容/对照 |
| `data/skills_coef_en.json` 同源 `data/site_skill.json`、`data/data_skill.json.gz` | JSON | 772 条 | 站点原始武学表：额外含 actionid、framenumber、条件（conditionType/Logic/conditonValue 1-5）、zhaoJiaDefDamageClass/Param 等 | 完整武学契约/招式条件 |
| `data/data_skillAuto.json.gz`、`data/site_skillAuto.json.gz` | GZ JSON | 459 门 / 4565 招 | 每门 1~10 级逐招数据：atk/dam/hitRate/前后摇/动画/命中部位/速度 | 战斗模型招式表（对拍 `probes/fight`） |
| `data/data_activeZhao.json.gz` | GZ JSON | 8 个子表共 ~1.9 万条 | 主动技能 7324（cd/pvpcd/cost/level/methods/effects 表达式）、效果 2471、Animation 584 等 | 主动技能/战斗特效数值 |
| `data/data_version.json` | JSON | 9 个文件名 | 版本 `2026.08.14` | 数据版本标记 |
| `data/compare_*.json/.txt`、`_check.txt`、`_tx_check.json`、`_api_sample.json`、`_avg_sample.json` | 对照 | 小 | 站点 772 vs BWIKI 657：交集 648、仅站点 108、仅 BWIKI 9 | 数据可信度备注 |
| `data/skills_names.txt`、`site_skill_names.txt` | TXT | 771 / 755 行 | 武学名清单（去重前） | 名称索引 |
| `README.md` | 文档 | ~17 KB | 公式速查（与 formulas.py 一致的表格） | 文档引用 |

> 其余目录（`portraits.py`、`scripts/`、1016 张 PNG、15 GIF）为头像/背景等 UI 素材，**不含数值**，未纳入本文。

---

## 1. 公式与常量（`formulas.py` + README）

### 1.1 固定常量表

- **`RATING_TITLES`**：**57 档**综合评价称号区间 `(lo, hi, 名称)`，从 `(1, 19, 不堪一击)` 到 `(1200, 1e9, 绝代天骄)`（1-19 / 20-29 / 30-39 … 每 10 一档，300 后区间放宽：300-329、330-349、350-369、370-389、390-399、400-429、430-449、450-469、470-499、500-524、525-549…1000-1049、1050-1099、1100-1149、1150-1199、1200+）。
- **`SHOUCAI_TASKS`**：**8 项**收菜任务 `(名称, 经验, 间隔小时)`：看守谷场 500/1、码头运货 1500/4、街边卖艺 2000/4、修缮兵器 3000/8、押送镖车 5000/12、武馆教习 6000/16、抗击外敌 8000/16、护送军机 10000/16。
- README 附带的固定数值表：武学经验三次方表（100→15001 … 1000→15000001）、完好度倍率 6 档、神兵重量 3 档、击飞参考 16.6% / 7%、福缘 0.002/点（150 前）、雅士 +15%、悟性与潜能表等（均在下述公式中）。

### 1.2 公式函数（入参 → 输出）

| 函数 | 公式要点（常量已按源码核对） |
|---|---|
| `effective_attr(先天, 后天)` | `先天 + 后天/2` |
| `effective_skill(基本功, 准备)` | `基本功/2 + 准备武功` |
| `overall_rating(攻,内,轻,招,等级)` | `(四门有效 + 等级×3) / 9`，配 `rating_title` |
| `attack_power(技能, 攻系数, 内力上限, 总经验, 有效臂力)` | `(技能×0.03×系数 + 内力上限/20 + 10 + 经验^0.4) × (1 + 0.02×有效臂力)` |
| `jiali_value(基本内功, 准备内功)` | `(基本内功/2 + 准备内功)/2` |
| `jiali_attack(加力, 加力攻系数, 技能, 有效臂力)` | `加力 × 系数 × (1 + 技能/500) × 0.5 × (1 + 0.02×有效臂力)` |
| `damage_power(加力, 加力伤系数, 武器伤害)` | `加力 × 系数 / 80 + 武器伤害` |
| `hit_power(...)` | `(技能×15×命中系数/100 + 1000 + 0.5×√经验) × (1 + 0.02×有效臂力)` |
| `dodge_power(...)` | `(有效轻功×闪避系数×0.01 + 10 + 0.2×√经验) × (1.6 + 0.01×有效身法)` |
| `defense_power(...)` | `(5×有效招架×防御系数/120 + 经验^0.4 + 10) × (1.35 + 有效身法/200)` |
| `parry_power(技能, 招架系数)` | `0.075 × 技能 × 系数` |
| `neili_cap(基本内功, 有效根臂身)` | `基本内功×10 × (2 + 0.01×有效根骨 + 0.003×有效臂力 + 0.003×有效身法)` |
| `hp_cap(...)` | 140 岁前：`((当前内力-50)(生命系数+20)/700 + 最高内力(生命系数-30)/1000)×(1+0.02×有效根骨) + 10×先天根骨 + 5(年龄-14)² + 45(年龄-14)`；140 岁后同前段 `+ 85050 + 50(年龄-140)` |
| `combat_rates(...)` | 独立概率：`闪避率 = 实际闪避/(实际闪避+招式命中)`、`招架率 = 实际招架/(实际招架+招式命中)`、`命中率 = 1 - 两者` |
| `weapon_speed_status` | 有效臂力 > 10×重量 加速；5×重量 < 臂力 ≤ 10×重量 不加不减；< 5×重量 减速 |
| `integrity_damage_range` | 完好度 0-39 → 0.1~0.3；40-60 → 0.4~0.6；61-80 → 0.6~0.8；81-99 → 0.8~1.0；100 → 1.0；101-120 → 1.0~1.1 |
| `hardness_wear` / `fist_wear` | `硬度 × ((250-对方韧度)/250) × 0.15`；拳脚 `min(9, 有效臂力/36 + 基本拳脚/1000)` |
| `weapon_disarm_chance` | 重量 ≥ 2 倍 → 约 16.6%；重于未达 2 倍 → 约 7% |
| `skill_exp_needed` / `level_from_exp` | `等级³ × 0.015 + 1` / 反算 `((经验-1)/0.015)^(1/3)` |
| `inherit_half_exp` | 传承保留一半经验（`经验/2` 并反算等级） |
| `wuxing_bonus` / `fuyuan_bonus` | `悟性/(悟性+200)×100%` / `福缘×0.002×100%`（>150 递减备注） |
| `final_damage_coef` / `clamp_coef` | `clamp(1 + 攻增量 - 防增量, 0.2, 5)`；最终闪避/招架/命中系数夹 `0.01~10` |
| `wulian_to_damage` | `武炼 / 10`（锻境满级单分支武炼约 2300 → 约 +230） |
| `practice_cap` / `research_cap` | 普通练功 ≤ 基本功+1（鲁班 +3）；研究 ≤ 已准备武学+1 |
| `acquired_from_basic` | 基本功每 10 级 +1 后天属性（`basic // 10`） |
| `shoucai_daily_estimate(hours)` | 按上表 8 项估算可领次数与总经验 |

---

## 2. 武学系数（`data/skills_coef.json` / `.csv` / `skills_coef_en.json`）

- **来源/版本**：`source=buzhidao159.netlify.app`，`fetch=skill.json.gz`，`data_version=2026.08.14`，`count=772`。
- **24 列**：武学名称、门派、准备类型、属性类型、防御系数、招架系数、闪躲系数、攻速系数、生命系数、内力系数、攻击力系数、伤害率系数、潜能转化率、命中率系数、加力攻击系数、加力伤害系数、平均前后摇之和（攻速）、招式平均命中系数、招式平均攻击系数、招式平均伤害系数、武学ID、招架防御属性、招架减伤参数、描述。
- **分类分布**：门派 50 个（江湖 209、少林 41、门派心法 25、平遥 20、天竞门 17、华山 17、拜日教 17、雪山寺 16 …）；准备类型 39 种（拳脚+招架 184、内功 104、轻功 94、招架+剑法 78、无准备 73、招架+刀法 49、招架+棍法 35、招架 23 …）；属性类型 6 种（None 399、阳性 77、混元 75、阴性 75、外功 74、无性 72）。

| 字段 | 有值条数 | 最小 | 最大 | 均值 |
|---|---|---|---|---|
| 防御系数 | 623 | 0 | 98 | 59.06 |
| 招架系数 | 623 | 0 | 100 | 57.19 |
| 闪躲系数 | 431 | 0 | 110 | 24.10 |
| 攻速系数 | 431 | 0 | 105 | 24.18 |
| 生命系数 | 485 | 0 | 102 | 23.89 |
| 内力系数 | 483 | 0 | 130 | 24.13 |
| 攻击力系数 | 615 | 0 | 100 | 59.55 |
| 伤害率系数 | 620 | 0 | 25 | 11.59 |
| 潜能转化率 | 741 | 0 | 100 | 52.52 |
| 命中率系数 | 615 | 0 | 100 | 59.07 |
| 加力攻击系数 | 716 | 0 | 45 | 9.40 |
| 加力伤害系数 | 619 | 0 | 90 | 36.82 |
| 平均前后摇之和（攻速） | 456 | 0.375 | 4.0 | 1.49 |
| 招式平均命中系数 | 434 | -0.36 | 5.0 | 0.59 |
| 招式平均攻击系数 | 456 | -1.0 | 2.855 | 0.88 |
| 招式平均伤害系数 | 455 | 0.0 | 666.6667 | 75.22 |
| 招架减伤参数 | 470 | 0.1 | 0.15 | 0.13 |

- **`_check.txt` 抽样**：一气功 攻50/加伤55、太玄经 攻82/加伤80、太玄经(NPC) 攻85/加伤42。
- **`skills_coef_en.json`**：657 条（字段名 `name/sect/prepare/attr_type/def_coef/parry_coef/dodge_coef/speed_coef/life_coef/neili_coef/atk_coef/dmg_rate_coef/potential_rate/hit_coef/jiali_atk_coef/jiali_dmg_coef/avg_swing/skill_avg_hit/skill_avg_atk/skill_avg_dmg`），有值区间与上表一致（atk_coef 10~100、jiali_dmg_coef 10~90 等；空值为 null）。
- **`data/site_skill.json`（= `data_skill.json.gz`）**：772 条按英文 key（如 `AcalanathaRule`、`AzoicHook`）索引的原始条目；除上表子集外还含：
  - `actionid`（9e7 段，最小 90000001）、`framenumber`（15~44）、`type`（1~7）、`methods`（1~11）、`sort`（0~770）、`multiEq`（0/1）、`weapontype`（0）、`wxlevel`（0~1.619）、`wxclassify`（0）；
  - 招式/效果参数：`zhaoJiaDefDamageClass`（1~9）、`zhaoJiaDefDamageParam`（0.1~0.15）、`autoZhaoAtkDamageClass`（1~9）、`powerAtkRate`（0~45，=加力攻击系数）、`powerDamRate`（0~90，=加力伤害系数）、`potEfficiency`（0~100）、`atk/def/dodge/hitRate/atkSpd/damRate/HpRate/neili/parry`；
  - 条件：`conditionType_1..5`、`Logic_1..5`、`conditonValue_1..5`（-300~800 / 20~1000 等）、`ConditionId_*`、`mcmrestrict`、`familyId/familyList`。
- **对照统计**（`compare_site_vs_bwiki.json`）：站点 772、BWIKI 657、名称精确交集 648、仅站点 108（样例：万毒蚀魄等）、仅 BWIKI 9（`compare_only_bw.txt`：五契腿法(NPC)、基本琴法、天机诀(NPC) 等）。

---

## 3. 武学招式表（`data/data_skillAuto.json.gz` / `site_skillAuto.json.gz`，340 KB×2 同内容）

- **规模**：459 门武学，**4565 条招式**（每门 1~10 级，键 `"1".."10"`）。
- **单招字段**：`id`（招序号）、`lv`（0 起，最大 10000 异常值存在）、`atk`（攻击系数）、`dam`（伤害系数）、`hitRate`（命中系数）、`dodge`、`parry`（均为 0）、`preDuration`/`aftDuration`（秒，前后摇）、`speed1`（位移倍率）、`offset1`（偏移）、`anim1`（动画名）、`hitPos1`（命中部位 chest 等）、`damageType`（刺伤 1469 / 瘀伤 1139 / 割伤 517 / 内伤 479 / 砸伤 210 / 挫伤 194 等）、`skillText`、`action`、`textColor`。
- **数值范围**：`atk` -1~5.8（均值约 0.88）、`dam` 0~1000、`hitRate` -0.6~10、`preDuration` 0~4.5、`aftDuration` 0.1~5、`speed1` 0.5~3.5、`offset1` -642~-50。

---

## 4. 主动招式 / 效果表（`data/data_activeZhao.json.gz`，561 KB）

| 子表 | 条目数 | 说明 |
|---|---|---|
| `ActiveZhao` | 7324 | 主动技能：`cd`(5~999999)、`pvpcd`(2~999999)、`cost`(1~11140)、`level`(1~4)、`methods`(1~5)、`type`（攻击 4630 / 释放 2694）、`effects`（分号分隔的 `{"效果ID",参数1,参数2,参数3}` 表达式）、`learn_*` 条件、`useDesc`/`desc` |
| `ActiveZhaoAnim` | 7304 | 主动技能动画映射 |
| `Animation` | 584 | 动画定义 |
| `Effect` | 2471 | 效果定义：`id/target/arg1..arg3/duration/effectType`（样例 `ADDCHJ1`：target 自己、duration z2、effectType 3） |
| `EffectAnim` | 27 | 效果动画表 |
| `enterEffect` | 119 | 入场效果 |
| `passiveEffect` | 242 | 被动效果 |
| `skillRelation` | 726 | 技能关联 |

样例 `AblationMoonbeam`（盈消蚀戕）：`cd=29、pvpcd=29、cost=225、level=4、methods=2、type=释放`，`effects={"MZS",0.48,2.7,0};{"ZSCheckNL",0.58,2.7,0};{"BDGJMPJ14CheckNL",0.0362,2.7,225}`，学习条件 `learn_value_1=65`。

---

## 5. 装备表（`data/equip.json`，331 KB，992 条）

- **字段**：名称、部位、类型、二级类型、武器类型、伤害力、保护力、收藏分、买入价格（字符串，多为空）、获取方式。
- **部位分布与数值上限**：

| 部位 | 条数 | 伤害力 max | 保护力 max | 收藏分 max |
|---|---|---|---|---|
| weapon | 365 | 250 | 0 | 500 |
| upper | 97 | 0 | 78 | 350 |
| pendant | 84 | 0 | 80 | 350 |
| head | 74 | 0 | 80 | 350 |
| shoes | 74 | 0 | 85 | 350 |
| lower | 66 | 0 | 76 | 350 |
| belt | 63 | 0 | 75 | 350 |
| necklace | 59 | 0 | 80 | 350 |
| ring | 57 | 0 | 85 | 360 |
| hands | 53 | 0 | 87 | 350 |

- **武器类型**（`weapon` 365 条）：sword 109、blade 78、staff 53、whip 48、hidden 43、dual 24、music 9；`类型` 列汇总：防具 627、剑 109、刀 78、棍 53、鞭 48、暗器 44、双持 24、琴 9。
- **二级类型**（前 20）：上装 97、腰坠 84、头帽 74、鞋子 74、下装 66、腰带 63、项链 59、戒指 57、手部 53、长剑 53、暗器 43、长棍 29、短剑 27、长刀 25、短刀 17、软鞭 16、长鞭 14、双刃斧 13、弯刀 13、软剑 12。
- 例：`丽人行`（暗器/hidden/伤害力 135/收藏分 200）、`一缕白发`（腰带/belt/保护力 10/收藏分 200）。

---

## 6. 经脉 / 天赋（`meridian_db.py`）

- **固本属性 8 项**（`ATTR_KEYS`）：`atk 攻击 / defense 防御 / dodge 闪避 / dmg 伤害 / protect 防护 / parry 招架 / hp 气血 / neili 内力`（`compute_bonus` 中直接累加为 `flat_*`）。
- **天赋 36 条、6 组**：武器 7、拳脚 6、散人 7、面具 6、容貌 6、后天 4。
  - 武器：剑/刀/棍/鞭/双持/乐器各 +5%、暗器 +6%（`WEAPON_TALENT`：`jianqi/daoguang/gunsao/bianchu/shuangren/mingqin=0.05`、`dianguang=0.06`）。
  - 拳脚（仅空手）：一以敌百 攻+5%、抱元守一 防+6%、妙手空空 闪避+40%、以守克攻 防护+32%、掌风凌厉 伤害+32%、手到擒来 招架+30%。
  - 散人（普通 / 散人翻倍）：血气方刚 血上限 +3%/+6%、内息磅礴 内力上限 +3%/+6%、杀意凛然 攻 +4%/+7%、金刚不坏 防 +5%/+8%、飘逸灵动 闪避 +30%/+45%、金甲护心 防护 +10%/+20%、临机制胜 招架 +30%/+45%。
  - 面具 6 项（需装备面具，固定值）：闪避 +1000、攻击 +1000、防御 +300、伤害 +150、防护 +100、招架 +500。
  - 容貌 6 项分段函数（`min(looks, 上限)` 后按段线性，封顶）：
    - 水月镜花 闪避：≤1000 → ×4；≤2000 → 4000+(x-1000)×3；之后 7000+(x-2000)×2；封顶 12000（x 上限 4500）。
    - 貌比刀剑 攻击：≤200 → ×2；≤500 → 400+(x-200)；之后 700+(x-500)×0.667；封顶 4200（x 上限 5750）。
    - 貌不可摧 防御：≤200 → ×1；≤500 → 200+(x-200)/2；之后 350+(x-500)/3；封顶 1400（x 上限 3650）。
    - 貌似利刃 伤害：≤900 → x/3；之后（源码分段见 `_looks_maosi`）；封顶 450（x 上限 1500）。
    - 姣容护体 防护：`min(300, min(looks,900)/3)`。
    - 玉容拦击 招架：≤1000 → ×3；≤2000 → 3000+(x-1000)×2；之后 5000+(x-2000)；封顶 8000（x 上限 5000）。
  - 后天 4 条：福缘 +5、后天根骨 +5、后天悟性 +5、后天身法 +5。

---

## 7. 锻造 / 神兵（`forge_db.py`）

### 7.1 基础表

- **燃料 `FUELS`（4）**：古木碳 heat 100 / cap 1200、云香碳 100/1600、无烟煤 60/2300、融铁煤 50/15000；顺序 `FUEL_ORDER` 即表序。
- **锻材 `MATERIALS`（12）**：

| id | 名称 | 熔点 melt | 熔炼上限 cap | 档 | 伤害 dmg | 重量 wt | 硬度 hard | 韧度 tough | 满熔燃料 (古木/云香/无烟/融铁) | need_skill | max_lv |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bintie | 镔铁 | 1100 | 250 | 低 | 0 | 0.0 | 0 | 0 | 3,0,0,0 | 2875 | 62 |
| jingtong | 精铜 | 1200 | 250 | 低 | 0 | -1.2 | -3 | 4 | 4,0,0,0 | 2875 | 62 |
| qingjin | 青金 | 1200 | 250 | 低 | 0 | 2.0 | 2 | 2 | 4,0,0,0 | 2875 | 62 |
| yungang | 云钢 | 1300 | 250 | 低 | 1 | 2.2 | 3 | 3 | 5,0,0,0 | 2875 | 62 |
| tiejing | 铁精 | 1700 | 350 | 中 | 6 | 3.5 | 6 | 10 | 5,4,11,1 | 2125 | 77 |
| tongjing | 铜精 | 1800 | 350 | 中 | 7 | 4.5 | 4 | 6 | 5,4,11,4 | 2125 | 77 |
| bailian | 百炼寒铁 | 1800 | 350 | 中 | 12 | 3.8 | 7 | 12 | 5,4,11,4 | 2125 | 77 |
| cimu | 磁母 | 1900 | 350 | 中 | 13 | 4.2 | 8 | 8 | 5,4,11,5 | 2125 | 77 |
| qingyun | 青云金铁 | 2200 | 500 | 高 | 14 | 3.2 | 10 | 12 | 5,4,11,41 | 1000 | 100 |
| chiri | 赤日铁 | 2300 | 500 | 高 | 14 | 3.0 | 12 | 15 | 5,4,11,45 | 1000 | 100 |
| mojin | 墨金 | 2300 | 500 | 高 | 14 | 4.5 | 8 | 8 | 5,4,11,45 | 1000 | 100 |
| hantong | 寒铜金精 | 2400 | 500 | 高 | 15 | 5.0 | 10 | 12 | 5,4,11,49 | 1000 | 100 |

- **淬炼材料 `QUENCH_MATS`（21）**：锐金、玄铁、晶竹、陨铁、锡沙、秘银、降龙木、锰钢、血龙木、古藤、绵铁、蟒筋、镜铁、磷石、黄晶、泡桐木、凤栖木、古云杉、岳髓、金晶钢、龙陨天铁（`QUENCH_SHORT` 另有单字简称）。
- **家族 → 淬材（7 组，各 3）**：剑(锐金/玄铁/晶竹)、刀(陨铁/锡沙/秘银)、棍(降龙木/锰钢/血龙木)、鞭(古藤/绵铁/蟒筋)、双持(镜铁/磷石/黄晶)、乐器(泡桐木/凤栖木/古云杉)、暗器(岳髓/金晶钢/龙陨天铁)。

### 7.2 锻打与概率

- **`HAMMER_RANGE`（5 档）**：极差 ((1,3),(1,3),(1,2))、差 ((2,4),(2,4),(2,4))、普通 ((4,8),(4,8),(3,6))、好 ((7,12),(7,12),(5,9))、极好 ((10,15),(10,15),(8,12))（依次硬度/韧度/特性随机区间；`HAMMER` 取区间中值）。
- **`HAMMER_PROB_TABLE`（按锻造结果等级 6 段，5 档概率 极差/差/普通/好/极好）**：0-49 → (60,25,10,5,0)；50-69 → (45,25,15,10,5)；70-79 → (40,20,18,12,10)；80-94 → (15,20,15,15,35)；95-99 → (10,10,15,25,40)；100 → (0,5,20,30,45)。
- `extra_from_dundi(n) = min(100, n×10)`。

### 7.3 坯子（`BLANKS` 28 种 / 7 组）与重铸（`RECAST` 28×7）

- 字段：`family, d0(伤害初值 0/5), w0(重量 4.0~32.0), h0(硬度 15~70), t0(韧度 25~60), tr0(特性初值 5~10), caps=(伤害 460, 重量 12~60, 硬度 30~200, 韧度 80~200, 特性 300)`。
- 分组：剑 5（长剑/短剑/软剑/重剑/刺剑）、刀 5（长刀/短刀/大环刀/弯刀/双刃斧）、棍 5（长棍/三节棍/战戟/狼牙棒/长枪）、鞭 5（长鞭/软鞭/九节鞭/杆子鞭/链枷）、双持 3（双环/双钩/对剑）、乐器 2（古琴/笛子）、暗器 3（锥/针/圆形）。
- **`QUENCH` 淬炼表（28 坯子 × 3 材 × 5 项）**：每项 `(增幅, 上下限)`；增幅>0 时封顶、<0 时保底（例：长剑×锐金 `(1,460),(0.033,25),(0.4,150),(-0.4,30),(1,300)`；长剑×玄铁 `(1,460),(0.02,25),(-0.4,30),(0.4,150),(1,300)`）。
- **`RECAST` 重铸（28 行 × 7 列）**：`(伤害成长, 特性成长, 重量基准, 硬度下限, 硬度上限, 韧度下限, 韧度上限)`；重铸时伤害/特性按 `cur - q×旧成长 + q×新成长` 迁移（伤害达 460 或特性达 300 时用材质上限规则另算），重量按 `新重量基准/旧重量基准` 缩放，硬度/韧度按新旧上下限线性映射。例长剑 `(1.03,1.03,25,30,150,30,150)`、短剑 `(1.26,1.28,15,25,140,25,120)`、软剑 `(1.3,1.72,15,10,30,10,90)`、长枪 `(0.91,1.15,45,45,130,30,100)`、软鞭 `(0.86,1.28,12,10,40,40,120)`。

### 7.4 特性（`TRAITS` 28 坯子 × 3 个解锁阈值 0/100/200）

每项 `(unlock, 名称, kind, expr, 描述)`；`kind` ∈ `hit/atk/dodge/dmg/wdmg/parry/combat`；`expr` 可用变量 `str/agi/con/q/hard/tough/wdmg`（q=淬炼次数）。样例：

- 长剑：0 偏锋 hit `str*37+q*21+100`；100 寒芒 atk `str*9+q*7+100`；200 剑齿 combat。
- 短剑：0 轻便 dodge `agi*11+q*6.5+50`。
- 锥形暗器：0 鹰击 hit `hard*57+tough*57+21*q+100`；针形：0 灵鸟 dodge `hard*12+tough*12+6.5*q+50`；圆形：0 骤雨 dmg `hard*0.05+tough*0.05+0.6*q+10`。
- 明器/乐器等 200 级 combat 特性：剑齿/断铁/幻韵/惜武 等（战斗效果文字，无数值表达式）。

### 7.5 锻造公式

- 炉温：`furnace_temp(start, fuels)` 按 古木→云香→无烟→融铁 顺序加温，仅当 `t ≤ fuel.cap` 时 `t += heat`。
- 满熔温度：`full_melt_temp = cap × melt / 250`（推荐燃料 `recommended_fuels` 按 800 或 1400 炉）。
- 熔炼值：`melt_value = min(cap, temp × 250 / melt)`。
- 锻炼结果：`forge_result_raw = 技能/50 + 熔炼值×3/20 + extra/20`，再夹到 `min(100, max_lv)`（等级取整；`extra` 为 敦迪等追加，`extra_from_dundi = dundi×10`）。
- 初始属性：`dmg0 = d0+mat.dmg`、`weight = max(0.1, w0+mat.wt)`、`hardness = max(1, h0+mat.hard)`、`toughness = max(1, t0+mat.tough)`、`trait0 = tr0`。
- 淬炼：每份淬材按 QUENCH 五项增幅逐次累加并夹到 bound（正向上限/负向下限），总次数上限 300；`pick_next_quench` / `simulate_to_cap` 提供最优/模拟。
- 特性面板加成：`trait_panel_bonus` 用 `expr` 代入 `str/agi/con/q/hard/tough/wdmg` 得 `atk/hit/dodge/dmg/wdmg/parry`。

### 7.6 自定义神兵（`artifact_db.py`）

- 默认值：`weapon_type` 由坯子推导、`weight 10.0、integrity 100.0、hardness 80.0、toughness 80.0、trait 0.0、quench_count 0`；`forge: skill_lv 50、furnace 800、dundi 10、extra_melt 0、hammer 极好、hammer_times 1`；`fuels` 由 `recommended_fuels(默认材, 800)` 生成；`hammer_times` 上限 5；`quench_seq` 仅允许该家族 3 种淬材。

---

## 8. 角色默认值与示例档（`character_data.py` / `character.json`）

- **默认数值字段**（`DEFAULT_CHARACTER`）：`level 1、exp 0、potential 0、age_years 14、age_months 0、zhuansheng 0、str/agi/con/int_innate 20、后天 0、looks 20、fuyuan 20、neili_cap 0、hp_cap 0、jingli 0、xinshen 0`；各基本功（fist/七武器/qing/nei/zhao/dushu）`1`；各准备武学等级 `1`；系数默认 `atk_coef 80、hit_coef 80、jiali_atk_coef 14、jiali_dmg_coef 36、dodge_coef 80、def_coef 80、parry_coef 80、life_coef 80、dmg_coef 80、protect_coef 80、weapon_dmg 0、weapon_weight 10`；Buff 增量 4 项默认 0；装备 10 部位空；经脉 `talents=[]`、8 项固本 0；`artifacts=[]`。
- **槽位/枚举**：7 种兵器（`sword/blade/staff/whip/hidden/dual/music` → 剑法/刀法/棍法/鞭法/暗器/双持/乐器），`SLOT_ORDER = fist + 7 兵器 + qing/nei/zhao/know`；`WEAPON_TYPES` 与 `BASIC_META` 的字段映射；`ATTR_KEYS=("str","agi","con","int")`。
- **示例角色 `character.json`（糖小萌）**：等级 457、经验 9,803,387、潜能 407,300、年龄 15 岁 5 月、先天 18/19/21/22、后天 41/40/40/32、容貌 46、福缘 29、内力 10,596、气血 3,990、精力 374；基本功拳 411、兵 420、轻 391、内 401、招 381、读书 325；准备：五煞神掌 151、青电紫雷 420、醉仙望月步 391、手心劫 500；系数 atk 80/hit 88/加力攻 15/加力伤 35/dodge 80/def 80/parry 80/life 86/dmg 80/protect 75；武器伤害 125、重量 10（流萤）。**仅作存档 schema 与取值样例，不是平衡基准。**

---

## 9. 数据可信度与差异备注

1. `skills_coef.json` 772 条 vs `skills_coef_en.json` 657 条：后者为旧版英文字段子集；`compare_site_vs_bwiki.json` 记站点 772 与 BWIKI 657 的交集 648、仅站点 108、仅 BWIKI 9。
2. `data/skills_names.txt` 771 行、`site_skill_names.txt` 755 行是未去重名单（同名多门派）。
3. 招式表 `dodge`/`parry` 全 0、`lv` 有 10000 异常值、部分 `atk/dam/hitRate` 为负值或空值（做导入清洗）。
4. README 自述多次改版（身法攻速、闪避/招架判定、气血公式等），数值以游戏内实际表现为准；本工具属社区推算。
5. `artifact_db.py` 的 `forge.skill_lv=50`、`furnace=800`、`dundi=10` 为 UI 默认输入，不是规则常量。

---

## 10. 建议的 fzjh_re 填充顺序（待办，未改代码）

| 优先级 | 数值资产 | 建议填充目标 | 说明 |
|---|---|---|---|
| P0 | `formulas.py`（公式+57 档称号+8 收菜） | `pc_client` / `jhserver` 共用纯 Python `formulas.py`（或 `pc_client/core/formulas.py`）；配 `probes` 对拍 | fzjh_re 目前能力分散在原版 Lua 模型里；纯 Python 公式层可直接给面板/接口/测试用 |
| P0 | `skills_coef.json`（772 条） | `jhserver/data/content/skills.json` 或新 `fz_api` 只读表 | 武学面板/技能校验；与 `jhserver/client_fz/res/script/skill` 官方表核对后再入库 |
| P1 | `equip.json`（992 条） | `jhserver/data/content/equip.json` / 装备图鉴 `pc_client/ui/panels` | 装备/商店/背包展示与保护力计算 |
| P1 | `meridian_db.py`（36 天赋+分段函数） | `pc_client` 经脉面板 / `jhserver/fz_api/meridian.py` 对照 | 固本 8 项与容貌分段函数是纯数值，可直接搬运 |
| P1 | `forge_db.py` + `artifact_db.py` | 神兵/锻造面板、`shenbing` 计算器 | 燃料/锻材/坯子/淬炼/特性/重铸/概率表完整，补齐神兵 UI 计算 |
| P2 | `data_skillAuto.json.gz`（4565 招）与 `data_activeZhao.json.gz`（7324 主动技） | 战斗对拍基准（`probes/fight`） | 体积较大（各 ~340~560 KB），按需抽样或整包入库 |
| P2 | `site_skill.json` 条件/触发字段 | 主动技能条件校验 | 与 `skills_coef.json` 一一对应，可作扩展列 |

> 约束提醒：fzjh_re 现以官方解密 Lua 表（`jhserver/client_fz/res/script/**`、`apk_official_decrypted/**`）为准；本工具数值作为**补全/校验/计算器**用途填充，涉及平衡与掉落的数值不要直接覆盖官方表。
