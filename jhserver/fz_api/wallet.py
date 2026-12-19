# -*- coding: utf-8 -*-
"""统一钱包 —— 全私服**唯一**的货币记录处（2026-10-21 用户要求「统一记录处」）

背景
----
改造前货币散在 **6 个文件**里，同一个"元宝"可能有三份数：

| 记录处 | 内容 | 谁在读 |
| :--- | :--- | :--- |
| `homeland_state.json["currency"]` | 元宝/银票/碎银/武学要领/醉仙武意/贡献点 | `items_currency`、`homeland_land`、`homeland_life`、`fist_*`、`content_fill`、`bridge_bank`、宿主 `_purse_currency` |
| `activities_state.json` | 夺宝令/名物券/香囊钥匙/鞭炮 | `activities.py` |
| `misc_extra_state.json` | 门派材料 donate/renown/gbpoint… | `misc_extra.py` |
| `misc_state.json` | 冥币 | `misc_systems.py` |
| `teacherbuild_state.json` | 按门派的 gbpoint/sgbpoint… | `teacher_build.py` |
| `data/users/<uuid>/wallet.json` | 框架（曾经是过期快照） | 无 |

本模块把**玩家个人货币**统一到 `data/users/<uuid>/wallet.json`（按账号隔离），
并在**第一次访问**时把 `homeland_state.json["currency"]` 的实时值搬进来。

设计
----
* **单一真源**：`wallet.json["currencies"]`。所有读写都走 `get/set/add/spend`。
* **按账号隔离**：账号 = 请求头 `uuid`（`fz_api.store.account_id`）。
* **一次性迁移**：`migrated_at` 标记；迁移只覆盖一次，之后旧文件不再参与。
* **审计**：每次变动追加流水（最近 500 条）+ `audit.log`。
* **不透支**：`spend` 余额不足返回 `None`，绝不写成负数。
* **未知币种拒绝**：`add` 只接受 `store.CURRENCIES` 里的 id，
  避免"拼错一个键就静默建出新币种"。

不归本模块管的
--------------
`teacherbuild_state.json` 里的 `gbpoint/sgbpoint/...` 是 **门派 × 玩家** 的二维账
（同一玩家在不同门派有不同的贡献），不是"玩家钱包"；它继续留在原处，
但**必须**通过 `wallet.add` 的总额校验来发放（见 `teacher_build` 的调用方）。
"""
from __future__ import annotations

import functools
import hashlib
import json
import math
import os
import threading
import time
import weakref

import fz_api.store as ST

WALLET_NAME = ST.WALLET          # 'wallet' → data/users/<uuid>/wallet.json

#: 迁移标记键
_MIGRATED = 'migrated_from_homeland'

#: 旧钱袋文件（只读，迁移后不再写）
LEGACY_HOME = 'homeland_state.json'

#: ★ 2026-10-27：账号级币种（重置角色/传承都保留）。
#: 其余币种是**角色级**，迁到 `wallet.json.roles[<role_id>]` 分桶；
#: 重置只清当前 role 的桶，切换存档位不会串钱。
ACCOUNT_CURRENCIES = ('yuanbao',)

#: `wallet.json` 结构版本：2 = 分桶（currencies 账号 + roles 角色）
SCHEMA_VERSION = 2

#: ★ 2026-11-25 复查：钱包币值上限与角色档 `role_data.ROLE_NUM_ABS_MAX`
#: 同口径。下发路径的顺序是「先净化角色档 → 再投影钱包」，若钱包允许
#: 1e13/10^30，投影会把超上限值重新写回响应，而 `_save_write_atomic`
#: 落盘时又夹到 1e12 ⇒ 响应/落盘/钱包三处不一致。
WALLET_VALUE_MAX = 10 ** 12


def huashan_ref(trans_id):
    return 'huashan:' + hashlib.sha256(str(trans_id).encode('utf-8')).hexdigest()


def npc_ref(trans_id):
    """新式 NPC 商人一次购买的流水引用（与 `map_shop_state.npc_orders` 的收据配对）。

    ★ 2026-11-15（「跟城市商家买完东西，再点排名就报货币尚未对账」）：
      `buy_npc_goods` 在服务端真扣碎银，而客户端 `NpcMapBagLayer` 在关窗时
      还会把**同一笔**扣款写回角色档（`connectToUserData` 的 currency 累加）
      ⇒ 上传时的本地增量与钱包里那笔"来路不明"的服务端流水撞车，
      对账直接 409。给这笔扣款打 ref、并把收据记进 `npc_orders` 后，
      `reconcile_wallet_from_role` 就能认出它是**已结算的购买**而不是并发改动。
    """
    return 'npc:' + hashlib.sha256(str(trans_id).encode('utf-8')).hexdigest()


def _tag_safe(tag):
    """ref 里的标签只留 `[a-z0-9_]`，最多 12 个字符（对账正则按这个形态校验）。"""
    out = ''.join(ch for ch in str(tag or '') if ch.isalnum() or ch == '_').lower()
    return out[:12] or 'settle'


def echoed_ref(tag='purchase'):
    """「客户端会把服务端余额写回角色档」的流水引用 `echoed:<tag>:<16hex>`。

    ★ 2026-11-15（advisory 复查）：`buy_merchant_goods` 的扣款以前**不带 ref**，
      只靠"余额恰好等于钱包"躲开 409；买完未上传又有本地货币变化就复发。
      现在凡属这一类（客户端回声）的服务端变动都打 `echoed:`：
      对账时从本地增量里**减掉**它，钱包不动。
    """
    import secrets
    return 'echoed:%s:%s' % (_tag_safe(tag), secrets.token_hex(8))


def silent_ref(tag='fee'):
    """「服务端扣了、客户端不会回声」的流水引用 `silent:<tag>:<16hex>`。

    这类只从 `unknown` 里排除，**不能**从本地增量里减（客户端压根没加）。
    """
    import secrets
    return 'silent:%s:%s' % (_tag_safe(tag), secrets.token_hex(8))


def merchant_purchase_ref():
    """兼容别名：新式商店结算（`buy_merchant_goods`）→ `echoed:merchant:*`。"""
    return echoed_ref('merchant')


def merchant_fee_ref():
    """兼容别名：商店刷新费 → `silent:fee:*`。"""
    return silent_ref('fee')


def npc_purchase_ref(trans_id):
    """NPC 商人购买：`echoed:npc_<sha8>:<16hex>`（收据另记 `npc_orders`）。"""
    import secrets
    tail = hashlib.sha256(str(trans_id).encode('utf-8')).hexdigest()[:8]
    return 'echoed:npc_%s:%s' % (tail, secrets.token_hex(8))

# 同一钱包的读、迁移和修改必须处于同一临界区；不同账号互不阻塞。
try:
    _wallet_locks
    _wallet_locks_guard
except NameError:
    _wallet_locks = weakref.WeakValueDictionary()
    _wallet_locks_guard = threading.Lock()


def _wallet_lock(ctx):
    path = os.path.normcase(os.path.abspath(ST.user_path(ctx, WALLET_NAME)))
    with _wallet_locks_guard:
        lock = _wallet_locks.get(path)
        if lock is None:
            lock = threading.RLock()
            _wallet_locks[path] = lock
        return lock


def _locked_wallet(fn):
    @functools.wraps(fn)
    def locked(ctx, *args, **kwargs):
        with _wallet_lock(ctx):
            return fn(ctx, *args, **kwargs)
    return locked


def _buckets(ctx, w):
    """确保 `roles` 结构存在；返回 (账号币种 dict, 当前角色币种 dict)。"""
    cur = w.get('currencies')
    if not isinstance(cur, dict):
        cur = {}
    w['currencies'] = cur
    roles = w.get('roles')
    if not isinstance(roles, dict):
        roles = {}
    w['roles'] = roles
    try:
        import fz_api.identity as _ID
        rid = _ID.active_role_id(ctx)
    except Exception:                              # noqa: BLE001
        rid = 'legacy'
    rb = roles.get(rid)
    if not isinstance(rb, dict):
        rb = {}
    rc = rb.get('currencies')
    if not isinstance(rc, dict):
        rc = {}
    rb['currencies'] = rc
    roles[rid] = rb
    return cur, rc


def _role_bucket(ctx, w, kind):
    """某个币种该落哪个桶。未迁移时退回旧平铺结构。"""
    if kind in ACCOUNT_CURRENCIES:
        return _buckets(ctx, w)[0]
    try:
        import fz_api.identity as _ID
        if not _ID.is_migrated(ctx):
            return _buckets(ctx, w)[0]
    except Exception:                              # noqa: BLE001
        return _buckets(ctx, w)[0]
    return _buckets(ctx, w)[1]


def _normalize_balance(value):
    """把币值归一成 `(整数, 原值是否可用, 是否改动)`。

    “可用”= 可解析为有限非负数（含小数/数字字符串）。这类值只做
    floor + 上限夹取，**不再**用角色档镜像覆盖；只有不可用值
    （bool / NaN / inf / 对象 / 负数 / 坏字符串）才需要兜底。
    币种一律整数，客户端显示用 mathFloor；非负 float 截断 == 向下取整。
    """
    if isinstance(value, bool):
        return 0, False, True
    if isinstance(value, int):
        if value < 0:
            return 0, False, True
        if value > WALLET_VALUE_MAX:
            return WALLET_VALUE_MAX, True, True
        return value, True, False
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0, False, True
    if not math.isfinite(number):
        return 0, False, True
    if number < 0:
        return 0, False, True
    return int(min(number, WALLET_VALUE_MAX)), True, True


def _repair_value(value):
    """兼容旧调用：返回 `(归一值, 是否改动)`。"""
    normalized, _valid, changed = _normalize_balance(value)
    return normalized, changed


def _slot_save_path(ctx, role_id):
    """从账号存档位状态解析 `<roleId>` 的实际文件名。

    `identity.active.save` / `account_archive_state.slots[*].file` 允许
    与 roleId 不同的文件名（预迁移设备档、导入档）。兜底不能只看
    `saves/<roleId>.json`，否则会读空后把坏值清零。
    """
    try:
        import fz_api.identity as _ID
        p = os.path.join(_ID.here_of(ctx), 'account_archive_state.json')
        with open(p, encoding='utf-8') as f:
            st = json.load(f)
        acct = _ID.account_id(ctx)
        acc = ((st.get('accounts') or {}).get(acct) or {})
        for slot in acc.get('slots') or []:
            if (str(slot.get('roleId') or '') == str(role_id)
                    and slot.get('file')):
                return os.path.join(_ID.save_dir(ctx),
                                    os.path.basename(str(slot['file'])))
    except Exception:                              # noqa: BLE001
        return ''
    return ''


def _role_currency_fallback(ctx, role_id=None):
    """钱包坏值时，用**对应角色档**的同名字段兜底（角色币种/元宝都可）。

    ★ 2026-11-25 复查：
      * active 角色优先用 `role_save_path(ctx)`（遵循 active.save 文件名），
        不再固定拼 `saves/<roleId>.json`；
      * 其它角色先从存档位状态解析 slot.file，再退回 `<roleId>.json`；
      * 活档读不到时再试 `<path>.lastgood`（第 49 轮已有该备份）。
    """
    paths = []
    try:
        import fz_api.identity as _ID
        active_rid = str(_ID.active_role_id(ctx) or '')
        if role_id is None or str(role_id) == active_rid:
            paths.append(_ID.role_save_path(ctx))
        else:
            custom = _slot_save_path(ctx, role_id)
            if custom:
                paths.append(custom)
            paths.append(_ID.role_save_path(ctx, role_id))
    except Exception:                              # noqa: BLE001
        pass
    seen = set()
    for path in paths:
        if not path or path in seen:
            continue
        seen.add(path)
        for cand in (path, path + '.lastgood'):
            try:
                with open(cand, encoding='utf-8') as f:
                    doc = json.load(f)
            except Exception:                      # noqa: BLE001
                continue
            role = doc[0] if isinstance(doc, list) and doc else doc
            if isinstance(role, dict):
                return role
    return {}


def _wallet_recovery_value(w, role_id, key):
    """坏币值的服务端可信恢复源：钱包流水 after → 已发基线 wallet。

    角色档镜像由 `repair_balances` 在可信源都缺失时再读；这里不碰存档。
    """
    scope = 'account' if key in ACCOUNT_CURRENCIES else 'role'
    rid = str(role_id or '')
    log = w.get('log')
    if isinstance(log, list):
        for entry in reversed(log[-500:]):
            if not isinstance(entry, dict) or entry.get('cur') != key:
                continue
            if (entry.get('scope') or scope) != scope:
                continue
            if scope == 'role' and str(entry.get('roleId') or '') != rid:
                continue
            value, valid, _ = _normalize_balance(entry.get('after'))
            if valid:
                return value
    try:
        rec = (w.get('roleWalletSync') or {}).get(rid) or {}
        value, valid, _ = _normalize_balance((rec.get('wallet') or {}).get(key))
        if valid:
            return value
    except Exception:                              # noqa: BLE001
        pass
    return None


def repair_balances(w, role_fallback=None):
    """修复钱包所有桶里的坏币值，返回改动数量（调用方负责 `_save`）。

    ★ 2026-11-25 复查：
      * 只有**不可用**的原值才兜底；可解析的 float/字符串只 floor/夹取，
        不再被角色档里的旧镜像覆盖（钱包是唯一权威）；
      * 兜底顺序：钱包流水 after → 已发基线 → 角色档镜像；
        有未决冲突（409 隔离）的角色档不读，避免把被拒余额写成权威；
      * 每次修复写钱包流水并递增 sequence，便于对账/审计；
      * 币值统一夹在 [0, WALLET_VALUE_MAX]。
    """
    changed = 0
    unresolved = w.get('unresolvedRoleWalletConflicts')
    unresolved = unresolved if isinstance(unresolved, dict) else {}
    seq = int(w.get('walletMutationSequence') or 0)

    def record(rid, key, old, new):
        nonlocal seq
        seq += 1
        w['walletMutationSequence'] = seq
        delta = ((new - old) if isinstance(old, int) and not isinstance(old, bool)
                 else 0)
        w.setdefault('log', []).append({
            'ts': int(time.time()), 'op': 'repair', 'cur': key,
            'delta': int(delta), 'after': int(new),
            'ref': 'repair:bad-wallet-value',
            'scope': 'account' if key in ACCOUNT_CURRENCIES else 'role',
            'roleId': str(rid or ''), 'sequence': seq,
        })

    def fix(bucket, role_id):
        nonlocal changed
        fallback = None
        for key, value in list(bucket.items()):
            new, valid, changed_one = _normalize_balance(value)
            if not changed_one:
                continue
            if not valid:
                recovered = _wallet_recovery_value(w, role_id, key)
                if (recovered is None and role_fallback is not None and
                        str(role_id or '') not in unresolved):
                    if fallback is None:
                        try:
                            fallback = role_fallback(role_id) or {}
                        except Exception:      # noqa: BLE001
                            fallback = {}
                    fb, fb_valid, _ = _normalize_balance(fallback.get(key))
                    if fb_valid:
                        recovered = fb
                if recovered is not None:
                    new = recovered
            record(role_id, key, value, new)
            bucket[key] = new
            changed += 1

    cur = w.get('currencies')
    if isinstance(cur, dict):
        fix(cur, None)
    roles = w.get('roles')
    if isinstance(roles, dict):
        for rid, rec in roles.items():
            if isinstance(rec, dict) and isinstance(rec.get('currencies'), dict):
                fix(rec['currencies'], rid)
    return changed


def _ctx_ok(ctx):
    return ctx is not None


def _load(ctx):
    w = ST.load_user(ctx, WALLET_NAME, {})
    cur = w.get('currencies')
    if not isinstance(cur, dict):
        cur = {}
    w['currencies'] = cur
    try:
        import fz_api.identity as _ID
        migrated = _ID.is_migrated(ctx)
    except Exception:                              # noqa: BLE001
        migrated = False
    if migrated:
        acct, role = _buckets(ctx, w)
        for k in ST.CURRENCIES:
            if k in ACCOUNT_CURRENCIES:
                acct.setdefault(k, 0)
            else:
                role.setdefault(k, 0)
        w['schema_version'] = SCHEMA_VERSION
    else:
        for k in ST.CURRENCIES:
            cur.setdefault(k, 0)
    repair_balances(w, lambda rid: _role_currency_fallback(ctx, rid))
    w.setdefault('log', [])
    return w


def _legacy_seed_allowed():
    """身份迁移**已执行**后，就不许再从旧钱袋重新播种。

    ★ 2026-10-21（审计发现）：`_migrate_once` 的"一次性"是靠 `wallet.json` 里的
      `migrated_from_homeland` 标记。可 `store.load_user()` 在文件缺失/损坏时
      静默回 `{}` ⇒ 标记消失 ⇒ **重新**从 `homeland_state.currency` 播种，
      把 72418/130350/6500 覆盖回 71763/200440/5500 —— 一次静默回滚。
      现在以**迁移状态文件**为准：它记着"已经统一过身份"，旧钱袋不再有发言权。
    """
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     'identity_migration_state.json')
    try:
        with open(p, encoding='utf-8') as f:
            return (json.load(f) or {}).get('status') != 'applied'
    except Exception:                              # noqa: BLE001
        return True


def _upgrade_flat_role_bucket(ctx, w, had_role=False):
    """v1 平铺 `currencies` → v2 角色桶（一次性）。

    ★ 2026-10-28（玩家反馈「华山隐居地/杂货集市提示碎银为 0」）：
      Role 作用域改造后，角色币种应该住 `roles[<role_id>].currencies`；
      但已有钱包是 v1 的**平铺**结构（money/yinpiao 都在 `currencies`），
      `_role_bucket` 又只读角色桶 ⇒ 玩家看到/扣费用的碎银永远是 0，
      一次性搬进尚不存在的角色桶；已有角色桶是权威值，平铺旧值不得覆盖。
    """
    # ⚠ 未迁移账号仍按 v1 平铺结构读写（`_role_bucket` 会回退账号桶），
    #   这时把角色币种搬进 roles[] 会让读路径看不到钱。
    try:
        import fz_api.identity as _ID
        if not _ID.is_migrated(ctx):
            return False
    except Exception:                              # noqa: BLE001
        return False
    cur = w.get('currencies')
    if not isinstance(cur, dict):
        return False
    acct, role = _buckets(ctx, w)
    changed = False
    for k in list(cur.keys()):
        if k in ACCOUNT_CURRENCIES:
            continue
        try:
            nv = int(cur.get(k) or 0)
        except (TypeError, ValueError):
            nv = 0
        try:
            old = int(role.get(k) or 0)
        except (TypeError, ValueError):
            old = 0
        if not had_role and nv > old:
            role[k] = nv
        elif had_role and nv != old:
            rid = _ID.active_role_id(ctx)
            evidence = w.setdefault('unresolvedFlatRoleCurrencies', {}).setdefault(rid, {})
            evidence[k] = nv
            import sys
            print('[wallet] 旧平铺币种 %s 与角色余额冲突，已保留旧值供核对' % k,
                  file=sys.stderr)
        cur.pop(k, None)          # 角色币种不再留在账号桶
        changed = True
    if changed:
        w['schema_version'] = SCHEMA_VERSION
    return changed


def _role_currency_from_save(ctx):
    """读当前角色档里的货币字段（`role_data.PROJECT_KEYS`）。"""
    try:
        import fz_api.role_data as _RD
        role = _RD.read_role(_RD.canonical_path(ctx))
    except Exception:                              # noqa: BLE001
        return None
    if not isinstance(role, dict):
        return None
    return _RD._sync_values(role)


def _seed_role_from_save(ctx, w, new_role=False, new_account=False):
    """Seed only a genuinely new bucket; an existing zero is still a balance."""
    import fz_api.identity as _ID
    if not _ID.is_migrated(ctx):
        return False
    acct, role = _buckets(ctx, w)
    rec = w['roles'][_ID.active_role_id(ctx)]
    if rec.get('seededFromSaveAt'):
        return False
    eligible = new_role or rec.get('awaitingFirstSave') is True
    save_cur = _role_currency_from_save(ctx)
    if not save_cur:
        if new_role:
            rec['awaitingFirstSave'] = True
            rec['seedAccountFromFirstSave'] = bool(new_account)
        return False
    if eligible:
        for k, v in save_cur.items():
            if k in ACCOUNT_CURRENCIES:
                if (new_account or rec.get('seedAccountFromFirstSave')) and not acct.get(k):
                    acct[k] = v
            else:
                role[k] = v
    rec.pop('awaitingFirstSave', None)
    rec.pop('seedAccountFromFirstSave', None)
    rec['seededFromSaveAt'] = int(time.time()) or 1
    return True


def _migrate_once(ctx):
    """第一次访问某账号时，把旧钱袋 `homeland_state.json["currency"]` 搬进来。

    ★ 只做一次：`migrated_at` 一旦写上就不再覆盖 —— 否则以后任何一次
      读到旧文件（哪怕它已经过期）都会把钱包改回去。
    """
    w = ST.load_user(ctx, WALLET_NAME, {})
    repaired = repair_balances(w, lambda rid: _role_currency_fallback(ctx, rid))
    try:
        import fz_api.identity as _IDW
        _migrated = _IDW.is_migrated(ctx)
    except Exception:                              # noqa: BLE001
        _migrated = False
    original_cur = w.get('currencies') if isinstance(w.get('currencies'), dict) else {}
    original_currency_keys = set(original_cur)
    original_roles = w.get('roles') if isinstance(w.get('roles'), dict) else {}
    rid = _IDW.active_role_id(ctx) if _migrated else None
    had_role = rid in original_roles
    flat_role = any(k not in ACCOUNT_CURRENCIES for k in original_cur)
    new_role = _migrated and rid not in original_roles and not flat_role
    new_account = not any(k in original_cur for k in ACCOUNT_CURRENCIES)

    def _seed_empty(ww):
        """补空结构：迁移后账号桶只补账号币种，角色币种补到当前角色桶。"""
        if _migrated:
            acct, role = _buckets(ctx, ww)
            for k in ST.CURRENCIES:
                if k in ACCOUNT_CURRENCIES:
                    acct.setdefault(k, 0)
                else:
                    role.setdefault(k, 0)
            ww['schema_version'] = SCHEMA_VERSION
        else:
            cur = ww.get('currencies')
            if not isinstance(cur, dict):
                cur = {}
            for k in ST.CURRENCIES:
                cur.setdefault(k, 0)
            ww['currencies'] = cur
        ww.setdefault('log', [])
        return ww

    if not _legacy_seed_allowed() and not w.get(_MIGRATED):
        # 已统一身份、但钱包文件不见了 ⇒ **不读旧账**，只补空结构。
        w = _seed_empty(w)
        upgraded = _upgrade_flat_role_bucket(ctx, w, had_role)
        seeded = _seed_role_from_save(ctx, w, new_role, new_account)
        if upgraded or seeded or repaired:
            _save(ctx, w, 'repair bad wallet values' if repaired and not
                  (upgraded or seeded) else 'seed empty wallet from role save')
        try:
            import sys as _sys
            print('[wallet] 警告：统一身份后钱包文件缺失，已建空账（不读旧钱袋）',
                  file=_sys.stderr)
        except Exception:                          # noqa: BLE001
            pass
        return w
    if w.get(_MIGRATED):
        # ★ 必须补全结构再返回：迁移那次是直接 `ST.save_user` 写的，没走 `_load`，
        #   所以文件里可能**没有 `log` 键** ⇒ 后续 `add()` 里 `w['log'].append` 抛
        #   KeyError，被上层 `except` 吞掉后**静默回退到旧钱袋** ——
        #   表现为"钱包一直是老数、旧文件却还在变"，极难察觉。
        w = _seed_empty(w)
        # ★ 2026-10-28：v1 平铺币种搬家 + 角色桶首次从角色档播种。
        upgraded = _upgrade_flat_role_bucket(ctx, w, had_role)
        seeded = _seed_role_from_save(ctx, w, new_role, new_account)
        if upgraded or seeded or repaired:
            _save(ctx, w, 'repair bad wallet values' if repaired and not
                  (upgraded or seeded) else 'upgrade/seed role bucket')
        return w
    legacy = {}
    home = None
    # ★ `ctx` 有两种形态：`fz_api.Ctx`（有 load_json）和**裸 headers 映射**
    #   （宿主 `fz_boot_server._purse_currency` 就是把 HTTPMessage 直接传进来）。
    #   后者没有 `load_json`，必须退回直接读盘 —— 否则迁移会"什么都没搬"却打上标记。
    try:
        if hasattr(ctx, 'load_json'):
            home = ctx.load_json(LEGACY_HOME, None)
        if home is None:
            import json as _json
            import os as _os
            p = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                              LEGACY_HOME)
            with open(p, encoding='utf-8') as f:
                home = _json.load(f)
        if isinstance(home, dict) and isinstance(home.get('currency'), dict):
            legacy = home['currency']
    except Exception:                              # noqa: BLE001
        legacy = {}
    cur = w.get('currencies')
    if not isinstance(cur, dict):
        cur = {}
    for k in ST.CURRENCIES:
        cur.setdefault(k, 0)
    n = 0
    for k, v in legacy.items():
        if (k not in ST.CURRENCIES or k in original_currency_keys or
                (had_role and k not in ACCOUNT_CURRENCIES)):
            continue
        try:
            nv = int(v)
        except (TypeError, ValueError):
            continue
        # 旧文件是**实时**账本（框架那份是过期快照）⇒ 以旧文件为准覆盖一次
        if cur.get(k) != nv:
            cur[k] = nv
            n += 1
    w['currencies'] = cur
    # ★ 只有**真读到**旧账本才打标记。读不到（文件缺失/ctx 形态不支持）就保持未迁移，
    #   下次还能补 —— 否则会像本轮这样："标记写上了、一分钱没搬"。
    if isinstance(home, dict):
        w[_MIGRATED] = 1
        w['migrated_at'] = int(time.time())
    w = _seed_empty(w)
    upgraded = _upgrade_flat_role_bucket(ctx, w, had_role)
    seeded = _seed_role_from_save(ctx, w, new_role, new_account and not legacy)
    if isinstance(home, dict) or upgraded or seeded or repaired:
        _save(ctx, w, 'repair bad wallet values' if repaired and not
              (isinstance(home, dict) or upgraded or seeded)
              else 'migrate from %s' % LEGACY_HOME)
    try:
        if n and hasattr(ctx, 'log'):
            ctx.log('[钱包] 首次迁移：从 %s 搬入 %d 个币种' % (LEGACY_HOME, n))
    except Exception:                              # noqa: BLE001
        pass
    return w


def _save(ctx, w, note):
    w['currencies'] = w.get('currencies') or {}
    w['log'] = (w.get('log') or [])[-500:]
    if not ST.save_user(ctx, WALLET_NAME, w, note=note, raise_errors=True):
        raise OSError('failed to save wallet: %s' % ST.user_path(ctx, WALLET_NAME))


def _record_mutation(ctx, w, op, kind, delta, after, ref=''):
    """Append a durable, ordered mutation under the wallet lock."""
    import fz_api.identity as _ID
    rid = _ID.active_role_id(ctx)
    seq = int(w.get('walletMutationSequence') or 0) + 1
    w['walletMutationSequence'] = seq
    w['log'].append({'ts': int(time.time()), 'op': op, 'cur': kind,
                     'delta': delta, 'after': after, 'ref': str(ref)[:80],
                     'scope': 'account' if kind in ACCOUNT_CURRENCIES else 'role',
                     'roleId': rid, 'sequence': seq})
    if kind in ACCOUNT_CURRENCIES:
        for rec in (w.get('roles') or {}).values():
            if isinstance(rec, dict):
                rec.pop('seedAccountFromFirstSave', None)
    if kind not in ACCOUNT_CURRENCIES and _ID.is_migrated(ctx):
        rec = w['roles'][rid]
        if rec.pop('awaitingFirstSave', None):
            rec.pop('seedAccountFromFirstSave', None)
            rec['seededFromSaveAt'] = int(time.time()) or 1


# ---------------------------------------------------------------------------
# 对外 API
# ---------------------------------------------------------------------------
@_locked_wallet
def snapshot(ctx) -> dict:
    """全部币种余额（副本；账号桶 + 当前角色桶合并）。"""
    w = _migrate_once(ctx)
    cur, role = _buckets(ctx, w)
    out = dict(cur)
    if _role_bucket(ctx, w, 'money') is role:
        out.update(role)
    return out


@_locked_wallet
def get(ctx, kind, default=0) -> int:
    k = str(kind or '')
    if not k:
        return int(default)
    try:
        w = _migrate_once(ctx)
        return int(_role_bucket(ctx, w, k).get(k, default))
    except (TypeError, ValueError):
        return int(default)


@_locked_wallet
def set_(ctx, kind, v) -> int:
    k = str(kind or '')
    if k not in ST.CURRENCIES:
        return 0
    w = _migrate_once(ctx)
    try:
        nv = max(0, min(WALLET_VALUE_MAX, int(v)))
    except (TypeError, ValueError):
        nv = 0
    bucket = _role_bucket(ctx, w, k)
    old = int(bucket.get(k, 0))
    bucket[k] = nv
    _record_mutation(ctx, w, 'set', k, nv - old, nv)
    _save(ctx, w, 'set %s %d' % (k, nv))
    return nv


@_locked_wallet
def add(ctx, kind, n, ref='') -> int | None:
    """加（n>0）/减（n<0）。余额不足返回 None（**绝不写负数**）。"""
    k = str(kind or '')
    if k not in ST.CURRENCIES:
        return None
    try:
        n = int(n)
    except (TypeError, ValueError):
        return None
    w = _migrate_once(ctx)
    bucket = _role_bucket(ctx, w, k)
    old = int(bucket.get(k, 0))
    new = old + n
    if new < 0:
        return None
    # ★ 2026-11-25（接口审计 WALLET-05）：上限不能只在读取修复时夹。
    #   任何一次 add/set/对账写入都夹到 WALLET_VALUE_MAX，否则钱包/响应/落盘
    #   三处会分叉（下一次读取再被静默夹回 1e12）。
    if new > WALLET_VALUE_MAX:
        new = WALLET_VALUE_MAX
    bucket[k] = new
    _record_mutation(ctx, w, 'add' if n >= 0 else 'spend', k, new - old, new, ref)
    _save(ctx, w, '%s %+d %s' % (k, n, ref))
    if abs(n) >= 1000000:
        try:
            ctx.log('⚠ 货币大额变动：%s %+d → %d' % (k, n, new))
        except Exception:                          # noqa: BLE001
            pass
    return new


@_locked_wallet
def spend(ctx, kind, n, ref='') -> int | None:
    try:
        return add(ctx, kind, -abs(int(n)), ref=ref)
    except (TypeError, ValueError):
        return None


@_locked_wallet
def history(ctx, limit=50) -> list:
    return list((_migrate_once(ctx).get('log') or [])[-int(limit):])
