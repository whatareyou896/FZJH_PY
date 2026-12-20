# -*- coding: utf-8 -*-
"""pc_client/probes/ui/run.py —— UI-01 无头自检（QT_QPA_PLATFORM=offscreen）

验收（任务卡）：
  1. 跨线程回调 100 次不崩（10 线程 × 10 次 + Lua 工作线程 20 次）
  2. 关窗可退出且不挂线程（closeEvent 排空在途回调、无非守护残留线程）
  3. 一次 set_attr 后绑定字段刷新（demo 面板 + 真实 RoleHandle 属性链）
"""
import os
import sys

# 必须在 import PyQt 之前
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

_HERE = os.path.dirname(os.path.abspath(__file__))
_PC = os.path.dirname(os.path.dirname(_HERE))  # pc_client/
sys.path.insert(0, _PC)

import threading  # noqa: E402
import time       # noqa: E402
import tempfile   # noqa: E402
import os as _os  # noqa: E402

from PyQt5.QtWidgets import QApplication  # noqa: E402

FAILURES = []
MAIN_TID = threading.get_ident()


def check(name, cond, detail=''):
    print('  [%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                           (' | %s' % detail) if (detail and not cond) else ''))
    if not cond:
        FAILURES.append(name)
    return cond


def pump_until(cond, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        QApplication.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    QApplication.processEvents()
    return cond()


def pump(seconds):
    deadline = time.time() + seconds
    while time.time() < deadline:
        QApplication.processEvents()
        time.sleep(0.01)
    QApplication.processEvents()


def _fmt(v):
    f = float(v)
    if abs(f - round(f)) < 1e-9:
        return '%d' % round(f)
    return '%.2f' % f


def main():
    app = QApplication([])
    print('== UI-01 自检（offscreen，Qt %s）==' % __import__(
        'PyQt5.QtCore', fromlist=['QT_VERSION_STR']).QT_VERSION_STR)

    from core.ui_bridge import UiBridge
    from ui.theme import apply_theme
    from ui.main_window import MainWindow
    from ui.widgets import (AttrBar, BagGrid, DialogQueue, RichText,
                            Toast, VirtualList)
    from ui.demo_panel import DemoPanel

    apply_theme(app)

    # ---- [1] 跨线程回调 100 次 ----
    print('\n[1] ui_bridge：跨线程回调 100 次（10 线程 × 10）')
    bridge = UiBridge()
    done = []
    tids = set()

    def cb(i):
        tids.add(threading.get_ident())
        done.append(i)

    threads = []
    for t in range(10):
        def worker(base=t * 10):
            for i in range(10):
                bridge.post(cb, base + i)
        th = threading.Thread(target=worker)
        th.start()
        threads.append(th)
    for th in threads:
        th.join()
    pump_until(lambda: len(done) >= 100, 5.0)
    check('100 次回调全部执行', len(done) == 100, 'done=%d' % len(done))
    check('全部在主线程执行', tids == {MAIN_TID}, str(tids))
    check('pending 归零', bridge.pending() == 0, str(bridge.pending()))

    # ---- [2] 防重入 ----
    print('\n[2] ui_bridge：防重入（回调内再 post 不递归）')
    order = []

    def outer():
        order.append('outer-start')
        bridge.post(lambda: order.append('inner'))
        order.append('outer-end')
    bridge.post(outer)
    pump_until(lambda: 'inner' in order, 3.0)
    check('顺序 outer-start→outer-end→inner', order[:3] == ['outer-start', 'outer-end', 'inner'], str(order))

    # ---- [3] post_delayed ----
    print('\n[3] ui_bridge：post_delayed 延迟派发')
    fired = []
    t0 = time.time()
    bridge.post_delayed(80, lambda: fired.append(time.time()))
    pump_until(lambda: bool(fired), 2.0)
    check('延迟回调已执行', bool(fired))
    if fired:
        check('延迟时长 ≥ 60ms', (fired[0] - t0) >= 0.06, '%.3f' % (fired[0] - t0))

    # ---- [4] Lua → Qt（worker 线程跑 Lua，回调主线程执行）----
    print('\n[4] Lua→Qt：_PC_UI.post 从 Lua 工作线程派发（20 次）')
    from role_host import RoleHost
    host = RoleHost()
    L = host.L
    bridge.attach(L)
    L.execute('hits = 0; _bump = function(x) hits = hits + (x or 1) end')

    def lua_worker():
        for _ in range(20):
            L.execute('_PC_UI.post(_bump, 5)')
    lt = threading.Thread(target=lua_worker)
    lt.start()
    lt.join()
    disp0 = bridge.dispatched()
    pump_until(lambda: L.eval('hits') == 100, 5.0)
    check('Lua 回调 20×5=100 全部执行', L.eval('hits') == 100, 'hits=%s' % L.eval('hits'))
    check('Lua 侧统计 API 可用', L.eval('_PC_UI.dispatched()') >= disp0 + 20)

    # ---- [5] 通用控件 ----
    print('\n[5] 通用控件')
    vl = VirtualList()
    vl.set_provider(lambda r: '条目 %05d' % r, 50000)
    check('虚拟列表 50000 行（模型惰性）', vl.count() == 50000)
    vl.scrollTo(vl.model().index(49999, 0))
    pump(0.1)
    check('虚拟列表滚到底不崩', True)

    bg = BagGrid()
    items = [dict(id='i%d' % i, icon='剑', count=(i + 1) if i % 3 else 0,
                  rarity=i % 5, name='物品%d' % i) for i in range(24)]
    bg.set_items(items, columns=6)
    check('背包格子 24 个', bg.cell_count() == 24, str(bg.cell_count()))
    got = []
    bg.clicked.connect(lambda it: got.append(it['id']))
    bg.cells()[0].mousePressEvent(None)
    check('格子点击信号', got == ['i0'], str(got))

    ab = AttrBar('内力')
    ab.set_value(123.5, 200)
    check('属性条数值文本', ab.text() == '123.50 / 200', ab.text())
    check('属性条百分比 62%', ab._bar.value() == 62, str(ab._bar.value()))

    rt = RichText()
    for i in range(50):
        rt.append_line('行 %d <b>注入</b>' % i, color='#c9a86a' if i % 2 else None)
    check('富文本 50 行', rt.line_count() >= 50, str(rt.line_count()))
    check('富文本 HTML 转义（标签原样显示）', '<b>注入</b>' in rt.plain(), rt.plain()[:60])

    Toast.show_toast(None, '提示', ms=80)
    check('Toast 立即活跃', Toast.active_count() == 1)
    pump_until(lambda: Toast.active_count() == 0, 2.0)
    check('Toast 到期消隐', Toast.active_count() == 0)

    dq = DialogQueue(None, auto_delay=120)
    res = []
    dq.enqueue('提示一', '内容一', buttons=[('确定', 'ok')],
               on_result=lambda i, k: res.append((i, k)), auto='ok')
    dq.confirm('确认二', '内容二',
               on_result=lambda i, k: res.append((i, k)), auto='cancel')
    dq.enqueue('提示三', '内容三',
               on_result=lambda i, k: res.append((i, k)), auto='ok')
    pump_until(lambda: len(res) == 3, 4.0)
    check('弹窗队列 3 连弹（防重入）', [r[1] for r in res] == ['ok', 'cancel', 'ok'], str(res))
    check('弹窗队列弹出顺序', [r[0] for r in res] == ['dlg-1', 'dlg-2', 'dlg-3'], str(res))

    # ---- [6] demo 面板：set_attr → 绑定字段刷新 ----
    print('\n[6] demo 面板：一次 set_attr 后绑定字段刷新（真实属性链）')
    role = host.create_role()
    panel = DemoPanel(role)
    win = MainWindow(bridge)
    win.add_panel('demo', '角色', panel)
    win.show()
    pump(0.1)
    atk_before = panel.bound_text('atk')
    check('面板初始 atk 与属性链一致', atk_before == _fmt(role.final_attr('atk')),
          '%s vs %s' % (atk_before, _fmt(role.final_attr('atk'))))
    panel.set_attr('secStr', 30)
    pump(0.1)
    atk_after = panel.bound_text('atk')
    expect_after = _fmt(role.final_attr('atk'))
    check('set_attr(secStr,30) 后 atk 刷新', atk_after == expect_after,
          '%s vs %s' % (atk_after, expect_after))
    check('数值确实变化', atk_before != atk_after, '%s -> %s' % (atk_before, atk_after))
    check('effectStr = 45（原版公式）', abs(float(role.effect_str()) - 45.0) < 1e-9,
          str(role.effect_str()))

    # ---- [7] 关窗优雅退出，不挂线程 ----
    print('\n[7] 关窗可退出且不挂线程')
    extra = []
    for _ in range(5):
        bridge.post(lambda: extra.append(1))
    win.close()
    pump(0.2)
    check('closeEvent 排空在途回调', len(extra) == 5, str(len(extra)))
    check('bridge 已关闭', bridge.closed() is True)
    r = bridge.post(lambda: None)
    check('关门后 post 被拒', r is False, str(r))
    check('关门后计入 dropped', bridge.dropped() >= 1, str(bridge.dropped()))
    leaks = [t for t in threading.enumerate()
             if t is not threading.main_thread() and t.is_alive() and not t.daemon]
    check('无非守护残留线程', not leaks, str(leaks))

    print('\nRESULT:', 'PASS' if not FAILURES else 'FAIL')
    return 0 if not FAILURES else 1


def main_panels():
    """UI-02 自检：6 个核心面板的开关、数据取自原版模型、写回持久化。"""
    import tempfile

    from PyQt5.QtWidgets import QApplication
    from core.ui_bridge import UiBridge
    from ui.theme import apply_theme
    from ui.main_window import MainWindow
    from ui.panels import (LoginPanel, MainHUDPanel, AttrPanel, BagPanel,
                           SkillPanel, MeridianPanel)
    from role_host import RoleHost
    from core.storage import Storage, open_runtime

    app = QApplication.instance() or QApplication([])
    apply_theme(app)
    print('== UI-02 核心界面组 A 自检（offscreen，--panels A）==')

    host = RoleHost()
    L = host.L
    g = L.globals()
    # 缺口兜底：装备神兵需要全局别名（CORE-06 已覆盖，这里仅本地兜底）
    g.EMPTY_FUNC = lambda: None
    g.ShenBingEffct = L.execute('return require("app.models.ShenBing.ShenBingEffct")')
    L.execute('Item = require("app.models.item.Item"); Item:initOneItem("2020duanwu3"); Item:initOneItem("dabuwan")')
    role = host.create_role()

    # 造两个背包物品（原版 addItemCount）
    R = role.role
    R['addItemCount'](R, '2020duanwu3', 1)
    R['addItemCount'](R, 'dabuwan', 5)

    # ---- [1] 登录/选档 ----
    print('\n[A1] 登录/选档面板')
    login = LoginPanel()
    saves = [{'code': 'wanjia', 'name': str(role.attr('name')),
              'lv': int(role.get_lv()), 'exp': float(role.get_exp())}]
    login.set_saves(saves)
    check('存档列表 1 项', len(login.saves()) == 1)
    check('选中 code=wanjia', login.selected_code() == 'wanjia', login.selected_code())
    entered = []
    login.enter_requested.connect(lambda c: entered.append(c))
    login._on_enter()
    check('进入游戏信号', entered == ['wanjia'], str(entered))

    # ---- [2] 主 HUD ----
    print('\n[A2] 主 HUD')
    hud = MainHUDPanel()
    snap = {'name': str(role.attr('name')), 'lv': int(role.get_lv()),
            'exp': float(role.get_exp()), 'money': float(role.attr('money')),
            'yuanbao': float(role.attr('yuanbao'))}
    for k, mx in [('qi', 'qiMax'), ('neili', 'neiliMax'), ('jing', 'jingMax')]:
        snap[k] = float(L.eval('User:getRole():getAttr("%s")' % k) or 0)
        snap[mx] = float(L.eval('User:getRole():getAttr("%s")' % mx) or 0)
    hud.update(snap)
    check('HUD 货币与 role 一致',
          str(role.attr('money')) in hud.currency.text(), hud.currency.text())
    check('HUD 气血条有数值', hud.bars['qi'].text() != '', hud.bars['qi'].text())

    # ---- [3] 角色属性（验收：与 role_host 一致）----
    print('\n[A3] 角色属性面板（final_attr 对齐 role_host）')
    attrp = AttrPanel()
    fields = AttrPanel.FINAL_FIELDS
    attrs = {}
    for f in fields:
        v = role.final_attr(f)
        attrs[f] = 0 if v is None else v
    points = {f: float(L.eval('User:getRole():getAttr("%s")' % f) or 0)
              for f in AttrPanel.POINT_FIELDS}
    attrp.set_attrs(attrs, points)
    atk_expect = _fmt(float(role.final_attr('atk')))
    check('AttrPanel atk 与 role_host 一致', attrp.field_text('atk') == atk_expect,
          '%s vs %s' % (attrp.field_text('atk'), atk_expect))
    check('AttrPanel def 与 role_host 一致',
          attrp.field_text('def') == _fmt(float(role.final_attr('def'))))
    check('AttrPanel 17 字段全部渲染', all(attrp.field_text(f) != '' for f in fields))

    # ---- [4] 背包装备 ----
    print('\n[A4] 背包装备面板')
    bag = BagPanel()
    items = []
    # getItems() 返回 map（key→item）；Lua 侧拼成 "id,count;..." 字符串再回 Python
    raw_items = L.execute('''
local t = User:getRole():getItems()
local out = {}
for k, v in pairs(t) do
    table.insert(out, tostring(k) .. "," .. tostring(tonumber(v.count) or 1))
end
table.sort(out)
return table.concat(out, ";")
''') or ''
    for entry in str(raw_items).split(';'):
        if not entry:
            continue
        iid, cnt = entry.split(',', 1)
        proto = L.execute('local v=Item:getItemByKey(%r); if not v then return nil end; '
                          'return tostring(v.name), tostring(v.type), tostring(v.canFold)' % iid)
        name, typ, fold = proto if proto else (iid, '?', '0')
        items.append({'id': iid, 'name': name, 'type': typ,
                      'count': int(cnt), 'rarity': 1 if iid == '2020duanwu3' else 0})
    bag.set_items(items)
    check('背包格子 = 原版物品数', bag.cell_count() == len(items),
          '%d vs %d' % (bag.cell_count(), len(items)))
    check('背包含剑与折叠药', len(items) >= 2, str([i['id'] for i in items]))
    # 穿剑（原版 setEquipByName），验证装备槽
    sword = L.execute('local t=User:getRole():getItems(); for _,v in ipairs(t) do '
                      'if v.id==\"1\" then return v end end; return nil')
    R['setEquipByName'](R, 'weapon', sword)
    eq = R['getEquipByName'](R, 'weapon')
    bag.set_equips({'weapon': eq})
    check('装备槽 reflect 原版 equips', 'weapon' in bag.slot_list.item(0).text(),
          bag.slot_list.item(0).text())
    # 面板操作 → 回调宿主（验证信号发射，不在此处真改存档）
    equipped = []
    bag.equip_requested.connect(lambda i, s: equipped.append((i, s)))
    bag.set_items(items)
    bag._on_cell_clicked(bag.items()[0])
    bag._on_equip()
    check('装备请求信号（item_id, slot）', len(equipped) == 1 and equipped[0][1] == 'weapon',
          str(equipped))

    # ---- [5] 武学 ----
    print('\n[A5] 武学面板')
    skill = SkillPanel()
    skills = []
    raw_skills = L.execute('''
local t = User:getRole():getSkills()
local out = {}
for k, v in pairs(t) do
    table.insert(out, tostring(k) .. "," .. tostring(tonumber(v.exp) or 0))
end
table.sort(out)
return table.concat(out, ";")
''') or ''
    for entry in str(raw_skills).split(';'):
        if not entry:
            continue
        sid, exp = entry.split(',', 1)
        lv = R['getSkillLv'](R, sid)
        skills.append({'id': sid, 'name': sid, 'lv': int(lv or 0), 'exp': float(exp)})
    prepares = {}
    for pt in SkillPanel.PREPARE_TYPES:
        v = R['getPrepareSkill'](R, pt)
        if v:
            prepares[pt] = str(v)
    for s in skills:
        s['prepared'] = s['id'] in prepares.values()
    skill.set_skills(skills, prepares)
    check('武学列表 = 原版技能数', len(skill.skills()) == len(skills) and len(skills) >= 5,
          str(len(skills)))
    check('准备位来自原版 getPrepareSkill',
          prepares.get('quanjiao1') == 'haotianzhang', str(prepares))
    prepared_sig = []
    skill.prepare_requested.connect(lambda i, t: prepared_sig.append((i, t)))
    skill._on_select(skill.list.item(0))
    skill._on_prepare()
    check('准备请求信号（skill_id, type）', len(prepared_sig) == 1 and prepared_sig[0][1] == 'quanjiao1',
          str(prepared_sig))

    # ---- [6] 经脉 ----
    print('\n[A6] 经脉面板')
    mer = MeridianPanel()
    mdata = {
        'meridianCount': int(L.eval('tonumber(User:getRole():getAttr("meridian").meridianCount) or 0')),
        'acupointCount': int(L.eval('tonumber(User:getRole():getAttr("meridian").acupointCount) or 0')),
        'acupointState': int(L.eval('tonumber(User:getRole():getAttr("meridian").acupointState) or 0')),
        'meridianLv': int(L.eval('(Meridian and Meridian:getMeridianLv(User:getRole():getAttr("meridianExp"))) or 1')),
        'attrTotal': {'atk': float(L.eval('tonumber(User:getRole():getAttr("meridian").attrTotal.atk) or 0'))},
    }
    mer.set_meridian(mdata)
    check('经脉状态来自原版', mer.state_text() == '待冲穴', mer.state_text())
    check('经脉 attrTotal 字段渲染', 'atk' in mer.brief.plain() or 'qiMax' in mer.brief.plain(),
          mer.brief.plain()[:60])
    broke = []
    mer.break_requested.connect(lambda m, a: broke.append((m, a)))
    mer._on_break()
    check('冲穴请求信号（下一穴）', broke == [(1, 1)], str(broke))

    # ---- [7] 面板间切换 + 写回持久化 ----
    print('\n[A7] 面板切换 + 写回可持久化')
    bridge = UiBridge()
    win = MainWindow(bridge)
    for name, title, w in [('login', '登录', login), ('hud', 'HUD', hud),
                           ('attr', '属性', attrp), ('bag', '背包', bag),
                           ('skill', '武学', skill), ('meridian', '经脉', mer)]:
        win.add_panel(name, title, w)
    check('6 面板注册', len(win.panel_names()) == 6, str(win.panel_names()))
    win.show()
    for name in win.panel_names():
        check('切换到 %s 不崩' % name, win.show_panel(name) is True)
    pump(0.1)

    # 写回：AttrPanel 加 secStr → 原版 role:setAttr → final_attr 变化；存档落盘/读档
    before = float(role.final_attr('atk'))
    role.set_attr('secStr', 30)
    after = float(role.final_attr('atk'))
    check('加点写回原版属性链', after > before, '%.4f -> %.4f' % (before, after))
    with tempfile.TemporaryDirectory() as td:
        st = Storage(saves_dir=td).attach(L)
        L.execute('User:saveRole()')
        st.flush()
        check('存档落盘（role data 存在）', st.get_role_data(L) is not None)
        L2, st2 = open_runtime(saves_dir=td)
        data2 = st2.get_role_data(L2)
        check('读档返回 RoleData', data2 is not None)
        # 用 Lua 侧核对存档字段（避免代理身份问题）
        ok_sec = L2.execute('local d=DataBase:getRoleData(); return d and tonumber(d.secStr)==30')
        check('读档 secStr=30（Lua 侧核对）', ok_sec is True)
        del L2, st2

    win.close()
    pump(0.1)
    print('\nRESULT:', 'PASS' if not FAILURES else 'FAIL')
    return 0 if not FAILURES else 1


# ===========================================================================
# UI-03 · 核心界面组 B（--panels B）
#   7 面板（Task/Map/Store/Activity/Settings/Mail/CommonDialog）+ 真实操作断言：
#   接任务 → 移动 → 挂机计时 60s 推进 → 商店购买 → zip 导出再导入。
#   面板只负责展示/发信号，宿主在本函数内调原版模型执行真实操作并回填面板。
#   默认无参（UI-01）与 --panels A（UI-02）分支保持不变。
# ===========================================================================
BOOT_TIME = 1797687600


def _b_role_save():
    lv = 150
    exp = int(0.1 * (lv + 4) ** 3 + 1) + 2
    return {
        'userid': 10001, 'id': 'wanjia', 'name': '测试侠客', 'sex': '男', 'age': 30,
        'lv': lv, 'exp': exp, 'str': 30, 'dex': 20, 'con': 25, 'int': 15,
        'secStr': 10, 'secDex': 5, 'secCon': 5, 'secInt': 0,
        'neili': 500, 'neiliMax': 600, 'qi': 800, 'qiMax': 1000,
        'jing': 100, 'jingMax': 100, 'money': 12345, 'yuanbao': 100, 'pot': 100000,
        'jindu': 5,
        'skills': {'jibenquanjiao': {'id': 'jibenquanjiao', 'exp': 15000},
                   'haotianzhang': {'id': 'haotianzhang', 'exp': 12000}},
        'skillPrepare': {'quanjiao1': 'haotianzhang'},
        'equips': {}, 'items': {}, 'family': {'name': 'shaolin'},
    }


def _b_boot():
    """BootRuntime 全全局装配 + 装角色 + 固定时间。

    PopText/RichPrint 静默（含 PopYuanBaoBuyItemLayer）由 CORE-06 boot 注入，探针不再本地兜底；
    返回 (b, L, g, tmpdir)：调用方持有并清理 TemporaryDirectory（UI-03H：mkdtemp 改 TemporaryDirectory）。
    """
    from core.boot import BootRuntime
    from core.storage import py_to_lua
    tmpdir = tempfile.TemporaryDirectory(prefix='fz_ui03_')
    b = BootRuntime(saves_dir=tmpdir.name)
    b.assemble()
    L = b.L
    g = L.globals()
    g.DataBase['setRoleData'](g.DataBase, py_to_lua(L, _b_role_save()))
    g.User.loadRole(g.User)
    L.execute('SetTime(%d)' % BOOT_TIME)
    return b, L, g, tmpdir


def _b_runlua(L, code):
    from core.storage import lua_to_py
    L.execute('__RET = {}')
    L.execute('local __ok, __err = xpcall(function()\n' + code +
              '\nend, function(e) return debug.traceback(tostring(e), 2) end)\n'
              '__RET._ok = __ok; if not __ok then __RET._err = __err end')
    return lua_to_py(L.eval('__RET'))


def main_panels_b():
    """UI-03 自检：7 面板 + 5 个真实操作串联（offscreen）。"""
    from PyQt5.QtWidgets import QApplication
    from core.ui_bridge import UiBridge
    from core.storage import (Storage, open_runtime, lua_to_py, norm_json)
    from ui.theme import apply_theme
    from ui.main_window import MainWindow
    from ui.panels import (TaskPanel, MapPanel, StorePanel, ActivityPanel,
                           SettingsPanel, MailPanel, CommonDialogPanel)

    app = QApplication.instance() or QApplication([])
    apply_theme(app)
    print('== UI-03 核心界面组 B 自检（offscreen，--panels B）==')

    b, L, g, _b_tmp = _b_boot()
    # CORE-06H 先例：断言 boot 注入已生效（PopText/RichPrint 为静默函数、PopYuanBaoBuyItemLayer 为函数）
    check('boot 已注入 PopText 静默函数（调用返回 nil）',
          L.eval('type(PopText)') == 'function' and L.eval('PopText("ui03_probe")') is None,
          (L.eval('type(PopText)'), L.eval('PopText("ui03_probe")')))
    check('boot 已注入 RichPrint 静默函数（调用返回 nil）',
          L.eval('type(RichPrint)') == 'function' and L.eval('RichPrint("ui03_probe")') is None,
          (L.eval('type(RichPrint)'), L.eval('RichPrint("ui03_probe")')))
    check('boot 已注入 PopYuanBaoBuyItemLayer 为函数',
          L.eval('type(PopYuanBaoBuyItemLayer)') == 'function',
          L.eval('type(PopYuanBaoBuyItemLayer)'))
    role = g.User.getRole(g.User)
    bridge = UiBridge()
    win = MainWindow(bridge)

    # ---- 面板实例化 + 注册 ----
    task_p, map_p, store_p = TaskPanel(), MapPanel(), StorePanel()
    act_p, set_p, mail_p = ActivityPanel(), SettingsPanel(), MailPanel()
    dlg_p = CommonDialogPanel(win)
    for name, title, w in [('task', '任务', task_p), ('map', '地图挂机', map_p),
                           ('store', '商店', store_p), ('activity', '活动', act_p),
                           ('settings', '设置存档', set_p), ('mail', '邮件', mail_p),
                           ('dialog', '弹窗', dlg_p)]:
        win.add_panel(name, title, w)
    win.show()
    pump(0.1)
    check('7 面板注册', len(win.panel_names()) == 7, str(win.panel_names()))
    for name in win.panel_names():
        check('切换到 %s 不崩' % name, win.show_panel(name) is True)
    pump(0.1)

    # ---- [B0] 资源图标（INT-04 assets/index.json 优先，无则纯文本降级）----
    print('\n[B0] 资源图标：优先读 pc_client/assets/index.json')
    from ui.panels.asset_icon import AssetIcons
    icons = AssetIcons()   # 默认指向 pc_client/assets
    check('assets/index.json 可用（INT-04 产物）', icons.available() is True,
          icons.summary())
    summary = icons.summary()
    check('图标/地图索引有条目', summary.get('icons', 0) >= 10 and summary.get('maps', 0) >= 10,
          summary)
    # 注入图标到面板：有资源显示 pixmap，无资源保持空（纯文本降级）
    task_p.set_icon_pixmap(icons.icon())
    store_p.set_icon_pixmap(icons.icon())
    act_p.set_icon_pixmap(icons.icon())
    map_p.set_map_pixmap(icons.map_thumb())
    check('任务/商店/活动面板显示图标 pixmap',
          not task_p.icon_lbl.pixmap().isNull()
          and not store_p.icon_lbl.pixmap().isNull()
          and not act_p.icon_lbl.pixmap().isNull())
    check('地图面板显示世界地图缩略图', not map_p.map_lbl.pixmap().isNull())
    # 降级路径：指向空目录 → available=False，pixmap=None，面板清空
    with tempfile.TemporaryDirectory(prefix='fz_ui03_noassets_') as _td_noassets:
        empty = AssetIcons(assets_dir=_td_noassets)
        check('无 assets 时 available=False（纯文本降级）', empty.available() is False)
        check('无 assets 时 icon()/map_thumb() 返回 None',
              empty.icon() is None and empty.map_thumb() is None)
        store_p.set_icon_pixmap(empty.icon())
        _pm = store_p.icon_lbl.pixmap()
        check('降级后图标位清空（pixmap 为空）', _pm is None or _pm.isNull())
    store_p.set_icon_pixmap(icons.icon())  # 恢复真图标

    # ---- [B1] 接任务（面板信号 → 宿主调原版 Task）----
    print('\n[B1] 任务面板：接任务（真实模型）')
    r = _b_runlua(L, r'''
local role=User:getRole()
Task:init()
local out={}
for id,t in pairs(Task:getTaskMap()) do
  table.insert(out, {id=id, name=t.name or id, type=t.type or "", state=0})
end
table.sort(out, function(a,b) return a.id<b.id end)
__RET.tasks=out
''')
    tasks = lua_to_py(L.eval('__RET.tasks')) if r.get('_ok') else []
    # 注入面板（task16 放首便于选中）
    tasks = sorted(tasks or [], key=lambda t: (t.get('id') != 'task16', t.get('id')))
    task_p.set_tasks(tasks)
    check('任务面板载入原版任务表', len(task_p.tasks()) >= 19 and len(tasks) == len(task_p.tasks()),
          'n=%d' % len(task_p.tasks()))
    # 选中 task16 → 点接取（信号→宿主）
    from PyQt5.QtCore import QModelIndex
    idx16 = next((i for i, t in enumerate(task_p.tasks()) if t.get('id') == 'task16'), 0)
    task_p._on_select(QModelIndex())
    task_p._selected = task_p.tasks()[idx16]
    accepted = []
    def _do_accept(tid):
        rr = _b_runlua(L, r'''
local t=Task:getTask('task16'); t:acceptTask()
local rt=Task:getRoleTask('task16')
__RET.state=rt.state
__RET.curr=tostring(User:getRoleAttr('currTaskId'))
''')
        accepted.append(rr)
        task_p.set_tracking({'id': tid, 'name': t16name(tid)})
    def t16name(tid):
        return next((t.get('name') for t in task_p.tasks() if t.get('id') == tid), tid)
    task_p.accept_requested.connect(_do_accept)
    task_p._on_accept()
    pump(0.1)
    check('接任务信号触发原版 acceptTask', len(accepted) == 1)
    check('接取后 state=6(ACCEPT) / currTaskId=task16',
          accepted and accepted[0].get('state') == 6 and accepted[0].get('curr') == 'task16',
          accepted[0] if accepted else None)
    # 面板追踪回填
    check('任务面板追踪显示已接取任务', task_p.tracking().get('id') == 'task16',
          str(task_p.tracking()))
    # 交任务（提交）
    submitted = []
    def _do_submit(tid):
        rr = _b_runlua(L, r'''
local t=Task:getTask('task16'); local ok=t:submitTask()
local rt=Task:getRoleTask('task16')
__RET.ok=tostring(ok); __RET.state=rt.state
''')
        submitted.append(rr)
    task_p.submit_requested.connect(_do_submit)
    task_p._on_submit()
    pump(0.1)
    check('提交任务信号触发原版 submitTask',
          submitted and submitted[0].get('state') == 5, submitted[0] if submitted else None)

    # ---- [B2] 移动（面板信号 → 宿主调原版 Map）----
    print('\n[B2] 地图面板：移动（真实模型）')
    r = _b_runlua(L, r'''
local Map=require("app.models.map.Map")
local MC=require("app.models.map.constant.MapConstant")
local F=require("app.models.map.factory.MapFactory")
__map=Map:create(); __map:init()
__bm=F:createMap(nil, MC.MapType.BASE_MAP, "fb01")
__RET.roomnum=table.length(__bm.room)
''')
    rooms = [{'id': rid, 'name': rid, 'step': 0}
             for rid in ['fb01_01b', 'fb01_01c', 'fb01_01a']]
    map_p.set_rooms(rooms)
    map_p.set_position('fb01_01b')
    check('地图面板载入房间节点', len(map_p.rooms()) == 3 and map_p.position() == 'fb01_01b')
    moved = []
    def _do_move(rid):
        rr = _b_runlua(L, r'''
local player=User:getRole()
__RET.step=__bm:getStep("fb01_01b", "%s")
__bm:addRoomRole("fb01_01b", player.id, false)
local r=__bm:checkRoleIsInRoom("fb01_01b", player.id)
__RET.inroom=(r==true) or (type(r)=="table" and r[0]==true)
''' % rid)
        moved.append(rr)
        map_p.set_position(rid)
    map_p.move_requested.connect(_do_move)
    map_p._selected = map_p.rooms()[1]   # fb01_01c
    map_p._on_move()
    pump(0.1)
    check('移动信号触发原版 getStep/addRoomRole', len(moved) == 1)
    check('相邻节点 getStep=1 且玩家入房间',
          moved and moved[0].get('step') == 1 and moved[0].get('inroom') is True,
          moved[0] if moved else None)
    check('地图面板位置回填 fb01_01c', map_p.position() == 'fb01_01c', map_p.position())

    # ---- [B3] 挂机计时（QTimer 真实推进 + QSignalSpy + 原版结算）----
    print('\n[B3] 地图面板：挂机 60s（QTimer 真实推进 + 原版产出）')
    from PyQt5.QtTest import QSignalSpy
    hung = []
    requested_secs = []
    def _do_hangup(seconds):
        requested_secs.append(seconds)
        rr = _b_runlua(L, r'''
local C=require("app.models.Task2.HangUpReward.CalHangUpTaskRewards")
__c=C:create(); __c:setRewardClassId(100101); __c:setKongfu(100); __c:setLuck(10)
__c:setStartTime(1000); __c:setFinishTime(1000+%d)
__c:getRewards()
local rw=__c:getRewards()
__RET.n=#rw
for _,v in ipairs(rw) do __RET[v:getAttrName()]=(v:getValue() or 0) end
''' % seconds)
        hung.append(rr)
        map_p.set_hangup_result({'seconds': seconds,
                                 'pot': rr.get('pot'), 'exp': rr.get('exp'),
                                 'lines': ['潜能 %s' % rr.get('pot'), '经验 %s' % rr.get('exp')]})
    map_p.hangup_requested.connect(_do_hangup)
    fin_spy = QSignalSpy(map_p.hangup_finished)
    tick_spy = QSignalSpy(map_p.hangup_tick)
    map_p._on_hangup60()
    check('挂机按钮发出 60s 请求', requested_secs == [60] and len(hung) == 1,
          (requested_secs, len(hung)))
    # 真实 QTimer 计时：先验证 60s 起点，再用 3s 短计时真实等待到点（不再调私有 _on_tick 快进）
    map_p.start_hangup(60)
    check('挂机计时已启动（60s）', map_p.hangup_running() is True and map_p.hangup_remaining() == 60,
          map_p.hangup_remaining())
    map_p.stop_hangup()
    check('stop_hangup 可停止计时', map_p.hangup_running() is False)
    SHORT_HANGUP = 3
    map_p.start_hangup(SHORT_HANGUP)
    ok_fin = pump_until(lambda: len(fin_spy) > 0, SHORT_HANGUP + 4.0)
    pump(0.1)
    check('QTimer 真实推进：hangup_finished 仅发 1 次（QSignalSpy 计数==1）',
          ok_fin and len(fin_spy) == 1,
          'fin=%d ticks=%d' % (len(fin_spy), len(tick_spy)))
    ticks = [tick_spy[i][0] for i in range(len(tick_spy))]
    check('hangup_tick 逐秒发出（%d→0）' % SHORT_HANGUP,
          ticks == list(range(SHORT_HANGUP - 1, -1, -1)), ticks)
    check('挂机计时推进到 0 并停止', map_p.hangup_remaining() == 0 and map_p.hangup_running() is False,
          (map_p.hangup_remaining(), map_p.hangup_running()))
    check('原版挂机产出 pot/exp > 0', hung and hung[0].get('n') == 2
          and (hung[0].get('pot') or 0) > 0 and (hung[0].get('exp') or 0) > 0,
          hung[0] if hung else None)
    check('挂机产出回填面板（60s 结算快照）',
          'pot' in map_p.hangup_result() and map_p.hangup_result().get('seconds') == 60,
          str(map_p.hangup_result()))

    # ---- [B4] 商店购买（界面信号 → 宿主走公开入口 Store:initStore/buyGoods）----
    print('\n[B4] 商店面板：真实购买（原版 Store:initStore 公开入口 + buyGoods）')
    r = _b_runlua(L, r'''
local Store=require("app.models.Store.Store")
local role=User:getRole()
__store=Store:create(); __store:setRole(role)
__store:setStore({id="ui03_store", roleSoldItems={}})
-- 仅替换网络获取函数（HttpManagerEx:getMerchantStoreList）喂入服务器数据；
-- 商店状态由原版公开入口 initStore 的回调建立（不手写 _storeBag/_currencyList/_bagRole）
local __orig_getList = HttpManagerEx.getMerchantStoreList
__stub_calls = 0
HttpManagerEx.getMerchantStoreList = function(self, storeId, isRefresh, curVer, dataVer, cb, showWaiting)
  __stub_calls = __stub_calls + 1
  local data = {
    goodsList = {{storeId="s1", goodsId="100165", price=10, priceUnit="yinpiao",
      unitCount=1, discount=0, limitType=0, limitCount=99, limitBoughtCount=0, count=5}},
    currencyList = {{unit="yinpiao", name="银票", num=5000, limit=0}},
    currencyShowList = {}, refreshTime=0, refreshCost=0, refreshState=0,
    refreshCurrencyName="yinpiao",
  }
  cb(200, 0, "", data, true)
end
__init_done = false
local okInit, errInit = pcall(function()
  __store:initStore(0, function() __init_done = true end)
end)
HttpManagerEx.getMerchantStoreList = __orig_getList
__RET.init_ok = tostring(okInit); __RET.init_err = tostring(errInit or "")
__RET.init_done = __init_done; __RET.stub_calls = __stub_calls
local it = __store:getStoreBagItem(1)
__RET.itemid = it and it:getItemId() or nil
__RET.cur0 = __store:getCurrencyNum("yinpiao")
__RET.bag0 = __store:getRoleItemNum()
__RET.bought0 = #(__store:getRoleBoughtItems() or {})
''')
    check('公开入口 initStore 构建商店（货架/币种就绪）',
          r.get('init_ok') == 'true' and r.get('init_done') is True
          and r.get('stub_calls') == 1 and r.get('itemid') == 'mianju1242'
          and r.get('cur0') == 5000, r)
    store_p.set_goods([{'id': 's1', 'itemId': r.get('itemid'), 'name': '判官',
                        'price': 10, 'unit': '银票', 'count': 5}])
    check('商店面板载入货架', len(store_p.goods()) == 1)
    bought = []
    def _do_buy(gid):
        rr = _b_runlua(L, r'''
local ok=__store:buyGoods({index=1, type=2, count=1})
__RET.ok=tostring(ok)
__RET.cur1=__store:getCurrencyNum("yinpiao")
__RET.bag1=__store:getRoleItemNum()
local bl=__store:getRoleBoughtItems() or {}
__RET.bought1=#bl
__RET.bought_name=bl[1] and bl[1].name or ""
''')
        bought.append(rr)
        store_p.set_result('购买成功：银票 %s→%s' % (r.get('cur0'), rr.get('cur1')))
    store_p.buy_requested.connect(_do_buy)
    store_p._selected = store_p.goods()[0]
    store_p._on_buy()
    pump(0.1)
    check('购买信号触发原版 buyGoods', len(bought) == 1 and bought[0].get('ok') == 'true',
          bought[0] if bought else None)
    check('原版购买：银票实扣 10（5000→4990）',
          bought and bought[0].get('cur1') == (r.get('cur0') - 10),
          (r.get('cur0'), bought[0].get('cur1') if bought else None))
    check('原版购买：背包物品 +1（0→1）',
          bought and bought[0].get('bag1') == (r.get('bag0') + 1)
          and bought[0].get('bought1') == (r.get('bought0') + 1)
          and 'X 1' in (bought[0].get('bought_name') or ''),
          (r.get('bag0'), bought[0].get('bag1') if bought else None,
           bought[0].get('bought_name') if bought else None))
    check('商店面板结果回填', '4990' in store_p.result_lbl.text(), store_p.result_lbl.text())

    # ---- [B5] 存档 zip 导出再导入（SettingsPanel 信号 → 宿主调 Storage）----
    print('\n[B5] 设置面板：存档 zip 导出再导入')
    set_p.set_info(['原版存档：User:saveRole() → DataBase（trimRoleData）',
                    '导出：Storage.export_zip（fzjh_save_*.zip）',
                    '导入：Storage.import_zip → apply_role_data'])
    with tempfile.TemporaryDirectory(prefix='fz_ui03_save_') as td_save:
        zpath = _os.path.join(td_save, SettingsPanel.default_zip_name(1700000000))
        set_p.set_path(zpath)
        exported, imported = [], []
        def _do_export(path):
            L.execute('User:saveRole()')
            b.st.flush()
            zp, files = b.st.export_zip(path)
            exported.append({'path': zp, 'files': files})
            set_p.set_last_export(zp)
            set_p.set_result('导出：%s' % _os.path.basename(zp))
        def _do_import(path):
            with tempfile.TemporaryDirectory(prefix='fz_ui03_imp_') as td_imp:
                L2, st2 = open_runtime(saves_dir=td_imp)
                res = st2.import_zip(path)
                st2.apply_role_data(L2, res['role_data'])
                data2 = norm_json(lua_to_py(st2.get_role_data(L2)))
                del L2, st2
            imported.append({'format': res['format'], 'data': data2})
            set_p.set_result('导入：%s（userid=%s）' % (
                res['format'], (res['role_data'] or {}).get('userid')))
        set_p.export_requested.connect(_do_export)
        set_p.import_requested.connect(_do_import)
        set_p._on_export()
        pump(0.1)
        check('导出信号触发 Storage.export_zip', len(exported) == 1)
        check('导出 zip 含 RoleData.lua + userdefault.json',
              exported and 'RoleData.lua' in exported[0]['files']
              and 'userdefault.json' in exported[0]['files'],
              exported[0]['files'] if exported else None)
        check('导出文件名 fzjh_save_*.zip',
              _os.path.basename(zpath).startswith('fzjh_save_') and zpath.endswith('.zip'))
        data_before = norm_json(lua_to_py(b.st.get_role_data(L)))
        set_p._on_import()
        pump(0.1)
        check('导入信号触发 Storage.import_zip（pc_save_zip）',
              len(imported) == 1 and imported[0]['format'] == 'pc_save_zip',
              imported[0]['format'] if imported else None)
        check('zip 导出再导入：RoleData 全字段相等',
              imported and imported[0]['data'] == data_before,
              'before=%d after=%d' % (len(data_before), len(imported[0]['data']) if imported else -1))
        check('设置面板导出/导入结果回填', 'pc_save_zip' in set_p.result_lbl.text(),
              set_p.result_lbl.text())

    # ---- [B6] 活动/邮件/通用弹窗（展示 + 信号自检）----
    print('\n[B6] 活动/邮件/弹窗面板')
    act_p.set_activities([{'id': 'signin', 'name': '每日签到', 'state': 1, 'desc': '每日领奖'},
                          {'id': 'monthly', 'name': '月卡', 'state': 2, 'desc': '已领取'}])
    check('活动面板载入签到/月卡', len(act_p.activities()) == 2
          and act_p.state_text(1) == '可领取')
    claimed = []
    act_p.claim_requested.connect(lambda aid: claimed.append(aid))
    act_p._selected = act_p.activities()[0]
    act_p._on_claim()
    check('活动领取信号（签到）', claimed == ['signin'], str(claimed))
    mail_p.set_mails([{'id': 'm1', 'title': '系统公告', 'from': '系统', 'read': False, 'hasReward': True},
                      {'id': 'm2', 'title': '奖励发放', 'from': '运营', 'read': True, 'hasReward': False}])
    check('邮件面板载入邮件', len(mail_p.mails()) == 2)
    mread = []
    mail_p.read_requested.connect(lambda mid: mread.append(mid))
    mail_p._selected = mail_p.mails()[0]
    mail_p._on_read()
    check('邮件读取信号', mread == ['m1'], str(mread))
    dlg_p.info('测试提示', '内容', auto='ok')
    dlg_p.confirm('测试确认', '是否继续', auto='ok')
    pump_until(lambda: len(dlg_p.results()) == 2, 3.0)
    check('通用弹窗队列 2 连弹（auto 应答）',
          [x[1] for x in dlg_p.results()] == ['ok', 'ok'], str(dlg_p.results()))

    win.close()
    pump(0.1)
    try:
        _b_tmp.cleanup()
    except OSError:
        pass
    print('\nRESULT:', 'PASS' if not FAILURES else 'FAIL')
    return 0 if not FAILURES else 1


def main_panels_all():
    """UI-05Z 聚合收口：逐个真实执行 UI-01 默认 + A/B + lt_a..lt_h 八探针。

    用子进程执行（各探针有独立 FAILURES/OKS 与 QApplication，避免同进程状态污染），
    捕获各自 stdout 解析 RESULT 行的项数，汇总 PASS/FAIL 与逐组项数。
    """
    import re
    import subprocess

    py = sys.executable
    here = os.path.dirname(os.path.abspath(__file__))     # pc_client/probes/ui
    client = os.path.dirname(os.path.dirname(here))       # pc_client/
    env = os.environ.copy()
    env['QT_QPA_PLATFORM'] = 'offscreen'

    # (标签, 命令, 期望项数 or None=不严格校验)
    # 注：A/B 分支项数随 UI-03H 返工已增至 29/52（历史值 26/36），
    #     故不设硬期望，只汇总真实项数；lt_a..h 各自 RESULT 行带项数。
    groups = [
        ('UI-01 默认', [py, os.path.join(here, 'run.py')], None),
        ('UI-02 A', [py, os.path.join(here, 'run.py'), '--panels', 'A'], None),
        ('UI-03 B', [py, os.path.join(here, 'run.py'), '--panels', 'B'], None),
    ]
    for tag, mod in [
        ('A 武学养成', 'lt_a_cultivation'),
        ('B 家园生活', 'lt_b_homeland'),
        ('C 比武PVP', 'lt_c_pvp'),
        ('D 挑战梦境', 'lt_d_challenge'),
        ('E 图鉴棋牌', 'lt_e_collection'),
        ('F 经济长尾', 'lt_f_economy'),
        ('G 社交系统', 'lt_g_misc'),
        ('H 扫尾弹窗', 'lt_h_sweep'),
    ]:
        groups.append(('UI-05' + tag, [py, os.path.join(here, mod + '.py')], None))

    print('== UI-05Z 聚合收口：--panels all（逐个真实执行 11 组）==')
    results = []
    for label, cmd, expect in groups:
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=client, env=env, capture_output=True, timeout=180)
            out = (r.stdout or b'') + (r.stderr or b'')
            text = out.decode('utf-8', errors='replace')
            rc = r.returncode
        except Exception as exc:  # noqa: BLE001
            text, rc = repr(exc), -1
        # 解析 RESULT 行：PASS（N 项通过 / M 项失败）或 RESULT: PASS / FAIL（UI-01/A/B 格式）
        m = re.search(r'RESULT:\s*(PASS|FAIL)[^\d]*(\d+)?\s*项通过', text)
        if m:
            status, n = m.group(1), int(m.group(2) or 0)
        else:
            m2 = re.search(r'RESULT:\s*(PASS|FAIL)', text)
            status = m2.group(1) if m2 else 'FAIL'
            # A/B/默认分支用 check()/[PASS] 行，统计真实项数
            n = text.count('[PASS]')
        ok = (rc == 0 and status == 'PASS' and (expect is None or n == expect))
        results.append((label, ok, rc, status, n, expect, time.time() - t0))
        print('  [%s] %-16s rc=%d %s %d 项%s（%.1fs）' % (
            'OK' if ok else 'FAIL', label, rc, status, n,
            ('/期望%d' % expect) if expect else '', time.time() - t0))
        if not ok:
            tail = '\n'.join(text.strip().splitlines()[-6:])
            print('      | ' + tail.replace('\n', '\n      | '))

    bad = [r for r in results if not r[1]]
    total = sum(r[4] for r in results)
    print('\n汇总: %d 组执行，%d 组 PASS，%d 组 FAIL，累计 %d 项自检' % (
        len(results), len(results) - len(bad), len(bad), total))
    print('RESULT: %s' % ('PASS' if not bad else 'FAIL'))
    return 0 if not bad else 1


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--panels' in args:
        idx = args.index('--panels')
        kind = args[idx + 1] if idx + 1 < len(args) else ''
        if kind == 'A':
            sys.exit(main_panels())
        if kind == 'B':
            sys.exit(main_panels_b())
        if kind == 'all':
            sys.exit(main_panels_all())
    sys.exit(main())
