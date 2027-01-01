import ast, hashlib, json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    receipt=json.loads(z.read('maintenance.json'))[0]
    for stage,name in [('before','ports/LC03.py'),('after','LC03_maintained.py')]:
        raw=z.read(name)
        assert hashlib.sha256(raw).hexdigest()==receipt[stage+'_sha256']
        tree=ast.parse(raw)
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='count')
        nodes=list(ast.walk(method))
        print(json.dumps(dict(stage=stage,component_loc=len(raw.splitlines()),component_ast=len(list(ast.walk(tree))),method_loc=method.end_lineno-method.lineno+1,method_ast=len(nodes),cyclomatic=1+sum(isinstance(n,(ast.If,ast.IfExp,ast.For,ast.While,ast.comprehension)) for n in nodes),recursive_sites=sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='count' for n in nodes),archived_agreement=receipt[stage+'_matches'])))
