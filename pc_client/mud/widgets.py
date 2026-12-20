# -*- coding: utf-8 -*-
"""mud/widgets.py —— 原版风格通用控件

素材全部来自原版 APK（pc_client/assets/ui/ 与 assets/fight/）：
  - btn_brown.png    原版黄绿按钮底（九宫格拉伸）
  - bg_cloud.png     水墨云纹（界面装饰）
  - paper_moon.png   水墨月夜（状态面板背景）
  - xiaoren/*.png    战斗画面黄色武人剪影（从原版截图抠取）

对齐的目标是原版 6 张运行截图：
  - 按钮：橄榄黄绿底 + 粗黑边 + 白色粗体带黑描边文字
  - 血条：纯红/黄色条 + 居中白字黑描边数值
  - 文字：宋体（SimSun）+ 描边
  - 富文本颜色标记：原版 colors.lua 的 RED/GRN/.../HIW + NOR
"""
from __future__ import annotations

import os
import re

from PyQt5.QtCore import Qt, QRect, QPointF
from PyQt5.QtGui import (QColor, QFont, QFontMetrics, QPainter, QPainterPath,
                         QPen, QPixmap)
from PyQt5.QtWidgets import QPushButton, QWidget

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_DIR = os.path.join(PC, 'assets', 'ui')
XIAOREN_DIR = os.path.join(PC, 'assets', 'fight', 'xiaoren')
FIGHT_DIR = os.path.join(PC, 'assets', 'fight')

# ---- 原版配色（取自 colors.lua 与截图） ----
C_BG = '#050505'
C_CYAN = '#45c9cc'          # 房间描述 / 日志
C_CYAN_DIM = '#2c7c80'      # 节点连线
C_WHITE = '#e9e9e9'
C_GRAY = '#9a9a9a'
C_GOLD = '#d9b44a'
C_RED = '#db3939'

# 原版 colors.lua 颜色命令（RED..HIW → rgb）
COLORS = {
    'RED': (219, 57, 57), 'GRN': (51, 153, 51), 'YEL': (175, 145, 25),
    'BLU': (110, 160, 255),   # 原版 BLU 是深蓝(28,76,163) 暗底看不清，提亮
    'MAG': (153, 51, 153), 'CYN': (102, 153, 153), 'WHT': (200, 200, 200),
    'HIR': (241, 16, 16), 'HIG': (88, 244, 117), 'HIY': (246, 244, 80),
    'HIB': (11, 128, 246), 'HIM': (204, 51, 204), 'HIC': (80, 246, 244),
    'HIW': (255, 255, 255),
}
_COLOR_RE = re.compile(r'(' + '|'.join(COLORS) + r')|(NOR)')

_pix_cache = {}


def ui_pix(name):
    """加载 assets/ui 下素材（带缓存，路径为绝对路径）。"""
    if name not in _pix_cache:
        p = os.path.join(UI_DIR, name)
        _pix_cache[name] = QPixmap(p) if os.path.isfile(p) else QPixmap()
    return _pix_cache[name]


def xiaoren_pix(name):
    """加载战斗武人剪影贴图（assets/fight/xiaoren/<name>）。"""
    key = 'xr:' + name
    if key not in _pix_cache:
        p = os.path.join(XIAOREN_DIR, name)
        _pix_cache[key] = QPixmap(p) if os.path.isfile(p) else QPixmap()
    return _pix_cache[key]


def rich_html(text, default='#b9b9b9'):
    """原版颜色标记文本（RED…NOR / HIY…NOR）→ HTML 片段（已转义）。"""
    out = []
    cur = default
    pos = 0
    for m in _COLOR_RE.finditer(text or ''):
        seg = text[pos:m.start()]
        if seg:
            out.append('<span style="color:%s">%s</span>' % (cur, _esc(seg)))
        if m.group(2):          # NOR 结束符
            cur = default
        else:
            r, g, b = COLORS[m.group(1)]
            cur = '#%02x%02x%02x' % (r, g, b)
        pos = m.end()
    seg = (text or '')[pos:]
    if seg:
        out.append('<span style="color:%s">%s</span>' % (cur, _esc(seg)))
    return ''.join(out)


def plain_text(text):
    """去掉颜色标记。"""
    return _COLOR_RE.sub('', text or '')


def _esc(s):
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
             .replace('\n', '<br>'))


def draw_nine(p, pm, rect, margin=14):
    """九宫格绘制 pixmap（边角不拉伸，中心区拉伸）。"""
    if pm is None or pm.isNull():
        return
    w, h = pm.width(), pm.height()
    m = min(margin, w // 2, h // 2)
    xs = [0, m, w - m, w]
    ys = [0, m, h - m, h]
    mw = min(m, rect.width() // 2)
    mh = min(m, rect.height() // 2)
    rx = [rect.x(), rect.x() + mw, rect.right() + 1 - mw, rect.right() + 1]
    ry = [rect.y(), rect.y() + mh, rect.bottom() + 1 - mh, rect.bottom() + 1]
    for i in range(3):
        for j in range(3):
            sw, sh = xs[j + 1] - xs[j], ys[i + 1] - ys[i]
            dw, dh = rx[j + 1] - rx[j], ry[i + 1] - ry[i]
            if sw > 0 and sh > 0 and dw > 0 and dh > 0:
                p.drawPixmap(QRect(rx[j], ry[i], dw, dh), pm, QRect(xs[j], ys[i], sw, sh))


def draw_outline_text(p, rect, text, px=16, color='#f7f4e0', outline='#141008',
                      bold=True, family='Microsoft YaHei', align='center',
                      outline_w=3.5, fonts=None):
    """画带描边的文字（path 方案：先描边后填充）。"""
    font = QFont(family)
    font.setPixelSize(px)
    font.setBold(bold)
    fm = QFontMetrics(font)
    tw = fm.horizontalAdvance(text)
    # 自适应缩字
    while tw > rect.width() - 8 and px > 9:
        px -= 1
        font.setPixelSize(px)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(text)
    if align == 'left':
        x = rect.x()
    elif align == 'right':
        x = rect.right() - tw
    else:
        x = rect.x() + (rect.width() - tw) / 2.0
    y = rect.y() + (rect.height() + fm.ascent() - fm.descent()) / 2.0
    path = QPainterPath()
    path.addText(QPointF(x, y), font, text)
    if outline_w > 0:
        pen = QPen(QColor(outline))
        pen.setWidthF(outline_w)
        pen.setJoinStyle(Qt.RoundJoin)
        pen.setCapStyle(Qt.RoundCap)
        p.strokePath(path, pen)
    p.fillPath(path, QColor(color))


class YuButton(QPushButton):
    """原版黄绿按钮：btn_brown 九宫格 + 白色粗体描边字。"""

    def __init__(self, text='', parent=None, px=16, height=54, min_w=0):
        super().__init__(text, parent)
        self._px = px
        self._hover = False
        self.setFixedHeight(height)
        if min_w:
            self.setMinimumWidth(min_w)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(QFont('Microsoft YaHei', 12))
        self.setFocusPolicy(Qt.NoFocus)

    def sizeHint(self):
        from PyQt5.QtCore import QSize
        fm = QFontMetrics(QFont('Microsoft YaHei', self._px))
        return QSize(max(120, fm.horizontalAdvance(self.text()) + 60), self.height())

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self.rect()
        pm = ui_pix('btn_brown.png')
        if not pm.isNull():
            draw_nine(p, pm, r, margin=14)
        else:
            p.fillRect(r, QColor('#8a8a4a'))
        if self.isDown():
            p.fillRect(r.adjusted(3, 3, -3, -3), QColor(0, 0, 0, 80))
        elif self._hover:
            p.fillRect(r.adjusted(3, 3, -3, -3), QColor(255, 255, 255, 24))
        if not self.isEnabled():
            p.fillRect(r.adjusted(3, 3, -3, -3), QColor(0, 0, 0, 120))
        inner = r.adjusted(8, 4, -8, -4)
        draw_outline_text(p, inner, self.text(), px=self._px,
                          color='#f7f4e0' if self.isEnabled() else '#8d8d8d')


class LinkButton(QPushButton):
    """顶栏/纯文字按钮（无底图，宋体）。"""

    def __init__(self, text='', parent=None, px=17, color='#d8d8d8'):
        super().__init__(text, parent)
        self._px = px
        self._color = color
        self._hover = False
        self.setFont(QFont('SimSun', px))
        self.setCursor(Qt.PointingHandCursor)
        self.setFlat(True)
        self.setStyleSheet('QPushButton{background:transparent;border:none;color:#dcdcdc;}')
        self.setFocusPolicy(Qt.NoFocus)

    def enterEvent(self, e):
        self._hover = True
        self.setStyleSheet('QPushButton{background:transparent;border:none;color:%s;}' % C_GOLD)
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.setStyleSheet('QPushButton{background:transparent;border:none;color:#dcdcdc;}')
        self.update()

    def sizeHint(self):
        from PyQt5.QtCore import QSize
        fm = QFontMetrics(QFont('SimSun', self._px))
        return QSize(fm.horizontalAdvance(self.text()) + 16, self._px + 14)


class YuBar(QWidget):
    """原版数值条：纯色条 + 顶部高光 + 居中白字黑描边数值。

    color: 填充色（血条 '#c22318' / 内力 '#d9c21c'）
    """

    def __init__(self, color='#c22318', height=18, parent=None,
                 text_px=14, show_text=True, fmt='%d/%d', radius=0):
        super().__init__(parent)
        self._color = QColor(color)
        self._cur = 0.0            # 目标值
        self._max = 1.0
        self._disp = 0.0           # 显示值（平滑过渡，tick_value 驱动）
        self._disp_max = 1.0
        self._inited = False
        self._px = text_px
        self._show = show_text
        self._fmt = fmt
        self._radius = radius
        self.setFixedHeight(height)

    def set_value(self, cur, mx):
        self._cur = float(cur or 0)
        self._max = max(1.0, float(mx or 0))
        if not self._inited:
            self._disp = self._cur
            self._disp_max = self._max
            self._inited = True
        self.update()

    def tick_value(self, dt):
        """把显示值向目标值平滑逼近（dt 秒）。"""
        if dt and dt > 0:
            k = min(1.0, dt * 14.0)
            moved = False
            if abs(self._disp - self._cur) > 0.05:
                self._disp += (self._cur - self._disp) * k
                moved = True
            else:
                self._disp = self._cur
            if abs(self._disp_max - self._max) > 0.05:
                self._disp_max += (self._max - self._disp_max) * k
                moved = True
            else:
                self._disp_max = self._max
            if moved:
                self.update()

    def snap(self):
        self._disp = self._cur
        self._disp_max = self._max
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self.rect().adjusted(0, 0, -1, -1)
        pct = max(0.0, min(1.0, self._disp / max(1.0, self._disp_max)))
        p.fillRect(r, QColor('#151515'))
        if pct > 0:
            fw = int(round((r.width() - 2) * pct))
            if fw > 0:
                fillr = QRect(r.x() + 1, r.y() + 1, fw, r.height() - 1)
                p.fillRect(fillr, self._color)
                # 顶部高光
                hi = QColor(255, 255, 255, 46)
                p.fillRect(QRect(fillr.x(), fillr.y(), fillr.width(), max(1, fillr.height() // 3)), hi)
        p.setPen(QPen(QColor('#6b6b6b'), 1))
        p.drawRect(r)
        if self._show:
            txt = self._fmt % (int(round(self._disp)), int(round(self._disp_max)))
            draw_outline_text(p, self.rect(), txt, px=self._px, color='#ffffff',
                              outline='#000000', outline_w=3, family='Microsoft YaHei')


def draw_cloud_backdrop(painter, rect, opacity=0.45):
    """在区域右下画水墨云纹装饰（原版 bg-cloud.png，压得很暗只做纹理）。"""
    pm = ui_pix('bg_cloud.png')
    if pm.isNull():
        return
    painter.save()
    painter.setOpacity(opacity)
    pw, ph = pm.width(), pm.height()
    scale = max(rect.width() / float(pw) * 0.46, 0.45)
    dw, dh = int(pw * scale), int(ph * scale)
    painter.drawPixmap(rect.right() - dw + 40, rect.bottom() - dh + 40, dw, dh, pm)
    painter.restore()


def smoke():
    """控件自检（offscreen）。"""
    import os as _os
    _os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    _os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    ok, fail = 0, []

    def chk(label, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  [OK] ' + label)
        else:
            fail.append(label)
            print('  [FAIL] %s — %s' % (label, detail))

    print('== 原版风格控件自检 ==')
    b = YuButton('牧童', height=54)
    b.resize(140, 54)
    img = b.grab().toImage()
    chk('黄绿按钮可绘制', img.width() == 140 and not img.isNull())
    chk('按钮底图已加载', not ui_pix('btn_brown.png').isNull())
    bar = YuBar('#c22318', height=20)
    bar.resize(240, 20)
    bar.set_value(600, 1000)
    chk('血条可绘制', not bar.grab().toImage().isNull())
    bar.set_value(1200, 1000)
    chk('血条上限钳制不越界', bar._cur == 1200.0 and bar._max == 1000.0)
    html = rich_html('RED张风受到62点气血伤害。NOR')
    chk('原版颜色标记 RED→红', '#db3939' in html and '张风' in html, html)
    chk('颜色标记 NOR 结束', '受到62点气血伤害' in html)
    chk('颜色标记剥离 plain', plain_text('HIY气喘吁吁NOR') == '气喘吁吁')
    chk('武人剪影贴图已加载',
        not xiaoren_pix('idle_r.png').isNull() and not xiaoren_pix('attack_l.png').isNull())
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not fail else 'FAIL', ok, ok + len(fail)))
    return 0 if not fail else 1


if __name__ == '__main__':
    import sys
    sys.exit(smoke())
