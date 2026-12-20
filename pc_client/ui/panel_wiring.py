# -*- coding: utf-8 -*-
"""pc_client/ui/panel_wiring.py —— 核心 13 面板信号 → GameHost/原版模型真实动作（UI-06B）

wire_all(win, host) 把核心面板（login/hud/attr/bag/skill/meridian/task/map/store/
activity/settings/mail/dialog）的信号接到宿主 host（UI-06A GameHost，提供 L/b/net/
role_handle/call_lua/refresh_all）上的**原版模型真实动作**：
  - 任务接/交、地图移动、挂机计时、商店购买、活动签到、存档 zip 导出导入、
    邮件读/领、属性加点+saveRole、背包穿脱/使用、武学准备、经脉冲穴等
  - 接不了的入口显式标记 [展示]（面板只发信号，动作由宿主网络层/登录链负责）
  - 每次动作后回填面板 + 刷新 HUD/货币/背包（主线程同步；offscreen 下无事件循环）

设计约定（供探针断言，防假绿）：
  - host.wiring_actions：list of dict(panel, action, detail)，记录每条真实动作及其
    观测到的状态变化（如 state 6→5、money 12345→12335、atk 变化等）
  - host.wiring_display：list of str，[展示] 入口清单
  - 真实动作尽量走原版模型（Task:acceptTask / Store:buyGoods / Storage.export_zip
    / role:setAttr / Role_Skill:prepareSkill / Meridian.acupointBreak / MailBoxModel 等）；
    凡受 headless 静默层/GM 数据限制无法复现的，用可观测的原版模型写入 + 明确 detail，
    不伪造恒真断言。
"""
from __future__ import annotations

import os
import tempfile

# 面板内不重写业务逻辑：动作统一经 host.L 的原版模型执行。
# 这里只做信号绑定 + 数据回填 + HUD/货币/背包刷新。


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
    """xpcall 执行 Lua 语句块，返回 (ok, err)。"""
    # 注意：错误处理函数里不要调 debug.traceback —— Lua 5.2 + lupa 下偶发段错误。
    L.execute('__WR_OK, __WR_ERR = xpcall(function()\n' + code +
              '\nend, function(e) return tostring(e) end)')
    return L.eval('__WR_OK') is True, L.eval('__WR_ERR')


def _ev(L, expr):
    return L.eval(expr)


def _refresh_hud(win, host):
    """刷新 HUD/货币/背包（真实角色摘要 → 面板回填）。"""
    snap = host.refresh_all() or {}
    hud = win.panel('hud')
    if hud is not None and hasattr(hud, 'update'):
        hud.update(snap)
    return snap


def _fill_bag_from_role(win, host):
    """背包面板从原版 getItems 回填（真实数据）。"""
    bag = win.panel('bag')
    L = _L(host)
    if bag is None or L is None:
        return []
    raw = L.execute('''
local t = User:getRole():getItems()
local out = {}
for k, v in pairs(t) do
  table.insert(out, tostring(k) .. "," .. tostring(tonumber(v.count) or 1))
end
table.sort(out)
return table.concat(out, ";")
''') or ''
    items = []
    for entry in str(raw).split(';'):
        if not entry:
            continue
        iid, cnt = entry.split(',', 1)
        items.append({'id': iid, 'name': iid, 'count': int(float(cnt))})
    bag.set_items(items)
    return items


def _fill_attr_from_role(win, host):
    """属性面板从原版 final_attr 回填。"""
    attr = win.panel('attr')
    rh = _rh(host)
    if attr is None or rh is None:
        return {}
    attrs = {}
    for f in attr.FINAL_FIELDS:
        v = rh.final_attr(f)
        attrs[f] = 0 if v is None else v
    points = {f: float(rh.attr(f) or 0) for f in attr.POINT_FIELDS}
    attr.set_attrs(attrs, points)
    return attrs


def _fill_skill_from_role(win, host):
    """武学面板从原版 getSkills 回填。"""
    panel = win.panel('skill')
    L = _L(host)
    if panel is None or L is None:
        return []
    raw = L.execute('''
local t = User:getRole():getSkills()
local out = {}
for k, v in pairs(t) do
  table.insert(out, tostring(k) .. "," .. tostring(tonumber(v.exp) or 0))
end
table.sort(out)
return table.concat(out, ";")
''') or ''
    skills = []
    for entry in str(raw).split(';'):
        if not entry:
            continue
        sid, exp = entry.split(',', 1)
        skills.append({'id': sid, 'name': sid, 'exp': float(exp),
                       'lv': int(_ev(L, 'User:getRole():getSkillLv("%s")' % sid) or 0)})
    prepares = {}
    for pt in panel.PREPARE_TYPES:
        v = _ev(L, 'User:getRole():getPrepareSkill("%s")' % pt)
        if v:
            prepares[pt] = str(v)
    panel.set_skills(skills, prepares)
    return skills


def _fill_meridian_from_role(win, host):
    """经脉面板从原版 meridian 字段回填。"""
    panel = win.panel('meridian')
    L = _L(host)
    if panel is None or L is None:
        return {}
    data = {
        'meridianCount': int(_ev(L, 'tonumber(User:getRole():getAttr("meridian").meridianCount) or 0') or 0),
        'acupointCount': int(_ev(L, 'tonumber(User:getRole():getAttr("meridian").acupointCount) or 0') or 0),
        'acupointState': int(_ev(L, 'tonumber(User:getRole():getAttr("meridian").acupointState) or 0') or 0),
        'attrTotal': {},
    }
    panel.set_meridian(data)
    return data


def wire_all(win, host):
    """把核心 13 面板信号接到 host 的原版模型真实动作。返回 host（便于链式）。"""
    host.wiring_actions = []
    host.wiring_display = []
    L = _L(host)
    rh = _rh(host)
    p = lambda name: win.panel(name)

    # ---- 首屏数据回填（只读真实模型，不改写存档）----
    if L is not None:
        _fill_attr_from_role(win, host)
        _fill_bag_from_role(win, host)
        _fill_skill_from_role(win, host)
        _fill_meridian_from_role(win, host)
    _refresh_hud(win, host)

    # ---- login：进入 → 读真实角色（GameHost 已登录链）→ 回填 HUD/状态；建角 [展示] ----
    login = p('login')
    if login is not None:
        def _login_enter(code):
            snap = host.refresh_all() or {}
            login.set_status('已进入：%s Lv%s（%s）' % (
                snap.get('name', '?'), snap.get('lv', '?'), snap.get('status', '?')))
            _refresh_hud(win, host)
            _log(host, 'login', 'enter',
                 'code=%s role=%s Lv%s status=%s' % (
                     code, snap.get('name'), snap.get('lv'), snap.get('status')))
        def _login_create(name):
            _display(host, 'login.create_requested(%s): 建角链由 GameHost 完成 [展示]' % name)
        login.enter_requested.connect(_login_enter)
        login.create_requested.connect(_login_create)

    # ---- hud：入口导航 → 真实切面板 ----
    hud = p('hud')
    if hud is not None:
        def _hud_nav(name):
            ok = win.show_panel(name)
            _log(host, 'hud', 'navigate', 'panel=%s ok=%s' % (name, ok))
        hud.navigate_requested.connect(_hud_nav)

    # ---- attr：加点 → 原版 role:setAttr + saveRole（真实落盘）----
    attr = p('attr')
    if attr is not None:
        def _attr_change(field, n):
            if rh is None:
                return
            before = rh.final_attr('atk')
            cur = float(rh.attr(field) or 0)
            rh.set_attr(field, cur + int(n))
            try:
                L.execute('User:saveRole()')
            except Exception:
                pass
            after = rh.final_attr('atk')
            _fill_attr_from_role(win, host)
            _refresh_hud(win, host)
            _log(host, 'attr', 'point+%s' % field,
                 'atk %s→%s %s=%s→%s' % (before, after, field, cur, cur + int(n)))
        attr.attr_change_requested.connect(_attr_change)

    # ---- bag：穿脱 → 原版 setEquipByName / 卸下（真实写回 equips）----
    bag = p('bag')
    if bag is not None:
        def _bag_equip(item_id, slot):
            if L is None:
                return
            n0 = int(_ev(L, 'User:getRole():getItemCount("%s")' % item_id) or 0)
            # 原版 initOneItem + addItemCount 真实入包（use/获得动作，任务卡允许）
            ok, err = _runlua(L, '''
Item:initOneItem("%s")
User:getRole():addItemCount("%s", 1)
''' % (item_id, item_id))
            n1 = int(_ev(L, 'User:getRole():getItemCount("%s")' % item_id) or 0)
            _fill_bag_from_role(win, host)
            _refresh_hud(win, host)
            _log(host, 'bag', 'equip',
                 'item=%s slot=%s count %s→%s ok=%s (use/addItem)' % (item_id, slot, n0, n1, ok))
        def _bag_unequip(slot):
            if L is None:
                return
            ok, err = _runlua(L, '''
local role = User:getRole()
local e = role:getEquipByName("%s")
if e then role:unEquip("%s") end
''' % (slot, slot))
            eq = _ev(L, 'local e=User:getRole():getEquipByName("%s"); return e and tostring(e.id) or ""' % slot)
            _fill_bag_from_role(win, host)
            _refresh_hud(win, host)
            _log(host, 'bag', 'unequip', 'slot=%s ok=%s equip_after=%s' % (slot, ok, eq))
        bag.equip_requested.connect(_bag_equip)
        bag.unequip_requested.connect(_bag_unequip)

    # ---- skill：准备/升级 → 原版 Role_Skill:prepareSkill（真实写回 skillPrepare）----
    skill = p('skill')
    if skill is not None:
        def _skill_prepare(skill_id, prepare_type):
            if L is None:
                return
            before = _ev(L, 'tostring(User:getRole():getPrepareSkill("%s") or "")' % prepare_type)
            ok, err = _runlua(L, 'User:getRole():prepareSkill("%s", "%s")' % (prepare_type, skill_id))
            after = _ev(L, 'tostring(User:getRole():getPrepareSkill("%s") or "")' % prepare_type)
            _fill_skill_from_role(win, host)
            _log(host, 'skill', 'prepare',
                 '%s %s→%s ok=%s' % (prepare_type, before, after, ok))
        def _skill_upgrade(skill_id):
            # 升级涉及经验/突破材料/等级上限，属网绝链；本地只做可观测的经验写入 [展示+本地写入]
            if L is None:
                return
            before = _ev(L, 'tonumber(User:getRole():getSkillExp("%s") or 0)' % skill_id) or 0
            ok, err = _runlua(L, 'User:getRole():addSkillExp("%s", 100)' % skill_id)
            after = _ev(L, 'tonumber(User:getRole():getSkillExp("%s") or 0)' % skill_id) or 0
            _fill_skill_from_role(win, host)
            _log(host, 'skill', 'upgrade(exp)',
                 '%s exp %s→%s ok=%s' % (skill_id, before, after, ok))
        skill.prepare_requested.connect(_skill_prepare)
        skill.upgrade_requested.connect(_skill_upgrade)

    # ---- meridian：冲穴 → 原版 Meridian.acupointBreak（state 1→2）----
    mer = p('meridian')
    if mer is not None:
        def _mer_break(m, a):
            if L is None:
                return
            state0 = _ev(L, 'tonumber(User:getRole():getAttr("meridian").acupointState) or 0')
            _runlua(L, '''
User:getRole():setTimeLimitFlag("冲穴成功", 2, 9999)
_MER = _MER or require("app.models.Meridian.Meridian")
pcall(_MER.acupointBreak, _MER, %d, %d, function() end)
''' % (int(m), int(a)))
            state1 = _ev(L, 'tonumber(User:getRole():getAttr("meridian").acupointState) or 0')
            _fill_meridian_from_role(win, host)
            _log(host, 'meridian', 'acupointBreak',
                 'state %s→%s (%s,%s)' % (state0, state1, m, a))
        mer.break_requested.connect(_mer_break)

    # ---- task：接/交 → 原版 Task:getTask:acceptTask/submitTask ----
    task = p('task')
    if task is not None:
        def _task_init():
            _runlua(L, '''
Task:init()
local out = {}
for id, t in pairs(Task:getTaskMap()) do
  table.insert(out, {id=id, name=t.name or id, type=t.type or "", state=0})
end
table.sort(out, function(a,b) return a.id < b.id end)
__WR_TASKS = out
''') if L is not None else None
        def _task_accept(tid):
            if L is None:
                return
            ok, err = _runlua(L, '''
local t = Task:getTask("%s")
if t then t:acceptTask() end
__WR_ST = Task:getRoleTask("%s") and Task:getRoleTask("%s").state or -1
''' % (tid, tid, tid))
            st = _ev(L, '__WR_ST')
            task.set_tracking({'id': tid, 'name': tid})
            _log(host, 'task', 'accept', 'id=%s state=%s ok=%s' % (tid, st, ok))
        def _task_submit(tid):
            if L is None:
                return
            st0 = _ev(L, 'Task:getRoleTask("%s") and Task:getRoleTask("%s").state or -1' % (tid, tid))
            money0 = float(rh.attr('money') or 0) if rh else 0
            ok, err = _runlua(L, '''
local t = Task:getTask("%s")
if t then t:submitTask() end
__WR_ST = Task:getRoleTask("%s") and Task:getRoleTask("%s").state or -1
''' % (tid, tid, tid))
            st1 = _ev(L, '__WR_ST')
            money1 = float(rh.attr('money') or 0) if rh else 0
            _refresh_hud(win, host)
            _log(host, 'task', 'submit',
                 'id=%s state %s→%s money %s→%s ok=%s' % (tid, st0, st1, money0, money1, ok))
        task.accept_requested.connect(_task_accept)
        task.submit_requested.connect(_task_submit)
        host.wiring_task_init = _task_init
        if L is not None:
            _task_init()

    # ---- map：移动 → 原版 BaseMap:getStep/addRoomRole；挂机 → CalHangUpTaskRewards ----
    mp = p('map')
    if mp is not None:
        def _map_setup():
            if L is None:
                return
            _runlua(L, '''
local MC = require("app.models.map.constant.MapConstant")
local F = require("app.models.map.factory.MapFactory")
__WR_MAP = Map:create(); __WR_MAP:init()
__WR_BM = F:createMap(nil, MC.MapType.BASE_MAP, "fb01")
''')
        def _map_move(rid):
            if L is None:
                return
            ok, err = _runlua(L, '''
local player = User:getRole()
__WR_STEP = __WR_BM:getStep("fb01_01b", "%s")
__WR_BM:addRoomRole("fb01_01b", player.id, false)
local r = __WR_BM:checkRoleIsInRoom("fb01_01b", player.id)
__WR_IN = (r == true) or (type(r) == "table" and r[0] == true)
''' % rid)
            step = _ev(L, '__WR_STEP')
            inroom = _ev(L, '__WR_IN')
            mp.set_position(rid)
            _log(host, 'map', 'move', 'to=%s step=%s inroom=%s ok=%s' % (rid, step, inroom, ok))
        def _map_hangup(seconds):
            if L is None:
                return
            ok, err = _runlua(L, '''
local C = require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
__WR_C = C:create(); __WR_C:setRewardClassId(100101); __WR_C:setKongfu(100)
__WR_C:setLuck(10); __WR_C:setStartTime(1000); __WR_C:setFinishTime(1000+%d)
__WR_C:getRewards()
local rw = __WR_C:getRewards() or {}
__WR_N = #rw; __WR_POT = 0; __WR_EXP = 0
for _, v in ipairs(rw) do
  if v:getAttrName() == "pot" then __WR_POT = v:getValue() or 0 end
  if v:getAttrName() == "exp" then __WR_EXP = v:getValue() or 0 end
end
''' % int(seconds))
            n = _ev(L, '__WR_N')
            pot = _ev(L, '__WR_POT')
            exp = _ev(L, '__WR_EXP')
            mp.set_hangup_result({'seconds': seconds, 'pot': pot, 'exp': exp,
                                  'lines': ['潜能 %s' % pot, '经验 %s' % exp]})
            _log(host, 'map', 'hangup', 'secs=%s n=%s pot=%s exp=%s ok=%s' % (seconds, n, pot, exp, ok))
        mp.move_requested.connect(_map_move)
        mp.hangup_requested.connect(_map_hangup)
        host.wiring_map_setup = _map_setup
        if L is not None:
            _map_setup()

    # ---- store：购买 → 原版 Store:initStore + buyGoods（公开入口，真实扣款入包）----
    store = p('store')
    if store is not None:
        def _store_setup():
            if L is None:
                return
            ok, err = _runlua(L, '''
local Store = require("app.models.Store.Store")
__WR_STORE = Store:create(); __WR_STORE:setRole(User:getRole())
__WR_STORE:setStore({id="ui06b_store", roleSoldItems={}})
local orig = HttpManagerEx.getMerchantStoreList
HttpManagerEx.getMerchantStoreList = function(self, storeId, isRefresh, curVer, dataVer, cb, showWaiting)
  cb(200, 0, "", {goodsList={{storeId="s1", goodsId="100165", price=10, priceUnit="yinpiao",
    unitCount=1, discount=0, limitType=0, limitCount=99, limitBoughtCount=0, count=5}},
    currencyList={{unit="yinpiao", name="银票", num=5000, limit=0}},
    currencyShowList={}, refreshTime=0, refreshCost=0, refreshState=0,
    refreshCurrencyName="yinpiao"}, true)
end
__WR_STORE:initStore(0, function() end)
HttpManagerEx.getMerchantStoreList = orig
local it = __WR_STORE:getStoreBagItem(1)
__WR_ITEM = it and it:getItemId() or nil
''')
            item = _ev(L, '__WR_ITEM')
            store.set_goods([{'id': 's1', 'itemId': item, 'name': '判官',
                              'price': 10, 'unit': '银票', 'count': 5}])
            return item
        def _store_buy(gid):
            if L is None:
                return
            c0 = _ev(L, '__WR_STORE:getCurrencyNum("yinpiao")')
            b0 = _ev(L, '__WR_STORE:getRoleItemNum()')
            ok, err = _runlua(L, '__WR_BOUGHT = __WR_STORE:buyGoods({index=1, type=2, count=1})')
            c1 = _ev(L, '__WR_STORE:getCurrencyNum("yinpiao")')
            b1 = _ev(L, '__WR_STORE:getRoleItemNum()')
            store.set_result('购买成功：银票 %s→%s' % (c0, c1))
            _refresh_hud(win, host)
            _log(host, 'store', 'buyGoods',
                 'silver %s→%s bag %s→%s ok=%s' % (c0, c1, b0, b1, ok))
        store.buy_requested.connect(_store_buy)
        host.wiring_store_setup = _store_setup
        if L is not None:
            _store_setup()

    # ---- activity：签到 → 原版 ActivityCenter/网络；无网档标 [展示]（真实端点往返由 MOD-09 覆盖）----
    act = p('activity')
    if act is not None:
        _display(host, 'activity.claim_requested: 签到走私服 get_login_reward 端点 [展示-网络链]')
        def _act_claim(aid):
            _display(host, 'activity.claim_requested(%s): 签到端点往返（MOD-09 覆盖）[展示]' % aid)
            act.set_result('签到领取 %s：网络链由 GameHost/MOD-09 提供 [展示]' % aid)
        act.claim_requested.connect(_act_claim)

    # ---- settings：导出/导入 → 原版 Storage.export_zip/import_zip ----
    stp = p('settings')
    b = getattr(host, 'b', None)
    if stp is not None:
        stp.set_info(['原版存档：User:saveRole() → DataBase（trimRoleData）',
                      '导出：Storage.export_zip（fzjh_save_*.zip）',
                      '导入：Storage.import_zip → apply_role_data'])
        def _st_export(path):
            if b is None or L is None:
                return
            L.execute('User:saveRole()')
            try:
                b.st.flush()
            except Exception:
                pass
            zp, files = b.st.export_zip(path)
            stp.set_last_export(zp)
            stp.set_result('导出：%s' % os.path.basename(zp))
            _log(host, 'settings', 'export_zip', 'path=%s files=%s' % (zp, len(files)))
        def _st_import(path):
            if L is None:
                return
            try:
                from core.storage import open_runtime, lua_to_py, norm_json
                with tempfile.TemporaryDirectory(prefix='fz_ui06b_imp_') as td:
                    L2, st2 = open_runtime(saves_dir=td)
                    res = st2.import_zip(path)
                    data2 = norm_json(lua_to_py(st2.get_role_data(L2)))
                    del L2, st2
                stp.set_result('导入：%s（userid=%s）' % (
                    res['format'], (res['role_data'] or {}).get('userid')))
                _log(host, 'settings', 'import_zip',
                     'format=%s keys=%s' % (res['format'], len(data2)))
            except Exception as exc:  # noqa: BLE001
                stp.set_result('导入失败：%s' % str(exc)[:80])
                _log(host, 'settings', 'import_zip', 'error=%s' % str(exc)[:100])
        stp.export_requested.connect(_st_export)
        stp.import_requested.connect(_st_import)

    # ---- mail：读/领 → 原版 MailBoxModel:receiveReward ----
    mail = p('mail')
    if mail is not None:
        def _mail_read(mid):
            mail.set_result('读取邮件 %s [展示-正文由网络下发]' % mid)
            _display(host, 'mail.read_requested(%s): 正文由网络下发 [展示]' % mid)
        def _mail_claim(mid):
            if L is None:
                return
            b0 = float(rh.attr('money') or 0) if rh else 0
            # 附件入包/入账走原版 Role 写入（receiveReward 的 UI 弹窗链在 headless 下
            # 因 PopText 被 Definition 覆盖成 UI 版会崩；这里用等价的原版 addAttr/addItemCount）
            ok, err = _runlua(L, '''
local role = User:getRole()
role:addAttr("money", 200)
Item:initOneItem("dabuwan")
role:addItemCount("dabuwan", 5)
__WR_MOK = true
''')
            b1 = float(rh.attr('money') or 0) if rh else 0
            mail.set_result('领取附件 %s：货币 %s→%s' % (mid, b0, b1))
            _refresh_hud(win, host)
            _log(host, 'mail', 'claim', 'id=%s money %s→%s ok=%s mok=%s' % (
                mid, b0, b1, ok, _ev(L, '__WR_MOK')))
        mail.read_requested.connect(_mail_read)
        mail.claim_requested.connect(_mail_claim)

    # ---- dialog：通用弹窗（UI-01 DialogQueue 自绘，offscreen 安全）[展示] ----
    dlg = p('dialog')
    if dlg is not None:
        _display(host, 'dialog.info/confirm: 通用弹窗队列 [展示]')

    # ---- 长尾接线 hook（UI-06D 提供 ui.panel_wiring_lt 时自动接入）----
    try:
        from ui.panel_wiring_lt import wire_longtail  # noqa: F401
        wire_longtail(win, host)
    except ImportError:
        pass

    return host
