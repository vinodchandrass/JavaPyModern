import ast, hashlib, json, pathlib, re, sys, time, urllib.request, zipfile
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def save(p,d):
 p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix('.tmp'); t.write_text(json.dumps(d,indent=2),encoding='utf8'); t.replace(p)
def api(ep,data=None,timeout=900):
 req=urllib.request.Request('http://127.0.0.1:11434/api/'+ep,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
# Mask comments and literals while preserving offsets for brace matching.
def excerpts(src,names):
 masked=re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',lambda m:re.sub(r'[^\n]',' ',m.group()),src)
 out=[]
 for name in names:
  pat=r'(?m)^\s*(?:public|private|protected)\s+static\s+[^;{}\n]+?\b'+re.escape(name)+r'\s*\([^;{}]*?\)\s*(?:throws\s+[^{}]+)?\{'
  for m in re.finditer(pat,masked):
   i=m.end(); depth=1
   while i<len(masked) and depth:
    depth+=(masked[i]=='{')-(masked[i]=='}'); i+=1
   if depth: raise ValueError(name)
   out.append(src[m.start():i].strip())
 return '\n\n'.join(dict.fromkeys(out))
def prepare(root):
 f=root/'frozen'; b=(f/'benchmark.json').read_bytes(); d=json.loads(b); assert sha(b)==(f/'benchmark.sha256').read_text().strip()
 rows=[]
 for op in d['operations']:
  p=f/op['source'].replace('\\','/'); raw=p.read_bytes(); assert sha(raw)==d['artifacts'][op['source']]['sha256']
  src=raw.decode('utf8'); name=op['operation']; names=[name]
  if name=='strip': names+=['stripStart','stripEnd']
  if name=='countMatches': names+=['isEmpty','indexOf']
  if name=='encodeHexString': names+=['encodeHex']
  if name.endswith('Hex') and name!='encodeHexString': names += [name[:-3],'get'+name[:-3].upper()+'Digest','getDigest','digest','getBytesUtf8']
  if name in ('gcd','lcm','addAndCheck','subAndCheck','mulAndCheck'): names+=['gcd','addAndCheck']
  ex=excerpts(src,names); assert ex and len(ex)<24000,(name,len(ex))
  args={'ints':'a, b (signed Java 32-bit integers)','text':'s (non-null string)','pair':'s, t (non-null strings)'}[op['family']]
  prompt=f'Translate this Java operation to Python 3.11. Implement solve({args}). Preserve Java return values and overflow behaviour; map Java arithmetic exceptions to ArithmeticError or a subclass. Standard library only. Return Python code only. Java expression: {op["expression"]}\nSelected Java source methods (some external helpers may be omitted):\n{ex}'
  rows.append({'id':op['id'],'source_sha256':sha(raw),'prompt':prompt,'prompt_sha256':sha(prompt.encode())})
 out=root/'R12_4_3B_Prompts.json'; save(out,{'benchmark_sha256':sha(b),'protocol':'compact_source_v2','operations':rows}); print('PASS_PROMPTS',len(rows),max(len(r['prompt']) for r in rows))
def run(bundle,out,model):
 d=json.loads(bundle.read_text()); tags=api('tags'); digest=next(x['digest'] for x in tags['models'] if x['name']==model); opts={'seed':12401,'temperature':0,'num_ctx':8192,'num_predict':2048}; meta={'bundle_sha256':sha(bundle.read_bytes()),'model':model,'digest':digest,'ollama':api('version'),'options':opts,'protocol':'compact_source_v2'}
 out.mkdir(parents=True,exist_ok=True); mp=out/'protocol.json'
 if mp.exists(): assert json.loads(mp.read_text())==meta
 else: save(mp,meta)
 for row in d['operations']:
  assert sha(row['prompt'].encode())==row['prompt_sha256']; cid=row['id']+'_'+model.replace(':','_'); folder=out/cid; folder.mkdir(exist_ok=True); receipt=folder/'receipt.json'
  if receipt.exists():continue
  if (folder/'started.json').exists():save(receipt,{'id':cid,'status':'interrupted_no_retry'});continue
  payload={'model':model,'prompt':row['prompt'],'stream':False,'options':opts}
  if model.startswith('qwen3:'):payload['think']=False
  save(folder/'request.json',payload);save(folder/'started.json',{'time':time.time()}); result={'id':cid,'operation':row['id'],'model':model,'status':'request_failed'}
  try:
   raw=api('generate',payload);save(folder/'response.json',raw);code=raw.get('response','').strip(); blocks=re.findall(r'```(?:python|py)?\s*\n(.*?)```',code,re.S|re.I);code=blocks[0] if len(blocks)==1 else code; (folder/'candidate.py').write_text(code,encoding='utf8');result.update(sha256=sha((folder/'candidate.py').read_bytes()),done_reason=raw.get('done_reason'),prompt_eval_count=raw.get('prompt_eval_count'),eval_count=raw.get('eval_count'));result['status']='empty' if not code.strip() else 'syntax_invalid'
   if code.strip():
    try: tree=ast.parse(code);result['status']='syntax_valid' if any(isinstance(n,ast.FunctionDef) and n.name=='solve' for n in tree.body) else 'missing_entrypoint'
    except SyntaxError:pass
  except Exception as e:result['error']=repr(e)
  save(receipt,result);print(cid,result['status'],flush=True)
  if result['status']=='request_failed': print('BLOCKED: inspect receipt before continuing');break
 print('Recorded receipts',len(list(out.glob('*/receipt.json'))))
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare(Path(sys.argv[2]))
 elif sys.argv[1]=='run':run(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
