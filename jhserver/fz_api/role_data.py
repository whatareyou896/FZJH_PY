# -*- coding: utf-8 -*-
"""统一角色数据账 —— 全私服**唯一**的角色档读取入口（2026-10-21 用户要求）

问题
----
服务端读"玩家角色"的地方**至少 4 个**，各读各的：

| 来源 | 谁在读 | 实际状态 |
| :--- | :--- | :--- |
| `roles/full.json` | `action_festival` / `biwu` / `fist_liangong` | **本私服不存在**（那是单机包模板档） |
| `role_store/dev1.json` | `biwu` / `action_festival` | 另一份示例档 |
| `saves/<md5(uuid\\|userid)>.json` | `account_archive` / `fz_boot_server` | ★ **这才是正在玩的那份** |
| `saves/*.json`（最新） | 各模块各自的兜底 | 可能是**旧存档位**的快照 |

⇒ 同一个"精力"在不同模块能读出 215 和 101 两个值（实测），
  这就是用户说的「服务器读取不同版本数据」。

本模块把读取收敛成一处：**以宿主 `_canonical_save_path()` 为准**
（`md5(PRIVATE_UUID|PRIVATE_USERID)[:16]`），退回顺序也固定下来。

给排行榜 / 传承准备的
--------------------
* `roster()` —— **全体账号**的角色快照（排行榜的"真实用户"数据源）。
* `role_brief()` —— 单人的精简数值（榜行 / 传承门槛判定用）。
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import glob
import hashlib
import json
import math
import os
import re
import secrets
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # jhserver/
SAVE_DIR = os.path.join(HERE, 'saves')
ROLE_DIR = os.path.join(HERE, 'roles')
ARCHIVE = os.path.join(HERE, 'account_archive_state.json')

#: ★ 2026-10-27：身份常量收敛到 `fz_api.identity`（唯一副本）。
#: 这里保留同名别名，避免 30 个模块的 import 断掉；**不要再新增副本**。
import fz_api.identity as _ID
PRIVATE_UUID = _ID.PRIVATE_UUID
PRIVATE_USERID = _ID.PRIVATE_USERID

#: 退回顺序：规范档 → 最新存档 → 单机包模板 → 示例档
FALLBACKS = (
    os.path.join('roles', 'full.json'),
    os.path.join('role_store', 'dev1.json'),
)

_CACHE: dict[str, tuple[float, dict]] = {}

#: ★ 2026-11-23（坏档/登录网络错误）：角色档里的数值必须可被 Lua/JSON 两端接受。
#: 客户端 `tostring(inf/nan)` 会写坏本地存档，`json.encode` 遇到 NaN/inf 直接抛错；
#: Python `json` 又默认允许 `NaN/Infinity` 落盘。所有活档读取/写入前统一净化。
ROLE_NUM_ABS_MAX = 1e12
ROLE_NUM_CAPS = {
    '打坐读书加速倍率': 10000,
    'decorativeLimit': 10000,
    'neili': 1e9, 'neiliMax': 1e9, 'neiLiLimit': 1e9,
    'qi': 1e9, 'qiMax': 1e9, 'jing': 1e9, 'jingMax': 1e9,
    'tili': 1e12, 'tiliMax': 1e12,
    'feelPoint': 1e12, 'characterPoint': 1e12, 'accpoint': 1e12,
}


def sanitize_numbers(obj, key=''):
    """递归把非有限/超上限数值归一；返回 `(obj, 改动数)`。

    只动**数值叶子**，不改结构；`bool` 不当数字。上限按字段名细化：
    打坐/读书倍率压到 10000，气血/内力等压到 1e9，其余 1e12。
    这样即使客户端已经在存档里写了 `inf/nan`，服务端也不会把坏值继续下发。
    """
    changed = 0
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            obj[k], n = sanitize_numbers(v, str(k))
            changed += n
        return obj, changed
    if isinstance(obj, list):
        for i, v in enumerate(list(obj)):
            obj[i], n = sanitize_numbers(v, key)
            changed += n
        return obj, changed
    if isinstance(obj, bool) or not isinstance(obj, (int, float)):
        return obj, 0
    try:
        f = float(obj)
    except (OverflowError, ValueError, TypeError):
        return 0, 1
    if not math.isfinite(f):
        return 0, 1
    cap = ROLE_NUM_CAPS.get(key, ROLE_NUM_ABS_MAX)
    if abs(f) > cap:
        return math.copysign(cap, f), 1
    return obj, 0


# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------
def canonical_key(ctx=None) -> str:
    """**账号键**（历史名字保留）。

    ★ 2026-10-27：它不再同时充当角色键；角色键是 `identity.active_role_id()`。
    """
    return _ID.account_id(ctx)


def canonical_path(ctx=None) -> str:
    """**当前角色档**路径（active role 的 save）。

    旧名字 `canonical_path` 被 20+ 处引用，保留别名；语义从“唯一角色”变成
    “当前正在玩的角色”。
    """
    return _ID.role_save_path(ctx)


def role_id(ctx=None) -> str:
    return _ID.active_role_id(ctx)


def display_userid(ctx=None) -> int:
    """客户端显示/比较用的 userid（角色档里的原值，不是账本键）。"""
    try:
        return int(_ID.active_userid(ctx) or 0)
    except (TypeError, ValueError):
        return 0


def merge_gm_shenbing_fields(plain, old_path=None):
    """收档时保留服务端已有的 GM 神兵展示字段。

    ★ 2026-10-26（第 23 轮）：`gm_shenbing_edit` 写的是规范档里的
    `gmDesc` / `gmEffctN*`；客户端本地若还是旧实体，登录后上传会把它们
    覆盖掉（实测重登后 `gmDesc` 消失）。这里按神兵 id 把旧档里的 GM 字段
    合并回上传档——只搬**旧档存在**的键，GM 主动清掉的不复活。
    """
    try:
        old_path = old_path or canonical_path()
        with open(old_path, encoding='utf-8') as f:
            old = json.load(f)
        new = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
    except Exception:                                              # noqa: BLE001
        return plain

    def _role(doc):
        if isinstance(doc, list) and doc and isinstance(doc[0], dict):
            return doc[0]
        return doc if isinstance(doc, dict) else None

    old_r, new_r = _role(old), _role(new)
    if not isinstance(old_r, dict) or not isinstance(new_r, dict):
        return plain
    old_sb = old_r.get('shenBingItems')
    new_sb = new_r.get('shenBingItems')
    if not isinstance(old_sb, list) or not isinstance(new_sb, list):
        return plain
    by_id = {str(v.get('id')): v for v in old_sb if isinstance(v, dict)}
    fields = ('gmDesc',
              'gmEffct1', 'gmEffct1Name', 'gmEffct1Dsc',
              'gmEffct2', 'gmEffct2Name', 'gmEffct2Dsc',
              'gmEffct3', 'gmEffct3Name', 'gmEffct3Dsc')
    changed = 0
    for w in new_sb:
        if not isinstance(w, dict):
            continue
        o = by_id.get(str(w.get('id')))
        if not isinstance(o, dict):
            continue
        for k in fields:
            if k in o:
                w[k] = o[k]
                changed += 1
            elif k in w:
                # ★ 2026-11-23（链路复核）：GM 主动清空的字段在旧档里没有键。
                #   只 copy 存在的键会把客户端旧实体里同名字段留回来，
                #   等于“清空描述/特效”一上传就复活。GM 字段以服务端为准。
                w.pop(k, None)
                changed += 1
        # ★ 2026-11-23：战斗字段 `effct1..3` 也属于服务端已接受的编辑。
        #   客户端旧实体若**根本没有这个键**，上传会把它冲掉；这里只在
        #   上行缺键时用旧档补齐。上行显式给空串/新值时不覆盖，
        #   保留客户端主动清除/重铸的语义。
        for idx in (1, 2, 3):
            key = 'effct%d' % idx
            src = o.get(key)
            if src not in (None, '') and key not in w:
                w[key] = src
                changed += 1
        # ★ 2026-12-06：GM 神兵重量。旧档带 `gmWeight` 标记时，收档以服务端
        #   重量为准，避免客户端旧实体把 GM 改过的 weight 冲回去；
        #   未标记的正常神兵（锻造/升级）保持上行值。
        if 'gmWeight' in o:
            if 'weight' in o:
                w['weight'] = o['weight']
            w['gmWeight'] = 1
            changed += 1
    if not changed:
        return plain
    try:
        return json.dumps(new, ensure_ascii=False)
    except Exception:                                              # noqa: BLE001
        return plain


_LITERARY_CACHE: dict[str, tuple[float, dict, dict]] = {}


def _literary_meta():
    """`book/literary.lua`：返回 (itemId→行, id→行)，按 mtime 缓存。

    ★ 2026-10-28：收档时要用它修书匣坏行（缺 literaryId / 对不上典籍表）。
      APK 内加密表与工作区 `client_fz/res/script/book/literary.lua` 已逐字节
      核对一致（142 个 id），所以服务端认不出的行客户端也一定认不出。
    """
    import fz_api.shenbing as SB
    path = os.path.join(SB._RES, 'book', 'literary.lua')
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {}, {}
    ck = _LITERARY_CACHE.get(path)
    if ck and ck[0] == mtime:
        return ck[1], ck[2]
    rows = SB._lua(path).get('Sheet1') or {}
    by_item, by_id = {}, {}
    for v in rows.values():
        if not isinstance(v, dict):
            continue
        iid = str(v.get('itemId') or '')
        lid = str(v.get('id') or '')
        if iid:
            by_item[iid] = v
        if lid:
            by_id[lid] = v
    _LITERARY_CACHE[path] = (mtime, by_item, by_id)
    return by_item, by_id


def normalize_literary_box(role: dict) -> bool:
    """修复可识别的典籍标识，保留无法识别的行及所有原有数据。"""
    if not isinstance(role, dict):
        return False
    box = role.get('literaryBox')
    if not isinstance(box, list):
        # 不覆盖无法识别的旧数据。
        return False
    by_item, by_id = _literary_meta()
    if not by_item and not by_id:
        return False
    changed = False
    for v in box:
        if not isinstance(v, dict):
            continue
        iid = str(v.get('itemId') or '')
        lid = str(v.get('literaryId') or '')
        meta = by_item.get(iid) or by_id.get(lid)
        if meta is None:
            continue
        want_lid = str(meta.get('id') or '')
        want_iid = str(meta.get('itemId') or '')
        if want_lid and lid != want_lid:
            v['literaryId'] = want_lid
            changed = True
        if not iid and want_iid:
            v['itemId'] = want_iid
            changed = True
    return changed


def read_role(path: str) -> dict:
    """读一份角色档：`[{角色}, {附加}]` 取 `[0]`；单对象直接用。"""
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {}
    ck = _CACHE.get(path)
    if ck and ck[0] == mtime:
        return ck[1]
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                              # noqa: BLE001
        return {}
    if isinstance(d, list):
        d = d[0] if d else {}
    role = d if isinstance(d, dict) else {}
    role, _num_fixed = sanitize_numbers(role)
    _CACHE[path] = (mtime, role)
    return role


#: 角色档里会**显示给客户端**的货币字段。下发/查询前统一用钱包覆盖，
#: 否则客户端看到的还是它自己上次上传时的旧数字（"服务器读取不同版本数据"）。
PROJECT_KEYS = (
    'money', 'yuanbao', 'jiaozi', 'amartial', 'bmartial', 'cmartial', 'dmartial',
    'canyechoice', 'canyechoice2', 'prestige', 'meiyu',
    'gbpoint', 'sgbpoint', 'reputation', 'renown', 'donate',
    'bmaterials1', 'bmaterials2', 'bmaterials3',
    'bmaterials4', 'bmaterials5', 'bmaterials6',
)


WALLET_SYNC_FIELD = 'walletSync'

#: 商家/商店流水的 ref 形态（`wallet.echoed_ref/silent_ref`，旧前缀兼容）。
#: 先按字符串形态校验，避免把别的模块碰巧同前缀的 ref 当已结算。
_ECHO_REF_RE = re.compile(
    r'^(?:merchantp:[0-9a-f]{16}|echoed:[a-z0-9_]{1,12}:[0-9a-f]{16})$')
_SILENT_REF_RE = re.compile(
    r'^(?:merchantr:[0-9a-f]{16}|silent:[a-z0-9_]{1,12}:[0-9a-f]{16})$')


try:
    WalletSyncConflict
except NameError:
    class WalletSyncConflict(ValueError):
        """The archive cannot be reconciled without guessing its currency history.

        ``stale`` marks a snapshot that is behind the recorded ordering proof
        (older sequence / missing or different baseline).  Such an upload must
        not overwrite the live archive, but it is also not a reason to lock the
        player out: the caller can ignore it and start the game normally.
        """
        def __init__(self, message, preserve_progress=False, stale=False):
            super().__init__(message)
            self.preserve_progress = preserve_progress
            self.stale = stale


def _role_digest(role):
    data = json.dumps(role, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def preserve_conflicted_role(role, ctx=None):
    """Persist an ordered conflict watermark; caller already holds wallet lock."""
    import fz_api.wallet as _W
    w = _W._migrate_once(ctx)
    records, rid = _sync_record(w, ctx)
    rec = records.get(rid)
    meta = role.get(WALLET_SYNC_FIELD) if isinstance(role, dict) else None
    if not isinstance(rec, dict) or not isinstance(meta, dict):
        return False
    seq = meta.get('sequence')
    if (meta.get('token') != rec.get('token') or isinstance(seq, bool) or
            not isinstance(seq, int) or seq <= rec.get('sequence', -1)):
        return False
    pending = rec.get('pendingSequence', -1)
    digest = _role_digest(role)
    if seq < pending or (seq == pending and digest != rec.get('pendingDigest')):
        return False
    rec['pendingSequence'] = seq
    rec['pendingDigest'] = digest
    _W._save(ctx, w, 'preserve unresolved role wallet conflict')
    return True


def record_wallet_conflict(ctx, archive_path, reason):
    """Retain the evidence location independently of future baseline changes."""
    import fz_api.wallet as _W
    w = _W._migrate_once(ctx)
    _, rid = _sync_record(w, ctx)
    conflicts = w.setdefault('unresolvedRoleWalletConflicts', {})
    if not isinstance(conflicts, dict):
        raise WalletSyncConflict('invalid unresolved wallet conflict records')
    conflicts.setdefault(rid, []).append({'archive': archive_path, 'reason': str(reason),
                                         'time': int(time.time())})
    _W._save(ctx, w, 'record unresolved role wallet conflict')


def _sync_values(role):
    values = {}
    for key in PROJECT_KEYS:
        if key not in role:
            continue
        value = role[key]
        try:
            if isinstance(value, bool):
                raise ValueError('boolean is not a balance')
            number = Decimal(str(value))
            if not number.is_finite():
                # NaN/Inf 只可能来自客户端公式错误（0/0、坏配置）。不能拿它去
                # 改钱包，也**不能**把整份存档判成不可恢复的坏档（那是锁号）。
                raise ValueError('non-finite balance')
            if number < 0:
                # ★★ 2026-11-10（同轮复查）：客户端存在**无余额校验**的固定扣款
                #   —— `BaseTask.lua:1353` 主动任务扣 100、`Role_Task.lua:224`
                #   放弃师门扣 100 —— 余额不足时角色档直接写成负数。钱包不能为负，
                #   按 0 归一（= 把这次透支记到余额下限，下一次上传自愈）；
                #   负数若走 `invalid currency` 会变成不可继续的 409。
                number = Decimal(0)
            # ★★ 2026-11-10（挂机 2 天 → 启动「货币存档未对账」+「网络错误」）：
            #   客户端自己的收益公式会产出**小数碎银**：挂机结算
            #   `CalHangUpTaskRewards`/`_hangup_rewards` 是 float，比武奖励还要乘
            #   `rewardBuff` 倍率，加进 `role.money` 后存档里就是 10141738.13。
            #   以前这里要求整数 ⇒ `invalid currency money`（不带 preserve_progress）
            #   ⇒ 上传 409、`localContinueAllowed=false` ⇒ 每次开机都弹
            #   「存档货币尚未对账」+ Http 重试层「网络错误, 请重试」，永久进不去。
            #   钱包币种都是整数且客户端显示一律 `mathFloor` ⇒ 对账口径取 floor，
            #   既让老档自动恢复，也不会把 0.13 的尾数当冲突。
            integer = int(number)          # Decimal 非负：截断 == 向下取整
        except (TypeError, ValueError, InvalidOperation, OverflowError):
            # 形状错误（字符串/对象/NaN）按**可继续的冲突**处理：
            # 不改钱包、不丢进度，客户端收到 localContinueAllowed 继续玩。
            raise WalletSyncConflict('invalid currency %s' % key, True)
        values[key] = integer
    return values


def _sync_record(w, ctx):
    records = w.setdefault('roleWalletSync', {})
    if not isinstance(records, dict):
        raise WalletSyncConflict('invalid wallet synchronization records')
    return records, _ID.active_role_id(ctx)


def issue_upload_baseline(role, ctx=None, unresolved=False, force=False):
    """Issue or replay the baseline for an unversioned uploaded snapshot.

    ``force`` replaces an existing ordering proof.  Used only when the upload
    was classified as stale: the old token/sequence can never become ordered
    again, so the server re-anchors to the client's current snapshot instead of
    leaving the account permanently locked out.
    """
    import fz_api.wallet as _W
    with _W._wallet_lock(ctx):
        w = _W._migrate_once(ctx)
        records, rid = _sync_record(w, ctx)
        digest = _role_digest(role)
        previous = records.get(rid)
        if isinstance(previous, dict) and not force:
            if (previous.get('legacyHandshakeDigest') != digest or
                    previous.get('sequence') != 0 or
                    previous.get('pendingSequence') is not None or previous.get('roleDigest') is not None):
                raise WalletSyncConflict('stale or missing issued wallet baseline')
            return {'token': previous['token'], 'sequence': 0, 'applied': {},
                    'unresolved': bool(previous.get('legacyHandshakeUnresolved'))}
        values = _sync_values(role)
        client = {k: values.get(k, 0) for k in PROJECT_KEYS}
        current = {k: int(_W._role_bucket(ctx, w, k).get(k, 0)) for k in PROJECT_KEYS}
        token = secrets.token_hex(16)
        records[rid] = {'token': token, 'sequence': 0, 'client': client,
                        'wallet': current, 'walletSequence': int(w.get('walletMutationSequence') or 0),
                        'applied': {}, 'legacyHandshakeDigest': digest,
                        'legacyHandshakeUnresolved': bool(unresolved)}
        _W._save(ctx, w, 're-issue upload wallet baseline' if force else 'issue upload wallet baseline')
        return {'token': token, 'sequence': 0, 'applied': {}, 'unresolved': bool(unresolved)}


def project_wallet(role: dict, ctx=None, issue_baseline=False) -> dict:
    """Project the wallet and persist the exact baseline issued to this role.

    A new token invalidates older downloads. The token and its balances live in
    the wallet transaction, so a restart cannot make an old archive authoritative.
    """
    if not isinstance(role, dict):
        return role
    import fz_api.wallet as _W
    with _W._wallet_lock(ctx):
        w = _W._migrate_once(ctx)
        # ★ 2026-11-25：迁移/对账边界再修一次 —— 任何非有限/字符串币值都归 0，
        #   否则传承接档的 `int()` 会抛异常，客户端被当成“无存档”。
        repaired = _W.repair_balances(
            w, lambda rid: _W._role_currency_fallback(ctx, rid))
        if repaired:
            _W._save(ctx, w, 'repair bad wallet values')
        values = {k: int(_W._role_bucket(ctx, w, k).get(k, 0))
                  for k in PROJECT_KEYS}
        if issue_baseline:
            records, rid = _sync_record(w, ctx)
            token = secrets.token_hex(16)
            records[rid] = {'token': token, 'sequence': 0,
                            'client': dict(values), 'wallet': dict(values),
                            'walletSequence': int(w.get('walletMutationSequence') or 0),
                            'applied': {}}
            _W._save(ctx, w, 'issue role wallet baseline')
            role[WALLET_SYNC_FIELD] = {
                'token': token, 'sequence': 0, 'applied': {},
                'unresolved': bool((w.get('unresolvedRoleWalletConflicts') or {}).get(rid) or
                                   (w.get('unresolvedFlatRoleCurrencies') or {}).get(rid))}
        role.update(values)
    return role


def reconcile_wallet_from_role(role: dict, ctx=None) -> dict:
    """Reconcile ordered local mutations against durable server transactions.

    Huashan receipts identify server debits already applied by the client.
    Other concurrent server changes remain explicit, recoverable conflicts.
    """
    if not isinstance(role, dict):
        raise WalletSyncConflict('missing role')
    import fz_api.wallet as _W
    values = _sync_values(role)
    with _W._wallet_lock(ctx):
        w = _W._migrate_once(ctx)
        records, rid = _sync_record(w, ctx)
        rec = records.get(rid)
        meta = role.get(WALLET_SYNC_FIELD)
        current = {k: int(_W._role_bucket(ctx, w, k).get(k, 0))
                   for k in PROJECT_KEYS}
        if not isinstance(rec, dict) and not isinstance(meta, dict) and _ID.is_migrated(ctx):
            seed = (w.get('roles') or {}).get(rid) or {}
            if seed.get('awaitingFirstSave') is True and values:
                # ★★ 2026-11-17（第二角色位「货币尚未对账，无法进入游戏」）：
                #   账号币种（元宝）是**账号级**权威，新角色位首次上传的角色档
                #   是客户端新建的默认值（yuanbao=0），与账号余额不同是正常的。
                #   旧实现在这里把它当“首档改账号币种”直接 409，
                #   新角色第一次上传就被隔离、`localContinueAllowed=false`，
                #   ⇒ 第二位永远进不去。
                #   已有账号：账号币种一律不采信首档，只采信角色币种；
                #   新账号（seedAccountFromFirstSave=true）才允许从首档播种元宝。
                adopted = {}
                for k, value in values.items():
                    if k in _W.ACCOUNT_CURRENCIES and not seed.get('seedAccountFromFirstSave'):
                        continue
                    if current[k] != value:
                        _W._role_bucket(ctx, w, k)[k] = value
                        adopted[k] = (current[k], value)
                seed.pop('awaitingFirstSave', None)
                seed.pop('seedAccountFromFirstSave', None)
                seed['seededFromSaveAt'] = int(time.time()) or 1
                _W._save(ctx, w, 'seed first uploaded role archive')
                return adopted
        if isinstance(rec, dict) and not isinstance(meta, dict):
            if (rec.get('legacyHandshakeDigest') == _role_digest(role) and
                    rec.get('sequence') == 0 and rec.get('pendingSequence') is None and
                    rec.get('roleDigest') is None):
                if rec.get('legacyHandshakeUnresolved'):
                    raise WalletSyncConflict('unversioned archive differs from wallet')
                return {}
        if not isinstance(rec, dict) and not isinstance(meta, dict):
            existing = read_role(canonical_path(ctx))
            # ★ 2026-11-17（相关审查）：新角色位首档之前，服务端可能已经给该角色
            #   发过角色币种（登录奖励/活动）。`_record_mutation` 会把
            #   `awaitingFirstSave` 消费掉，于是这里没有基线、也没有旧角色档；
            #   若此时拿“钱包已有 100 / 客户端默认 0”去判 unversioned 冲突，
            #   第二角色第一次上传会 409、且不可继续。
            #   没有旧角色档 = 这是该 role 的首次上传：接受它、钱包保持权威，
            #   save_upload 随后会补发 walletSync 基线；下一次下载会把服务端授予
            #   的余额投影回角色档。
            if not existing:
                return {}
            if existing != role:
                raise WalletSyncConflict('unversioned archive has no ordering proof')
            if any(current[k] != v for k, v in values.items()):
                raise WalletSyncConflict('unversioned archive differs from wallet')
            return {}
        if not isinstance(rec, dict) or not isinstance(meta, dict):
            raise WalletSyncConflict('stale or missing issued wallet baseline', stale=True)
        if meta.get('token') != rec.get('token') or not rec.get('token'):
            raise WalletSyncConflict('stale or foreign wallet baseline', stale=True)
        seq = meta.get('sequence')
        old_seq = rec.get('sequence')
        if (isinstance(seq, bool) or not isinstance(seq, int) or seq < 0 or
                isinstance(old_seq, bool) or not isinstance(old_seq, int)):
            raise WalletSyncConflict('invalid wallet sequence', stale=True)
        client, expected = rec.get('client'), rec.get('wallet')
        if not isinstance(client, dict) or not isinstance(expected, dict):
            raise WalletSyncConflict('invalid wallet baseline', stale=True)
        if seq < old_seq:
            raise WalletSyncConflict('out-of-order wallet upload', stale=True)
        digest = _role_digest(role)
        previous_digest = rec.get('roleDigest')
        pending = rec.get('pendingSequence', -1)
        if seq < pending or (seq == pending and digest != rec.get('pendingDigest')):
            raise WalletSyncConflict('out-of-order unresolved wallet upload', stale=True)
        for k, baseline in client.items():
            if k not in values:
                if int(baseline) != 0:
                    raise WalletSyncConflict('incomplete currency snapshot: %s' % k, True)
                values[k] = 0
        applied = meta.get('applied') or {}
        previous = rec.get('applied') or {}
        if not isinstance(applied, dict) or not isinstance(previous, dict):
            raise WalletSyncConflict('invalid receipt acknowledgements')
        if any(value is not True for value in applied.values()):
            raise WalletSyncConflict('invalid receipt acknowledgement')
        if not set(previous).issubset(applied):
            raise WalletSyncConflict('receipt acknowledgements moved backwards')
        new_receipts = set(applied) - set(previous)
        if new_receipts and seq == old_seq:
            raise WalletSyncConflict('receipt changed without a new sequence', stale=True)
        changed_keys = {k for k in values if values[k] != int(client[k])}
        # ★★ 2026-11-05（GM 加元宝 → 「货币尚未对账」）：
        #   客户端打开商店/签到会 `get_yuanbao`，把**服务端钱包余额**用
        #   `setRoleAttr("yuanbao", …)` 写回角色档；购买回调也会把
        #   `data.total_yuanbao` 写回。上传时这个值和钱包**已经相等**，
        #   但相对于基线仍是“变了” —— 旧逻辑拿它当客户端新增，又把这些服务端
        #   变动（GM add / 消费）记成 unknown ⇒ 每次上传都 409，且越重试越卡死。
        #   相等的键没有增量可应用（上传值就是钱包值），从有效变更里剔除；
        #   只有真正偏离钱包的本地值才参与冲突判定。
        effective_keys = {k for k in changed_keys if values[k] != current[k]}
        # ★★ 2026-11-07（退出后重复「网络错误 / 原档已隔离」）：
        #   同一 sequence 的另一份存档，只要**钱包值没有真正偏离**（仅进度变了），
        #   是退出时保存的正常上传，不是回滚攻击；放行并更新 digest，修复
        #   “boot 上传不递增 sequence ⇒ 相同 sequence 永远 409”的死锁。
        #   真正带钱包增量的同序上传仍判 stale（不落盘，也不锁玩家）。
        if effective_keys and seq == old_seq:
            raise WalletSyncConflict('currency changed without a new sequence', stale=True)

        # Logs are capped. If any intervening entry has been pruned, no proof
        # remains that the remaining entries are the complete history.
        start = int(rec.get('walletSequence') or 0)
        end = int(w.get('walletMutationSequence') or 0)
        events = [entry for entry in w.get('log', [])
                  if isinstance(entry, dict) and
                  isinstance(entry.get('sequence'), int) and entry['sequence'] > start]
        if (effective_keys or new_receipts) and (
                len(events) != end - start or
                any(e['sequence'] != start + i + 1 for i, e in enumerate(events))):
            raise WalletSyncConflict('wallet transaction history no longer available', True)
        import fz_api.scopes as _S
        shop = _S.load(ctx, 'map_shop_state.json', {}) or {}
        orders = shop.get('huashan_orders') or {} if isinstance(shop, dict) else {}
        completed = {}
        if isinstance(orders, dict):
            for order_id, order in orders.items():
                if isinstance(order, dict) and order.get('status') == 'completed':
                    receipt = order.get('receipt') or {}
                    if isinstance(receipt, dict) and str(receipt.get('client_trans_id')) == str(order_id):
                        completed[_W.huashan_ref(order_id)] = (str(order_id), receipt)
        # ★★ 2026-11-15（「跟城市商家买完东西，再点排名就报货币尚未对账」）：
        #   新式 NPC 商人的购买是**服务端真扣款**（`map_shop.buy_npc_goods`），
        #   而客户端 `NpcMapBagLayer:connectToUserData` 在关窗时还会把本窗口的
        #   卖货/赎回增量写回角色档 ⇒ 上传的本地增量与这笔服务端流水撞车。
        #   收据（`npc_orders[client_trans_id]` + 流水的 `npc:<sha>` ref）能证明
        #   这笔扣款就是这次结算，把它从"并发改动"里排除；本地增量（真正的
        #   卖货所得）照常叠加。
        npc_orders = shop.get('npc_orders') or {} if isinstance(shop, dict) else {}
        npc_known = {}
        if isinstance(npc_orders, dict):
            for order_id, order in npc_orders.items():
                if not isinstance(order, dict) or order.get('status') != 'completed':
                    continue
                receipt = order.get('receipt') or {}
                if not isinstance(receipt, dict):
                    continue
                if str(receipt.get('client_trans_id')) != str(order_id):
                    continue
                unit = str(receipt.get('unit') or '')
                try:
                    cost = int(receipt.get('price'))
                except (KeyError, TypeError, ValueError):
                    cost = 0
                if unit and cost > 0:
                    npc_known[_W.npc_ref(order_id)] = (unit, cost)
        known = {}
        unknown = set()
        settled_delta = {}
        for entry in events:
            key = entry.get('cur')
            if key not in PROJECT_KEYS:
                continue
            if entry.get('scope') != 'account' and entry.get('roleId') != rid:
                continue
            if entry.get('op') == 'role_sync' and entry.get('ref') == rec['token']:
                continue
            ref = entry.get('ref') or ''
            # ★★ 2026-11-15 复查（advisory）：新式商店结算的流水也带 ref。
            #   `merchantp:` = 客户端**已经回声**（store 结算把权威余额写回角色档，
            #   买/卖两个方向都算）⇒ 从本地增量里减掉；`merchantr:` = 客户端不会回声
            #   （刷新费）⇒ 只排除出 unknown，不动本地增量。
            if _ECHO_REF_RE.match(ref):
                settled_delta[key] = settled_delta.get(key, 0) + entry.get('delta')
                continue
            if _SILENT_REF_RE.match(ref):
                continue
            npc_hit = npc_known.get(entry.get('ref'))
            if npc_hit and key == npc_hit[0] and entry.get('delta') == -npc_hit[1]:
                # 客户端在上传值里**已经包含**这笔服务端扣款（它把购买后的
                # 权威余额写回了角色档）⇒ 应用本地增量时要把它减掉。
                settled_delta[key] = settled_delta.get(key, 0) + entry.get('delta')
                continue
            match = completed.get(entry.get('ref')) if key == 'money' else None
            if match:
                order_id, receipt = match
                try:
                    cost = int(receipt['total_price'])
                except (KeyError, TypeError, ValueError):
                    cost = 0
                if cost > 0 and entry.get('delta') == -cost and order_id not in known:
                    known[order_id] = cost
                    continue
            unknown.add(key)
        consumed = rec.get('consumedReceipts')
        if consumed is None:
            consumed = {}
        if not isinstance(consumed, dict):
            raise WalletSyncConflict('invalid consumed receipt records')
        receipt_costs = {str(k): int(v) for k, v in consumed.items()}
        receipt_costs.update(known)
        if not new_receipts.issubset(receipt_costs):
            raise WalletSyncConflict('receipt has no matching completed wallet transaction', True)
        changed = effective_keys | ({'money'} if new_receipts else set())
        if changed & unknown:
            raise WalletSyncConflict('concurrent server and client changes: %s' %
                                     ', '.join(sorted(changed & unknown)), True)
        changes = {}
        for k in changed:
            delta = values[k] - int(client[k])
            if k == 'money':
                delta += sum(receipt_costs[receipt] for receipt in new_receipts)
            # 已识别的商家结算（NPC 购买 / 新式商店买+卖）：客户端上传值
            # 已经把服务端那几笔算进去了，应用增量时要减掉。
            delta -= settled_delta.get(k, 0)
            after = current[k] + delta
            if after < 0:
                raise WalletSyncConflict('insufficient wallet balance: %s' % k, True)
            if delta:
                changes[k] = (current[k], after)
        for k, (before, after) in changes.items():
            _W._role_bucket(ctx, w, k)[k] = after
            _W._record_mutation(ctx, w, 'role_sync', k, after - before, after, rec['token'])
        rec['client'] = dict(values)
        rec['wallet'] = {k: int(_W._role_bucket(ctx, w, k).get(k, 0)) for k in PROJECT_KEYS}
        rec['applied'] = dict(applied)
        rec['roleDigest'] = digest
        had_pending = rec.pop('pendingSequence', None) is not None
        rec.pop('pendingDigest', None)
        rec['sequence'] = seq
        # ★★ 2026-11-05：窗口必须前移。`walletSequence` 以前只在发基线时写一次，
        #   于是 GM 加币/消费等**服务端**流水永远留在窗口里 —— 之后玩家只要
        #   自己动一次同一个币种，就被判成「client 与 server 同时改同一个键」
        #   而永久 409。对账成功 = 这些流水已经反映进 rec['wallet']，可以消费掉。
        #   消费掉的华山回执记进 consumedReceipts：客户端可能在“服务端已扣款、
        #   回执还没落到本档”的瞬间自动上传，窗口前移后仍要能认这笔回执。
        receipt_costs = {k: v for k, v in receipt_costs.items() if k not in applied}
        if receipt_costs:
            rec['consumedReceipts'] = receipt_costs
        else:
            rec.pop('consumedReceipts', None)
        old_wallet_sequence = rec.get('walletSequence')
        rec['walletSequence'] = end
        if (changes or seq != old_seq or new_receipts or had_pending or
                digest != previous_digest or old_wallet_sequence != end):
            _W._save(ctx, w, 'reconcile ordered role wallet changes')
        return changes


def project_inherit(role: dict, ctx=None) -> dict:
    """让「传承 → 领养 → 起名」这条流程**可达**。

    ★ 问题（2026-10-21）：`isHaveOrphan` 只由牛家村 `fb03` 剧情的
      `["获得孤儿"]` 结果设置；私服没有把那条剧情跑通，所以它恒为 `false`。
      `InheritLayer:showDesc` 只有在 `isHaveOrphan == true` 时才会显示
      「设置性别 / 起名」按钮 —— 于是玩家永远走不到起名，继承人只剩默认名
      `继承者`。

    ★ 现在：下发角色档时，只要**还没给继承人起过名**（`inherit.isSetName` 为假）
      就把孤儿标记补上。起名成功后客户端会把它写回 `inherit.isSetName = true`，
      下次上传就带着这个标记，不会再重复补。
    """
    if not isinstance(role, dict):
        return role
    inh = role.get('inherit')
    if not isinstance(inh, dict):
        inh = {}
    if not role.get('isHaveOrphan') and not inh.get('isSetName'):
        role['isHaveOrphan'] = True
    return role


#: 名士（月卡）的一期天数 —— 与 `shop_store.PRIVILEGE_DAYS` 同口径。
YUEKA_DAYS = 30


def project_privileges(role: dict, ctx=None) -> dict:
    """把**唯一特权账本**的到期时间投影到角色档（名士 / 月卡）。

    ★★ 2026-10-21（资料面板「于公元七十年零一月加入江湖名士大会」）：
      客户端 `Role:updateYueKaStatus(expiredTime)`（`Role.lua:3594-3608`）
      **只写 `yueKaValid`，从头到尾没写过 `yuekaTime`** ——
      而 `yuekaTime` 的初值就是 `Role.lua:187` 的 `0`（注释写着"购买月卡的时间"），
      `Role_Attr:getRoleInfoDsc`（`Role_Attr.lua:528-529`）却拿它去
      `Helper:date("%y", …)` / `("%m", …)` 拼年份月份 ⇒ 恒显示「公元70年0月」。
      客户端全仓库只有 `BiWuPrintUI` 从**别人的行数据**里拷这个值，
      没有任何地方能给自己补 ⇒ **官方是把它放进角色档下发的**，我们照做。

      「购买时间」取 `到期时间 - 30 天`：账本每买一次就是 `+30 天`，
      所以这个差正好是**本期开始**的时间点（本私服一期一购）。
    """
    if not isinstance(role, dict):
        return role
    try:
        import fz_api.shop_store as _SS
        pv = _SS.privilege_expired(ctx) or {}
        yueka = int(pv.get('yueka_expired_time') or 0)
    except Exception:                              # noqa: BLE001
        return role                               # 账本读不到就**不动**角色档（不猜）
    import time as _t
    now = int(_t.time())
    if yueka > now:
        role['yueKaValid'] = 'Y'
        role['yuekaTime'] = yueka - YUEKA_DAYS * 86400
    else:
        role['yueKaValid'] = 'N'
        # 过期了也别把历史时间抹掉（`getRoleInfoDsc` 只在 'Y' 时才读它）
    return role


def set_role_family(ctx, fam_id: str, level=None) -> str:
    """把「刚加入的门派」写进**正在玩的那份角色档**，返回一行可写日志的说明。

    ★★ 2026-10-21（老板决策：**角色档是门派的唯一权威**）：
      `join_family`（`misc_extra._ep_join_family`）以前**只**写服务端 state 的
      `sect.familyId`，从不写角色档 —— 而面板读角色档的 `family`、
      榜单以前读 state ⇒ 同一个人两个门派。
      实测证据（`boot_log.txt`）：发起 `join_family` 的是 783785（→虚渺宫）
      和 248475（→昆仑派），**从来不是正在玩的季盼雁（783787）**，
      而她的档里 `family.name` 一直是 `youxia`（散人）⇒ 榜单把别人留下的门派
      套在了她头上。根因就是"加入了却不落档"。

    匹配规则：请求头 `userid` 命中哪份档就写哪份；命中不了才退回规范档。
    写前**备份**、写时**原子替换**（存档是老板自己在玩的，见 memory）。
    """
    want = str((getattr(ctx, 'headers', None) or {}).get('userid') or '').strip()
    target = ''
    if want:
        for path in _save_paths_all():
            role = read_role(path)
            if role and str(role.get('userid') or '').strip() == want:
                target = path
                break
        if not target:
            # ★ 上行 userid 认不出是哪份档 ⇒ **什么都不写**。
            #   （别退回规范档：那等于"改了另一个人的门派"。宁可不生效也不要写错人。）
            return '请求头 userid=%s 没有对应的角色档 ⇒ 门派只记在服务端 state，未改任何档' % want
    else:
        p = canonical_path()
        target = p if os.path.exists(p) else ''
    if not target:
        return '角色档缺失 ⇒ 门派只记在服务端 state（%s）' % fam_id
    try:
        with open(target, encoding='utf-8') as f:
            doc = json.load(f)
    except Exception as e:                         # noqa: BLE001
        return '角色档读取失败 ⇒ 门派只记在服务端 state：%s' % e
    root = doc[0] if isinstance(doc, list) and doc else doc
    if not isinstance(root, dict):
        return '角色档结构异常 ⇒ 门派只记在服务端 state'
    try:                                           # 写前备份
        import shutil
        bd = os.path.join(HERE, 'backups')
        os.makedirs(bd, exist_ok=True)
        shutil.copy2(target, os.path.join(
            bd, '%s.pre-join-family.bak' % os.path.basename(target)))
    except Exception:                              # noqa: BLE001
        pass
    fam = dict(root.get('family')) if isinstance(root.get('family'), dict) else {}
    fam['name'] = fam_id
    if level is not None:
        try:
            fam['level'] = int(level)
        except (TypeError, ValueError):
            pass
    root['family'] = fam
    write_json_atomic(target, doc)
    return '角色档 family.name=%s（%s）' % (fam_id, os.path.basename(target))


def write_json_atomic(path: str, obj) -> None:
    """原子写：临时文件 + fsync + `os.replace`。

    ★ 为什么必须有：`meridian._patch_saves`（冲脉丹）和
      `shop_store._raise_home_level`（一键提升）原来直接 `open(path,'w')` 写**活存档**，
      中途崩溃/断电就留下半截 JSON ⇒ `read_role()` 静默回 `{}` ⇒ 角色"消失"。
      凡是写 `saves/*.json` 或 `*_state.json` 的地方都应走这里。
    """
    # ★ 2026-11-25（接口审计 CMP-03）：以前临时文件名固定为 `<path>.tmp`。
    #   `ThreadingHTTPServer` 并发写同一 state 时，B 会截断 A 正在写的 tmp，
    #   A 的 os.replace 把 B 的中间内容发布为正式文件，B 再 replace 时
    #   tmp 已不存在 → FileNotFoundError。用**每次写唯一**的临时文件。
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
                mode='w', encoding='utf-8', dir=(d or '.'),
                prefix=os.path.basename(path) + '.', suffix='.tmp',
                delete=False) as f:
            tmp = f.name
            json.dump(obj, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        _ID._replace_with_retry(tmp, path)
        tmp = None
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    if d:
        # Persist the rename itself; fsync(file) only guarantees its data.
        _ID._fsync_dir(d)


def role_source(ctx=None) -> str:
    """当前生效的角色档路径（相对 jhserver/，供日志与审计）。"""
    p = canonical_path(ctx)
    if os.path.exists(p):
        return os.path.join('saves', os.path.basename(p))
    if _ID.is_migrated(ctx):
        return ''
    try:
        newest = max(glob.glob(os.path.join(SAVE_DIR, '*.json')), key=os.path.getmtime)
        return os.path.join('saves', os.path.basename(newest))
    except ValueError:
        pass
    for rel in FALLBACKS:
        if os.path.exists(os.path.join(HERE, rel)):
            return rel
    return ''


def identity_of(ctx=None) -> dict:
    """把一个请求归一到私服的**唯一身份**：`{'uuid', 'userid', 'key'}`。

    为什么需要它（实测的**三套 id 并存**）：

    | 层 | 值 | 谁在用 |
    | :--- | :--- | :--- |
    | 私服自建常量 | `PRIVATE_UUID` / `PRIVATE_USERID` | `canonical_key()` → 规范档文件名 |
    | 客户端上行头 | `Uuid: guanfang0d35…`（另一串！） | `fz_api` 里各模块的 `_uid()` |
    | 存档内字段 | `userid = 248475`（又不是上面任一个） | 榜行 `userid`、传承 `parent_uid` |

    后果：`inherit_skin_state.json` 的玩家键落成了字面量 **`'default'`**
    （`_uid()` 解析失败），而规范档文件名是 `4c79e148a9097e0f`
    —— 同一台机器上的同一个人，在三个模块里是三个不同的"人"。

    所以这里要定：**谁是权威身份**。
    """
    # 方案 (a)：私服自建身份为权威，客户端上行头一律视为**别名**，不参与判定。
    # ★ 2026-10-27：`key` 是**账号键**；`role_id` 是角色键；`userid` 保留旧常量，
    #   作为 per-role state 内部 `players/users` 字典的稳定键（避免迁移时整表丢数据）。
    return {
        'uuid': _ID.PRIVATE_UUID,
        'userid': _ID.PRIVATE_USERID,
        'key': canonical_key(ctx),
        'account': canonical_key(ctx),
        'role_id': _ID.active_role_id(ctx),
        'display_userid': display_userid(ctx),
    }


def uid(ctx=None) -> str:
    """服务端账本用的**权威 userid 字符串**。

    ★ 所有模块里那 14 份 `_uid()` 都必须改成调用这里。
      它们原来各写各的：`ctx.headers.get('userid') or ctx.headers.get('uuid') or 'local'`
      ⇒ 同一个人在不同模块落成 `'248475'` / `'local'` / `'me'` / `'default'` 四种键。
    """
    return str(identity_of(ctx)['userid'])


def account_key(ctx=None) -> str:
    """`data/users/<key>/` 的目录名 —— 账号键（不是角色键）。"""
    return _ID.account_id(ctx)


def current_role(ctx=None) -> dict:
    """**当前正在玩的**角色档。所有模块都必须走这里，不要各读各的。

    ★ 2026-10-27：迁移后只认 active `role_id` 的档；**不再**回退“最新 saves/*.json”，
      否则切到空位/新角色时会读到另一个角色的档（历史串档根因）。
      未迁移时保留旧回退，保证代码先上线不破坏现有行为。
    """
    p = canonical_path(ctx)
    if os.path.exists(p):
        return read_role(p)
    if _ID.is_migrated(ctx):
        return {}
    try:
        files = sorted(glob.glob(os.path.join(SAVE_DIR, '*.json')),
                       key=os.path.getmtime, reverse=True)
    except Exception:                              # noqa: BLE001
        files = []
    for f in files:
        r = read_role(f)
        if r:
            return r
    for rel in FALLBACKS:
        r = read_role(os.path.join(HERE, rel))
        if r:
            return r
    return {}


def role_attr(ctx, *keys, **kw):
    """按顺序取第一个存在的属性（与旧 `_role_attr(ctx, 'a', 'b')` 同语义）。"""
    role = current_role(ctx)
    d = kw.get('default')
    for k in keys:
        v = role.get(k)
        if v is not None:
            return v
    return d


# ---------------------------------------------------------------------------
# 排行榜 / 传承：全体账号名录
# ---------------------------------------------------------------------------
#: 榜行 / 传承要用的字段（有就取，没有留空）
BRIEF_KEYS = ('userid', 'name', 'lv', 'kongfu', 'money', 'yueli', 'exp',
              'wuxing', 'gengu', 'shenfa', 'liliang', 'qianneng', 'jingyan',
              'sex', 'looks', 'fuyuan', 'menpai', 'real_menpai', 'inheritCount',
              # ★★ 2026-10-21（排行榜审计）：藏书/武藏/神兵/门派威望/师徒五块面板
              #   各有自己的排序键，以前 `_rank_score` 只认 money/yueli，
              #   其余榜一律按 `kongfu` 排 —— 榜名和榜内数字对不上。
              #   这些键在角色档里本来就有（`Role` 的存档字段），照抄过来即可。
              'weiwang', 'collectScore', 'weaponScore', 'armorScore',
              'renown', 'donate', 'book_point',
              # ★★ 2026-10-23（#23）：排行榜头像要跟着玩家佩戴的面具走。
              #   `HVPPresent.lua:63-88` 读 `data.portrait`（字符串或 `{id,lv}`），
              #   以前 `BRIEF_KEYS` 不含它 ⇒ 真实用户榜行永远没有面具。
              'portrait', 'head')

#: 这几个键在角色档里是**大数组**（藏书/神兵/已学武学），榜行只需要**条数**，
#: 整份拷进 brief 会让 roster() 的返回体积翻好几倍 ⇒ 压成计数。
#:
#: ★★ 2026-10-21（「资料面板只有人名」的真根因）：计数**绝不能顶用原键名**。
#:
#:   榜行在客户端会经 `RankingUI.lua:554` 与「被点角色的整档」合并：
#:       data = Helper:tableCover(data, userData)
#:   而 `Helper:tableCover(srcTb, object)`（`Helper.lua:358`）是
#:       srcTb[key] = _tableCover(srcTb[key], value)
#:   —— **第二个参数（榜行）覆盖第一个（整档）**。于是旧写法下
#:   `out['shenBingItems'] = 0`（数字）会把档里真正的数组 `[]` 顶掉，
#:   而 `Role_Item:getOneItemByKey`（`Role_Item.lua:1131-1132`）是：
#:       if self.shenBingItems then
#:           for i,v in ipairs(self.shenBingItems) do
#:   Lua 里 `0` 为**真** ⇒ `ipairs(0)` 抛
#:   "bad argument #1 to 'ipairs' (table expected, got number)"
#:   ⇒ `Role_Attr:getRoleInfoDsc` 当场中断 ⇒ 介绍文字从未生成 ⇒ 面板只剩名字。
#:
#:   ⇒ 计数改落到 `<原键>Num`，原键名只留给**真正的数组**。
BRIEF_COUNT_KEYS = {'literaryBox': 'literaryBoxNum', 'shenBingItems': 'shenBingItemsNum',
                    'seeSkills': 'seeSkillsNum', 'bookList': 'bookListNum',
                    'shenBingList': 'shenBingListNum', 'collections': 'collectionsNum'}


def role_brief(role: dict, account: str = '') -> dict:
    """把一份角色档压成榜行/传承判定要用的精简结构。"""
    if not isinstance(role, dict):
        return {}
    out = {'account': account}
    for k in BRIEF_KEYS:
        if k in role and role[k] is not None:
            out[k] = role[k]
    for k, out_k in BRIEF_COUNT_KEYS.items():
        v = role.get(k)
        if isinstance(v, (list, tuple, dict)):
            out[out_k] = len(v)
    fam = role.get('family')
    if isinstance(fam, dict) and fam.get('name'):
        out.setdefault('menpai', fam.get('name'))
    return out


def _roster_paths() -> list:
    """`[(path, account), ...]` —— 全体账号每个存档位一份**最新**档。

    来源：`account_archive_state.json` 的 `accounts → slots → file`。
    读不到档案库时退回：规范档 + `saves/*.json` 各一份（去重）。

    ★ `roster()` 与 `role_by_userid()` **共用这一份枚举**，
      免得两处对"哪个文件算哪个账号"各有各的算法（那正是
      「服务器读取不同版本数据」的老毛病）。
    """
    out, seen = [], set()
    try:
        with open(ARCHIVE, encoding='utf-8') as f:
            acc = json.load(f) or {}
        _accts = acc.get('accounts') or {}
        _migrated = _ID.is_migrated(None)
        _single = len(_accts) == 1
        for acct, rec in _accts.items():
            if not isinstance(rec, dict):
                continue
            if _migrated:
                # ★ 2026-10-27：每个 slot 是一个独立 role_id；全部枚举，
                #   不再“单账号只返回 canonical”（那会让排行榜只剩一个角色）。
                for slot in (rec.get('slots') or []):
                    if not isinstance(slot, dict):
                        continue
                    rid = str(slot.get('roleId') or '').strip()
                    fn = os.path.basename(str(slot.get('file') or '').strip())
                    path = (os.path.join(SAVE_DIR, fn) if fn
                            else (_ID.role_save_path(None, rid) if rid else ''))
                    if not path or not os.path.exists(path):
                        continue
                    key = rid or path
                    if key in seen:
                        continue
                    seen.add(key)
                    out.append((path, acct))
                continue
            # ---- 未迁移：保持旧行为（canonical 优先 / 各 slot 最新） ----
            canon = canonical_path()
            if (_single or acct == PRIVATE_UUID) and os.path.exists(canon):
                path = canon
            else:
                cands = []
                for slot in (rec.get('slots') or []):
                    fn = (slot or {}).get('file')
                    if fn:
                        cands.append(os.path.join(SAVE_DIR, os.path.basename(fn)))
                cands = [p for p in cands if os.path.exists(p)]
                if not cands:
                    continue
                path = max(cands, key=os.path.getmtime)
            if path in seen:
                continue
            seen.add(path)
            out.append((path, acct))
    except Exception:                              # noqa: BLE001
        out = []
    if out:
        return out
    # 兜底：规范档 + 所有 saves（避免"榜是空的"）
    p = canonical_path()
    if os.path.exists(p):
        out.append((p, 'private'))
        seen.add(p)
    try:
        for f in glob.glob(os.path.join(SAVE_DIR, '*.json')):
            if f in seen:
                continue
            seen.add(f)
            out.append((f, os.path.basename(f)[:16]))
    except Exception:                              # noqa: BLE001
        pass
    return out


def roster() -> list[dict]:
    """**全体账号**的角色快照 —— 排行榜的"私服内真实用户"数据源。

    ★★ 2026-10-24（神兵榜/武藏榜出现重复的个人排名）：
      以前只靠 `_roster_paths()` 里的 `seen`（按**文件路径**）去重。但
      ① 兜底枚举会同时列出「规范档 + `saves/*.json`」，同一角色可能落两个文件；
      ② 多个账号槽位指向不同文件、内容却是同一个 `userid`（重建角色后复用）；
      ⇒ 榜上同一个人占两个排名，点哪一行都跳同一个角色。

      现在**再按 userid 去一次**（保留枚举顺序里靠前的那份 —— 规范档优先）。
      只在 userid 有效（非空、非 0）时去重；userid 缺失的老档没有可靠去重键，
      按 `name` 兜一层，但**不**跨 userid 合并 —— 两个玩家同名是合法的。
    """
    out = []
    seen_uid = set()
    seen_nm = set()
    for path, acct in _roster_paths():
        role = read_role(path)
        if not role:
            continue
        brief = role_brief(role, acct)
        uid = str(brief.get('userid') or '').strip()
        if uid and uid not in ('0', 'None'):
            if uid in seen_uid:
                continue
            seen_uid.add(uid)
        else:
            nm = str(brief.get('name') or '').strip()
            if nm:
                if nm in seen_nm:
                    continue
                seen_nm.add(nm)
        out.append(brief)
    return out


def _save_paths_all() -> list:
    """`saves/*.json` 全量（按 mtime 新→旧）。

    ★ 为什么 `role_by_userid` 需要它：`_roster_paths()` 在**单账号**时会
      一律返回规范档（那是刻意设计 —— 榜上只放"正在玩的那一个"）。
      但**资料面板**要能查到任何历史角色：实测本机的 5 个存档位分别是
      248475 / 783784 / 783785 / 783786 / 783787，各自落在不同文件里，
      而榜行（客户端本地缓存的 `rankingData`）可能还留着旧 userid。
      查不到就会退回"当前角色" ⇒ 点旧行显示的是新角色（张冠李戴）。
    """
    try:
        return sorted(glob.glob(os.path.join(SAVE_DIR, '*.json')),
                      key=os.path.getmtime, reverse=True)
    except Exception:                              # noqa: BLE001
        return []


def _match_userid(path: str, want: str) -> dict:
    """这个档的 `userid` / `brief.userid` / `id` 里有 `want` 吗？有就返回整档。"""
    try:
        with open(path, encoding='utf-8') as f:
            raw = json.load(f)
    except Exception:                              # noqa: BLE001
        return {}
    if isinstance(raw, list):
        raw = raw[0] if raw else {}
    if not isinstance(raw, dict):
        return {}
    # 她上行给的是**字符串**（`RankingUI` 里 `tostring(userid)`），档里可能是数字
    cands = [raw.get('userid'), raw.get('id')]
    br = raw.get('brief')
    if isinstance(br, dict):
        cands.append(br.get('userid'))
    for cand in cands:
        if cand is not None and str(cand).strip() == want:
            return raw
    return {}


def role_by_userid(userid, ctx=None) -> dict:
    """按 `userid` 找**整份角色档**（找不到回 `{}`）。

    ★★ 2026-10-21（排行榜审计）：点榜上某一行时，客户端要的是**被点那个角色**
      的资料，而 `get_user_info` 老实现一律回 `current_role(ctx)`（= 你自己）
      ⇒ 点谁都是自己的面板。

    两级查找：
      1. `_roster_paths()` —— 榜上的行（权威名录，便宜）；
      2. `saves/*.json` 全量 —— 历史存档位里的角色（见 `_save_paths_all` 的注释）。
    """
    want = str(userid or '').strip()
    if not want:
        return {}
    seen = set()
    for path, _acct in _roster_paths():
        seen.add(path)
        hit = _match_userid(path, want)
        if hit:
            return hit
    for path in _save_paths_all():
        if path in seen:
            continue
        hit = _match_userid(path, want)
        if hit:
            return hit
    return {}
