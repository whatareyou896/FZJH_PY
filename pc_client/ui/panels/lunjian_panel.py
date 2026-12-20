# -*- coding: utf-8 -*-
"""pc_client/ui/panels/lunjian_panel.py —— 论剑面板（UI-05C · 比武 PVP）

论剑 = 人气榜 / 奖励预览 / 我的奖励 / 每日论剑统计 + 战报。数据由宿主从
原版比武链路（biwu.py 端点 / ``BiWu`` 模型）注入：

  * ``set_summary({renqi, rank, total, today_max_point})``
  * ``set_rankings([{sort, name, lv, menpai, renqi}])``  ← get_fight_board/2
  * ``set_notice(text)``                                ← get_fight_reward_notice
  * ``set_rewards([...])``                              ← get_fight_reward_list 字段
  * ``set_records([...])``                              ← get_fight_msg2 / 每日论剑统计

按钮只发信号：``refresh_requested(type)`` / ``notice_requested()`` /
``reward_info_requested()`` / ``record_requested(key)``，由宿主调原版端点，
面板不重写业务逻辑。图标走 ``AssetIcons``，缺资源纯文本降级；不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class LunjianPanel(QWidget):
    """论剑：人气榜 + 奖励预览 + 我的奖励 + 每日论剑统计/战报。"""

    refresh_requested = pyqtSignal(str)       # get_fight_board/{type}，默认 '2' 本周
    notice_requested = pyqtSignal()           # get_fight_reward_notice
    reward_info_requested = pyqtSignal()      # get_fight_reward_list
    record_requested = pyqtSignal(str)        # add_record/<key>

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._summary = {}
        self._rankings = []
        self._rewards = []
        self._records = []
        self._notice = ''
        self._record_key = ''
        self._board_type = '2'
        self._selected_rank = None

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('论剑（人气榜 / 奖励 / 每日统计）', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.summary_lbl = QLabel('本周人气 - · 名次 -', self)
        self.summary_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.summary_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.rank_lbl = QLabel('人气榜（0）', self)
        self.rank_lbl.setStyleSheet('color: #9aa0ab;')
        left.addWidget(self.rank_lbl)
        self.rank_list = QListWidget(self)
        self.rank_list.currentItemChanged.connect(self._on_rank_changed)
        left.addWidget(self.rank_list, 1)
        self.btn_refresh = QPushButton('刷新本周人气榜', self)
        left.addWidget(self.btn_refresh)
        self.detail = RichText(self)
        left.addWidget(self.detail, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.notice_lbl = QLabel('奖励预览', self)
        self.notice_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.notice_lbl)
        self.notice_view = RichText(self)
        right.addWidget(self.notice_view, 1)
        self.reward_lbl = QLabel('我的奖励（0）', self)
        self.reward_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.reward_lbl)
        self.reward_list = QListWidget(self)
        self.reward_list.setMaximumHeight(90)
        right.addWidget(self.reward_list)
        self.record_lbl = QLabel('论剑战报 / 统计（0）', self)
        self.record_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.record_lbl)
        self.record_list = QListWidget(self)
        self.record_list.setMaximumHeight(110)
        right.addWidget(self.record_list)
        btns = QHBoxLayout()
        self.btn_notice = QPushButton('奖励预览', self)
        self.btn_reward_info = QPushButton('我的奖励', self)
        self.btn_record = QPushButton('每日论剑统计', self)
        btns.addWidget(self.btn_notice)
        btns.addWidget(self.btn_reward_info)
        btns.addWidget(self.btn_record)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_refresh.clicked.connect(self._on_refresh)
        self.btn_notice.clicked.connect(self._on_notice)
        self.btn_reward_info.clicked.connect(self._on_reward_info)
        self.btn_record.clicked.connect(self._on_record)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def summary(self):
        return dict(self._summary)

    def rankings(self):
        return [dict(r) for r in self._rankings]

    def rewards(self):
        return list(self._rewards)

    def records(self):
        return list(self._records)

    def notice(self):
        return self._notice

    def record_key(self):
        return self._record_key

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_summary(self, info):
        self._summary = dict(info or {})
        s = self._summary
        parts = ['本周人气 %s' % s.get('renqi', '-'), '名次 %s' % s.get('rank', s.get('sort', '-'))]
        if s.get('total') is not None:
            parts.append('共 %s 人' % s.get('total'))
        if s.get('today_max_point') is not None:
            parts.append('今日最高 %s' % s.get('today_max_point'))
        self.summary_lbl.setText(' · '.join(parts))

    def set_rankings(self, rows):
        self._rankings = [dict(r) for r in (rows or [])]
        self._selected_rank = None
        self.rank_list.blockSignals(True)
        self.rank_list.clear()
        for r in self._rankings:
            self.rank_list.addItem('%s. %s  lv%s  %s  人气 %s' % (
                r.get('sort', '?'), r.get('name', ''), r.get('lv', '?'),
                r.get('menpai', ''), r.get('renqi', '?')))
        self.rank_list.blockSignals(False)
        self.rank_lbl.setText('人气榜（%d）' % len(self._rankings))

    def set_notice(self, text):
        self._notice = str(text or '')
        self.notice_view.clear()
        for line in self._notice.replace('?', '\n').splitlines():
            if line.strip():
                self.notice_view.append_line(line)

    def set_rewards(self, items):
        self._rewards = [str(x) for x in (items or [])]
        self.reward_list.clear()
        for it in self._rewards:
            self.reward_list.addItem(it)
        self.reward_lbl.setText('我的奖励（%d）' % len(self._rewards))

    def set_records(self, items):
        self._records = [str(x) for x in (items or [])]
        self.record_list.clear()
        for it in self._records:
            self.record_list.addItem(it)
        self.record_lbl.setText('论剑战报 / 统计（%d）' % len(self._records))

    def set_record_key(self, key):
        self._record_key = str(key or '')

    def set_board_type(self, board_type):
        self._board_type = str(board_type or '2')

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    def select_ranking(self, row):
        if row < 0 or row >= self.rank_list.count():
            return None
        self.rank_list.setCurrentRow(row)
        return dict(self._selected_rank) if self._selected_rank else None

    # ------------------------------------------------------------------ 内部
    def _on_rank_changed(self, cur, _prev=None):
        row = self.rank_list.row(cur) if cur is not None else -1
        if row < 0 or row >= len(self._rankings):
            self._selected_rank = None
            return
        r = self._rankings[row]
        self._selected_rank = r
        self.detail.clear()
        self.detail.append_line('论剑第 %s 名：%s' % (r.get('sort', '?'), r.get('name', '')),
                                color='#c9a86a', bold=True)
        for k, v in r.items():
            if isinstance(v, (dict, list)):
                continue
            self.detail.append_line('%s：%s' % (k, v))

    def _on_refresh(self):
        self.refresh_requested.emit(str(self._board_type))

    def _on_notice(self):
        self.notice_requested.emit()

    def _on_reward_info(self):
        self.reward_info_requested.emit()

    def _on_record(self):
        self.record_requested.emit(str(self._record_key))
