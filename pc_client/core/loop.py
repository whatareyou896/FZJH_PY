# -*- coding: utf-8 -*-
"""pc_client/core/loop.py —— 主循环控制面（owner: core，CORE-04）

对应原版 `Game:load()` 的每帧回调 + `Game:addBlockAsyncFunc` / `MainCoroutinePool` 协程底座。
Lua 侧实现在 `shims/60_bus.lua`（全局 `_PC_BUS`）：
  - 原版 `third/coroutine/CoroutinePool`（MainCoroutinePool / BlockCoroutinPool）
  - 原版 `third/coroutine/CoroutineStack`（Game:addBlockAsyncFunc 的阻塞协程栈）
  - 原版 `app/MessageCenter`（全局 MessageCenter）
  - `app.controllers/scheduler.lua` 的全局定时器经 `cc.Director:getScheduler()` 落在 `_PC_CC.tasks`

一帧（`_PC_BUS.step(dt)`）的顺序与真机一致：
  1. `_PC_CC.tick(dt)`        cocos 调度器 / 节点 schedule
  2. `CoroutineStack:resume()` 有阻塞协程则占用本帧
     否则执行逻辑循环：`Game.__logicLoop`（ControllLayer）或默认
     （`MainCoroutinePool:update(dt)` + `BlockCoroutinPool:update(dt)`）
  3. `Game.__renderLoop(dt)`  有则调用

用法：
  from core.loader import create_runtime
  from core.loop import MainLoop
  L = create_runtime()
  loop = MainLoop(L)
  loop.add_block("job", lua_fn)            # Game:addBlockAsyncFunc
  loop.add_coroutine("job2", lua_fn, 1)    # MainCoroutinePool:add
  loop.tick(1 / 60)                        # 推进一帧
  loop.run_for(1.0)                        # 推进 1 秒（60 帧）
  loop.run_until(lambda: loop.pending() == 0, max_frames=120)

自检：`D:/software/python/python pc_client/probes/bus/run.py`
"""
from __future__ import annotations

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(HERE)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

DEFAULT_DT = 1.0 / 60


def _to_py(v, depth=0):
    """Lua table -> Python dict/list（仅读统计，深度保护）。"""
    if depth > 12:
        return '<max-depth>'
    if hasattr(v, 'items') and hasattr(v, 'keys') and not isinstance(v, (dict, list, tuple, str, bytes)):
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys):
            return [_to_py(v[k], depth + 1) for k in range(1, len(keys) + 1)]
        return {str(k): _to_py(val, depth + 1) for k, val in v.items()}
    if isinstance(v, (list, tuple)):
        return [_to_py(x, depth + 1) for x in v]
    return v


class MainLoop:
    """`shims/60_bus.lua`（`_PC_BUS`）的 Python 控制面；不复制状态，只驱动/读取 Lua 侧。"""

    def __init__(self, L=None):
        if L is None:
            from core.loader import create_runtime
            L = create_runtime()
        self.L = L
        g = L.globals()
        # 给 socket.gettime 提供真实墙钟（60_bus.lua 的 socket.gettime 优先读 PC_WALLTIME）
        if g['PC_WALLTIME'] is None:
            g['PC_WALLTIME'] = time.time
        self.bus = g['_PC_BUS']
        if self.bus is None:
            raise RuntimeError('shims/60_bus.lua 未加载（_PC_BUS 为 nil）——请用 core.loader.create_runtime()')
        self.last_busy = False
        self._cc = None

    # ------------------------------------------------------------ cc 访问器
    @property
    def cc(self):
        """同一运行时上的 CORE-02 CCRuntime（读统计/单独给 cc 调度用；正常请走 loop.tick）。"""
        if self._cc is None:
            from core.cc_runtime import CCRuntime
            self._cc = CCRuntime(self.L)
        return self._cc

    # ------------------------------------------------------------ tick
    def tick(self, dt: float = DEFAULT_DT) -> int:
        """推进一帧（cc 调度器 + 阻塞协程栈/逻辑循环/渲染循环），返回本帧调度触发数。"""
        fired, busy = self.bus['step'](float(dt))
        self.last_busy = bool(busy)
        return int(fired or 0)

    def step(self, frames: int = 1, dt: float = DEFAULT_DT) -> int:
        """推进 frames 帧，返回累计调度触发数。"""
        total = 0
        for _ in range(int(frames)):
            total += self.tick(dt)
        return total

    def run_for(self, seconds: float, dt: float = DEFAULT_DT) -> int:
        """推进 seconds 秒（= round(seconds/dt) 帧）。"""
        return self.step(max(1, int(round(seconds / dt))), dt)

    def run_until(self, pred, max_frames: int = 600, dt: float = DEFAULT_DT) -> bool:
        """推进直到 pred() 为真（每帧检查一次）；返回是否达成。"""
        for _ in range(int(max_frames)):
            if pred():
                return True
            self.tick(dt)
        return bool(pred())

    def drain(self, max_frames: int = 600, dt: float = DEFAULT_DT) -> int:
        """跑到所有协程/阻塞任务清空（或 max_frames 用尽），返回实际消耗帧数。"""
        n = 0
        while n < int(max_frames) and self.pending() > 0:
            self.tick(dt)
            n += 1
        return n

    # ------------------------------------------------------------ 协程入口
    def add_block(self, name: str, fn):
        """等价 Game:addBlockAsyncFunc(name, fn) → CoroutineStack:push（阻塞协程栈，串行执行）。"""
        self.bus['add_block'](str(name), fn)

    def add_coroutine(self, name: str, fn, *args):
        """等价 MainCoroutinePool:add(name, fn, ...)（每帧 resume 队首一次）。"""
        return self.bus['add_coroutine'](str(name), fn, *args)

    def add_async(self, name: str, fn, *args):
        """等价 MainCoroutinePool:addAsync(name, fn, ...)（经 AsyncFunction:await 包装）。"""
        pool = self.L.globals()['MainCoroutinePool']
        return pool['addAsync'](pool, str(name), fn, *args)

    # ------------------------------------------------------------ 循环钩子
    def set_logic_loop(self, fn):
        """设置逻辑循环（等价 Game:setLogicLoop；优先于 Game.__logicLoop）。"""
        self.bus['set_logic_loop'](fn)

    def set_render_loop(self, fn):
        self.bus['set_render_loop'](fn)

    # ------------------------------------------------------------ 观测
    def count(self) -> int:
        """阻塞协程栈当前协程数。"""
        return int(self.bus['count']() or 0)

    def pool_count(self) -> int:
        """MainCoroutinePool 当前协程数。"""
        return int(self.bus['pool_count']() or 0)

    def pending(self) -> int:
        """阻塞栈 + 两个协程池 未完成任务数。"""
        return int(self.bus['pending']() or 0)

    def stats(self) -> dict:
        return _to_py(self.bus['stats']())

    def errors(self) -> list:
        return _to_py(self.bus['errors'])

    def reset(self):
        """清空协程池/阻塞栈/循环钩子/统计（不重置 cc 调度器）。"""
        self.bus['reset']()


def attach(L) -> MainLoop:
    """语法糖：拿到运行时对应的 MainLoop 控制面。"""
    return MainLoop(L)


if __name__ == '__main__':
    from core.loader import create_runtime
    L = create_runtime()
    loop = MainLoop(L)
    g = L.globals()
    print('bus runtime stats:', loop.stats())
    # 冒烟：注册一个 yield 两次的协程
    L.execute('''
        _smoke_hits = 0
        _smoke_done = false
        _smoke_fn = function()
            for i = 1, 3 do
                _smoke_hits = _smoke_hits + 1
                coroutine.yield()
            end
            _smoke_done = true
        end
    ''')
    loop.add_block('smoke', g['_smoke_fn'])
    frames = loop.drain(60)
    print('drained frames =', frames, 'hits =', L.eval('_smoke_hits'), 'done =', L.eval('_smoke_done'))
    print('stats:', loop.stats())
    ok = L.eval('_smoke_done') is True and loop.pending() == 0
    print('RESULT:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)
