# -*- coding: utf-8 -*-
"""pc_client/ui/main_window.py —— 主窗口：导航 + 面板栈 + 弹窗队列 + Toast（UI-01）

- 左侧导航 QListWidget + 中央 QStackedWidget（add_panel/show_panel）
- 内置 DialogQueue（一次一弹、防重入）与 Toast 便捷入口
- closeEvent → bridge.shutdown()（排空回调、停定时器）→ 干净退出
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QListWidget, QMainWindow,
                             QMessageBox, QWidget)

from ui.widgets.dialog_queue import DialogQueue
from ui.widgets.toast import Toast


class MainWindow(QMainWindow):
    closed = pyqtSignal()

    def __init__(self, bridge, title='仿江湖 · PC 客户端', parent=None):
        super().__init__(parent)
        self.bridge = bridge
        self.setWindowTitle(title)
        self.resize(1100, 720)
        self._panels = {}   # name -> (index, widget)

        central = QWidget(self)
        lay = QHBoxLayout(central)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)
        self.nav = QListWidget(central)
        self.nav.setFixedWidth(160)
        self.stack = self._make_stack(central)
        lay.addWidget(self.nav)
        lay.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.nav.currentRowChanged.connect(
            lambda row: self.stack.setCurrentIndex(row) if row >= 0 else None)

        self.dialogs = DialogQueue(self)
        self.statusBar().showMessage('就绪')

    def _make_stack(self, parent):
        from PyQt5.QtWidgets import QStackedWidget
        return QStackedWidget(parent)

    # ---- 面板管理 ----
    def add_panel(self, name, title, widget):
        if name in self._panels:
            raise KeyError('panel exists: %s' % name)
        self.nav.addItem(title)
        idx = self.stack.addWidget(widget)
        self._panels[name] = (idx, widget)
        if self.stack.count() == 1:
            self.nav.setCurrentRow(0)
        return idx

    def show_panel(self, name):
        if name not in self._panels:
            return False
        idx, _ = self._panels[name]
        self.nav.setCurrentRow(idx)
        self.stack.setCurrentIndex(idx)
        self.statusBar().showMessage('切换到 %s' % name)
        return True

    def panel(self, name):
        ent = self._panels.get(name)
        return ent[1] if ent else None

    def panel_names(self):
        return list(self._panels.keys())

    # ---- 弹窗 / Toast 便捷入口 ----
    def confirm(self, title, text, on_result=None, auto=None):
        """二次确认（排队弹窗）。"""
        return self.dialogs.confirm(title, text, on_result=on_result, auto=auto)

    def alert(self, title, text, on_result=None, auto=None):
        return self.dialogs.enqueue(title, text, on_result=on_result, auto=auto)

    def toast(self, text, ms=1800):
        return Toast.show_toast(self, text, ms)

    # ---- 退出 ----
    def closeEvent(self, event):
        # 优雅退出：关桥（停定时器 + 排空跨线程回调 + 断信号），再收窗
        try:
            if self.bridge is not None:
                self.bridge.shutdown(timeout=2.0)
        except Exception:
            import traceback
            traceback.print_exc()
        event.accept()
        self.closed.emit()
        super().closeEvent(event)
