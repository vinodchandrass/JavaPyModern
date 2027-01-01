"""R14-E01.4B: source-only adaptation; never executes generated code."""
import ast, hashlib, json, re, pathlib, sys
ROOT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.')
SRC=ROOT/'R14_E01_Llama'; OUT=ROOT/'R14_E01_Adapted'
MAP=dict(zip([f'B{i:02}' for i in range(1,21)], ['reverse','is_blank','strip','capitalize','count_matches_sub','encode_hex','md5_hex','sha1_hex','sha256_hex','sha512_hex','gcd','lcm','add_and_check','sub_and_check','mul_and_check','compare',None,'max',None,None]))
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    bundle=(ROOT/'R12_4_3B_Prompts.json').read_bytes()
    protocol=json.loads((SRC/'protocol.json').read_text())
    assert sha(bundle)==protocol['bundle_sha256'], 'bundle hash mismatch'
    ops={o['id']:o for o in json.loads(bundle)['operations']}
    rows=[]; pending=[]
    for op,target in MAP.items():
        p=SRC/(op+'_llama3.2_3b'); raw=(p/'candidate.py').read_bytes(); receipt=json.loads((p/'receipt.json').read_text()); req=json.loads((p/'request.json').read_text()); response=json.loads((p/'response.json').read_text())
        assert sha(raw)==receipt['sha256'], op+' candidate hash mismatch'
        assert req['prompt']==ops[op]['prompt'] and sha(req['prompt'].encode())==ops[op]['prompt_sha256'], op+' prompt mismatch'
        assert receipt['operation']==op and receipt['model']==protocol['model'] and response.get('done') is True and receipt['done_reason']=='stop', op+' receipt mismatch'
        row={'operation':op,'original_status':receipt['status'],'original_sha256':sha(raw),'response_sha256':sha((p/'response.json').read_bytes()),'target':target,'status':'incompatible_signature' if target is None else 'pending'}
        if target:
            code=raw.decode('utf-8'); method='alias_only'
            if op in ('B05','B14'):
                blocks=re.findall(r'```python\s*\n(.*?)```',code,re.S)
                assert len(blocks)==2, op+' unexpected blocks'
                code=blocks[0]; method='first_implementation_block_then_alias'
            tree=ast.parse(code); funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==target]; assert len(funcs)==1, op+' ambiguous function'
            args=funcs[0].args; n=1 if op in ('B01','B02','B03','B04','B06','B07','B08','B09','B10') else 2
            total=len(args.posonlyargs)+len(args.args); assert total-len(args.defaults)<=n<=total and len(args.kwonlyargs)==len([x for x in args.kw_defaults if x is not None]), op+' incompatible signature'
            adapted=(code.rstrip('\r\n')+'\n\nsolve = '+target+'\n').encode(); ast.parse(adapted)
            row.update(status='adapted_static_only',method=method,adapted_sha256=sha(adapted)); pending.append((p.name,adapted))
        rows.append(row)
    OUT.mkdir(exist_ok=False)
    for name,data in pending:
        dest=OUT/name; dest.mkdir(); (dest/'candidate.py').write_bytes(data)
    (OUT/'adaptation_manifest.json').write_text(json.dumps({'protocol':protocol,'policy':'post-hoc source-only adaptation; no oracle access; no algorithm repair','rows':rows},indent=2))
    print('PASS_R14_E01_4B',len(rows),'originals;',len(pending),'adapted; static only')
if __name__=='__main__': main()
