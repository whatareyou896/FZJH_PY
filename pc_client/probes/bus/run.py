# -*- coding: utf-8 -*-
"""pc_client/probes/bus/run.py —— CORE-04 自检：协程底座 / 主循环 / MessageCenter / Helper 并入

覆盖验收项（退出码 0 = 全过）：
  1. 运行时协程语义（Lua 5.2）
       - 3 层嵌套 coroutine.yield 的协程跑完并回传结果（resume 传值 + 最终 return）
       - yield 跨 xpcall（原版 AsyncFunction / CoroutineStack 依赖；Lua5.1 会报边界错误）
       - socket.gettime 走宿主墙钟（PC_WALLTIME）
  2. 阻塞协程栈 CoroutineStack / Game:addBlockAsyncFunc
       - Http.lua 模式：`while not done do coroutine.yield() end` 等待外部条件
       - 嵌套 push 串行顺序（outer → inner → outer → second）
       - 协程内抛错被 xpcall 捕获，不影响后续阻塞任务
  3. MainCoroutinePool（原版 CoroutinePool）
       - add：每帧 resume 队首一次，yield 3 次需 5 帧完成并被移除
       - 3 层嵌套 yield 的返回值在池任务内正确回传
       - addAsync（AsyncFunction:create():await()）正常完成
       - AsyncFunction:asyncCall 经 yield 回传多个返回值
  4. scheduler.lua 接入主循环（app/controllers/scheduler.lua）
       - scheduleGlobal / scheduleUpdateGlobal / performWithDelayGlobal / unscheduleGlobal
  5. MessageCenter 广播（原版 app/MessageCenter.lua）
       - add/notify/removeListener/removeObjListener/clearAllListener + 原版 testCase()
  6. Helper 并入（原版 app.Helper 2176 行）
       - 方法数 / isNan / getDef / getRange / mathFloor / tableCover / getLeaf / GetValueFromScript
       - 时间函数 getTimeStampWithStringDate / FullStringDate / sec2timeDsc / sec3timeDsc
       - 全局函数 switch / isTrue / try / defVars / getRandomString / numberToStringWithPlus
       - requireWithEncrypt / createEncryptTable / createEncryptTableWithRecursive
  7. shim 拼接与 Lua 5.2 兼容垫片
       - unpack / loadstring / math.mod / table.maxn / table.getn(TableProxy) / setfenv
       - Game / MainControllLayer / MessageCenter / MainCoroutinePool / CoroutineStack 全局
  8. 抽样 30 个 app.models.* 独立 require（Helper 并入后应全过；--full 跑全量 846）

用法：
  D:/software/python/python pc_client/probes/bus/run.py
  D:/software/python/python pc_client/probes/bus/run.py --full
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
from core.loop import MainLoop  # noqa: E402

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


def new_loop():
    L = create_runtime()
    return L, MainLoop(L)


# ---------------------------------------------------------------------------
def test_runtime():
    sec('1. 运行时协程语义（Lua 5.2）')
    L, loop = new_loop()
    g = L.globals()
    ev, run = L.eval, L.execute
    chk('运行时为 Lua 5.2', ev('_VERSION') == 'Lua 5.2', ev('_VERSION'))

    # 1.1 3 层嵌套 yield，resume 传值回协程，最终 return 回传结果
    r = ev('''(function()
        local co = coroutine.create(function(a)
            local function lvl3(x)
                local v = coroutine.yield("y3", x)
                return v + 3
            end
            local function lvl2(x) return lvl3(x) * 2 end
            local function lvl1() return lvl2(a) end
            return "final:" .. lvl1()
        end)
        local r1 = {coroutine.resume(co, 5)}
        local r2 = {coroutine.resume(co, 10)}
        local r3 = {coroutine.resume(co)}
        return r1[1] == true, r1[2] == "y3", r1[3] == 5,
               r2[1] == true, r2[2] == "final:26",
               r3[1] == false, coroutine.status(co)
    end)()''')
    chk('嵌套 3 层 yield 首帧让出 ("y3",5)', r[0] is True and r[1] is True and r[2] is True, r)
    chk('第 2 次 resume 传值 10 并拿到最终结果 "final:26"', r[3] is True and r[4] is True, r)
    chk('协程结束状态 dead', r[5] is True and r[6] == 'dead', r)

    # 1.2 yield 跨 xpcall（原生 5.1 不支持 → 报 metamethod/C-call boundary）
    r2 = ev('''(function()
        local co = coroutine.create(function()
            return xpcall(function()
                coroutine.yield("Y1")
                coroutine.yield("Y2")
                return "done-in-xpcall"
            end, function(e) return "ERR:" .. tostring(e) end)
        end)
        local a = {coroutine.resume(co)}
        local b = {coroutine.resume(co)}
        local c = {coroutine.resume(co)}
        return a[1] == true and a[2] == "Y1",
               b[1] == true and b[2] == "Y2",
               c[1] == true and c[2] == true and c[3] == "done-in-xpcall"
    end)()''')
    chk('xpcall 包裹函数体内可 yield（3 次 resume）', r2 == (True, True, True), r2)

    # 1.3 socket.gettime 走宿主墙钟 PC_WALLTIME
    t1 = ev('socket.gettime()')
    time.sleep(0.02)
    t2 = ev('socket.gettime()')
    chk('socket.gettime 为数值且前进（走 PC_WALLTIME 墙钟）',
        isinstance(t1, (int, float)) and isinstance(t2, (int, float)) and t2 > t1, (t1, t2))
    chk('socket.gettime 接近宿主 time.time()', abs(t2 - time.time()) < 5.0, t2)


# ---------------------------------------------------------------------------
def test_block_stack():
    sec('2. CoroutineStack / Game:addBlockAsyncFunc（阻塞协程栈）')
    L, loop = new_loop()
    g = L.globals()
    ev, run = L.eval, L.execute

    chk('全局 Game / CoroutineStack / MainControllLayer 已就位',
        ev('type(Game.addBlockAsyncFunc)') == 'function'
        and ev('type(CoroutineStack.push)') == 'function'
        and ev('type(MainControllLayer.pauseUpdate)') == 'function')

    # 2.1 Http.lua 模式：while not done do coroutine.yield() end
    run('''
        http_flag = false
        http_got = nil
        Game:addBlockAsyncFunc("httpLike", function()
            while http_flag == false do coroutine.yield() end
            http_got = "arrived"
        end)
    ''')
    for _ in range(3):
        loop.tick()
    chk('等待条件未满足：协程仍在栈中且未完成',
        loop.count() == 1 and ev('http_got') is None, (loop.count(), ev('http_got')))
    chk('阻塞帧计数递增（busy 占用逻辑帧）', loop.stats().get('block_frames') == 3, loop.stats())
    run('http_flag = true')
    loop.tick()
    loop.tick()
    chk('条件满足后 `while ... yield` 模式跑完并回传副作用',
        loop.count() == 0 and ev('http_got') == 'arrived', (loop.count(), ev('http_got')))

    # 2.2 嵌套 push 串行顺序
    loop.reset()
    run('''
        blk_log = {}
        Game:addBlockAsyncFunc("outer", function()
            blk_log[#blk_log+1] = "outer1"
            coroutine.yield()
            blk_log[#blk_log+1] = "outer2"
            Game:addBlockAsyncFunc("inner", function()
                blk_log[#blk_log+1] = "inner1"
                coroutine.yield()
                blk_log[#blk_log+1] = "inner2"
            end)
            blk_log[#blk_log+1] = "outer3"
            coroutine.yield()
            blk_log[#blk_log+1] = "outer4"
        end)
        Game:addBlockAsyncFunc("second", function()
            blk_log[#blk_log+1] = "second"
        end)
    ''')
    frames = loop.drain(60)
    order = ev('table.concat(blk_log, ",")')
    chk('嵌套 push 串行顺序 outer1,outer2,inner1,inner2,outer3,outer4,second',
        order == 'outer1,outer2,inner1,inner2,outer3,outer4,second', order)
    chk('队列清空且无逻辑循环错误', loop.pending() == 0 and len(loop.errors()) == 0, (loop.pending(), loop.errors()))
    chk('drain 帧数合理（7 个执行步 + 1 个完成确认 = 8 帧内）', frames <= 10, frames)

    # 2.3 协程内抛错被 xpcall 捕获，不中断后续阻塞任务
    loop.reset()
    run('''
        err_after = false
        Game:addBlockAsyncFunc("bad", function()
            error("boom-in-block")
        end)
        Game:addBlockAsyncFunc("good", function()
            err_after = true
        end)
    ''')
    loop.drain(20)
    chk('阻塞协程抛错隔离：后续任务仍执行、队列清空',
        ev('err_after') is True and loop.pending() == 0, (ev('err_after'), loop.pending()))


# ---------------------------------------------------------------------------
def test_pool():
    sec('3. MainCoroutinePool / AsyncFunction')
    L, loop = new_loop()
    g = L.globals()
    ev, run = L.eval, L.execute

    # 3.1 每帧 resume 一次
    run('''
        pool_hits = 0
        pool_done = false
        MainCoroutinePool:add("basic", function()
            for i = 1, 3 do
                pool_hits = pool_hits + 1
                coroutine.yield()
            end
            pool_done = true
        end)
    ''')
    chk('add 后池计数=1 且 contains("basic")=true',
        loop.pool_count() == 1 and ev('MainCoroutinePool:contains("basic")') is True,
        (loop.pool_count(), ev('MainCoroutinePool:contains("basic")')))
    loop.tick()
    loop.tick()
    chk('2 帧后只 resume 2 次（每帧队首协程一次）', ev('pool_hits') == 2 and ev('pool_done') is False, ev('pool_hits'))
    frames = 0
    while loop.pool_count() > 0 and frames < 20:
        loop.tick()
        frames += 1
    chk('yield 3 次共 5 帧完成并被移出池（hits=3, done=true）',
        ev('pool_hits') == 3 and ev('pool_done') is True and loop.pool_count() == 0,
        (ev('pool_hits'), ev('pool_done'), loop.pool_count()))
    chk('contains 在完成后为 false', ev('MainCoroutinePool:contains("basic")') is False)

    # 3.2 池任务内 3 层嵌套 yield + 参数与返回值
    loop.reset()
    run('''
        pool_log = {}
        local function lvl3() table.insert(pool_log, "l3"); coroutine.yield(); return "L3" end
        local function lvl2() table.insert(pool_log, "l2"); local r = lvl3(); coroutine.yield(); return "L2>" .. r end
        local function lvl1() table.insert(pool_log, "l1"); local r = lvl2(); coroutine.yield(); return "L1>" .. r end
        MainCoroutinePool:add("nested", function(x)
            pool_log[#pool_log+1] = "start:" .. tostring(x)
            local r = lvl1()
            pool_log[#pool_log+1] = "end:" .. r
        end, 7)
    ''')
    loop.drain(30)
    plog = ev('table.concat(pool_log, ",")')
    chk('池任务 3 层嵌套 yield 按序执行并回传结果',
        plog == 'start:7,l1,l2,l3,end:L1>L2>L3', plog)
    chk('池任务跑完后池清空', loop.pool_count() == 0)

    # 3.3 addAsync（AsyncFunction:await）
    loop.reset()
    run('''
        async_log = {}
        MainCoroutinePool:addAsync("asyncJob", function(async, args)
            async_log[#async_log+1] = "begin"
            for i = 1, 2 do
                coroutine.yield()
                async_log[#async_log+1] = "step" .. i
            end
            async:finish("DONE")
        end, "A")
    ''')
    chk('addAsync 入池', loop.pool_count() == 1)
    loop.drain(20)
    alog = ev('table.concat(async_log, ",")')
    chk('addAsync 经 await 完成（begin,step1,step2）且池清空',
        loop.pool_count() == 0 and alog == 'begin,step1,step2', (loop.pool_count(), alog))

    # 3.4 AsyncFunction:asyncCall 经 yield 回传多个结果
    r = ev('''(function()
        local AF = require("third.async.AsyncFunction")
        local a, b = AF:asyncCall(function(x)
            local function inner() coroutine.yield(); return x * 2 end
            return inner() + 1, "ok"
        end, 20)
        return tostring(a), tostring(b)
    end)()''')
    chk('AsyncFunction:asyncCall 经 yield 回传 (41, "ok")（xpcall 内 yield）',
        r[0] == '41' and r[1] == 'ok', r)


# ---------------------------------------------------------------------------
def test_scheduler():
    sec('4. scheduler.lua 接入主循环')
    L, loop = new_loop()
    g = L.globals()
    ev, run = L.eval, L.execute

    chk('原版 scheduler 模块可加载', ev('type(require("app.controllers.scheduler").scheduleGlobal)') == 'function')
    run('''
        sched = require("app.controllers.scheduler")
        s_period, s_frame, s_delay = 0, 0, 0
        h_period = sched.scheduleGlobal(function(dt) s_period = s_period + 1 end, 0.25)
        h_frame  = sched.scheduleUpdateGlobal(function(dt) s_frame = s_frame + 1 end)
        h_delay  = sched.performWithDelayGlobal(function() s_delay = s_delay + 1 end, 0.5)
    ''')
    loop.run_for(1.0)   # 60 帧 = 1.0s
    chk('scheduleGlobal(0.25) 1 秒触发 4 次', ev('s_period') == 4, ev('s_period'))
    chk('scheduleUpdateGlobal 每帧触发 60 次', ev('s_frame') == 60, ev('s_frame'))
    chk('performWithDelayGlobal(0.5) 0.5 秒触发 1 次', ev('s_delay') == 1, ev('s_delay'))
    run('sched.unscheduleGlobal(h_period); sched.unscheduleGlobal(h_frame)')
    loop.run_for(1.0)
    chk('unscheduleGlobal 后不再触发（period 仍 4 / frame 仍 60）',
        ev('s_period') == 4 and ev('s_frame') == 60, (ev('s_period'), ev('s_frame')))
    chk('取消后 cc 调度器无残留任务', loop.cc.pending() == 0, loop.cc.pending())


# ---------------------------------------------------------------------------
def test_message_center():
    sec('5. MessageCenter 广播')
    L, loop = new_loop()
    ev, run = L.eval, L.execute

    chk('全局 MessageCenter 为原版模块', ev('type(MessageCenter.notify)') == 'function')

    run('''
        mc_log = {}
        mc_objA, mc_objB = {}, {}
        local fnA = function(v) mc_log[#mc_log+1] = "A" .. tostring(v) end
        local fnB = function(v) mc_log[#mc_log+1] = "B" .. tostring(v) end
        MessageCenter:clearAllListener()
        MessageCenter:addListener("evt", fnA, mc_objA)
        MessageCenter:addListener("evt", fnB, mc_objB)
        MessageCenter:notify("evt", 1)
        MessageCenter:removeListener("evt", fnA, mc_objA)
        MessageCenter:notify("evt", 2)
        MessageCenter:notify("nobody", 3)
        MessageCenter:removeObjListener(mc_objB)
        MessageCenter:notify("evt", 4)
    ''')
    log = ev('table.concat(mc_log, ",")')
    chk('广播顺序 / removeListener / removeObjListener / 无监听不报错',
        log == 'A1,B1,B2', log)
    chk('removeObjListener 后事件表已清理', ev('next(MessageCenter.events)') is None)

    # 重复添加同一 listener 抛错（原版行为）
    run('''
        dup_ok, dup_err = pcall(function()
            local obj = {}
            local function f() end
            MessageCenter:addListener("dup", f, obj)
            MessageCenter:addListener("dup", f, obj)
        end)
        MessageCenter:clearAllListener()
    ''')
    chk('重复 addListener 抛错（原版 "this listener is already exits"）',
        ev('dup_ok') is False and 'already exits' in str(ev('dup_err')), ev('dup_err'))

    # 原版 testCase（4 个内置断言）
    ok = ev('(function() local ok, err = pcall(function() MessageCenter:testCase() end); return tostring(ok) end)()')
    chk('原版 MessageCenter:testCase() 4 项内置断言通过', ok == 'true', ok)


# ---------------------------------------------------------------------------
def test_helper():
    sec('6. Helper 并入（原版 app.Helper 2176 行 + 4 处无头补丁）')
    L, loop = new_loop()
    ev, run = L.eval, L.execute

    nfn = ev('''(function()
        local n = 0
        for k, v in pairs(Helper) do if type(v) == "function" then n = n + 1 end end
        return n
    end)()''')
    chk('Helper 方法数 ≥ 85（原版 84 + 补丁）', nfn >= 85, nfn)
    chk('原版关键方法齐备（getDef/getLeaf/GetValueFromScript/tableCover/classDefNodeGetInstance）',
        ev('type(Helper.getDef)=="function" and type(Helper.getLeaf)=="function" '
           'and type(Helper.GetValueFromScript)=="function" and type(Helper.tableCover)=="function" '
           'and type(Helper.classDefNodeGetInstance)=="function"') is True)
    chk('P2/P4 补丁方法存在（mathCeil/mathRound/getValueFromScript）',
        ev('type(Helper.mathCeil)=="function" and type(Helper.mathRound)=="function" '
           'and type(Helper.getValueFromScript)=="function"') is True)

    # 6.1 isNan（P1 数值语义）
    r = ev('''(function()
        return Helper:isNan(0/0), Helper:isNan(1/0), Helper:isNan(-1/0),
               Helper:isNan(1), Helper:isNan("x"), Helper:isNan(nil)
    end)()''')
    chk('isNan: 0/0 / ±inf → true；1 / "x" / nil → false',
        r == (True, True, True, False, False, False), r)

    # 6.2 getDef / getRange / mathFloor / mathCeil / mathRound
    chk('getDef("5",5)==5（类型不符取默认）、getDef(nil,7)==7、getDef(false,true)==false',
        ev('Helper:getDef("5",5)') == 5 and ev('Helper:getDef(nil,7)') == 7
        and ev('Helper:getDef(false,true)') is False)
    chk('getRange(10,1,5)==5 / getRange(-1,0,5)==0 / getRange(3,1,5)==3',
        ev('Helper:getRange(10,1,5)') == 5 and ev('Helper:getRange(-1,0,5)') == 0
        and ev('Helper:getRange(3,1,5)') == 3)
    chk('mathFloor: 3.7→3, -3.7→-4, 0/0→0；mathCeil(3.2)=4；mathRound(2.5)=3',
        ev('Helper:mathFloor(3.7)') == 3 and ev('Helper:mathFloor(-3.7)') == -4
        and ev('Helper:mathFloor(0/0)') == 0 and ev('Helper:mathCeil(3.2)') == 4
        and ev('Helper:mathRound(2.5)') == 3)
    chk('P3 全局别名 mathFloor/mathCeil/mathRound/getRange 可用',
        ev('mathFloor(3.7)') == 3 and ev('mathCeil(3.2)') == 4 and ev('mathRound(2.5)') == 3
        and ev('getRange(10,1,5)') == 5)

    # 6.3 tableCover（原版递归覆盖，返回 dst）
    r = ev('''(function()
        local dst = {a = 1, b = {c = 2, keep = true}}
        local src = {b = {c = 9, d = 3}, e = 4}
        local ret = Helper:tableCover(dst, src)
        return ret == dst, dst.a, dst.b.c, dst.b.d, dst.b.keep, dst.e
    end)()''')
    chk('tableCover 递归覆盖、保留 dst 旧字段、返回 dst 本身',
        r == (True, 1, 9, 3, True, 4), r)

    # 6.4 getLeaf / getLeafValue
    chk('getLeaf 返回 parent,key；getLeafValue 取到 7；缺路径返回 nil',
        ev('(function() local p,k = Helper:getLeaf({a={b={c=7}}}, "a.b.c"); return p[k], k end)()') == (7, 'c')
        and ev('Helper:getLeafValue({a={b={c=7}}}, "a.b.c")') == 7
        and ev('Helper:getLeafValue({a={b={c=7}}}, "a.x.c")') is None)

    # 6.5 GetValueFromScript（原生 loadstring 经 5.2 垫片）
    chk('GetValueFromScript("10+5")==15；带参数 lv*2→42；数字直返',
        ev('Helper:GetValueFromScript("10+5")') == 15
        and ev('Helper:GetValueFromScript("lv * 2", {lv=21})') == 42
        and ev('Helper:GetValueFromScript(123)') == 123)

    # 6.6 时间函数
    chk('getTimeStampWithStringDate("20261219",12) → 2026121912',
        ev('os.date("%Y%m%d%H", Helper:getTimeStampWithStringDate("20261219", 12))') == '2026121912')
    chk('getTimeStampWithFullStringDate("20261219120000") 往返一致',
        ev('os.date("%Y%m%d%H%M%S", Helper:getTimeStampWithFullStringDate("20261219120000"))') == '20261219120000')
    r = ev('(function() local a,b,c = Helper:sec2timeDsc(3661); local d,e,f,x = Helper:sec3timeDsc(90061); return a,b,c,d,e,f,x end)()')
    chk('sec2timeDsc(3661)=(1,1,1)；sec3timeDsc(90061)=(1,1,1,1)', r == (1, 1, 1, 1, 1, 1, 1), r)
    chk('date("%Y", 1797652800) == "2026"（原版 os.date 时区修正）', ev('Helper:date("%Y", 1797652800)') == '2026')

    # 6.7 原版全局函数
    chk('switch(2, ...) 走分支函数', ev('switch(2, {[1]=function() return "one" end, [2]=function() return "two" end})') == 'two')
    chk('isTrue: 1/true→true，0/false→false',
        ev('isTrue(1)') is True and ev('isTrue(true)') is True
        and ev('isTrue(0)') is False and ev('isTrue(false)') is False)
    chk('try() 捕获异常不抛出并返回 false,errmsg（xpcall 语义）',
        ev('(function() local r, m = try(function() error("x") end); return r, type(m) end)()') == (False, 'string'))
    run('''
        obj_tb = {}
        defVars(obj_tb, {foo = {"Foo", 5}})
        defvars_default = obj_tb:getFoo()
        obj_tb:setFoo(9)
        defvars_after = obj_tb:getFoo()
    ''')
    chk('defVars 生成 getFoo/setFoo（默认 5 → set 9）',
        ev('defvars_default') == 5 and ev('defvars_after') == 9, (ev('defvars_default'), ev('defvars_after')))
    chk('getOppositeDirection("left")=="right" / isChinese 中→true 英→false',
        ev('Helper:getOppositeDirection("left") == "right"') is True
        and ev('Helper:isChinese("中文")') is True and ev('Helper:isChinese("abc")') is False)
    chk('numberToStringWithPlus(±5) = "+5"/"-5"；getRandomString 单值；percentFunc(100) 必中',
        ev('Helper:numberToStringWithPlus(5) .. "," .. Helper:numberToStringWithPlus(-5)') == '+5,-5'
        and ev('Helper:getRandomString("only")') == 'only'
        and ev('Helper:percentFunc(100, function() end)') is True)

    # 6.8 加密表 / requireWithEncrypt（走原版 TableProxy）
    chk('requireWithEncrypt 返回可读表（DataValidationTable 代理）',
        ev('(function() local m = requireWithEncrypt("app.models.Const.MaskWordsConfig"); '
           'return type(m), type(m.getBaseMaskWords) end)()') == ('table', 'function'))
    chk('createEncryptTable 明文恒等（40_storage 覆盖）；createEncryptTableWithRecursive 可用',
        ev('createEncryptTable({a=1}).a') == 1
        and ev('type(createEncryptTableWithRecursive({a={b=2}}))') == 'table')


# ---------------------------------------------------------------------------
def test_shims_compat():
    sec('7. shim 拼接与 Lua 5.2 兼容垫片')
    L, loop = new_loop()
    ev, run = L.eval, L.execute

    chk('垫片 unpack / loadstring / math.mod / table.maxn / setfenv 存在',
        ev('type(unpack)=="function" and type(loadstring)=="function" and type(math.mod)=="function" '
           'and type(table.maxn)=="function" and type(setfenv)=="function"') is True)
    chk('unpack({1,2,3})→3 个值；math.mod(7,3)==1；table.maxn({[1]=1,[5]=5})==5',
        ev('select("#", unpack({1,2,3}))') == 3 and ev('math.mod(7,3)') == 1
        and ev('table.maxn({[1]=1,[5]=5})') == 5)
    chk('loadstring("return 1+1")() == 2', ev('loadstring("return 1+1")()') == 2)
    chk('TableProxy 已接管 table.getn / table.insert / pairs（原版行为）',
        ev('type(table.getn)=="function" and table.getn({1,2,3})==3') is True)

    chk('全局 MessageCenter / MainCoroutinePool / BlockCoroutinPool / CoroutineStack 就位',
        ev('type(MessageCenter.notify)=="function" and type(MainCoroutinePool.update)=="function" '
           'and type(BlockCoroutinPool.update)=="function" and type(CoroutineStack.push)=="function"') is True)

    # Game 钩子桩：setLogicLoop 被主循环读取并执行
    run('''
        logic_hits = 0
        Game:setLogicLoop(function(dt) logic_hits = logic_hits + 1 end)
        Game:setRenderLoop(function(dt) render_hits = (render_hits or 0) + 1 end)
    ''')
    loop.step(5)
    chk('Game:setLogicLoop / setRenderLoop 钩子被 _PC_BUS.step 调用',
        ev('logic_hits') == 5 and ev('render_hits') == 5, (ev('logic_hits'), ev('render_hits')))

    # 逻辑循环占用时仍会跑 cc 调度器；阻塞协程占用时跳过逻辑循环
    run('''
        logic_hits = 0
        Game:addBlockAsyncFunc("hold", function() coroutine.yield(); coroutine.yield() end)
    ''')
    loop.step(4)
    hits_after_4 = ev('logic_hits')
    loop.tick()
    chk('阻塞协程占用帧时逻辑循环被跳过（4 帧占用→hits=0，第 5 帧恢复→1）',
        hits_after_4 == 0 and ev('logic_hits') == 1, (hits_after_4, ev('logic_hits')))
    chk('stats 字段完整（frame/clock/block_frames/logic_frames/errors）',
        all(k in loop.stats() for k in ('frame', 'clock', 'block_frames', 'logic_frames', 'errors')),
        loop.stats())


# ---------------------------------------------------------------------------
def test_models(full=False):
    sec('8. Helper 并入后的 models require 覆盖率')
    assets = DEFAULT_ASSETS.replace('\\', '/')
    root = os.path.join(assets, 'src/app/models')
    mods = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith('.lua'):
                mods.append(os.path.relpath(os.path.join(dp, f), os.path.join(assets, 'src'))[:-4].replace(os.sep, '.'))
    mods.sort()
    random.seed(7)
    sample = random.sample(mods, 30)
    t0 = time.time()
    ok = 0
    errs = Counter()
    samples = {}
    for m in sample:
        L = create_runtime()
        try:
            L.globals().require(m)
            ok += 1
        except Exception as e:  # noqa: BLE001
            msg = str(e).split('\n')[0][:140]
            errs[msg] += 1
            samples.setdefault(msg, m)
    print('  抽样 30 个 app.models.* → 通过 %d/30（%.1fs）' % (ok, time.time() - t0))
    for msg, c in errs.most_common(8):
        print('    %dx %s  <- %s' % (c, msg, samples[msg]))
    chk('抽样 30 个 models require ≥29 通过', ok >= 29, '%d/30' % ok)

    if full:
        t0 = time.time()
        ok_all = 0
        c_all = Counter()
        s_all = {}
        for m in mods:
            L = create_runtime()
            try:
                L.globals().require(m)
                ok_all += 1
            except Exception as e:  # noqa: BLE001
                msg = str(e).split('\n')[0][:120]
                c_all[msg] += 1
                s_all.setdefault(msg, m)
        print('  [full] %d/%d = %.1f%%（%.1fs）' % (ok_all, len(mods), ok_all * 100.0 / len(mods), time.time() - t0))
        for msg, c in c_all.most_common(12):
            print('    %3dx %s  <- %s' % (c, msg, s_all[msg]))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    print('CORE-04 协程/事件底座 + Helper 并入 自检')
    test_runtime()
    test_block_stack()
    test_pool()
    test_scheduler()
    test_message_center()
    test_helper()
    test_shims_compat()
    test_models(full='--full' in argv)
    print('\n== CORE-04 自检汇总 ==')
    print('通过 %d 项，失败 %d 项' % (OKS[0], len(FAILS)))
    if FAILS:
        print('失败项:', '; '.join(FAILS))
    print('RESULT:', 'PASS' if not FAILS else 'FAIL')
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
