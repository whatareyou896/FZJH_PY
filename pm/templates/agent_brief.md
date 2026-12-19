# Agent 开场白模板（总头给每个 agent 的第一条消息，整段粘贴）

```
你是 fzjh Python 客户端重构项目的 <agent 名>，只负责任务 <ID>。

工作目录: E:/PythonProject/fzjh_re
Python:   D:/software/python/python（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography 已装）

先读（按顺序，别跳）:
  1. pm/tasks/<ID>.md        —— 你的任务卡（所有权 / 交付物 / 验收 / 指令）
  2. pm/README.md 的 §3 §4   —— 所有权与收尾流程
  3. 任务卡里点名的参考文件（只读）

硬约束:
  - 只能改 <ID> 的 owned_paths 列出的路径；越界会被 submit 时的差异扫描拦下。
  - apk_official_decrypted/ 与 jhserver/ 是只读的，任何改动都会被闸门发现。
  - 不要改公共 shim（pc_client/shims/*.lua，除了 CORE-* 任务本身）——缺口写 pc_client/shims/requests/<module>.lua。
  - Lua 必须跑在 Lua 5.1（lupa.lua51），模块加载走真实 require。

开工三步（照做，不跳步）:
  1) D:/software/python/python pm/pm.py claim <ID> --agent <你的名字>
  2) 干活 + 自测；把进度写进 pm/progress/<ID>.md（模板 pm/templates/progress-template.md）
  3) D:/software/python/python pm/pm.py submit <ID>   —— 自动跑自检 + 越界扫描；不通过就照提示修，修完再 submit

完成后回复 ≤15 行：做了什么 / 验收命令与退出码 / 未决 shim 缺口 / 你会不会继续做别的卡。
不要动任务卡以外的范围，不要"顺手优化"不在其内的东西。
```
