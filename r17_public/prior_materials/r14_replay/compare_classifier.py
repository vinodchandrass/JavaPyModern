import csv, pathlib, argparse, sys
p=argparse.ArgumentParser(); p.add_argument('output',type=pathlib.Path); a=p.parse_args(); root=pathlib.Path(__file__).resolve().parent.parent
fields=('tn','fp','fn','tp'); key=lambda r:(r['config'],r['model'],r['project']); read=lambda p:{key(r):tuple(int(r[f]) for f in fields) for r in csv.DictReader(p.open(newline='',encoding='utf-8-sig'))}
x=read(root/'r14_reproduction/evidence/classifier_confusions.csv'); y=read(a.output/'project_metrics.csv'); assert len(x)==144 and x==y, 'Confusion matrices differ'; print('PASS_CLASSIFIER_CONFUSION_REPLAY',len(x))
