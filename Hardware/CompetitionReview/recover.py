"""Recover *embedded design snapshots*, never substitute unverified vendor models.
Only missing local library namespaces are reconstructed. Original board/sheets untouched.
Run on review copy; licences and provenance remain outstanding.
"""
from pathlib import Path
import sys,re,json,collections,hashlib
import pcbnew as p
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def children(s,start):
 depth=0;quote=False;esc=False;begin=None
 for i in range(start,len(s)):
  c=s[i]
  if quote:
   if esc:esc=False
   elif c=='\\':esc=True
   elif c=='"':quote=False
   continue
  if c=='"':quote=True;continue
  if c=='(':
   depth+=1
   if depth==2:begin=i
  elif c==')':
   if depth==2 and begin is not None:yield s[begin:i+1];begin=None
   depth-=1
   if depth==0:return
def named(s,tag):
 m=re.match(r'\('+tag+r'\s+"((?:\\.|[^"\\])*)"',s)
 return m[1] if m else None
def aliases(table):
 s=table.read_text()
 return {m[0]:m[1] for m in re.findall(r'\(lib\s+\(name "([^"]+)"\)\s+\(type "[^"]+"\)\s+\(uri "([^"]+)"\)',s)}
def write_table(path,entries,kind):
 tag='fp_lib_table' if kind=='fp' else 'sym_lib_table'
 path.write_text('('+tag+'\n (version 7)\n'+''.join(f' (lib (name "{a}") (type "KiCad") (uri "{u}") (options "") (descr "Embedded snapshot; not vendor-qualified"))\n' for a,u in sorted(entries.items()))+')\n')
var='$'+'{KIPRJMOD}'
symtab=root/'sym-lib-table';fptab=root/'fp-lib-table'
sa=aliases(symtab);fa=aliases(fptab)
missing_s={a for a,u in sa.items() if not Path(u.replace(var,str(root))).exists()}
missing_f={a for a,u in fa.items() if not Path(u.replace(var,str(root))).exists()}
# Correct imported microphone connector signal pin types (J16, DFSDM_CLK/DOUT).
# The connector is passive; its original power_in metadata is inappropriate.
changed=[]
for path in sorted(root.glob('*.kicad_sch')):
 t=path.read_text()
 for node in children(t,t.index('(')):
  if not node.startswith('(lib_symbols'):continue
  for sym in children(node,0):
   if named(sym,'symbol')!='JST-SH-04:SM04B-SRSS-TB':continue
   new=sym.replace('(pin power_in line','(pin passive line')
   if sym!=new:
    t=t.replace(sym,new,1);changed.append([path.name,sym.count('(pin power_in line')])
 path.write_text(t)
print('Connector pin-type corrections',changed)
assert any(x[0]=='Audio.kicad_sch' and x[1]==2 for x in changed)
symbols=collections.defaultdict(dict);conflicts=[]
for path in sorted(root.glob('*.kicad_sch')):
 s=path.read_text()
 for node in children(s,s.index('(')):
  if not node.startswith('(lib_symbols'):continue
  for sym in children(node,0):
   name=named(sym,'symbol')
   if not name or ':' not in name:continue
   a,n=name.split(':',1)
   if a not in missing_s:continue
   content=sym.replace('(symbol "'+name+'"','(symbol "'+n+'"',1)
   old=symbols[a].get(n)
   if old and old!=content:conflicts.append((a,n,path.name))
   else:symbols[a][n]=content
# Do not silently choose between conflicting snapshots.
if conflicts:print('Conflicting embedded symbols',conflicts)
lib=root/'RecoveredEmbedded';lib.mkdir(exist_ok=True)
for a,ss in symbols.items():
 f=lib/(a+'.kicad_sym')
 f.write_text('(kicad_symbol_lib (version '+re.search(r'\(version (\d+)\)',Path('/usr/share/kicad/symbols/Device.kicad_sym').read_text())[1]+') (generator "eeschema")\n'+'\n'.join(ss.values())+'\n)\n')
 sa[a]=var+'/RecoveredEmbedded/'+f.name
b=p.LoadBoard(str(next(root.glob('*.kicad_pcb'))))
fpcounts=collections.Counter();fpseen=set()
# Native board writer is reliable even when the Python footprint-library plugin is unavailable.
# Normalize on an in-memory scratch copy, then extract the actual native footprint blocks.
selected={}
for fp in b.GetFootprints():
 id=fp.GetFPID();a=str(id.GetLibNickname());n=str(id.GetLibItemName())
 if a not in missing_f or not n or (a,n) in fpseen:continue
 fpseen.add((a,n));selected[fp.GetReference()]=(a,n)
 if fp.IsFlipped():fp.Flip(fp.GetPosition(),False)
 fp.SetOrientationDegrees(0);fp.SetPosition(p.VECTOR2I(0,0))
 for pad in fp.Pads():pad.SetNetCode(0)
scratch=out/'scratch_library_board.kicad_pcb'
p.SaveBoard(str(scratch),b)
src=scratch.read_text();version=re.search(r'\(version (\d+)\)',src)[1]
keep={'layer','descr','tags','property','attr','fp_text','fp_text_box','fp_line','fp_rect','fp_circle','fp_arc','fp_poly','fp_curve','pad','model','zone','group','embedded_fonts','embedded_files','solder_mask_margin','solder_paste_margin','solder_paste_ratio','clearance','zone_connect','thermal_width','thermal_gap','net_tie_pad_groups','duplicate_pad_numbers_are_jumpers','private_layers','component_classes'}
for node in children(src,src.index('(')):
 if not node.startswith('(footprint '):continue
 fields=list(children(node,0));ref=None
 for ch in fields:
  m=re.match(r'\(property "Reference" "([^"]+)"',ch)
  if m:ref=m[1];break
  m=re.match(r'\(fp_text reference "([^"]+)"',ch)
  if m:ref=m[1];break
 if ref not in selected:continue
 a,n=selected.pop(ref);d=lib/(a+'.pretty');d.mkdir(exist_ok=True)
 fs=[]
 for ch in fields:
  tag=re.match(r'\((\S+?)(?:\s|\))',ch)[1]
  if tag not in keep:continue
  if tag=='property':
   ch=re.sub(r'^\(property "Reference" "[^"]+"','(property "Reference" "REF**"',ch)
  if tag=='fp_text':ch=re.sub(r'^\(fp_text reference "[^"]+"','(fp_text reference "REF**"',ch)
  if tag=='pad':ch=re.sub(r'\(net (?:\d+\s+)?"[^"]*"\)|\(net 0\)','',ch)
  fs.append(ch)
 (d/(n+'.kicad_mod')).write_text('(footprint '+json.dumps(n)+' (version '+version+') (generator "pcbnew")\n'+'\n'.join(fs)+'\n)\n')
 fa[a]=var+'/RecoveredEmbedded/'+d.name;fpcounts[a]+=1
assert not selected,selected
scratch.unlink()
# Resolve the standard KiCad libraries from the pinned toolchain, not by copying
# board instances over the vendor libraries. Local aliases retain precedence.
sysroot=Path('/usr/share/kicad')
stock_s=sorted((sysroot/'symbols').glob('*.kicad_sym'))
stock_f=sorted((sysroot/'footprints').glob('*.pretty'))
for f in stock_s:
 if f.stem not in sa:sa[f.stem]='
for f in stock_f:
 if f.stem not in fa:fa[f.stem]='
print('Stock KiCad libraries available',len(stock_s),len(stock_f))
# Drop only stale, UNUSED table aliases. Missing aliases actually referenced
# by the project stay visible in native reports.
used_s=set()
used_f=set()
for path in root.glob('*.kicad_sch'):
 t=path.read_text()
 used_s.update(x.split(':',1)[0] for x in re.findall(r'\(lib_id "([^"]+)"\)',t) if ':' in x)
 used_f.update(x.split(':',1)[0] for x in re.findall(r'\(property "Footprint" "([^"]+)"',t) if ':' in x)
for fp in b.GetFootprints():
 used_f.add(str(fp.GetFPID().GetLibNickname()))
sa={a:u for a,u in sa.items() if a in used_s}
fa={a:u for a,u in fa.items() if a in used_f}
write_table(symtab,sa,'sym');write_table(fptab,fa,'fp')
# Exact U11 geometry audit, no pad changes or footprint-filter override.
u=next(fp for fp in b.GetFootprints() if fp.GetReference()=='U11')
# b is scratch normalized copy; position relative to footprint origin.
u11=[{'pad':pad.GetNumber(),'size_mm':[round(pad.GetSize().x/1e6,4),round(pad.GetSize().y/1e6,4)],'center_mm':[round((pad.GetPosition().x-u.GetPosition().x)/1e6,4),round((pad.GetPosition().y-u.GetPosition().y)/1e6,4)]} for pad in u.Pads()]
(out/'u11_geometry.json').write_text(json.dumps(u11,indent=2));print('U11 land geometry',json.dumps(u11))


data={'stock_symbol_libraries_available':len(stock_s),'stock_footprint_libraries_available':len(stock_f),'connector_pin_type_corrections':changed,'missing_symbol_aliases':sorted(missing_s),'missing_footprint_aliases':sorted(missing_f),'recovered_symbol_count':sum(map(len,symbols.values())),'recovered_footprint_count':sum(fpcounts.values()),'symbol_conflicts':conflicts,'unresolved_symbol_aliases':sorted(missing_s-symbols.keys()),'unresolved_footprint_aliases':sorted(missing_f-fpcounts.keys()),'qualification':'Embedded snapshots only; original vendor provenance and rights not established.'}
(out/'library_recovery.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
+'{KICAD10_SYMBOL_DIR}/'+f.name
for f in stock_f:
 if f.stem not in fa:fa[f.stem]=str(f)
print('Stock KiCad libraries available',len(stock_s),len(stock_f))
# Drop only stale, UNUSED table aliases. Missing aliases actually referenced
# by the project stay visible in native reports.
used_s=set()
used_f=set()
for path in root.glob('*.kicad_sch'):
 t=path.read_text()
 used_s.update(x.split(':',1)[0] for x in re.findall(r'\(lib_id "([^"]+)"\)',t) if ':' in x)
 used_f.update(x.split(':',1)[0] for x in re.findall(r'\(property "Footprint" "([^"]+)"',t) if ':' in x)
for fp in b.GetFootprints():
 used_f.add(str(fp.GetFPID().GetLibNickname()))
sa={a:u for a,u in sa.items() if a in used_s}
fa={a:u for a,u in fa.items() if a in used_f}
write_table(symtab,sa,'sym');write_table(fptab,fa,'fp')

data={'stock_symbol_libraries_available':len(stock_s),'stock_footprint_libraries_available':len(stock_f),'connector_pin_type_corrections':changed,'missing_symbol_aliases':sorted(missing_s),'missing_footprint_aliases':sorted(missing_f),'recovered_symbol_count':sum(map(len,symbols.values())),'recovered_footprint_count':sum(fpcounts.values()),'symbol_conflicts':conflicts,'unresolved_symbol_aliases':sorted(missing_s-symbols.keys()),'unresolved_footprint_aliases':sorted(missing_f-fpcounts.keys()),'qualification':'Embedded snapshots only; original vendor provenance and rights not established.'}
(out/'library_recovery.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
+'{KICAD10_FOOTPRINT_DIR}/'+f.name
print('Stock KiCad libraries available',len(stock_s),len(stock_f))
# Drop only stale, UNUSED table aliases. Missing aliases actually referenced
# by the project stay visible in native reports.
used_s=set()
used_f=set()
for path in root.glob('*.kicad_sch'):
 t=path.read_text()
 used_s.update(x.split(':',1)[0] for x in re.findall(r'\(lib_id "([^"]+)"\)',t) if ':' in x)
 used_f.update(x.split(':',1)[0] for x in re.findall(r'\(property "Footprint" "([^"]+)"',t) if ':' in x)
for fp in b.GetFootprints():
 used_f.add(str(fp.GetFPID().GetLibNickname()))
sa={a:u for a,u in sa.items() if a in used_s}
fa={a:u for a,u in fa.items() if a in used_f}
write_table(symtab,sa,'sym');write_table(fptab,fa,'fp')

data={'stock_symbol_libraries_available':len(stock_s),'stock_footprint_libraries_available':len(stock_f),'connector_pin_type_corrections':changed,'missing_symbol_aliases':sorted(missing_s),'missing_footprint_aliases':sorted(missing_f),'recovered_symbol_count':sum(map(len,symbols.values())),'recovered_footprint_count':sum(fpcounts.values()),'symbol_conflicts':conflicts,'unresolved_symbol_aliases':sorted(missing_s-symbols.keys()),'unresolved_footprint_aliases':sorted(missing_f-fpcounts.keys()),'qualification':'Embedded snapshots only; original vendor provenance and rights not established.'}
(out/'library_recovery.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
+'{KICAD10_SYMBOL_DIR}/'+f.name
for f in stock_f:
 if f.stem not in fa:fa[f.stem]=str(f)
print('Stock KiCad libraries available',len(stock_s),len(stock_f))
# Drop only stale, UNUSED table aliases. Missing aliases actually referenced
# by the project stay visible in native reports.
used_s=set()
used_f=set()
for path in root.glob('*.kicad_sch'):
 t=path.read_text()
 used_s.update(x.split(':',1)[0] for x in re.findall(r'\(lib_id "([^"]+)"\)',t) if ':' in x)
 used_f.update(x.split(':',1)[0] for x in re.findall(r'\(property "Footprint" "([^"]+)"',t) if ':' in x)
for fp in b.GetFootprints():
 used_f.add(str(fp.GetFPID().GetLibNickname()))
sa={a:u for a,u in sa.items() if a in used_s}
fa={a:u for a,u in fa.items() if a in used_f}
write_table(symtab,sa,'sym');write_table(fptab,fa,'fp')

data={'stock_symbol_libraries_available':len(stock_s),'stock_footprint_libraries_available':len(stock_f),'connector_pin_type_corrections':changed,'missing_symbol_aliases':sorted(missing_s),'missing_footprint_aliases':sorted(missing_f),'recovered_symbol_count':sum(map(len,symbols.values())),'recovered_footprint_count':sum(fpcounts.values()),'symbol_conflicts':conflicts,'unresolved_symbol_aliases':sorted(missing_s-symbols.keys()),'unresolved_footprint_aliases':sorted(missing_f-fpcounts.keys()),'qualification':'Embedded snapshots only; original vendor provenance and rights not established.'}
(out/'library_recovery.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
