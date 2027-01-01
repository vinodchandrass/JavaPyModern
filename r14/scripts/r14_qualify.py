import ast, collections, hashlib, json, os, pathlib, subprocess, sys, tempfile, zipfile

def sha(b): return hashlib.sha256(b).hexdigest()
WORKER = '''import json,sys,contextlib,io,resource,inspect
resource.setrlimit(resource.RLIMIT_CPU,(2,2))
resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
p=json.load(sys.stdin)
try:
 with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
  ns={'__name__':'candidate'}
  exec(compile(p['source'],'candidate.py','exec'),ns)
  f=ns['solve']; assert callable(f)
  inspect.signature(f).bind(*p['args'])
except BaseException as e:
 print(json.dumps({'status':'load_or_interface_failure','exception':type(e).__name__})); sys.exit(0)
try:
 with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
  result=f(*p['args'])
 print(json.dumps({'status':'returned','type':type(result).__name__}))
except BaseException as e:
 print(json.dumps({'status':'raised','exception':type(e).__name__}))
'''
def main():
 if sys.platform!='linux' or os.geteuid()!=0: raise SystemExit('Requires disposable Linux Colab runtime running as root')
 if pathlib.Path('/content/drive/MyDrive').exists(): raise SystemExit('Unmount Google Drive first')
 with zipfile.ZipFile(sys.argv[1]) as z:
  files={n.replace('\\','/'):z.read(n) for n in z.namelist() if not n.endswith(('/', '\\'))}
 raw=files['benchmark.json']; assert sha(raw)==files['benchmark.sha256'].decode().strip()
 b=json.loads(raw); m=json.loads(files['R14_E01_Adapted/adaptation_manifest.json']); ops={o['id']:o for o in b['operations']}; assert len(ops)==len(m['rows'])==20
 rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  os.chmod(tmp,0o755)
  for r in m['rows']:
   op=r['operation']; row={'operation':op,'original_status':r['original_status'],'cases':[]}; rows.append(row)
   if r['status']!='adapted_static_only': row['status']='not_adapted'; continue
   source=files[f'R14_E01_Adapted/{op}_llama3.2_3b/candidate.py']; assert sha(source)==r['adapted_sha256']; ast.parse(source)
   for i,c in enumerate(ops[op]['cases']):
    if c['split']!='development': continue
    try:
     p=subprocess.run([sys.executable,'-I','-B','-c',WORKER],input=json.dumps({'source':source.decode(),'args':c['args']}),text=True,capture_output=True,timeout=5,cwd=tmp,env={'PATH':'/usr/bin:/bin','HOME':tmp,'LANG':'C.UTF-8'},user=65534,group=65534,extra_groups=[])
     try: result=json.loads(p.stdout); assert result['status'] in ('returned','raised','load_or_interface_failure')
     except Exception: result={'status':'worker_failure','returncode':p.returncode}
    except subprocess.TimeoutExpired: result={'status':'timeout'}
    row['cases'].append({'index':i,**result})
   counts=collections.Counter(c['status'] for c in row['cases']); row['counts']=dict(counts)
   row['status']='runtime_callable' if counts['returned']+counts['raised']==len(row['cases']) else 'runtime_failure'
   print(op,row['status'],dict(counts),flush=True)
 out={'benchmark_sha256':sha(raw),'python':sys.version,'policy':'development only; runtime callable does not imply correctness; exceptions retained; per-case fresh process','rows':rows,'summary':dict(collections.Counter(r['status'] for r in rows))}
 pathlib.Path('R14_E01_Qualification.json').write_text(json.dumps(out,indent=2)); print('QUALIFICATION_COMPLETE',out['summary'])
if __name__=='__main__': main()
