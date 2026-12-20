# -*- coding: utf-8 -*-
"""从原版运行截图（tupian/）抠出战斗画面里的黄色武人剪影 → assets/fight/xiaoren/。

用法：D:/software/python/python pc_client/tools/make_youxia.py
  源：tupian/duizhan.png / duizhan1.png / duizhan3.png（原版运行截图）
  产物（颜色统一为原版亮黄 #f2e21b，alpha 按黄色饱和度生成抗锯齿边）：
    stand_r.png   我方站立（朝右）      from duizhan.png   bbox(121,327,164,384)
    stand_l.png   敌方站立（朝左）      from duizhan1.png  bbox(398,328,446,381) 水平镜像
    attack_r.png  我方出招（朝右）      from duizhan1.png  bbox(455,319,506,390) 水平镜像
    attack_l.png  敌方出招（朝左）      from duizhan1.png  bbox(455,319,506,390)
    down_l.png    倒地（朝左，旋转生成）
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PC = os.path.dirname(HERE)
ROOT = os.path.dirname(PC)
SRC = os.path.join(ROOT, 'tupian')
OUT = os.path.join(PC, 'assets', 'fight', 'xiaoren')

# (输出名, 源截图, bbox(x0,y0,x1,y1), 水平翻转)
SPEC = [
    ('stand_r.png', 'duizhan.png', (121, 327, 164, 384), False),
    ('stand_l.png', 'duizhan1.png', (398, 328, 446, 381), True),
    ('attack_r.png', 'duizhan1.png', (455, 319, 506, 390), True),
    ('attack_l.png', 'duizhan1.png', (455, 319, 506, 390), False),
]
PAD = 2


def cut(im, bbox):
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - PAD), max(0, y0 - PAD)
    x1, y1 = min(im.width - 1, x1 + PAD), min(im.height - 1, y1 + PAD)
    crop = im.convert('RGB').crop((x0, y0, x1 + 1, y1 + 1))
    a = np.asarray(crop).astype(np.float32)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    yel = np.clip((np.minimum(r, g) - b) / 180.0, 0, 1)
    alpha = np.clip((yel - 0.18) / 0.42, 0, 1)
    rgba = np.zeros((a.shape[0], a.shape[1], 4), dtype=np.uint8)
    rgba[:, :, 0] = 242
    rgba[:, :, 1] = 226
    rgba[:, :, 2] = 27
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, src, bbox, flip in SPEC:
        im = Image.open(os.path.join(SRC, src))
        img = cut(im, bbox)
        if flip:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        # 2x 预放大（边缘抗锯齿更顺，UI 再缩小显示更平滑）
        img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
        img.save(os.path.join(OUT, name))
        print('saved', name, img.size)
    # 倒地：站姿顺时针 90° + 半透明
    st = Image.open(os.path.join(OUT, 'stand_l.png')).rotate(-90, expand=True)
    a = np.asarray(st).copy()
    a[:, :, 3] = (a[:, :, 3] * 0.85).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(os.path.join(OUT, 'down_l.png'))
    print('saved down_l.png', st.size)


if __name__ == '__main__':
    main()
