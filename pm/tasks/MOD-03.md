# MOD-03 · 经脉 / 神兵 / 拳脚 / 自创武学 / 领悟

- 波次：W3　估时：7 人日　可选：False
- 依赖：CORE-02, CORE-04, MOD-01
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/meridian/**`
- `pc_client/shims/requests/mod_meridian.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 经脉冲穴/加点/flags
- 神兵打造与属性加成（是否进入 getFinalAttr buff 链）
- 自创武学招式表生成
- 拳脚天赋（FistFootSystem）
- 领悟(insight)

## 验收

- 5 个子系统各 >=3 条断言
- 神兵/经脉加成能在 final_attr 中观测到（或明确记录不进属性链）
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/meridian/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做经脉/神兵/拳脚/自创/领悟模块探针：范围 apk_official_decrypted/assets/src/app/models/Meridian/(7.5k行,60文件)、ShenBing/(6.1k,15)、SelfCreatedSkillSystem/(5.1k,24)、FistFootSystem/(2.3k,11)、presenters/Meridian/(3.1k)、presenters/selfCreatedSkill/(4.1k)、insight。参考 jhserver/fz_api/meridian.py、shenbing.py、fist_liangong.py、fist_main.py、insight.py 里标注的接口契约（★注释有客户端行号）。目标 headless 验证每个系统的核心操作并断言。缺的公共 shim 写 pc_client/shims/requests/mod_meridian.lua。验收 pc_client/probes/meridian/run.py 退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-03 --agent <你的名字>`
2. 写 `pm/progress/MOD-03.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-03`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-03`
