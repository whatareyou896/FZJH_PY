# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/dialog_queue.py —— 弹窗队列（一次一个，防重入，自动应答可测）（UI-01）

enqueue(title, text, buttons, on_result, auto) 入队；当前弹窗关闭后
经 QTimer.singleShot(0) 再弹下一个（同帧不递归 = 防重入）。
auto='ok' 之类的应答键仅供无头测试自动点击。

注：不用 QMessageBox（其 show() 在 offscreen 平台段错误，Qt 5.15.2 实测），
自绘 QDialog + QPushButton，风格随主题 QSS。
"""
from __future__ import annotations

from collections import deque

from PyQt5.QtCore import QObject, pyqtSignal, QTimer
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton,
                             QVBoxLayout)


class ConfirmDialog(QDialog):
    """title + text + 自定义按钮；answer() 返回应答键。"""

    def __init__(self, title, text, buttons, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self._answer = None
        self._keys = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(14)
        body = QLabel(text, self)
        body.setWordWrap(True)
        root.addWidget(body, 1)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        for text_, key in buttons:
            b = QPushButton(text_, self)
            b.clicked.connect(lambda _=False, k=key: self._pick(k))
            btn_row.addWidget(b)
            self._keys[b] = key
        root.addLayout(btn_row)
        if self._keys:
            next(iter(self._keys)).setDefault(True)

    def _pick(self, key):
        self._answer = key
        self.accept()

    def answer(self):
        return self._answer if self._answer is not None else 'close'

    def button_by_key(self, key):
        for b, k in self._keys.items():
            if k == key:
                return b
        return next(iter(self._keys)) if self._keys else None


class DialogQueue(QObject):
    result = pyqtSignal(str, str)  # (dialog_id, answer_key)

    def __init__(self, parent_window=None, auto_delay=150):
        super().__init__(parent_window)
        self._parent = parent_window
        self._queue = deque()
        self._current = None
        self._counter = 0
        self._auto_delay = int(auto_delay)
        self._results = []

    # ---- 对外 ----
    def enqueue(self, title, text, buttons=None, on_result=None, auto=None):
        """buttons: [(显示文本, 应答键), ...]；auto: 无头测试自动点的应答键。"""
        buttons = list(buttons or [('确定', 'ok')])
        self._counter += 1
        did = 'dlg-%d' % self._counter
        self._queue.append(dict(id=did, title=str(title), text=str(text),
                                buttons=buttons, on_result=on_result, auto=auto))
        if self._current is None:
            self._show_next()
        return did

    def confirm(self, title, text, on_result=None, auto=None):
        """二次确认便捷封装：确定(ok) / 取消(cancel)。"""
        return self.enqueue(title, text,
                            buttons=[('确定', 'ok'), ('取消', 'cancel')],
                            on_result=on_result, auto=auto)

    def busy(self):
        return self._current is not None or bool(self._queue)

    def results(self):
        return list(self._results)

    # ---- 内部 ----
    def _show_next(self):
        if self._current is not None or not self._queue:
            return
        spec = self._queue.popleft()
        dlg = ConfirmDialog(spec['title'], spec['text'], spec['buttons'], self._parent)
        self._current = dlg
        dlg.finished.connect(lambda code, s=spec, d=dlg: self._on_finished(s, d))
        dlg.show()
        if spec['auto'] is not None:
            target = dlg.button_by_key(spec['auto'])
            if target is not None:
                QTimer.singleShot(self._auto_delay, lambda b=target: b.click())

    def _on_finished(self, spec, dlg):
        key = dlg.answer() if dlg.result() == QDialog.Accepted else 'close'
        self._current = None
        self._results.append((spec['id'], key))
        try:
            if spec.get('on_result') is not None:
                spec['on_result'](spec['id'], key)
        except Exception:
            import traceback
            traceback.print_exc()
        self.result.emit(spec['id'], key)
        # 防重入：下一帧再弹
        QTimer.singleShot(0, self._show_next)
