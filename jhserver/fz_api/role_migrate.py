# -*- coding: utf-8 -*-
"""一次性迁移：旧“全局单例 + canonical 唯一档” → account/role 作用域。

迁移做的事
----------
1. 备份 `saves/`、全部根 `*_state.json`、`data/users/`、`inherit_skin_state.json`
   到 `backups/role_scope_<ts>/`（失败就中止，不动一个字节）。
2. `account_archive_state.accounts` 增加以 `account_id` 为键的副本
   （旧 `PRIVATE_UUID` 键保留，便于回滚；运行期只用 account_id）。
3. 把每个**实际存在**的角色档复制成 `saves/<role_id>.json`，并把 slot.roleId/file
   指向它：
      * 同一文件被多个 slot 引用时，只有 userid 与档内 userid 相同的 slot 是 owner；
        其它 slot 变成空位（它们的历史角色早已被覆盖，不能再冒充）。
      * 空 slot 保持空。
4. 当前 active 角色的纯角色级 state 复制到
   `data/users/<account>/roles/<role_id>/state/`。
5. 混合文件（misc_state / misc_extra / map_shop / shop_store / activities /
   action_festival）按 `scopes.MIXED_FILES` 拆成“账号键留根 + 角色键进 role state”。
6. `inherit_skin_state.json` 复制到账号目录（账号级血脉/皮肤）。
7. **最后**写 `identity.json` 的 `scopeMigration='done'`。
   在此之前任何一步失败，`identity.is_migrated()` 仍为假，服务端继续走旧路径。

用法
----
    python -m fz_api.role_migrate --here .            # dry-run（默认）
    python -m fz_api.role_migrate --here . --apply    # 真正迁移
    python -m fz_api.role_migrate --here . --rollback backups/role_scope_xxx

⚠ 迁移前请停服；迁移会写盘，但有完整备份。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time

# 允许 `python fz_api/role_migrate.py` 直接运行
if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = 'fz_api'

import fz_api.identity as ID
import fz_api.scopes as S


def _read(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:                              # noqa: BLE001
        return default


def _write(path, obj):
    ID.write_json_atomic(path, obj)


def _md5_key() -> str:
    return ID.LEGACY_ACCOUNT_ID


def _backup(here: str) -> str:
    ts = time.strftime('%Y%m%d_%H%M%S')
    backups = os.path.join(here, 'backups')
    os.makedirs(backups, exist_ok=True)
    bdir = tempfile.mkdtemp(prefix='role_scope_' + ts + '_', dir=backups)
    src_saves = os.path.join(here, 'saves')
    if os.path.isdir(src_saves):
        shutil.copytree(src_saves, os.path.join(bdir, 'saves'), dirs_exist_ok=True)
    users = os.path.join(here, 'data', 'users')
    if os.path.isdir(users):
        shutil.copytree(users, os.path.join(bdir, 'users'), dirs_exist_ok=True)
    for n in sorted(os.listdir(here)):
        p = os.path.join(here, n)
        if n.endswith('_state.json') or n in ('homeland.json', 'intelligence.json',
                                              'inherit_skin_state.json',
                                              'identity_migration_state.json',
                                              'identity_migration_journal.jsonl',
                                              'identity.json'):
            if os.path.isfile(p):
                shutil.copy2(p, os.path.join(bdir, n))
    _write(os.path.join(bdir, 'BACKUP_META.json'), {
        'version': 1,
        'hadAccountArchive': os.path.isfile(os.path.join(here, 'account_archive_state.json')),
        'hadIdentity': os.path.isfile(ID.identity_path(here)),
    })
    return bdir


def _account_record(st: dict) -> dict:
    """找到当前账号记录；返回**原 dict 的引用**（会被原地修改）。"""
    accs = st.setdefault('accounts', {})
    aid = _md5_key()
    rec = accs.get(aid)
    if isinstance(rec, dict):
        return rec
    old = accs.get(ID.PRIVATE_UUID)
    if isinstance(old, dict):
        accs[aid] = old
        return old
    if len(accs) == 1:
        rec = next(iter(accs.values()))
        if isinstance(rec, dict):
            accs[aid] = rec
            return rec
    rec = {}
    accs[aid] = rec
    return rec


def _role_of_file(path: str) -> dict:
    d = _read(path, None)
    if isinstance(d, list):
        for x in d:
            if isinstance(x, dict) and x:
                return x
    return d if isinstance(d, dict) else {}


def _distinct_roles(here: str, rec: dict) -> dict:
    """`{file: {'slots': [...], 'role': {...}, 'owner': slot}}`"""
    groups = {}
    for slot in rec.get('slots') or []:
        if not isinstance(slot, dict):
            continue
        fn = os.path.basename(str(slot.get('file') or '').strip())
        if not fn:
            continue
        p = os.path.join(here, 'saves', fn)
        if not os.path.isfile(p):
            continue
        g = groups.setdefault(fn, {'slots': [], 'role': _role_of_file(p), 'owner': None})
        g['slots'].append(slot)
    for fn, g in groups.items():
        role_uid = str(g['role'].get('userid') or '').strip()
        owner = None
        for slot in g['slots']:
            if str(slot.get('userid') or '').strip() == role_uid:
                owner = slot
                break
        if owner is None:
            # 没有 userid 完全匹配的：active slot 优先，否则取最大 index
            active = int(rec.get('active') or 0)
            for slot in g['slots']:
                if int(slot.get('index') or 0) == active:
                    owner = slot
                    break
        if owner is None:
            owner = max(g['slots'], key=lambda s: int(s.get('index') or 0))
        g['owner'] = owner
    return groups


def _copy_role_save(here: str, fn: str, role_id: str) -> str:
    src = os.path.join(here, 'saves', fn)
    dst = os.path.join(here, 'saves', role_id + '.json')
    if os.path.abspath(src) == os.path.abspath(dst):
        return dst
    if os.path.isfile(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return dst


def _split_mixed(here: str, account_dir: str, role_state: str,
                 name: str, keep: tuple) -> dict:
    p = os.path.join(here, name)
    old = _read(p, None)
    if not isinstance(old, dict):
        return {'name': name, 'skipped': True}
    acct = {k: old.get(k) for k in keep if k in old}
    role = {k: v for k, v in old.items() if k not in keep}
    _write(p, acct)
    if role:
        _write(os.path.join(role_state, name), role)
    return {'name': name, 'accountKeys': sorted(acct), 'roleKeys': sorted(role)}


def migrate(here: str, apply: bool = False, force: bool = False) -> dict:
    here = os.path.abspath(here)
    ident = ID.load_identity(here)
    if ident.get('scopeMigration') == 'done' and not force:
        return {'ok': True, 'skipped': 'already migrated', 'accountId': ident.get('accountId')}

    account_id = _md5_key()
    st = _read(os.path.join(here, 'account_archive_state.json'), {}) or {}
    rec = _account_record(st)
    # 老服务端可在从未打开存档界面的情况下使用 canonical 档。
    # 只有完全没有槽位记录时才补种，避免把有意留空的槽位重新填上。
    legacy = os.path.basename(ID.legacy_save_path())
    legacy_path = os.path.join(here, 'saves', legacy)
    if not rec.get('slots') and os.path.isfile(legacy_path):
        role = _role_of_file(legacy_path)
        if role:
            uid = int(role.get('userid') or 0)
            rec['slots'] = [{'index': 1, 'userid': uid, 'file': legacy,
                             'createTime': int(role.get('createTime') or 0)}]
            rec['active'] = 1
            rec['userid'] = uid
            rec['slots_bought'] = max(1, int(rec.get('slots_bought') or 1))
    groups = _distinct_roles(here, rec)

    plan = {'accountId': account_id, 'roles': {}, 'emptiedSlots': [],
            'activeSlot': int(rec.get('active') or 0), 'warnings': []}

    # 先算每个文件的 owner / role_id
    file_to_role = {}
    for fn, g in groups.items():
        owner = g['owner']
        role_uid = g['role'].get('userid') or owner.get('userid')
        rid = str(owner.get('roleId') or '').strip()
        if not rid or rid == 'legacy':
            rid = ID.role_id_for(account_id, role_uid, fn, owner.get('createTime'))
        file_to_role[fn] = rid
        plan['roles'][rid] = {'file': fn, 'userid': role_uid,
                              'slots': [int(s.get('index') or 0) for s in g['slots']]}

    # active slot 若是重复别名，改成 owner 的 slot
    active = int(rec.get('active') or 0)
    active_slot = None
    for slot in rec.get('slots') or []:
        if int(slot.get('index') or 0) == active:
            active_slot = slot
            break
    if isinstance(active_slot, dict):
        fn = os.path.basename(str(active_slot.get('file') or '').strip())
        g = groups.get(fn)
        if g and g.get('owner') is not active_slot:
            active = int(g['owner'].get('index') or active)
            plan['activeSlot'] = active
            plan['warnings'].append('active slot %s 是重复别名，改指向 owner slot %s'
                                    % (rec.get('active'), active))

    active_role_id = ''
    for slot in rec.get('slots') or []:
        if not isinstance(slot, dict):
            continue
        idx = int(slot.get('index') or 0)
        fn = os.path.basename(str(slot.get('file') or '').strip())
        g = groups.get(fn)
        if g and g.get('owner') is slot:
            rid = file_to_role[fn]
            role = g['role']
            slot['roleId'] = rid
            slot['file'] = rid + '.json'
            slot['userid'] = int(role.get('userid') or slot.get('userid') or 0)
            if idx == active:
                active_role_id = rid
        elif g:
            # 重复别名：清成空位，记录归属
            slot['legacyAliasOf'] = file_to_role[fn]
            slot['roleId'] = ''
            slot['file'] = ''
            slot['userid'] = 0
            plan['emptiedSlots'].append(idx)
        else:
            slot['roleId'] = ''
            slot['file'] = ''
            slot['userid'] = 0
    rec['active'] = active
    if not active_role_id:
        # active slot 是空的：active_role_id 留空，等建号
        plan['warnings'].append('active slot 没有角色，迁移后走建号流程')

    if not apply:
        return {'ok': True, 'dryRun': True, 'plan': plan}

    try:
        bdir = _backup(here)
    except Exception as e:                              # noqa: BLE001
        return {'ok': False, 'error': '备份失败：%s' % e}
    try:
        account_dir = os.path.join(here, 'data', 'users', account_id)
        os.makedirs(account_dir, exist_ok=True)

        # 1) 角色档复制 + role meta
        for fn, rid in file_to_role.items():
            _copy_role_save(here, fn, rid)
            g = groups[fn]
            role = g['role']
            rd = os.path.join(account_dir, 'roles', rid)
            os.makedirs(rd, exist_ok=True)
            _write(os.path.join(rd, 'meta.json'), {
                'roleId': rid, 'accountId': account_id,
                'displayUserid': int(role.get('userid') or 0),
                'name': role.get('name') or '',
                'lv': role.get('lv') or 0,
                'slot': int(g['owner'].get('index') or 0),
                'createTime': int(g['owner'].get('createTime') or 0),
                'source': 'migrate',
            })

            # Before archive migration, canonical saves use a userid-derived
            # fist bucket with createTime=0. Carry it to the assigned role id.
            uid = int(role.get('userid') or 0)
            legacy_rid = ID.role_id_for(account_id, uid, fn, 0)
            for name in ('fist_main_state.json', 'fist_liangong_state.json'):
                old_fist = os.path.join(account_dir, 'roles', legacy_rid, 'state', name)
                new_fist = os.path.join(rd, 'state', name)
                old_fist_state = _read(old_fist, {}) or {}
                if (uid > 0 and isinstance(old_fist_state, dict)
                        and str(old_fist_state.get('roleUserid') or '') == str(uid)
                        and os.path.isfile(old_fist) and not os.path.exists(new_fist)):
                    os.makedirs(os.path.dirname(new_fist), exist_ok=True)
                    shutil.copy2(old_fist, new_fist)

        # 2) active 角色的 per-role state
        role_state = ''
        if active_role_id:
            role_state = os.path.join(account_dir, 'roles', active_role_id, 'state')
            os.makedirs(role_state, exist_ok=True)
            copied = []
            for name in sorted(S.ROLE_FILES):
                src = os.path.join(here, name)
                dst = os.path.join(role_state, name)
                if name in ('fist_main_state.json', 'fist_liangong_state.json') and os.path.isfile(src):
                    legacy = _read(src, {}) or {}
                    uid = (plan['roles'].get(active_role_id) or {}).get('userid')
                    if not isinstance(legacy, dict) or not uid or str(legacy.get('roleUserid') or '') != str(uid):
                        plan['warnings'].append('旧 %s 归属不明，保留原文件' % name)
                        continue
                if os.path.isfile(src) and not os.path.exists(dst):
                    shutil.copy2(src, dst)
                    copied.append(name)
                elif os.path.isfile(src):
                    plan['warnings'].append('角色已有 %s，保留现有状态' % name)
            # buffs 在旧版由 store.save_user 写在账号目录，而非服务端根目录。
            old_buffs = os.path.join(account_dir, 'buffs.json')
            new_buffs = os.path.join(role_state, 'buffs.json')
            if os.path.isfile(old_buffs) and not os.path.exists(new_buffs):
                shutil.copy2(old_buffs, new_buffs)
                copied.append('buffs.json (legacy account)')
            plan['copiedRoleState'] = copied
            plan['mixed'] = []
            for name, keep in S.MIXED_FILES.items():
                plan['mixed'].append(_split_mixed(here, account_dir, role_state, name, keep))

        # 3) 账号级文件
        for name in ('inherit_skin_state.json',):
            src = os.path.join(here, name)
            if os.path.isfile(src):
                dst = os.path.join(account_dir, name)
                shutil.copy2(src, dst)
                # ★ 迁移时清掉旧的 pending nextRole：它没有 roleId，若保留，
                #   下一次 download 会把它写到当前 active role 上，顶掉活档。
                try:
                    d = _read(dst, {}) or {}
                    if active_role_id:
                        d['legacyRoleId'] = active_role_id
                    for p in (d.get('players') or {}).values():
                        if isinstance(p, dict):
                            p['nextRole'] = None
                            p['heir'] = None
                            p.pop('heirName', None)
                    _write(dst, d)
                    plan['warnings'].append('inherit_skin.nextRole 已清空（旧待领继承人保留在备份里）')
                except Exception as e:             # noqa: BLE001
                    plan['warnings'].append('清理 nextRole 失败：%s' % e)

        # 3.1) 钱包分桶：账号币种（元宝）留 currencies，其余进当前角色桶
        try:
            import fz_api.wallet as _W
            wp = os.path.join(account_dir, 'wallet.json')
            w = _read(wp, None)
            if isinstance(w, dict) and active_role_id:
                cur = w.get('currencies') if isinstance(w.get('currencies'), dict) else {}
                acct = {k: v for k, v in cur.items() if k in _W.ACCOUNT_CURRENCIES}
                role = {k: v for k, v in cur.items() if k not in _W.ACCOUNT_CURRENCIES}
                roles = w.get('roles') if isinstance(w.get('roles'), dict) else {}
                rb = roles.get(active_role_id) if isinstance(roles.get(active_role_id), dict) else {}
                rc = rb.get('currencies') if isinstance(rb.get('currencies'), dict) else {}
                # 已有分桶时以分桶为准，避免二次迁移把账号元宝又搬回角色
                if rc:
                    role = {**role, **rc}
                rb['currencies'] = role
                roles[active_role_id] = rb
                w['roles'] = roles
                w['currencies'] = acct
                w['schema_version'] = _W.SCHEMA_VERSION
                _write(wp, w)
                plan['walletSplit'] = {'account': sorted(acct), 'role': sorted(role)}
        except Exception as e:                     # noqa: BLE001
            raise RuntimeError('钱包分桶失败：%s' % e) from e

        # 4) active_role.json
        if active_role_id:
            ID.write_json_atomic(os.path.join(account_dir, 'active_role.json'), {
                'roleId': active_role_id, 'slot': int(active or 0),
                'userid': int((plan['roles'].get(active_role_id) or {}).get('userid') or 0),
                'save': active_role_id + '.json',
                'updated': int(time.time()),
                'source': 'migrate',
            })

        # 5) account_archive_state（account_id 副本；旧键保留）
        accs = st.setdefault('accounts', {})
        accs[account_id] = rec
        _write(os.path.join(here, 'account_archive_state.json'), st)

        # 6) 最后写 identity.json
        ident.update({
            'version': 1,
            'accountId': account_id,
            'scopeMigration': 'done',
            'migratedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'roles': plan['roles'],
            'backup': os.path.basename(bdir),
        })
        ID.save_identity(here, ident)

        plan['backup'] = bdir
        plan['ok'] = True
        _write(os.path.join(bdir, 'MIGRATION_REPORT.json'), plan)
        return plan
    except Exception as e:                              # noqa: BLE001
        try:
            restored = rollback(here, bdir)
            if not restored.get('ok'):
                raise RuntimeError(restored.get('error') or '未知错误')
        except Exception as rollback_error:             # noqa: BLE001
            return {'ok': False, 'error': str(e), 'backup': bdir,
                    'rollbackError': str(rollback_error)}
        return {'ok': False, 'error': str(e), 'backup': bdir}


def rollback(here: str, backup: str) -> dict:
    """从迁移备份恢复旧文件，并删除 identity.json（回到旧路径）。"""
    here = os.path.abspath(here)
    backup = os.path.abspath(backup)
    if not os.path.isdir(backup):
        return {'ok': False, 'error': '备份目录不存在：%s' % backup}
    meta = _read(os.path.join(backup, 'BACKUP_META.json'), None)
    backup_users = os.path.join(backup, 'users')
    users = os.path.join(here, 'data', 'users')
    # 清理本次迁移生成的 active 指针，再从备份覆盖恢复；不能保留新指针。
    account = _md5_key()
    target = os.path.join(users, account, 'active_role.json')
    original = os.path.join(backup_users, account, 'active_role.json')
    if os.path.isfile(target) and not os.path.isfile(original):
        os.remove(target)
    for n in os.listdir(backup):
        if n in ('BACKUP_META.json', 'MIGRATION_REPORT.json'):
            continue
        src = os.path.join(backup, n)
        dst = users if n == 'users' else os.path.join(here, n)
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif os.path.isfile(src):
            shutil.copy2(src, dst)
    if isinstance(meta, dict) and not meta.get('hadAccountArchive'):
        p = os.path.join(here, 'account_archive_state.json')
        if os.path.isfile(p):
            os.remove(p)
    if not os.path.isfile(os.path.join(backup, 'identity.json')):
        try:
            os.remove(ID.identity_path(here))
        except FileNotFoundError:
            pass
    return {'ok': True, 'restored': backup}


def maybe_auto(here: str, flag: str = '') -> dict:
    """服务端启动时调用：只有显式标记/环境变量才自动迁移。"""
    if ID.load_identity(here).get('scopeMigration') == 'done':
        return {'ok': True, 'skipped': 'already migrated'}
    on = os.environ.get('FZ_ROLE_MIGRATE') == '1'
    if flag and os.path.isfile(os.path.join(here, flag)):
        on = True
    if not on:
        return {'ok': True, 'skipped': 'auto migration disabled'}
    return migrate(here, apply=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--here', default='.', help='jhserver 根目录')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--rollback', default='', metavar='BACKUP_DIR')
    a = ap.parse_args(argv)
    if a.rollback:
        print(json.dumps(rollback(a.here, a.rollback), ensure_ascii=False, indent=1))
        return 0
    r = migrate(a.here, apply=a.apply, force=a.force)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get('ok') else 1


if __name__ == '__main__':
    raise SystemExit(main())
