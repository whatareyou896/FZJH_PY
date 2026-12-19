# -*- coding: utf-8 -*-
"""从 official_vs_mod_data.json 生成差异清单 Markdown。"""
import json, collections

DATA = 'E:/PythonProject/fzjh_re/reports/.audit/official_vs_mod_data.json'
OUT = 'E:/PythonProject/fzjh_re/reports/官服与私服差异清单.md'

d = json.load(open(DATA, encoding='utf-8'))


def only_rows(key):
    out = []
    for x in sorted(d[key], key=lambda z: (z['domain'], z['rel'])):
        out.append('| %s | `%s` | %d |' % (x['domain'], x['rel'], x['lines']))
    return '\n'.join(out)


def diff_rows(key, sign, limit=None):
    xs = sorted(d[key], key=lambda z: -abs(z['d_bytes']))
    if limit:
        xs = xs[:limit]
    out = []
    for x in xs:
        out.append('| %s | `%s` | %d / %d | %s%d |' % (
            x['domain'], x['rel'], x['off_lines'], x['mod_lines'], sign, abs(x['d_bytes'])))
    return '\n'.join(out)


# 按域统计
cats = collections.defaultdict(collections.Counter)
for x in d['only_off']:
    cats[x['domain']]['only_off'] += 1
for x in d['only_mod']:
    cats[x['domain']]['only_mod'] += 1
for x in d['diff_more_off']:
    cats[x['domain']]['more_off'] += 1
for x in d['diff_more_mod']:
    cats[x['domain']]['more_mod'] += 1
for x in d['diff_same_size']:
    cats[x['domain']]['same'] += 1

stat_rows = []
for k in ['A', 'B', 'C', 'D', 'E', 'F', '其他']:
    c = cats[k]
    stat_rows.append('| %s | %d | %d | %d | %d | %d |' % (
        k, c['only_off'], c['more_off'], c['only_mod'], c['more_mod'], c['same']))
stat_rows.append('| **合计** | **%d** | **%d** | **%d** | **%d** | **%d** |' % (
    len(d['only_off']), len(d['diff_more_off']), len(d['only_mod']),
    len(d['diff_more_mod']), len(d['diff_same_size'])))

md = '''# 官服 APK vs 私服 APK · 明文 Lua 差异清单

> 对比对象：
> - **官服**：`product_fangzhijianghu_guanfang_2.1.02.apk` → `fzjh_re/apk_official_decrypted/assets/`（4292 个 Lua）
> - **私服**：`fzjh12.12.apk`（改造包）→ `fzjh_re/apk_decrypted/assets/`（4307 个 Lua）
> 方法：两版 Lua 均用同一把 JHHU02 密钥解密，换行统一 LF 后逐文件比对。
> 本清单**重点标注"官服比私服多"的内容**（表 2、表 3），其余差异列于表 4、表 5 供对照。

---

## 1. 总览

| 项 | 数值 |
|---|---:|
| 官服 Lua 总数 | 4292 |
| 私服 Lua 总数 | 4307 |
| 两版共有（同路径） | 4204 |
| 官服独有 | 88 |
| 私服独有 | 103 |
| 内容不同 | 400（官服更多 59 + 私服更多 335 + 同大小不同 6） |

**按域统计**

| 域 | 官服独有 | 官服更长 | 私服独有 | 私服更长 | 同大小不同 |
|---|---:|---:|---:|---:|---:|
%s

> **核心结论（先读）**：
> 1. **官服独有的 88 个里，约 78 个是 `DebugLayer/CheckUtil/effectCheck/` 下的效果检查调试工具**，以及经脉调试器——这些是官方开发/测试用的调试面板，私服作者**主动删掉了**（对玩家无玩法影响）。
> 2. 真正"官服玩法比私服多"的内容集中在**表 3 的 59 个文件**：以 `SkillXiuLianLayer`（武学修炼面板 +155 行）、`VisitTask`（拜访任务）、`task16/17/19/20`（主线任务）、`FamilyPrestige`（家族声望）、`ActionRewardsHelper`（活动奖励）、`PingAnTown`（平安镇）、`DunDiFuLayer`（遁地符）为主——这些是**官方 2.1.02 较私服基线新增/扩充的玩法代码**。
> 3. 反过来，**私服比官服多 103 个独有文件**，主要是「招式领悟 ActiveZhaoMeditate」整套（2026-07 新增）、画影楼回收、装备重复购买校验、登录多重奖励等——这些是私服包里更新/新增的功能。
> 4. 若目标是"把官服较新的玩法同步到私服"，优先处理**表 3 的 59 个文件**，尤其是任务/武学修炼/家族活动相关；调试工具（表 2 大部分）可以跳过。

---

## 2. 官服独有文件（88 个 · 私服没有）

> 其中 `DebugLayer/CheckUtil/effectCheck/` 与 `MeridianDebug/` 下的均为官方调试面板（无玩法影响）；非 DebugLayer 路径的少数文件（如 `MeridianDebug` 外的项）才可能有实际用途，逐项见下表。

| 域 | 文件 | 行数 |
|---|---|---:|
%s

---

## 3. 官服内容更长（59 个 · 同路径但官服更多代码）

> 按字节差降序。"官服/私服"为行数，"差值"为字节差。这些是同步官服新玩法的**优先目标**。

| 域 | 文件 | 官服/私服行数 | 差值 |
|---|---|---|---:|
%s

---

## 4. 私服独有文件（103 个 · 官服没有）

> 多为私服包新增功能（招式领悟、画影楼、重复购买校验等）。

| 域 | 文件 | 行数 |
|---|---|---:|
%s

---

## 5. 私服内容更长（335 个 · 同路径但私服更多代码）

> 按字节差降序，列出前 60 个。这些通常是私服的改造/补丁逻辑。

| 域 | 文件 | 官服/私服行数 | 差值 |
|---|---|---|---:|
%s

---

## 6. 同步建议（把官服较新内容更新到私服）

1. **必做（玩法相关）**：表 3 中 `SkillXiuLianLayer`、`VisitTask`、`task16/17/19/20`、`FamilyPrestige`、`ActionRewardsHelper`、`MeridianRoleSystemImpl`、`PingAnTown`、`DunDiFuLayer` —— 这些是官方 2.1.02 扩充的玩法/任务代码。
2. **可选（活动/展示）**：表 3 中 `SkillResExchangePresenter`、`JiangHuZhenPinGePresenters`、`XiangNangMiGePresenters`、`PracticeOfSkill`、`DailyTasksActivity`、`DrinkMore` 等面板。
3. **可跳过**：表 2 中的 `EffectCheck*` / `MeridianDebug*` 等调试工具——私服作者有意移除，加回无玩法收益。
4. **注意版本配套**：官服/私服的 `BaseHttp.lua`、`Game.lua` 存在差异，同步玩法代码前先确认协议/域名口径，避免把私服的本地化改写覆盖掉。
5. **加密回包**：Lua 改完需用 `fz_crypto.py` 按 JHHU02 加密回 APK；本机无 Java 工具链，重签名需另配 JDK/apksigner。

---

## 7. 复现方法

```bash
# 1) 解密官服 APK（若已解密可跳过）
D:/software/python/python fzjh_re/tools/unpack_apk.py \\
  product_fangzhijianghu_guanfang_2.1.02.apk fzjh_re/apk_official_decrypted

# 2) 重新生成差异数据
D:/software/python/python fzjh_re/reports/.audit/gen_official_vs_mod_table.py

# 3) 重新生成本清单
D:/software/python/python fzjh_re/reports/.audit/gen_official_vs_mod_doc.py
```
''' % (
    '\n'.join(stat_rows),
    only_rows('only_off'),
    diff_rows('diff_more_off', '+'),
    only_rows('only_mod'),
    diff_rows('diff_more_mod', '-', limit=60),
)

# 在第 5 节表格后补一句完整数据指引
md = md.replace(
    '---\n\n## 6. 同步建议',
    '\n> 私服更长共 335 个，此处仅列前 60 个；完整清单见 `.audit/official_vs_mod_data.json`。\n\n---\n\n## 6. 同步建议')

open(OUT, 'w', encoding='utf-8').write(md)
print('WROTE', OUT, len(md.split('\n')), 'lines')
