import argparse,csv,hashlib,json,pathlib,sys
p=argparse.ArgumentParser(); p.add_argument('--dataset',type=pathlib.Path,required=True); p.add_argument('--repo',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parent.parent); a=p.parse_args()
rows=list(csv.DictReader((a.repo/'r14_reproduction/classifier/release_summary.csv').open(newline='',encoding='utf-8-sig'))); errors=[]
for r in rows:
 f=a.dataset/'labeled-data'/r['project']/(r['release']+'.csv'); d=a.dataset/'source-code'/r['project']/r['release']
 if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=r['label_sha']: errors.append(str(f))
 if not d.is_dir() or len(list(d.rglob('*.java')))!=int(r['source_files']): errors.append(str(d))
print('Checked',len(rows),'release label hashes and source file counts; source bytes not authenticated by this check')
if errors: print('FAIL',*errors,sep='\n'); sys.exit(1)
print('PASS_INPUT_PREFLIGHT')
