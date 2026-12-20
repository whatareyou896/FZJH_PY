# -*- coding: utf-8 -*-
"""pc_client/ui/panels/activity_panel.py —— 活动/签到面板（UI-03）

数据由宿主从原版活动模型私服契约注入：``set_activities([{id,name,state,desc}])``。
签到/月卡领取经 ``claim_requested(activity_id)`` 回调宿主调原版领取入口，
不重写业务逻辑；结果经 ``set_result(text)`` 回填。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.widgets.rich_text import RichText
from ui.widgets.virtual_list import VirtualList

STATE_CN = {0: '未开放', 1: '可领取', 2: '已领取', 5: '已领取'}


class ActivityPanel(QWidget):
    """活动列表（签到/月卡）+ 领取按钮 + 结果提示。"""
    claim_requested = pyqtSignal(str)   # activity_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._activities = []
        self._selected = None
        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        left = QVBoxLayout()
        self.title_lbl = QLabel('活动（0）')
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        left.addWidget(self.title_lbl)
        self.list = VirtualList(self)
        self.list.clicked.connect(self._on_select)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标预览（无 assets 时纯文本降级）
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.btn_claim = QPushButton('领取奖励', self)
        right.addWidget(self.btn_claim)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)
        self.btn_claim.clicked.connect(self._on_claim)

    def set_activities(self, activities):
        self._activities = list(activities or [])
        self._selected = None
        self.list.set_rows([self._row(a) for a in self._activities])
        self.title_lbl.setText('活动（%d）' % len(self._activities))
        self.detail.clear()

    def activities(self):
        return list(self._activities)

    def selected_activity(self):
        return self._selected

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        """宿主注入资源图标（INT-04）；None → 纯文本降级。"""
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    @staticmethod
    def _row(a):
        return '%s [%s] %s' % (a.get('name', a.get('id')),
                             STATE_CN.get(a.get('state'), a.get('state', '?')),
                             a.get('desc', ''))

    def state_text(self, state):
        return STATE_CN.get(state, str(state))

    def _on_select(self, index):
        row = index.row()
        if 0 <= row < len(self._activities):
            a = self._activities[row]
            self._selected = a
            self.detail.clear()
            self.detail.append_line('活动：%s' % a.get('name', a.get('id')),
                                    color='#c9a86a', bold=True)
            self.detail.append_line('ID：%s' % a.get('id'))
            self.detail.append_line('状态：%s' % self.state_text(a.get('state')))
            self.detail.append_line('说明：%s' % a.get('desc', ''))

    def _on_claim(self):
        if self._selected is not None:
            self.claim_requested.emit(str(self._selected.get('id')))
