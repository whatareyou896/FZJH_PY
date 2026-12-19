import ast, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = r'E:\PythonProject\fzjh_re\jhserver\fz_api'
for fn in sorted(os.listdir(HERE)):
    if not fn.endswith('.py') or fn.startswith('_'): continue
    src = open(os.path.join(HERE, fn), encoding='utf-8').read()
    try:
        tree = ast.parse(src)
    except Exception as e:
        print(fn, 'PARSE ERR', e); continue
    handle = None
    eps = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == 'ENDPOINTS':
                    try: eps = ast.literal_eval(node.value)
                    except Exception: eps = None
        if isinstance(node, ast.FunctionDef) and node.name == 'handle':
            handle = node
    if handle is None or eps is None:
        print('%-26s eps=%s handle=%s' % (fn, len(eps) if eps else None, bool(handle))); continue
    ep_branches = set()
    ret_none_top = 0
    def walk_body(stmts, top):
        global ret_none_top
        n = 0
        for st in stmts:
            for sub in ast.walk(st) if top else []:
                pass
        return n
    names = set()
    for node in ast.walk(handle):
        if isinstance(node, ast.Compare):
            s = ast.unparse(node)
            for e in eps:
                if repr(e) in s or '"%s"' % e in s:
                    names.add(e)
    # count 'return None' in handle
    rn = sum(1 for n in ast.walk(handle) if isinstance(n, ast.Return) and n.value is None)
    rn2 = sum(1 for n in ast.walk(handle) if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and n.value.value is None)
    print('%-26s eps=%-4d mentioned=%-4d not_mentioned=%-3d returnNone=%d' % (fn, len(eps), len(names), len(eps)-len(names), rn+rn2))
    miss = [e for e in eps if e not in names]
    if miss and len(miss) <= 12:
        print('      not mentioned:', miss)
