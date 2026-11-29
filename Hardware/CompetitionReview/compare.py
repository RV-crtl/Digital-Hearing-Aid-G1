import sys,json,collections
from pathlib import Path
p=Path(sys.argv[1])
def counts(f):
 r=json.loads(f.read_text());c=collections.Counter()
 def walk(x):
  if isinstance(x,dict):
   if 'severity' in x and 'type' in x:c[(str(x['severity']),str(x['type']))]+=1
   for y in x.values():walk(y)
  elif isinstance(x,list):
   for y in x:walk(y)
 walk(r)
 return c
out={}
for kind in ('drc','erc'):
 a=counts(p/f'base_{kind}.json');b=counts(p/f'candidate_{kind}.json')
 out[kind]={'before':{':'.join(k):v for k,v in sorted(a.items())},'after':{':'.join(k):v for k,v in sorted(b.items())},'increases':{':'.join(k):v for k,v in (b-a).items()},'before_total':sum(a.values()),'after_total':sum(b.values())}
out['no_category_increase']=not any(out[k]['increases'] for k in ('drc','erc'));out['publication_authorized']=False
(p/'comparison.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if not out['no_category_increase']:sys.exit('Candidate not accepted: native finding category increased')
