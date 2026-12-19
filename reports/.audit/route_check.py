# -*- coding: utf-8 -*-
"""检查 fz_api 声明的接口在模块 handle 中是否有可达分支（结尾/兜底）。"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'E:\PythonProject\fzjh_re\jhserver'
sys.path.insert(0, ROOT)
import fz_api  # noqa: E402

mods = fz_api.load_modules()
for m in mods:
    t = open(m.__file__, encoding='utf-8', errors='replace').read()
    eps = list(m.ENDPOINTS)
    miss = [e for e in eps if e not in t]
    # 统计每模块的 'return ctx.' 数量
    nret = len(re.findall(r'ctx\.(ok|fail)\(', t))
    print('%-24s eps=%-4d 未在源码文本出现=%-3d ctx.ok/fail=%d' % (
        getattr(m, 'NAME', '?'), len(eps), len(miss), nret))
    for e in miss:
        print('     -', e)
