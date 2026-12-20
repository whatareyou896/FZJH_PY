# -*- coding: utf-8 -*-
"""pc_client/ui/panels/community_panel.py —— 社区/聊天面板（UI-05G）

数据由宿主从原版 ``HomelandModel.ChatModel`` / 角色亲密度字段注入：
``set_channels(channels)`` + ``set_chat(messages, intimacy)``。
发消息经 ``send_requested(channel, text)`` 回调宿主，本面板只展示与发信号。

无完整社区 UI 模型（QA 审计），按「可打开 + 合法空态 + 角色亲密度真实写回读回」降级。
图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QPushButton, QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class CommunityPanel(QWidget):
    """频道列表 + 聊天消息 + 亲密度 + 发送入口。"""

    send_requested = pyqtSignal(str, str)   # (channel, text)

    CHANNELS = ('world', 'family', 'private')

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._channels = list(self.CHANNELS)
        self._messages = []
        self._intimacy = 0
        self._selected = None
        self._icons = AssetIcons()

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.list = QListWidget(self)
        self.list.itemClicked.connect(self._on_select)
        for c in self._channels:
            self.list.addItem(c)
        root.addWidget(self.list, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.intimacy_lbl = QLabel('亲密度：0', self)
        right.addWidget(self.intimacy_lbl)
        row = QHBoxLayout()
        self.input = QLineEdit(self)
        self.input.setPlaceholderText('输入消息…')
        row.addWidget(self.input, 1)
        self.btn_send = QPushButton('发送', self)
        row.addWidget(self.btn_send)
        right.addLayout(row)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_send.clicked.connect(self._on_send)

    # ---- 数据注入 ----
    def set_channels(self, channels):
        self._channels = list(channels or self.CHANNELS)
        self.list.clear()
        for c in self._channels:
            self.list.addItem(c)

    def channels(self):
        return list(self._channels)

    def set_chat(self, messages=None, intimacy=0):
        """messages: [{speaker,text}, ...]；intimacy: 角色亲密度。"""
        self._messages = list(messages or [])
        self._intimacy = intimacy
        self.detail.clear()
        for m in self._messages:
            self.detail.append_line('%s：%s' % (m.get('speaker', '?'), m.get('text', '')))
        self.intimacy_lbl.setText('亲密度：%s' % self._intimacy)
        if self._messages:
            pm = self._icons.avatar()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def chat(self):
        return list(self._messages)

    def intimacy(self):
        return self._intimacy

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _on_select(self, item):
        self._selected = item.text()

    def selected_channel(self):
        return self._selected

    def _on_send(self):
        text = self.input.text().strip()
        if text:
            self.send_requested.emit(self._selected or self.CHANNELS[0], text)
