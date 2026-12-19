# 进度卡 · CORE-00I · require 后缀兼容热修

- agent: core　状态: 完成

## 做了什么
- 00_env.lua 末尾包装全局 require：以 .lua 结尾的模块名剥掉后缀重试，失败回退原行为。
- 修复 script.book.literary.lua / script.exam.exam.lua / script.others.* 等 ~30 个 res/script 模块无法 require。

## 怎么跑
- `D:/software/python/python pc_client/role_host.py` → 与基线一致 9/9。
- `probes/cc/run.py --full` → 全量 780/846 models 可 require（之前 48/60 抽样）。

## 未决
- 无。
