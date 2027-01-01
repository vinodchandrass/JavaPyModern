import sys,json,importlib.util
from state_adapter import Description,Result

def desc(x):return Description(x['label'],[desc(y) for y in x.get('children',[])])
def invoke(fn,x):
 inp=x['input'];num=int(x['candidate'][4:6])
 if num<=3:return fn(inp['value'])
 if num<=6:return fn(inp['a'],inp['b'])
 if num<=10:return fn(desc(inp))
 return fn(Result(inp['run_count'],[object() for _ in range(inp['failure_count'])]))
def normalize(v):
 if type(v) is bool:return 'true' if v else 'false'
 if type(v) is int:return str(v)
 if type(v) is str:return v
 raise TypeError('unsupported output type '+type(v).__name__)
def main():
 path=sys.argv[1];spec=importlib.util.spec_from_file_location('e4q_candidate',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 cases=json.load(sys.stdin);rows=[]
 for x in cases:
  try:rows.append({'case_id':x['case_id'],'status':'OK','actual':normalize(invoke(m.translate,x))})
  except Exception as e:rows.append({'case_id':x['case_id'],'status':'EXCEPTION','actual':type(e).__name__+':'+str(e)})
 print(json.dumps(rows,ensure_ascii=False))
if __name__=='__main__':main()
