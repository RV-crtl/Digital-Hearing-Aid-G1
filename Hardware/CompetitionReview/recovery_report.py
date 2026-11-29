import sys,json,collections
from pathlib import Path
p=Path(sys.argv[1]);out={}
for k in ('drc','erc'):
 r=json.loads((p/f'recovered_{k}.json').read_text());c=collections.Counter()
 def walk(x):
  if isinstance(x,dict):
   if 'severity' in x and 'type' in x:c[str(x['severity'])+':'+str(x['type'])]+=1
   for y in x.values():walk(y)
  elif isinstance(x,list):
   for y in x:walk(y)
 walk(r);out[k]=dict(c)
print(json.dumps(out,indent=2));(p/'recovery_comparison.json').write_text(json.dumps(out,indent=2))
