# -*- coding: utf-8 -*-
"""pc_client/ui/panels/settings_panel.py —— 设置/存档导出导入面板（UI-03）

存档导出为 ``fzjh_save_*.zip``、导入支持 PC 备份包 / 官服账号 v2 包。
导出/导入经 ``export_requested(path)`` / ``import_requested(path)`` 回调宿主调
原版 ``Storage.export_zip / import_zip + apply_role_data``，不重写业务逻辑；
结果经 ``set_result(text)`` 回填。路径由宿主注入（不写死盘符）。
"""
from __future__ import annotations

import os

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QVBoxLayout, QWidget)

from ui.widgets.rich_text import RichText


class SettingsPanel(QWidget):
    """存档导出/导入 + 设置项展示。"""
    export_requested = pyqtSignal(str)   # zip_path
    import_requested = pyqtSignal(str)   # zip_path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_export = None
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        self.title_lbl = QLabel('设置 / 存档', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold; font-size: 16px;')
        root.addWidget(self.title_lbl)

        self.info = RichText(self)
        root.addWidget(self.info, 1)

        row = QHBoxLayout()
        self.path_edit = QLineEdit(self)
        self.path_edit.setPlaceholderText('存档 zip 路径（宿主注入）')
        row.addWidget(self.path_edit, 1)
        root.addLayout(row)

        btns = QHBoxLayout()
        self.btn_export = QPushButton('导出存档 zip', self)
        self.btn_import = QPushButton('导入存档 zip', self)
        btns.addWidget(self.btn_export)
        btns.addWidget(self.btn_import)
        root.addLayout(btns)

        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        root.addWidget(self.result_lbl)

        self.btn_export.clicked.connect(self._on_export)
        self.btn_import.clicked.connect(self._on_import)

    def set_info(self, lines):
        self.info.clear()
        for line in (lines or []):
            self.info.append_line(str(line))

    def set_path(self, path):
        self.path_edit.setText(str(path or ''))

    def path(self):
        return self.path_edit.text().strip()

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_last_export(self, path):
        self._last_export = path

    def last_export(self):
        return self._last_export

    @staticmethod
    def default_zip_name(ts=None):
        import time
        return 'fzjh_save_%d.zip' % (int(ts) if ts else int(time.time()))

    def _on_export(self):
        p = self.path()
        if p:
            self.export_requested.emit(p)

    def _on_import(self):
        p = self.path()
        if p:
            self.import_requested.emit(p)
