# -*- coding: utf-8 -*-
"""pc_client/probes/ui/fight_demo.py —— UI-04 战斗演出自检（offscreen）

验收（任务卡）：
  * 3 场战斗不崩（后台线程跑逻辑，快照经 UiBridge 主线程派发）
  * 演出不阻塞逻辑（后台线程能推进到结算，主线程 UI 持续响应）
  * 1x/2x/自动/跳过；跳过路径直接出结算
用法：D:/software/python/python pc_client/probes/ui/fight_demo.py
"""
import os
import sys
import threading
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

_HERE = os.path.dirname(os.path.abspath(__file__))
_PC = os.path.dirname(os.path.dirname(_HERE))  # pc_client/
_PROBES_DIR = os.path.dirname(_HERE).replace('\\', '/')  # pc_client/probes/
sys.path.insert(0, _PC)

from PyQt5.QtWidgets import QApplication  # noqa: E402

FAILURES = []


def check(name, cond, detail=''):
    print('  [%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                           (' | %s' % detail) if detail and not cond else ''))
    if not cond:
        FAILURES.append(name)
    return bool(cond)


def pump(seconds):
    deadline = time.time() + seconds
    while time.time() < deadline:
        QApplication.processEvents()
        time.sleep(0.005)
    QApplication.processEvents()


def run_battle_in_thread(bridge, on_frame, seed=42, max_frames=6000):
    """后台线程跑 MOD-06 runner；每帧快照经 bridge.post 派发主线程。"""
    outcome = {}

    def worker():
        try:
            from role_host import RoleHost
            host = RoleHost()
            L = host.L
            L.execute('local LS=require("app.models.LogSystem.LogSystem"); LS.enabled=false')
            L.execute('package.path = package.path .. ";" .. %r' % (_PROBES_DIR + '/?.lua'))
            role = host.create_role().role
            L.globals()._pc_role = role
            L.execute('''
__HF = require("fight.headless_fight")
__h = __HF:newRun(_pc_role, %d)
''' % seed)
            # 每帧把快照 post 到主线程（纯 Python dict，不碰 Lua 跨线程）
            HF_run = None
            frames = 0
            done = False
            while frames < max_frames and not done:
                L.execute('''
__h.updater:step()
__snap = __HF:snapshot(__h)
__done = __h.updater:isFinish()
__ev = __h.sink.eventCount
''')
                players = []
                raw = L.execute('''
local out={}
for _,v in ipairs(__snap) do
  table.insert(out, tostring(v.id).."|"..tostring(v.name).."|"..tostring(v.qi or 0).."|"
    ..tostring(v.qiMax or 0).."|"..tostring(v.neili or 0).."|"..tostring(v.neiliMax or 0))
end
return table.concat(out,";")
''') or ''
                for entry in str(raw).split(';'):
                    if not entry:
                        continue
                    eid, name, qi, qimax, ne, nemax = entry.split('|', 5)
                    players.append({'id': eid, 'name': name, 'qi': float(qi), 'qiMax': float(qimax),
                                    'neili': float(ne), 'neiliMax': float(nemax)})
                snap = {'frame': frames + 1, 'players': players,
                        'actionText': '交手中…', 'eventCount': int(L.eval('__ev')),
                        'done': bool(L.eval('__done'))}
                bridge.post(on_frame, snap)   # 跨线程 → Qt 主线程
                frames += 1
                done = bool(snap['done'])
            # 结算
            res = {'frame': frames, 'result': str(L.eval('__HF:resultText(__h)')),
                   'playersStatus': [], 'done': True}
            bridge.post(on_frame, {'done': True, 'result': res['result'], 'frame': frames})
            outcome['frames'] = frames
            outcome['result'] = res['result']
            outcome['ok'] = True
        except Exception as e:
            import traceback
            traceback.print_exc()
            outcome['ok'] = False
            outcome['error'] = str(e)

    t = threading.Thread(target=worker, name='ui04-fight-worker')
    t.start()
    return t, outcome


def main():
    app = QApplication([])
    from core.ui_bridge import UiBridge
    from ui.fight_view import FightView, FighterCard
    from ui.fight_panel import FightPanel, ResultDialog

    print('== UI-04 战斗演出自检（offscreen）==')

    # ---- [1] 视图基础 ----
    print('\n[1] FightView 控件与节奏')
    view = FightView()
    check('两张角色卡', view.cards.count() == 2, str(view.cards.count()))
    card = view.cards.itemAt(0).widget()
    card.update_snapshot({'id': 'p1', 'name': '侠客', 'qi': 60, 'qiMax': 100,
                          'neili': 30, 'neiliMax': 60, 'floatText': '-5'})
    check('血条百分比 60%', card.qi_pct() == 60, str(card.qi_pct()))
    check('角色名显示', card.name() == '侠客', card.name())
    view.push_snapshot({'frame': 1, 'players': [{'id': 'p1', 'name': '侠客', 'qi': 50, 'qiMax': 100, 'neili': 30, 'neiliMax': 60}], 'eventCount': 3})
    pump(0.25)
    check('QTimer 消费快照', view.shown_frames() >= 1, str(view.shown_frames()))

    # ---- [2] 1x/2x/自动 ----
    print('\n[2] 速度/自动切换')
    view.set_speed(2)
    check('2x 生效', view.speed() == 2)
    view.set_speed(1)
    check('1x 生效', view.speed() == 1)
    view.toggle_auto()
    check('自动开', view.is_auto() is True)
    view.toggle_auto()
    check('自动关', view.is_auto() is False)

    # ---- [3] 跳过路径：直接出结算 ----
    print('\n[3] 跳过路径直接出结算')
    panel = FightPanel()
    results = []
    panel.result_shown.connect(lambda r: results.append(r))
    for i in range(1, 6):
        panel.on_snapshot({'frame': i, 'players': [{'id': 'p1', 'name': '侠客', 'qi': 100 - i, 'qiMax': 100, 'neili': 50, 'neiliMax': 60}], 'eventCount': i})
    panel.on_result({'result': 'WIN', 'frame': 5, 'playersStatus': [{'uid': 'p1', 'qi': 95, 'qiMax': 100, 'neili': 50}]})
    panel.skip()
    pump(0.1)
    check('跳过触发结算信号', len(results) == 1, str(results))
    check('结算弹窗出现（自绘 QDialog）', panel.dialog() is not None and panel.dialog().isVisible())
    check('结算为 WIN', results and results[0].get('result') == 'WIN', str(results))

    # ---- [4] 后台线程跑 3 场，UI 不阻塞 ----
    print('\n[4] 3 场战斗（后台线程 + UiBridge 派发）')
    for idx in range(3):
        bridge = UiBridge()
        panel3 = FightPanel()
        got = []
        panel3.result_shown.connect(lambda r: got.append(r))
        # 演出视图收到快照；帧数过多时按存活检查即可（不逐帧展示完）
        dispatch_tids = []
        dan_main = threading.get_ident()

        def feed(snap, p=panel3):
            dispatch_tids.append(threading.get_ident())  # 应在主线程派发
            p.on_snapshot(snap)

        t, outcome = run_battle_in_thread(bridge, feed, seed=42 + idx)
        # 主线程持续 pump，等待后台线程结果
        deadline = time.time() + 120
        while t.is_alive() and time.time() < deadline:
            pump(0.02)
        t.join(timeout=1)
        pump(0.3)
        check('第%d场后台战斗完成' % (idx + 1), outcome.get('ok') is True,
              outcome.get('error', ''))
        check('第%d场快照经 ui_bridge 主线程派发' % (idx + 1),
              bool(dispatch_tids) and set(dispatch_tids) == {dan_main},
              str(set(dispatch_tids)))
        check('第%d场有结算帧' % (idx + 1), panel3.view().has_result() is True)
        # 跳过：直接出结算
        panel3.skip()
        pump(0.1)
        check('第%d场跳过出结算' % (idx + 1), len(got) >= 1, str(got[:1]))
        bridge.shutdown(timeout=1.0)
        panel3.close()

    # ---- [5] 无残留线程 ----
    leaks = [t for t in threading.enumerate()
             if t is not threading.main_thread() and t.is_alive() and not t.daemon]
    check('无非守护残留线程', not leaks, str(leaks))

    print('\nRESULT:', 'PASS' if not FAILURES else 'FAIL')
    return 0 if not FAILURES else 1


if __name__ == '__main__':
    sys.exit(main())
