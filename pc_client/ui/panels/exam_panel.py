# -*- coding: utf-8 -*-
"""pc_client/ui/panels/exam_panel.py —— 科举面板（UI-05D）

数据由宿主从原版 ``Exam`` 模型/配置表注入：``set_exam(info)``（题目/场次/奖励）。
科举无完整运行时模型（MOD-10 仅验证可 require），按「可打开 + 合法空态」降级，
读取到的配置字段照常展示；开始答题经 ``start_requested()`` 回调宿主。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class ExamPanel(QWidget):
    """科举报考信息 + 题目/奖励展示 + 开始答题入口。"""

    start_requested = pyqtSignal()

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._info = {}
        self._icons = AssetIcons()

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        root.addWidget(self.icon_lbl)
        self.title_lbl = QLabel('科举 · 答题', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold; font-size: 16px;')
        root.addWidget(self.title_lbl)
        self.detail = RichText(self)
        root.addWidget(self.detail, 1)
        self.status_lbl = QLabel('状态：未报考', self)
        root.addWidget(self.status_lbl)
        self.btn_start = QPushButton('开始答题', self)
        self.btn_start.clicked.connect(self.start_requested.emit)
        root.addWidget(self.btn_start)
        self.result_lbl = QLabel('', self)
        root.addWidget(self.result_lbl)

    # ---- 数据注入 ----
    def set_exam(self, info):
        """info: {session, question_count, reward, ...}；空 dict=合法空态。"""
        self._info = dict(info or {})
        self.detail.clear()
        if self._info:
            for k, v in self._info.items():
                self.detail.append_line('%s：%s' % (k, v))
            self.status_lbl.setText('状态：可报考')
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)
        else:
            self.detail.append_line('（暂无科举场次数据）')
            self.status_lbl.setText('状态：未报考')

    def exam_info(self):
        return dict(self._info)

    def is_empty(self):
        return not bool(self._info)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()
