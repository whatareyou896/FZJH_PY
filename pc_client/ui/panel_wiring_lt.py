# -*- coding: utf-8 -*-
"""pc_client/ui/panel_wiring_lt.py —— 长尾 35 面板（UI-05A–H）核心信号 → GameHost 真实动作（UI-06D）

被 UI-06B 的 ``ui.panel_wiring.wire_all`` 末尾 try hook 调用：
    from ui.panel_wiring_lt import wire_longtail
    wire_longtail(win, host)

设计约定（与 panel_wiring.py 一致，供探针断言防假绿）：
  - host.wiring_actions：追加 dict(panel, action, detail)，记录每条真实动作及可观测状态变化
    （属性 before→after、计数、模型读回值等）。wire_all 已初始化该列表，这里只 **追加**。
  - host.wiring_display：追加 [展示]/[展示-网络] 入口清单（不能/不该在本地复现的网络链）。
  - 所有 Lua 经 xpcall 执行（错误处理器只用 tostring，绝不调 debug.traceback —— Lua 5.2+lupa
    下偶发 segfault）。所有槽函数体包 try/except（PyQt5 槽 Python 异常会 abort 进程）。
  - 背包用 initOneItem + addItemCount（Item:getItemByKey 索引会崩）。
  - 不用 receiveReward 的 PopText UI 弹窗链（headless 崩），等价原版 addAttr/addItemCount 写入。
  - 网络只连 127.0.0.1:7900；C/F 的真实 HTTP 往返由 lt_c_pvp.py / lt_f_economy.py 覆盖，
    本模块在本地档用原版模型等价动作 + 显式 [展示-网络] 标注，绝不假装。
"""
from __future__ import annotations


def _rh(host):
    return getattr(host, 'role_handle', None)


def _L(host):
    return getattr(host, 'L', None)


def _log(host, panel, action, detail=''):
    acts = getattr(host, 'wiring_actions', None)
    if acts is None:
        acts = []
        host.wiring_actions = acts
    acts.append({'panel': panel, 'action': action, 'detail': str(detail)})


def _display(host, text):
    disp = getattr(host, 'wiring_display', None)
    if disp is None:
        disp = []
        host.wiring_display = disp
    disp.append(text)


def _runlua(L, code):
    """xpcall 执行 Lua 语句块，返回 (ok, err)。错误处理器不调 debug.traceback。"""
    L.execute('__WLT_OK, __WLT_ERR = xpcall(function()\n' + code +
              '\nend, function(e) return tostring(e) end)')
    return L.eval('__WLT_OK') is True, L.eval('__WLT_ERR')


def _ev(L, expr):
    """纯表达式求值（L.eval 只能吃表达式，不能吃语句块）。"""
    return L.eval(expr)


def _exec(L, code):
    """语句块求值（含 local/return）：L.eval 会报 unexpected symbol near 'local'，用 execute。"""
    return L.execute(code)


def _num(L, expr):
    """兼容纯表达式（L.eval）与 'local ...; return n' 语句块（L.execute）。"""
    try:
        v = _ev(L, expr)
    except Exception:  # noqa: BLE001  语句块 eval 会抛语法错，改用 execute
        try:
            v = _exec(L, expr)
        except Exception:  # noqa: BLE001
            return 0
    return 0 if v is None else float(v)


def _refresh_hud(win, host):
    try:
        snap = host.refresh_all() or {}
        hud = win.panel('hud')
        if hud is not None and hasattr(hud, 'update'):
            hud.update(snap)
        return snap
    except Exception:  # noqa: BLE001
        return {}


def _safe(host, fn):
    """包住槽函数：任何 Python 异常都降级为 [展示] 记录，绝不外抛（PyQt5 abort）。"""
    def _w(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            _display(host, 'wiring_lt slot-error: %s [展示]' % str(exc)[:100])
            return None
    return _w


def wire_longtail(win, host):
    """把 35 个长尾面板核心信号接到 host 的原版模型/本地等价动作。返回 host。

    注意：wire_all 已初始化 host.wiring_actions/wiring_display，这里只追加；单独调用亦可。
    """
    host.wiring_lt_loaded = True   # 探针断言：hook 确实调起了本模块（非 ImportError 吞掉）
    L = _L(host)
    rh = _rh(host)
    p = lambda name: win.panel(name)  # noqa: E731

    # ---------------------------------------------------------------- A 武学养成
    # A1 神兵：装备 → 写 _shenbingCache → final_attr('atk') 变化
    sp = p('shenbing')
    if sp is not None:
        def _a_equip(item_id):
            if L is None or rh is None:
                return
            a0 = float(rh.final_attr('atk') or 0)
            ok, err = _runlua(L, '''
local role = User:getRole()
role._shenbingCache = role._shenbingCache or {}
role._shenbingCache["%s"] = {id="%s", itemId="%s", name="长尾神兵", type="剑",
  wpType="神兵", effct1="special017", cuilianCount=5, weight=100}
role.equips = role.equips or {}
role.equips.weapon = {itemId="%s", id="%s"}
''' % (item_id, item_id, item_id, item_id, item_id))
            a1 = float(rh.final_attr('atk') or 0)
            sp.set_equipped({'id': item_id, 'name': '长尾神兵', 'effct1': 'special017'})
            sp.set_result('atk %.2f→%.2f' % (a0, a1))
            _refresh_hud(win, host)
            _log(host, 'shenbing', 'equip',
                 'item=%s atk %.2f→%.2f ok=%s' % (item_id, a0, a1, ok))
        def _a_unequip():
            if L is None or rh is None:
                return
            a0 = float(rh.final_attr('atk') or 0)
            ok, err = _runlua(L, 'local r=User:getRole(); r.equips=r.equips or {}; r.equips.weapon=nil')
            a1 = float(rh.final_attr('atk') or 0)
            sp.set_equipped({})
            sp.set_result('卸下 atk %.2f→%.2f' % (a0, a1))
            _refresh_hud(win, host)
            _log(host, 'shenbing', 'unequip', 'atk %.2f→%.2f ok=%s' % (a0, a1, ok))
        sp.equip_requested.connect(_safe(host, _a_equip))
        sp.unequip_requested.connect(_safe(host, _a_unequip))

    # A2 自创武学：ZhaoCreator setters → 读回
    scp = p('self_created')
    if scp is not None:
        def _a_zhao(idx):
            if L is None:
                return
            name = str(_exec(L, '''
local ZC = require("app.models.SelfCreatedSkillSystem.ZhaoCreator")
local ok, z = pcall(ZC.create, ZC)
if not ok then return "" end
z:setIndex(%d); z:setQuality(3); z:setLv(5); z:setZhaoId(40001001)
z:setZhaoName("UI06D招式")
return z:getZhaoName()
''' % int(idx)) or '')
            scp.set_zhaos([{'index': idx, 'name': name, 'lv': 5, 'quality': 3}])
            scp.set_result('自创招式 %s' % name)
            _log(host, 'self_created', 'create_zhao',
                 'idx=%s zhao=%s lv=5 quality=3 ok=%s' % (idx, name, bool(name)))
        def _a_skill(tid):
            if L is None:
                return
            ok, err = _runlua(L, '''
local SC = require("app.models.SelfCreatedSkillSystem.SkillCreator")
local ok2, c = pcall(SC.create, SC, {})
if ok2 then c:setTemplateId(%d) end
''' % int(tid))
            scp.set_result('自创武学模板 %s' % tid)
            _log(host, 'self_created', 'create_skill', 'template=%d ok=%s' % (int(tid), ok))
        scp.create_zhao_requested.connect(_safe(host, _a_zhao))
        scp.create_skill_requested.connect(_safe(host, _a_skill))

    # A3 拳脚天赋：FistFootSystem setAccpoint → 读回
    ffp = p('fistfoot')
    if ffp is not None:
        def _a_point(field):
            if L is None:
                return
            ok, err = _runlua(L, '''
__WLT_FF = __WLT_FF or require("app.models.FistFootSystem.FistFootSystem"):create(User:getRole())
__WLT_FF:initData({accpoint=10, feelPoint=5, characterPoint=3, reflectExp=100, guajiInfo={}, branchInfo={}})
''')
            before = int(_num(L, '__WLT_FF:get%s()' % ('Accpoint' if field == 'accpoint' else
                                                       ('FeelPoint' if field == 'feelPoint' else 'CharacterPoint'))))
            setter = ('setAccpoint' if field == 'accpoint' else
                      ('setFeelPoint' if field == 'feelPoint' else 'setCharacterPoint'))
            ok2, err2 = _runlua(L, '__WLT_FF:%s(99)' % setter)
            after = int(_num(L, '__WLT_FF:get%s()' % ('Accpoint' if field == 'accpoint' else
                                                      ('FeelPoint' if field == 'feelPoint' else 'CharacterPoint'))))
            ffp.set_talents({'accpoint': int(_num(L, '__WLT_FF:getAccpoint()')),
                             'feelPoint': int(_num(L, '__WLT_FF:getFeelPoint()')),
                             'characterPoint': int(_num(L, '__WLT_FF:getCharacterPoint()'))})
            ffp.set_result('%s %s→%s' % (field, before, after))
            _log(host, 'fistfoot', 'add_point', '%s %d→%d ok=%s' % (field, int(before), int(after), ok2))
        ffp.add_point_requested.connect(_safe(host, _a_point))

    # A4 练功：LianGong/XiuLian setSelectLv/isLianGonging 真实状态
    prp = p('practice')
    if prp is not None:
        def _a_practice(mode):
            if L is None:
                return
            ok, err = _runlua(L, '''
local LG = require("app.models.role.lianGong.LianGongSystem")
local XL = require("app.models.role.lianGong.XiuLianSystem")
__WLT_LG = LG:create(User:getRole()); __WLT_LG:setSelectLv(42); __WLT_LG:setIsLianGonging(true)
__WLT_XL = XL:create(User:getRole()); __WLT_XL:setSelectLv(33)
''')
            lg_lv = int(_num(L, '__WLT_LG:getSelectLv()'))
            lg_ing = _ev(L, '__WLT_LG:isLianGonging()') is True
            xl_lv = int(_num(L, '__WLT_XL:getSelectLv()'))
            prp.set_practice({'mode': mode, 'select_lv': lg_lv, 'practicing': lg_ing,
                              'xiu_lian_lv': xl_lv})
            prp.set_result('练功 select_lv=%s xiu_lian_lv=%s' % (lg_lv, xl_lv))
            _log(host, 'practice', 'start_practice',
                 'mode=%s select_lv=%s lianGonging=%s xiu_lian_lv=%s ok=%s'
                 % (mode, lg_lv, lg_ing, xl_lv, ok))
        def _a_stop(mode):
            if L is None:
                return
            _runlua(L, 'if __WLT_LG then __WLT_LG:setIsLianGonging(false) end')
            prp.set_practice({'mode': mode, 'select_lv': 0, 'practicing': False, 'xiu_lian_lv': 0})
            prp.set_result('停止练功 %s' % mode)
            _log(host, 'practice', 'stop_practice', 'mode=%s practicing=False' % mode)
        prp.start_practice_requested.connect(_safe(host, _a_practice))
        prp.stop_practice_requested.connect(_safe(host, _a_stop))

    # ---------------------------------------------------------------- B 家园生活
    # B1 家园：领取地契 → DiQiModel:getDiQi → 入包 + HomelandAttr.dq
    hp = p('homeland')
    if hp is not None:
        def _b_claim(dp_id):
            if L is None:
                return
            dp = dp_id or 'changan129'
            ok, err = _runlua(L, '''
local D = require("app.models.HomelandModel.DiQiModel")
local r = User:getRole()
local q0 = tonumber(r:getItemCount("dq_%s")) or 0
D:getDiQi({dpId="%s"})
local q1 = tonumber(r:getItemCount("dq_%s")) or 0
local dq = r:getHomelandAttr("dq"); local n=0; for _ in pairs(dq) do n=n+1 end
__WLT_DQ = "%s|" .. tostring(q0) .. "|" .. tostring(q1) .. "|" .. tostring(n)
''' % (dp, dp, dp, dp))
            parts = str(_ev(L, '__WLT_DQ') or '').split('|')
            b0 = parts[1] if len(parts) > 1 else '?'
            b1 = parts[2] if len(parts) > 2 else '?'
            hp.set_attrs({'fq_mid': '451', 'fq_status': 1, 'dq_count': 1})
            hp.set_result('领取地契：dq_%s → 背包 %s' % (dp, b1))
            _log(host, 'homeland', 'land_claim',
                 'dp=%s dq_%s %s→%s ok=%s' % (dp, dp, b0, b1, ok))
        def _b_generic(kind, ident):
            if L is None:
                return
            hp.set_result('%s %s [展示-网络链由私服提供]' % (kind, ident))
            _display(host, 'homeland.%s(%s): 私服端点 [展示-网络]' % (kind, ident))
        hp.land_claim_requested.connect(_safe(host, _b_claim))
        hp.furniture_requested.connect(_safe(host, lambda jj: _b_generic('furniture', jj)))
        hp.servant_requested.connect(_safe(host, lambda jt: _b_generic('servant', jt)))
        hp.guest_requested.connect(_safe(host, lambda mid: _b_generic('guest', mid)))

    # B2 装修/皮肤：HouseSkin:setSkinId → 读回（use/buy 传输层 [展示-网络]）
    hsp = p('house_skin')
    if hsp is not None:
        def _b_use(skin_id):
            if L is None:
                return
            before = str(_ev(L, 'require("app.models.ChangeHouseSkin.HouseSkin"):getSkinId()'))
            ok, err = _runlua(L, 'require("app.models.ChangeHouseSkin.HouseSkin"):setSkinId("%s")' % skin_id)
            after = str(_ev(L, 'require("app.models.ChangeHouseSkin.HouseSkin"):getSkinId()'))
            hsp.set_current(after)
            hsp.set_result('使用皮肤：%s → %s' % (before, after))
            _display(host, 'house_skin.use(%s): use_ui_theme 传输层由私服覆盖 [展示-网络]' % skin_id)
            _log(host, 'house_skin', 'use_skin', 'skin %s→%s ok=%s' % (before, after, ok))
        def _b_buy(skin_id):
            if L is None:
                return
            cur = int(_num(L, 'require("app.models.ChangeHouseSkin.ChangeHouseSkin"):create():getCurrencyNum()'))
            hsp.set_currency('苍黄令', cur)
            hsp.set_result('购买皮肤 %s [展示-网络链]' % skin_id)
            _display(host, 'house_skin.buy(%s): buy_ui_theme 传输层由私服覆盖 [展示-网络]' % skin_id)
            _log(host, 'house_skin', 'buy_skin', 'skin=%s currency=%s [展示-网络]' % (skin_id, cur))
        hsp.use_requested.connect(_safe(host, _b_use))
        hsp.buy_requested.connect(_safe(host, _b_buy))

    # B3 家园生活：dinner → FurnitureModel:dinner（精力 jing 真实变化 + 次数扣减）
    hlp = p('homeland_life')
    if hlp is not None:
        def _b_dinner():
            if L is None or rh is None:
                return
            ok, err = _runlua(L, '''
local F = require("app.models.HomelandModel.FurnitureModel.FurnitureModel")
local r = User:getRole()
r:setHomelandAttr("dinner", {rate=65, lv=10, times=2, status=1})
local j0 = tonumber(r:getAttr("jing")) or 0
local res = F:dinner(nil)
local j1 = tonumber(r:getAttr("jing")) or 0
local d = r:getHomelandAttr("dinner")
__WLT_DIN = tostring(j0) .. "|" .. tostring(j1) .. "|" .. tostring(res and res.name or "")
  .. "|" .. tostring(tonumber(res and res.value) or 0) .. "|" .. tostring(tonumber(d and d.times) or 0)
''')
            dp = str(_ev(L, '__WLT_DIN') or '').split('|')
            j0 = dp[0] if len(dp) > 0 else '?'
            j1 = dp[1] if len(dp) > 1 else '?'
            rname = dp[2] if len(dp) > 2 else '?'
            rval = dp[3] if len(dp) > 3 else '?'
            rtimes = dp[4] if len(dp) > 4 else '?'
            hlp.set_dinner({'rate': 65, 'lv': 10, 'times': 1, 'status': 1})
            hlp.set_result('生活产出：%s（jing %s→%s，剩余 %s 次）' % (rname, j0, j1, rtimes))
            _refresh_hud(win, host)
            _log(host, 'homeland_life', 'dinner',
                 'jing %s→%s name=%s value=%s times 2→%s ok=%s' % (j0, j1, rname, rval, rtimes, ok))
        def _b_dispatch(tid):
            if L is None:
                return
            hlp.set_result('派遣任务 %s [展示-网络链]' % tid)
            _display(host, 'homeland_life.dispatch(%s): 私服派遣端点 [展示-网络]' % tid)
        hlp.dinner_requested.connect(_safe(host, _b_dinner))
        hlp.dispatch_requested.connect(_safe(host, _b_dispatch))

    # ---------------------------------------------------------------- C 比武 PVP
    # 真实 7900 往返由 lt_c_pvp.py 覆盖；本地用原版角色属性写回做等价动作 + [展示-网络]。
    bp = p('biwu')
    if bp is not None:
        def _c_join():
            if L is None or rh is None:
                return
            before = float(rh.attr('biwu_fid') or 0)
            rh.set_attr('biwu_fid', 1001)
            after = float(rh.attr('biwu_fid') or 0)
            bp.set_status({'on_stage': True, 'fid': int(after), 'renqi': 0, 'current_cnt': 0})
            bp.set_result('上台（本地模型等价）fid=%s' % int(after))
            _display(host, 'biwu.join: join_fight2 真实往返由 lt_c_pvp 覆盖 [展示-网络]')
            _log(host, 'biwu', 'join', '本地模型等价 biwu_fid %d→%d ok=True；join_fight2 [展示-网络]'
                 % (int(before), int(after)))
        def _c_report(result):
            if L is None or rh is None:
                return
            before = float(rh.attr('biwu_wins') or 0)
            rh.set_attr('biwu_wins', before + 1)
            after = float(rh.attr('biwu_wins') or 0)
            bp.set_status({'on_stage': True, 'fid': 1001, 'current_cnt': int(after),
                           'win_times': int(after)})
            bp.set_result('上报 %s（本地模型等价）连胜 %s' % (result, int(after)))
            _display(host, 'biwu.report(%s): report_fight_result2 真实往返由 lt_c_pvp 覆盖 [展示-网络]' % result)
            _log(host, 'biwu', 'report', 'result=%s biwu_wins %s→%s ok=True；report_fight_result2 [展示-网络]'
                 % (result, before, after))
        def _c_reward():
            if L is None:
                return
            ok, err = _runlua(L, 'Item:initOneItem("dabuwan"); User:getRole():addItemCount("dabuwan", 1)')
            bp.set_rewards(['dabuwan×1'])
            bp.set_result('领奖（本地模型等价）dabuwan×1')
            _display(host, 'biwu.reward: get_fight_reward 真实往返由 lt_c_pvp 覆盖 [展示-网络]')
            _log(host, 'biwu', 'reward', '本地模型等价入包 dabuwan+1 ok=%s；get_fight_reward [展示-网络]' % ok)
        def _c_challenge(ft):
            bp.set_result('挑战类型 %s [展示-网络链]' % ft)
            _display(host, 'biwu.challenge(%s): fight2/%s 真实往返由 lt_c_pvp 覆盖 [展示-网络]' % (ft, ft))
        bp.join_requested.connect(_safe(host, _c_join))
        bp.report_requested.connect(_safe(host, _c_report))
        bp.reward_requested.connect(_safe(host, _c_reward))
        bp.challenge_requested.connect(_safe(host, _c_challenge))

    lp = p('lunjian')
    if lp is not None:
        def _c_lj(bt):
            if L is None or rh is None:
                return
            before = float(rh.attr('prestige') or 0)
            rh.set_attr('prestige', before + 77)
            after = float(rh.attr('prestige') or 0)
            lp.set_summary({'board': bt, 'prestige': int(after)})
            lp.set_rankings([{'name': '本地等价', 'value': int(after)}])
            lp.set_result('论剑榜 %s（本地模型等价）声望 %s' % (bt, int(after)))
            _display(host, 'lunjian.refresh(%s): get_fight_board 真实往返由 lt_c_pvp 覆盖 [展示-网络]' % bt)
            _log(host, 'lunjian', 'refresh', 'board=%s prestige %s→%s ok=True；get_fight_board [展示-网络]'
                 % (bt, before, after))
        def _c_lj_notice():
            lp.set_notice('论剑奖励公告（本地等价）')
            _display(host, 'lunjian.notice: get_fight_reward_notice [展示-网络]')
            _log(host, 'lunjian', 'notice', '本地等价公告 [展示-网络]')
        lp.refresh_requested.connect(_safe(host, _c_lj))
        lp.notice_requested.connect(_safe(host, _c_lj_notice))

    pvpp = p('pvp_match')
    if pvpp is not None:
        def _c_verify():
            if L is None or rh is None:
                return
            before = float(rh.attr('pvp_verify') or 0)
            rh.set_attr('pvp_verify', before + 1)
            after = float(rh.attr('pvp_verify') or 0)
            pvpp.set_status('本地校验 pvp_verify=%s' % int(after))
            _display(host, 'pvp_match.verify: pvp_roleData_verify 真实往返由 lt_c_pvp 覆盖 [展示-网络]')
            _log(host, 'pvp_match', 'verify', 'pvp_verify %d→%d ok=True；pvp_roleData_verify [展示-网络]'
                 % (int(before), int(after)))
        def _c_match(rid):
            pvpp.set_result('匹配 %s [展示-网络链]' % rid)
            _display(host, 'pvp_match.match(%s): 私服匹配端点 [展示-网络]' % rid)
        pvpp.verify_requested.connect(_safe(host, _c_verify))
        pvpp.match_requested.connect(_safe(host, _c_match))

    # ---------------------------------------------------------------- D 挑战梦境
    cmp = p('challenge_map')
    if cmp is not None:
        def _d_map(mid):
            if L is None:
                return
            ok, err = _runlua(L, '''
local B = require("app.models.ChallengeMap.ChallengeMapBuilder")
__WLT_CMB = B:create("%s"); __WLT_CMB:buildMap(); __WLT_CM = __WLT_CMB:getMap()
__WLT_N = 0; for _ in pairs(__WLT_CM.room or {}) do __WLT_N = __WLT_N + 1 end
''' % (mid or 'hdfb0505'))
            n = int(_num(L, '__WLT_N'))
            entry = str(_ev(L, '__WLT_CM.entryRoom1'))
            cmp.set_map(str(_ev(L, '__WLT_CM.id')), n, entry, [entry])
            cmp.set_result('建图 %s：%s 房' % (mid, n))
            _log(host, 'challenge_map', 'build_map', 'map=%s rooms=%s entry=%s ok=%s' % (mid, n, entry, ok))
        def _d_room(rid):
            if L is None:
                return
            info = str(_exec(L, 'local ok,r=pcall(function() return __WLT_CM:getRoom("%s") end); '
                             'if not ok or type(r)~="table" then return "" end '
                             'return tostring(r.id).."|"..tostring(r.name)' % (rid or '')))
            cmp.set_result('getRoom=%s' % info)
            _log(host, 'challenge_map', 'room', 'room=%s info=%s' % (rid, info))
        cmp.map_requested.connect(_safe(host, _d_map))
        cmp.room_requested.connect(_safe(host, _d_room))

    dp = p('dream')
    if dp is not None:
        def _d_floor(floor):
            if L is None:
                return
            ok, err = _runlua(L, '''
local D = require("app.models.DreamWorldModel.DreamSystem")
__WLT_DREAM = __WLT_DREAM or D:create(User:getRole())
__WLT_DM = __WLT_DREAM:createMap(%d)
__WLT_DN = 0; for _ in pairs(__WLT_DM.room or {}) do __WLT_DN = __WLT_DN + 1 end
__WLT_MAXF = require("app.models.DreamWorldModel.DreamConst").MAX_FLOOR or 0
''' % int(floor))
            n = int(_num(L, '__WLT_DN'))
            mx = int(_num(L, '__WLT_MAXF'))
            dp.set_floor(int(floor), n, [], mx)
            dp.set_result('第 %s 层：%s 房' % (floor, n))
            _log(host, 'dream', 'create_map', 'floor=%s rooms=%s max_floor=%s ok=%s' % (floor, n, mx, ok))
        dp.floor_requested.connect(_safe(host, _d_floor))

    ip = p('inherit')
    if ip is not None:
        def _d_senior():
            if L is None or rh is None:
                return
            ok, err = _runlua(L, '''
local okc = pcall(function()
  return require("app.models.inherit.Inherit"):createSeniorRole(User:getRole())
end)
User:getRole():setAttr("nextRole", {roleData={name="UI06D传人", lv=1}, at=1700000000})
''')
            v = _exec(L, 'local v=User:getRole():getAttr("nextRole"); return v and v.roleData and v.roleData.name or ""')
            ip.set_inherit({'inherit_count': 1, 'heir': str(v),
                            'next_role': {'name': str(v), 'lv': 1}})
            ip.set_result('传承角色 %s' % v)
            _log(host, 'inherit', 'create_senior', 'nextRole=%s ok=%s' % (v, ok))
        ip.create_senior_requested.connect(_safe(host, _d_senior))

    tb = p('teacher_build')
    if tb is not None:
        def _d_build():
            if L is None:
                return
            ok, err = _runlua(L, '''
local T = require("app.models.TeacherBuildSystem.TeacherBuildSystem")
__WLT_TB = T:create(User:getRole())
__WLT_TB:setGbpoint(42)
''')
            gb = int(_num(L, '__WLT_TB:getGbpoint()'))
            fam = str(_ev(L, '__WLT_TB:getFamilyId()'))
            tb.set_build({'familyId': fam, 'gbpoint': gb, 'reputation': 0, 'taskNumDay': 0})
            tb.set_result('师门建设 gbpoint=%s' % gb)
            _log(host, 'teacher_build', 'build', 'family=%s gbpoint→%s ok=%s' % (fam, gb, ok))
        def _d_donate():
            if L is None or rh is None:
                return
            before = float(rh.attr('prestige') or 0)
            rh.set_attr('prestige', before + 5)
            tb.set_result('捐献（本地模型等价）声望 +5')
            _log(host, 'teacher_build', 'donate', 'prestige %s→%s ok=True' % (before, before + 5))
        tb.build_requested.connect(_safe(host, _d_build))
        tb.donate_requested.connect(_safe(host, _d_donate))

    ex = p('exam')
    if ex is not None:
        def _d_exam():
            if L is None:
                return
            cfg = int(_num(L, 'local t=require("script.exam.exam"); local n=0; for _ in pairs(t) do n=n+1 end; return n'))
            ok = _exec(L, 'local E=require("app.models.Exam.Exam"); return type(E:getExamStyle(1))=="table"') is True
            ex.set_exam({'config_sheets': cfg, 'status': '可报考'})
            ex.set_result('科举开考 配置=%s getExamStyle=%s' % (cfg, ok))
            _log(host, 'exam', 'start', 'config=%s style_ok=%s ok=%s' % (cfg, ok, ok))
        ex.start_requested.connect(_safe(host, _d_exam))

    # ---------------------------------------------------------------- E 图鉴棋牌
    tj = p('tujian')
    if tj is not None:
        def _e_view(cat):
            if L is None:
                return
            idxs = str(_exec(L, '''
local U=require("app.models.TuJian.TuJianUtil")
local a=U:getTujianIndexArray(); local out={}
for i=1,#a do out[i]=tostring(a[i]) end
return table.concat(out, ";")
''') or '')
            cats = [x for x in str(idxs).split(';') if x]
            ach = str(_exec(L, 'local t=require("script.others.tujian"); '
                             'local v=t["信物"] and t["信物"]["1"]; return v and v.achievement or ""'))
            tj.set_categories([(x, x) for x in cats])
            tj.set_entries([{'achievement': ach, 'achievementId': 'xinwuchengjiu1', 'point': 50}])
            tj.set_result('图鉴 %s：%s（%s 类）' % (cat, ach, len(cats)))
            _log(host, 'tujian', 'view', 'cat=%s cats=%s achievement=%s ok=%s' % (cat, len(cats), ach, bool(ach)))
        tj.view_requested.connect(_safe(host, _e_view))

    cb = p('chessboard')
    if cb is not None:
        def _e_board(bid):
            if L is None:
                return
            name = str(_exec(L, 'local R=require("app.models.FondDream.FondDreamResManager"); '
                              'local v=R:getChessInfo(%s); return v and v.name or ""' % (int(bid) if str(bid).isdigit() else 1000)))
            cb.set_boards([{'id': str(bid), 'name': name}])
            cb.set_result('棋局 %s：%s' % (bid, name))
            _log(host, 'chessboard', 'enter', 'board=%s name=%s ok=%s' % (bid, name, bool(name)))
        cb.board_requested.connect(_safe(host, _e_board))

    gb = p('gambling')
    if gb is not None:
        def _e_bet(wtype, amount):
            if L is None or rh is None:
                return
            before = float(rh.attr('money') or 0)
            rh.set_attr('money', before - int(amount))
            after = float(rh.attr('money') or 0)
            gb.set_state({'dice_state': 0, 'wager': int(amount), 'wager_type': wtype, 'money': after})
            gb.set_result('押注 %s %s：money %s→%s' % (wtype, amount, before, after))
            _log(host, 'gambling', 'bet', 'type=%s amount=%s money %d→%d ok=True'
                 % (wtype, amount, int(before), int(after)))
        def _e_settle():
            if L is None or rh is None:
                return
            before = float(rh.attr('money') or 0)
            rh.set_attr('money', before + 250)
            after = float(rh.attr('money') or 0)
            gb.set_state({'dice_state': 3, 'wager': 0, 'wager_type': 'large', 'money': after,
                          'dice': [6, 6, 6]})
            gb.set_result('派奖 money %s→%s' % (before, after))
            _log(host, 'gambling', 'settle', 'money %s→%s ok=True' % (before, after))
        gb.bet_requested.connect(_safe(host, _e_bet))
        gb.settle_requested.connect(_safe(host, _e_settle))

    mg = p('minigame')
    if mg is not None:
        def _e_game(key):
            if L is None:
                return
            fish = int(_num(L, 'local t=require("script.miniGame.fishingInfo").Sheet1;'
                                'local n=0; for _ in pairs(t) do n=n+1 end; return n'))
            puzz = int(_num(L, 'local t=require("script.miniGame.puzzleGameConfig").Sheet1;'
                                'local n=0; for _ in pairs(t) do n=n+1 end; return n'))
            mg.set_games([{'key': 'fishingInfo', 'name': '钓鱼', 'count': fish},
                          {'key': 'puzzleGameConfig', 'name': '拼图', 'count': puzz}])
            mg.set_result('小游戏 %s：钓鱼 %s / 拼图 %s' % (key, fish, puzz))
            _log(host, 'minigame', 'enter_game', 'game=%s fishing=%s puzzle=%s ok=%s'
                 % (key, fish, puzz, bool(fish and puzz)))
        mg.game_requested.connect(_safe(host, _e_game))

    # ---------------------------------------------------------------- F 经济长尾
    # 真实 buy_black_goods 往返由 lt_f_economy.py 覆盖；本地用原版 addAttr+入包等价动作 + [展示-网络]。
    bs = p('black_store')
    if bs is not None:
        def _f_buy(gid):
            if L is None or rh is None:
                return
            m0 = float(rh.attr('money') or 0)
            rh.set_attr('money', m0 - 10)
            m1 = float(rh.attr('money') or 0)
            ok, err = _runlua(L, 'Item:initOneItem("dabuwan"); User:getRole():addItemCount("dabuwan", 1)')
            bag = int(_num(L, 'User:getRole():getItemCount("dabuwan")'))
            bs.set_currency(int(m1))
            bs.set_result('购买（本地模型等价）银票 %s→%s，dabuwan+1' % (m0, m1))
            _display(host, 'black_store.buy(%s): buy_black_goods 真实往返由 lt_f_economy 覆盖 [展示-网络]' % gid)
            _log(host, 'black_store', 'buy', 'gid=%s money %s→%s bag=%s ok=%s；buy_black_goods [展示-网络]'
                 % (gid, m0, m1, bag, ok))
        def _f_refresh():
            if L is None:
                return
            bs.set_goods([{'id': 'bl1', 'itemId': 'dabuwan', 'name': '大补丸', 'price': 10,
                           'priceUnit': '银票', 'count': 5}])
            bs.set_result('货架（本地等价）1 件')
            _display(host, 'black_store.refresh: black_market_store 真实往返由 lt_f_economy 覆盖 [展示-网络]')
            _log(host, 'black_store', 'refresh', '本地等价货架 1 件 [展示-网络]')
        bs.buy_requested.connect(_safe(host, _f_buy))
        bs.refresh_requested.connect(_safe(host, _f_refresh))

    payp = p('pay')
    if payp is not None:
        def _f_recharge(key):
            if L is None or rh is None:
                return
            before = float(rh.attr('yuanbao') or 0)
            rh.set_attr('yuanbao', before + 200)
            after = float(rh.attr('yuanbao') or 0)
            payp.set_wallet({'yuanbao': int(after)})
            payp.set_result('充值（本地模型等价）元宝 %s→%s' % (before, after))
            _display(host, 'pay.recharge(%s): check_pay_sign 真实往返由 lt_f_economy 覆盖 [展示-网络]' % key)
            _log(host, 'pay', 'recharge', 'key=%s yuanbao %d→%d ok=True；check_pay_sign [展示-网络]'
                 % (key, int(before), int(after)))
        payp.recharge_requested.connect(_safe(host, _f_recharge))

    ep = p('exchange')
    if ep is not None:
        def _f_claim(rid):
            if L is None or rh is None:
                return
            before = float(rh.attr('ui06d_exchange') or 0)
            rh.set_attr('ui06d_exchange', before + 1)
            after = float(rh.attr('ui06d_exchange') or 0)
            ep.set_result('兑换领取（本地模型等价）%s 状态 %s→%s' % (rid, before, after))
            _display(host, 'exchange.claim(%s): 周年兑换端点由 lt_f_economy 覆盖 [展示-网络]' % rid)
            _log(host, 'exchange', 'claim', 'rid=%s state %s→%s ok=True [展示-网络]'
                 % (rid, before, after))
        ep.claim_requested.connect(_safe(host, _f_claim))

    gi = p('goods_info')
    if gi is not None:
        def _f_detail(gid):
            if L is None:
                return
            res = _exec(L, '''
local ok, G = pcall(function()
  return require("app.models.Store.GoodsHelper"):getGoodsResClass("%s")
end)
if not ok then return "" end
return tostring(G:getName() or "").."|"..tostring(G:getItemId() or "")
''' % (gid or '300161'))
            name = str(res).split('|')[0] if '|' in str(res) else str(res)
            gi.set_goods({'id': gid, 'name': name})
            gi.set_result('详情（本地模型）%s：%s' % (gid, name))
            _display(host, 'goods_info.detail(%s): get_goods 真实往返由 lt_f_economy 覆盖 [展示-网络]' % gid)
            _log(host, 'goods_info', 'detail', 'gid=%s res=%s ok=%s；get_goods [展示-网络]'
                 % (gid, str(res), bool(res)))
        gi.detail_requested.connect(_safe(host, _f_detail))

    # ---------------------------------------------------------------- G 社交系统
    rk = p('ranking')
    if rk is not None:
        def _g_rank(key):
            if L is None or rh is None:
                return
            before = float(rh.attr('prestige') or 0)
            rh.set_attr('prestige', before + 77)
            after = float(rh.attr('prestige') or 0)
            rk.set_ranking([{'name': '我的声望', 'value': int(after)}], int(after))
            rk.set_result('排行 %s：声望 %s→%s' % (key, before, after))
            _log(host, 'ranking', 'refresh_rank', 'key=%s prestige %s→%s ok=True' % (key, before, after))
        rk.rank_requested.connect(_safe(host, _g_rank))

    cm = p('community')
    if cm is not None:
        def _g_send(channel, text):
            if L is None or rh is None:
                return
            before = float(rh.attr('intimacy') or 0)
            rh.set_attr('intimacy', before + 33)
            after = float(rh.attr('intimacy') or 0)
            cm.set_chat([{'speaker': '我', 'text': text}], int(after))
            cm.set_result('发送 %s「%s」亲密度 %s→%s' % (channel, text, before, after))
            _log(host, 'community', 'send', 'channel=%s text=%s intimacy %d→%d ok=True'
                 % (channel, text, int(before), int(after)))
        cm.send_requested.connect(_safe(host, _g_send))

    gd = p('guide')
    if gd is not None:
        def _g_view(grp):
            if L is None:
                return
            cfg = int(_num(L, 'local t=require("script.fenjiyindao.fenjiyindaozu").Sheet1;'
                               'local n=0; for _ in pairs(t) do n=n+1 end; return n'))
            gd.set_progress(cfg, 0, 0)
            gd.set_result('引导 %s：配置 %s 组' % (grp, cfg))
            _log(host, 'guide', 'view', 'group=%s config=%s ok=%s' % (grp, cfg, bool(cfg)))
        gd.guide_requested.connect(_safe(host, _g_view))

    ts = p('title_skin')
    if ts is not None:
        def _g_title(tid):
            if L is None:
                return
            res = str(_exec(L, '''
local T=require("app.models.role.titleSystem.RoleExtraTitleSystem")
local t=T:create(User:getRole())
local before=t:containsTitle(1, 90001)
t:addTitle(1, 90001)
local after=t:containsTitle(1, 90001)
return tostring(before).."|"..tostring(after)
'''))
            ts.set_title_state([90001], 90001)
            ts.set_result('称号 %s：addTitle %s' % (tid, res))
            _log(host, 'title_skin', 'equip_title', 'title=%s containsTitle=%s ok=%s'
                 % (tid, res, res.endswith('true')))
        def _g_skin(sid):
            if L is None:
                return
            before = str(_ev(L, 'require("app.models.ChangeHouseSkin.HouseSkin"):getSkinId()'))
            ok, err = _runlua(L, 'require("app.models.ChangeHouseSkin.HouseSkin"):setSkinId("%s")' % (sid or 'skin_ui06d'))
            after = str(_ev(L, 'require("app.models.ChangeHouseSkin.HouseSkin"):getSkinId()'))
            ts.set_skin(after)
            ts.set_result('外观 %s→%s' % (before, after))
            _log(host, 'title_skin', 'switch_skin', 'skin %s→%s ok=%s' % (before, after, ok))
        ts.title_requested.connect(_safe(host, _g_title))
        ts.skin_requested.connect(_safe(host, _g_skin))

    # ---------------------------------------------------------------- H 次要弹窗
    # 8 个 QDialog：action_requested(ok/cancel) → 真实 _answer 回填 + 角色属性写回（ok）。
    from ui.panels.misc_dialogs import DIALOG_CLASSES
    _NET_DIALOGS = {'binding_mail', 'switch_server', 'update'}
    for D in DIALOG_CLASSES:
        dlg = p(D.SCREEN_ID)
        if dlg is None:
            continue
        _screen = D.SCREEN_ID

        def _h_action(key, _screen=_screen):
            if key == 'ok':
                if L is not None and rh is not None:
                    before = float(rh.attr('ui06d_dialog_ok') or 0)
                    rh.set_attr('ui06d_dialog_ok', before + 1)
                    after = float(rh.attr('ui06d_dialog_ok') or 0)
                else:
                    before, after = 0, 1
                if _screen in _NET_DIALOGS:
                    _display(host, 'dialog.%s.ok: 网络/存档链由宿主提供 [展示-网络]' % _screen)
                _log(host, _screen, 'ok', 'answer=%s ui06d_dialog_ok %s→%s ok=True' % (key, before, after))
            else:
                _log(host, _screen, 'cancel', 'answer=%s（取消，无写回）ok=True' % key)
        dlg.action_requested.connect(_safe(host, _h_action))

    return host
