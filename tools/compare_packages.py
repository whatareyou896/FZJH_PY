# -*- coding: utf-8 -*-
"""Compare decrypted APK assets vs the shipped 本地包 / jhserver client_fz."""
import os
import sys


def norm(b):
    return b.replace(b'\r\n', b'\n')


def walk(root):
    out = {}
    for r, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(r, f)
            out[os.path.relpath(p, root).replace(os.sep, '/')] = p
    return out


apk_dir = sys.argv[1] if len(sys.argv) > 1 else r'E:\PythonProject\fzjh_re\apk_decrypted'
apk_files = {}
for rel, p in walk(apk_dir).items():
    rel2 = rel[len('assets/'):] if rel.startswith('assets/') else rel
    apk_files[rel2] = p
print('apk_decrypted files:', len(apk_files))

roots = [
    ('本地包-25.07.23', r'E:\PythonProject\fzjh-resources-main\fzjh-resources-main\本地包\本地包-25.07.23\assets'),
    ('本地包-25.08.28', r'E:\PythonProject\fzjh-resources-main\fzjh-resources-main\本地包\本地包-25.08.28\assets'),
    ('jhserver/client_fz', r'E:\PythonProject\fzjh_re\jhserver\client_fz'),
    ('jhserver/client_ink', r'E:\PythonProject\fzjh_re\jhserver\client_ink'),
]
for label, root in roots:
    if not os.path.isdir(root):
        print(label, 'MISSING', root)
        continue
    pkg = walk(root)
    same = diff = only_apk = only_pkg = 0
    diff_ex = []
    only_pkg_ex = []
    for rel, ap in apk_files.items():
        pp = pkg.get(rel)
        if pp is None:
            only_apk += 1
            continue
        a = norm(open(ap, 'rb').read())
        b = norm(open(pp, 'rb').read())
        if a == b:
            same += 1
        else:
            diff += 1
            if len(diff_ex) < 6:
                diff_ex.append(rel)
    for rel in pkg:
        if rel not in apk_files:
            only_pkg += 1
            if len(only_pkg_ex) < 6:
                only_pkg_ex.append(rel)
    print('%-20s files=%-5d same=%-5d diff=%-4d only_apk=%-4d only_pkg=%-4d' % (label, len(pkg), same, diff, only_apk, only_pkg))
    print('    diff examples:', diff_ex)
    print('    only_pkg examples:', only_pkg_ex)
