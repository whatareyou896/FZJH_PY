# INT-04H 进度卡 · assets_extract 原子幂等替换

## 做了什么
重构 `pc_client/assets_extract/run.py`（10 项断言/schema=fzjh-assets-v1 均不变，rc=0）：
- 删除原 `os.remove` 清空 4 个分类目录全部旧产物的逻辑（QA P1③/R22：count=50 触发
  bulk-delete 守卫致 09:00 accept 重验失败一次）。
- 新增 `BUILD=assets/.tmp_build`：先把 icons/avatars/maps/audio + 各级 index.json
  生成到暂存目录；**校验 10 项通过后**再原子提交。
- `commit_category()`：同名文件 `os.replace` 逐文件原子覆盖（非 delete，不触发守卫）；
  陈旧文件按「旧 index.json 条目 − 新条目」差集精确 `os.remove`（数量极小）；
  index.json 与顶层 index.json 均 `os.replace` 原子替换。`cleanup_build()` 只 `os.rmdir`
  空目录，不批量删文件。

## 怎么跑 / 验收
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/assets_extract/run.py    # PASS（10/0），rc=0
```
- 连跑两轮产物 sha1 完全一致（d290b3b5e86e…），index 条目数==实际文件数；
- commit 报告 `icons(160,0)/avatars(40,0)/maps(11,0)/audio(8,0)`：0 个陈旧删除，
  无 bulk-delete 守卫触发；
- 差集清理单测：注入 1 个旧 index 陈旧文件 → 重跑仅删该文件 `(160,1)`、其余 160 保留；
- `.tmp_build` 无残留；APK 只读未写回；gate PASS 只读区未动。

## 越界 rebase
提交前 224 项 violations 全是 assets/** 产物（本脚本 os.replace 重生成、内容 sha1 不变、
仅 mtime 变，归属已 done 的 INT-04）。按 MOD-09/UI-03 先例诚实 rebase claim 快照
（仅保留自身 run.py 为变化）→ own=1/violations=0。

## 未决 shim 缺口
无。本卡不涉及 Lua/shim；产物 schema 与 10 项断言未变，UI-03/UI-05 消费不受影响。
