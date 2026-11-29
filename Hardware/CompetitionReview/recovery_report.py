import sys,json,collections
from pathlib import Path
p=Path(sys.argv[1]);out={}
for k in ('drc','erc'):
 r=json.loads((p/f'recovered_{k}.json').read_text());c=collections.Counter();examples=collections.defaultdict(list)
 def walk(x):
  if isinstance(x,dict):
   if 'severity' in x and 'type' in x:
    t=str(x['severity'])+':'+str(x['type']);c[t]+=1
    if len(examples[t])<4:examples[t].append(x.get('description',''))

   for y in x.values():walk(y)
  elif isinstance(x,list):
   for y in x:walk(y)
 walk(r);out[k]=dict(c);print(k,'examples',json.dumps(examples,indent=2))
print(json.dumps(out,indent=2));(p/'recovery_comparison.json').write_text(json.dumps(out,indent=2))
