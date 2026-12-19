# -*- coding: utf-8 -*-
"""GM 测试接口（服务端补齐）

背景
----
客户端 GM 后台（DebugLayer 的「测试页面」）有 37 个 `test_*` / `delete_*` 接口，
服务端**一个都没实现**。而 `fz_boot_server` 有一条「宽容兜底」——
未实现的 `/api/v5/*` 一律回 `errcode=0` + 空结构 ⇒ GM 按钮**看起来成功、实际什么都没做**，
比直接报错更难查。

本模块按**客户端契约**（`work` 里逐条挖出来的上行/下行字段）补齐这些接口。
凡是能落到既有账本的都**真做**；做不到的显式记日志并回 `errcode=0`
（客户端只判 errcode，不会卡界面）。

契约来源（每个分支的注释里带行号）
----------------------------------
* `HttpManager.lua`：方法名 → URL
* `client_fz.bak-0/.bak-1` 的 `TestLayer.lua` / `GMLayer.lua`：调用点与回调字段
  （现役 `client_fz/.../DebugLayer/*.lua` 被官方热更新抹成了 `return {}`）
"""
from __future__ import annotations

import copy
import json
import os
import time

TITLE = 'GM 测试接口（服务端补齐）'

ENDPOINTS = [
    # 货币 / 资源
    'test_currency', 'test_add_martial_currency', 'test_add_zhao_currency',
    'test_add_zhaoNum', 'test_add_talent_page', 'test_chongzhi',
    # 自创武学增强（2026-11-15）
    'test_unlock_all_selfskill_style', 'test_max_selfskill_zhaos',
    'test_fill_selfskill_zhaos', 'test_set_selfskill_quality',
    # 任务 / 挂机
    'test_update_task', 'test_reset_task', 'test_get_hang_task', 'test_update_hang_task',
    'test_get_fist_task', 'test_update_fist_task',
    # 门派 / 师门
    'test_update_user_family', 'test_remove_menpai_team', 'test_sect_build_action',
    'test_reset_sect_guidance', 'test_update_building_degree',
    # 拳脚 / 练功 / 心法
    'test_add_fist_feel_point', 'test_set_fist_branch_level',
    'test_set_fist_reflect_level', 'test_set_fist_technique_level',
    'test_add_liangong_tili', 'test_update_technique_feature',
    'gm_fist_all',
    # 雅士 / 轶闻
    'test_update_yashi', 'test_revert_anecdote',
    # 书页 / 道具
    'test_clear_book', 'test_delete_book', 'delete_book_dayLimit', 'test_exchange_goods',
    # 清理
    'test_delete_initial_meirongwan', 'test_delete_all_ui_themes', 'delete_all_data',
    'delete_user_point', 'delete_user_point_rank', 'delete_ciguan_redis',
    'delete_fond_dream_role', 'resetDailyRecord',
    'crontab_count_zhengji', 'crontab_gen_exam_reward',
]

STATE = 'gm_test_state.json'


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------
def _num(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _s(v):
    return '' if v is None else str(v)


def _st(ctx):
    d = ctx.load_json(STATE, None)
    return d if isinstance(d, dict) else {}


def _fl():
    """拳脚/练功/挂机的**权威账本**模块（`fist_liangong_state.json`）。"""
    try:
        import fz_api.fist_liangong as m
        return m
    except Exception:                          # noqa: BLE001
        return None


def _fm(ctx):
    """GM 写拳脚前先打开服务端门禁（get_fist_info 的 unlocked 检查）。"""
    try:
        import fz_api.fist_main as m
        return m.gm_ensure_unlocked(ctx)
    except Exception:                          # noqa: BLE001
        return _load(ctx, 'fist_main_state.json')


def _save(ctx, st):
    ctx.save_json(STATE, st)


def _items():
    try:
        import fz_api.items_currency as ic
        return ic
    except Exception:                              # noqa: BLE001
        return None


def _wallet():
    try:
        import fz_api.wallet as w
        return w
    except Exception:                              # noqa: BLE001
        return None


def _cv(ctx):
    """货币版本（客户端约定：每次货币变动 +1）。"""
    w = _wallet()
    try:
        return int(w._migrate_once(ctx).get('revision') or 1)
    except Exception:                              # noqa: BLE001
        return int(time.time()) % 100000


def _load(ctx, name):
    d = ctx.load_json(name, None)
    return d if isinstance(d, dict) else {}


def _player_family(ctx):
    """当前角色所在门派（师门账的档键）。GM 请求通常不带 familyId。"""
    try:
        import fz_api.role_data as _RD
        fam = (_RD.current_role(ctx) or {}).get('family') or {}
        return _s(fam.get('name'))
    except Exception:                          # noqa: BLE001
        return ''


def _role_doc_write(ctx, mutator, backup=True):
    """读规范角色档 → `mutator(doc[0])` 返回 True 才写回。

    ★ 2026-10-28：GM 要改角色档里的字段（teacherTask / selfCreatedSkillData /
      officialType / _flags）时统一走这里：写前备份 + 原子写，避免各端点
      各写各的、半截 JSON 把活档弄坏。
    """
    try:
        import fz_api.role_data as RD
        path = RD.canonical_path(ctx)
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
        if isinstance(doc, dict):
            doc = [doc, {}]
        if not isinstance(doc, list) or not doc or not isinstance(doc[0], dict):
            return False, '角色档结构异常'
        if not mutator(doc[0]):
            return False, ''
        if backup:
            try:
                import shutil
                bdir = os.path.join(os.path.dirname(path), '..', 'backups')
                bdir = os.path.abspath(bdir)
                os.makedirs(bdir, exist_ok=True)
                shutil.copy2(path, os.path.join(
                    bdir, 'gm_role_%s.json' % time.strftime('%Y%m%d_%H%M%S')))
            except Exception:                  # noqa: BLE001
                pass
        RD.write_json_atomic(path, doc)
        return True, ''
    except Exception as e:                     # noqa: BLE001
        return False, str(e)


def _save_named(ctx, name, st):
    ctx.save_json(name, st)


def _note(ctx, msg):
    try:
        ctx.log('[GM] ' + msg)
    except Exception:                              # noqa: BLE001
        pass


def _selfskill_sync_learned(ctx, book, zhaos):
    """把自创书籍的 `zhaos` 同步进角色档 `selfCreatedSkillData`（只对已学书生效）。

    已学自创武学在角色档里有一份**独立的 Skill 实例**（战斗/技能面板读它）；
    只改 `selfskill_state.json` 时书架会变、已学武学不变（`test_add_zhaoNum` 的老坑）。
    """
    try:
        bid = _s(book.get('id'))
        if not bid:
            return False, 'no book id'

        def _mut(role):
            data = role.get('selfCreatedSkillData')
            hit = False
            if isinstance(data, dict):
                for key in list(data.keys()):
                    ks = str(key)
                    if ks == bid or ks.endswith('_selfCreatedSkill_' + bid):
                        rec = data.get(key)
                        if isinstance(rec, dict):
                            rec['zhaos'] = copy.deepcopy(zhaos)
                            hit = True
            elif isinstance(data, list):
                for row in data:
                    if not isinstance(row, dict):
                        continue
                    rid = str(row.get('id') or '')
                    if rid == bid or rid.endswith('_selfCreatedSkill_' + bid):
                        row['zhaos'] = copy.deepcopy(zhaos)
                        hit = True
            return hit

        ok, err = _role_doc_write(ctx, _mut)
        return (True, '') if ok else (False, err or '未学习')
    except Exception as e:                     # noqa: BLE001
        return False, str(e)


# ---------------------------------------------------------------------------
# 主分发
# ---------------------------------------------------------------------------
def handle(ctx):
    ep = ctx.endpoint

    # ======================================================= 货币 / 资源
    if ep == 'test_currency':
        # TestLayer.lua:4993-5004：`{currencyId, num, action, dataVer}`
        #   回调读 `data.dataVer` → `setCurrencyVersion(data.dataVer)`
        cid = _s(ctx.param('currencyId'))
        n = _num(ctx.param('num'), 0)
        act = _s(ctx.param('action')).lower()
        if not cid:
            return ctx.fail('缺少 currencyId', '★ GM.test_currency 缺币种', errcode=1)
        w = _wallet()
        if w is None:
            return ctx.fail('钱包不可用', '★ GM.test_currency：wallet 未加载', errcode=1)
        if act == 'remove':
            n = -abs(n)
        # ★★ 2026-10-24（「背包升级显示碎银不足（实际充足）」）：支持 action=set。
        #   客户端 GM「一键增加人物属性」本地 `role:setAttr("money", 9999999)` 后，
        #   再用 **set 语义**把唯一钱包对齐到同一个数 —— 钱包（扣费账本）当场知情，
        #   玩家加完钱马上点背包/仓库升级也不会再报「碎银不足」。
        #   （上传/下载路径另有只增不减对账兜底，那是给没走这条推送的入口用的。）
        if act == 'set':
            try:
                import fz_api.store as _ST
            except Exception:                          # noqa: BLE001
                return ctx.fail('钱包不可用', '★ GM.test_currency set：store 未加载', errcode=1)
            if cid not in _ST.CURRENCIES:
                return ctx.fail('未知币种 %s' % cid,
                                '★ GM.test_currency set 未知币种 %s' % cid, errcode=1)
            r = w.set_(ctx, cid, max(0, n))
            _note(ctx, 'test_currency set %s = %d' % (cid, r))
            return ctx.ok({'currencyVersion': _cv(ctx), 'currencyId': cid, 'balance': r},
                          '★ GM 设货币 %s = %d（钱包已同步）' % (cid, r))
        r = w.add(ctx, cid, n, ref='gm')
        if r is None:
            return ctx.fail('余额不足或币种非法', '★ GM.test_currency %s %+d 失败' % (cid, n),
                            errcode=1)
        _note(ctx, 'test_currency %s %+d → %d' % (cid, n, r))
        return ctx.ok({'currencyVersion': _cv(ctx), 'currencyId': cid, 'balance': r},
                      '★ GM 改货币 %s %+d → %d' % (cid, n, r))

    if ep == 'test_add_martial_currency':
        # TestLayer.lua:4961-4969：「一键增加武学突破相关货币各1000」
        w = _wallet()
        if w is None:
            return ctx.fail('钱包不可用', '★ GM：wallet 未加载', errcode=1)
        got = {}
        for cid in ('amartial', 'bmartial', 'cmartial', 'dmartial'):
            got[cid] = w.add(ctx, cid, 1000, ref='gm')
        _note(ctx, 'test_add_martial_currency → %s' % got)
        return ctx.ok({'currencyVersion': _cv(ctx)}, '★ GM 武学四币各 +1000：%s' % got)

    if ep == 'test_add_zhao_currency':
        # TestLayer.lua:4980-4989：招式突破相关「续卷」道具各 1000
        ic = _items()
        n = 0
        items = []
        try:
            items = list((ic.break_through_items() or {}).keys()) if ic else []
        except Exception:                          # noqa: BLE001
            items = []
        for iid in items:
            try:
                if ic and ic.add_count(ctx, iid, 1000):
                    n += 1
            except Exception:                      # noqa: BLE001
                pass
        _note(ctx, 'test_add_zhao_currency：%d/%d 种续卷各 +1000' % (n, len(items)))
        return ctx.ok({}, '★ GM 招式突破续卷 %d 种各 +1000' % n)

    if ep == 'test_add_zhaoNum':
        # TestLayer.lua:3079-3106：`{skillId, number}` → 自创武学招式数 +number
        # ★ 2026-10-28：真账本是 `selfskill_state.json` 的 books/creating.zhaos，
        #   不是 gm_test_state.zhaoNum（没有任何系统读它）。
        sid = _s(ctx.param('skillId') or (ctx.args[0] if ctx.args else ''))
        n = max(1, _num(ctx.param('number'), 1))
        try:
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            # 客户端打印的 id 形如 `userid_selfCreatedSkill_<bookId>`，
            # 玩家可能原样粘贴回来；先精确匹配，再退回后缀。
            sid_key = SS._key(sid)
            tail = sid_key.split('_')[-1]
            book = SS._find_book(p, sid)
            if book is None:
                book = SS._find_book(p, tail)
            if book is None and isinstance(p.get('creating'), dict):
                cid = SS._key(p['creating'].get('id'))
                if cid in (sid_key, tail):
                    book = p['creating']
            if book is None:
                return ctx.fail('没有这本书：%s' % sid,
                                '★ GM 自创招式：找不到 %s' % sid, errcode=1)
            zhaos = book.get('zhaos')
            if not isinstance(zhaos, list):
                zhaos = book['zhaos'] = []
            # `build 的 templateId` 是 skillTemplates 的 id，不是武学三型；
            # 先反查模板拿 thirdType，_best_effort_zhao 才按正确池子出招。
            tpl = SS._res('skill_tpl', {}).get(SS._key(book.get('templateId')))
            third = _num(tpl.get('thirdType'), 0) if isinstance(tpl, dict) else 0
            limit = _num((SS._res('zhao_max', {}) or {}).get(SS._key(third)), 49)
            room = max(0, int(limit) - len(zhaos))
            n = min(n, room)
            added = 0
            for _i in range(n):
                z = SS._best_effort_zhao(third)
                if z is None:
                    break
                z['index'] = len(zhaos) + 1
                z['name'] = 'GM招式%d' % z['index']
                zhaos.append(z)
                added += 1
            SS._save(ctx, st2)
            # ★★ 2026-10-28（隐藏 bug）：已完成**且已学习**的书，角色档
            #   `selfCreatedSkillData` 里有一份独立的 Skill 实例（战斗/技能面板读它）。
            #   只改 `selfskill_state.books` 时，GM 加的招式在书架上能看到，
            #   但已学武学不会变 —— 这里把同一份 zhaos 同步进角色档。
            if added and book is not p.get('creating'):
                try:
                    bid = SS._key(book.get('id'))

                    def _sync_learned_zhaos(role):
                        data = role.get('selfCreatedSkillData')
                        hit = False
                        if isinstance(data, dict):
                            for key in list(data.keys()):
                                ks = str(key)
                                if ks == bid or ks.endswith('_selfCreatedSkill_' + bid):
                                    rec = data.get(key)
                                    if isinstance(rec, dict):
                                        rec['zhaos'] = copy.deepcopy(zhaos)
                                        hit = True
                        elif isinstance(data, list):
                            for row in data:
                                if not isinstance(row, dict):
                                    continue
                                rid = str(row.get('id') or '')
                                if rid == bid or rid.endswith('_selfCreatedSkill_' + bid):
                                    row['zhaos'] = copy.deepcopy(zhaos)
                                    hit = True
                        return hit

                    ok_sync, err_sync = _role_doc_write(ctx, _sync_learned_zhaos)
                    if not ok_sync:
                        _note(ctx, 'test_add_zhaoNum 同步已学书籍失败：%s' % (err_sync or '未学习'))
                except Exception as _se:           # noqa: BLE001
                    _note(ctx, 'test_add_zhaoNum 同步已学书籍异常：%s' % _se)
            _note(ctx, 'test_add_zhaoNum skill=%s +%d/%d → 共 %d 招'
                  % (sid, added, n, len(zhaos)))
            return ctx.ok({'skillId': sid, 'zhaos': len(zhaos)},
                          '★ GM 自创武学 %s 招式 +%d（共 %d 招）'
                          % (sid, added, len(zhaos)))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('自创招式写入失败：%s' % e,
                            '★ GM test_add_zhaoNum 失败：%s' % e, errcode=1)

    if ep == 'test_unlock_all_selfskill_style':
        # ★ 2026-11-15（「自创相关的修改功能想多一点」）：一键解锁全部
        #   颜料 / 武学名后缀 / 招式描述系列。服务端这三个 list 本来就是
        #   "解锁即记录"（不扣元宝），GM 直接补齐最省事、也不依赖客户端逐个点。
        try:
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            colors = sorted(SS._res('color', {}).keys())
            affixs = sorted(SS._res('affix_txt', {}).keys())
            series = sorted(SS._res('dsc_series', {}).keys())
            p['colors'] = colors
            p['affixs'] = affixs
            p['dscXiLie'] = series
            SS._save(ctx, st2)
            _note(ctx, 'test_unlock_all_selfskill_style colors=%d affixs=%d series=%d'
                  % (len(colors), len(affixs), len(series)))
            return ctx.ok({'colors': len(colors), 'affixs': len(affixs),
                           'series': len(series)},
                          '★ GM 自创样式全解锁（颜料 %d / 后缀 %d / 描述系列 %d）'
                          % (len(colors), len(affixs), len(series)))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('自创样式解锁失败：%s' % e,
                            '★ GM test_unlock_all_selfskill_style 失败：%s' % e,
                            errcode=1)

    if ep == 'test_max_selfskill_zhaos':
        # ★ 2026-11-15：把所有自创书的招式提到 **品质 4（神通）+ 满 6 条词缀**。
        #   词缀仍从她自己的 `liLianTaskZhaos["词缀规则"]` 随机池里抽
        #   （`SS._roll_affixs`），不造表外数据；已学书籍同步进角色档。
        try:
            import random as _random
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            rng = _random.Random()
            books = [b for b in (p.get('books') or []) if isinstance(b, dict)]
            if isinstance(p.get('creating'), dict):
                books.append(p['creating'])
            total, synced = 0, 0
            for book in books:
                zhaos = book.get('zhaos')
                if not isinstance(zhaos, list) or not zhaos:
                    continue
                for z in zhaos:
                    if not isinstance(z, dict):
                        continue
                    z['quality'] = 4
                    atk, dfn = SS._roll_affixs(4, rng)
                    z['atkAffixs'] = atk
                    z['defAffixs'] = dfn
                    total += 1
                if book is not p.get('creating'):
                    ok_sync, why = _selfskill_sync_learned(ctx, book, zhaos)
                    if ok_sync:
                        synced += 1
                    elif why:
                        _note(ctx, 'test_max_selfskill_zhaos 同步 %s：%s'
                              % (SS._key(book.get('id')), why))
            SS._save(ctx, st2)
            _note(ctx, 'test_max_selfskill_zhaos zhaos=%d books=%d synced=%d'
                  % (total, len(books), synced))
            return ctx.ok({'zhaos': total, 'books': len(books), 'synced': synced},
                          '★ GM 自创招式神通化：%d 招 / %d 本书（已学同步 %d 本）'
                          % (total, len(books), synced))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('自创招式神通化失败：%s' % e,
                            '★ GM test_max_selfskill_zhaos 失败：%s' % e, errcode=1)

    if ep == 'test_fill_selfskill_zhaos':
        # ★ 2026-11-15：把每本书补到 `complete_all_num`（默认 6）招，可直接成书。
        #   新招走 `SS._make_zhao`（真模板/真颜色/真描述/真词缀），品质固定神通；
        #   已够 6 招的书不动。已学书籍同步进角色档。
        try:
            import random as _random
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            rng = _random.Random()
            need = int(_num(SS._res('complete_all_num', 6), 6) or 6)
            want = _num(ctx.param('number'), 0)
            if want > 0:
                need = max(need, int(want))
            books = [b for b in (p.get('books') or []) if isinstance(b, dict)]
            if isinstance(p.get('creating'), dict):
                books.append(p['creating'])
            added, touched, synced = 0, 0, 0
            for book in books:
                zhaos = book.get('zhaos')
                if not isinstance(zhaos, list):
                    zhaos = book['zhaos'] = []
                room = max(0, need - len(zhaos))
                if room <= 0:
                    continue
                tpl = SS._res('skill_tpl', {}).get(SS._key(book.get('templateId'))) or {}
                third = _num(tpl.get('thirdType'), 0) if isinstance(tpl, dict) else 0
                maps = _num(tpl.get('tujianLv'), 1) if isinstance(tpl, dict) else 1
                for _i in range(room):
                    quality = SS._roll_quality(maps, rng, p)
                    z = SS._make_zhao(p, third, 1, quality, len(zhaos) + 1, rng)
                    if z is None:
                        z = SS._best_effort_zhao(third, rng)
                        if z is None:
                            break
                        z['index'] = len(zhaos) + 1
                    zhaos.append(z)
                    added += 1
                touched += 1
                if book is not p.get('creating'):
                    ok_sync, why = _selfskill_sync_learned(ctx, book, zhaos)
                    if ok_sync:
                        synced += 1
                    elif why:
                        _note(ctx, 'test_fill_selfskill_zhaos 同步 %s：%s'
                              % (SS._key(book.get('id')), why))
            SS._save(ctx, st2)
            _note(ctx, 'test_fill_selfskill_zhaos added=%d books=%d synced=%d need=%d'
                  % (added, touched, synced, need))
            return ctx.ok({'added': added, 'books': touched, 'synced': synced,
                           'need': need},
                          '★ GM 自创招式补齐：新增 %d 招 / %d 本书（目标 %d 招）'
                          % (added, touched, need))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('自创招式补齐失败：%s' % e,
                            '★ GM test_fill_selfskill_zhaos 失败：%s' % e, errcode=1)

    if ep == 'test_set_selfskill_quality':
        # ★ 2026-11-17：新建品质开关。默认 random（可刷词条）；切换 top 后
        #   固定神通。只改 selfskill_state 的当前玩家，不动已生成招式，也不进存档模型。
        try:
            import fz_api.self_created_skill as SS
            r = SS.set_quality_mode(ctx, _s(ctx.param('mode')) or 'toggle')
            mode = r.get('qualityMode')
            label = '顶配（固定神通）' if mode == SS.QUALITY_TOP else '随机（可刷词条）'
            _note(ctx, 'test_set_selfskill_quality → %s' % mode)
            return ctx.ok(r, '★ GM 自创新建品质模式：%s' % label)
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('自创品质模式切换失败：%s' % e,
                            '★ GM test_set_selfskill_quality 失败：%s' % e,
                            errcode=1)

    if ep in ('test_add_talent_page', 'test_add_fist_feel_point',
              'test_set_fist_branch_level', 'test_set_fist_reflect_level',
              'test_set_fist_technique_level', 'test_update_technique_feature'):
        # 这些 GM 按钮只写 fist_* 账，不会走 create_fist_info；
        # 先把 unlocked 打开，否则 get_fist_info 仍回 errcode=2。
        _fm(ctx)

    if ep == 'test_add_talent_page':
        # TestLayer.lua:4417-4438：拳脚「技巧心得页」+1，回调读 `data.dataVer`
        fl = _fl()
        if fl is not None:
            data, note = fl.gm_add_talent_page(ctx, 1)
            _note(ctx, note)
            return ctx.ok(data, note)
        # 兜底（模块不可用）：保持旧行为，至少别让界面卡住
        fm = _load(ctx, 'fist_main_state.json')
        fm['talentPage'] = _num(fm.get('talentPage'), 0) + 1
        _save_named(ctx, 'fist_main_state.json', fm)
        _note(ctx, 'test_add_talent_page → %d（FL 不可用，写影子）' % fm['talentPage'])
        return ctx.ok({}, '★ GM 技巧心得页 +1（共 %d）' % fm['talentPage'])

    if ep == 'test_chongzhi':
        # TestLayer.lua:8509-8611：`test_chongzhi/<rechargeType>`
        #   1=6元 2=18元 3=60元 4=168元 5=江湖名士；礼包传 "1/<productKey>"
        arg = _s(ctx.args[0]) if ctx.args else ''
        head = arg.split('/')[0].strip()
        w = _wallet()
        if head == '5':
            try:
                import fz_api.shop_store as ss
                exp = ss._grant_privilege_days(ctx, 'yueka', 30)
                return ctx.ok({}, '★ GM 模拟充值：江湖名士 +30 天（到 %s）'
                              % time.strftime('%Y-%m-%d', time.localtime(exp)))
            except Exception as e:                 # noqa: BLE001
                return ctx.fail('开通失败：%s' % e, '★ GM.test_chongzhi 名士失败', errcode=1)
        # ★ 2026-10-28：`1/<productKey>` 是礼包，不是 6 元档；旧代码 head='1'
        #   会先命中 amount=100 只发 100 元宝，礼包内容永远到不了。
        if '/' in arg:
            _note(ctx, 'test_chongzhi %s（礼包类，未映射）' % arg)
            return ctx.ok({}, '★ GM 模拟充值 %s（礼包内容未映射）' % arg)
        amount = {'1': 100, '2': 320, '3': 1080, '4': 3200}.get(head)
        if amount and w is not None:
            r = w.add(ctx, 'yuanbao', amount, ref='gm-chongzhi')
            _note(ctx, 'test_chongzhi %s → +%d 元宝（余 %s）' % (arg, amount, r))
            return ctx.ok({}, '★ GM 模拟充值 %s：+%d 元宝（余 %s）' % (arg, amount, r))
        # 礼包类：`1/<productKey>` —— 记日志即可（客户端只判 errcode）
        _note(ctx, 'test_chongzhi %s（礼包类，未映射）' % arg)
        return ctx.ok({}, '★ GM 模拟充值 %s（已记录，礼包内容未映射）' % arg)

    # ======================================================= 任务 / 挂机
    if ep == 'test_update_task':
        # TestLayer.lua:3402：`{task_id, data:{start_time,finish_time,end_time,state,dcount,extra}}`
        # ★★ 2026-10-28（数据账审查）：这个按钮客户端写死 `task_id='task22'`，
        #   真正的账本是 `inherit_skin_state.json` 的
        #   `rolePlayers[<role_id>].task`（地宫古迹），不是 teacherbuild 的
        #   师门日常（tasks.lua 里没有 task22）。
        d = ctx.param('data')
        if not isinstance(d, dict):
            d = {}
        tid = _s(ctx.param('task_id') or d.get('task_id') or 'task22')
        try:
            import fz_api.inherit_skin as IS
            st2 = IS._load(ctx)
            p = IS._me(ctx, st2)
            t = p.get('task') if isinstance(p.get('task'), dict) else IS._new_task(ctx, p)
            fields = ('state', 'start_time', 'finish_time', 'end_time',
                      'dcount', 'zcount', 'gujiPoint', 'roleLv', 'luck',
                      'kongfu', 'exp')
            for k in fields:
                if d.get(k) is not None:
                    t[k] = _num(d.get(k), t.get(k))
            ex = d.get('extra')
            if isinstance(ex, dict):
                for k in fields:
                    if ex.get(k) is not None:
                        t[k] = _num(ex.get(k), t.get(k))
            t['task_id'] = tid or IS.TASK_ID
            p['task'] = t
            ctx.save_json(IS.STATE, st2)
            _note(ctx, 'test_update_task inherit_skin task=%s state=%s'
                  % (t['task_id'], t.get('state')))
            return ctx.ok({'task': t}, '★ GM 改地宫古迹任务 %s（state=%s）'
                          % (t['task_id'], t.get('state')))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('写地宫古迹任务失败：%s' % e,
                            '★ GM test_update_task 失败：%s' % e, errcode=1)

    if ep == 'test_reset_task':
        # GMLayer：`test_reset_task/<type>` 0..5，客户端作用的是角色档
        # `teacherTask` 的计数（TeacherTask.lua:498-545），不是师门建设日常。
        # ★ 2026-10-28：按类型清对应字段，写前备份角色档。
        t = _num(ctx.args[0] if ctx.args else ctx.param('type'), 0)
        keys = {
            0: ('isComplete', 'isAppoint'),
            1: ('count',),
            2: ('appointRefreshCount',),
            3: ('appointCount',),
            4: ('ContributionPoint',),
            5: ('dCount',),
        }.get(t, ())
        if not keys:
            return ctx.fail('未知的师门任务类型：%d' % t,
                            '★ GM test_reset_task：type=%d 无对应字段' % t,
                            errcode=1)

        def _mut(role):
            tt = role.get('teacherTask')
            if not isinstance(tt, dict):
                tt = role['teacherTask'] = {}
            for k in keys:
                tt[k] = 0
            tt['date'] = time.strftime('%Y%m%d')
            return True

        changed, err = _role_doc_write(ctx, _mut)
        if err:
            return ctx.fail('写角色档失败：%s' % err,
                            '★ GM test_reset_task 失败：%s' % err,
                            errcode=1)
        _note(ctx, 'test_reset_task type=%d keys=%s changed=%s'
              % (t, ','.join(keys), changed))
        return ctx.ok({'type': t, 'keys': list(keys)},
                      '★ GM 重置师门任务计数 type=%d（%s）'
                      % (t, '、'.join(keys)))

    if ep == 'test_get_hang_task':
        # 回调读 data.version/task_id/start_time/end_time1/end_time2/extra/reward
        # ★ 2026-10-26：改读 `fist_liangong_state.json` 的真挂机账（以前读
        #   gm_test_state.hang，那个文件没有任何游戏系统消费）。
        fl = _fl()
        if fl is not None:
            st2 = fl._load(ctx)
            start = _num(st2.get('hangupStart'), 0)
            task = _s(st2.get('hangupTaskId'))
            return ctx.ok({
                'version': _num(st2.get('hangupVersion'), 1),
                'task_id': task,
                'start_time': start,
                'end_time1': start + fl.MAX_HANGUP_SECONDS if start else 0,
                'end_time2': 0,
                'extra': '{}',
                'reward': '',
            }, '★ GM 查挂机任务（%s，真账本）' % (task or '无'))
        st = _st(ctx)
        h = st.get('hang') or {}
        return ctx.ok({
            'version': _num(h.get('version'), 1),
            'task_id': _s(h.get('task_id')),
            'start_time': _num(h.get('start_time'), 0),
            'end_time1': _num(h.get('end_time1'), 0),
            'end_time2': _num(h.get('end_time2'), 0),
            'extra': h.get('extra') or '{}',
            'reward': h.get('reward') or '',
        }, '★ GM 查挂机任务（%s，FL 不可用回影子）' % (_s(h.get('task_id')) or '无'))

    if ep in ('test_get_fist_task', 'test_update_fist_task'):
        try:
            import fz_api.fist_main as fm
            st = fm._load(ctx)
            if st.get('unlocked') is not True:
                return ctx.fail('拳脚系统还未开启', '★ GM 拳脚修行：系统未开启', errcode=1)
            g = st.get('guaji')
            if ep == 'test_get_fist_task':
                return ctx.ok({'guajiInfo': fm._guaji_dto(st)}, '★ GM 查询拳脚修行')
            d = ctx.param('data')
            if not isinstance(d, dict):
                return ctx.fail('缺少修行参数', '★ GM 拳脚修行：data 不是对象', errcode=1)
            if d.get('reset') is True or d.get('reset') == 1:
                st['guaji'] = None
            else:
                if not isinstance(g, dict):
                    return ctx.fail('当前没有拳脚修行', '★ GM 拳脚修行：无当前任务', errcode=1)
                if not any(k in d for k in ('startTime', 'speedUpTime')):
                    return ctx.fail('缺少时间参数', '★ GM 拳脚修行：无修改字段', errcode=1)
                g = dict(g)
                for key in ('startTime', 'speedUpTime'):
                    if key in d:
                        value = d[key]
                        if isinstance(value, bool) or not str(value).isdigit():
                            return ctx.fail('时间参数无效', '★ GM 拳脚修行：%s 无效' % key, errcode=1)
                        value = int(value)
                        if key == 'startTime' and (value <= 0 or value > int(time.time())):
                            return ctx.fail('开始时间无效', '★ GM 拳脚修行：开始时间无效', errcode=1)
                        g[key] = value
                st['guaji'] = g
            fm._bump(st)
            fm._mark(st, 'gmFistTask', '修改拳脚修行 %s' % st['guaji'])
            fm._save(ctx, st)
            return ctx.ok({'guajiInfo': fm._guaji_dto(st)}, '★ GM 已修改拳脚修行')
        except Exception as e:
            return ctx.fail('拳脚修行修改失败', '★ GM 拳脚修行异常：%s' % e, errcode=1)

    if ep == 'test_update_hang_task':
        # `{version, data:{task_id,start_time,end_time1}}`
        d = ctx.param('data')
        if not isinstance(d, dict):
            d = {}
        fl = _fl()
        if d.get('reset') or _num(d.get('reset'), 0) == 1:
            # 客户端「根据当前状态重置挂机系统」：真正清服务端账本，
            # 不再只改本地内存（否则重登/结算仍用旧 hangupStart）。
            if fl is not None:
                data, note = fl.gm_reset_hangup(ctx)
            else:
                data, note = {}, '★ GM 重置挂机（FL 不可用）'
            _note(ctx, note)
            return ctx.ok(data, note)
        if fl is not None:
            data, note = fl.gm_set_hangup(ctx,
                                          _s(d.get('task_id')),
                                          _num(d.get('start_time'), 0),
                                          _num(ctx.param('version'), 1))
            _note(ctx, note)
            return ctx.ok(data, note)
        st = _st(ctx)
        h = {'version': _num(ctx.param('version'), 1),
             'task_id': _s(d.get('task_id')),
             'start_time': _num(d.get('start_time'), 0),
             'end_time1': _num(d.get('end_time1'), 0)}
        st['hang'] = h
        _save(ctx, st)
        _note(ctx, 'test_update_hang_task %s（FL 不可用，写影子）' % h)
        return ctx.ok({}, '★ GM 改挂机任务 %s' % h.get('task_id'))

    # ======================================================= 门派 / 师门
    if ep == 'test_update_user_family':
        # `{familyId}` —— 改角色所属门派
        # ★ 2026-10-28：真账本是角色档 `family.name`。这里直接写角色档，
        #   不再依赖请求头 userid 命中（GM 请求命中不了会静默不写）。
        fid = _s(ctx.param('familyId') or (ctx.args[0] if ctx.args else ''))
        if not fid:
            return ctx.fail('缺少 familyId', '★ GM 更换门派：familyId 为空',
                            errcode=1)
        lv = ctx.param('level', None)

        def _mut(role):
            fam = role.get('family')
            if not isinstance(fam, dict):
                fam = role['family'] = {}
            fam['name'] = fid
            if lv is not None:
                fam['level'] = _num(lv, 0)
            return True

        changed, err = _role_doc_write(ctx, _mut)
        if err:
            return ctx.fail('写角色档失败：%s' % err,
                            '★ GM 更换门派失败：%s' % err, errcode=1)
        _note(ctx, 'test_update_user_family → %s（changed=%s）' % (fid, changed))
        return ctx.ok({'familyId': fid, 'changed': changed},
                      '★ GM 更换门派 → %s' % fid)

    if ep == 'test_remove_menpai_team':
        # ★ 2026-10-28：真账本是 `family_group_state.json`（同门名单/亲密度）。
        #   写 `optedOut`，否则下一次 get_user_group 又会自动生成 5 位默认同门。
        try:
            st2 = ctx.load_json('family_group_state.json', {})
            if not isinstance(st2, dict):
                st2 = {}
            st2['members'] = []
            st2['family'] = ''
            st2['optedOut'] = 1
            ctx.save_json('family_group_state.json', st2)
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('写同门账失败：%s' % e,
                            '★ GM 退出师门小团队失败：%s' % e, errcode=1)
        _note(ctx, 'test_remove_menpai_team → members=[] optedOut=1')
        return ctx.ok({}, '★ GM 已退出师门小团队（同门名单清空）')

    if ep == 'test_sect_build_action':
        # `{type, number}`：1 个人功绩 / 2 勤建之志 / 4 贡献昌盛度 / 5 师门昌盛度 / …
        t = _num(ctx.param('type'), 0)
        n = ctx.param('number')
        # ★★ 2026-10-24：type=17 是隐脉「养真丹」。
        #   客户端 `TestLayer` 的「修改养真丹数量(负数为减)」→
        #   `HttpManagerEx:testTeacherBuildAction(17, 数量)` → `test_sect_build_action`。
        #   以前这里**一律只写 sectBuild 计数** ⇒ GM 面板点了显示"修改成功"，
        #   但背包里一颗养真丹都没多，隐脉破境永远缺材料。
        #   养真丹 id = `ygpill`（`HiddenMeridianConstants.lua` 的 `ResItemId`）。
        if t == 17:
            delta = _num(n, 0)
            ic = _items()
            ok = None
            try:
                ok = ic.add_count(ctx, 'ygpill', delta) if ic else None
            except Exception:                      # noqa: BLE001
                ok = None
            try:
                import fz_api.identity as _ID
                _rid = _ID.active_role_id(ctx)
            except Exception:                      # noqa: BLE001
                _rid = ''
            if ok is None:
                return ctx.fail('养真丹增减失败（数量不足？）',
                                '★ GM 养真丹 %+d 失败（role=%s）' % (delta, _rid),
                                errcode=1)
            _note(ctx, 'test_sect_build_action type=17 养真丹 %+d → %s（role=%s）'
                  % (delta, ok, _rid))
            return ctx.ok({'ygpill': ok, 'roleId': _rid},
                          '★ GM 养真丹 %+d（现有 %s，role=%s）' % (delta, ok, _rid))
        # ★ 2026-10-28：按客户端 GM 面板的真实类型映射（TestLayer:teacherBuild）：
        #   1 reputation / 2 diligent / 3 刷新日常任务 / 4 sgbpoint / 5 gbpoint /
        #   6 刷新门派昌盛度 / 7-12 bmaterials1..6 / 13 renown / 14 重置每日捐献 /
        #   15 donate / 16 featscount / 17 养真丹（上面已处理）。
        #   其中 1/4/5/7-13/15 是**货币**，唯一账本 = wallet；2/16 在师门档；
        #   3/6 改师门日常任务；14 服务端没有每日捐献计数（只记日志）。
        delta = _num(n, 0)
        WALLET_TYPES = {1: 'reputation', 4: 'sgbpoint', 5: 'gbpoint',
                        7: 'bmaterials1', 8: 'bmaterials2', 9: 'bmaterials3',
                        10: 'bmaterials4', 11: 'bmaterials5', 12: 'bmaterials6',
                        13: 'renown', 15: 'donate',
                        # ★ 2026-11-16：师门贡献点 / 师门声望（面板「师门版本 → 师门日常
                        #   建设相关」）。18/19 是客户端 `TestLayer.lua` 新加的编辑框类型，
                        #   `reputation` 是「个人功绩」，不是「师门声望」。
                        18: 'gongxiandian', 19: 'prestige'}
        if t in WALLET_TYPES:
            kind = WALLET_TYPES[t]
            w = _wallet()
            r = w.add(ctx, kind, delta, ref='gm-sect') if w is not None else None
            if r is None:
                return ctx.fail('余额不足或钱包不可用',
                                '★ GM 师门建设 %s %+d 失败' % (kind, delta),
                                errcode=1)
            pv = _cv(ctx)
            _note(ctx, 'test_sect_build_action type=%d %s %+d → %d' % (t, kind, delta, r))
            return ctx.ok({'currencyVersion': pv, kind: r},
                          '★ GM 师门 %s %+d → %d' % (kind, delta, r))

        if t in (2, 16):
            key = 'diligent' if t == 2 else 'featscount'
            try:
                import fz_api.teacher_build as TB
                st2 = ctx.load_json(TB.STATE, {})
                family_id, f, _idx = TB._fam(ctx, st2, _player_family(ctx) or None)
                f[key] = max(0, _num(f.get(key), 0) + delta)
                ctx.save_json(TB.STATE, TB._strip(st2))
                _note(ctx, 'test_sect_build_action type=%d %s → %d'
                      % (t, key, f[key]))
                return ctx.ok({key: f[key]}, '★ GM 师门 %s %+d → %d'
                              % (key, delta, f[key]))
            except Exception as e:                 # noqa: BLE001
                return ctx.fail('写师门档失败：%s' % e,
                                '★ GM 师门 %s 写入失败' % key, errcode=1)

        if t in (3, 6, 14):
            action = {3: '重置师门日常任务', 6: '刷新门派昌盛度',
                      14: '重置每日捐献次数'}[t]
            if t in (3, 6):
                try:
                    import fz_api.teacher_build as TB
                    st2 = ctx.load_json(TB.STATE, {})
                    family_id, f, _idx = TB._fam(ctx, st2, _player_family(ctx) or None)
                    f['taskNumDay'] = 0
                    f['task'] = {}
                    f['day'] = TB._today()
                    ctx.save_json(TB.STATE, TB._strip(st2))
                except Exception as e:             # noqa: BLE001
                    _note(ctx, '%s 写师门档失败：%s' % (action, e))
            tip = ('本服没有每日捐献计数，已忽略'
                   if t == 14 else action)
            _note(ctx, 'test_sect_build_action type=%d %s' % (t, tip))
            return ctx.ok({}, '★ GM %s' % tip)

        _note(ctx, 'test_sect_build_action type=%s number=%s（未映射类型）'
              % (t, n))
        return ctx.fail('本服没有该师门建设类型的账：%d' % t,
                        '★ GM 师门建设：type=%d 未映射' % t, errcode=1)

    if ep == 'test_reset_sect_guidance':
        # ★ 2026-10-28：真账本是 `meridian_state.json` 的 guidanceCount/guidanceWeek
        #   （`TeacherGuidance` 面板读它），影子键没人读。
        try:
            import fz_api.meridian as M
            st2 = M._load(ctx)
            st2['guidanceCount'] = M.GUIDANCE_PER_WEEK
            st2['guidanceWeek'] = time.strftime('%Y%W')
            st2['guidance'] = {'week': st2['guidanceWeek'], 'used': 0}
            M._save(ctx, st2)
            _note(ctx, 'test_reset_sect_guidance → %d 次' % M.GUIDANCE_PER_WEEK)
            return ctx.ok({'guidanceCount': M.GUIDANCE_PER_WEEK},
                          '★ GM 刷新师门指点次数（%d 次）' % M.GUIDANCE_PER_WEEK)
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('写经脉账失败：%s' % e,
                            '★ GM 刷新师门指点失败：%s' % e, errcode=1)

    if ep == 'test_update_building_degree':
        # `{familyId, buildTypeId, number}`
        # ★ 2026-10-28：真账本是 `teacherbuild_state.json` 的 builds[bid]
        #   （建筑等级由 buildTeacherExp 落在 maxupresources 区间决定）。
        bid = _s(ctx.param('buildTypeId'))
        delta = _num(ctx.param('number'), 0)
        try:
            import fz_api.teacher_build as TB
            st2 = ctx.load_json(TB.STATE, {})
            family_id, f, idx = TB._fam(ctx, st2, _player_family(ctx) or None)
            entries = idx.get(bid) or []
            if not entries:
                return ctx.fail('建筑类型不存在：%s' % bid,
                                '★ GM 建筑建设值：未知 buildTypeId=%s' % bid,
                                errcode=1)
            b = f['builds'].setdefault(bid, TB._new_build(bid))
            exp = max(0, _num(b.get('buildTeacherExp'), 0) + delta)
            # ★ `buildLv` 是**名位等级**（升级消耗 renown），不是建筑等级；
            #   建筑等级由客户端按 buildTeacherExp 落在 maxupresources 区间算。
            #   GM 只改建设值，不能白送/打低名位。
            b['buildTeacherExp'] = exp
            ctx.save_json(TB.STATE, TB._strip(st2))
            calc_lv = TB._level_by_exp(entries, exp)
            _note(ctx, 'test_update_building_degree family=%s bid=%s exp=%d calcLv=%d'
                  % (family_id, bid, exp, calc_lv))
            return ctx.ok({'buildTypeId': bid, 'buildTeacherExp': exp,
                           'buildLv': _num(b.get('buildLv')), 'calcLv': calc_lv},
                          '★ GM 建筑 %s 建设值 → %d（建筑 %d 级；名位 %d 不变）'
                          % (bid, exp, calc_lv, _num(b.get('buildLv'))))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('写师门建设账失败：%s' % e,
                            '★ GM 建筑建设值失败：%s' % e, errcode=1)

    # ======================================================= 拳脚 / 练功
    if ep == 'test_add_fist_feel_point':
        fl = _fl()
        if fl is not None:
            data, note = fl.gm_add_feel_point(ctx, _num(ctx.param('number'), 0))
            _note(ctx, note)
            return ctx.ok(data, note)
        # 兜底：FL 不可用时才写影子（正常不会走到）
        fm = _load(ctx, 'fist_main_state.json')
        fm['feelPoint'] = _num(fm.get('feelPoint'), 0) + _num(ctx.param('number'), 0)
        _save_named(ctx, 'fist_main_state.json', fm)
        _note(ctx, 'test_add_fist_feel_point → %d（FL 不可用，写影子）' % fm['feelPoint'])
        return ctx.ok({}, '★ GM 拳脚感悟点 → %d' % fm['feelPoint'])

    if ep == 'test_set_fist_branch_level':
        fm = _load(ctx, 'fist_main_state.json')
        bid = _s(ctx.param('branchId'))
        be = fm.setdefault('branchExp', {})
        be[bid] = _num(ctx.param('branchExp'), 0)
        _save_named(ctx, 'fist_main_state.json', fm)
        _note(ctx, 'test_set_fist_branch_level %s=%d' % (bid, be[bid]))
        return ctx.ok({}, '★ GM 拳脚分支 %s 锻体经验 → %d' % (bid, be[bid]))

    if ep == 'test_set_fist_reflect_level':
        fm = _load(ctx, 'fist_main_state.json')
        fm['reflectExp'] = _num(ctx.param('exp'), 0)
        _save_named(ctx, 'fist_main_state.json', fm)
        _note(ctx, 'test_set_fist_reflect_level → %d' % fm['reflectExp'])
        return ctx.ok({}, '★ GM 潜思经验 → %d' % fm['reflectExp'])

    if ep == 'test_set_fist_technique_level':
        # ★ 2026-10-26：真实技巧等级在 `fist_liangong_state.techLv`，不再写
        #   `fist_main_state` 的影子字段（写了没有任何系统读）。
        fl = _fl()
        tid = _s(ctx.param('techniqueId'))
        lv = max(1, min(10, _num(ctx.param('level'), 1)))
        if fl is not None:
            data, note = fl.gm_set_tech_level(ctx, tid, lv)
            if data is None:
                return ctx.fail(note, note, errcode=1)
            _note(ctx, note)
            return ctx.ok(data, note)
        fm = _load(ctx, 'fist_main_state.json')
        tl = fm.setdefault('techLv', {})
        tl[tid] = lv
        _save_named(ctx, 'fist_main_state.json', fm)
        _note(ctx, 'test_set_fist_technique_level %s=%d（FL 不可用，写影子）' % (tid, lv))
        return ctx.ok({}, '★ GM 技巧 %s 等级 → %d' % (tid, lv))

    if ep == 'test_add_liangong_tili':
        fl = _fl()
        if fl is not None:
            data, note = fl.gm_add_tili(ctx, _num(ctx.param('count'), 0))
            _note(ctx, note)
            return ctx.ok(data, note)
        st = _load(ctx, 'fist_liangong_state.json')
        if _num(st.get('tiliMax'), -1) < 0:
            st['tiliMax'] = 100
            st['tili'] = 100
        st['tili'] = min(_num(st.get('tiliMax')), _num(st.get('tili'), 0) + _num(ctx.param('count'), 0))
        _save_named(ctx, 'fist_liangong_state.json', st)
        _note(ctx, 'test_add_liangong_tili → %s/%s（FL 不可用，本文件）' % (st['tili'], st['tiliMax']))
        return ctx.ok({}, '★ GM 笃志 +%d → %d/%d'
                      % (_num(ctx.param('count'), 0), st['tili'], st['tiliMax']))

    if ep == 'gm_fist_all':
        # ★ 2026-11-23：一键升满拳脚系统（分支阅历 + 全部技巧）。
        fl = _fl()
        if fl is None:
            return ctx.fail('拳脚账本不可用', '★ GM gm_fist_all：fist_liangong 未加载', errcode=1)
        fm = _fm(ctx)
        if fm is None:
            return ctx.fail('拳脚门禁不可用', '★ GM gm_fist_all：fist_main 未加载', errcode=1)
        try:
            import fz_api.fist_main as _FM
            b_data, b_note = _FM.gm_fist_all(ctx)
            t_data, t_note = fl.gm_fist_all(ctx)
            _note(ctx, b_note + '；' + t_note)
            return ctx.ok({'branches': b_data.get('branches'),
                           'reflectExp': b_data.get('reflectExp'),
                           'accpoint': b_data.get('accpoint'),
                           'techniques': t_data.get('techniques'),
                           'feelPoint': t_data.get('feelPoint'),
                           'characterPoint': t_data.get('characterPoint'),
                           'talentPage': t_data.get('talentPage')},
                          '★ GM 拳脚一键全满')
        except Exception as _e:                      # noqa: BLE001
            return ctx.fail('一键升满拳脚失败：%s' % _e,
                            '★ GM gm_fist_all：%s' % _e, errcode=1)

    if ep == 'test_update_technique_feature':
        # ★ 2026-10-26：真实特性账本在 `fist_liangong_state.charUnused`；
        #   先校验该特性在技巧当前等级真有记录，避免客户端 assert。
        fl = _fl()
        tid = _s(ctx.param('techniqueId'))
        cid = _s(ctx.param('characterId'))
        if fl is not None:
            data, note = fl.gm_add_unused_feature(ctx, tid, cid)
            if data is None:
                return ctx.fail(note, note, errcode=1)
            _note(ctx, note)
            return ctx.ok(data, note)
        fm = _load(ctx, 'fist_main_state.json')
        cu = fm.setdefault('charUnused', {})
        cu.setdefault(tid, [])
        if cid and cid not in cu[tid]:
            cu[tid].append(cid)
        _save_named(ctx, 'fist_main_state.json', fm)
        _note(ctx, 'test_update_technique_feature %s ← %s（FL 不可用，写影子）' % (tid, cid))
        return ctx.ok({}, '★ GM 技巧 %s 解锁特性 %s' % (tid, cid))

    # ======================================================= 雅士 / 轶闻
    if ep == 'test_update_yashi':
        # `{data:{create_time, expired_time}}`
        d = ctx.param('data')
        if not isinstance(d, dict):
            d = {}
        exp = _num(d.get('expired_time'), 0)
        try:
            import fz_api.store as ST
            u = ST.load_user(ctx, 'privilege', {})
            slot = u.setdefault('yashi', {})
            slot['expire_at'] = exp
            slot['source'] = 'gm'
            ST.save_user(ctx, 'privilege', u, note='gm test_update_yashi')
            _note(ctx, 'test_update_yashi → %s' % exp)
            return ctx.ok({}, '★ GM 设雅士到期 %s'
                          % (time.strftime('%Y-%m-%d', time.localtime(exp)) if exp else '0'))
        except Exception as e:                     # noqa: BLE001
            return ctx.fail('写特权账本失败：%s' % e, '★ GM.test_update_yashi', errcode=1)

    if ep == 'test_revert_anecdote':
        # ★ 2026-11-23：权威账本迁到 `challengemap_state.json`，上限 90。
        #   继续只写旧 `gm_test_state.anecdoteFull` 已无人读（boot 内联分支已删）。
        try:
            import fz_api.challenge_map as _CM
            _cst = _CM._state(ctx)
            _cst['anecdote'] = _CM.ANECDOTES_MAX
            _CM._save(ctx, _cst)
            _note(ctx, 'test_revert_anecdote：轶闻值恢复满 %d' % _CM.ANECDOTES_MAX)
            return ctx.ok({'number': _CM.ANECDOTES_MAX,
                           'max_number': _CM.ANECDOTES_MAX},
                          '★ GM 轶闻值恢复满（%d）' % _CM.ANECDOTES_MAX)
        except Exception as _e:                      # noqa: BLE001
            return ctx.fail('恢复轶闻值失败：%s' % _e,
                            '★ GM test_revert_anecdote：%s' % _e, errcode=1)

    # ======================================================= 书页 / 道具
    if ep == 'test_clear_book':
        # 客户端「清除已学书籍的学习状态」：skillId 是自创武学数据 id。
        # ★ 2026-10-28：真效果在**角色档 `selfCreatedSkillData`**
        #   （客户端 Skill 实例表），selfskill_state.learned 只是镜像。
        sid = _s(ctx.param('skill_id') or (ctx.args[0] if ctx.args else ''))
        if not sid:
            return ctx.fail('缺少 skill_id', '★ GM test_clear_book：skill_id 为空',
                            errcode=1)
        sid_key = sid
        # 客户端可能传数据 id（"3"），也可能传控制台打印的全串
        # （"783783_selfCreatedSkill_3"）—— 两种都要能命中数据 id 与 full id。
        tail = sid_key.split('_')[-1] if '_selfCreatedSkill_' in sid_key else sid_key

        def _match(rid):
            rs = str(rid)
            return (rs in (sid_key, tail)
                    or rs.endswith('_selfCreatedSkill_' + tail))

        def _clear_one(role):
            changed = False
            data = role.get('selfCreatedSkillData')
            if isinstance(data, dict):
                for k in list(data.keys()):
                    if _match(k):
                        data.pop(k, None)
                        changed = True
            elif isinstance(data, list):
                kept = []
                for row in data:
                    rid = row.get('id') if isinstance(row, dict) else row
                    if _match(rid):
                        changed = True
                    else:
                        kept.append(row)
                if changed:
                    role['selfCreatedSkillData'] = kept
            skills = role.get('skills')
            if isinstance(skills, dict):
                for k in list(skills.keys()):
                    if _match(k):
                        skills.pop(k, None)
                        changed = True
            elif isinstance(skills, list):
                kept = []
                for row in skills:
                    rid = row.get('id') if isinstance(row, dict) else row
                    if rid is not None and _match(rid):
                        changed = True
                    else:
                        kept.append(row)
                if changed:
                    role['skills'] = kept
            return changed

        changed, err = _role_doc_write(ctx, _clear_one)
        if err:
            return ctx.fail('写角色档失败：%s' % err,
                            '★ GM test_clear_book 失败：%s' % err, errcode=1)
        try:
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            p['learned'] = [x for x in (p.get('learned') or [])
                            if SS._key(x) not in (SS._key(sid), SS._key(tail))]
            SS._save(ctx, st2)
        except Exception as e:                     # noqa: BLE001
            _note(ctx, 'test_clear_book 镜像清理失败：%s' % e)
        _note(ctx, 'test_clear_book skill_id=%s changed=%s' % (sid, changed))
        return ctx.ok({'skillId': sid, 'changed': changed},
                      '★ GM 清除自创书籍学习记录 %s' % sid)

    if ep == 'test_delete_book':
        # 客户端唯一实参是 action=3「清除所有自创武学书籍」。
        a = _num(ctx.param('action'), 3)

        def _clear_books(role):
            changed = False
            data = role.get('selfCreatedSkillData')
            if isinstance(data, dict) and data:
                role['selfCreatedSkillData'] = {}
                changed = True
            elif isinstance(data, list) and data:
                role['selfCreatedSkillData'] = []
                changed = True
            skills = role.get('skills')
            if isinstance(skills, dict):
                for k in list(skills.keys()):
                    if '_selfCreatedSkill_' in str(k):
                        skills.pop(k, None)
                        changed = True
            elif isinstance(skills, list):
                kept = [row for row in skills
                        if '_selfCreatedSkill_' not in str(
                            row.get('id') if isinstance(row, dict) else row)]
                if len(kept) != len(skills):
                    role['skills'] = kept
                    changed = True
            return changed

        changed, err = _role_doc_write(ctx, _clear_books)
        if err:
            return ctx.fail('写角色档失败：%s' % err,
                            '★ GM test_delete_book 失败：%s' % err, errcode=1)
        try:
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            if a == 3:
                p['books'] = []
                p['learned'] = []
                p['creating'] = None
            else:
                # 其它 action 没有客户端调用点，保守清空书籍列表。
                p['books'] = []
            SS._save(ctx, st2)
            left = len(p['books'])
        except Exception as e:                     # noqa: BLE001
            left = 0
            _note(ctx, 'test_delete_book 镜像清理失败：%s' % e)
        _note(ctx, 'test_delete_book action=%d roleChanged=%s' % (a, changed))
        return ctx.ok({'action': a, 'changed': changed},
                      '★ GM 删除自创书籍 action=%d（剩 %d 本）' % (a, left))

    if ep == 'delete_book_dayLimit':
        # 服务端 selfskill_state 没有每日创作计数；清一次 nextId 之外的日键即可。
        try:
            import fz_api.self_created_skill as SS
            st2 = SS._load(ctx)
            p = SS._me(ctx, st2)
            for k in ('day', 'createDay', 'bookDayLimit', 'dailyCreate',
                      'dayCount', 'createCountDay'):
                p.pop(k, None)
            SS._save(ctx, st2)
        except Exception:                          # noqa: BLE001
            pass
        _note(ctx, 'delete_book_dayLimit（本服未实现每日创作上限，无账可清）')
        return ctx.ok({}, '★ 本服未实现每日书籍创作上限，无需清除')

    if ep == 'test_exchange_goods':
        iid = _s(ctx.param('itemId'))
        n = max(1, _num(ctx.param('num'), 1))
        # ★★ 2026-10-25（老板要求「一键添加满淬炼材料和锻造材料」）：
        #   特殊 id 一次发一整套 ×99（堆叠上限）——
        #     forge_all  = duanzaocailiao1..22（含官方货架跳过的 6 号百炼寒髓）
        #     refine_all = cuiliancailiao1..22
        # ★★ 2026-10-25（老板）：一键满材料 / 一键师门建设满级 —— 特殊 id 一次办整套。
        if iid in ('forge_all', 'refine_all', 'sectbuild_max'):
            if iid == 'sectbuild_max':
                try:
                    import fz_api.teacher_build as _tb
                    r = _tb.gm_max(ctx)
                    _note(ctx, 'sectbuild_max → %r' % r)
                    return ctx.ok(r, '★ GM 师门建设一键满级（%d 建筑，名位全满）'
                                  % r.get('buildings', 0))
                except Exception as _e:             # noqa: BLE001
                    return ctx.fail('师门建设满级失败：%s' % _e,
                                    '★ GM sectbuild_max 失败', errcode=1)
            import fz_api.items_currency as _icx
            import fz_luatable as _lt2
            import os as _os2
            _here2 = _os2.path.dirname(_os2.path.dirname(_os2.path.abspath(__file__)))
            _items_tbl = _lt2.load_lua_table(_os2.path.join(
                _here2, 'client_fz', 'res', 'script', 'map', 'mapItemAttr', 'Items.lua')) or {}
            _prefix = 'duanzaocailiao' if iid == 'forge_all' else 'cuiliancailiao'
            _ids = sorted(k for k in _items_tbl if str(k).startswith(_prefix))
            got, miss = 0, []
            for k in _ids:
                try:
                    if _icx.add_count(ctx, k, 99):
                        got += 1
                    else:
                        miss.append(k)
                except Exception:                  # noqa: BLE001
                    miss.append(k)
            _note(ctx, 'test_exchange_goods %s：%d 种 ×99（缺 %d）' % (iid, got, len(miss)))
            return ctx.ok({'granted': got, 'missing': miss},
                          '★ GM 一键满%s材料：%d 种 ×99%s'
                          % ('锻造' if iid == 'forge_all' else '淬炼', got,
                             ('（缺：%s）' % ','.join(miss)) if miss else ''))
        # ★ 2026-10-28：自创武学道具（propMap）不在客户端 10 张物品表里，
        #   `items_currency.add_count` 只会写一条客户端永远读不到的服务端记录。
        #   GM「发道具」输入这些 id 时改记进唯一道具池账本。
        try:
            import fz_api.inherit_skin as _isp
            if _isp.is_creation_prop(iid):
                got = _isp.add_props(ctx, {iid: n})
                left = got.get(_isp._key(iid), 0)
                _note(ctx, 'test_exchange_goods 自创道具 %s×%d ⇒ %d' % (iid, n, left))
                return ctx.ok({'propId': iid, 'count': left},
                              '★ GM 发放自创武学道具 %s×%d（道具池共 %d）'
                              % (iid, n, left))
        except Exception as _pe:                   # noqa: BLE001
            _note(ctx, 'test_exchange_goods 自创道具路由失败：%s' % _pe)
        ic = _items()
        ok = None
        try:
            ok = ic.add_count(ctx, iid, n) if ic else None
        except Exception:                          # noqa: BLE001
            ok = None
        if ok is None:
            return ctx.fail('发货失败', '★ GM.test_exchange_goods %s×%d 失败' % (iid, n), errcode=1)
        _note(ctx, 'test_exchange_goods %s×%d' % (iid, n))
        return ctx.ok({}, '★ GM 发放 %s×%d' % (iid, n))

    # ======================================================= 清理
    if ep == 'test_delete_initial_meirongwan':
        # 真正限制美容丸/消耗品的是角色档 `_flags`/`_dayFlags` 的计数字段。
        def _clear_meirong(role):
            changed = False
            for box in ('_flags', '_dayFlags'):
                d = role.get(box)
                if not isinstance(d, dict):
                    continue
                for k in list(d.keys()):
                    ks = str(k)
                    if any(x in ks for x in ('商城物品使用限制', '经验潜能次数',
                                             '药品使用时间', '限制消耗品服用时间')):
                        d.pop(k, None)
                        changed = True
            return changed

        changed, err = _role_doc_write(ctx, _clear_meirong)
        _note(ctx, 'test_delete_initial_meirongwan changed=%s err=%s'
              % (changed, err or '-'))
        return ctx.ok({'changed': changed},
                      '★ GM 清除美容丸/消耗品使用记录%s'
                      % ('（角色档已更新）' if changed else ''))

    if ep == 'test_delete_all_ui_themes':
        try:
            p = _load(ctx, 'inherit_skin_state.json')
            pl = p.get('players')
            if isinstance(pl, dict):
                for rec in pl.values():
                    if isinstance(rec, dict):
                        # 客户端 `_owned = [str(x) for x in uiThemes]`，必须是数组。
                        rec['uiThemes'] = []
                        rec['usedUiId'] = 'default'
            _save_named(ctx, 'inherit_skin_state.json', p)
        except Exception as e:                     # noqa: BLE001
            _note(ctx, 'test_delete_all_ui_themes 失败：%s' % e)
        return ctx.ok({}, '★ GM 清空 UI 皮肤账本')

    if ep in ('delete_all_data', 'delete_user_point', 'delete_user_point_rank',
              'delete_ciguan_redis'):
        # ★ 2026-10-28（数据账审查）：科举/官职不是一本账：
        #   `map_shop_state.exam` = 分数/flag；
        #   `misc_daily_state.exam` = 领奖 claimed/sig；
        #   `misc_state.official` = 官职/政绩；角色档 officialType/officialAchievement。
        try:
            if ep in ('delete_user_point', 'delete_all_data'):
                ms = _load(ctx, 'map_shop_state.json')
                ms['exam'] = {}
                _save_named(ctx, 'map_shop_state.json', ms)
            if ep in ('delete_user_point_rank', 'delete_all_data'):
                md = _load(ctx, 'misc_daily_state.json')
                md.pop('exam', None)
                _save_named(ctx, 'misc_daily_state.json', md)
            if ep in ('delete_ciguan_redis', 'delete_all_data'):
                mi = _load(ctx, 'misc_state.json')
                off = mi.get('official') if isinstance(mi.get('official'), dict) else {}
                if ep == 'delete_all_data':
                    off = {'guanzhi': 0, 'zhengji': 0, 'fenlu_day': ''}
                else:
                    off.pop('ciguanUntil', None)
                mi['official'] = off
                _save_named(ctx, 'misc_state.json', mi)
            if ep in ('delete_user_point', 'delete_all_data'):
                def _clear_official(role):
                    changed = False
                    for k in ('officialType', 'officialAchievement'):
                        if role.get(k):
                            role[k] = 0 if k == 'officialType' else {}
                            changed = True
                    tl = role.get('_timeLimitFlags')
                    if isinstance(tl, dict):
                        for k in list(tl.keys()):
                            if any(x in str(k) for x in ('乡试', '省试', '殿试', '科举')):
                                tl.pop(k, None)
                                changed = True
                    return changed
                _ch, _err = _role_doc_write(ctx, _clear_official)
                if _err:
                    _note(ctx, '%s 写角色档失败：%s' % (ep, _err))
        except Exception as e:                     # noqa: BLE001
            _note(ctx, '%s 失败：%s' % (ep, e))
        _note(ctx, ep)
        return ctx.ok({}, '★ GM %s' % ep)

    if ep == 'delete_fond_dream_role':
        # 南柯梦境的真字段：fondRoleAttr / floor / pijuan（dream_world._blank）。
        try:
            dw = _load(ctx, 'dream_world_state.json')
            dw['fondRoleAttr'] = {}
            dw['floor'] = 0
            dw['pijuan'] = 0
            dw.pop('fondRunning', None)
            _save_named(ctx, 'dream_world_state.json', dw)
        except Exception as e:                     # noqa: BLE001
            _note(ctx, 'delete_fond_dream_role 失败：%s' % e)
        _note(ctx, 'delete_fond_dream_role')
        return ctx.ok({}, '★ GM 清除南柯梦境进度')

    if ep == 'resetDailyRecord':
        # 师门请安的真是 `respect={times,point}`，不是 respect_teacher。
        try:
            md = _load(ctx, 'misc_daily_state.json')
            md['respect'] = {'times': 0, 'point': 0}
            _save_named(ctx, 'misc_daily_state.json', md)
        except Exception as e:                     # noqa: BLE001
            _note(ctx, 'resetDailyRecord 失败：%s' % e)
        _note(ctx, 'resetDailyRecord')
        return ctx.ok({}, '★ GM 清除每日师门孝敬次数')

    if ep == 'crontab_count_zhengji':
        # 本服没有“每周政绩结算/待结队列”：政绩在 upload_zhengji 里即时累计。
        zj = 0
        try:
            mi = _load(ctx, 'misc_state.json')
            off = mi.get('official') if isinstance(mi.get('official'), dict) else {}
            zj = _num(off.get('zhengji'), 0)
        except Exception:                          # noqa: BLE001
            zj = 0
        _note(ctx, 'crontab_count_zhengji：本服无周结算队列，当前政绩 %d' % zj)
        return ctx.ok({'zhengji': zj},
                      '★ 本服政绩即时累计，无周结算队列（当前 %d）' % zj)

    if ep == 'crontab_gen_exam_reward':
        # 本服科举奖励是即时领取（get_exam_reward 用 scheme+right 的 sig 判重），
        # 没有“先生成奖励单再领取”的账本。
        rid = ctx.args[0] if ctx.args else '?'
        _note(ctx, 'crontab_gen_exam_reward %s（本服即时领奖，无奖励单）' % rid)
        return ctx.ok({'id': _s(rid)},
                      '★ 本服科举奖励即时领取，无奖励单（id=%s）' % rid)

    return None
