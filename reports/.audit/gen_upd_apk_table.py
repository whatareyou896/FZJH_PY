# -*- coding: utf-8 -*-
"""生成 更新包-25.08.28 vs APK 12.12(client_fz) 的对照表数据。"""
import os, re, collections, json

BASE = 'E:/PythonProject/fzjh-resources-main/fzjh-resources-main'
UPD = BASE + '/更新包/更新包-25.08.28/luaTablePath'
CZ = 'E:/PythonProject/fzjh_re/jhserver/client_fz'
OUT = 'E:/PythonProject/fzjh_re/reports/.audit/upd_apk_data.json'


def rd(p):
    return open(p, 'rb').read().replace(b'\r\n', b'\n')


def lc(p):
    return rd(p).count(b'\n') + 1


def keys(t):
    return set(re.findall(r'\[?"([A-Za-z0-9_]+)"\]?\s*=', t))


def domain(rel):
    r = rel.lower()
    # A 角色属性
    if r.endswith('role.lua') or 'role_attr' in r or 'roledefaultmodule' in r or 'roleobserve' in r or '/attr/' in r:
        return 'A'
    # B 战斗
    if 'fightsystem' in r or '/fight/' in r or '/newbattle/' in r or 'pvpfight' in r or 'buff' in r or 'fightlayer' in r:
        return 'B'
    # C 技能/武学/拳脚心神
    if '/skill/' in r or 'selfcreated' in r or 'skillbreak' in r or 'baseskill' in r or 'fistfoot' in r or 'liangong' in r or 'xiulian' in r or 'hurt' in r or 'zhao' in r:
        return 'C'
    # D 经济物品
    if '/store/' in r or '/bag/' in r or 'store.lua' in r or 'storehelper' in r or 'goods' in r or 'currencyutil' in r or 'monetary' in r or 'role_item' in r or 'mapbag' in r or 'yashi' in r:
        return 'D'
    # E 任务地图挂机
    if '/map/' in r or '/newmap/' in r or 'challengemap' in r or '/task/' in r or 'tasknpc' in r or 'basemap' in r or 'maphandle' in r or 'chefu' in r or 'shenshu' in r or 'minigame' in r or 'family/tasks' in r or 'shentask' in r:
        return 'E'
    # F 活动长线
    if '/activity/' in r or '/meridian/' in r or '/family/' in r or '/action/' in r or 'meridian' in r or 'shenbing' in r or 'homeland' in r or 'commercialtime' in r or 'inherit' in r or 'teacherbuild' in r or 'biguan' in r or 'mailbox' in r or 'weekactivity' in r or 'treasure' in r or 'mask' in r or 'roletitle' in r or 'godweapon' in r or 'record' in r or 'dispatchtask' in r:
        return 'F'
    return '其他'


# collect update files
upd = {}
for dp, _, fs in os.walk(UPD):
    for f in fs:
        if f.endswith('.lua'):
            rel = os.path.relpath(os.path.join(dp, f), UPD).replace('\\', '/')
            upd[rel] = os.path.join(dp, f)

stat = collections.defaultdict(collections.Counter)
detail = []
for rel in sorted(upd):
    full = upd[rel]
    czp = os.path.join(CZ, rel)
    d = domain(rel)
    ul = lc(full)
    if not os.path.exists(czp):
        stat[d]['apk_missing'] += 1
        detail.append(dict(domain=d, rel=rel, upd_lines=ul, apk_lines=0, kind='APK无'))
    elif rd(full) == rd(czp):
        stat[d]['same'] += 1
    else:
        stat[d]['diff'] += 1
        cl = lc(czp)
        detail.append(dict(domain=d, rel=rel, upd_lines=ul, apk_lines=cl, kind='差异', delta=ul - cl))

# key-set diffs
key_diffs = []
for rel in ['res/script/skill/skill.lua', 'res/script/skill/activeZhao.lua',
            'res/script/store/storeConfig.lua', 'res/script/rewardScheme.lua',
            'res/script/others/weekactivity.lua', 'res/script/map/mapItemAttr/Items.lua']:
    u = os.path.join(UPD, rel)
    c = os.path.join(CZ, rel)
    if not (os.path.exists(u) and os.path.exists(c)):
        continue
    ku, kc = keys(rd(u).decode('utf-8', 'replace')), keys(rd(c).decode('utf-8', 'replace'))
    key_diffs.append(dict(rel=rel, upd=len(ku), apk=len(kc), new=len(ku - kc), lost=len(kc - ku),
                          new_sample=sorted(ku - kc)[:10], lost_sample=sorted(kc - ku)[:10]))

data = dict(total=len(upd), stat={k: dict(v) for k, v in stat.items()}, detail=detail, key_diffs=key_diffs)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

print('TOTAL', len(upd))
print('STATS')
for d in ['A', 'B', 'C', 'D', 'E', 'F', '其他']:
    s = stat[d]
    print(f'  {d}: diff={s["diff"]} same={s["same"]} apk_missing={s["apk_missing"]}')
print('SUM diff', sum(stat[d]['diff'] for d in stat), 'same', sum(stat[d]['same'] for d in stat),
      'missing', sum(stat[d]['apk_missing'] for d in stat))
print('WROTE', OUT)
