import ast, collections, hashlib, json, os, pathlib, subprocess, sys, tempfile, zipfile
from r14_qualify import WORKER, sha
WORKER = WORKER.replace("'type':type(result).__name__", "'type':type(result).__name__,'value':result")
def loadzip(p):
 with zipfile.ZipFile(p) as z: return {n.replace('\\','/'):z.read(n) for n in z.namelist() if not n.endswith(('/', '\\'))}
def agreement(ref, result):
 if ref['status']=='EX': return result['status']=='raised' and result.get('exception') in {'ArithmeticError','OverflowError'}
 if result['status']!='returned': return False
 typ={'String':'str','Integer':'int','Boolean':'bool'}[ref['type']]
 expected={'String':lambda x:x,'Integer':int,'Boolean':lambda x:x=='true'}[ref['type']](ref['value'])
 return result.get('type')==typ and result.get('value')==expected

def main():
 if sys.platform!='linux' or os.geteuid()!=0 or pathlib.Path('/content/drive/MyDrive').exists(): raise SystemExit('Use disposable root Linux runtime without mounted Drive')
 a,o=map(loadzip,sys.argv[1:3]); q=json.loads(pathlib.Path(sys.argv[3]).read_text()); receipt=json.loads(o['oracle/receipt.json']); raw=a['benchmark.json']; h=sha(raw)
 assert h==sha(o['benchmark.json'])==receipt['benchmark_sha256']==q['benchmark_sha256']==a['benchmark.sha256'].decode().strip()
 assert sha(o['oracle/oracle.json'])==receipt['oracle_sha256']; assert o['oracle/run1.txt']==o['oracle/run2.txt']
 b=json.loads(raw); refs=json.loads(o['oracle/oracle.json']); m=json.loads(a['R14_E01_Adapted/adaptation_manifest.json']); qm={r['operation']:r for r in q['rows']}; mm={r['operation']:r for r in m['rows']}; assert len(qm)==len(mm)==len(b['operations'])==20
 refmap={(r['operation'],r['case_id']):r for r in refs}; assert len(refmap)==len(refs)==1240
 rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  os.chmod(tmp,0o755)
  for op in b['operations']:
   k=op['id']; eligible=qm[k]['status']=='runtime_callable'; source=None
   if eligible:
    source=a[f'R14_E01_Adapted/{k}_llama3.2_3b/candidate.py']; assert sha(source)==mm[k]['adapted_sha256']; ast.parse(source)
   for i,c in enumerate(op['cases']):
    ref=refmap[k,f'{k}-{i+1:02d}']; assert all(ref[x]==c[x] for x in ('args','split','boundary'))
    result={'status':'unavailable'}
    if eligible:
     try:
      p=subprocess.run([sys.executable,'-I','-B','-c',WORKER],input=json.dumps({'source':source.decode(),'args':c['args']}),text=True,capture_output=True,timeout=5,cwd=tmp,env={'PATH':'/usr/bin:/bin','HOME':tmp,'LANG':'C.UTF-8'},user=65534,group=65534,extra_groups=[])
      try: result=json.loads(p.stdout); assert result['status'] in ('returned','raised','load_or_interface_failure')
      except Exception: result={'status':'worker_failure','returncode':p.returncode}
     except subprocess.TimeoutExpired: result={'status':'timeout'}
    rows.append({'operation':k,'case_id':ref['case_id'],'split':c['split'],'boundary':c['boundary'],'reference':ref,'observed':result,'agreement':agreement(ref,result) if eligible else None})
   print(k,qm[k]['status'],collections.Counter(str(r['agreement']) for r in rows if r['operation']==k and r['split']=='evaluation'),flush=True)
 out={'benchmark_sha256':h,'oracle_sha256':receipt['oracle_sha256'],'qualification_sha256':sha(pathlib.Path(sys.argv[3]).read_bytes()),'python':sys.version,'exception_mapping':'Java MathArithmeticException to Python ArithmeticError or OverflowError; other exceptions mismatches','rows':rows}
 pathlib.Path('R14_E01_Behaviour.json').write_text(json.dumps(out,indent=2)); print('EVALUATION_COMPLETE',len(rows))
if __name__=='__main__': main()
