# -*- coding: utf-8 -*-
"""路线 1 查阅工具 —— 在明文 Lua 与配表里快速找东西。

用自带的 Python（需 cryptography/luatable 环境）:
    D:/software/python/python lookup.py <命令> [参数]

命令:
    tables [关键词]              列出 client_fz/res/script 下的配表（可按名过滤）
    table  <路径或文件名> [键...]  解析并按 key 下钻，打印 JSON（截断）
    grep   <关键词> [根目录] [扩展名]  在明文 Lua 中搜索关键词（默认 apk_decrypted/assets）
    funcs  <lua文件>             列出文件里定义的函数
    report <关键词>              在 reports/*.md 里搜索（快速定位已有分析）

示例:
    python lookup.py tables skill
    python lookup.py table skill/skill.lua skills AcalanathaRule
    python lookup.py grep "getFinalAttr" jhserver/client_fz/src/app
    python lookup.py funcs jhserver/client_fz/src/app/models/role/Role_Attr.lua
    python lookup.py report 轶闻值
"""
import os
import re
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # fzjh_re
JH = os.path.join(ROOT, 'jhserver')
RES = os.path.join(JH, 'client_fz', 'res', 'script')
APK = os.path.join(ROOT, 'apk_decrypted', 'assets')
REPORTS = os.path.join(ROOT, 'reports')

sys.path.insert(0, JH)


def _walk(root, exts):
    for dp, _, fs in os.walk(root):
        for f in fs:
            if exts is None or os.path.splitext(f)[1].lower() in exts:
                yield os.path.join(dp, f)


def cmd_tables(kw):
    if not os.path.isdir(RES):
        print('配表目录不存在:', RES)
        return
    rows = []
    for p in _walk(RES, {'.lua'}):
        rel = os.path.relpath(p, RES).replace('\\', '/')
        if not kw or kw.lower() in rel.lower():
            rows.append((rel, os.path.getsize(p)))
    rows.sort()
    print('共 %d 张配表%s：' % (len(rows), ('（含 "%s"）' % kw) if kw else ''))
    for rel, size in rows:
        print('  %-62s %8d B' % (rel, size))


def cmd_table(args):
    if not args:
        print('用法: table <路径或文件名> [键...]')
        return
    target = args[0]
    path = target if os.path.isfile(target) else os.path.join(RES, target)
    if not os.path.isfile(path):
        # 模糊找
        hits = [p for p in _walk(RES, {'.lua'}) if target.lower() in p.lower()]
        if len(hits) == 1:
            path = hits[0]
        elif hits:
            print('匹配到多个，请用更精确的路径:')
            for h in hits[:20]:
                print('  ', os.path.relpath(h, RES))
            return
        else:
            print('找不到配表:', target)
            return
    import fz_luatable
    data = fz_luatable.load_lua_table(path)
    print('文件:', os.path.relpath(path, ROOT))
    for k in args[1:]:
        if isinstance(data, dict) and k in data:
            data = data[k]
        else:
            print('键不存在:', k, '| 可选键:', list(data.keys())[:20] if isinstance(data, dict) else type(data))
            return
    out = json.dumps(data, ensure_ascii=False, indent=1)
    if len(out) > 8000:
        out = out[:8000] + '\n... (截断，共 %d 字符)' % len(out)
    print(out)


def cmd_grep(kw, root=None, ext='.lua'):
    if not kw:
        print('用法: grep <关键词> [根目录] [扩展名]')
        return
    root = root or APK
    if not os.path.isdir(root):
        root = os.path.join(ROOT, root)
    exts = {ext} if ext else None
    rx = re.compile(re.escape(kw), re.IGNORECASE)
    count = 0
    for p in _walk(root, exts):
        try:
            with open(p, encoding='utf-8', errors='replace') as f:
                for i, line in enumerate(f, 1):
                    if rx.search(line):
                        print('%s:%d: %s' % (os.path.relpath(p, ROOT), i, line.strip()[:160]))
                        count += 1
                        if count >= 200:
                            print('... (最多显示 200 条)')
                            return
        except OSError:
            pass
    print('命中 %d 条（根目录 %s）' % (count, os.path.relpath(root, ROOT)))


def cmd_funcs(path):
    if not path:
        print('用法: funcs <lua文件>')
        return
    if not os.path.isfile(path):
        p2 = os.path.join(ROOT, path)
        path = p2 if os.path.isfile(p2) else path
    if not os.path.isfile(path):
        print('找不到文件:', path)
        return
    rx = re.compile(r'^\s*(?:local\s+)?function\s+([\w.:]+)\s*\(')
    with open(path, encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f, 1):
            m = rx.match(line)
            if m:
                print('%5d  %s' % (i, m.group(1)))


def cmd_report(kw):
    if not kw:
        print('用法: report <关键词>')
        return
    rx = re.compile(re.escape(kw), re.IGNORECASE)
    for p in sorted(_walk(REPORTS, {'.md'})):
        try:
            with open(p, encoding='utf-8', errors='replace') as f:
                for i, line in enumerate(f, 1):
                    if rx.search(line):
                        print('%s:%d: %s' % (os.path.basename(p), i, line.strip()[:180]))
        except OSError:
            pass


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd, args = sys.argv[1], sys.argv[2:]
    {
        'tables': lambda: cmd_tables(args[0] if args else None),
        'table': lambda: cmd_table(args),
        'grep': lambda: cmd_grep(args[0] if args else None, args[1] if len(args) > 1 else None,
                                 args[2] if len(args) > 2 else '.lua'),
        'funcs': lambda: cmd_funcs(args[0] if args else None),
        'report': lambda: cmd_report(args[0] if args else None),
    }.get(cmd, lambda: print(__doc__))()


if __name__ == '__main__':
    main()
