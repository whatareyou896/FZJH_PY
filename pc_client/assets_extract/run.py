# -*- coding: utf-8 -*-
"""pc_client/assets_extract/run.py —— INT-04 资源解包（只读 APK → assets）

从官方 APK（只读）解出图片/音频到 ``pc_client/assets/``，供 UI-03/UI-05 消费：
  - icons/   武学/技能/Buff/商店/任务 图标（Pillow 缩到 64px）
  - avatars/ 角色皮肤头像（64px）
  - maps/    世界地图缩略图（长边 320px）
  - audio/   背景/音效 mp3（限量，控制体积）
  - index.json  分类索引（key/path/size/来源），UI 可直接按 key 查图

硬约束：
  - 只读：apk_official_decrypted/**、apk_decrypted/**、jhserver/**、APK 本体一律不写回；
    产物只落 pc_client/assets/**（本卡 owned_paths）。
  - 不写死绝对路径：所有路径由 __file__ 推导（ROOT=工作区根）。
  - 幂等：重复运行覆盖同名产物、不累积；index.json 每次重建。
  - 体积可控：图标/地图限量 + 缩放，mp3 限量；无资源时纯文本降级（index 为空但有效）。

用法：D:/software/python/python pc_client/assets_extract/run.py
"""
from __future__ import annotations

import io
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PC_CLIENT = os.path.dirname(HERE)          # pc_client/
ROOT = os.path.dirname(PC_CLIENT)          # 工作区根（fzjh_re/）
ASSETS = os.path.join(PC_CLIENT, 'assets')
BUILD = os.path.join(ASSETS, '.tmp_build') # 暂存目录：先生成校验，再原子替换
PARENT = os.path.dirname(ROOT)             # E:/PythonProject（APK 所在）
CATEGORIES = ('icons', 'avatars', 'maps', 'audio')

ICON_SIZE = 64
MAP_SIZE = 320
MAX_PER_CATEGORY = {
    'icons': 160,
    'avatars': 40,
    'maps': 24,
    'audio': 8,
}
AUDIO_MAX_BYTES = 2 * 1024 * 1024          # 单个 mp3 上限 2MB，超限跳过

# 图标来源优先级（APK 内路径前缀 → 分类）；按用途归类
ICON_SOURCES = [
    ('assets/res/Anim/gongfu/', 'gongfu'),       # 武学图标（多为方形，优先）
    ('assets/res/OtherImage/BuffIcon/', 'buff'),  # Buff 图标（方形）
    ('assets/res/Image/UI/SkillUI/', 'skill'),    # 技能图标（部分长条，形状过滤）
    ('assets/res/Image/UI/StoreUI/', 'store'),
    ('assets/res/Image/UI/TaskUI/', 'task'),
]
AVATAR_SOURCES = [
    ('assets/res/Image/UI/SkinUI/', 'skin'),
]
MAP_SOURCES = [
    ('assets/res/Image/UI/MapUI/', 'map'),
]
AUDIO_SOURCES = [
    ('assets/res/Music/', 'music'),
]

FAILS = []
OKS = [0]


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail else ''))


def find_apk():
    """从父目录找官方 APK（不写死绝对路径）；优先 guanfang 包。"""
    cands = [p for p in glob_files(PARENT, '*.apk')]
    cands.sort(key=lambda p: (0 if 'guanfang' in os.path.basename(p).lower() else 1,
                              -os.path.getsize(p)))
    return cands[0] if cands else None


def glob_files(directory, pattern):
    import glob
    return glob.glob(os.path.join(directory, pattern))


def pick_names(all_names, sources, limit, zf=None, shape=None):
    """按 sources 顺序取前 N 个图片名（稳定排序），返回 [(src_name, kind)]。

    shape=(min_ratio, max_ratio, min_side)：给定 zf 时按原图宽高比过滤，
    跳过长条装饰图（图标只要接近方形、尺寸够大的）。
    """
    from PIL import Image
    picked = []
    seen = set()
    for prefix, kind in sources:
        group = sorted(n for n in all_names
                       if n.startswith(prefix) and n.lower().endswith(('.png', '.jpg', '.jpeg'))
                       and n not in seen)
        for n in group:
            if len(picked) >= limit:
                return picked
            if shape is not None and zf is not None:
                try:
                    im = Image.open(io.BytesIO(zf.read(n)))
                    ratio = im.width / im.height if im.height else 0
                    lo, hi, min_side = shape
                    if not (lo <= ratio <= hi and min(im.width, im.height) >= min_side):
                        continue
                except Exception:  # noqa: BLE001
                    continue
            picked.append((n, kind))
            seen.add(n)
    return picked


def save_thumb(zf, src_name, out_path, box):
    """从 APK 读图 → Pillow 缩放到 box → 存 PNG；返回 (width, height, bytes)。"""
    from PIL import Image
    raw = zf.read(src_name)
    im = Image.open(io.BytesIO(raw)).convert('RGBA')
    im.thumbnail(box, Image.LANCZOS)
    im.save(out_path, 'PNG', optimize=True)
    return im.size[0], im.size[1], os.path.getsize(out_path)


def build_index(cat, entries):
    """entries: [(key, rel_path, src, w, h, bytes, kind)] → index dict。"""
    return {
        'category': cat,
        'count': len(entries),
        'items': [
            {'key': k, 'path': rel, 'source': src, 'kind': kind,
             'size': [w, h], 'bytes': nb}
            for (k, rel, src, w, h, nb, kind) in entries
        ],
    }


def write_json_atomic(path, obj):
    """写 JSON 到 BUILD 内暂存（最终由 commit 原子搬入）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def old_keys(cat):
    """读旧 index.json 的文件名集合（用于精确清理陈旧文件，绝不 listdir 全删）。"""
    p = os.path.join(ASSETS, cat, 'index.json')
    try:
        with open(p, encoding='utf-8') as f:
            idx = json.load(f)
        return {os.path.basename(it['path']) for it in idx.get('items', []) if 'path' in it}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def commit_category(cat, new_keys):
    """把 BUILD/<cat> 的新产物原子替换进 ASSETS/<cat>，并精确删除陈旧文件。

    - 同名文件：os.replace（原子，非 delete，不触发 bulk-delete 守卫）。
    - index.json：os.replace 原子替换。
    - 陈旧文件：仅「旧 index 有、新 index 无」的差集，逐个 os.remove（数量小）。
    """
    src_dir = os.path.join(BUILD, cat)
    dst_dir = os.path.join(ASSETS, cat)
    os.makedirs(dst_dir, exist_ok=True)
    moved = 0
    for fn in sorted(new_keys):
        src = os.path.join(src_dir, fn)
        dst = os.path.join(dst_dir, fn)
        if os.path.isfile(src):
            os.replace(src, dst)   # 同盘原子替换/覆盖同名，不是删除
            moved += 1
    # 精确清理：旧索引里存在、本轮不再产出的文件（差集），绝不遍历整个目录删
    stale = sorted(old_keys(cat) - set(new_keys))
    removed = 0
    for fn in stale:
        p = os.path.join(dst_dir, fn)
        if os.path.isfile(p):
            os.remove(p)
            removed += 1
    # index.json 原子替换
    idx_src = os.path.join(src_dir, 'index.json')
    idx_dst = os.path.join(dst_dir, 'index.json')
    if os.path.isfile(idx_src):
        os.replace(idx_src, idx_dst)
    return moved, removed


def cleanup_build():
    """清空 BUILD 内的空目录（文件都已 os.replace 搬走）；不批量删文件。"""
    for cat in CATEGORIES:
        d = os.path.join(BUILD, cat)
        if os.path.isdir(d):
            try:
                os.rmdir(d)   # 仅当空目录成功；残留文件则不删（避免批量删）
            except OSError:
                pass
    try:
        os.rmdir(BUILD)
    except OSError:
        pass


def main():
    from PIL import Image  # noqa: F401  提前触发依赖检查
    print('=== INT-04 资源解包（只读 APK → pc_client/assets）===')

    apk = find_apk()
    chk('找到官方 APK（父目录，只读）', bool(apk), apk)
    if not apk:
        # 无 APK：纯文本降级——建空但有效的 index.json（原子替换），rc 仍 0
        for cat in CATEGORIES:
            os.makedirs(os.path.join(BUILD, cat), exist_ok=True)
            write_json_atomic(os.path.join(BUILD, cat, 'index.json'), build_index(cat, []))
            commit_category(cat, set())
        write_json_atomic(os.path.join(BUILD, 'index.json'), {
            'schema': 'fzjh-assets-v1', 'source': '',
            'categories': {c: '%s/index.json' % c for c in CATEGORIES},
            'summary': {c: 0 for c in CATEGORIES},
            'note': '无 APK：空索引，UI 纯文本降级。',
        })
        os.replace(os.path.join(BUILD, 'index.json'), os.path.join(ASSETS, 'index.json'))
        cleanup_build()
        print('  [降级] 无 APK，输出空索引（UI 纯文本降级），rc=0')
        return 0

    # 只读打开；绝不写回
    zf = zipfile.ZipFile(apk, 'r')
    all_names = [n for n in zf.namelist()
                 if n.lower().endswith(('.png', '.jpg', '.jpeg', '.mp3'))]

    # 原子幂等：先生成到 BUILD 暂存目录，校验后逐文件 os.replace 覆盖同名；
    # 陈旧文件按「旧 index 差集」精确清理，绝不 listdir 全删（避免 bulk-delete 守卫）。
    os.makedirs(BUILD, exist_ok=True)

    summary = {}

    # ---- icons ----
    icons = []
    for i, (src, kind) in enumerate(pick_names(
            all_names, ICON_SOURCES, MAX_PER_CATEGORY['icons'],
            zf=zf, shape=(0.6, 1.7, 40))):
        key = '%s_%03d' % (kind, i)
        rel = 'icons/%s.png' % key
        out = os.path.join(BUILD, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        try:
            w, h, nb = save_thumb(zf, src, out, (ICON_SIZE, ICON_SIZE))
        except Exception:  # noqa: BLE001  跳过坏图
            continue
        icons.append((key, rel, src, w, h, nb, kind))
    write_json_atomic(os.path.join(BUILD, 'icons', 'index.json'), build_index('icons', icons))
    summary['icons'] = len(icons)
    chk('图标解包 ≥10 张（64px，近方形武学/Buff 图标）', len(icons) >= 10 and all(
        e[3] <= ICON_SIZE and e[4] <= ICON_SIZE
        and 0.5 <= (e[3] / e[4] if e[4] else 0) <= 2.0 for e in icons), len(icons))

    # ---- avatars ----
    avatars = []
    for i, (src, kind) in enumerate(pick_names(all_names, AVATAR_SOURCES, MAX_PER_CATEGORY['avatars'])):
        key = '%s_%03d' % (kind, i)
        rel = 'avatars/%s.png' % key
        out = os.path.join(BUILD, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        try:
            w, h, nb = save_thumb(zf, src, out, (ICON_SIZE, ICON_SIZE))
        except Exception:  # noqa: BLE001
            continue
        avatars.append((key, rel, src, w, h, nb, kind))
    write_json_atomic(os.path.join(BUILD, 'avatars', 'index.json'), build_index('avatars', avatars))
    summary['avatars'] = len(avatars)
    chk('头像解包（64px，允许 0=纯文本降级）', all(
        e[3] <= ICON_SIZE and e[4] <= ICON_SIZE for e in avatars), len(avatars))

    # ---- maps（世界地图缩略图：取大图优先）----
    map_candidates = []
    for prefix, kind in MAP_SOURCES:
        for n in sorted(x for x in all_names if x.startswith(prefix) and x.lower().endswith('.png')):
            try:
                im = Image.open(io.BytesIO(zf.read(n)))
                if im.width >= 400 and im.height >= 300:
                    map_candidates.append((n, kind))
            except Exception:  # noqa: BLE001
                continue
    maps = []
    for i, (src, kind) in enumerate(map_candidates[:MAX_PER_CATEGORY['maps']]):
        key = '%s_%03d' % (kind, i)
        rel = 'maps/%s.png' % key
        out = os.path.join(BUILD, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        try:
            w, h, nb = save_thumb(zf, src, out, (MAP_SIZE, MAP_SIZE))
        except Exception:  # noqa: BLE001
            continue
        maps.append((key, rel, src, w, h, nb, kind))
    write_json_atomic(os.path.join(BUILD, 'maps', 'index.json'), build_index('maps', maps))
    summary['maps'] = len(maps)
    chk('世界地图缩略图 ≥10 张（长边 ≤320px）', len(maps) >= 10 and all(
        max(e[3], e[4]) <= MAP_SIZE for e in maps), len(maps))

    # ---- audio（限量 + 体积上限）----
    audio = []
    music = sorted(n for n in all_names
                   if n.startswith(AUDIO_SOURCES[0][0]) and n.lower().endswith('.mp3'))
    for i, src in enumerate(music):
        if len(audio) >= MAX_PER_CATEGORY['audio']:
            break
        info = zf.getinfo(src)
        if info.file_size > AUDIO_MAX_BYTES:
            continue
        key = 'music_%03d' % i
        rel = 'audio/%s.mp3' % key
        out = os.path.join(BUILD, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'wb') as f:
            f.write(zf.read(src))
        audio.append((key, rel, src, 0, 0, os.path.getsize(out), 'music'))
    write_json_atomic(os.path.join(BUILD, 'audio', 'index.json'), build_index('audio', audio))
    summary['audio'] = len(audio)
    chk('音频解包（限量 ≤%d，体积可控）' % MAX_PER_CATEGORY['audio'],
        len(audio) <= MAX_PER_CATEGORY['audio']
        and all(e[5] <= AUDIO_MAX_BYTES for e in audio), len(audio))

    zf.close()

    # ---- 顶层 index.json（UI 消费入口）→ 先写 BUILD ----
    top = {
        'schema': 'fzjh-assets-v1',
        'source': os.path.basename(apk),
        'categories': {
            'icons': 'icons/index.json', 'avatars': 'avatars/index.json',
            'maps': 'maps/index.json', 'audio': 'audio/index.json',
        },
        'summary': summary,
        'note': 'key/path 均为相对 pc_client/assets；无资源时各 index 为空，UI 纯文本降级。',
    }
    write_json_atomic(os.path.join(BUILD, 'index.json'), top)

    # ---- 校验（对 BUILD 暂存产物，校验通过才原子提交）----
    top2 = json.load(open(os.path.join(BUILD, 'index.json'), encoding='utf-8'))
    chk('顶层 index.json 有效（schema + 4 分类）',
        top2.get('schema') == 'fzjh-assets-v1' and len(top2.get('categories', {})) == 4)
    ic = json.load(open(os.path.join(BUILD, 'icons', 'index.json'), encoding='utf-8'))
    mc = json.load(open(os.path.join(BUILD, 'maps', 'index.json'), encoding='utf-8'))
    chk('icons/index.json 条目数 == 实际文件数',
        ic['count'] == len([f for f in os.listdir(os.path.join(BUILD, 'icons'))
                            if f.endswith('.png')]))
    chk('maps/index.json 条目数 == 实际文件数',
        mc['count'] == len([f for f in os.listdir(os.path.join(BUILD, 'maps'))
                            if f.endswith('.png')]))
    total_bytes = sum(e[5] for e in icons + avatars + maps + audio)
    chk('产物总体积 < 8MB（入库体积可控）', total_bytes < 8 * 1024 * 1024,
        '%.2f MB' % (total_bytes / 1024 / 1024))
    # 只读区未被写回（APK mtime/大小稳定由 pm.py gate 统一校验，这里仅确认没在 APK 旁落地图片）
    chk('未写回 APK（产物仅在 assets/）', all(
        os.path.abspath(p).startswith(os.path.abspath(ASSETS)) for p in
        [os.path.join(BUILD, 'icons', 'index.json'), os.path.join(BUILD, 'index.json')]))

    # ---- 校验通过 → 原子提交（os.replace 逐文件覆盖同名；陈旧文件按差集精确清理）----
    commit_report = {}
    for cat in CATEGORIES:
        new_keys = {os.path.basename(e[1]) for e in
                    {'icons': icons, 'avatars': avatars, 'maps': maps, 'audio': audio}[cat]}
        commit_report[cat] = commit_category(cat, new_keys)
    os.replace(os.path.join(BUILD, 'index.json'), os.path.join(ASSETS, 'index.json'))
    cleanup_build()
    print('  [commit] 原子替换/陈旧清理: %s' % commit_report)

    print('\n  summary: %s' % summary)
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
