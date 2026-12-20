# -*- coding: utf-8 -*-
"""从原版战斗录屏抠出黄色武人的动作帧 → assets/fight/xiaoren/

源：tupian/Screenrecording_20261220_211109_com.xhtt.app.fzjh.mp4（原版竖屏战斗录屏）
方法：ffmpeg 抽帧（crop 720:400:0:230, fps=30）→ 按连通域黄色阈值抠出小人 → 2x 预放大

产物（颜色统一原版亮黄 #f2e21b，alpha 由黄色饱和度生成抗锯齿边）：
  idle_r.png    我方待机（面右）       帧 24  bbox(258,325,307,393)
  idle_l.png    敌方待机（面左）       帧 24  bbox(597,312,657,395)
  run_r1/2.png  我方跑动 2 帧（面右）  帧 32/38
  run_l1/2.png  敌方跑动（镜像）
  attack_r.png  我方突刺（面右）       帧 112 bbox(201,327,286,393)
  attack_l.png  敌方突刺（镜像）
  hit_l.png     受击后仰（面左）       帧 0   bbox(588,323,644,393)
  hit_r.png     受击后仰（镜像）
  down.png      倒地                  帧 0   bbox(519,364,573,395)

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
SRC = os.path.join(ROOT, 'tupian', 'Screenrecording_20261220_211109_com.xhtt.app.fzjh.mp4')
OUT = os.path.join(PC, 'assets', 'fight', 'xiaoren')

# (输出名, 帧号(0-based), bbox(x0,y0,x1,y1)，crop 后坐标系)
SPEC = [
    ('idle_r.png', 24, (258, 325, 307, 393)),
    ('idle_l.png', 24, (597, 312, 657, 395)),
    ('run_r1.png', 32, (404, 317, 459, 378)),
    ('run_r2.png', 38, (540, 326, 594, 387)),
    ('attack_r.png', 112, (201, 327, 286, 393)),
    ('hit_l.png', 0, (588, 323, 644, 393)),
    ('down.png', 0, (519, 364, 573, 395)),
]
MIRROR = [
    ('run_r1.png', 'run_l1.png'),
    ('run_r2.png', 'run_l2.png'),
    ('attack_r.png', 'attack_l.png'),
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
                        '-vf', 'crop=720:400:0:230,fps=30', '-q:v', '4',
                        os.path.join(tmp, 'f_%04d.jpg'), '-y'], check=True)
        os.makedirs(OUT, exist_ok=True)
        for name, frame, bbox in SPEC:
            im = Image.open(os.path.join(tmp, 'f_%04d.jpg' % (frame + 1)))
            img = cut_yellow(im, bbox)
            img = img.resize((img.width * SCALE, img.height * SCALE), Image.LANCZOS)
            img.save(os.path.join(OUT, name))
            print('saved', name, img.size)
        for src_name, dst_name in MIRROR:
            img = Image.open(os.path.join(OUT, src_name)).transpose(Image.FLIP_LEFT_RIGHT)
            img.save(os.path.join(OUT, dst_name))
            print('saved', dst_name, img.size)
        # 拼一张预览
        names = [s[0] for s in SPEC] + [m[1] for m in MIRROR]
        tiles = [Image.open(os.path.join(OUT, n)) for n in names]
        hh = 180
        scaled = [t.resize((max(1, int(t.width * hh / t.height)), hh), Image.LANCZOS)
                  for t in tiles]
        W = sum(s.width for s in scaled) + 16 * (len(scaled) + 1)
        sheet = Image.new('RGB', (W, hh + 44), (18, 18, 18))
        d = ImageDraw.Draw(sheet)
        x = 16
        for n, s in zip(names, scaled):
            sheet.paste(s, (x, 32), s)
            d.text((x, 8), n[:-4], fill=(255, 200, 120))
            x += s.width + 16
        sheet.save(os.path.join(OUT, '_preview.png'))
        print('preview ->', os.path.join(OUT, '_preview.png'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
