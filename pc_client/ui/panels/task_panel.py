# -*- coding: utf-8 -*-
"""pc_client/ui/panels/task_panel.py —— 任务列表/追踪面板（UI-03）

数据由宿主从原版 Task 模型注入：``set_tasks([{id,name,type,state,desc}])``、
``set_tracking(task)``。接取/提交经 ``accept_requested(task_id)`` /
``submit_requested(task_id)`` 回调宿主调原版 Task:acceptTask / submitTask，
不重写业务逻辑。state 数值照原版（6=ACCEPT / 7=TO_SUBMIT / 5=COOLDOWN）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.widgets.rich_text import RichText
from ui.widgets.virtual_list import VirtualList

STATE_CN = {0: '未接', 1: '进行中', 5: '已完成', 6: '已接取', 7: '可提交'}


class TaskPanel(QWidget):
    """任务列表（虚拟列表）+ 追踪详情 + 接取/提交按钮。"""
    accept_requested = pyqtSignal(str)   # task_id
    submit_requested = pyqtSignal(str)   # task_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tasks = []
        self._selected = None
        self._tracking = None
        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        self.title_lbl = QLabel('任务列表（0）')
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        left.addWidget(self.title_lbl)
        self.list = VirtualList(self)
        self.list.clicked.connect(self._on_select)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)   # 任务图标预览（无 assets 时纯文本降级）
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.track_lbl = QLabel('追踪：无', self)
        self.track_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.track_lbl)
        row = QHBoxLayout()
        self.btn_accept = QPushButton('接取', self)
        self.btn_submit = QPushButton('提交', self)
        row.addWidget(self.btn_accept)
        row.addWidget(self.btn_submit)
        right.addLayout(row)
        root.addLayout(right, 1)

        self.btn_accept.clicked.connect(self._on_accept)
        self.btn_submit.clicked.connect(self._on_submit)

    # ---- 数据 ----
    def set_tasks(self, tasks):
        self._tasks = list(tasks or [])
        self._selected = None
        self.list.set_rows([self._row(t) for t in self._tasks])
        self.title_lbl.setText('任务列表（%d）' % len(self._tasks))
        self.detail.clear()

    def set_tracking(self, task):
        self._tracking = dict(task or {})
        self.track_lbl.setText('追踪：%s' % (
            self._tracking.get('name', self._tracking.get('id', '无'))))

    def tasks(self):
        return list(self._tasks)

    def selected_task(self):
        return self._selected

    def tracking(self):
        return dict(self._tracking or {})

    def state_text(self, state):
        return STATE_CN.get(state, str(state))

    def set_icon_pixmap(self, pixmap):
        """宿主注入资源图标（INT-04）；None → 纯文本降级。"""
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    @staticmethod
    def _row(t):
        return '%s [%s] %s' % (t.get('name', t.get('id')),
                              STATE_CN.get(t.get('state'), t.get('state', '?')),
                              t.get('type', ''))

    # ---- 交互 ----
    def _on_select(self, index):
        row = index.row()
        if 0 <= row < len(self._tasks):
            t = self._tasks[row]
            self._selected = t
            self.detail.clear()
            self.detail.append_line('任务：%s' % t.get('name', t.get('id')),
                                    color='#c9a86a', bold=True)
            self.detail.append_line('ID：%s' % t.get('id'))
            self.detail.append_line('类型：%s' % t.get('type', '?'))
            self.detail.append_line('状态：%s' % self.state_text(t.get('state')))
            self.detail.append_line('说明：%s' % t.get('desc', ''))

    def _on_accept(self):
        if self._selected is not None:
            self.accept_requested.emit(str(self._selected.get('id')))

    def _on_submit(self):
        if self._selected is not None:
            self.submit_requested.emit(str(self._selected.get('id')))
