# -*- coding: utf-8 -*-
"""身份与角色作用域 —— **唯一**的 account_id / role_id / active 指针解析处。

背景（2026-10-27）
------------------
改造前私服有**三套 id** 同时当键：

* `PRIVATE_UUID` / `PRIVATE_USERID` 常量（`role_data.py` / `account_archive.py` /
  `fz_boot_server.py` 三份副本）；
* `canonicalKey = md5(uuid|userid)[:16]`，既当账号键又当角色档文件名；
* 角色档里的 `userid`（实测 783787，与上面的 783783 不相等）。

结果：多存档位共用一份文件、切换存档位互相覆盖、`ArchiveLayer` 把当前位显示成“未使用”。

本模块把身份收敛成三层：

    account_id   账号键（默认沿用 canonicalKey，保证 data/users/<key> 不搬家）
    role_id      角色键（服务端签发，每个角色/每一代一个）
    display_userid  客户端显示/比较用的 userid（保留原值，不参与账本键）

存档位（slot）只是账号级 UI 状态，`slot.roleId` 指向角色；`active_role.json`
记录当前正在玩的角色。所有 per-role 服务端账本都落在
`data/users/<account_id>/roles/<role_id>/state/`。

迁移开关
--------
`identity.json` 里的 `scopeMigration == 'done'` 是**总开关**：

* 未迁移：所有读写仍走旧根目录，行为与改造前完全一致；
* 迁移后：`fz_api/scopes.py` 按新目录路由，旧根文件只在“读不到新文件”时兜底。

这样代码可以先入库，迁移脚本再决定何时切。
"""
from __future__ import annotations

import hashlib
import json
import os
import time

#: 旧常量只作为**迁移别名**存在，不再参与任何新账本键。
PRIVATE_UUID = 'guanfangd5056b85e3c2fffc729191fd'
PRIVATE_USERID = 783783

#: 旧 canonicalKey（md5(PRIVATE_UUID|PRIVATE_USERID)[:16]）—— 账号默认键。
LEGACY_ACCOUNT_ID = hashlib.md5(
    ('%s|%s' % (PRIVATE_UUID, PRIVATE_USERID)).encode('utf-8')).hexdigest()[:16]

IDENTITY_FILE = 'identity.json'
ACTIVE_FILE = 'active_role.json'


# ---------------------------------------------------------------------------
# 路径 / 读写
# ---------------------------------------------------------------------------
def here_of(ctx=None) -> str:
    """服务端根目录。`ctx.deps['here']` 优先（测试/多实例），否则按模块位置推。"""
    h = None
    try:
        h = (ctx.deps or {}).get('here') if ctx is not None else None
    except Exception:                              # noqa: BLE001
        h = None
    return h or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:                              # noqa: BLE001
        return default


def _fsync_dir(path):
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _replace_with_retry(tmp, path, attempts=40):
    """Replace with a short Windows retry window.

    ``os.replace`` raises ``PermissionError`` when another thread has the
    target open for reading.  The server is a ThreadingHTTPServer and several
    tests intentionally race a save with a read; the target is closed within
    milliseconds, so retry instead of failing a valid write.
    """
    for attempt in range(attempts):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if attempt + 1 >= attempts:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise
            time.sleep(0.01 * min(attempt + 1, 10))


def write_json_atomic(path, obj) -> None:
    """临时文件 + fsync + os.replace；与 `role_data.write_json_atomic` 同口径。"""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    _replace_with_retry(tmp, path)
    if d:
        _fsync_dir(d)


# ---------------------------------------------------------------------------
# identity.json
# ---------------------------------------------------------------------------
def identity_path(here=None) -> str:
    return os.path.join(here or here_of(), IDENTITY_FILE)


def load_identity(here=None) -> dict:
    """读 `identity.json`；不存在时返回**内存默认值**（不落盘，等迁移脚本写）。"""
    d = _read_json(identity_path(here), {}) or {}
    if not isinstance(d, dict):
        d = {}
    d.setdefault('version', 1)
    d.setdefault('accountId', LEGACY_ACCOUNT_ID)
    d.setdefault('legacyUuid', PRIVATE_UUID)
    d.setdefault('legacyUserid', PRIVATE_USERID)
    d.setdefault('scopeMigration', 'pending')
    return d


def save_identity(here, d) -> None:
    write_json_atomic(identity_path(here), d)


def account_id(ctx=None) -> str:
    """账号键 —— 迁移后以 `identity.json` 为准；迁移前回落到 canonicalKey。"""
    v = str((load_identity(here_of(ctx)) or {}).get('accountId') or '').strip()
    return v or LEGACY_ACCOUNT_ID


def account_dir(ctx=None) -> str:
    return os.path.join(here_of(ctx), 'data', 'users', account_id(ctx))


def is_migrated(ctx=None) -> bool:
    return str((load_identity(here_of(ctx)) or {}).get('scopeMigration') or '') == 'done'


# ---------------------------------------------------------------------------
# active_role.json
# ---------------------------------------------------------------------------
def active_path(ctx=None) -> str:
    return os.path.join(account_dir(ctx), ACTIVE_FILE)


def _archive_account(ctx=None) -> dict:
    """`account_archive_state.json` 里当前账号的记录（只读）。"""
    here = here_of(ctx)
    st = _read_json(os.path.join(here, 'account_archive_state.json'), {}) or {}
    accs = st.get('accounts') if isinstance(st, dict) else None
    if not isinstance(accs, dict) or not accs:
        return {}
    aid = account_id(ctx)
    a = accs.get(aid)
    if not isinstance(a, dict):
        # 迁移前 accounts 仍按 PRIVATE_UUID 键；单账号时取唯一一个。
        a = next(iter(accs.values())) if len(accs) == 1 else None
    return a if isinstance(a, dict) else {}


def _legacy_active(ctx=None) -> dict:
    """迁移前从 `account_archive_state.json` 推导 active（只读，不落盘）。

    这样即使 `active_role.json` 还没生成，`role_save_path()` 也能指到
    正在玩的那份档（旧行为：canonical 文件 / 当前 slot.file）。
    """
    a = _archive_account(ctx)
    if not a:
        return {}
    active = a.get('active') or 0
    slot = None
    for s in a.get('slots') or []:
        if isinstance(s, dict) and int(s.get('index') or 0) == int(active or 0):
            slot = s
            break
    if not isinstance(slot, dict):
        return {}
    rid = str(slot.get('roleId') or '').strip()
    fn = os.path.basename(str(slot.get('file') or '').strip())
    if not rid and fn:
        rid = role_id_for(account_id(ctx), slot.get('userid'), fn,
                          slot.get('createTime'))
    return {'roleId': rid or 'legacy', 'slot': int(active or 0),
            'userid': int(slot.get('userid') or 0),
            'save': fn or ((rid or 'legacy') + '.json'),
            'source': 'legacy-archive'}


def _int0(value) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def reconcile_active_userid(userid, ctx=None) -> dict:
    """把 active_role.json 校正到上传角色的 userid（只在能确认时改）。

    ★ 2026-11-20（玩家反馈：新版本导入存档提示「存档属于其他角色」）：
      `active_role.json` 可能残留一个**不在 slots 里**的 roleId（实测
      `r-old`/userid=101），而 `account_archive_state.json` 的 active slot
      仍是真角色。上传校验用 `active_userid()` 对比角色档 userid ⇒ 必然 409。
      这里只在上传者 userid 能对应到档案槽时改正指针；新建角色位时客户端
      `active_role.json` 会先于档案槽写入（userid 还不在任何槽里），因此不会
      被旧槽抢占 —— 这保证了第二角色首档流程不受影响。
    """
    try:
        uid = int(userid or 0)
    except (TypeError, ValueError):
        return {}
    if not uid:
        return {}
    d = _read_json(active_path(ctx), {}) or {}
    if not isinstance(d, dict):
        d = {}
    try:
        cur_uid = int(d.get('userid') or 0)
    except (TypeError, ValueError):
        cur_uid = 0
    a = _archive_account(ctx)
    slots = [s for s in (a.get('slots') or []) if isinstance(s, dict)]
    if not slots:
        return d
    active_idx = _int0(a.get('active'))

    def _slot_uid(slot):
        try:
            return int(slot.get('userid') or 0)
        except (TypeError, ValueError):
            return 0

    # 同一 userid 可能对应多个槽（legacyAliasOf 共用角色）。优先当前 active
    # 槽，其次第一个带 roleId 的槽，避免把角色指到空别名槽。
    ordered = sorted(slots, key=lambda s: (
        _int0(s.get('index')) != active_idx,
        not str(s.get('roleId') or '')))
    cur_rid = str(d.get('roleId') or '').strip()
    cur_slot = next((s for s in ordered
                     if str(s.get('roleId') or '') == cur_rid), None) if cur_rid else None

    # 1) 当前指针本身有效：只修同一角色的 userid/文件，**绝不切换角色**。
    #    否则「切到 B 后 A 的延迟上传」会把 active 抢回 A，突破原有防覆盖。
    if cur_slot is not None:
        slot_uid = _slot_uid(cur_slot)
        # 上传者必须属于当前角色；否则这是另一个角色的延迟上传，不改指针。
        if slot_uid and uid != slot_uid:
            return d
        fn = os.path.basename(str(cur_slot.get('file') or '').strip()) \
            or (cur_rid + '.json')
        # 槽 userid 缺失时优先保留现存指针 userid；只有两者都为空才采信上传者，
        # 避免拿一个无档案 uid 的槽给另一角色的延迟上传开门。
        new_uid = slot_uid or cur_uid or uid
        if cur_uid == new_uid and str(d.get('save') or '') == fn:
            return d
        d = dict(d)
        d.update({'slot': _int0(cur_slot.get('index')),
                  'userid': new_uid, 'save': fn,
                  'source': 'reconcile-upload', 'updated': int(time.time())})
        try:
            write_json_atomic(active_path(ctx), d)
        except Exception:                      # noqa: BLE001
            pass
        return d

    # 2) 当前 roleId 不在任何槽里 = 指针损坏。只有上传者 userid **确实对上
    #    档案 active 槽**时才按档案修复；对不上说明是另一个角色的延迟上传，
    #    或新建角色位尚未写槽（active_role 先写），都不许抢指针。
    arch = _legacy_active(ctx)
    arch_rid = str(arch.get('roleId') or '') if arch else ''
    target = next((s for s in ordered
                   if str(s.get('roleId') or '') == arch_rid), None) \
        if arch_rid else None
    if target is None or _slot_uid(target) != uid:
        return d
    rid = str(target.get('roleId') or '').strip()
    fn = os.path.basename(str(target.get('file') or '').strip()) or (rid + '.json')
    d = dict(d)
    d.update({'roleId': rid, 'slot': _int0(target.get('index')),
              'userid': _slot_uid(target), 'save': fn,
              'source': 'reconcile-upload', 'updated': int(time.time())})
    try:
        write_json_atomic(active_path(ctx), d)
    except Exception:                          # noqa: BLE001
        pass
    return d


def active(ctx=None) -> dict:
    # 迁移回滚后不能再使用迁移期间留下的角色指针。
    if not is_migrated(ctx):
        return _legacy_active(ctx) or {
            'roleId': LEGACY_ACCOUNT_ID,
            'save': LEGACY_ACCOUNT_ID + '.json',
            'source': 'legacy-canonical',
        }
    d = _read_json(active_path(ctx), {}) or {}
    if isinstance(d, dict) and d.get('roleId'):
        return d
    return _legacy_active(ctx) or {}


def set_active(ctx=None, role_id=None, slot=None, userid=None, save_file=None) -> dict:
    # 对账及存档操作持同一账号钱包锁，切角不能让其半途改写另一角色。
    from fz_api import wallet
    with wallet._wallet_lock(ctx):
        d = active(ctx)
        if role_id is not None:
            d['roleId'] = str(role_id)
        if slot is not None:
            d['slot'] = int(slot)
        if userid is not None:
            d['userid'] = int(userid)
        if save_file is not None:
            d['save'] = os.path.basename(str(save_file))
        d['updated'] = int(time.time())
        write_json_atomic(active_path(ctx), d)
        return d


def active_role_id(ctx=None) -> str:
    return str(active(ctx).get('roleId') or 'legacy')


def active_slot(ctx=None) -> int:
    try:
        return int(active(ctx).get('slot') or 0)
    except (TypeError, ValueError):
        return 0


def active_userid(ctx=None) -> int:
    try:
        return int(active(ctx).get('userid') or 0)
    except (TypeError, ValueError):
        return 0


# ---------------------------------------------------------------------------
# role_id / 目录
# ---------------------------------------------------------------------------
def role_id_for(account: str, userid=None, save_name: str = '', create_time=0) -> str:
    """由旧身份派生一个**稳定**的 role_id（迁移用，幂等）。"""
    seed = 'role|%s|%s|%s|%s' % (
        str(account or ''), str(userid or ''), str(save_name or ''), str(create_time or ''))
    return 'r-' + hashlib.md5(seed.encode('utf-8')).hexdigest()[:12]


def new_role_id(account: str, display_userid=None) -> str:
    """新建角色的 role_id：带时间戳，保证不复用。"""
    seed = 'new|%s|%s|%s' % (str(account or ''), str(display_userid or ''),
                              str(time.time_ns()))
    return 'r-' + hashlib.md5(seed.encode('utf-8')).hexdigest()[:12]


def role_dir(ctx=None, role_id=None) -> str:
    return os.path.join(account_dir(ctx), 'roles', str(role_id or active_role_id(ctx)))


def role_state_dir(ctx=None, role_id=None) -> str:
    return os.path.join(role_dir(ctx, role_id), 'state')


def role_state_path(ctx, name: str, role_id=None) -> str:
    return os.path.join(role_state_dir(ctx, role_id), name)


def role_meta_path(ctx=None, role_id=None) -> str:
    return os.path.join(role_dir(ctx, role_id), 'meta.json')


def save_dir(ctx=None) -> str:
    return os.path.join(here_of(ctx), 'saves')


def role_save_path(ctx=None, role_id=None) -> str:
    """角色档路径。

    * `role_id` 为空：取 active 指针（`save` 文件名优先，兼容旧 canonical 名）；
    * 指定 `role_id`：`saves/<role_id>.json`。
    """
    sd = save_dir(ctx)
    if role_id is None:
        d = active(ctx)
        fn = os.path.basename(str(d.get('save') or '').strip())
        rid = str(d.get('roleId') or 'legacy')
        cands = []
        if fn:
            cands.append(os.path.join(sd, fn))
        cands.append(os.path.join(sd, rid + '.json'))
        for p in cands:
            if os.path.exists(p):
                return p
        # ★ 2026-11-25（接口审计 role-scope-04）：active_role.json 可能残留
        #   不在 slots 里的指针（旧档/旧导入）。回退到账号存档位里该 slot 的
        #   真实文件；都找不到才返回原候选（由下载端回 errcode=1）。
        try:
            ast = _read_json(os.path.join(here_of(ctx), 'account_archive_state.json'), {})
            a = ((ast.get('accounts') or {}).get(account_id(ctx)) or {})
            slot_no = int(d.get('slot') or 0)
            slot = next((s for s in (a.get('slots') or [])
                         if int(s.get('index') or 0) == slot_no), None)
            if isinstance(slot, dict):
                for f in (slot.get('file'), (str(slot.get('roleId') or '') + '.json')):
                    f = os.path.basename(str(f or ''))
                    if f:
                        p = os.path.join(sd, f)
                        if os.path.exists(p):
                            return p
        except Exception:                          # noqa: BLE001
            pass
        return cands[0]
    return os.path.join(sd, str(role_id) + '.json')


def legacy_save_path(ctx=None) -> str:
    """旧 canonical 档路径（迁移前唯一的那份）。"""
    return os.path.join(save_dir(ctx), LEGACY_ACCOUNT_ID + '.json')
