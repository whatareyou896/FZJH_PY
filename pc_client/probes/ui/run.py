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


if __name__ == '__main__':
    sys.exit(main())
