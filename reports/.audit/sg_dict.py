import ast, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = r'E:\PythonProject\fzjh_re\jhserver\fz_api'
for fn in sorted(os.listdir(HERE)):
    if not fn.endswith('.py') or fn.startswith('_'): continue
    src = open(os.path.join(HERE, fn), encoding='utf-8').read()
    tree = ast.parse(src)
    eps=None
    dicts={}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0], ast.Name):
            nm=node.targets[0].id
            if nm=='ENDPOINTS':
                try: eps=ast.literal_eval(node.value)
                except Exception: pass
            if isinstance(node.value, ast.Dict) and nm in ('_HANDLERS','_H','_ROUTES','HANDLERS'):
                keys=[]
                for k in node.value.keys:
                    if isinstance(k, ast.Constant) and isinstance(k.value,str): keys.append(k.value)
                dicts[nm]=keys
    if not dicts: continue
    for nm,keys in dicts.items():
        # find tuple-AND patterns in source strings: skip
        if eps is None: continue
        missing=[e for e in eps if e not in keys]
        extra=[k for k in keys if k not in eps]
        print('%-22s %s keys=%-3d eps=%-3d in_dict=%-3d missing_from_dict=%-3d keys_not_in_eps=%d %s' % (fn, nm, len(keys), len(eps), len(eps)-len(missing), len(missing), len(extra), (missing[:10] if missing else '')))
