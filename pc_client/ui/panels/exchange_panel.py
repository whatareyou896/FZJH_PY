# -*- coding: utf-8 -*-
"""pc_client/ui/panels/exchange_panel.py —— 活动兑换面板（UI-05F · 经济长尾）

数据由宿主从私服 127.0.0.1:7900 活动契约注入（周年登录有礼 / 每日充值奖励，
对应原版 ``AnniversaryLoginReward`` 与 ``ZhouNianQingChongZhiLayer`` 的读表字段）：

* ``set_title(act_name)`` / ``set_desc(detail_desc)``
* ``set_login_rewards([{rid,day,state,reward_text}])``（state: 0 未解锁/1 可领/2 已领）
* ``set_charge_rewards([{date,is_received,reward_text}])``（is_received: 0/1/2）

「领取登录奖励 / 领取充值奖励 / 刷新」只发信号：``claim_requested(rid)`` /
``charge_claim_requested(date)`` / ``refresh_requested()``，由宿主走真实端点
``get_anniversary_login_reward`` / ``get_anniversary_reward`` 并按原版模型回调
把奖励 ``role:addItemCount(v.id, v.num)`` 入包；面板不重写业务逻辑，结果经
``set_login_rewards`` / ``set_charge_rewards`` / ``set_result`` 回填。

图标走 ``AssetIcons``，缺资源纯文本降级；不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText

LOGIN_STATE_CN = {0: '未解锁', 1: '可领取', 2: '已领取'}
CHARGE_STATE_CN = {0: '未达成', 1: '可领取', 2: '已领取'}


class ExchangePanel(QWidget):
    """活动兑换：登录有礼 + 每日充值奖励两张表 + 领取/刷新入口。"""

    claim_requested = pyqtSignal(str)          # rid（登录有礼）
    charge_claim_requested = pyqtSignal(str)   # date（每日充值奖励）
    refresh_requested = pyqtSignal()

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._title = ''
        self._desc = ''
        self._login = []
        self._charge = []
        self._sel_login = None
        self._sel_charge = None

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        self.title_lbl = QLabel('活动兑换', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head.addWidget(self.title_lbl, 1)
        left.addLayout(head)

        self.login_lbl = QLabel('登录有礼（0）', self)
        self.login_lbl.setStyleSheet('color: #9aa0ab;')
        left.addWidget(self.login_lbl)
        self.login_list = QListWidget(self)
        self.login_list.currentRowChanged.connect(self._on_login_row)
        left.addWidget(self.login_list, 1)

        self.charge_lbl = QLabel('每日充值奖励（0）', self)
        self.charge_lbl.setStyleSheet('color: #9aa0ab;')
        left.addWidget(self.charge_lbl)
        self.charge_list = QListWidget(self)
        self.charge_list.currentRowChanged.connect(self._on_charge_row)
        left.addWidget(self.charge_list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        row1 = QHBoxLayout()
        self.btn_claim = QPushButton('领取登录奖励', self)
        self.btn_charge_claim = QPushButton('领取充值奖励', self)
        row1.addWidget(self.btn_claim)
        row1.addWidget(self.btn_charge_claim)
        right.addLayout(row1)
        self.btn_refresh = QPushButton('刷新', self)
        right.addWidget(self.btn_refresh)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_claim.clicked.connect(self._on_claim)
        self.btn_charge_claim.clicked.connect(self._on_charge_claim)
        self.btn_refresh.clicked.connect(self._on_refresh)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def title_text(self):
        return self.title_lbl.text()

    def login_rewards(self):
        return [dict(x) for x in self._login]

    def charge_rewards(self):
        return [dict(x) for x in self._charge]

    def selected_login(self):
        return dict(self._sel_login) if self._sel_login else None

    def selected_charge(self):
        return dict(self._sel_charge) if self._sel_charge else None

    def result_text(self):
        return self.result_lbl.text()

    @staticmethod
    def login_state_text(state):
        return LOGIN_STATE_CN.get(state, str(state))

    @staticmethod
    def charge_state_text(state):
        return CHARGE_STATE_CN.get(state, str(state))

    # ------------------------------------------------------------------ 注入
    def set_title(self, act_name='', desc=''):
        self._title = str(act_name or '')
        self._desc = str(desc or '')
        self.title_lbl.setText('活动兑换 · %s' % self._title if self._title else '活动兑换')

    def set_login_rewards(self, rows):
        self._login = [dict(r) for r in (rows or [])]
        self._sel_login = None
        self.login_list.blockSignals(True)
        self.login_list.clear()
        for r in self._login:
            self.login_list.addItem(self._login_row(r))
        self.login_list.setCurrentRow(-1)
        self.login_list.blockSignals(False)
        self.login_lbl.setText('登录有礼（%d）' % len(self._login))

    def set_charge_rewards(self, rows):
        self._charge = [dict(r) for r in (rows or [])]
        self._sel_charge = None
        self.charge_list.blockSignals(True)
        self.charge_list.clear()
        for r in self._charge:
            self.charge_list.addItem(self._charge_row(r))
        self.charge_list.setCurrentRow(-1)
        self.charge_list.blockSignals(False)
        self.charge_lbl.setText('每日充值奖励（%d）' % len(self._charge))

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ------------------------------------------------------------------ 选择
    @staticmethod
    def _login_row(r):
        return '登录第%s天 [%s] %s' % (
            r.get('day', '?'), LOGIN_STATE_CN.get(r.get('state'), r.get('state', '?')),
            r.get('reward_text', ''))

    @staticmethod
    def _charge_row(r):
        return '%s [%s] %s' % (
            r.get('date', '?'),
            CHARGE_STATE_CN.get(r.get('is_received'), r.get('is_received', '?')),
            r.get('reward_text', ''))

    def select_login(self, key):
        """按索引或 rid 选中登录有礼条目；返回选中的 dict。"""
        row = -1
        if isinstance(key, int):
            row = key
        else:
            for i, r in enumerate(self._login):
                if str(r.get('rid')) == str(key):
                    row = i
                    break
        if not (0 <= row < len(self._login)):
            return None
        self.login_list.blockSignals(True)
        self.login_list.setCurrentRow(row)
        self.login_list.blockSignals(False)
        self._show_login(row)
        return self.selected_login()

    def select_charge(self, key):
        """按索引或 date 选中每日充值奖励条目；返回选中的 dict。"""
        row = -1
        if isinstance(key, int):
            row = key
        else:
            for i, r in enumerate(self._charge):
                if str(r.get('date')) == str(key):
                    row = i
                    break
        if not (0 <= row < len(self._charge)):
            return None
        self.charge_list.blockSignals(True)
        self.charge_list.setCurrentRow(row)
        self.charge_list.blockSignals(False)
        self._show_charge(row)
        return self.selected_charge()

    def _on_login_row(self, row):
        if 0 <= row < len(self._login):
            self._show_login(row)

    def _on_charge_row(self, row):
        if 0 <= row < len(self._charge):
            self._show_charge(row)

    def _show_login(self, row):
        r = self._login[row]
        self._sel_login = r
        self.detail.clear()
        self.detail.append_line('登录有礼：第%s天' % r.get('day', '?'),
                                color='#c9a86a', bold=True)
        self.detail.append_line('奖励ID：%s' % r.get('rid', '?'))
        self.detail.append_line('状态：%s' % self.login_state_text(r.get('state')))
        self.detail.append_line('奖励：%s' % r.get('reward_text', ''))

    def _show_charge(self, row):
        r = self._charge[row]
        self._sel_charge = r
        self.detail.clear()
        self.detail.append_line('每日充值奖励：%s' % r.get('date', '?'),
                                color='#c9a86a', bold=True)
        self.detail.append_line('状态：%s' % self.charge_state_text(r.get('is_received')))
        self.detail.append_line('奖励：%s' % r.get('reward_text', ''))

    # ------------------------------------------------------------------ 动作
    def _on_claim(self):
        if self._sel_login is not None:
            self.claim_requested.emit(str(self._sel_login.get('rid')))

    def _on_charge_claim(self):
        if self._sel_charge is not None:
            self.charge_claim_requested.emit(str(self._sel_charge.get('date')))

    def _on_refresh(self):
        self.refresh_requested.emit()
