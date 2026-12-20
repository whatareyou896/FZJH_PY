# -*- coding: utf-8 -*-
"""从原版战斗录屏抠出黄色武人的动作帧 → assets/fight/xiaoren/

源：tupian/zhoudoulupin.mp4（原版战斗录屏，720x1560 @29fps，crop 720:480:0:230, fps=30）
方法：ffmpeg 抽帧 → 按 bbox 裁切 → 黄色阈值抠图（统一原版亮黄 #f2e21b）→ 2x 预放大

产物：
  idle_r.png    我方待机（面右）        帧 0   bbox(179,324,224,387)
  idle_l.png    敌方待机（面左）        帧 0   bbox(514,326,565,394)
  run_r1..4.png 我方奔跑 4 帧（面右）   帧 13/15/17/19
  run_l1..4.png 敌方奔跑 4 帧（镜像）
  attack_r.png  我方推掌（主攻击帧）    帧 44  bbox(484,324,557,392)
  attack2_r.png 我方起手（次攻击帧）    帧 22  bbox(438,339,500,393)
  attack_l / attack2_l  敌方（镜像）
  hit_l.png     受击后仰（面左）        帧 44  bbox(581,336,613,392)
  hit_r.png     受击后仰（镜像）
  down.png      倒地（保留自上一条录屏 Screenrecording_*.mp4，不覆盖）

用法：D:/software/python/python pc_client/tools/make_youxia.py [--ffmpeg <path>]
"""
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PC = os.path.dirname(HERE)
ROOT = os.path.dirname(PC)
SRC = os.path.join(ROOT, 'tupian', 'zhoudoulupin.mp4')
OUT = os.path.join(PC, 'assets', 'fight', 'xiaoren')

# (输出名, 帧号(0-based), bbox(x0,y0,x1,y1)) —— 帧为 crop=720:480:0:230 后的局部坐标
SPEC = [
    ('idle_r.png', 0, (179, 324, 224, 387)),
    ('idle_l.png', 0, (514, 326, 565, 394)),
    ('run_r1.png', 13, (186, 325, 235, 393)),
    ('run_r2.png', 15, (327, 317, 383, 379)),
    ('run_r3.png', 17, (444, 293, 497, 355)),
    ('run_r4.png', 19, (459, 324, 515, 385)),
    ('attack_r.png', 44, (484, 324, 557, 392)),
    ('attack2_r.png', 22, (438, 339, 500, 393)),
    ('hit_l.png', 44, (581, 336, 613, 392)),
]
MIRROR = [
    ('run_r1.png', 'run_l1.png'), ('run_r2.png', 'run_l2.png'),
    ('run_r3.png', 'run_l3.png'), ('run_r4.png', 'run_l4.png'),
    ('attack_r.png', 'attack_l.png'), ('attack2_r.png', 'attack2_l.png'),
    ('hit_l.png', 'hit_r.png'),
]
PAD = 2
SCALE = 2


def find_ffmpeg(argv):
    if '--ffmpeg' in argv:
        p = argv[argv.index('--ffmpeg') + 1]
        if os.path.isfile(p):
            return p
    cands = [
        r'C:/Users/AUSU/AppData/Local/CapCut/Apps/7.0.0.2812/ffmpeg.exe',
        r'D:/software/bilibidown/ffmpeg.exe',
        shutil.which('ffmpeg') or '',
    ]
    probe = tempfile.mkdtemp(prefix='probe_')
    try:
        for c in cands:
            if c and os.path.isfile(c):
                try:
                    r = subprocess.run([c, '-hide_banner', '-loglevel', 'error', '-ss', '0',
                                        '-i', SRC, '-frames:v', '1',
                                        os.path.join(probe, 'p.jpg'), '-y'],
                                       capture_output=True, timeout=60)
                    if r.returncode == 0 and os.path.isfile(os.path.join(probe, 'p.jpg')):
                        return c
                except Exception:
                    pass
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    return None


def cut_yellow(im, bbox):
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - PAD), max(0, y0 - PAD)
    x1, y1 = min(im.width - 1, x1 + PAD), min(im.height - 1, y1 + PAD)
    crop = im.convert('RGB').crop((x0, y0, x1 + 1, y1 + 1))
    a = np.asarray(crop).astype(np.float32)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    yel = np.clip((np.minimum(r, g) - b) / 180.0, 0, 1)
    alpha = np.clip((yel - 0.18) / 0.42, 0, 1)
    rgba = np.zeros((a.shape[0], a.shape[1], 4), np.uint8)
    rgba[:, :, 0] = 242
    rgba[:, :, 1] = 226
    rgba[:, :, 2] = 27
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def foot_anchor(img):
    """脚底锚点：底部 20% 行黄色像素 x 范围中点 / 宽。"""
    a = np.asarray(img)[:, :, 3] > 40
    h, w = a.shape
    bot = a[int(h * 0.80):, :]
    xs = np.where(bot.any(axis=0))[0]
    if not len(xs):
        return 0.5
    return float((xs.min() + xs.max()) / 2.0 / w)


def main():
    if not os.path.isfile(SRC):
        print('录屏不存在:', SRC)
        return 1
    ffmpeg = find_ffmpeg(sys.argv)
    if not ffmpeg:
        print('未找到可用的 ffmpeg（需支持 image2 输出）；用 --ffmpeg 指定')
        return 1
    print('ffmpeg:', ffmpeg)
    tmp = tempfile.mkdtemp(prefix='fzjh_xr_')
    try:
        subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-i', SRC,
                        '-vf', 'crop=720:480:0:230,fps=30', '-q:v', '4',
                        os.path.join(tmp, 'f_%04d.jpg'), '-y'], check=True)
        os.makedirs(OUT, exist_ok=True)
        for name, frame, bbox in SPEC:
            im = Image.open(os.path.join(tmp, 'f_%04d.jpg' % (frame + 1)))
            img = cut_yellow(im, bbox)
            img = img.resize((img.width * SCALE, img.height * SCALE), Image.LANCZOS)
            img.save(os.path.join(OUT, name))
            print('saved %-13s %-10s anchor=%.2f' % (name, '%dx%d' % img.size, foot_anchor(img)))
        for src_name, dst_name in MIRROR:
            img = Image.open(os.path.join(OUT, src_name)).transpose(Image.FLIP_LEFT_RIGHT)
            img.save(os.path.join(OUT, dst_name))
            print('saved %-13s %-10s anchor=%.2f' % (dst_name, '%dx%d' % img.size, foot_anchor(img)))
        # 预览拼图
        names = [s[0] for s in SPEC] + [m[1] for m in MIRROR]
        tiles = [Image.open(os.path.join(OUT, n)) for n in names]
        hh = 170
        scaled = [t.resize((max(1, int(t.width * hh / t.height)), hh), Image.LANCZOS)
                  for t in tiles]
        cols = 8
        rows = (len(scaled) + cols - 1) // cols
        W = cols * 200
        sheet = Image.new('RGB', (W, rows * (hh + 34)), (18, 18, 18))
        d = ImageDraw.Draw(sheet)
        for i, (n, s) in enumerate(zip(names, scaled)):
            cx, cy = (i % cols) * 200 + 10, (i // cols) * (hh + 34) + 24
            sheet.paste(s, (cx, cy), s)
            d.text((cx, cy - 18), n[:-4], fill=(255, 200, 120))
        sheet.save(os.path.join(OUT, '_preview.png'))
        print('preview ->', os.path.join(OUT, '_preview.png'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
