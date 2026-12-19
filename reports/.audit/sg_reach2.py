import ast, os, sys, io, builtins
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = r'E:\PythonProject\fzjh_re\jhserver\fz_api'
def modfuncs(tree):
    return {n.name: n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def called_names(node):
    out=set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f=n.func
            if isinstance(f, ast.Name): out.add(f.id)
            elif isinstance(f, ast.Attribute): out.add(f.attr)
    return out
grand_total_eps=0; grand_un=0
for fn in sorted(os.listdir(HERE)):
    if not fn.endswith('.py') or fn.startswith('_'): continue
    src = open(os.path.join(HERE, fn), encoding='utf-8').read()
    tree = ast.parse(src)
    eps=None; handle=None; name=None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id=='ENDPOINTS':
                    try: eps=ast.literal_eval(node.value)
                    except Exception: eps=None
                if isinstance(t, ast.Name) and t.id=='NAME':
                    try: name=ast.literal_eval(node.value)
                    except Exception: name=None
        if isinstance(node, ast.FunctionDef) and node.name=='handle': handle=node
    if eps is None or handle is None: continue
    funcs = modfuncs(tree)
    # closures reachable
    seen=set(); stack=['handle']; lits=set()
    while stack:
        f=stack.pop()
        if f in seen or f not in funcs: continue
        seen.add(f)
        nd=funcs[f]
        for n in ast.walk(nd):
            if isinstance(n, ast.Constant) and isinstance(n.value,str): lits.add(n.value)
        # comprehension scopes
        for n in ast.walk(nd):
            if isinstance(n,(ast.Lambda,ast.FunctionDef,ast.comprehension)):
                for m in ast.walk(n):
                    if isinstance(m, ast.Constant) and isinstance(m.value,str): lits.add(m.value)
        for c in called_names(nd):
            if c in funcs: stack.append(c)
    reach=[e for e in eps if e in lits]
    un=[e for e in eps if e not in lits]
    grand_total_eps+=len(eps); grand_un+=len(un)
    print('%-24s eps=%-3d reachable=%-3d NOT=%-3d %s' % (fn, len(eps), len(reach), len(un), un if un and len(un)<=10 else (str(len(un))+' more' if un else '')))
print('TOTAL eps', grand_total_eps, 'unreachable', grand_un)
