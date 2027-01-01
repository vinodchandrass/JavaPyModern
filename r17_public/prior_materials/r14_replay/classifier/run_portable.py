import argparse, hashlib, json, re, subprocess, sys, time
from pathlib import Path
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import confusion_matrix, f1_score, matthews_corrcoef, roc_auc_score, average_precision_score
import sklearn
CATS=['bestpractices','codestyle','design','documentation','errorprone','multithreading','performance','security']
MET='wmc dit noc cbo rfc lcom ca ce npm lcom3 loc dam moa mfa cam ic cbm amc max_cc avg_cc'.split()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tag(e): return e.tag.split('}')[-1]
def package(p):
    s=p.read_bytes().decode('latin1'); s=re.sub(r'/\*.*?\*/|//[^\n]*',' ',s,flags=re.S)
    m=re.search(r'\bpackage\s+([\w.]+)\s*;',s)
    return (m.group(1)+'.' if m else '')+p.stem

def metrics(y,p,s):
    tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel(); both=bool(tn+fp and tp+fn)
    return dict(tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),ba=float((tn/(tn+fp)+tp/(tp+fn))/2) if both else np.nan,macro_f1=f1_score(y,p,average='macro',labels=[0,1],zero_division=0),mcc=matthews_corrcoef(y,p),precision=tp/max(1,tp+fp),recall=tp/(tp+fn) if tp+fn else np.nan,roc_auc=roc_auc_score(y,s) if both else np.nan,pr_auc=average_precision_score(y,s) if both else np.nan)
def main():
    a=argparse.ArgumentParser(); a.add_argument('--root',type=Path,required=True); a.add_argument('--out',type=Path,required=True); a.add_argument('--dataset',type=Path,required=True); a.add_argument('--pmd',type=Path,required=True); args=a.parse_args(); root=args.root.resolve(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    base=args.dataset.resolve(); pmd=args.pmd.resolve(); assert pmd.is_file()
    mapping=json.loads((root/'JSS_FE03_Source_Mapping.json').read_text(encoding='utf-8-sig')); rows=[]; audit=[]; provenance=[]
    ruleset = out / 'fe03_ruleset.xml'
    refs = []
    for c in CATS:
        ref = 'category/java/' + c + '.xml'
        if c == 'design':
            refs.append('<rule ref="' + ref + '"><exclude name="LoosePackageCoupling"/></rule>')
        else:
            refs.append('<rule ref="' + ref + '"/>')
    ruleset.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<ruleset name="JSS FE03" xmlns="http://pmd.sourceforge.net/ruleset/2.0.0">'
        '<description>Fixed cross-project Java ruleset</description>'
        + ''.join(refs) + '</ruleset>',
        encoding='utf-8'
    )
    rules = str(ruleset)
    for project,v in mapping['projects'].items():
      for entry in v['label_entries']:
        label=base/'labeled-data'/project/entry['file']; release=label.stem; src=base/'source-code'/project/release; assert src.is_dir(),src
        dest=out/'reports'/project/release; dest.mkdir(parents=True,exist_ok=True); report=dest/'pmd.xml'; log=dest/'pmd.log'; receipt=dest/'receipt.json'
        files=sorted(src.rglob('*.java')); index=defaultdict(list); hashes={}
        for f in files:
            index[package(f)].append(f); hashes[str(f.resolve())]=sha(f)
        fingerprint=hashlib.sha256(json.dumps([sha(label),hashes,rules,sha(pmd)],sort_keys=True).encode()).hexdigest()
        cached=receipt.exists() and report.exists() and json.loads(receipt.read_text()).get('fingerprint')==fingerprint and json.loads(receipt.read_text()).get('report_sha')==sha(report)
        if not cached:
            report.unlink(missing_ok=True); receipt.unlink(missing_ok=True)
            cmd=[str(pmd),'check','-d',str(src),'-R',rules,'-f','xml','-r',str(report),'--no-cache','--threads','2','--no-fail-on-violation']
            with log.open('w',encoding='utf-8') as l: result=subprocess.run(cmd,stdout=l,stderr=subprocess.STDOUT)
            if result.returncode not in (0,5) or not report.exists(): raise RuntimeError(f'PMD failed {release}: {result.returncode}; see {log}')
            tree=ET.parse(report); assert not any(tag(e)=='configerror' for e in tree.iter()); receipt.write_text(json.dumps(dict(fingerprint=fingerprint,report_sha=sha(report),returncode=result.returncode,command=cmd),indent=2))
        tree=ET.parse(report); counts=defaultdict(Counter); errors=set()
        def norm(s): return str(Path(s).resolve()).casefold()
        for e in tree.iter():
            if tag(e)=='error': errors.add(norm(e.attrib['filename']))
            if tag(e)=='file':
                key=norm(e.attrib['name'])
                for w in e:
                    if tag(w)=='violation': counts[key]['total']+=1; counts[key]['rule_'+w.attrib['rule']]+=1; counts[key]['priority_'+w.attrib.get('priority','unknown')]+=1
        df=pd.read_csv(label); assert set(MET+['name1','bug'])<=set(df.columns); duplicates=set(df.loc[df.name1.duplicated(False),'name1']); n=0
        for _,r in df.iterrows():
            name=str(r.name1); candidates=index.get(name,[]); status='eligible'; f=None
            if name in duplicates: status='duplicate_label'
            elif len(candidates)!=1: status='missing_source' if not candidates else 'ambiguous_source'
            else:
                f=candidates[0]
                if norm(str(f)) in errors: status='analysis_error'
                elif not re.search(r'\b(?:class|interface|enum|record)\s+'+re.escape(f.stem)+r'\b',f.read_bytes().decode('latin1')): status='declaration_unconfirmed'
            audit.append(dict(project=project,release=release,name=name,bug=r.bug,status=status,source=str(f.relative_to(base)) if f else ''))
            if status!='eligible': continue
            c=counts[norm(str(f))]; rows.append(dict(project=project,release=release,name=name,y=int(r.bug>0),source_sha=hashes[str(f.resolve())],**{k:r[k] for k in MET},**{'pmd_'+k:v for k,v in c.items()})); n+=1
        provenance.append(dict(project=project,release=release,source_files=len(files),labels=len(df),eligible=n,errors=len(errors),label_sha=sha(label),fingerprint=fingerprint))
        print('PMD',project,release,n,'/',len(df),flush=True)
    pd.DataFrame(audit).to_csv(out/'matching.csv',index=False); pd.DataFrame(provenance).to_csv(out/'release_summary.csv',index=False)
    d=pd.DataFrame(rows); assert d.project.nunique()>=2; pm=[c for c in d if c.startswith('pmd_')]; d[pm]=d[pm].fillna(0); d.to_csv(out/'features.csv',index=False)
    preds=[]; scores=[]
    for config,cols in [('pmd',pm),('metrics',MET),('combined',MET+pm)]:
      for project in sorted(d.project.unique()):
        test=d.project==project; train=~test; y=d.y[test].to_numpy(); yt=d.y[train]; assert yt.nunique()==2
        models={'dummy':DummyClassifier(strategy='prior'),'lr':make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),LogisticRegression(max_iter=2000,class_weight='balanced',random_state=42)),'rf':make_pipeline(SimpleImputer(strategy='median'),RandomForestClassifier(n_estimators=300,min_samples_leaf=5,class_weight='balanced_subsample',random_state=42,n_jobs=2)),'hgb':HistGradientBoostingClassifier(random_state=42)}
        for name,m in models.items():
            m.fit(d.loc[train,cols],yt); p=m.predict(d.loc[test,cols]); s=m.predict_proba(d.loc[test,cols])[:,1]; scores.append(dict(config=config,project=project,model=name,**metrics(y,p,s)))
            for i,pr,prob in zip(d.index[test],p,s): preds.append(dict(config=config,model=name,project=project,row=int(i),y=int(d.y[i]),prediction=int(pr),probability=float(prob)))
    pred=pd.DataFrame(preds); pred.to_csv(out/'predictions.csv',index=False); sc=pd.DataFrame(scores); sc.to_csv(out/'project_metrics.csv',index=False)
    pooled=[]
    for (c,m),g in pred.groupby(['config','model']): pooled.append(dict(config=c,model=m,**metrics(g.y,g.prediction,g.probability)))
    pd.DataFrame(pooled).to_csv(out/'pooled_metrics.csv',index=False)
    wide=sc.pivot(index='project',columns=['config','model'],values='ba').dropna(); rng=np.random.default_rng(42); idx=rng.integers(0,len(wide),(10000,len(wide))) if len(wide) else None; intervals=[]
    def interval(label,x):
        if idx is not None:
            b=x.to_numpy()[idx].mean(axis=1); intervals.append(dict(contrast=label,projects=len(x),mean=x.mean(),lo=np.quantile(b,.025),hi=np.quantile(b,.975)))
    for c,m in wide.columns: interval(c+'_'+m,wide[c,m])
    for c in ['pmd','metrics','combined']:
        for m in ['dummy','lr','hgb']: interval(c+'_rf_minus_'+m,wide[c,'rf']-wide[c,m])
    for m in ['dummy','lr','rf','hgb']: interval('combined_minus_metrics_'+m,wide['combined',m]-wide['metrics',m])
    pd.DataFrame(intervals).to_csv(out/'bootstrap.csv',index=False)
    (out/'run_meta.json').write_text(json.dumps(dict(rows=len(d),projects=int(d.project.nunique()),python=sys.version,sklearn=sklearn.__version__,pandas=pd.__version__,numpy=np.__version__,rules=rules,seed=42,scope='file-level PMD proxies matched to top-level named classes; upstream revision and label timing not authenticated'),indent=2))
    print('PASS_FE03_EXECUTION',len(d),d.project.nunique(),len(pred))
if __name__=='__main__': main()
