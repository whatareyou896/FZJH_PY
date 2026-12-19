# -*- coding: utf-8 -*-
"""私服数据框架 · 三层统一存储（docs/11 §5）

为什么要有这个模块
------------------
用户 2026-10-21：「私服后台需要搭建一个完整的数据框架从而适配签到、活动，
和类似江湖名士的特权系统，同时也能为各种联机货币系统提供保障、如家园银票」。

现状（改造前）是 29 个 `fz_api/*.py` **各写各的 `*_state.json`**：
  · 没有统一 schema，读旧文件全靠各模块自己 `setdefault`
  · 没有按账号隔离 —— 多身份一开，钱包/签到/特权会直接串账
  · 没有迁移机制，改字段就得手写兼容分支
  · 没有审计，出问题查不到"谁在什么时候改了哪个键"

本模块把存储收敛成三层（见 docs/11 §5.1）：

    ┌ 内容层 content ── 只读，来自官方抓包，带抓取时间与版本
    │   data/content/<kind>.json
    ├ 运行时层 users  ── 按账号隔离，schema_version + 原子写 + 审计
    │   data/users/<account>/<name>.json
    └ 账号层 accounts ── uuid → account_id / userid / 角色槽
        data/accounts.json

**不迁移任何现有模块**：本模块是**新增的底座**，现有模块继续用老路径跑。
迁移按 docs/11 §6 的 P5/P6 逐步做（一次一个模块，每步都能回滚）。

设计取舍
--------
* **内容层只读 + 过期拒载**：抓包数据超过 30 天不再加载（docs/11 §3.4），
  宁可回退到客户端表也不拿过期数据当真值。
* **运行时层按账号分目录**：`data/users/<account>/`，账号 id 来自请求头 `uuid`
  （`BaseHttp.lua:152` `uuid = Game:getIdfv()`），与用户已定的「一 uuid 一身份」一致。
* **原子写**：临时文件 + `os.replace`，半截 JSON 不会毁掉账本。
* **审计**：每次 `save_user` 追加一行 `audit.log`，只记"改了哪些顶层键"，
  不记完整值（避免日志膨胀与敏感数据外泄）。
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
import traceback

# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
SRV_ROOT = os.path.dirname(_HERE)                 # analysis/m1/jhserver

DATA_ROOT = os.environ.get('FZ_DATA_ROOT') or os.path.join(SRV_ROOT, 'data')
CONTENT_DIR = os.path.join(DATA_ROOT, 'content')
USERS_DIR = os.path.join(DATA_ROOT, 'users')
ACCOUNTS_FILE = os.path.join(DATA_ROOT, 'accounts.json')

#: 内容层过期阈值（天）—— 与 `scripts/fz_registry.py` 保持一致
#: 内容层"过期拒载"阈值（天）。**0 = 永不过期**。
#:
#: ★★ 2026-10-22 用户决策「两边都改成不过期」⇒ 置 0。
#:   拒载的兜底是**静默回退**（商城回落成客户端表推导、充值自报 CLOSED），
#:   不报错、不打红字，症状表现为"数据不对"而不是"服务坏了"；而抓包是唯一一份，
#:   过期了也比没有强。`scripts/fz_registry.py` 仍按 30/7 天口径**报告**新鲜度
#:   （只报告、不拒载），所以「该重抓了」这件事依然看得见。
STALE_REJECT_DAYS = 0
STALE_WARN_DAYS = 7

SCHEMA_VERSION = 1


def _ensure_dirs():
    for d in (DATA_ROOT, CONTENT_DIR, USERS_DIR):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# 账号定位
# ---------------------------------------------------------------------------
_SAFE = re.compile(r'[^0-9a-zA-Z_\-]')


def account_id(ctx=None, default='default') -> str:
    """当前请求属于哪个账号 —— **统一角色账**的权威落盘键。

    ★★ 2026-10-21（老板决定「方案 a：私服自建身份为权威」）：
      原来按请求头 `uuid` → `userid` → `default` 取，导致：
        * `data/users/guanfang0d35…/`  按**客户端 uuid** 分目录
        * 换设备/重装 ⇒ 换人 ⇒ 钱包、特权、限时礼包全部"消失"
      现在恒回 `md5(PRIVATE_UUID|PRIVATE_USERID)[:16]`（`4c79e148a9097e0f`），
      客户端上行头一律当**别名**，只在迁移脚本里用过一次。

      参数 `ctx` / `default` 保留：调用方很多，签名不能改。
    """
    import fz_api.role_data as _rd
    return _rd.account_key(ctx)


def user_dir(ctx=None) -> str:
    # ★ 2026-10-27：用 identity.account_dir(ctx) 以尊重 `ctx.deps['here']`
    #   （测试/多实例根目录）；旧常量 USERS_DIR 只作兜底。
    try:
        import fz_api.identity as _ID
        d = _ID.account_dir(ctx)
    except Exception:                              # noqa: BLE001
        d = os.path.join(USERS_DIR, account_id(ctx))
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        pass
    return d


def user_path(ctx, name: str) -> str:
    name = _SAFE.sub('', str(name).replace('.json', '')) or 'state'
    # ★ 2026-10-27：`buffs` 这类纯角色级账走 role state；wallet/privilege 等仍按账号。
    try:
        import fz_api.scopes as _S
        import fz_api.identity as _ID
        if _ID.is_migrated(ctx) and (name + '.json') in _S.ROLE_FILES:
            return _ID.role_state_path(ctx, name + '.json')
    except Exception:                              # noqa: BLE001
        pass
    return os.path.join(user_dir(ctx), name + '.json')


# ---------------------------------------------------------------------------
# 运行时层读写
# ---------------------------------------------------------------------------
def _atomic_write(path: str, data: bytes):
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    tmp = None
    try:
        # 每次写使用同目录独占临时文件，关闭后再替换，兼容 Windows。
        with tempfile.NamedTemporaryFile(mode='wb', dir=directory,
                                         prefix=os.path.basename(path) + '.',
                                         suffix='.tmp', delete=False) as f:
            tmp = f.name
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(8):
            try:
                os.replace(tmp, path)
                break
            except PermissionError as exc:
                # Windows 上杀毒或索引程序可能短暂占用目标文件；持续失败仍原样抛出。
                if os.name != 'nt' or getattr(exc, 'winerror', None) not in (5, 32, 33) or attempt == 7:
                    raise
                time.sleep(min(0.02 * 2 ** attempt, 0.2))
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _audit(ctx, name, keys_changed, note=''):
    """追加一行审计。只记顶层键名，不记值。"""
    try:
        p = os.path.join(user_dir(ctx), 'audit.log')
        line = '%s\t%s\t%s\t%s\t%s\n' % (
            time.strftime('%Y-%m-%dT%H:%M:%S'), account_id(ctx), name,
            ','.join(sorted(keys_changed))[:300], note[:120])
        with open(p, 'a', encoding='utf-8') as f:
            f.write(line)
    except OSError:
        pass


def load_user(ctx, name: str, default=None) -> dict:
    """读某个账号的某份运行时数据。不存在/损坏都回 `default`（默认空 dict）。"""
    p = user_path(ctx, name)
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        if not isinstance(d, dict):
            return dict(default or {})
        d = _migrate(name, d)
        return d
    except (OSError, ValueError):
        return dict(default or {})


def save_user(ctx, name: str, data: dict, note='', *, raise_errors=False) -> bool:
    """原子写、记审计；默认返回是否成功，可要求保留原始写入错误。"""
    if not isinstance(data, dict):
        return False
    out = dict(data)
    # ★ 2026-10-28：不能把调用方更高的结构版本写回旧值。钱包已经是 v2
    #   （currencies 账号桶 + roles 角色桶），save_user 再写 1 会让下次迁移
    #   误判成 v1。取较大值。
    try:
        _old_sv = int(out.get('schema_version') or 0)
    except (TypeError, ValueError):
        _old_sv = 0
    out['schema_version'] = max(SCHEMA_VERSION, _old_sv)
    out['updated_at'] = int(time.time())
    out['account'] = account_id(ctx)
    out['revision'] = int(out.get('revision') or 0) + 1
    try:
        _atomic_write(user_path(ctx, name),
                      json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    except OSError:
        if raise_errors:
            raise
        return False
    _audit(ctx, name, [k for k in out if k not in
                       ('schema_version', 'updated_at', 'account', 'revision')], note)
    return True


#: 迁移表：`{name: {old_version: fn(data) -> data}}`。
#: 新模块加字段时**不要**在业务代码里写兼容分支，加一条迁移即可。
MIGRATIONS: dict[str, dict[int, object]] = {}


def _migrate(name: str, data: dict) -> dict:
    v = int(data.get('schema_version') or 0)
    table = MIGRATIONS.get(name) or {}
    guard = 0
    while v < SCHEMA_VERSION and v in table and guard < 20:
        try:
            data = table[v](data) or data
        except Exception:                               # noqa: BLE001
            traceback.print_exc()
            break
        v += 1
        data['schema_version'] = v
        guard += 1
    return data


# ---------------------------------------------------------------------------
# 内容层（只读，来自官方抓包）
# ---------------------------------------------------------------------------
_CONTENT_CACHE: dict[str, tuple[float, dict]] = {}


def content_path(kind: str) -> str:
    return os.path.join(CONTENT_DIR, _SAFE.sub('', str(kind)) + '.json')


def get_content(kind: str, default=None, require_fresh: bool = True) -> dict:
    """读某类内容（store / activity / sign / privilege / rank / config）。

    ★ **过期拒载**（阈值 `STALE_REJECT_DAYS`，**0 = 关闭**）：`captured_at_utc` 超过阈值
      的一律不返回，避免"官方三个月前下架的活动又被我们上架"。
      ★ 2026-10-22 起阈值已置 0（用户决策「两边都改成不过期」）—— 因为拒载的兜底是
      **静默回退**：商城会掉回客户端表推导、充值是自报 CLOSED，都不报错，
      症状表现为"数据不对"而不是"服务坏了"，排查方向会被带偏。
      `require_fresh=False` 仍可强制读（人工排查时用）。
    """
    p = content_path(kind)
    try:
        mtime = os.path.getmtime(p)
    except OSError:
        return dict(default or {})
    cached = _CONTENT_CACHE.get(kind)
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return dict(default or {})
    if not isinstance(d, dict):
        return dict(default or {})
    if require_fresh:
        cap = d.get('_captured_at_utc') or d.get('captured_at_utc')
        age = _age_days(cap)
        if STALE_REJECT_DAYS and age is not None and age >= STALE_REJECT_DAYS:
            return dict(default or {})
        d['_stale'] = age is not None and age >= STALE_WARN_DAYS
        d['_age_days'] = age
    _CONTENT_CACHE[kind] = (mtime, d)
    return d


def _age_days(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        import datetime as _dt
        t = _dt.datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
        return (_dt.datetime.now(_dt.timezone.utc) - t).total_seconds() / 86400.0
    except Exception:                                   # noqa: BLE001
        return None


def content_version(kind: str) -> str | None:
    d = get_content(kind, require_fresh=False)
    return d.get('_captured_at_utc') or d.get('captured_at_utc')


def put_content(kind: str, payload: dict, captured_at_utc: str,
                source: str = '', notes: str = '') -> bool:
    """写内容层。**只应由 `scripts/fz_apply_content.py` 调用**，业务模块不要写。

    写之前先备份旧版到 `data/content/.history/<kind>@<ts>.json` —— 内容层也要能回滚。
    """
    _ensure_dirs()
    out = dict(payload)
    out['_captured_at_utc'] = captured_at_utc
    out['_source'] = source
    out['_notes'] = notes
    out['_applied_at_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    p = content_path(kind)
    try:
        if os.path.exists(p):
            hist = os.path.join(CONTENT_DIR, '.history')
            os.makedirs(hist, exist_ok=True)
            stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
            os.replace(p, os.path.join(hist, '%s@%s.json' % (kind, stamp)))
        _atomic_write(p, json.dumps(out, ensure_ascii=False, indent=1).encode('utf-8'))
        _CONTENT_CACHE.pop(kind, None)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# 钱包（联机货币，docs/11 §5.6）
# ---------------------------------------------------------------------------
#: 全部货币种类。
#:
#: ★ 官方口径：`res/script/others/monetarymanagement.lua["Sheet1"]` 共 **29 种**
#:   （2026-10-21 从官方热更新后的表读出，含 `currencyId`/`name`/`totalLimit`）。
#:   这里是官方 29 种 + 私服自己在用的 9 种（碎银/冥币/功勋/声望/捐赠…）。
#:
#: ★ 新增币种必须加在这里，否则 `add/spend` 会拒绝
#:   —— 目的是让"拼写错误"暴露成 None，而不是静默建出一个永远为 0 的新币种。
CURRENCIES = (
    # ——— 官方 monetarymanagement.lua 的 29 种 ———
    'amartial', 'bmartial', 'cmartial', 'dmartial',        # 武学要领/心得/至极/功法学识
    'jinchanzhu', 'canyechoice', 'canyechoice2', 'liujinye',
    'skillUpItem01', 'skillUpItem02', 'skillUpItem03', 'skillUpItem04',
    'skillUpItem05', 'skillUpItem06', 'skillUpItem07', 'skillUpItem08',
    'zongheng', 'ningshendan', 'yinpiao', 'yuanbao', 'bianpao', 'miyao',
    'jiaozi', 'prewxplus', 'tenyearscoin', 'tenyearscoin2',
    'meditateenergy', 'cangwuling', 'jiaochangcoin',
    # ——— 私服/活动/商店在用的 ———
    'money', 'mingbi', 'gbpoint', 'renown', 'reputation', 'donate',
    'sgbpoint', 'gongxian', 'gongxiandian',
    # ★ 2026-10-21（货币统一审计）：这 8 个 id 以前散落在门派/家园模块的**本地账本**里
    #   （`teacherbuild_state.*.bmaterials1..6`、`social_family_state.*.prestige`、
    #   角色档里的 `meiyu`）。收进注册表后它们只能存在于钱包里，
    #   否则 `wallet.add()` 会直接返回 None ⇒ 扣款"成功"但没扣。
    'bmaterials1', 'bmaterials2', 'bmaterials3',
    'bmaterials4', 'bmaterials5', 'bmaterials6',
    'meiyu', 'prestige',
    # ★ 2026-10-21（活动代币统一）：这些以前各存在 `activities_state.json`
    #   / `action_festival_state.json` / `dream_world` 的模块本地字段里，
    #   和钱包是两份账、且有几处"白送"。现在统一进钱包。
    'duobaoling',                  # 夺宝令（江湖夺宝）
    'jianghuling', 'wuxueminglu',  # 江湖令 / 武学名录（名武录）
    'yirenitem1', 'baifangmingtie',  # 异人名帖 / 拜会名帖（名人录）
    'xiangnang',                   # 香囊钥匙（香囊秘格）
    'baiduo',                      # 白堕/佳酿（醉仙楼·举杯共饮）
    'fukuyaoshi',                  # 府库密钥（地仓府库）
    'haoyuntongbao',               # 好运通宝（江湖好运来）
    'dreamCoins', 'dreamYiYu',     # 梦境币 / 梦内呓语
    # ★ 2026-10-23（#18）：饰品材料。以前 `items_currency` 写钱包、
    #   `misc_systems` 写 `misc_state.mask.spcl`，绣女分解的材料面具界面看不到。
    'spcl',
    # ★ 2026-11-25（接口审计 wallet-items-01）：客户端奖励/活动早已在用的
    #   三种“属性币”，以前没注册进钱包 ⇒ `wallet.add` 返回 None，桥接 handler
    #   仍把客户端上报值当成功回显（假获得、零落账）。注册后按角色桶入账。
    'molizhu',        # 墨璃珠（fb221 等地图事件奖励）
    'zhounianqin_jf', # 新春礼券/周年庆积分（节日活动）
    'zhounianqin_cz', # 充值积分（周年兑换另一入口）
    'zjjifen',        # 战绩积分/功绩（BaseResults「增加货币」）
    'zhenpinquan1',   # 珍品券（江湖珍品阁抽奖/兑换）
)

WALLET = 'wallet'


# ★★ 2026-10-21（货币统一审计 finding #2）：这里原来还有**第二套钱包实现**
#   （`_wallet` / `get_currency` / `add_currency` / `spend_currency` / `wallet_snapshot`），
#   直接读写 `data/users/<key>/wallet.json`，**没有**迁移守卫、**没有**透支保护、
#   **没有**大额告警。它与 `fz_api/wallet.py` 是同一个文件的第二个写入口。
#   已全部删除，唯一入口是 `fz_api.wallet`。
#   （`WALLET = 'wallet'` 保留 —— 那是文件名常量，不是实现。）
