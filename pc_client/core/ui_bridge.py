# -*- coding: utf-8 -*-
"""pc_client/core/ui_bridge.py —— Lua / 工作线程回调 → Qt 主线程派发桥（UI-01）

设计要点：
  * 任何线程（Python worker、lupa Lua 线程）调 ``bridge.post(fn, *args)``，
    内部经 ``_relay`` 信号（**显式 Qt.QueuedConnection**）投递到主线程事件循环执行。
  * QueuedConnection 对同线程 emit 也排队 → 回调内部再 post 不会递归重入。
  * ``shutdown(timeout)``：关门 → 停定时器 → 泵事件排空 pending（限时）→ 断开信号；
    关门后到达的 post 计入 ``dropped()`` 直接丢弃。
  * ``attach(L)``：把 ``_PC_UI`` 表挂到 lupa 全局（post / post_delayed / 统计 / close），
    Lua 侧回调函数经 lupa 包装后由主线程执行。

线程模型：桥本身不创建线程；跨线程安全由 Qt 信号（emit 线程安全）+ 队列连接保证。
"""
from __future__ import annotations

import threading
import time
import traceback

from PyQt5.QtCore import QObject, pyqtSignal, Qt, QTimer


class _Delayed(object):
    """post_delayed 的中转载荷：先排队进主线程，再由主线程建 QTimer。"""
    __slots__ = ('ms', 'fn', 'args')

    def __init__(self, ms, fn, args):
        self.ms = int(ms)
        self.fn = fn
        self.args = args


class UiBridge(QObject):
    """Lua / 任意线程 → Qt 主线程的回调派发器。"""

    _relay = pyqtSignal(object)  # 载荷：tuple(fn, args) 或 _Delayed

    def __init__(self, parent=None):
        super().__init__(parent)
        # 显式 QueuedConnection：跨线程排队天然成立；同线程 emit 也排队（防重入）
        self._relay.connect(self._on_relay, Qt.QueuedConnection)
        self._closed = False
        self._pending = 0      # 已 emit 未执行
        self._dropped = 0      # 关门后丢弃
        self._dispatched = 0   # 成功执行计数
        self._dispatching = False
        self._dispatch_thread_id = None
        self._lock = threading.Lock()
        self._timers = []      # post_delayed 的活跃 QTimer

    # ---- 状态查询（方法形式，Lua 侧可直接调） ----
    def closed(self):
        return self._closed

    def pending(self):
        with self._lock:
            return self._pending

    def dropped(self):
        with self._lock:
            return self._dropped

    def dispatched(self):
        with self._lock:
            return self._dispatched

    def dispatching(self):
        return self._dispatching

    def dispatch_thread_id(self):
        return self._dispatch_thread_id

    # ---- 对外 API：任意线程可调 ----
    def post(self, fn, *args):
        """把 ``fn(*args)`` 排到主线程执行；关门后丢弃（计 dropped）。返回是否入队。"""
        if self._closed or not callable(fn):
            with self._lock:
                self._dropped += 1
            return False
        with self._lock:
            self._pending += 1
        self._relay.emit((fn, args))
        return True

    def post_delayed(self, ms, fn, *args):
        """延迟 ``ms`` 毫秒后在主线程执行（先经 _relay 进主线程再建 QTimer，跨线程安全）。"""
        if self._closed or not callable(fn):
            with self._lock:
                self._dropped += 1
            return False
        with self._lock:
            self._pending += 1
        self._relay.emit(_Delayed(ms, fn, args))
        return True

    # ---- 主线程侧（经 QueuedConnection 到达） ----
    def _on_relay(self, payload):
        if isinstance(payload, _Delayed):
            # 排队段完成；转成主线程 QTimer
            with self._lock:
                self._pending = max(0, self._pending - 1)
            if self._closed:
                with self._lock:
                    self._dropped += 1
                return
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda f=payload.fn, a=payload.args: self._run_now(f, a))
            timer.timeout.connect(lambda t=timer: self._drop_timer(t))
            self._timers.append(timer)
            timer.start(payload.ms)
            return
        fn, args = payload
        self._run_now(fn, args)

    def _run_now(self, fn, args):
        if self._closed:
            with self._lock:
                self._dropped += 1
            return
        self._dispatching = True
        self._dispatch_thread_id = threading.get_ident()
        try:
            fn(*args)
            with self._lock:
                self._dispatched += 1
        except Exception:
            traceback.print_exc()
        finally:
            with self._lock:
                self._pending = max(0, self._pending - 1)
            self._dispatching = False

    def _drop_timer(self, timer):
        try:
            self._timers.remove(timer)
        except ValueError:
            pass
        timer.stop()
        timer.deleteLater()

    # ---- 生命周期 ----
    def drain(self, timeout=3.0, app=None):
        """在主线程泵事件直到 pending 清零或超时（关闭前后排空用）。"""
        from PyQt5.QtWidgets import QApplication
        app = app or QApplication.instance()
        deadline = time.time() + timeout
        while self.pending() > 0 and time.time() < deadline:
            if app is not None:
                app.processEvents()
            time.sleep(0.005)
        return self.pending() == 0

    def shutdown(self, timeout=3.0, app=None):
        """优雅关闭：先排空已入队回调 → 关门 → 停定时器 → 断开信号。
        关门后新到的 post 计入 dropped()。返回是否排空成功。"""
        self.drain(timeout, app)
        self._closed = True
        for t in list(self._timers):
            t.stop()
            t.deleteLater()
        self._timers = []
        try:
            self._relay.disconnect(self._on_relay)
        except Exception:
            pass
        return self.pending() == 0

    # ---- Lua 侧挂载（lupa 运行时） ----
    def attach(self, L):
        """把 ``_PC_UI`` 表挂到 lupa 全局；Lua 侧即可 post 回调进 Qt 主线程。"""
        g = L.globals()
        g._pc_ui_post = self.post                 # bound method：Lua 可直接调
        g._pc_ui_post_delayed = self.post_delayed
        g._pc_ui_pending = self.pending
        g._pc_ui_dispatched = self.dispatched
        g._pc_ui_dropped = self.dropped
        g._pc_ui_close = self.shutdown
        L.execute(r'''
_PC_UI = {
  post         = function(fn, ...) return _pc_ui_post(fn, ...) end,
  post_delayed = function(ms, fn, ...) return _pc_ui_post_delayed(ms, fn, ...) end,
  pending      = function() return _pc_ui_pending() end,
  dispatched   = function() return _pc_ui_dispatched() end,
  dropped      = function() return _pc_ui_dropped() end,
  close        = function() return _pc_ui_close() end,
}
''')
        return L.eval('_PC_UI')
