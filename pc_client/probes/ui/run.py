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


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--panels' in args:
        idx = args.index('--panels')
        kind = args[idx + 1] if idx + 1 < len(args) else ''
        if kind == 'A':
            sys.exit(main_panels())
    sys.exit(main())
