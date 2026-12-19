# MOD-02 · 武学 / 技能（headless）

- 波次：W1　估时：4.5 人日　可选：False
- 依赖：CORE-02, CORE-04
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/skill/**`
- `pc_client/shims/requests/mod_skill.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 技能升级/经验/上限（含角色等级上限联动）
- 准备位（skillPrepare）切换/校验
- 运功/练功/突破（SkillBreakThrough）
- 自创武学入口对接

## 验收

- 技能经验曲线 3 例、准备位切换 2 例、突破材料扣减 1 例断言
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/skill/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做武学/技能模块探针：范围 apk_official_decrypted/assets/src/app/models/skill/(11.6k行,51文件)、presenters/Skill/(5.9k,39文件)、models/ActiveSkillPrepare、ActiveSkillPractice、SkillBreakThrough、models/skill 下 Role_Skill 相关逻辑（原版 Role_Skill.lua 1126行）。参考 fzjh_re/reports/武学技能系统.md 的公式。目标 headless 验证：getLv/getExp 曲线、技能上限受角色等级限制、skillPrepare 6 个准备位(quanjiao1 等)的校验与切换、突破消耗。缺的公共 shim 写 pc_client/shims/requests/mod_skill.lua。验收 pc_client/probes/skill/run.py 退出码 0，并输出每组断言 PASS。

## 收尾（照做）

1. `python pm/pm.py claim MOD-02 --agent <你的名字>`
2. 写 `pm/progress/MOD-02.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-02`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-02`
