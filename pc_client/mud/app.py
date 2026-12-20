# -*- coding: utf-8 -*-
"""mud/app.py —— 原版风格文字 MUD 主窗口（对齐原版运行截图）

布局对照 tupian/ditu.png、对话.png、zhuye.png：
  顶栏：状态 | 房间名 | 离开
  中区：水墨云纹黑底
        · 房间描述（青色宋体）
        · "这里有以下出口:" + 出口节点图（当前房间青框、相邻房间白框灰边 + 连线，可点击）
        · "这里有:" + 黄绿 NPC 按钮（原版 btn-brown 底）
        · 任务引导行（接取 / 交还，黄绿按钮）
  底栏：滚动日志（青色/彩色，宋体）
  弹层：NPC 对话（半透明遮罩 + 居中标题 + 描述/台词 + 竖排黄绿按钮）
        状态面板（角色属性 + 当前任务）

用法：
  D:/software/python/python pc_client/mud/app.py
  QT_QPA_PLATFORM=offscreen QT_QPA_FONTDIR=C:/Windows/Fonts D:/software/python/python pc_client/mud/app.py --smoke
"""
from __future__ import annotations

import os
import sys

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PC not in sys.path:
    sys.path.insert(0, PC)

from PyQt5.QtCore import Qt, QRect, QSize, pyqtSignal                 # noqa: E402
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QPixmap        # noqa: E402
from PyQt5.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
                             QPushButton, QTextEdit, QVBoxLayout,
                             QWidget)                                 # noqa: E402

from mud.engine import MudEngine                                      # noqa: E402
from mud.widgets import (C_CYAN, C_CYAN_DIM, C_GOLD, C_GRAY, C_WHITE,  # noqa: E402
                         LinkButton, YuButton, draw_cloud_backdrop,
                         draw_outline_text, plain_text, ui_pix)

SMOKE = '--smoke' in sys.argv

STYLE = '''
QWidget#root { background: #030303; }
QLabel { color: #d8d8d8; }
QTextEdit#log { background: #020202; border: none; border-top: 1px solid #3a3a3a;
                padding: 6px 14px; color: #8fd6d8; }
QScrollBar:vertical { background: #0a0a0a; width: 6px; }
QScrollBar::handle:vertical { background: #333; border-radius: 3px; }
'''


def _esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('\n', '<br>'))


def _log_color(line):
    t = str(line)
    if any(k in t for k in ('伤害', '气血', '挫', '败')):
        return '#e06c5a'
    if any(k in t for k in ('任务', '获得', '奖励', '战利品')):
        return '#e7c15a'
    if any(k in t for k in ('离开', '没有路', '空无一人')):
        return '#9a9a9a'
    if any(k in t for k in ('战斗结束', '逻辑帧', '战报', '第 ')):
        return '#b9b9b9'
    return '#7fd6d8'


class Backdrop(QWidget):
    """黑底 + 水墨云纹背景层。"""

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#030303'))
        draw_cloud_backdrop(p, self.rect(), 0.07)


class MapGraph(QWidget):
    """出口节点图：当前房间居中青框，邻居白框 + 连线（对齐 ditu.png）。"""

    goRequested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(200)
        self.cur_name = ''
        self.exits = []
        self._cur_rect = QRect()
        self._nb = []          # [(QRect, dir, name)]
        self._hover = None
        self.setMouseTracking(True)

    def set_room(self, name, exits):
        self.cur_name = name or ''
        self.exits = list(exits or [])
        self._relayout()
        self.update()

    def resizeEvent(self, e):
        self._relayout()

    def _relayout(self):
        # 按原版截图：左出口水平向左、右出口水平向右、上出口右上斜、下出口右下斜
        # 尺寸/间距随控件宽高自适应（PC 宽屏）
        W, H = max(1, self.width()), max(1, self.height())
        cx, cy = W / 2.0, H / 2.0
        cw = max(150, min(224, int(W * 0.21)))
        ch = 54
        nw = max(110, min(178, int(W * 0.16)))
        nh = 44
        self._cur_rect = QRect(int(cx - cw / 2), int(cy - ch / 2), cw, ch)
        self._nb = []
        gap = max(40, min(150, int(W * 0.07)))
        dy = max(58, min(96, int(H * 0.30)))
        pos = {
            'left': (cx - cw / 2 - gap - nw / 2, cy),
            'right': (cx + cw / 2 + gap + nw / 2, cy),
            'up': (cx + cw / 2 + gap + nw / 2, cy - dy),
            'down': (cx + cw / 2 + gap + nw / 2, cy + dy),
        }
        for ex in self.exits:
            d = ex['dir']
            x, y = pos.get(d, pos['down'])
            x = max(nw / 2 + 2, min(W - nw / 2 - 2, x))
            y = max(nh / 2 + 4, min(H - nh / 2 - 4, y))
            r = QRect(int(x - nw / 2), int(y - nh / 2), nw, nh)
            self._nb.append((r, d, ex.get('name', d)))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        cr = self._cur_rect
        cc = cr.center()
        # 连线（先画线，再画框盖住中段）
        p.setPen(QPen(QColor(C_CYAN_DIM), 2))
        for r, d, name in self._nb:
            p.drawLine(cc, r.center())
        # 当前房间：青框青字
        p.setBrush(QColor(3, 12, 14))
        p.setPen(QPen(QColor('#2ec9d2'), 1.6))
        p.drawRect(cr)
        draw_outline_text(p, cr, self.cur_name, px=(18 if self.width() >= 620 else 17), color='#3fd8e0',
                          outline_w=0, family='SimSun', bold=True)
        # 相邻房间：灰框白字（hover 金色）
        for r, d, name in self._nb:
            hot = (d == self._hover)
            p.setBrush(QColor(12, 18, 12) if hot else QColor(4, 8, 8))
            p.setPen(QPen(QColor(C_GOLD) if hot else QColor('#8f8f8f'), 1.4))
            p.drawRect(r)
            draw_outline_text(p, r, name, px=(16 if self.width() >= 620 else 15),
                              color=C_GOLD if hot else '#e6e6e6',
                              outline_w=0, family='SimSun')

    def mouseMoveEvent(self, e):
        h = None
        for r, d, name in self._nb:
            if r.contains(e.pos()):
                h = d
                break
        if h != self._hover:
            self._hover = h
            self.setCursor(Qt.PointingHandCursor if h else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, e):
        self._hover = None
        self.setCursor(Qt.ArrowCursor)
        self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        for r, d, name in self._nb:
            if r.contains(e.pos()):
                self.goRequested.emit(d)
                return


class Overlay(QWidget):
    """全窗遮罩浮层基类。"""

    def __init__(self, parent=None, dim=200):
        super().__init__(parent)
        self._dim = dim
        self.setGeometry(parent.rect() if parent else QRect(0, 0, 560, 900))

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, self._dim))


class DialogOverlay(Overlay):
    """NPC 对话浮层（对齐 对话.png：压暗 + 居中标题 + 描述 + 竖排黄绿按钮）。"""

    action = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent, dim=228)
        self.dialog = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 24, 0, 24)
        self.box = QWidget(self)
        self.box.setMaximumWidth(760)
        self.box.setStyleSheet('background:transparent;')
        lay = QVBoxLayout(self.box)
        lay.setContentsMargins(28, 12, 28, 12)
        lay.setSpacing(14)

        self.lbl_title = QLabel('', self)
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet('color:#f2f2f2; font-family:"SimSun"; '
                                     'font-size:22px; font-weight:bold; background:transparent;')

        self.lbl_desc = QLabel('', self)
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setTextFormat(Qt.RichText)
        self.lbl_desc.setStyleSheet('color:#e8e8e8; font-family:"SimSun"; font-size:16px; '
                                    'background:transparent;')

        self.btn_box = QWidget(self)
        self.btn_box.setStyleSheet('background:transparent;')
        self.btn_lay = QVBoxLayout(self.btn_box)
        self.btn_lay.setContentsMargins(0, 0, 0, 0)
        self.btn_lay.setSpacing(10)

        lay.addWidget(self.lbl_title)
        lay.addWidget(self.lbl_desc)
        lay.addSpacing(6)
        lay.addWidget(self.btn_box, 0, Qt.AlignHCenter)
        outer.addStretch(1)
        outer.addWidget(self.box, 0, Qt.AlignHCenter)
        outer.addStretch(2)

    def _fit_width(self):
        pw = self.parentWidget().width() if self.parentWidget() else self.width()
        bw = max(360, min(760, pw - 120))
        self.box.setFixedWidth(bw)
        lw = bw - 56
        self.lbl_desc.setFixedWidth(lw)
        # 富文本 QLabel 的 heightForWidth 在 AlignHCenter 布局里不会自动套用，显式设高
        h = self.lbl_desc.heightForWidth(lw)
        if h and h > 0:
            self.lbl_desc.setFixedHeight(h + 4)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit_width()

    def show_dialog(self, dlg, lines=None):
        self.dialog = dlg
        self.setGeometry(self.parentWidget().rect())
        self.lbl_title.setText(dlg.get('name', ''))
        parts = []
        desc = dlg.get('desc') or ''
        if desc:
            parts.append('<span style="color:#e8e8e8">%s</span>' % _esc(desc))
        for ln in (lines or dlg.get('lines') or []):
            s = plain_text(str(ln))
            if s.startswith('（'):
                parts.append('<span style="color:#e7c15a">%s</span>' % _esc(s))
            else:
                parts.append('<span style="color:#7fd6d8">“%s”</span>' % _esc(s))
        self.lbl_desc.setText('<div style="line-height:150%%">%s</div>' % '<br>'.join(parts))
        self._fit_width()
        while self.btn_lay.count():
            it = self.btn_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        for key, label in (dlg.get('options') or []):
            b = YuButton(label, self.btn_box, px=17, height=54)
            b.setFixedWidth(176)
            b.clicked.connect(lambda _=False, k=key: self.action.emit(k))
            self.btn_lay.addWidget(b)
        self.btn_box.adjustSize()
        self.show()
        self.raise_()


class StatusOverlay(Overlay):
    """状态面板（对齐 zhuye.png：头像 + 属性列表 + 任务 + 关闭）。"""

    action = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent, dim=255)
        self._snap = {}
        self._quest = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 18, 0, 22)
        self.box = QWidget(self)
        self.box.setMaximumWidth(860)
        self.box.setStyleSheet('background:transparent;')
        outer.addWidget(self.box, 1, Qt.AlignHCenter)
        lay = QVBoxLayout(self.box)
        lay.setContentsMargins(28, 0, 28, 0)
        lay.setSpacing(10)

        # 顶部：活动 | 设置（原版顶栏装饰）
        top = QHBoxLayout()
        l1 = QLabel('状态', self)
        l1.setStyleSheet('color:#f0f0f0; font-family:"SimSun"; font-size:19px; background:transparent;')
        l2 = QLabel('设置', self)
        l2.setStyleSheet('color:#b0b0b0; font-family:"SimSun"; font-size:19px; background:transparent;')
        top.addWidget(l1)
        top.addStretch(1)
        top.addWidget(l2)
        lay.addLayout(top)

        # 名称 + 头像
        head_row = QHBoxLayout()
        self.lbl_name = QLabel('', self)
        self.lbl_name.setStyleSheet('color:#d9b44a; font-family:"SimSun"; font-size:20px; '
                                    'font-weight:bold; background:transparent;')
        head_row.addWidget(self.lbl_name, 0, Qt.AlignTop)
        head_row.addStretch(1)
        self.lbl_head = QLabel(self)
        self.lbl_head.setFixedSize(104, 104)
        self.lbl_head.setAlignment(Qt.AlignCenter)
        pm = ui_pix('status_head.png')
        if pm.isNull():
            hp = os.path.join(PC, 'assets', 'fight', 'head', 'nan_nan_head1.png')
            pm = QPixmap(hp) if os.path.isfile(hp) else QPixmap()
        if not pm.isNull():
            self.lbl_head.setPixmap(pm.scaled(100, 100, Qt.KeepAspectRatio,
                                              Qt.SmoothTransformation))
        self.lbl_head.setStyleSheet('border:2px solid #d9b44a; background:#111;')
        head_row.addWidget(self.lbl_head)
        side = QLabel('属\n性', self)
        side.setAlignment(Qt.AlignCenter)
        side.setStyleSheet('color:#d9b44a; font-family:"SimSun"; font-size:15px; '
                           'background:transparent;')
        head_row.addWidget(side, 0, Qt.AlignVCenter)
        lay.addLayout(head_row)

        self.lbl_attrs = QLabel('', self)
        self.lbl_attrs.setTextFormat(Qt.RichText)
        self.lbl_attrs.setStyleSheet('background:transparent;')
        lay.addWidget(self.lbl_attrs)

        self.quest_box = QWidget(self)
        self.quest_box.setStyleSheet('background:transparent;')
        self.quest_lay = QHBoxLayout(self.quest_box)
        self.quest_lay.setContentsMargins(0, 6, 0, 0)
        self.quest_lay.setSpacing(10)
        lay.addWidget(self.quest_box)

        lay.addStretch(1)
        self.btn_close = YuButton('关闭', self, px=17, height=54)
        self.btn_close.setFixedWidth(176)
        self.btn_close.clicked.connect(lambda: self.action.emit('close'))
        lay.addWidget(self.btn_close, 0, Qt.AlignHCenter)

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#040404'))
        # 原版水墨月夜底图（压得很淡）
        pm = ui_pix('paper_moon.png')
        if not pm.isNull():
            h = int(self.height() * 0.66)
            w = int(pm.width() * h / float(pm.height()))
            p.save()
            p.setOpacity(0.28)
            p.drawPixmap(self.width() - w + 60, self.height() - h + 40,
                         pm.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
            p.restore()

    def show_status(self, snap, quest=None):
        self._snap = snap or {}
        self._quest = quest
        s = self._snap
        self.lbl_name.setText('【江湖名士】 %s' % (s.get('name') or ''))
        rows = [
            ('精力', '%s/%s' % (s.get('jing'), s.get('jingMax'))),
            ('气血', '%s/%s' % (s.get('qi'), s.get('qiMax'))),
            ('内力', '%s/%s' % (s.get('neili'), s.get('neiliMax'))),
            ('经验', '%s' % (s.get('exp'),)),
            ('潜能', '%s' % (s.get('pot'),)),
            ('等级', '%s' % (s.get('lv'),)),
            ('金钱', '%s' % (s.get('money'),)),
        ]
        html = []
        for k, v in rows:
            html.append('<tr><td style="color:#bdbdbd; padding:3px 0;">『%s』</td>'
                        '<td style="color:#f0f0f0; padding:3px 0 3px 8px;">%s</td></tr>' % (k, _esc(v)))
        self.lbl_attrs.setText(
            '<table style="font-family:\'SimSun\'; font-size:17px;" cellspacing="0">%s</table>'
            % ''.join(html))
        # 任务行
        while self.quest_lay.count():
            it = self.quest_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        q = quest or {}
        qtxt = '当前任务：%s' % (q.get('name') or '无')
        ql = QLabel(qtxt, self.quest_box)
        ql.setStyleSheet('color:#e7c15a; font-family:"SimSun"; font-size:16px; background:transparent;')
        self.quest_lay.addWidget(ql, 0, Qt.AlignLeft)
        self.quest_lay.addStretch(1)
        st = q.get('state')
        if q and st is None:
            b = YuButton('接取任务', self.quest_box, px=15, height=44)
            b.setFixedWidth(140)
            b.clicked.connect(lambda: self.action.emit('quest:accept'))
            self.quest_lay.addWidget(b)
        elif q and st == 'accepted':
            l2 = QLabel('进行中 · 目标：%s' % (q.get('target') or ''), self.quest_box)
            l2.setStyleSheet('color:#9a9a9a; font-family:"SimSun"; font-size:15px; background:transparent;')
            self.quest_lay.addWidget(l2)
        elif q and st == 'done':
            b = YuButton('交还任务', self.quest_box, px=15, height=44)
            b.setFixedWidth(140)
            b.clicked.connect(lambda: self.action.emit('quest:turnin'))
            self.quest_lay.addWidget(b)
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()


class MudWindow(QWidget):
    def __init__(self, engine=None):
        super().__init__()
        self.engine = engine or MudEngine()
        self.setWindowTitle('仿江湖 · 文字版')
        self.resize(1120, 780)
        self.setMinimumSize(760, 600)
        self.setObjectName('root')
        self.setStyleSheet(STYLE)
        self._build()
        self.refresh()

    # ---------------- 界面构建 ----------------
    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 顶栏：状态 | 房间名 | 离开
        top = QWidget(self)
        top.setFixedHeight(46)
        top.setStyleSheet('background:#050505;')
        tl = QHBoxLayout(top)
        tl.setContentsMargins(16, 0, 16, 0)
        tl.setSpacing(0)
        self.btn_state = LinkButton('状态', top, px=18)
        self.btn_state.clicked.connect(self.open_status)
        self.lbl_room = QLabel('', top)
        self.lbl_room.setAlignment(Qt.AlignCenter)
        self.lbl_room.setStyleSheet('color:#f0f0f0; font-family:"SimSun"; font-size:20px; '
                                    'font-weight:bold; background:transparent;')
        self.btn_leave = LinkButton('离开', top, px=18)
        self.btn_leave.clicked.connect(self.close)
        tl.addWidget(self.btn_state)
        tl.addStretch(1)
        tl.addWidget(self.lbl_room)
        tl.addStretch(1)
        tl.addWidget(self.btn_leave)
        root.addWidget(top)
        line = QFrame(self)
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)
        line.setStyleSheet('background:#454545; border:none;')
        root.addWidget(line)

        # 中区（内容居中限宽，PC 宽屏自适应）
        self.scene_area = Backdrop(self)
        outer = QHBoxLayout(self.scene_area)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addStretch(1)
        content = QWidget(self.scene_area)
        content.setMaximumWidth(960)
        content.setStyleSheet('background:transparent;')
        outer.addWidget(content, 12)
        outer.addStretch(1)
        body = QVBoxLayout(content)
        body.setContentsMargins(20, 16, 20, 10)
        body.setSpacing(8)

        self.lbl_desc = QLabel('', self.scene_area)
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setTextFormat(Qt.RichText)
        self.lbl_desc.setStyleSheet('background:transparent;')
        body.addWidget(self.lbl_desc)

        self.lbl_exits_title = QLabel('这里有以下出口:', self.scene_area)
        self.lbl_exits_title.setStyleSheet('color:#9a9a9a; font-family:"SimSun"; '
                                           'font-size:16px; background:transparent;')
        body.addWidget(self.lbl_exits_title)

        self.map = MapGraph(self.scene_area)
        self.map.goRequested.connect(lambda d: self.on_action('go:' + d))
        body.addWidget(self.map)

        self.lbl_here_title = QLabel('这里有:', self.scene_area)
        self.lbl_here_title.setStyleSheet('color:#9a9a9a; font-family:"SimSun"; '
                                          'font-size:16px; background:transparent;')
        body.addWidget(self.lbl_here_title)

        self.npc_row = QWidget(self.scene_area)
        self.npc_row.setStyleSheet('background:transparent;')
        self.npc_lay = QHBoxLayout(self.npc_row)
        self.npc_lay.setContentsMargins(0, 0, 0, 0)
        self.npc_lay.setSpacing(10)
        body.addWidget(self.npc_row)

        self.quest_row = QWidget(self.scene_area)
        self.quest_row.setStyleSheet('background:transparent;')
        self.quest_lay = QHBoxLayout(self.quest_row)
        self.quest_lay.setContentsMargins(0, 4, 0, 0)
        self.quest_lay.setSpacing(10)
        body.addWidget(self.quest_row)
        body.addStretch(1)
        root.addWidget(self.scene_area, 1)

        # 日志
        self.log = QTextEdit(self)
        self.log.setObjectName('log')
        self.log.setReadOnly(True)
        self.log.setFixedHeight(168)
        self.log.setFont(QFont('SimSun', 11))
        self.log.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        root.addWidget(self.log)

        # 浮层
        self.dlg_overlay = DialogOverlay(self)
        self.dlg_overlay.action.connect(self.on_action)
        self.dlg_overlay.hide()
        self.status_overlay = StatusOverlay(self)
        self.status_overlay.action.connect(self.on_status_action)
        self.status_overlay.hide()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        r = self.rect()
        if hasattr(self, 'log'):
            self.log.setFixedHeight(max(120, min(230, int(r.height() * 0.20))))
            self.map.setFixedHeight(max(200, min(300, int(r.height() * 0.28))))
        for ov in (self.dlg_overlay, self.status_overlay):
            if ov.isVisible():
                ov.setGeometry(r)

    # ---------------- 刷新 ----------------
    def refresh(self, lines=None, log_key=None):
        rv = self.engine.room_view()
        self.lbl_room.setText(rv['name'])
        self.lbl_desc.setText(
            '<div style="color:#45c9cc; font-family:\'SimSun\'; font-size:17px; '
            'line-height:150%%;">%s</div>' % _esc(rv['dsc'] or '这里什么也没有。'))
        self.map.set_room(rv['name'], rv['exits'])

        # NPC 按钮（黄绿原版按钮）
        while self.npc_lay.count():
            it = self.npc_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        if rv['npcs']:
            for npc in rv['npcs']:
                b = YuButton(npc['name'], self.npc_row, px=18, height=54)
                b.setFixedWidth(132)
                b.clicked.connect(lambda _=False, nid=npc['id']: self.on_action('talk:' + nid))
                self.npc_lay.addWidget(b)
            self.npc_lay.addStretch(1)
        else:
            lb = QLabel('这里空无一人。', self.npc_row)
            lb.setStyleSheet('color:#6a6a6a; font-family:"SimSun"; font-size:15px; background:transparent;')
            self.npc_lay.addWidget(lb)
            self.npc_lay.addStretch(1)

        # 任务行
        while self.quest_lay.count():
            it = self.quest_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        q = rv.get('quest')
        self.quest_row.setVisible(bool(q))
        if q:
            st = q.get('state')
            if st is None:
                b = YuButton('接取任务 · ' + q['target'], self.quest_row, px=15, height=46)
                b.clicked.connect(lambda: self.on_action('quest:accept'))
                self.quest_lay.addWidget(b)
            elif st == 'accepted':
                lb = QLabel('【任务】%s（进行中）　目标：%s' % (q['name'], q['target']),
                            self.quest_row)
                lb.setStyleSheet('color:#e7c15a; font-family:"SimSun"; font-size:15px; '
                                 'background:transparent;')
                self.quest_lay.addWidget(lb)
            elif st == 'done':
                b = YuButton('交还任务 · 领取奖励', self.quest_row, px=15, height=46)
                b.clicked.connect(lambda: self.on_action('quest:turnin'))
                self.quest_lay.addWidget(b)
            self.quest_lay.addStretch(1)

        # 对话浮层
        if self.engine.dialog:
            self.dlg_overlay.show_dialog(self.engine.dialog)
        elif self.dlg_overlay.isVisible():
            self.dlg_overlay.hide()

        if lines is not None:
            self.append_log(lines, key=log_key)

    def append_log(self, lines, key=None):
        if key and key.startswith('talk:'):
            lines = ['你与「%s」交谈了几句。' % (self.engine.npcs.get(key[5:], {}).get('name', ''))]
        if key and key.startswith('dlg:leave'):
            lines = ['你告辞离开了。']
        for ln in lines:
            c = _log_color(ln)
            self.log.append('<div style="color:%s; font-family:\'SimSun\'; font-size:15px;">%s</div>'
                            % (c, _esc(ln)))
        sb = self.log.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ---------------- 交互 ----------------
    def on_action(self, key):
        if key.startswith('dlg:'):
            self.engine.act(key)
            self.dlg_overlay.hide()
            self.dlg_overlay.dialog = None
            self.refresh(['你告辞离开了。'], log_key='dlg:leave')
            return
        is_fight = key.startswith('fight:') and not SMOKE
        lines = self.engine.act(key)
        self.refresh(lines, log_key=key)
        if is_fight and getattr(self.engine, 'last_fight', None):
            self._open_fight(key)

    def _open_fight(self, key):
        from mud.fight_view import FightWindow
        f = self.engine.last_fight
        fwin = FightWindow(f, scene=f.get('scene', '城镇室外'),
                           player_name=self.engine.snapshot().get('name') or '侠客',
                           parent=self)
        self._fight_window = fwin   # 保持引用，防 GC
        fwin.show()
        fwin.start()

    def open_status(self):
        snap = self.engine.snapshot()
        quest = None
        if self.engine.quest:
            quest = {'name': self.engine.quest[0]['name'], 'target': self.engine.quest[0]['target'],
                     'state': self.engine.quest_state}
        self.status_overlay.show_status(snap, quest)

    def on_status_action(self, key):
        if key == 'close':
            self.status_overlay.hide()
            return
        self.status_overlay.hide()
        self.on_action(key)


def smoke():
    """无头自检：连续走几步 + 对话 + 战斗 + 状态，断言输出非空、房间真的变了。"""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
    app = QApplication.instance() or QApplication([])
    eng = MudEngine()
    win = MudWindow(eng)
    ok = 0
    fail = []

    def chk(label, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  [OK] ' + label)
        else:
            fail.append(label)
            print('  [FAIL] %s — %s' % (label, detail))

    print('== 文字 MUD 可玩切片自检（原版风格 UI） ==')
    chk('房间配表加载（fb01 45 房）', len(eng.rooms) == 45, str(len(eng.rooms)))
    chk('起始房间有描述', bool(eng.room_view()['dsc']), eng.room_view()['dsc'][:30])
    rv = eng.room_view()
    chk('房间视图有出口', len(rv['exits']) >= 1, str(rv['exits'][:2]))
    chk('出口带邻居真名', all(e['name'] for e in rv['exits']), str(rv['exits'][:2]))
    before = eng.room_id
    go = next((e['dir'] for e in rv['exits']), None)
    if go:
        eng.act('go:' + go)
        chk('移动后房间改变', eng.room_id != before, '%s -> %s' % (before, eng.room_id))
    chk('NPC 真名加载', any(str(v.get('name', '')).strip() for v in eng.npcs.values()),
        str(len(eng.npcs)))
    chk('对话文本加载', len(eng.texts) > 0, str(len(eng.texts)))
    chk('任务加载（打败张风）', bool(eng.quest) and '张风' in eng.quest[0]['target'],
        str(eng.quest))
    # 对话
    eng.room_id = 'fb01_02'
    rv = eng.room_view()
    chk('武馆大院有 NPC 视图', len(rv['npcs']) >= 1, str(rv['npcs'][:2]))
    nid = rv['npcs'][0]['id']
    out = eng.act('talk:' + nid)
    chk('对话进入（有台词）', eng.dialog is not None and len(out) > 1, str(out[:2]))
    win.refresh()
    chk('对话浮层显示', (not win.dlg_overlay.isHidden()) and win.dlg_overlay.lbl_title.text() == rv['npcs'][0]['name'],
        win.dlg_overlay.lbl_title.text())
    eng.act('dlg:leave')
    chk('对话可退出', eng.dialog is None)
    # 任务链
    eng.act('quest:accept')
    chk('任务可接取', eng.quest_state == 'accepted', str(eng.quest_state))
    # 战斗：原版 FightSystem 完整版（固定 seed）
    import time as _t
    t0 = _t.time()
    out = eng.act('fight:fb01r02_1b')  # 赵教头
    dur = _t.time() - t0
    chk('原版战斗有战报', any('战斗结束' in x or '逻辑帧' in x for x in out), str(out[:1]))
    fd = (getattr(eng, 'last_fight', {}) or {}).get('frames_data') or []
    chk('战斗逐帧演出数据可用', len(fd) > 10, str(len(fd)))
    win.refresh()
    chk('主窗口渲染描绘', bool(win.lbl_desc.text()) and win.lbl_room.text() != '')
    chk('出口节点图已布局', len(win.map._nb) >= 1, str(len(win.map._nb)))
    chk('NPC 按钮区可刷新', win.npc_lay.count() >= 1, str(win.npc_lay.count()))
    # 状态面板
    win.open_status()
    chk('状态面板显示属性', '经验' in win.status_overlay.lbl_attrs.text())
    win.status_overlay.hide()
    # 战斗画面窗口
    from mud.fight_view import FightWindow
    fwin = FightWindow(eng.last_fight, scene=eng.last_fight.get('scene', '城镇室外'))
    chk('战斗画面窗口构建', not fwin.arena.bg.isNull() and bool(fwin.hud_l.name_lbl.text()))
    fwin.skip()
    chk('战斗画面播完有战报与结果', len(fwin.report.toPlainText()) > 50
        and fwin.result_overlay.title in ('胜利', '败北', '平局', '脱身'),
        fwin.result_overlay.title)
    fwin.close()
    print('    (原版战斗耗时 %.1fs)' % dur)
    win.close()
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not fail else 'FAIL', ok, ok + len(fail)))
    if fail:
        print('FAILED:', fail)
    return 0 if not fail else 1


def main():
    if SMOKE:
        return smoke()
    app = QApplication(sys.argv)
    win = MudWindow()
    win.show()
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
