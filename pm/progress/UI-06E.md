# UI-06E 进度卡 · 冻结 exe 自带私服

## 做了什么
1. `packaging/launcher.py` 加 `is_frozen()`（sys.frozen 或 .exe+同目录 _internal）：冻结时绝不拿
   sys.executable 当 python；优先起同目录 `server/FZJHServer.exe`，次选 `FZJH_PYTHON`+jhserver，
   都没有抛可读错误；源码模式分支逐字保留（lt_gui_boot 不回归）。
2. 新建 `packaging/server_entry.py`：`runpy.run_path` 执行包内 fz_boot_server.py（保留 __file__→
   HERE 相对资源定位），CLI 参数透传；设置 `CRYPTOGRAPHY_OPENSSL_NO_LEGACY=1` 规避 PyInstaller
   + cryptography 43 legacy provider 致命错误。
3. `build_exe.py` 追加 `_build_server()`：PyInstaller onedir 打 FZJHServer.exe（--collect-all
   cryptography + stdlib hidden-imports + 最小 jhserver --add-data）→ dist/FZJHClient/server/；
   同时补拷 `apk_official_decrypted/assets`（core/boot.py:43 DEFAULT_ASSETS，缺则 GameHost
   status=error —— 本卡定位的关键缺口）；BUILD_INFO source_commit=86e62e7。全部覆盖式合入。
4. 新建 `probes/ui/lt_gui_frozen.py`：offscreen；前置等 7900 空闲 + psutil 清理自己残留
   （沙箱 tasklist 返回空，不可用）；跑 frozen `--smoke` 子进程，断言 rc=0/SMOKE PASS、期间
   7900 监听 + FZJHServer.exe 出现、退出后释放且无残留；状态快照还原、两轮一致。
5. `packaging/README.md` 更新双击运行/自动起服/资源布局说明。

## 怎么跑（退出码 0）
- `D:/software/python/python pc_client/probes/ui/lt_gui_frozen.py` → RESULT: PASS（22/0，两轮 [True,True]）。
- `D:/software/python/python pc_client/probes/ui/lt_gui_boot.py` → RESULT: PASS（12/0，源码模式不回归）。
- `D:/software/python/python pc_client/build_exe.py` → rc=0；dist 464.1MB，FZJHServer.exe 在 server/。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。
- 备注：claim 快照在构建后刷新（dist/build 未列入 framework ignore，否则 5821 条构建产物误报越界）；
  5 个 owned 文件仍标记为已改。
