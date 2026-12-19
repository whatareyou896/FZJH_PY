# -*- coding: utf-8 -*-
"""存档导出/导入 v2 —— 全角色 + 账号资产 + 角色级 state。

v1（`save_transfer.py`）只导当前 canonical 档 + 根目录全部 `*_state.json`，
    导致：多存档位只带一个角色、`account_archive_state` 引用未导出的文件、
    `nextRole` 被原样带走、世界/系统配置被当玩家进度覆盖。

v2 的边界：
    导出：
      account/account.json          账号元数据（slots/active/slots_bought）
      account/{wallet,privilege,limit_package,gift_once,inherit_skin_state}.json
      roles/<roleId>/save.json      每个角色档
      roles/<roleId>/meta.json
      roles/<roleId>/state/*.json   该角色的服务端角色级账
      lineage/heirs/*.json          历代完整角色快照（可选）
    不导出：
      data/content/*、世界货架/排行、identity_migration_*、session、
      import_pending、test_packs 等生成物、死账 users/items.json/buffs.json。

导入：
    先全量校验（manifest/大小/sha256/路径），再 preimport 备份，
    然后**按 roleId 落盘**，最后重建 account_archive_state / active_role / identity。
    导入包里的 `nextRole` 已在导出时清空，不会顶掉导入档。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import zipfile

import fz_api.identity as ID
import fz_api.scopes as S
import fz_api.save_transfer as ST

FORMAT = ST.FORMAT
VERSION = 2
MAX_TOTAL = ST.MAX_TOTAL
MAX_FILES = ST.MAX_FILES
MAX_MANIFEST = ST.MAX_MANIFEST

_SAFE_ID = re.compile(r'^[0-9a-zA-Z_-]{2,64}$')
_SAFE_FILE = re.compile(r'^[0-9a-zA-Z_.-]{1,128}$')

ACCOUNT_FILES = ('wallet.json', 'privilege.json', 'limit_package.json',
                 'gift_once.json')


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------
def _json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, indent=1).encode('utf-8')


def _rec(st, account_id):
    accs = st.get('accounts') if isinstance(st, dict) else {}
    if not isinstance(accs, dict):
        return {}
    rec = accs.get(account_id)
    if isinstance(rec, dict):
        return rec
    if len(accs) == 1:
        only = next(iter(accs.values()))
        if isinstance(only, dict):
            return only
    return {}


def _slot_save(ctx, slot):
    rid = str(slot.get('roleId') or '').strip()
    fn = os.path.basename(str(slot.get('file') or '').strip())
    if fn:
        p = os.path.join(ID.save_dir(ctx), fn)
        if os.path.isfile(p):
            return p
    if rid:
        p = ID.role_save_path(ctx, rid)
        if os.path.isfile(p):
            return p
    return ''


def _sanitize_inherit(obj):
    try:
        out = json.loads(json.dumps(obj, ensure_ascii=False))
    except Exception:                              # noqa: BLE001
        return {}
    for key in ('players', 'rolePlayers'):
        players = out.get(key) if isinstance(out, dict) else None
        if isinstance(players, dict):
            for p in players.values():
                if isinstance(p, dict):
                    p['nextRole'] = None
                    p['heir'] = None
                    p.pop('heirName', None)
    return out


def _pending_role_save(inherit, rid, uid):
    """Build the save document for a pending inheritance role.

    `finishNextRoleTask` switches account slots before the client downloads the
    new role.  The old exporter then failed with “尚未落盘”, so a backup taken
    in that window could not preserve the inheritance at all.  The pending
    `nextRole` contains the authoritative roleData; write it into the archive
    as a normal role save and keep `inherit_skin_state` sanitized (no nextRole
    replay on import).
    """
    if not isinstance(inherit, dict):
        return None
    candidates = []
    for key in ('rolePlayers', 'players'):
        group = inherit.get(key)
        if isinstance(group, dict):
            candidates.extend(v for v in group.values() if isinstance(v, dict))
    for rec in candidates:
        nr = rec.get('nextRole')
        if not isinstance(nr, dict):
            continue
        if str(nr.get('roleId') or '') != str(rid):
            continue
        role_data = nr.get('roleData')
        if isinstance(role_data, dict) and isinstance(
                role_data.get('roleData'), (dict, list)):
            role_data = role_data['roleData']
        role = None
        second = nr.get('roleSecond') if isinstance(nr.get('roleSecond'), dict) else {}
        if isinstance(role_data, list) and role_data and isinstance(role_data[0], dict):
            role = dict(role_data[0])
            if not second and len(role_data) > 1 and isinstance(role_data[1], dict):
                second = role_data[1]
        elif isinstance(role_data, dict):
            role = dict(role_data)
        if role is None:
            return None
        if not role:
            return None
        try:
            role_uid = int(nr.get('userid') or uid or 0)
        except (TypeError, ValueError):
            role_uid = 0
        if role_uid:
            role['userid'] = role_uid
            role['accountId'] = role_uid
        name = str(nr.get('heirName') or rec.get('heirName') or '').strip()
        if name:
            role['name'] = name
        count = int(rec.get('inheritCount') or 0)
        if count:
            role['inheritCount'] = count
        return [role, second]
    return None


def _safe_arc(arc: str) -> bool:
    if not arc or '\\' in arc or '..' in arc:
        return False
    if arc in ('manifest.json', 'README.txt'):
        return True
    if arc.startswith('account/mixed/'):
        n = arc[len('account/mixed/'):]
        return n in S.MIXED_FILES
    if arc.startswith('account/'):
        n = arc[len('account/'):]
        return '/' not in n and bool(_SAFE_FILE.match(n))
    if arc.startswith('roles/'):
        parts = arc.split('/')
        if len(parts) < 3:
            return False
        rid = parts[1]
        if not _SAFE_ID.match(rid):
            return False
        if len(parts) == 3 and parts[2] in ('save.json', 'meta.json'):
            return True
        if len(parts) == 4 and parts[2] == 'state':
            return bool(_SAFE_FILE.match(parts[3]))
        return False
    if arc.startswith('lineage/heirs/'):
        n = arc[len('lineage/heirs/'):]
        return '/' not in n and bool(_SAFE_FILE.match(n))
    if arc.startswith('legacy/root/'):
        n = arc[len('legacy/root/'):]
        return ('/' not in n and bool(_SAFE_FILE.fullmatch(n))
                and ST._root_name_ok(n)
                and n not in ('account_archive_state.json', 'identity_migration_state.json'))
    return False


# ---------------------------------------------------------------------------
# 导出
# ---------------------------------------------------------------------------
def export_zip(ctx, prefix='fzjh_save_'):
    here = ST._here(ctx)
    account = ID.account_id(ctx)
    adir = ID.account_dir(ctx)
    entries = []           # (arc, path)
    blobs = {}             # arc -> bytes
    inherit_live = {}

    # 账号文件
    for n in ACCOUNT_FILES:
        p = os.path.join(adir, n)
        if os.path.isfile(p):
            entries.append(('account/' + n, p))
    ip = os.path.join(adir, 'inherit_skin_state.json')
    if os.path.exists(ip):
        try:
            with open(ip, encoding='utf-8') as f:
                inherit = json.load(f)
            if not isinstance(inherit, dict):
                raise ValueError('传承账必须是 JSON 对象')
            inherit_live = inherit
            blobs['account/inherit_skin_state.json'] = _json_bytes(
                _sanitize_inherit(inherit))
        except Exception as e:                     # noqa: BLE001
            return None, '读取传承账失败：%s' % e

    # 混合文件里的**账号级键**（月卡/雅士/累充/订单/限购…）也属于账号资产。
    for name, keep in S.MIXED_FILES.items():
        p = os.path.join(here, name)
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding='utf-8') as f:
                old = json.load(f)
            if not isinstance(old, dict):
                raise ValueError('混合账必须是 JSON 对象')
            acct = {k: old.get(k) for k in keep if k in old}
            if acct:
                blobs['account/mixed/' + name] = _json_bytes(acct)
        except Exception as e:                     # noqa: BLE001
            return None, '读取混合账 %s 失败：%s' % (name, e)

    # 账号元数据 + 角色清单
    st = ctx.load_json('account_archive_state.json', {}) or {}
    rec = _rec(st, account)
    slots = []
    for s in rec.get('slots') or []:
        if not isinstance(s, dict):
            continue
        # Keep all slot metadata, not just the fields needed to render the
        # roster.  Official slots also carry pending/inheritance/retry markers
        # (pendingUserid/stateResetFor/inheritPendingRoleId/seed/saveTime) and
        # dropping them makes a backup->restore cycle look like a fresh slot.
        sdoc = dict(s)
        sdoc.update({
            'index': int(s.get('index') or 0),
            'userid': int(s.get('userid') or 0),
            'roleId': str(s.get('roleId') or ''),
            'file': os.path.basename(str(s.get('file') or '')),
            'createTime': int(s.get('createTime') or 0),
            'pendingUserid': int(s.get('pendingUserid') or 0),
            'legacyAliasOf': str(s.get('legacyAliasOf') or ''),
        })
        slots.append(sdoc)
    # Preserve account-level metadata (email/phone/login_count/bound/...).
    # The previous exporter rebuilt account.json from four fields, so a
    # v2 round-trip silently reset those fields even though the snapshot was
    # otherwise complete.  Slots are normalized below and replaced by the
    # authoritative list; all other record keys are account state.
    account_doc = {k: v for k, v in rec.items() if k != 'slots'}
    account_doc.update({
        'accountId': account,
        'displayUserid': int(rec.get('userid') or ID.active_userid(ctx) or 0),
        'active': int(rec.get('active') or ID.active_slot(ctx) or 0),
        'slots_bought': int(rec.get('slots_bought') or len(slots) or 1),
        'slots': slots,
    })
    blobs['account/account.json'] = _json_bytes(account_doc)

    roles = []
    seen = set()
    active_rid = ID.active_role_id(ctx)
    for s in slots:
        rid = str(s.get('roleId') or '')
        if not rid:
            if s.get('file') or s.get('userid') or s.get('pendingUserid'):
                return None, '存档位 %s 存在角色信息但缺少 roleId，无法导出完整备份' % s.get('index')
            continue
        if rid in seen:
            continue
        seen.add(rid)
        sp = _slot_save(ctx, s)
        if not sp:
            pending_save = _pending_role_save(
                inherit_live, rid, int(s.get('userid') or 0))
            if pending_save is None:
                return None, '存档位 %s 的角色 %s 存档尚未落盘，无法导出完整备份' % (
                    s.get('index'), rid)
            blobs['roles/%s/save.json' % rid] = _json_bytes(pending_save)
            # Keep the role self-describing even when the normal meta was not
            # written yet (the client download path will overwrite it later).
            if not os.path.isfile(ID.role_meta_path(ctx, rid)):
                blobs['roles/%s/meta.json' % rid] = _json_bytes({
                    'roleId': rid, 'accountId': account,
                    'displayUserid': int(s.get('userid') or 0),
                    'slot': int(s.get('index') or 0),
                    'source': 'inherit-pending-export',
                    'createTime': int(time.time()),
                })
            sp = ''
        if sp:
            entries.append(('roles/%s/save.json' % rid, sp))
        mp = ID.role_meta_path(ctx, rid)
        if os.path.isfile(mp):
            entries.append(('roles/%s/meta.json' % rid, mp))
        sd = ID.role_state_dir(ctx, rid)
        if os.path.isdir(sd):
            for n in sorted(os.listdir(sd)):
                p = os.path.join(sd, n)
                if os.path.isfile(p) and n.endswith('.json'):
                    entries.append(('roles/%s/state/%s' % (rid, n), p))
        roles.append({
            'roleId': rid,
            'displayUserid': int(s.get('userid') or 0),
            'slotIndex': int(s.get('index') or 0),
            'active': rid == active_rid,
        })

    # 历代完整角色快照（有就带，体积很小）
    hd = os.path.join(here, 'backups', 'heirs')
    if os.path.isdir(hd):
        for n in sorted(os.listdir(hd)):
            p = os.path.join(hd, n)
            if os.path.isfile(p) and n.endswith('.json'):
                entries.append(('lineage/heirs/' + n, p))

    manifest = {
        'format': FORMAT,
        'version': VERSION,
        'createdAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'accountId': account,
        'displayUserid': account_doc['displayUserid'],
        'roles': roles,
    }
    return _write_zip(ctx, manifest, entries, blobs, prefix)


def _write_zip(ctx, manifest, entries, blobs, prefix):
    readme = (
        '放置江湖 · 私服完整存档备份（v2）\n\n'
        '包含：账号资产 + 所有角色档 + 每个角色的服务端 state。\n'
        '导入：GM 工具 → 一键功能 → 存档导入（选择备份）。\n'
        'manifest.json 记录每个文件的 sha256，导入前会全部校验。\n'
    )
    return ST._write_archive(ctx, manifest, entries, blobs, prefix=prefix,
                             readme=readme)


# ---------------------------------------------------------------------------
# 导入
# ---------------------------------------------------------------------------
def import_zip(ctx, path):
    here = ST._here(ctx)
    started = time.monotonic()
    try:
        zf = zipfile.ZipFile(path)
    except Exception as e:                          # noqa: BLE001
        return None, '打不开 zip：%s' % e
    with zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) > MAX_FILES:
            return None, '文件数超限：%d' % len(infos)
        if sum(i.file_size for i in infos) > MAX_TOTAL:
            return None, '解压后总大小超限'
        try:
            manifest = ST._read_manifest(zf)
        except Exception as e:                      # noqa: BLE001
            return None, 'manifest 读取失败：%s' % e
        version = ST.detect_archive_version(manifest)
        if manifest.get('format') != FORMAT or version < 2:
            return None, '不是 v2 备份（检测版本 %s）' % version
        if version > VERSION:
            return None, '备份版本 %s 高于当前服务端' % version
        files = manifest.get('files')
        if not isinstance(files, list) or not files:
            return None, 'manifest 没有文件清单'
        if len(files) > MAX_FILES:
            return None, 'manifest 文件清单超限'
        names = set(zf.namelist())
        planned = []
        seen = set()
        total = 0
        for f in files:
            if not isinstance(f, dict):
                return None, 'manifest 文件项异常'
            arc = str(f.get('path') or '')
            if not _safe_arc(arc):
                return None, '非法导出路径：%s' % arc
            if arc in seen:
                return None, 'manifest 重复条目：%s' % arc
            seen.add(arc)
            if arc not in names:
                return None, 'zip 缺文件：%s' % arc
            data = zf.read(arc)
            if len(data) != int(f.get('size') or 0):
                return None, '大小不符：%s' % arc
            if hashlib.sha256(data).hexdigest() != f.get('sha256'):
                return None, 'sha256 不符：%s' % arc
            planned.append((arc, data))
            total += len(data)
            if total > MAX_TOTAL:
                return None, '解压后总大小超限'

    # 在触碰任何现有文件之前解析全部 JSON 并验证角色元数据。
    try:
        docs = {arc: json.loads(data.decode('utf-8')) for arc, data in planned}
        account_doc = docs['account/account.json']
        if not isinstance(account_doc, dict):
            raise ValueError('account/account.json 必须是对象')
        account_id = str(account_doc.get('accountId') or manifest.get('accountId') or '')
        if not _SAFE_ID.fullmatch(account_id):
            raise ValueError('账号 id 不合法：%r' % account_id)
        slots = account_doc.get('slots') or []
        if not isinstance(slots, list):
            raise ValueError('slots 必须是数组')
        manifest_account = str(manifest.get('accountId') or '')
        if manifest_account and manifest_account != account_id:
            raise ValueError('manifest 账号与 account.json 不一致')
        active = int(account_doc.get('active') or 0)
        active_slot = None
        active_role, active_uid = '', 0
        role_ids = set()
        slot_indexes = set()
        for slot in slots:
            if not isinstance(slot, dict):
                raise ValueError('slot 必须是对象')
            try:
                idx = int(slot.get('index') or 0)
                uid = int(slot.get('userid') or 0)
            except (TypeError, ValueError):
                raise ValueError('slot index/userid 不是整数')
            if idx <= 0 or idx in slot_indexes:
                raise ValueError('slot index 非法或重复：%r' % slot.get('index'))
            slot_indexes.add(idx)
            rid = str(slot.get('roleId') or '')
            if rid:
                if not _SAFE_ID.fullmatch(rid):
                    raise ValueError('角色 id 不合法：%r' % rid)
                role_ids.add(rid)
                save_arc = 'roles/%s/save.json' % rid
                if save_arc not in docs:
                    raise ValueError('角色 %s 缺少 save.json' % rid)
                saved = docs[save_arc]
                role = saved[0] if isinstance(saved, list) and saved else saved
                if not isinstance(role, dict):
                    raise ValueError('角色 %s 的存档结构异常' % rid)
                try:
                    role_uid = int(role.get('userid') or 0)
                except (TypeError, ValueError):
                    raise ValueError('角色 %s 的 userid 不是整数' % rid)
                if uid and role_uid and uid != role_uid:
                    raise ValueError('角色 %s 的 userid 与存档位不一致' % rid)
            elif slot.get('file') or slot.get('userid') or slot.get('pendingUserid'):
                raise ValueError('存档位 %s 存在角色信息但缺少 roleId' % idx)
            if idx == active:
                active_slot = slot
                active_role, active_uid = rid, uid
        if active and active_slot is None and role_ids:
            raise ValueError('active 存档位不存在')
        # Import writes canonical saves/<roleId>.json; normalize the archive's
        # slot pointer so roster/slot switching never chases a stale filename.
        for slot in slots:
            if slot.get('roleId'):
                slot['file'] = str(slot['roleId']) + '.json'
                saved = docs.get('roles/%s/save.json' % slot['roleId'])
                role = saved[0] if isinstance(saved, list) and saved else saved
                if isinstance(role, dict):
                    role_uid = int(role.get('userid') or 0)
                    if role_uid and not int(slot.get('userid') or 0):
                        slot['userid'] = role_uid
                        if int(slot.get('index') or 0) == active:
                            active_uid = role_uid
        if active_uid:
            for slot in slots:
                if int(slot.get('index') or 0) == active:
                    slot['userid'] = active_uid
                    break
        account_doc['active'] = active
        account_doc['displayUserid'] = active_uid or int(
            account_doc.get('displayUserid') or 0)
        account_doc['userid'] = active_uid or 0
        account_doc['slots_bought'] = max(
            int(account_doc.get('slots_bought') or 0),
            max(slot_indexes) if slot_indexes else 1,
            len(slots) if isinstance(slots, list) else 1)
        allowed_accounts = set(ACCOUNT_FILES) | {'inherit_skin_state.json'}
        for arc, obj in docs.items():
            if arc.startswith('account/') and not arc.startswith('account/mixed/'):
                name = arc[len('account/'):]
                if name != 'account.json' and name not in allowed_accounts:
                    raise ValueError('不允许的账号文件：%s' % arc)
                if name != 'account.json' and not isinstance(obj, dict):
                    raise ValueError('账号文件必须是对象：%s' % arc)
            elif arc.startswith('account/mixed/'):
                name = arc[len('account/mixed/'):]
                if not isinstance(obj, dict) or any(k not in S.MIXED_FILES[name] for k in obj):
                    raise ValueError('混合账号字段不合法：%s' % arc)
            elif arc.startswith('roles/'):
                rid = arc.split('/')[1]
                if rid not in role_ids:
                    raise ValueError('角色文件不属于存档位：%s' % arc)
    except Exception as e:                          # noqa: BLE001
        return None, '备份内容无效：%s' % e

    # preimport 备份（失败就中止）。该备份也供人工检查；事务回滚另保留原始字节。
    if 'account/inherit_skin_state.json' in docs:
        docs['account/inherit_skin_state.json'] = _sanitize_inherit(
            docs['account/inherit_skin_state.json'])
    if ID.is_migrated(ctx):
        pre, err = export_zip(ctx, prefix='fzjh_save_preimport_')
    else:
        # 旧角色账在根目录/账号目录，v2 导出无法覆盖这些路径。
        pre, err = ST._export(ctx, prefix='fzjh_save_preimport_')
        old_save = os.path.join(here, 'saves', ID.LEGACY_ACCOUNT_ID + '.json')
        if (pre is None and not os.path.isfile(old_save)
                and not ST._root_entries(here) and not ST._user_entries(ctx, here)):
            # 干净的新安装尚无主档；允许导入并留下空的 v2 预备份。
            pre, err = export_zip(ctx, prefix='fzjh_save_preimport_')
    if pre is None:
        return None, '导入前备份失败，已中止：%s' % err

    account_dir = os.path.join(here, 'data', 'users', account_id)
    writes = {}
    deletes = set()
    restored = []

    # 缺失的受管账号文件和角色状态代表快照中不存在，不能保留现有文件。
    for name in allowed_accounts:
        if 'account/' + name not in docs:
            deletes.add(os.path.join(account_dir, name))
    for rid in role_ids:
        role_dir = os.path.join(account_dir, 'roles', rid)
        if 'roles/%s/save.json' % rid not in docs:
            deletes.add(os.path.join(here, 'saves', rid + '.json'))
        if 'roles/%s/meta.json' % rid not in docs:
            deletes.add(os.path.join(role_dir, 'meta.json'))
        state_dir = os.path.join(role_dir, 'state')
        if os.path.isdir(state_dir):
            for name in os.listdir(state_dir):
                if name.endswith('.json') and 'roles/%s/state/%s' % (rid, name) not in docs:
                    deletes.add(os.path.join(state_dir, name))

    # 替换混合文件的账号键，保留其它键；未出现在备份中的账号键也须清除。
    for name, keep in S.MIXED_FILES.items():
        p = os.path.join(here, name)
        try:
            with open(p, encoding='utf-8') as f:
                old = json.load(f)
        except (OSError, ValueError):
            old = {}
        if not isinstance(old, dict):
            old = {}
        merged = {k: v for k, v in old.items() if k not in keep}
        merged.update(docs.get('account/mixed/' + name, {}))
        if merged or os.path.exists(p) or 'account/mixed/' + name in docs:
            writes[p] = merged

    for arc, obj in docs.items():
        if arc == 'account/account.json' or arc.startswith('account/mixed/'):
            continue
        if arc.startswith('account/'):
            target = os.path.join(account_dir, arc[len('account/'):])
        elif arc.startswith('roles/'):
            parts = arc.split('/')
            rid = parts[1]
            if parts[2] == 'save.json':
                target = os.path.join(here, 'saves', rid + '.json')
            elif parts[2] == 'meta.json':
                target = os.path.join(account_dir, 'roles', rid, 'meta.json')
            else:
                target = os.path.join(account_dir, 'roles', rid, 'state', parts[3])
        elif arc.startswith('lineage/heirs/'):
            target = os.path.join(here, 'backups', 'heirs', arc[len('lineage/heirs/'):])
        elif arc.startswith('legacy/root/'):
            target = os.path.join(here, arc[len('legacy/root/'):])
        else:
            continue
        writes[target] = obj
        restored.append(arc)

    # 每个角色的存档是备份时刻的权威快照，镜像也须在事务内回退。
    import fz_api.meridian as _MR
    for rid in role_ids:
        saved = docs.get('roles/%s/save.json' % rid)
        role = saved[0] if isinstance(saved, list) and saved else saved
        if not isinstance(role, dict):
            continue
        target = os.path.join(account_dir, 'roles', rid, 'state', _MR.STATE)
        state = writes.get(target)
        state = dict(state) if isinstance(state, dict) else {}
        writes[target] = _MR.reset_imprintings_state(state, role)

    # 历代快照也是导出清单的一部分。
    heirs_dir = os.path.join(here, 'backups', 'heirs')
    if os.path.isdir(heirs_dir):
        for name in os.listdir(heirs_dir):
            if name.endswith('.json') and 'lineage/heirs/' + name not in docs:
                deletes.add(os.path.join(heirs_dir, name))

    try:
        st = ctx.load_json('account_archive_state.json', {}) or {}
        if not isinstance(st, dict):
            st = {}
        accounts = st.get('accounts')
        if not isinstance(accounts, dict):
            accounts = {}
            st['accounts'] = accounts
        accounts[account_id] = account_doc
        writes[os.path.join(here, 'account_archive_state.json')] = st
        # 显式写入备份所属账号，避免 identity 仍指向旧账号时污染旧指针。
        writes[os.path.join(account_dir, 'active_role.json')] = {
            'roleId': active_role or 'empty', 'slot': active, 'userid': active_uid,
            'save': active_role + '.json' if active_role else '',
            'updated': int(time.time()), 'source': 'import',
        }
        ident = ID.load_identity(here)
        ident.update({
            'accountId': account_id, 'scopeMigration': 'done',
            'importedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'importName': os.path.basename(path),
        })
        identity_path = ID.identity_path(here)
        writes[identity_path] = ident
        pending_path = os.path.join(here, 'import_pending.json')
        writes[pending_path] = ST.new_pending(path, pre.get('path', ''), version=2)

        # 在任何修改前保存各目标的原始内容。identity 最后提交；普通 I/O 失败时
        # 用原始字节回滚写入与删除，不依赖可能已损坏/不完整的 JSON。
        originals = {target: ST._read_bytes_or_none(target)
                     for target in set(writes) | deletes}
        try:
            txn_path, txn_dir = ST._txn_begin(
                here, set(writes) | deletes, pre.get('path', ''), version=2)
        except Exception as e:                      # noqa: BLE001
            return None, '无法创建导入事务，已中止：%s（导入前备份：%s）' % (
                e, pre.get('path', ''))
        changed = []
        try:
            # Append before each mutation.  A writer that replaces the file and
            # then raises (or a delete that removes then raises) must still be
            # present in the rollback list.
            changed.append(pending_path)
            ID.write_json_atomic(pending_path, writes[pending_path])
            for target in sorted(deletes - set(writes)):
                changed.append(target)
                if os.path.exists(target):
                    os.remove(target)
            for target, obj in writes.items():
                if target in (identity_path, pending_path):
                    continue
                changed.append(target)
                ID.write_json_atomic(target, obj)
            changed.append(identity_path)
            ID.write_json_atomic(identity_path, ident)
            ST._txn_commit(txn_path, txn_dir)
        except Exception:
            rollback_errors = ST._restore_changed(changed, originals)
            if rollback_errors:
                raise RuntimeError('回滚失败：%s' % '; '.join(rollback_errors))
            ST._txn_discard(txn_path, txn_dir)
            raise
    except Exception as e:                          # noqa: BLE001
        return None, '导入失败：%s（导入前备份：%s）' % (e, pre.get('path', ''))

    try:
        import fz_api.role_data as _rd
        _rd._CACHE.clear()
    except Exception:                              # noqa: BLE001
        pass


    diag = {
        'archive': os.path.basename(path),
        'archiveSize': os.path.getsize(path),
        'archiveSha256': ST._sha256(path),
        'formatVersion': version,
        'detectedVersion': ST.detect_archive_version(manifest),
        'files': len(restored),
        'roles': len(manifest.get('roles') or []),
        'accountId': account_id,
        'preimport': pre.get('path', ''),
        'stages': ['validate', 'preimport', 'journal', 'write', 'commit'],
        'transaction': 'committed',
        'elapsedMs': int((time.monotonic() - started) * 1000),
    }
    report = ST.write_transfer_report(here, 'import-v2', diag)
    return {'restored': restored, 'preimport': pre.get('path'),
            'accountId': account_id, 'roles': len(manifest.get('roles') or []),
            'need_restart': True, 'files': len(restored),
            'diagnostics': diag, 'report': report}, ''
