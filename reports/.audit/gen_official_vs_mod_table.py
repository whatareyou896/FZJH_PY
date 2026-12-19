# -*- coding: utf-8 -*-
"""生成 官服 APK vs 私服 APK 明文 Lua 差异清单数据。

官服 = product_fangzhijianghu_guanfang_2.1.02.apk -> apk_official_decrypted/assets
私服 = fzjh12.12.apk -> apk_decrypted/assets
"""
import os, re, json, collections

OFF = 'E:/PythonProject/fzjh_re/apk_official_decrypted/assets'
MOD = 'E:/PythonProject/fzjh_re/apk_decrypted/assets'
OUT = 'E:/PythonProject/fzjh_re/reports/.audit/official_vs_mod_data.json'


def rd(p):
    return open(p, 'rb').read().replace(b'\r\n', b'\n')


def col(root):
    d = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.endswith('.lua'):
                p = os.path.join(dp, f)
                d[os.path.relpath(p, root).replace('\\', '/')] = p
    return d


def domain(rel):
    r = rel.lower()
    if 'fightsystem' in r or '/fight/' in r or '/newbattle/' in r or 'pvpfight' in r or 'buff' in r or 'fightlayer' in r:
        return 'B'
    if '/skill/' in r or 'selfcreated' in r or 'skillbreak' in r or 'baseskill' in r or 'fistfoot' in r or 'liangong' in r or 'xiulian' in r or 'hurt' in r or 'zhao' in r:
        return 'C'
    if '/store/' in r or '/bag/' in r or 'store.lua' in r or 'storehelper' in r or 'goods' in r or 'currencyutil' in r or 'monetary' in r or 'role_item' in r or 'mapbag' in r or 'yashi' in r:
        return 'D'
    if '/map/' in r or '/newmap/' in r or 'challengemap' in r or '/task/' in r or 'tasknpc' in r or 'basemap' in r or 'maphandle' in r or 'chefu' in r or 'shenshu' in r or 'minigame' in r or 'family/tasks' in r or 'shentask' in r:
        return 'E'
    if '/activity/' in r or '/meridian/' in r or '/family/' in r or '/action/' in r or 'meridian' in r or 'shenbing' in r or 'homeland' in r or 'commercialtime' in r or 'inherit' in r or 'teacherbuild' in r or 'biguan' in r or 'mailbox' in r or 'weekactivity' in r or 'treasure' in r or 'mask' in r or 'roletitle' in r or 'godweapon' in r or 'record' in r or 'dispatchtask' in r:
        return 'F'
    if r.endswith('role.lua') or 'role_attr' in r or 'roledefaultmodule' in r or 'roleobserve' in r or '/attr/' in r:
        return 'A'
    return '其他'


off, mod = col(OFF), col(MOD)
common = set(off) & set(mod)
only_off = sorted(set(off) - set(mod))
only_mod = sorted(set(mod) - set(off))

# 内容不同分类
diff_more_off = []   # 官服字节更多
diff_more_mod = []   # 私服字节更多
diff_same_size = []  # 大小相同但内容不同
for rel in sorted(common):
    a, b = rd(off[rel]), rd(mod[rel])
    if a == b:
        continue
    la, lb = a.count(b'\n') + 1, b.count(b'\n') + 1
    sa, sb = len(a), len(b)
    row = dict(rel=rel, domain=domain(rel), off_lines=la, mod_lines=lb,
               off_bytes=sa, mod_bytes=sb, d_lines=la - lb, d_bytes=sa - sb)
    if sa > sb:
        diff_more_off.append(row)
    elif sb > sa:
        diff_more_mod.append(row)
    else:
        diff_same_size.append(row)

data = dict(
    off_total=len(off), mod_total=len(mod), common=len(common),
    only_off=[dict(rel=r, domain=domain(r), lines=(rd(off[r]).count(b'\n') + 1)) for r in only_off],
    only_mod=[dict(rel=r, domain=domain(r), lines=(rd(mod[r]).count(b'\n') + 1)) for r in only_mod],
    diff_more_off=diff_more_off, diff_more_mod=diff_more_mod, diff_same_size=diff_same_size,
)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

print('官服 lua', len(off), '私服 lua', len(mod), '共有', len(common))
print('官服独有', len(only_off), '私服独有', len(only_mod))
print('内容不同', len(diff_more_off) + len(diff_more_mod) + len(diff_same_size),
      '= 官服更多', len(diff_more_off), '+ 私服更多', len(diff_more_mod), '+ 同大小不同', len(diff_same_size))
print('WROTE', OUT)
