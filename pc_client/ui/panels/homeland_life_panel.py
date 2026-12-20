# -*- coding: utf-8 -*-
"""pc_client/ui/panels/homeland_life_panel.py —— 家园生活产出 / 派遣面板（UI-05B）

数据由宿主从原版家园模型注入：

  * 食盒：``HomelandAttr('dinner')`` → ``set_dinner({rate,lv,times,...})``；
    点击「生活产出（食盒）」发 ``dinner_requested()``，宿主调原版
    ``FurnitureModel:dinner``（按 rate 档位改角色 qi/jing/neili 等属性）。
  * 派遣：``DispatchTaskManager:initTaskData`` → ``set_dispatches([...])``；
    选中后「派遣」发 ``dispatch_requested(taskId)``。
  * 管家/门客：``GuanJiaModel`` / ``MenKeModel`` 候选字段 →
    ``set_butler(dict)`` / ``set_guests([...])``。

面板只展示与发信号，不重写业务逻辑；图标走 ``AssetIcons``，缺资源纯文本降级。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class HomelandLifePanel(QWidget):
    """食盒生活产出 + 派遣任务 + 管家/门客字段。"""

    dinner_requested = pyqtSignal()
    dispatch_requested = pyqtSignal(str)    # task_id

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._dinner = {}
        self._dispatches = []
        self._selected_dispatch = None
        self._butler = {}
        self._guests = []

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('家园生活 / 派遣', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.dinner_lbl = QLabel('食盒：未设置', self)
        self.dinner_lbl.setStyleSheet('color: #e8e4d8;')
        head_text.addWidget(self.dinner_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)
        self.btn_dinner = QPushButton('生活产出（食盒）', self)
        left.addWidget(self.btn_dinner)

        self.dispatch_lbl = QLabel('派遣任务（0）', self)
        self.dispatch_lbl.setStyleSheet('color: #9aa0ab;')
        left.addWidget(self.dispatch_lbl)
        self.dispatch_list = QListWidget(self)
        self.dispatch_list.currentItemChanged.connect(self._on_dispatch_changed)
        left.addWidget(self.dispatch_list, 1)
        self.btn_dispatch = QPushButton('派遣', self)
        left.addWidget(self.btn_dispatch)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.butler_lbl = QLabel('管家：未设置', self)
        self.butler_lbl.setStyleSheet('color: #c9a86a;')
        self.butler_lbl.setWordWrap(True)
        right.addWidget(self.butler_lbl)
        self.guest_lbl = QLabel('门客候选（0）', self)
        self.guest_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.guest_lbl)
        self.guest_list = QListWidget(self)
        self.guest_list.setMaximumHeight(110)
        right.addWidget(self.guest_list)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_dinner.clicked.connect(self._on_dinner)
        self.btn_dispatch.clicked.connect(self._on_dispatch)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def dinner_info(self):
        return dict(self._dinner)

    def dispatches(self):
        return [dict(d) for d in self._dispatches]

    def selected_dispatch(self):
        return dict(self._selected_dispatch) if self._selected_dispatch else None

    def butler(self):
        return dict(self._butler)

    def guests(self):
        return [dict(g) for g in self._guests]

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_dinner(self, info):
        self._dinner = dict(info or {})
        if not self._dinner:
            self.dinner_lbl.setText('食盒：未设置')
            return
        self.dinner_lbl.setText('食盒：rate=%s lv=%s 剩余 %s 次（status=%s）' % (
            self._dinner.get('rate', '-'), self._dinner.get('lv', '-'),
            self._dinner.get('times', '-'), self._dinner.get('status', '-')))

    def set_dispatches(self, items):
        self._dispatches = [dict(x) for x in (items or [])]
        self._selected_dispatch = None
        self.dispatch_list.blockSignals(True)
        self.dispatch_list.clear()
        for d in self._dispatches:
            self.dispatch_list.addItem('%s  %s  次数 %s  预计 %ss' % (
                d.get('taskId', '?'), d.get('name', ''),
                d.get('count', '-'), d.get('estFinishTime', '-')))
        self.dispatch_list.blockSignals(False)
        self.dispatch_lbl.setText('派遣任务（%d）' % len(self._dispatches))

    def set_butler(self, info):
        self._butler = dict(info or {})
        if not self._butler:
            self.butler_lbl.setText('管家：未设置')
            return
        self.butler_lbl.setText('管家：%s  %s  %s  身价 %s %s  忠诚 %s' % (
            self._butler.get('name', '-'), self._butler.get('jobType', '-'),
            self._butler.get('sex', '-'), self._butler.get('price', '-'),
            self._butler.get('price_unit', ''), self._butler.get('defaultZhongCheng', '-')))

    def set_guests(self, items):
        self._guests = [dict(g) for g in (items or [])]
        self.guest_list.clear()
        for g in self._guests:
            self.guest_list.addItem('%s  %s  %s  身价 %s' % (
                g.get('mobanId', g.get('modal', '?')), g.get('name', ''),
                g.get('sex', ''), g.get('price', '-')))
        self.guest_lbl.setText('门客候选（%d）' % len(self._guests))

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    def select_dispatch(self, row):
        if row < 0 or row >= self.dispatch_list.count():
            return None
        self.dispatch_list.setCurrentRow(row)
        return self.selected_dispatch()

    # ------------------------------------------------------------------ 内部
    def _on_dispatch_changed(self, cur, _prev=None):
        row = self.dispatch_list.row(cur) if cur is not None else -1
        if row < 0 or row >= len(self._dispatches):
            self._selected_dispatch = None
            return
        d = self._dispatches[row]
        self._selected_dispatch = d
        self.detail.clear()
        self.detail.append_line('派遣：%s %s' % (d.get('taskId', '?'), d.get('name', '')),
                                color='#c9a86a', bold=True)
        for k, v in d.items():
            if isinstance(v, (dict, list)):
                continue
            self.detail.append_line('%s：%s' % (k, v))

    def _on_dinner(self):
        self.dinner_requested.emit()

    def _on_dispatch(self):
        d = self._selected_dispatch
        if not d:
            self.set_result('请先选择派遣任务')
            return
        self.dispatch_requested.emit(str(d.get('taskId', '')))
