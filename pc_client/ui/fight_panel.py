# -*- coding: utf-8 -*-
"""pc_client/ui/fight_panel.py —— 战斗演出面板（UI-04）

把 FightView 包成面板：结算用自绘 QDialog（避开 QMessageBox 在 offscreen 段错误），
提供宿主可调用的 ``on_snapshot``（由 UiBridge 主线程派发）与 ``show_result``。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton,
                             QVBoxLayout, QWidget)

from ui.fight_view import FightView


class ResultDialog(QDialog):
    """战斗结算弹窗（自绘 QDialog — 不用 QMessageBox）。"""
    def __init__(self, result, parent=None):
        super().__init__(parent)
        self.setWindowTitle('战斗结算')
        self.setModal(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 14)
        title = QLabel('战斗结束', self)
        title.setStyleSheet('font-size: 18px; color: #d4af6a; font-weight: bold;')
        lay.addWidget(title)
        result_text = {
            'WIN': '胜利', 'LOSE': '败北', 'RUNAWAY': '逃跑', 'NO_WINNER': '平局',
        }.get(str(result.get('result', '')), str(result.get('result', '?')))
        lay.addWidget(QLabel('结果：%s' % result_text, self))
        lay.addWidget(QLabel('帧数：%s' % result.get('frame', '?'), self))
        for p in result.get('playersStatus') or []:
            lay.addWidget(QLabel('%s  气血 %s/%s  内力 %s' % (
                p.get('uid', '?'), p.get('qi', 0), p.get('qiMax', 0), p.get('neili', 0)), self))
        btn = QPushButton('确定', self)
        btn.clicked.connect(self.accept)
        lay.addWidget(btn)
        self.auto_delay = None


class FightPanel(QWidget):
    """战斗演出面板：FightView + 结算弹窗。"""
    result_shown = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = FightView(self)
        self._dialog = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._view, 1)
        self._view.finished.connect(self._on_finish)

    # ---- 转发控制 ----
    def view(self):
        return self._view

    def set_speed(self, speed):
        self._view.set_speed(speed)

    def toggle_auto(self):
        self._view.toggle_auto()

    def skip(self):
        self._view.skip()

    def on_snapshot(self, snap):
        """主线程入口（UiBridge 派发）：把后台帧快照喂给演出视图。"""
        self._view.push_snapshot(snap)

    def on_result(self, result):
        """主线程入口：战斗结束结算。"""
        self._view.set_result(result)
        # 演出队列空时 _tick 会触发 finished；无头测试可直接 show_result
        if self._view.pending() == 0:
            self._on_finish(result)

    def _on_finish(self, result):
        self.result_shown.emit(result)
        self.show_result(result)

    def show_result(self, result):
        """弹结算窗（自绘 QDialog，offscreen 安全）。"""
        if self._dialog is not None:
            return self._dialog
        self._dialog = ResultDialog(result, self)
        self._dialog.show()
        return self._dialog

    # ---- 状态 ----
    def result_text(self):
        return self._dialog.windowTitle() if self._dialog else ''

    def dialog(self):
        return self._dialog
