# -*- coding: utf-8 -*-
"""pc_client/ui/panels/common_dialog.py —— 通用弹窗面板（UI-03）

复用 UI-01 的 DialogQueue（一次一弹、防重入、auto 应答可测）。面板提供
``info / confirm`` 便捷入口，``results()`` 返回 [(dialog_id, answer_key)]，
供宿主在无头验收中驱动和核对；不做动效。
"""
from __future__ import annotations

from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.widgets.dialog_queue import DialogQueue
from ui.widgets.rich_text import RichText


class CommonDialogPanel(QWidget):
    """通用提示/确认弹窗面板（基于 UI-01 DialogQueue）。"""

    def __init__(self, parent_window=None):
        super().__init__(parent_window)
        self._queue = DialogQueue(parent_window)
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.title_lbl = QLabel('通用弹窗', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        root.addWidget(self.title_lbl)
        self.log = RichText(self)
        root.addWidget(self.log, 1)
        row = QHBoxLayout()
        self.btn_info = QPushButton('提示', self)
        self.btn_confirm = QPushButton('确认', self)
        row.addWidget(self.btn_info)
        row.addWidget(self.btn_confirm)
        root.addLayout(row)
        self.btn_info.clicked.connect(self._demo_info)
        self.btn_confirm.clicked.connect(self._demo_confirm)

    # ---- 对外（宿主调用）----
    def info(self, title, text, auto='ok', on_result=None):
        did = self._queue.enqueue(title, text, buttons=[('确定', 'ok')],
                                  on_result=on_result, auto=auto)
        self.log.append_line('提示：%s — %s' % (title, text), color='#9aa0ab')
        return did

    def confirm(self, title, text, auto='ok', on_result=None):
        did = self._queue.confirm(title, text, on_result=on_result, auto=auto)
        self.log.append_line('确认：%s — %s' % (title, text), color='#9aa0ab')
        return did

    def results(self):
        return list(self._queue.results())

    def busy(self):
        return self._queue.busy()

    def queue(self):
        return self._queue

    # ---- 演示按钮（无头测试可直接触发）----
    def _demo_info(self):
        self.info('提示', '这是一条通用提示')

    def _demo_confirm(self):
        self.confirm('确认', '是否继续？')
