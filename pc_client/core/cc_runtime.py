# -*- coding: utf-8 -*-
"""pc_client/core/cc_runtime.py —— cocos 无头运行时控制面（owner: core，CORE-02）

`shims/10_cc.lua` 已经把调度器/哑对象树/静默开关做成纯 Lua 实现（挂在全局 `_PC_CC` 与 `cc._rt`）。
本模块是它在 Python 侧的**唯一控制面**：驱动 tick、查任务/监听/节点统计、开关静默。

用法：
  from core.loader import create_runtime
  from core.cc_runtime import CCRuntime
  L = create_runtime()
  cc = CCRuntime(L)
  cc.schedule(fn, interval=0.1)       # 等价 cc.Scheduler:scheduleScriptFunc
  cc.tick(1 / 60)                     # 手动推进一帧
  cc.step(60, 1 / 60)                 # 推进 60 帧 = 1 秒
  cc.schedule_once(fn, 0.5)
  cc.silent(True) / cc.silent()
  cc.listeners()                      # 静默模式下收集到的监听记录
  cc.stats()

自检：`D:/software/python/python pc_client/probes/cc/run.py`
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(HERE)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

DEFAULT_DT = 1.0 / 60


def _lua_to_py(v, depth=0):
    """Lua table -> Python dict/list（仅用于读取统计/监听记录，不依赖 storage.py）。"""
    if depth > 16:
        return '<max-depth>'
    if hasattr(v, 'items') and hasattr(v, 'keys') and not isinstance(v, (dict, list, tuple, str, bytes)):
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [_lua_to_py(v[k], depth + 1) for k in range(1, len(keys) + 1)]
        return {str(k): _lua_to_py(val, depth + 1) for k, val in v.items()}
    if isinstance(v, (list, tuple)):
        return [_lua_to_py(x, depth + 1) for x in v]
    return v


class CCRuntime:
    """`shims/10_cc.lua` 的 Python 控制面（不复制状态，全部读写 Lua 侧 `_PC_CC`）。"""

    def __init__(self, L=None):
        if L is None:
            from core.loader import create_runtime
            L = create_runtime()
        self.L = L
        g = L.globals()
        rt = g['_PC_CC']
        if rt is None:
            raise RuntimeError('shims/10_cc.lua 未加载（_PC_CC 为 nil）——请用 core.loader.create_runtime()')
        self.rt = rt

    # ------------------------------------------------------------ tick
    def tick(self, dt: float = DEFAULT_DT) -> int:
        """推进一帧，返回本帧触发的调度任务数。"""
        return int(self.rt['tick'](float(dt)) or 0)

    def step(self, frames: int = 1, dt: float = DEFAULT_DT) -> int:
        """推进 frames 帧，返回累计触发次数。"""
        total = 0
        for _ in range(int(frames)):
            total += self.tick(dt)
        return total

    def run_for(self, seconds: float, dt: float = DEFAULT_DT) -> int:
        """推进 seconds 秒（= round(seconds/dt) 帧）。"""
        return self.step(max(1, int(round(seconds / dt))), dt)

    # ------------------------------------------------------------ schedule
    def schedule(self, fn, interval: float = 0.0, repeat_n: int = -1, delay: float = 0.0):
        """等价 cc.Scheduler:scheduleScriptFunc（fn(dt)）。repeat_n=-1 无限；0 表示总共只触发 1 次。"""
        return self.rt['schedule'](fn, float(interval), int(repeat_n), float(delay), 'script', None)

    def schedule_once(self, fn, delay: float):
        """等价 scheduler.performWithDelayGlobal(fn, delay) / node:scheduleOnce。"""
        return self.rt['schedule'](fn, 0.0, 0, float(delay), 'once', None)

    def cancel(self, handle):
        self.rt['unschedule'](handle)

    def pending(self) -> int:
        return int(self.rt['pending']() or 0)

    # ------------------------------------------------------------ 静默开关
    def silent(self, flag=None) -> bool:
        """读/写静默开关（默认 True）。silent=False 时 addChild 会回调 `_PC_CC.on_add_child`（UI 桥可挂）。"""
        if flag is not None:
            self.rt['silent'] = bool(flag)
        return bool(self.rt['silent'])

    def on_add_child(self, fn):
        """silent=False 时每次 addChild 回调 fn(parent, child)（供 UI 桥接用；fn 为 Python/Lua 可调用）。"""
        self.rt['on_add_child'] = fn

    # ------------------------------------------------------------ 观测
    def listeners(self) -> list:
        """静默模式下收集到的监听记录列表。"""
        return _lua_to_py(self.rt['listeners'])

    def reset_listeners(self):
        self.rt['listeners'] = self.L.table()

    def stats(self) -> dict:
        return _lua_to_py(self.rt['stats']())

    def clear(self):
        """清空任务/监听并重置时钟（测试夹具用；不重置节点计数）。"""
        self.rt['clear']()


def attach(L) -> CCRuntime:
    """语法糖：拿到（或创建）运行时对应的 CCRuntime 控制面。"""
    return CCRuntime(L)


if __name__ == '__main__':
    from core.loader import create_runtime
    L = create_runtime()
    cc = CCRuntime(L)
    print('cc runtime stats:', cc.stats())
    cnt = [0]
    h = cc.schedule(lambda dt: cnt.__setitem__(0, cnt[0] + 1), interval=0.1)
    cc.step(60)
    cc.cancel(h)
    print('scheduled ~10 fires in 60 ticks ->', cnt[0])
    node = L.eval('cc.Node:create()')
    child = node['addChild'](node, L.eval('cc.Sprite:create("x.png")'))
    eq = L.eval('function(a, b) return a == b end')
    print('tree: children =', len(list(node['getChildren'](node).values())),
          'parent ok =', eq(child['getParent'](child), node))
    print('stats:', cc.stats())
