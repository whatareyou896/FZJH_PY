# INT-04H · INT-04 热修：assets_extract 幂等不再清空分类目录（原子替换）

- 波次：W5　估时：0.3 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/assets_extract/run.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- assets_extract/run.py:168-173 删除先 os.remove 清空 icons/avatars/maps/audio 全部旧文件的逻辑；改为生成到临时目录后 os.replace/逐文件覆盖同名（多余旧文件按明确清单清理，不批量删）
- 重复运行产物 sha1 一致（幂等）；APK 只读；10 项断言保持 PASS

## 验收

- pc_client/assets_extract/run.py rc=0，10 项 PASS
- 连跑 2 轮产物 sha1 一致、index.json 条目数==实际文件数
- 不出现整目录批量删除（审计 bulk-delete 守卫不再触发）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/assets_extract/run.py`

## 给这个 agent 的指令

审计报告 pm/audit/2026-12-20_0919.md P1③：pc_client/assets_extract/run.py:158-173 每次先遍历删除 4 个分类目录内全部旧产物（os.remove，50+ 文件）再重新生成——被环境 bulk-delete 守卫拦截导致 09:00 accept 重验失败一次。改成：先把新产物生成到临时目录（如 pc_client/assets/.tmp_build），校验通过后用 os.replace 逐文件原子替换/覆盖同名；陈旧文件按「旧 index.json 条目差集」精确清理，绝不 listdir+全删。不改产物 schema/10 项断言；APK 只读；路径仍由 __file__ 推导。自检 D:/software/python/python pc_client/assets_extract/run.py（rc=0），连跑两轮产物 sha1 一致。

## 总头检视备注

- 2026-12-20 10:15 总头依据 QA 审计 P1③ 开卡（R22）。

## 收尾（照做）

1. `python pm/pm.py claim INT-04H --agent <你的名字>`
2. 写 `pm/progress/INT-04H.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-04H`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
