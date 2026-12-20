# -*- coding: utf-8 -*-
"""mud/fight_view.py —— 原版风格战斗画面 v3（60fps 时间驱动 + 动作编排 + 打击特效）

数据源：原版 FightSystem（fight.py 的 frames_data / event_log）
画面参考：原版战斗录屏 tupian/zhoudoulupin.mp4 + Screenrecording_*.mp4

流畅感来自五件事：
  1) 60fps 定时器（16ms）+ 真实时间 dt 驱动位移/帧动画（不再按逻辑帧阶跃）
  2) 动作编排：idle → run(冲锋 4 帧循环, ease-out) → attack(起手/推掌/收招) → back(回位) → idle
     受击 hit 会打断并后滑再回位；到 0 血 down 倒地
  3) 命中打击感：hit-stop 顿帧 + 舞台震动 + 白色拳风线 + 红色星爆 + 白字黑描边飘字弹入
  4) 血条/内力条数值平滑过渡（YuBar 内部插值）
  5) 待机呼吸微动（上下 ±1.5px）

素材（pc_client/assets/fight/xiaoren/，来自 tools/make_youxia.py）：
  idle_r/idle_l、run_r1..4/run_l1..4、attack_r/l、attack2_r/l、hit_l/hit_r、down
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

from PyQt5.QtCore import Qt, QPointF, QRect, QRectF, QTimer, pyqtSignal
from PyQt5.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPixmap)
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QTextEdit, QVBoxLayout,
                             QWidget)

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PC not in sys.path:
    sys.path.insert(0, PC)

from mud.widgets import (YuButton, YuBar, draw_outline_text, rich_html,  # noqa: E402
                         xiaoren_pix, FIGHT_DIR)

SCENE_DIR = os.path.join(FIGHT_DIR, 'scene')
SCENE_MAP = {
    '城镇室外': 'dajie.png', '城镇室内': 'minjuhao.png',
    '村庄室内': 'cunzhuang.png', '擂台': 'leitai.png',
    '树林': 'shulin.png', '密室': 'szj1.png',
    '山道': 'shandao.png',
}

# 贴图脚底锚点（相对贴图宽度比例，make_youxia.py 按底部 20% 像素统计）
SPRITE_ANCHOR = {
    'idle_r.png': 0.46, 'idle_l.png': 0.52,
    'run_r1.png': 0.50, 'run_r2.png': 0.38, 'run_r3.png': 0.37, 'run_r4.png': 0.37,
    'run_l1.png': 0.49, 'run_l2.png': 0.61, 'run_l3.png': 0.62, 'run_l4.png': 0.62,
    'attack_r.png': 0.31, 'attack_l.png': 0.68,
    'attack2_r.png': 0.53, 'attack2_l.png': 0.46,
    'hit_l.png': 0.28, 'hit_r.png': 0.71, 'down.png': 0.44,
}
REF_H = 142.0             # 统一缩放基准（2x 贴图参考高度）
ATK_DUR = 0.34            # 攻击动作时长（秒，1x）
HIT_DUR = 0.26            # 受击动作时长
RUN_MIN, RUN_MAX = 0.16, 0.42


def _scene_pixmap(name='城镇室外'):
    p = os.path.join(SCENE_DIR, SCENE_MAP.get(name, 'default.png'))
    if not os.path.isfile(p):
        p = os.path.join(SCENE_DIR, 'default.png')
    return QPixmap(p) if os.path.isfile(p) else QPixmap()


class FighterHud(QWidget):
    """战斗顶部单侧状态：名字 + 气血条 + 内力条（宽度自适应）。"""

    def __init__(self, side='left', parent=None):
        super().__init__(parent)
        self.side = side
        self.setMinimumWidth(200)
        self.setFixedHeight(78)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.name_lbl = QLabel('', self)
        self.name_lbl.setFixedHeight(24)
        self.name_lbl.setAlignment(Qt.AlignLeft if side == 'left' else Qt.AlignRight)
        self.name_lbl.setStyleSheet('color:#f2f2f2; font-family:"SimSun"; font-size:18px; '
                                    'font-weight:bold; background:transparent;')
        lay.addWidget(self.name_lbl)
        self.qi = YuBar('#c22318', height=22, text_px=15, parent=self)
        lay.addWidget(self.qi)
        self.neili = YuBar('#d9c21c', height=10, show_text=False, parent=self)
        lay.addWidget(self.neili)

    def set_name(self, name):
        self.name_lbl.setText(str(name or ''))

    def set_state(self, data):
        self.qi.set_value(data.get('qi', 0), data.get('qiMax', 1))
        self.neili.set_value(data.get('neili', 0), data.get('neiliMax', 1))

    def tick(self, dt):
        self.qi.tick_value(dt)
        self.neili.tick_value(dt)

    def snap(self):
        self.qi.snap()
        self.neili.snap()


class Arena(QWidget):
    """战斗舞台：背景 + 地面 + 武人时间驱动动画 + 命中特效 + 飘字。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(300)
        self.bg = QPixmap()
        self.home = {'L': 0.20, 'R': 0.80}
        self.x = {'L': 0.20, 'R': 0.80}
        self.from_x = {'L': 0.20, 'R': 0.80}
        self.to_x = {'L': 0.20, 'R': 0.80}
        self.state = {'L': 'idle', 'R': 'idle'}      # idle/run/attack/hit/down
        self.t = {'L': 0.0, 'R': 0.0}                # 当前动作已进行秒
        self.dur = {'L': 0.0, 'R': 0.0}
        self.anim_t = {'L': 0.0, 'R': 0.0}
        self._returning = {'L': False, 'R': False}
        self._pending = {'L': None, 'R': None}
        self.floats = []                             # {'text','side','t','life'}
        self.fx = []                                 # {'kind','side','t','life','seed'}
        self.pending_hits = {'L': [], 'R': []}       # 冲刺/出招中挂起的伤害列表（出拳帧结算）
        self.strike_cb = None                        # 回调：出拳瞬间结算挂起伤害（side, phase）
        self._struck = {'L': 2, 'R': 2}              # 0 未出拳 / 1 第一击 / 2 连击完成
        self.shake = 0.0
        self._scale = 1.0
        self._h_fig = 150.0
        self._foot = 0

    # ---------------- 事件接口 ----------------
    def set_scene(self, name):
        self.bg = _scene_pixmap(name)

    def _gap_ratio(self):
        w = max(1, self.width())
        return max(0.05, min(0.20, 100.0 * self._scale / w))

    def on_jump(self, side):
        if self.state[side] == 'down':
            return
        if self.state[side] in ('hit', 'attack', 'run'):
            self._pending[side] = 'jump'
            return
        self._start_run(side, attack=True)

    def on_back(self, side):
        if self.state[side] == 'down':
            return
        if self.state[side] in ('hit', 'attack', 'run'):
            self._pending[side] = 'back'
            return
        self._start_run(side, attack=False)

    def on_hit(self, side, dmg):
        if dmg <= 0 or self.state[side] == 'down':
            return
        opp = 'R' if side == 'L' else 'L'
        # 攻击者还冲在半路/刚起手 → 直接拉到位并推到出掌帧
        if self.state[opp] == 'run' and not self._returning[opp]:
            self.x[opp] = self.to_x[opp]
            self.state[opp] = 'attack'
            self.t[opp] = ATK_DUR * 0.4
            self.dur[opp] = ATK_DUR
        elif self.state[opp] == 'attack' and self.t[opp] < ATK_DUR * 0.4:
            self.t[opp] = ATK_DUR * 0.4
        # 受击：后滑再回位
        self.from_x[side] = self.x[side]
        self.state[side] = 'hit'
        self.t[side] = 0.0
        self.dur[side] = HIT_DUR
        self._pending[side] = None
        # 打击反馈
        self.floats.append({'text': '-%d' % int(round(dmg)), 'side': side,
                            't': 0.0, 'life': 0.9})
        self.fx.append({'kind': 'slash', 'side': side, 't': 0.0, 'life': 0.11,
                        'seed': random.random()})
        self.fx.append({'kind': 'burst', 'side': side, 't': 0.0, 'life': 0.20,
                        'seed': random.random()})
        self.shake = 0.15

    def on_down(self, side):
        self.state[side] = 'down'
        self._pending[side] = None

    # ---------------- 动作启动 ----------------
    def _start_run(self, side, attack):
        opp = 'R' if side == 'L' else 'L'
        if attack:
            gap = self._gap_ratio()
            to = self.x[opp] - gap if side == 'L' else self.x[opp] + gap
            to = max(0.07, min(0.93, to))
        else:
            to = self.home[side]
        dist = abs(to - self.x[side])
        self.from_x[side] = self.x[side]
        self.to_x[side] = to
        self.state[side] = 'run'
        self.t[side] = 0.0
        self.dur[side] = max(RUN_MIN, min(RUN_MAX, dist * 0.85))
        self._returning[side] = not attack
        self._struck[side] = 0

    def _end_action(self, side):
        st = self.state[side]
        if st == 'run':
            if self._returning[side]:
                self.state[side] = 'idle'
                self.t[side] = 0.0
            else:
                self.state[side] = 'attack'
                self.t[side] = 0.0
                self.dur[side] = ATK_DUR
                self._struck[side] = 0
        elif st == 'attack':
            self.state[side] = 'idle'
            self.t[side] = 0.0
        elif st == 'hit':
            self.state[side] = 'idle'
            self.t[side] = 0.0
        # 兜底：挂起伤害未结算（异常序列），回到 idle 时合并结算
        if self.state[side] == 'idle' and self.pending_hits.get(side) \
                and self.strike_cb is not None:
            self.strike_cb(side, 2)
        # 处理排队动作
        pend = self._pending.get(side)
        if pend and self.state[side] == 'idle':
            self._pending[side] = None
            self._start_run(side, attack=(pend == 'jump'))

    # ---------------- 时间推进 ----------------
    def update_anim(self, dt, dt_fx=None):
        """dt: 动作时钟（hit-stop 时传 0）；dt_fx: 特效时钟（真实）。"""
        if dt and dt > 0:
            for s in ('L', 'R'):
                self.anim_t[s] += dt
                st = self.state[s]
                if st == 'idle':
                    continue
                self.t[s] += dt
                k = min(1.0, self.t[s] / max(1e-3, self.dur[s]))
                if st == 'run':
                    if not self._returning[s]:
                        # 相向冲锋：对手也在逼近时，在其身前 gap 处停住（不重叠）
                        opp = 'R' if s == 'L' else 'L'
                        gap = self._gap_ratio()
                        if s == 'L':
                            self.to_x[s] = min(self.to_x[s],
                                               max(self.from_x[s], self.x[opp] - gap))
                        else:
                            self.to_x[s] = max(self.to_x[s],
                                               min(self.from_x[s], self.x[opp] + gap))
                    e = 1.0 - (1.0 - k) ** 3 if self._returning[s] is False else \
                        (0.5 - 0.5 * math.cos(math.pi * k))
                    self.x[s] = self.from_x[s] + (self.to_x[s] - self.from_x[s]) * e
                    if k >= 1.0:
                        self.x[s] = self.to_x[s]
                        self._end_action(s)
                elif st == 'hit':
                    # 后滑再回位（正弦包络）
                    d = -0.026 if s == 'L' else 0.026
                    self.x[s] = self.from_x[s] + d * math.sin(math.pi * k)
                    if k >= 1.0:
                        self.x[s] = self.from_x[s]
                        self._end_action(s)
                elif st == 'attack':
                    # 出拳帧（0.12s）→ 第一击；连击帧（0.26s）→ 落剩余伤害
                    if self._struck[s] < 1 and self.t[s] >= 0.12:
                        self._struck[s] = 1
                        if self.strike_cb is not None:
                            self.strike_cb(s, 1)
                    if self._struck[s] < 2 and self.t[s] >= 0.26:
                        self._struck[s] = 2
                        if self.strike_cb is not None:
                            self.strike_cb(s, 2)
                    if k >= 1.0:
                        self._end_action(s)
        d = dt_fx if dt_fx is not None else (dt or 0.0)
        if d > 0:
            if self.shake > 0:
                self.shake = max(0.0, self.shake - d)
            for f in self.fx:
                f['t'] += d
            self.fx = [f for f in self.fx if f['t'] < f['life']]
            for f in self.floats:
                f['t'] += d
            self.floats = [f for f in self.floats if f['t'] < f['life']]

    # ---------------- 几何 ----------------
    def _geom(self):
        W, H = max(1, self.width()), max(1, self.height())
        h_fig = max(96.0, min(240.0, H * 0.34))
        scale = h_fig / REF_H
        foot = int(H * 0.64)
        return W, H, h_fig, scale, foot

    def _pix_name(self, side):
        st = self.state[side]
        suf = 'r' if side == 'L' else 'l'
        if st == 'down':
            return 'down.png'
        if st == 'hit':
            return 'hit_%s.png' % suf
        if st == 'attack':
            k = self.t[side] / max(1e-3, self.dur[side])
            return ('attack2_%s.png' if (k < 0.34 or k > 0.78) else 'attack_%s.png') % suf
        if st == 'run':
            idx = int(self.anim_t[side] / 0.055) % 4 + 1
            return 'run_%s%d.png' % (suf, idx)
        return 'idle_%s.png' % suf

    def _sprite_rect(self, side, name, scale, foot):
        pm = xiaoren_pix(name)
        if pm.isNull():
            return QRect(), pm
        w = int(pm.width() * scale)
        h = int(pm.height() * scale)
        x_px = self.x[side] * self.width()
        if self.state[side] == 'hit':
            x_px += 3 if int(self.t[side] * 60) % 2 else -3
        anchor = SPRITE_ANCHOR.get(name, 0.5)
        left = int(x_px - w * anchor)
        top = int(foot - h)
        return QRect(left, top, w, h), pm

    # ---------------- 绘制 ----------------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        W, H, h_fig, scale, foot = self._geom()
        self._scale, self._h_fig, self._foot = scale, h_fig, foot
        p.fillRect(self.rect(), QColor('#040404'))

        ox = oy = 0
        if self.shake > 0:
            amp = (self.shake / 0.15) * 6.0 * max(0.7, scale)
            ox = int((random.random() - 0.5) * 2 * amp)
            oy = int((random.random() - 0.5) * 2 * amp)
        p.save()
        p.translate(ox, oy)

        # 背景场景图
        if not self.bg.isNull():
            tw = W
            th = max(1, int(round(self.bg.height() * tw / float(self.bg.width()))))
            img = self.bg.scaled(tw, th, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            y0 = int(foot - th * 0.70)
            p.setOpacity(0.90)
            p.drawPixmap(0, y0, img)
            p.setOpacity(1.0)
            fade = max(24, min(64, th // 5))
            g = QLinearGradient(0, y0, 0, y0 + fade)
            g.setColorAt(0.0, QColor(4, 4, 4, 255))
            g.setColorAt(1.0, QColor(4, 4, 4, 0))
            p.fillRect(QRect(0, y0, W, fade), g)
            g2 = QLinearGradient(0, y0 + th - fade, 0, y0 + th)
            g2.setColorAt(0.0, QColor(4, 4, 4, 0))
            g2.setColorAt(1.0, QColor(4, 4, 4, 255))
            p.fillRect(QRect(0, y0 + th - fade, W, fade), g2)
        else:
            p.fillRect(QRect(0, foot - 34, W, 68), QColor(48, 50, 54))

        # 角色（按 x 排序，靠近的显示在上层）
        order = sorted(('L', 'R'), key=lambda s: self.x[s])
        for side in order:
            self._draw_fighter(p, side, scale, foot)

        # 命中特效（在角色之上）
        self._draw_fx(p, scale, foot)

        # 飘字
        self._draw_floats(p, W, h_fig, scale, foot)
        p.restore()

    def _draw_fighter(self, p, side, scale, foot):
        name = self._pix_name(side)
        fr, pm = self._sprite_rect(side, name, scale, foot)
        if pm.isNull():
            return
        if self.state[side] == 'idle':
            # 待机呼吸微动
            ph = 0.0 if side == 'L' else 1.7
            fr = fr.adjusted(0, int(round(math.sin(self.anim_t[side] * 2.2 + ph) * 1.5 * scale)), 0, 0)
        idle = xiaoren_pix('idle_r.png' if side == 'L' else 'idle_l.png')
        iw = (idle.width() if not idle.isNull() else 100) * scale
        cx = self.x[side] * self.width()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawEllipse(QRectF(cx - iw * 0.42, foot - 8 * scale, iw * 0.84, 14 * scale))
        img = pm.scaled(fr.width(), fr.height(), Qt.IgnoreAspectRatio,
                        Qt.SmoothTransformation)
        p.drawPixmap(fr.topLeft(), img)
        # 受击：人形红闪（前 0.12s）
        if self.state[side] == 'hit' and self.t[side] < 0.12:
            k = 1.0 - self.t[side] / 0.12
            red = QPixmap(img.size())
            red.fill(Qt.transparent)
            rp = QPainter(red)
            rp.drawPixmap(0, 0, img)
            rp.setCompositionMode(QPainter.CompositionMode_SourceIn)
            rp.fillRect(red.rect(), QColor(255, 72, 40, int(235 * (0.5 + 0.5 * k))))
            rp.end()
            p.setOpacity(0.55 + 0.45 * k)
            p.drawPixmap(fr.topLeft(), red)
            p.setOpacity(1.0)

    def _draw_fx(self, p, scale, foot):
        W = self.width()
        h_fig = self._h_fig
        for f in self.fx:
            k = min(1.0, f['t'] / f['life'])
            side = f['side']
            opp = 'R' if side == 'L' else 'L'
            cx = self.x[side] * W
            cy = foot - h_fig * 0.58
            if f['kind'] == 'slash':
                # 拳风线：从攻击者身前打到受击点
                ax = self.x[opp] * W + (18.0 if opp == 'L' else -18.0) * scale
                ay = foot - h_fig * 0.62
                alpha = int(235 * (1.0 - k) ** 0.7)
                for off, w in ((0.0, 3.0), (-7.0, 1.5), (6.0, 1.2)):
                    p.setPen(QPen(QColor(255, 255, 255, alpha), max(1.2, w * scale)))
                    p.drawLine(QPointF(ax, ay + off * scale),
                               QPointF(cx, cy + off * 0.35 * scale))
            elif f['kind'] == 'burst':
                # 红色星爆：放大 + 淡出
                rr = (10.0 + 44.0 * (0.55 + 0.75 * k)) * scale
                alpha = int(245 * (1.0 - k) ** 1.3)
                path = QPainterPath()
                for i in range(16):
                    ang = math.pi * 2 * i / 16.0 + f['seed'] * 6.28
                    rad = rr if i % 2 == 0 else rr * 0.36
                    px = cx + math.cos(ang) * rad
                    py = cy + math.sin(ang) * rad * 0.92
                    if i == 0:
                        path.moveTo(px, py)
                    else:
                        path.lineTo(px, py)
                path.closeSubpath()
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(240, 44, 44, alpha))
                p.drawPath(path)
                p.setBrush(QColor(255, 214, 130, alpha))
                r2 = rr * 0.16
                p.drawEllipse(QRectF(cx - r2, cy - r2, r2 * 2, r2 * 2))

    def _draw_floats(self, p, W, h_fig, scale, foot):
        for f in self.floats:
            side = f['side']
            t = f['t']
            life = f['life']
            k = t / life
            # 弹入：1.5x → 1.0x（前 0.07s）
            pop = 1.0 + 0.55 * max(0.0, 1.0 - t / 0.07)
            alpha = 1.0 if k < 0.6 else max(0.0, (1.0 - k) / 0.4)
            x_px = self.x[side] * W
            rise = 34.0 * scale * k
            y = int(foot - h_fig - 4 * scale - rise)
            px = max(18, int(27 * scale * pop))
            tr = QRect(int(x_px - 90 * scale), y - int(30 * scale),
                       int(180 * scale), int(36 * scale))
            p.save()
            p.setOpacity(alpha)
            draw_outline_text(p, tr, f['text'], px=px, color='#ffffff',
                              outline='#101010', outline_w=4.5,
                              family='Microsoft YaHei')
            p.restore()


class ResultOverlay(QWidget):
    """战斗结束遮罩：胜利 / 败北。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.title = ''
        self.sub = ''
        self.tip = ''
        self.hide()

    def show_result(self, title, sub, tip='（点击下方按钮退出战斗）'):
        self.title = title
        self.sub = sub
        self.tip = tip
        pw = self.parentWidget()
        self.setGeometry(0, 0, pw.width(), max(0, pw.height() - 84))
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        W, H = self.width(), self.height()
        p.fillRect(self.rect(), QColor(0, 0, 0, 200))
        cy = int(H * 0.46)
        if self.title:
            draw_outline_text(p, QRect(0, cy - 60, W, 84), self.title, px=54,
                              color='#f3f3f3', outline='#000000', outline_w=5,
                              family='SimSun')
        if self.sub:
            draw_outline_text(p, QRect(0, cy + 26, W, 32), self.sub, px=20,
                              color='#e7e7e7', outline='#000000', outline_w=2.5,
                              family='SimSun')
        if self.tip:
            draw_outline_text(p, QRect(0, cy + 66, W, 26), self.tip, px=15,
                              color='#9a9a9a', outline='#000000', outline_w=2,
                              family='SimSun')


class FightWindow(QWidget):
    """战斗画面主窗口：60fps 时间驱动 + 原版事件流编排。"""

    finished = pyqtSignal(dict)

    TICK_MS = 16          # 60fps 渲染/动画节拍
    DURATION_1X = 30.0    # 1x 速度下战斗演出总时长（秒）

    def __init__(self, fight_result, scene='城镇室外', player_name='', parent=None):
        super().__init__(parent)
        self.result_data = fight_result or {}
        self.frames = self.result_data.get('frames_data') or []
        self.events = self.result_data.get('event_log') or []
        self.ids = self.result_data.get('ids') or []
        self.player_id = self.ids[0] if self.ids else ''
        self.enemy_id = self.ids[1] if len(self.ids) > 1 else ''
        self.pos = 0
        self.ev_i = 0
        self.speed = 1
        self._finished = False
        self._prev_qi = {}
        self._shown_qi = {'L': 0.0, 'R': 0.0}
        self._qi_max = {'L': 1.0, 'R': 1.0}
        self._last = None
        self._sim_acc = 0.0
        self._freeze = 0.0
        self._fps = max(1.0, len(self.frames) / self.DURATION_1X)
        self.resize(1120, 760)
        self.setMinimumSize(760, 560)
        self.setWindowTitle('仿江湖 · 战斗')
        self.setStyleSheet('FightWindow { background:#050505; }')

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        top = QWidget(self)
        top.setStyleSheet('background:#050505;')
        tl = QHBoxLayout(top)
        tl.setContentsMargins(28, 12, 28, 4)
        tl.setSpacing(32)
        self.hud_l = FighterHud('left', top)
        self.hud_r = FighterHud('right', top)
        tl.addWidget(self.hud_l, 1)
        tl.addWidget(self.hud_r, 1)
        root.addWidget(top)

        self.arena = Arena(self)
        self.arena.set_scene(scene or '城镇室外')
        root.addWidget(self.arena, 1)

        self.report = QTextEdit(self)
        self.report.setReadOnly(True)
        self.report.setFixedHeight(168)
        self.report.setStyleSheet(
            'QTextEdit{background:#070707; color:#b9b9b9; border:none;'
            ' border-top:1px solid #2a2a2a; padding:8px 28px 6px 28px;'
            ' font-family:"SimSun"; font-size:15px;}'
            'QScrollBar:vertical{background:#0a0a0a; width:6px;}'
            'QScrollBar::handle:vertical{background:#333; border-radius:3px;}')
        root.addWidget(self.report)

        bar = QWidget(self)
        bar.setFixedHeight(78)
        bar.setStyleSheet('background:#050505;')
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(28, 8, 28, 14)
        bl.setSpacing(18)
        self.btn_speed = YuButton('加速 1x', bar, px=16, height=52)
        self.btn_skip = YuButton('跳过', bar, px=16, height=52)
        self.btn_close = YuButton('退出', bar, px=16, height=52)
        bl.addStretch(1)
        for b in (self.btn_speed, self.btn_skip, self.btn_close):
            b.setFixedWidth(170)
            bl.addWidget(b)
        bl.addStretch(1)
        self.btn_speed.clicked.connect(self.toggle_speed)
        self.btn_skip.clicked.connect(self.skip)
        self.btn_close.clicked.connect(self.close)
        root.addWidget(bar)

        self.result_overlay = ResultOverlay(self)
        self.result_text = self.result_overlay   # smoke 兼容别名

        p0 = self._players_of(0)
        left, right = p0.get('L') or {}, p0.get('R') or {}
        self.hud_l.set_name(player_name or left.get('name') or '我')
        self.hud_r.set_name(right.get('name') or self.result_data.get('enemy_name') or '对手')
        if left:
            self.hud_l.set_state(left)
            self._shown_qi['L'] = float(left.get('qi', 0))
            self._qi_max['L'] = max(1.0, float(left.get('qiMax', 1)))
        if right:
            self.hud_r.set_state(right)
            self._shown_qi['R'] = float(right.get('qi', 0))
            self._qi_max['R'] = max(1.0, float(right.get('qiMax', 1)))
        self.hud_l.snap()
        self.hud_r.snap()
        self.arena.strike_cb = self._on_strike

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.report.setFixedHeight(max(120, min(220, int(self.height() * 0.21))))
        if self.result_overlay.isVisible():
            self.result_overlay.setGeometry(0, 0, self.width(),
                                            max(0, self.height() - 84))

    # ---------------- 数据辅助 ----------------
    def _players_of(self, idx):
        if idx < 0 or idx >= len(self.frames):
            return {}
        pl = self.frames[idx].get('players') or []
        by_id = {p.get('id'): p for p in pl}
        out = {}
        if self.player_id in by_id:
            out['L'] = by_id[self.player_id]
        elif pl:
            out['L'] = pl[0]
        if self.enemy_id in by_id and self.enemy_id != self.player_id:
            out['R'] = by_id[self.enemy_id]
        elif len(pl) > 1:
            out['R'] = pl[1]
        return out

    def _side_of(self, cid):
        return 'L' if cid == self.player_id else 'R'

    # ---------------- 播放控制 ----------------
    def start(self):
        if not self.frames:
            self._finish()
            return
        self._last = time.perf_counter()
        self.timer.start(self.TICK_MS)

    def toggle_speed(self):
        self.speed = 1 if self.speed >= 3 else self.speed + 1
        self.btn_speed.setText('加速 %dx' % self.speed)

    def skip(self):
        self.timer.stop()
        if self._finished:
            return
        while self.ev_i < len(self.events):
            self._handle_event(self.events[self.ev_i])
            self.ev_i += 1
        self.pos = len(self.frames)
        if self.frames:
            self._sync_state(self.frames[-1])
            pl = {p.get('id'): p for p in (self.frames[-1].get('players') or [])}
            for side, pid in (('L', self.player_id), ('R', self.enemy_id)):
                if pid in pl:
                    self._shown_qi[side] = float(pl[pid].get('qi', 0))
                    if self._shown_qi[side] <= 0.5:
                        self.arena.on_down(side)
            self.arena.pending_hits = {'L': [], 'R': []}
        self._finish()

    def _tick(self):
        if self._finished:
            return
        now = time.perf_counter()
        dt = now - (self._last if self._last is not None else now)
        self._last = now
        self._advance(min(0.05, dt))

    def _advance(self, dt):
        """推进一帧（dt 为真实秒）。可被 smoke 直接调用。"""
        if self._finished:
            return
        mult = max(1, self.speed)
        adv = dt * mult
        # hit-stop：顿帧期间逻辑与动作停滞，特效/飘字照常
        fx_dt = adv
        if self._freeze > 0:
            self._freeze -= dt
            adv = 0.0
        if adv > 0 and self.pos < len(self.frames):
            self._sim_acc += adv * self._fps
            steps = int(self._sim_acc)
            if steps > 0:
                self._sim_acc -= steps
                self.pos = min(len(self.frames), self.pos + steps)
                self._sync_state(self.frames[self.pos - 1])
        self.arena.update_anim(adv, fx_dt)
        self.arena.update()
        self.hud_l.tick(adv)
        self.hud_r.tick(adv)
        if self.pos >= len(self.frames) and self.ev_i >= len(self.events) \
                and self._freeze <= 0 and self._sim_acc * 1.0 >= 0 and self.pos >= len(self.frames):
            # 只剩收尾：等动作演完再弹结算
            if self.arena.state['L'] in ('idle', 'down') and \
                    self.arena.state['R'] in ('idle', 'down'):
                self._finish()

    # ---------------- 每帧应用 ----------------
    def _sync_state(self, snap):
        pl = {p.get('id'): p for p in (snap.get('players') or [])}
        for side, pid in (('L', self.player_id), ('R', self.enemy_id)):
            p = pl.get(pid)
            if p is None:
                continue
            hud = self.hud_l if side == 'L' else self.hud_r
            real = float(p.get('qi', 0))
            self._qi_max[side] = max(1.0, float(p.get('qiMax', 1)))
            prev = self._prev_qi.get(side)
            if prev is not None and real < prev - 0.5:
                dmg = prev - real
                opp = 'R' if side == 'L' else 'L'
                if self.arena.state[opp] == 'run':
                    # 攻击者还在冲锋：伤害挂起，等出拳帧再结算（动作更连贯）
                    self.arena.pending_hits[opp].append(dmg)
                else:
                    self._land_hit(side, dmg)
            self._prev_qi[side] = real
            d = dict(p)
            d['qi'] = self._shown_qi[side]       # 血条显示延迟到命中帧
            hud.set_state(d)
        cur = int(snap.get('frame', 0))
        while self.ev_i < len(self.events) and self.events[self.ev_i].get('frame', 0) <= cur:
            self._handle_event(self.events[self.ev_i])
            self.ev_i += 1

    def _on_strike(self, side, phase=1):
        hits = self.arena.pending_hits.get(side) or []
        if not hits:
            return
        if phase == 1 and len(hits) > 1:
            dmg = hits[0]
            self.arena.pending_hits[side] = hits[1:]
        else:
            dmg = sum(hits)
            self.arena.pending_hits[side] = []
        victim = 'R' if side == 'L' else 'L'
        self._land_hit(victim, dmg)

    def _land_hit(self, side, dmg):
        self._shown_qi[side] = max(0.0, self._shown_qi[side] - dmg)
        hud = self.hud_l if side == 'L' else self.hud_r
        hud.qi.set_value(self._shown_qi[side], self._qi_max[side])
        self.arena.on_hit(side, dmg)
        self._freeze = max(self._freeze, 0.045)
        if self._shown_qi[side] <= 0.5 and self.arena.state[side] != 'down':
            self.arena.on_down(side)

    def _handle_event(self, ev):
        k = ev.get('k')
        if k == 'msg':
            self._report_line(ev.get('s', ''))
        elif k == 'jump':
            self.arena.on_jump(self._side_of(ev.get('id')))
        elif k == 'back':
            self.arena.on_back(self._side_of(ev.get('id')))

    def _report_line(self, s):
        if not s:
            return
        html = ('<div style="font-size:15px; line-height:145%%;">%s</div>'
                % rich_html(s))
        self.report.append(html)
        sb = self.report.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ---------------- 结束 ----------------
    def _finish(self):
        if self._finished:
            return
        self._finished = True
        self.timer.stop()
        while self.ev_i < len(self.events):
            self._handle_event(self.events[self.ev_i])
            self.ev_i += 1
        self.hud_l.snap()
        self.hud_r.snap()
        res = str(self.result_data.get('result') or '')
        enemy = self.hud_r.name_lbl.text() or self.result_data.get('enemy_name') or '对手'
        if res == 'WIN':
            self.result_overlay.show_result('胜利', '你战胜了%s' % enemy)
        elif res == 'LOSE':
            self.result_overlay.show_result('败北', '你被%s击败了' % enemy)
        elif res == 'RUNAWAY':
            self.result_overlay.show_result('脱身', '你从%s手下逃走了' % enemy)
        else:
            self.result_overlay.show_result('平局', '你与%s不分胜负' % enemy)
        self.btn_close.setText('退出')
        self.btn_speed.setVisible(False)
        self.btn_skip.setVisible(False)
        self.finished.emit(self.result_data)

    def closeEvent(self, e):
        self.timer.stop()
        super().closeEvent(e)


def _first_ready_fight():
    from role_host import RoleHost
    from mud.fight import run_fight
    h = RoleHost()
    return run_fight(h.L, h.create_role().role, enemy_name='张风', seed=42)


def smoke():
    """无头自检：用一场原版战斗数据驱动画面，断言时间驱动动画/特效/飘字/战报。"""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    r = _first_ready_fight()
    win = FightWindow(r, scene='城镇室外', player_name='测试侠客')
    ok, fail = 0, []

    def chk(label, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  [OK] ' + label)
        else:
            fail.append(label)
            print('  [FAIL] %s — %s' % (label, detail))

    print('== 战斗画面窗口自检 v3 ==')
    chk('逐帧数据可用（全帧）', len(r['frames_data']) == r['frames'], '%d/%d' % (len(r['frames_data']), r['frames']))
    chk('逐事件演出流可用', len(r['event_log']) > 20, str(len(r['event_log'])))
    chk('事件流含出招/回位', any(e['k'] == 'jump' for e in r['event_log'])
        and any(e['k'] == 'back' for e in r['event_log']))
    chk('背景图加载', not win.arena.bg.isNull())
    names = ['idle_r.png', 'idle_l.png', 'run_r1.png', 'run_r2.png', 'run_r3.png', 'run_r4.png',
             'run_l1.png', 'run_l4.png', 'attack_r.png', 'attack_l.png',
             'attack2_r.png', 'attack2_l.png', 'hit_l.png', 'hit_r.png', 'down.png']
    chk('武人动作帧齐全', all(not xiaoren_pix(n).isNull() for n in names))
    chk('初始血条渲染', win.hud_l.qi._cur > 0 and win.hud_r.qi._cur > 0,
        '%s / %s' % (win.hud_l.qi._cur, win.hud_r.qi._cur))
    chk('双方名字显示', bool(win.hud_l.name_lbl.text()) and bool(win.hud_r.name_lbl.text()),
        '%s vs %s' % (win.hud_l.name_lbl.text(), win.hud_r.name_lbl.text()))
    chk('站位拉开（20% / 80%）', abs(win.arena.home['R'] - win.arena.home['L']) >= 0.55,
        str(win.arena.home))
    # 模拟 15 秒（60fps：900 帧），观察动作编排/特效是否出现
    saw = {'run': False, 'attack': False, 'hit': False, 'float': False, 'fx': False,
           'freeze': False, 'shake': False}
    for _ in range(900):
        win._advance(1 / 60.0)
        for s in ('L', 'R'):
            st = win.arena.state[s]
            if st in saw:
                saw[st] = True
        if win.arena.floats:
            saw['float'] = True
        if win.arena.fx:
            saw['fx'] = True
        if win._freeze > 0:
            saw['freeze'] = True
        if win.arena.shake > 0:
            saw['shake'] = True
        if win.pos >= len(win.frames):
            break
    chk('出现移动（冲锋）', saw['run'], str(saw))
    chk('出现攻击动作', saw['attack'], str(saw))
    chk('出现受击动作', saw['hit'], str(saw))
    chk('出现伤害飘字', saw['float'], str(saw))
    chk('出现命中特效（拳风线+星爆）', saw['fx'], str(saw))
    chk('出现 hit-stop 顿帧', saw['freeze'], str(saw))
    chk('出现舞台震动', saw['shake'], str(saw))
    chk('战报逐条出现', win.report.toPlainText().strip() != '', win.report.toPlainText()[:30])
    chk('舞台渲染（含飘字/受击/特效）', not win.arena.grab().toImage().isNull())
    win.skip()
    chk('跳过到末帧', win.pos == len(win.frames), '%d/%d' % (win.pos, len(win.frames)))
    chk('战报完整（含原版文字）', len(win.report.toPlainText()) > 100,
        str(len(win.report.toPlainText())))
    chk('血条跳到最终值', win.hud_l.qi._disp == win.hud_l.qi._cur,
        '%s vs %s' % (win.hud_l.qi._disp, win.hud_l.qi._cur))
    chk('结果遮罩显示（胜/败）', (not win.result_overlay.isHidden())
        and win.result_overlay.title in ('胜利', '败北', '平局', '脱身'),
        win.result_overlay.title)
    win.close()
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not fail else 'FAIL', ok, ok + len(fail)))
    if fail:
        print('FAILED:', fail)
    return 0 if not fail else 1


if __name__ == '__main__':
    if '--smoke' in sys.argv:
        sys.exit(smoke())
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    result = _first_ready_fight()
    win = FightWindow(result, scene='城镇室外', player_name='测试侠客')
    win.show()
    win.start()
    sys.exit(app.exec_())
