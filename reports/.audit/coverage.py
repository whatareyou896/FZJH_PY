# -*- coding: utf-8 -*-
"""统计客户端 HttpManager 接口 → 私服(api/boot) 覆盖情况。"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'E:\PythonProject\fzjh_re\jhserver'
OUT = r'E:\PythonProject\fzjh_re\reports\.audit'
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, ROOT)
import fz_api  # noqa: E402

mods = fz_api.load_modules()
api_eps = set()
for m in mods:
    api_eps.update(m.ENDPOINTS)
boot = open(os.path.join(ROOT, 'fz_boot_server.py'), encoding='utf-8').read()
boot_eps = set(re.findall(r"endswith\('(/api/[^']+)'\)", boot))
boot_eps |= set(re.findall(r'endswith\("(/api/[^"]+)"\)', boot))
boot_last = set(b.rstrip('/').split('/')[-1] for b in boot_eps)

hm_path = os.path.join(ROOT, 'client_fz/src/app/extends/Http/HttpManager.lua')
hm = open(hm_path, encoding='utf-8', errors='replace').read()
eps = set(re.findall(r'DOMAIN\s*\.\.\s*"([A-Za-z0-9_]+)"', hm))
# 也收集形如 self:retryGetWithHeader(DOMAIN .. "x"...) 之外直接常量的
eps |= set(re.findall(r'DOMAIN\s*\.\.\s*\'([A-Za-z0-9_]+)\'', hm))
eps = sorted(eps)
print('client endpoints', len(eps), 'api', len(api_eps), 'boot', len(boot_last))
miss = [e for e in eps if e not in api_eps and e not in boot_last]
print('missing', len(miss))
open(os.path.join(OUT, 'client_eps.txt'), 'w', encoding='utf-8').write('\n'.join(eps))
open(os.path.join(OUT, 'missing_eps.txt'), 'w', encoding='utf-8').write('\n'.join(miss))
print('\n'.join(miss))
