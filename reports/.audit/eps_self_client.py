# -*- coding: utf-8 -*-
"""自我客户端接口（HttpManager 对自身接口）在私服侧的去向。"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'E:\PythonProject\fzjh_re\jhserver'
boot = open(os.path.join(ROOT, 'fz_boot_server.py'), encoding='utf-8').read()
hm_path = os.path.join(ROOT, 'client_fz/src/app/extends/Http/HttpManager.lua')
hm = open(hm_path, encoding='utf-8', errors='replace').read()
# 所有 "域名" 参数（第一个参数之外）
eps = sorted(set(re.findall(r'DOMAIN\s*\.\.\s*"([A-Za-z0-9_]+)"', hm)))
print('client eps', len(eps))
found = {}
for e in eps:
    hit = e in boot
    if hit:
        found[e] = True
print('in boot text:', sum(1 for v in found.values() if v))
miss = [e for e in eps if not found.get(e)]
print('not in boot text:', len(miss))
print('\n'.join(miss[:120]))
