from pathlib import Path
import csv, collections, hashlib, statistics
p=Path(__file__).resolve().parent
for line in (p/'MANIFEST.sha256').read_text().splitlines():
 h,n=line.split('  ',1); assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h,n
r=list(csv.DictReader((p/'evidence/classifier_confusions.csv').open()))
assert len(r)==144
assert sum(sum(int(x[k]) for k in ('tn','fp','fn','tp')) for x in r)==166296
s=[x for x in r if x['config']=='combined' and x['model']=='rf']; t=[sum(int(x[k]) for x in s) for k in ('tn','fp','fn','tp')]; assert t==[7539,1972,2572,1775]
ba=statistics.mean((int(x['tn'])/(int(x['tn'])+int(x['fp']))+int(x['tp'])/(int(x['tp'])+int(x['fn'])))/2 for x in s)
assert round(ba,4)==.6194
print('Classifier: 166296 predictions; combined RF confusion',t,'macro BA',ba)
b=list(csv.DictReader((p/'evidence/behaviour_flags.csv').open()));assert len(b)==1240 and len({x['case_id'] for x in b})==1240
for split,expected in [('development',(168,24,48)),('evaluation',(659,141,200))]:
 c=collections.Counter(x['agreement'] for x in b if x['split']==split); assert tuple(c[k] for k in ('true','false','unavailable'))==expected; print(split,dict(c))
print('PASS_ARCHIVED_RESULT_VERIFICATION (not experimental replay)')
