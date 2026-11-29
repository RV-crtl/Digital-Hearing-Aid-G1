#!/usr/bin/env python3
"""Generate a non-destructive G1 competition review candidate with KiCad pcbnew.
Run in a copy of the original KiCad directory. No circuit, pin, component or rule changes.
The project-wide publication gate remains in force. This is not a medical device release.
"""
from pathlib import Path
import sys,json,collections,math,uuid,re
import pcbnew as p
source=Path(sys.argv[1]);out=Path(sys.argv[2]);report=Path(sys.argv[3]);b=p.LoadBoard(str(source))
def pair(v):return (v.x,v.y)
def point(a):return p.VECTOR2I(*a)
def mm(v):return p.FromMM(v)
def length(a,c):return math.hypot(c[0]-a[0],c[1]-a[1])/1e6
def key(t):return (t.GetNetCode(),t.GetLayer())
def uuid_str(t):return t.m_Uuid.AsString()
tracks=[];protected=collections.defaultdict(set);alltracks=list(b.GetTracks())
for t in alltracks:
 if isinstance(t,p.PCB_VIA):
  a=pair(t.GetPosition())
  for l in b.GetEnabledLayers().Seq():
   if p.IsCopperLayer(l):protected[(t.GetNetCode(),l)].add(a)
 elif isinstance(t,p.PCB_ARC):
  protected[key(t)].update([pair(t.GetStart()),pair(t.GetEnd())])
 elif type(t)==p.PCB_TRACK:
  tracks.append(t)
for fp in b.GetFootprints():
 for pad in fp.Pads():
  for l in pad.GetLayerSet().Seq():
   if p.IsCopperLayer(l):protected[(pad.GetNetCode(),l)].add(pair(pad.GetPosition()))
groups=collections.defaultdict(dict)
for i,t in enumerate(tracks):
 a,c=pair(t.GetStart()),pair(t.GetEnd())
 if t.IsLocked():protected[key(t)].update([a,c]);continue
 groups[key(t)][i]=(a,c,t.GetWidth(),t)
before=sum(length(pair(t.GetStart()),pair(t.GetEnd())) for t in tracks)
removed=set();added=[];merges=0
for k,g in groups.items():
 adj=collections.defaultdict(set)
 for i,(a,c,w,t) in g.items():adj[a].add(i);adj[c].add(i)
 q=collections.deque(adj);idx=len(tracks)+1
 while q:
  a= q.popleft()
  if a in protected[k] or len(adj[a])!=2:continue
  i,j=sorted(adj[a]);x,y,w,t=g[i];u,v,w2,t2=g[j]
  if w!=w2:continue
  c=y if x==a else x;d=v if u==a else u
  z=(c[0]-a[0],c[1]-a[1]);h=(d[0]-a[0],d[1]-a[1])
  if c==d or z[0]*h[1]!=z[1]*h[0] or z[0]*h[0]+z[1]*h[1]>=0:continue
  for ix in (i,j):
   A,B,_,old=g.pop(ix);adj[A].discard(ix);adj[B].discard(ix)
   if old is not None:removed.add(ix)
  g[idx]=(c,d,w,None);adj[c].add(idx);adj[d].add(idx);idx+=1;merges+=1;q.extend([c,d])
 for a,c,w,t in g.values():
  if t is None:added.append((k,a,c,w))
for i in sorted(removed):b.Remove(tracks[i])
for (net,l),a,c,w in added:
 t=p.PCB_TRACK(b);t.SetStart(point(a));t.SetEnd(point(c));t.SetWidth(w);t.SetLayer(l);t.SetNetCode(net);b.Add(t)
# No outline cuts, pad movement, or analogue reroutes. Preserve physical prototype compatibility.
# Choose only clear unoccupied rear-silk space, using conservative pad/footprint and graphic bounds.
bb=b.GetBoardEdgesBoundingBox()
x0,y0=bb.GetX(),bb.GetY();x1,y1=x0+bb.GetWidth(),y0+bb.GetHeight()
outline=b.GetBoardPolygonOutlines if hasattr(b,'GetBoardPolygonOutlines') else None
obs=[]
def bounds(q):
 return (q.GetX(),q.GetY(),q.GetX()+q.GetWidth(),q.GetY()+q.GetHeight())
for fp in b.GetFootprints():
 if fp.GetLayer()==p.B_Cu:obs.append(bounds(fp.GetBoundingBox()))
 for pad in fp.Pads():
  if pad.GetLayerSet().Contains(p.B_Cu):obs.append(bounds(pad.GetBoundingBox()))
for g in b.GetDrawings():
 if g.GetLayer()==p.B_SilkS:obs.append(bounds(g.GetBoundingBox()))
def overlap(a,c):
 return a[0]<c[2]+mm(.5) and a[2]>c[0]-mm(.5) and a[1]<c[3]+mm(.5) and a[3]>c[1]-mm(.5)
def safe(a):
 # Central region only; no assumption about nonrectangular edge outside it.
 return a[0]>x0+mm(3) and a[2]<x1-mm(3) and a[1]>y0+mm(3) and a[3]<y1-mm(3) and not any(overlap(a,c) for c in obs)
labels=[]
def place(text,z,preferred):
 w=mm(len(text)*z*.85+1);h=mm(z*1.6+1)
 xs=range(x0+mm(4),x1-mm(4),mm(1));ys=range(y0+mm(4),y1-mm(4),mm(1))
 pts=sorted(((x,y) for x in xs for y in ys),key=lambda v:math.dist(v,preferred))
 for x,y in pts:
  a=(x-w//2,y-h//2,x+w//2,y+h//2)
  if not safe(a):continue
  t=p.PCB_TEXT(b);t.SetText(text);t.SetTextSize(point((mm(z),mm(z))));t.SetTextThickness(mm(.15));t.SetLayer(p.B_SilkS);t.SetMirrored(True);t.SetPosition(point((x,y)));b.Add(t);obs.append(a);labels.append(text);return
cx=(x0+x1)//2;cy=(y0+y1)//2
if 'no-art' not in sys.argv:
 place('QUIET RIOT',1.5,(cx,cy))
 place('G1 | AUDIO DSP',1.0,(cx,cy+mm(4)))
 place('ENGINEERING PROTOTYPE',.9,(cx,cy+mm(8)))
p.SaveBoard(str(out),b)
after=sum(length(pair(t.GetStart()),pair(t.GetEnd())) for t in b.GetTracks() if type(t)==p.PCB_TRACK)
data={'board_envelope_mm':[round(bb.GetWidth()/1e6,3),round(bb.GetHeight()/1e6,3)],'footprints':len(list(b.GetFootprints())),'tracks_before':len(tracks),'tracks_after':sum(type(t)==p.PCB_TRACK for t in b.GetTracks()),'vias':sum(isinstance(t,p.PCB_VIA) for t in alltracks),'merges':merges,'track_length_before_mm':round(before,6),'track_length_after_mm':round(after,6),'labels_added':labels,'component_positions_changed':0,'rule_changes':False,'publication_authorized':False}
assert abs(before-after)<.001,(before,after)
report.write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2))
