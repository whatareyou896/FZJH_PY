# -*- coding: utf-8 -*-
"""作用域路由 —— 把 `ctx.load_json/save_json` 的名字解析到正确目录。

改造前所有模块都写 `<jhserver>/<name>`；20+ 份 `*_state.json` 是全局单例，
没有账号/角色/存档位维度。本模块按三类作用域路由：

    role     纯角色级：items_state.json / meridian_state.json / fist_* / homeland*
             → data/users/<account_id>/roles/<role_id>/state/<name>
    account  账号级：wallet / privilege / limit_package / gift_once / inherit_skin
             → data/users/<account_id>/<name>
    mixed    同一文件混了账号键与角色键（_KEEP_KEYS 那 6 份）
             → 账号键留在根文件，其余进 role state；读取时合并
    world    其它（内容层/系统账/生成物）→ 根目录，不随角色重置

**迁移开关**：`identity.is_migrated()` 为假时，本模块完全保持旧行为
（role/mixed 仍读写根目录）。这样代码可以先上线，迁移脚本再切。

⚠ 未登记的名字一律按 world 处理（根目录），避免新增文件被误搬。
"""
from __future__ import annotations

import json
import os

import fz_api.identity as ID


#: 纯角色级文件 —— 与 account_archive._ROLE_STATE_FILES 同源，另加家园/情报/购房等。
ROLE_FILES = {
    'items_state.json',
    'meridian_state.json',
    'fist_main_state.json',
    'fist_liangong_state.json',
    'selfskill_state.json',
    'social_family_state.json',
    'teacherbuild_state.json',
    'shenbing_state.json',
    'challengemap_state.json',
    'dream_world_state.json',
    'mailbox_state.json',
    'misc_daily_state.json',
    'biwu_state.json',
    'content_fill_state.json',
    'gm_test_state.json',
    'intelligence.json',
    'sign_state.json',
    # ★ 2026-12-06 审查（109）：累计签到已领档位/回执。以前只有 sign_state.json
    #   登记，这份在根目录 ⇒ 多个角色共用“已领档位”，A 领过 B 就领不了。
    'sign_prize_state.json',
    # ★ 2026-12-06 审查（109）：两个新活动的账；官方按 uid（角色）分键。
    #   不登记会落世界根目录：换角色共享进度，存档导出/导入也不带。
    'anniversary_login_state.json',
    'item_recycle_state.json',
    # ★ 2026-12-06 审查（109，预存在）：珍品阁抽奖次数/兑换次数应按角色。
    'zhenpinge_state.json',
    'insight_state.json',
    'family_group_state.json',
    'jy_reset_state.json',
    'jy_open_state.json',
    'house_shop_state.json',
    'homeland.json',
    'homeland_state.json',
    'homeland_home_state.json',
    'homeland_land_state.json',
    'homeland_life_state.json',
    'homeland_person_state.json',
    'buffs.json',
}

#: 账号级文件（`data/users/<account>/<name>`）
ACCOUNT_FILES = {
    'wallet.json',
    'privilege.json',
    'limit_package.json',
    'gift_once.json',
    'inherit_skin_state.json',       # 血脉/皮肤：账号级，重置保留皮肤
}

#: 混合文件：键名 → 属于**账号**的白名单（其余归角色）。
#: 这是 `account_archive._KEEP_KEYS` 的独立副本；改一处必须改两处（迁移脚本会校验）。
MIXED_FILES = {
    'misc_state.json': ('account',),
    'misc_extra_state.json': ('recharge', 'yashi', 'email_auth'),
    'map_shop_state.json': ('spend_tier',),
    'shop_store_state.json': ('privileges', 'volumes', 'virtualGoods',
                              'purchased', 'order_seq', 'orders'),
    'activities_state.json': ('dataVer',),
    'action_festival_state.json': ('total_spend', 'voucher', 'recharge'),
}

#: 明确的世界/系统文件（根目录，不导出、不随角色清）
WORLD_FILES = {
    'account_archive_state.json',
    'identity_migration_state.json',
    'identity_migration_journal.jsonl',
    'test_packs.json',
    'permissive_gap.json',
    'client_items_extra.json',
    'client_lua_overrides.json',
    'official_get_game_config.meta.json',
}


def _root(ctx, name: str) -> str:
    return os.path.join(ID.here_of(ctx), name)


def _role_path(ctx, name: str) -> str:
    return ID.role_state_path(ctx, name)


def account_path(ctx, name: str) -> str:
    return os.path.join(ID.account_dir(ctx), name)


def path(ctx, name: str) -> str:
    """`Ctx.data_file()` 的唯一解析入口。未迁移时保持旧路径。"""
    if not ID.is_migrated(ctx):
        if name in ACCOUNT_FILES:
            return account_path(ctx, name)
        return _root(ctx, name)
    if name in ROLE_FILES:
        return _role_path(ctx, name)
    if name in ACCOUNT_FILES:
        return account_path(ctx, name)
    return _root(ctx, name)


# ---------------------------------------------------------------------------
# 读写
# ---------------------------------------------------------------------------
def _read(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:                              # noqa: BLE001
        return default


def _write(path, obj) -> None:
    ID.write_json_atomic(path, obj)


def load(ctx, name: str, default=None):
    migrated = ID.is_migrated(ctx)
    if not migrated:
        if name in ACCOUNT_FILES:
            return _read(account_path(ctx, name),
                         default if default is not None else {})
        return _read(_root(ctx, name), default if default is not None else {})

    if name in MIXED_FILES:
        keep = MIXED_FILES[name]
        acct = _read(_root(ctx, name), {}) or {}
        role = _read(_role_path(ctx, name), {}) or {}
        if not isinstance(acct, dict):
            acct = {}
        if not isinstance(role, dict):
            role = {}
        out = dict(role)
        for k in keep:
            if k in acct:
                out[k] = acct[k]
        return out

    if name in ROLE_FILES:
        p = _role_path(ctx, name)
        if os.path.exists(p):
            return _read(p, default if default is not None else {})
        # 新角色/新 role_id 的 state 为空时**不回退根目录**，
        # 否则会把上一个角色/全局单例的进度当成自己的。
        return default if default is not None else {}

    if name in ACCOUNT_FILES:
        return _read(account_path(ctx, name),
                     default if default is not None else {})

    return _read(_root(ctx, name), default if default is not None else {})


def save(ctx, name: str, obj):
    migrated = ID.is_migrated(ctx)
    if not migrated:
        if name in ACCOUNT_FILES:
            _write(account_path(ctx, name), obj)
        else:
            _write(_root(ctx, name), obj)
        return obj

    if name in MIXED_FILES:
        keep = MIXED_FILES[name]
        obj = obj if isinstance(obj, dict) else {}
        role_part = {k: v for k, v in obj.items() if k not in keep}
        acct_path = _root(ctx, name)
        acct = _read(acct_path, {}) or {}
        if not isinstance(acct, dict):
            acct = {}
        for k in keep:
            if k in obj:
                acct[k] = obj[k]
        _write(acct_path, acct)
        _write(_role_path(ctx, name), role_part)
        return obj

    if name in ROLE_FILES:
        _write(_role_path(ctx, name), obj)
        return obj

    if name in ACCOUNT_FILES:
        _write(account_path(ctx, name), obj)
        return obj

    _write(_root(ctx, name), obj)
    return obj
