# INT-04 进度卡 · 资源解包（可选）

## 做了什么
产出 `pc_client/assets_extract/run.py`（10 项断言全 PASS）+ `pc_client/assets/` 产物。
从父目录官方 APK **只读**解包（解密目录 res/ 只有 Lua，无图片落地，故从 APK zip 取），
按用途归类 + Pillow 缩放：
- icons/ 160 张（武学 gongfu 64×64 近方形，含 shape 过滤跳过长条装饰图）
- avatars/ 40 张（SkinUI 64px）
- maps/ 11 张世界地图缩略图（MapUI 大图，长边 ≤320px）
- audio/ 8 个 mp3（单文件 ≤2MB 上限）
- index.json（顶层 schema=fzjh-assets-v1 + 4 分类索引，key/path 相对 assets，供 UI-03/UI-05 消费）
产物总体积 1.9MB（<8MB 预算）。

## 怎么跑 / 验收
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/assets_extract/run.py   # PASS，rc=0
```
断言：找到 APK（只读）／图标≥10 张 64px 近方形／头像 64px／地图≥10 张 ≤320px／
音频限量／index.json 有效／icons+maps 索引条目数==实际文件／总体积<8MB／未写回 APK。
三轮连续运行产物 sha1 完全一致（幂等）；219 个产物全部可被 Pillow 加载、0 坏图；
APK size+mtime 不变；`pm.py gate` PASS、只读区未动。
路径全部由 `__file__` 推导（ROOT/PARENT），无写死绝对路径；无 APK 时输出空索引、
UI 纯文本降级 rc=0。

## 未决 shim 缺口
无。本卡不涉及 Lua/shim；不写回 APK、不改 apk_* 只读区。
注：225 个产物文件为新卡产出（gate 已识别为无基线，正常）；入库体积由总头定 .gitignore/裁剪。
