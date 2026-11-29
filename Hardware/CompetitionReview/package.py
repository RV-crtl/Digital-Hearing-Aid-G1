from pathlib import Path
import json,collections
p=Path('review/evidence')
def issues(name):
 r=json.loads((p/name).read_text())
 c=collections.Counter()
 def walk(x):
  if isinstance(x,dict):
   if 'severity' in x and 'type' in x:c[(x['severity'],x['type'])]+=1
   for y in x.values():walk(y)
  elif isinstance(x,list):
   for y in x:walk(y)
 walk(r)
 return r,c
d,dc=issues('recovered_drc.json');e,ec=issues('recovered_erc.json')
assert not d['unconnected_items']
assert all(k[0]!='error' for k in list(dc)+list(ec))
assert json.loads((p/'netlist_check.json').read_text())['identical']
assert set(k[1] for k in dc)<= {'lib_footprint_issues','lib_footprint_mismatch','footprint_filters_mismatch'}
r={'erc':{':'.join(k):v for k,v in ec.items()},'drc':{':'.join(k):v for k,v in dc.items()},'unconnected':len(d['unconnected_items']),'schematic_parity':len(d['schematic_parity']),'permission':'User confirmed contributor publication permission 2026-11-29; no independent licence verification.','status':'Design-only review package; not manufacturing or acoustic safety approval.'}
print(json.dumps(r,indent=2));(p/'release_status.json').write_text(json.dumps(r,indent=2))
