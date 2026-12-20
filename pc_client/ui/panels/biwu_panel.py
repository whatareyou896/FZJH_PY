# -*- coding: utf-8 -*-
"""pc_client/ui/panels/biwu_panel.py —— 比武擂台面板（UI-05C · 比武 PVP）

数据由宿主从原版比武链路注入（私服 127.0.0.1:7900 加密端点 / BiWu 模型字段）：
``set_status({on_stage, fid, renqi, current_cnt, win_times, ...})``、
``set_opponent({name, lv, menpai, fight_id, win_points, ...})``、
``set_rewards([...])``。

「上台 / 发起挑战 / 上报结果 / 领奖」只发信号（``join_requested`` /
``challenge_requested`` / ``report_requested`` / ``reward_requested``），
由宿主调原版 ``join_fight2`` / ``fight2/4`` / ``report_fight_result2`` /
``get_fight_reward_list`` + ``get_fight_reward``（离线模式 flag 由私服下发），
面板不重写业务逻辑，结果经 ``set_result`` / ``set_status`` / ``set_opponent``
/ ``set_rewards`` 回填。

图标走 ``AssetIcons``（读 pc_client/assets/index.json），缺资源纯文本降级；
不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class BiwuPanel(QWidget):
    """比武：上台 / 挑战 / 上报 / 领奖 + 对手与奖励展示。"""

    join_requested = pyqtSignal()             # 上台（join_fight2）
    challenge_requested = pyqtSignal(str)     # 挑战类型（默认 4 挑战）
    report_requested = pyqtSignal(str)        # 上报结果 win / lose
    reward_requested = pyqtSignal()           # 领奖（reward_list + reward）

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._status = {}
        self._opponent = {}
        self._rewards = []
        self._report_result = 'win'
        self._fight_type = '4'

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('比武 / 论剑擂台', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.status_lbl = QLabel('状态：未上台', self)
        self.status_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.status_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.opponent_lbl = QLabel('对手：未匹配', self)
        self.opponent_lbl.setStyleSheet('color: #c9a86a; font-weight: bold;')
        left.addWidget(self.opponent_lbl)
        self.opponent_view = RichText(self)
        left.addWidget(self.opponent_view, 1)

        btns = QVBoxLayout()
        row1 = QHBoxLayout()
        self.btn_join = QPushButton('上台', self)
        self.btn_challenge = QPushButton('发起挑战', self)
        row1.addWidget(self.btn_join)
        row1.addWidget(self.btn_challenge)
        btns.addLayout(row1)
        row2 = QHBoxLayout()
        self.btn_report = QPushButton('上报结果（win）', self)
        self.btn_reward = QPushButton('领奖', self)
        row2.addWidget(self.btn_report)
        row2.addWidget(self.btn_reward)
        btns.addLayout(row2)
        left.addLayout(btns)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.reward_lbl = QLabel('奖励列表（0）', self)
        self.reward_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.reward_lbl)
        self.reward_list = QListWidget(self)
        right.addWidget(self.reward_list, 1)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_join.clicked.connect(self._on_join)
        self.btn_challenge.clicked.connect(self._on_challenge)
        self.btn_report.clicked.connect(self._on_report)
        self.btn_reward.clicked.connect(self._on_reward)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def status(self):
        return dict(self._status)

    def opponent(self):
        return dict(self._opponent)

    def rewards(self):
        return list(self._rewards)

    def report_result(self):
        return self._report_result

    def fight_type(self):
        return self._fight_type

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_status(self, info):
        self._status = dict(info or {})
        st = self._status
        online = bool(st.get('on_stage'))
        parts = ['台上' if online else '未上台']
        if 'renqi' in st:
            parts.append('人气 %s' % st.get('renqi'))
        if 'current_cnt' in st:
            parts.append('回合 %s' % st.get('current_cnt'))
        if 'win_times' in st:
            parts.append('连胜 %s' % st.get('win_times'))
        if st.get('fid') is not None:
            parts.append('fid %s' % st.get('fid'))
        self.status_lbl.setText('状态：' + ' · '.join(parts))

    def set_opponent(self, info):
        self._opponent = dict(info or {})
        o = self._opponent
        self.opponent_view.clear()
        if not o:
            self.opponent_lbl.setText('对手：未匹配')
            return
        name = o.get('name') or '无名侠客'
        self.opponent_lbl.setText('对手：%s%s' % (
            name, ('（%s）' % o.get('menpai')) if o.get('menpai') else ''))
        for k in ('name', 'lv', 'menpai', 'family', 'fight_id', 'win_points',
                  'current_cnt', 'userid'):
            if k in o and isinstance(o.get(k), (str, int, float)):
                self.opponent_view.append_line('%s：%s' % (k, o.get(k)))

    def set_rewards(self, items):
        self._rewards = [str(x) for x in (items or [])]
        self.reward_list.clear()
        for it in self._rewards:
            self.reward_list.addItem(it)
        self.reward_lbl.setText('奖励列表（%d）' % len(self._rewards))

    def set_report_result(self, text):
        text = str(text or 'win')
        if text in ('win', 'lose', 'cancel', 'run'):
            self._report_result = text
            self.btn_report.setText('上报结果（%s）' % text)

    def set_fight_type(self, fight_type):
        self._fight_type = str(fight_type or '4')

    def set_detail(self, text):
        self.detail.clear()
        for line in str(text or '').splitlines():
            if line.strip():
                self.detail.append_line(line)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ------------------------------------------------------------------ 内部
    def _on_join(self):
        self.join_requested.emit()

    def _on_challenge(self):
        self.challenge_requested.emit(str(self._fight_type))

    def _on_report(self):
        self.report_requested.emit(str(self._report_result))

    def _on_reward(self):
        self.reward_requested.emit()
