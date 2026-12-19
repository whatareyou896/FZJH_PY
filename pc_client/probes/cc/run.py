# -*- coding: utf-8 -*-
"""pc_client/probes/cc/run.py —— CORE-02 自检：cc.* 无头桩 / 调度器 / 哑对象 / 静默开关

测什么（退出码 0 = 全过）：
  1. 调度器（Lua 闭包 + Python 回调）
     - 每帧任务 60 tick = 60 次
     - interval=0.1、repeat_n=9 → 恰好 10 次后自动移除
     - interval=0.1 无限任务 1 秒触发 10 次（delay=0 时首触发等一个 interval，cocos 语义），cancel 后不再触发
     - cc.Director:getInstance():getScheduler():scheduleScriptFunc / unscheduleScriptEntry
     - node:onUpdate / node:delayFunc（Node 层真实 tick）
  2. 哑对象树：addChild/getChildren/getChildByTag/getParent/removeChild + setter/getter
  3. 静默开关 + 监听收集：Layer:create() 可挂监听不抛错；registerScriptHandler / addClickEventListener 记账
  4. 常量/数学：cc.p* / size / rect / c3b / 对齐枚举 / KeyCode / ccui 常量 / display / Director
  5. 未知 cc 符号自动 stub：不抛错、可比较
  6. 抽样 30 个 app.models.* require 不报错（每模块独立运行时；≥28/30 通过，失败项列出归因）

用法：
  D:/software/python/python pc_client/probes/cc/run.py
  D:/software/python/python pc_client/probes/cc/run.py --full     # 额外跑全量 846 models 统计（约 40s）
"""
from __future__ import annotations

import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(os.path.dirname(HERE))
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

from core.loader import create_runtime, DEFAULT_ASSETS  # noqa: E402
from core.cc_runtime import CCRuntime  # noqa: E402

FAILS = []
OKS = [0]


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


def test_scheduler():
    sec('1. 调度器 tick')
    L = create_runtime()
    cc = CCRuntime(L)
    g = L.globals()
    run = L.execute
    ev = L.eval

    # 1.1 每帧任务
    run('ctr_every = 0')
    sched = ev('cc.Director:getInstance():getScheduler()')
    h = sched['scheduleScriptFunc'](sched, ev('function(dt) ctr_every = ctr_every + 1 end'), 0, False)
    cc.step(60, 1 / 60)
    chk('每帧任务 60 tick 触发 60 次', g.ctr_every == 60, 'got %s' % g.ctr_every)
    chk('scheduleScriptFunc 返回句柄', h is not None)
    sched['unscheduleScriptEntry'](sched, h)
    cc.step(10)
    chk('unscheduleScriptEntry 后不再触发', g.ctr_every == 60, 'got %s' % g.ctr_every)

    # 1.2 interval=0.1, repeat_n=9 → 恰好 10 次（cocos 语义：repeat = 首次之后重复次数）
    run('ctr_rep = 0')
    ev('_PC_CC.schedule(function(dt) ctr_rep = ctr_rep + 1 end, 0.1, 9, 0, "script")')
    cc.run_for(3.0)   # 远超 10 次所需时间
    chk('interval=0.1 repeat=9 恰好触发 10 次', g.ctr_rep == 10, 'got %s' % g.ctr_rep)
    chk('有限次任务完成后自动移除', cc.pending() == 0, 'pending=%s' % cc.pending())

    # 1.3 无限 interval=0.1：1 秒触发 10 次（0.1,0.2,...,1.0），取消后停止
    run('ctr_inf = 0')
    h3 = ev('_PC_CC.schedule(function(dt) ctr_inf = ctr_inf + 1 end, 0.1, -1, 0, "script")')
    cc.run_for(1.0)
    n1 = g.ctr_inf
    chk('无限 interval=0.1 一秒触发 10 次（0.1..1.0）', n1 == 10, 'got %s' % n1)
    cc.cancel(h3)
    cc.run_for(1.0)
    chk('cancel 后不再触发', g.ctr_inf == n1, 'got %s' % g.ctr_inf)

    # 1.4 Python 回调
    cnt = [0]
    hp = cc.schedule(lambda dt: cnt.__setitem__(0, cnt[0] + 1), interval=0.25)
    cc.run_for(1.0)
    cc.cancel(hp)
    chk('Python 回调 interval=0.25 一秒触发 4 次（.25/.5/.75/1.0）', cnt[0] == 4, 'got %s' % cnt[0])

    # 1.5 scheduleScriptFunc 自取消（原版 app/controllers/scheduler.lua 的用法形态）
    run('''
        local s = cc.Director:getInstance():getScheduler()
        perf_done = 0
        local hh
        hh = s:scheduleScriptFunc(function()
            perf_done = perf_done + 1
            s:unscheduleScriptEntry(hh)
        end, 0.5, false)
        perf_handle_ok = (hh ~= nil)
    ''')
    chk('scheduleScriptFunc 句柄非空', g.perf_handle_ok is True)
    cc.run_for(0.45)
    chk('0.45s 时尚未触发', g.perf_done == 0, 'got %s' % g.perf_done)
    cc.run_for(0.1)
    chk('0.55s 时触发一次并自取消', g.perf_done == 1, 'got %s' % g.perf_done)
    cc.run_for(1.0)
    chk('自取消后不再触发', g.perf_done == 1, 'got %s' % g.perf_done)

    # 1.6 Node:onUpdate（NodeEx 的 schedule 依赖它）
    run('upd = 0; n = cc.Node:create(); n:onUpdate(function(dt) upd = upd + 1 end)')
    cc.step(30)
    chk('node:onUpdate 30 tick 触发 30 次', g.upd == 30, 'got %s' % g.upd)
    run('n:unscheduleUpdate()')
    cc.step(10)
    chk('node:unscheduleUpdate 后停止', g.upd == 30, 'got %s' % g.upd)

    # 1.7 node:delayFunc 一次性延时
    run('dly = 0; n2 = cc.Node:create(); n2:delayFunc(0.2, function() dly = 1 end)')
    cc.run_for(0.15)
    chk('delayFunc 0.15s 未到点', g.dly == 0, 'got %s' % g.dly)
    cc.run_for(0.1)
    chk('delayFunc 0.25s 已触发', g.dly == 1, 'got %s' % g.dly)
    chk('一次性任务后 pending=0', cc.pending() == 0, 'pending=%s' % cc.pending())


def test_tree_and_silent():
    sec('2/3. 哑对象树 + 静默开关 + 监听收集')
    L = create_runtime()
    cc = CCRuntime(L)
    run = L.execute
    ev = L.eval

    run('''
        node = cc.Node:create()
        child = cc.Sprite:create("hero.png")
        node:addChild(child, 2, 77)
        other = ccui.Button:create("btn.png")
        node:addChild(other)
    ''')
    chk('addChild 不抛错', True)
    chk('getChildren 数量 = 2', ev('#node:getChildren()') == 2, str(ev('#node:getChildren()')))
    chk('getChildByTag(77) == child', bool(ev('node:getChildByTag(77) == child')))
    chk('child:getParent() == node', bool(ev('child:getParent() == node')))
    chk('getChildrenCount == 2', ev('node:getChildrenCount()') == 2)
    run('node:removeChild(child, true)')
    chk('removeChild 后数量 = 1', ev('#node:getChildren()') == 1)

    # 位置/尺寸/颜色等 getter 真实反映 setter
    run('n3 = cc.Layer:create(); n3:setPosition(12, 34); n3:setContentSize(100, 50); n3:setScale(2); n3:setVisible(false); n3:setTag(9)')
    chk('setPosition/getPosition', bool(ev('n3:getPositionX() == 12 and n3:getPositionY() == 34')))
    chk('setContentSize/getContentSize', bool(ev('n3:getContentSize().width == 100 and n3:getContentSize().height == 50')))
    chk('setScale/getScale', bool(ev('n3:getScale() == 2')))
    chk('setVisible/isVisible', bool(ev('n3:isVisible() == false')))
    chk('setTag/getTag', bool(ev('n3:getTag() == 9')))

    # 静默开关：Layer:create() 可挂监听且不抛错
    cc.reset_listeners()
    r = run('''
        local ok, err = pcall(function()
            local layer = cc.Layer:create()
            layer:registerScriptHandler(function(event) end, "handler1")
            layer:registerScriptKeypadHandler(function(event) end, "handler2")
            local btn = ccui.Button:create("a.png")
            btn:addTouchEventListener(function(sender, eventType) end)
            btn:addClickEventListener(function(sender) end)
            btn:setTitleText("开始游戏"):setTitleFontSize(30):setTitleColor(cc.c3b(255, 255, 0))
            local img = ccui.ImageView:create("b.png"):setScale(0.5):setPosition(1, 2)
            local lb = cc.Label:create():setString("hello"):setSystemFontSize(24)
        end)
        return ok, err
    ''')
    ok, err = r if isinstance(r, tuple) else (r, None)
    chk('静默模式 Layer:create() + 挂监听不抛错', bool(ok), str(err))
    lsn = cc.listeners()
    chk('监听收集到 4 条（scriptHandler/keypad/touch/click）', len(lsn) == 4, 'got %d: %s' % (len(lsn), lsn))
    chk('监听记录含节点类型与事件名', len(lsn) >= 4 and lsn[0]['node'] == 'cc.Layer' and lsn[0]['event'] == 'handler1'
        and lsn[0]['has_fn'] is True and lsn[2]['event'] == 'touch', str(lsn))

    # 静默开关切换：silent=False 时记录带 silent=False；恢复 True
    chk('默认静默 = True', cc.silent() is True)
    cc.silent(False)
    run('local l = cc.Layer:create(); l:registerScriptHandler(function() end, "off_mode")')
    off = cc.listeners()[-1]
    chk('silent=False 时监听记录 silent=False', off['silent'] is False, str(off))
    cc.silent(True)
    run('local l = cc.Layer:create(); l:registerScriptHandler(function() end, "on_mode")')
    on = cc.listeners()[-1]
    chk('silent=True 恢复后记录 silent=True', on['silent'] is True, str(on))

    # 未知符号自动 stub
    r = run('''
        local ok = pcall(function()
            local x = cc.NewUnknownClass:create("arg", 2)
            local y = cc.SomethingController:getInstance():doSomething(1, 2, 3)
            local a = cc.SOME_UNKNOWN_ENUM
            local b = cc.SOME_UNKNOWN_ENUM
            assert(a == b)
            local w = ccui.NewWidget:create()
            local ns = ccexp.SomeHelper:create()
        end)
        return ok
    ''')
    chk('未知 cc/ccui/ccexp 符号自动 stub 不出错', bool(r))
    chk('cc.exports == _G', bool(ev('cc.exports == _G')))


def test_constants():
    sec('4. 常量 / 数学 / Director')
    L = create_runtime()
    ev = L.eval
    run = L.execute
    cases = [
        'cc.pAdd(cc.p(3,4), cc.p(1,2)).x == 4',
        'cc.pGetLength(cc.p(3,4)) == 5',
        'cc.pDistance(cc.p(0,0), cc.p(0,5)) == 5',
        'cc.pDot(cc.p(1,2), cc.p(3,4)) == 11',
        'cc.size(10,20).height == 20',
        'cc.rect(1,2,3,4).width == 3',
        'cc.rectContainsPoint(cc.rect(0,0,10,10), cc.p(5,5))',
        'cc.rectIntersectsRect(cc.rect(0,0,10,10), cc.rect(5,5,10,10))',
        'cc.c3b(1,2,3).g == 2',
        'cc.c4b(1,2,3,4).a == 4',
        'cc.TEXT_ALIGNMENT_CENTER == 1',
        'cc.VERTICAL_TEXT_ALIGNMENT_CENTER == 1',
        'cc.KeyCode.KEY_Q ~= nil and cc.KeyCode.KEY_Q == cc.KeyCode.KEY_Q',
        'cc.Handler.EVENT_KEYBOARD_PRESSED ~= nil',
        'ccui.TouchEventType.ENDED == 2',
        'ccui.TextType.CENTER == 1',
        'cc.Director:getInstance():getWinSize().width == 1080',
        'display.cx == 540 and display.width == 1080',
        'cc.Director:getInstance():getRunningScene() ~= nil',
        'cc.Sequence:create(cc.DelayTime:create(0.5), cc.CallFunc:create(function() end)) ~= nil',
    ]
    bad = []
    for expr in cases:
        try:
            got = bool(ev(expr))
        except Exception as e:  # noqa: BLE001
            got = False
            print('     err %s: %s' % (expr, e))
        if not got:
            bad.append(expr)
    chk('常量/数学 20 项断言全过', not bad, '失败: %s' % bad)

    # Director 常用调用 + replaceScene
    r = run('''
        local ok = pcall(function()
            local d = cc.Director:getInstance()
            scene = cc.Scene:create()
            d:replaceScene(scene)
            scene:addChild(cc.Layer:create())
            d:setAnimationInterval(1/60)
            local _ = d:getAnimationInterval()
            local _ = d:getVisibleSize()
            local _ = d:getOpenGLView()
            local _ = d:getEventDispatcher()
            local _ = d:getTextureCache()
            d:setDisplayStats(false)
        end)
        return ok
    ''')
    chk('Director 场景/窗口/事件/纹理缓存常用调用不抛错', bool(r))
    chk('replaceScene 后 getRunningScene 为 scene', bool(ev('cc.Director:getInstance():getRunningScene() == scene')))
    # getAnimationInterval 反映 setAnimationInterval（NodeEx 防变速依赖它）
    run('cc.Director:getInstance():setAnimationInterval(1/30)')
    chk('getAnimationInterval 反映 setter', bool(ev('math.abs(cc.Director:getInstance():getAnimationInterval() - 1/30) < 1e-9')))


def _all_mods():
    assets = DEFAULT_ASSETS.replace('\\', '/')
    src = os.path.join(assets, 'src')
    mods = []
    for dp, _, fn in os.walk(os.path.join(src, 'app', 'models')):
        for f in fn:
            if f.endswith('.lua'):
                mods.append(os.path.relpath(os.path.join(dp, f), src)[:-4].replace(os.sep, '.'))
    mods.sort()
    return mods


def test_models(full=False):
    sec('5. 抽样 require（每模块独立运行时）')
    mods = _all_mods()
    random.seed(7)
    sample = random.sample(mods, 30)
    ok = 0
    errs = Counter()
    for m in sample:
        L = create_runtime()
        try:
            L.globals().require(m)
            ok += 1
        except Exception as e:  # noqa: BLE001
            errs[str(e).split('\n')[0][:140]] += 1
    print('  抽样 30 个 app.models.* → 通过 %d/30' % ok)
    for msg, c in errs.most_common(6):
        print('    [非 cc 层缺口] %dx %s' % (c, msg))
    chk('抽样 30 个 models require ≥28 通过', ok >= 28, '%d/30' % ok)

    if full:
        t0 = time.time()
        ok_all = 0
        c_all = Counter()
        for m in mods:
            L = create_runtime()
            try:
                L.globals().require(m)
                ok_all += 1
            except Exception as e:  # noqa: BLE001
                c_all[str(e).split('\n')[0][:120]] += 1
        print('  [full] %d/%d = %.1f%%（%.1fs）' % (ok_all, len(mods), ok_all * 100.0 / len(mods), time.time() - t0))
        for msg, c in c_all.most_common(10):
            print('    %3dx %s' % (c, msg))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    print('CORE-02 cc.* 无头 shim 自检')
    test_scheduler()
    test_tree_and_silent()
    test_constants()
    test_models(full='--full' in argv)
    print('\n== CORE-02 自检汇总 ==')
    print('通过 %d 项，失败 %d 项' % (OKS[0], len(FAILS)))
    if FAILS:
        print('失败项:', '; '.join(FAILS))
    print('RESULT:', 'PASS' if not FAILS else 'FAIL')
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
