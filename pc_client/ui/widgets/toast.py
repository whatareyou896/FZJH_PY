# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/toast.py —— 非阻塞提示（父窗口底部居中，自动消隐）（UI-01）"""
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QLabel


class Toast(QLabel):
    """轻提示：Toast.show(parent, text, ms)。到期隐藏并 deleteLater。"""
    _active = []  # 类级引用，防 GC；测试可查 active_count()

    def __init__(self, parent, text, ms=1800):
        super().__init__(str(text), parent)
        self.setStyleSheet(
            'background-color: rgba(38,41,47,235); color: #e8e4d8; '
            'border: 1px solid #c9a86a; border-radius: 6px; '
            'padding: 6px 18px; font-size: 13px;')
        self.adjustSize()
        pw = max(parent.width() if parent else 0, 120)
        ph = max(parent.height() if parent else 0, 80)
        x = max((pw - self.width()) // 2, 8)
        y = max(ph - self.height() - 24, 8)
        self.move(x, y)
        self.show()
        self.raise_()
        Toast._active.append(self)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._expire)
        self._timer.start(int(ms))

    def _expire(self):
        self.hide()
        try:
            Toast._active.remove(self)
        except ValueError:
            pass
        self.deleteLater()

    def cancel(self):
        if self._timer.isActive():
            self._timer.stop()
        self._expire()

    # ---- 类接口 ----
    @classmethod
    def show_toast(cls, parent, text, ms=1800):
        return cls(parent, text, ms)

    @classmethod
    def active_count(cls):
        return len(cls._active)
