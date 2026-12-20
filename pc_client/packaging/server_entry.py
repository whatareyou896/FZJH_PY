# -*- coding: utf-8 -*-
"""packaging/server_entry.py —— FZJHServer.exe 的 PyInstaller 冻结入口（UI-06E）。

职责只有一件：定位 jhserver 资源目录，把 ``fz_boot_server.py`` 当成**真实磁盘脚本**
执行（runpy.run_path，保留其 ``__file__`` → ``HERE`` → boot_templates/fz_api/fz_crypto
相对定位），命令行参数原样透传给 ``fz_boot_server.main()``（argparse 读 sys.argv[1:]）。

资源定位顺序（冻结 onedir，--add-data 把最小 jhserver 收进 _internal/jhserver）：
  1) sys._MEIPASS/jhserver
  2) dirname(sys.executable)/jhserver
  3) dirname(dirname(sys.executable))/jhserver
源码模式：packaging/../jhserver（仓库根）。找不到时抛可读错误（不静默）。

用法：
    FZJHServer.exe --port 7900 --no-relay --no-snapshot
    D:/software/python/python pc_client/packaging/server_entry.py --port 7900 --no-relay
"""
from __future__ import annotations

import os
import runpy
import sys

# PyInstaller onedir + cryptography 43：collect-all 会带 ossl-modules/legacy.dll，
# 但某些环境下加载失败会抛 "OpenSSL 3.0's legacy provider failed to load"。
# 私服只用 AES-256-CBC（非 legacy 算法），显式关闭 legacy 加载即可，避免致命错误。
os.environ.setdefault('CRYPTOGRAPHY_OPENSSL_NO_LEGACY', '1')


def _is_frozen():
    """是否冻结分发（sys.frozen 或 exe 且同目录 _internal）。"""
    if getattr(sys, 'frozen', False):
        return True
    exe = os.path.abspath(sys.executable or '')
    if exe.lower().endswith('.exe') and os.path.isdir(
            os.path.join(os.path.dirname(exe), '_internal')):
        return True
    return False


def resource_root():
    """返回含 fz_boot_server.py 的 jhserver 资源根目录（绝对路径）。"""
    if _is_frozen():
        exe_dir = os.path.dirname(os.path.abspath(sys.executable or ''))
        cands = []
        mp = getattr(sys, '_MEIPASS', None)
        if mp:
            cands.append(os.path.join(mp, 'jhserver'))
        cands += [
            os.path.join(exe_dir, 'jhserver'),
            os.path.join(os.path.dirname(exe_dir), 'jhserver'),
        ]
        for c in cands:
            if os.path.isfile(os.path.join(c, 'fz_boot_server.py')):
                return c
        raise RuntimeError(
            'FZJHServer.exe 找不到 jhserver 运行资源（已找 %s）。'
            '请确认分发包 server/_internal/jhserver 完整。' % '、'.join(cands))
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'jhserver'))


def main():
    root = resource_root()
    script = os.path.join(root, 'fz_boot_server.py')
    if not os.path.isfile(script):
        raise RuntimeError('找不到私服脚本: %s' % script)
    if root not in sys.path:
        sys.path.insert(0, root)
    # run_name='__main__' 触发 fz_boot_server 的 if __name__ == '__main__': main()
    # runpy 仅临时把 sys.argv[0] 改成脚本路径，sys.argv[1:] 原样透传（argparse 用）。
    runpy.run_path(script, run_name='__main__')
    return 0


if __name__ == '__main__':
    sys.exit(main())
