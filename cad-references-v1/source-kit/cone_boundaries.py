from rank import *
from OCP.BRepAdaptor import BRepAdaptor_Curve,BRepAdaptor_Surface
from OCP.TopAbs import TopAbs_EDGE,TopAbs_WIRE,TopAbs_VERTEX
import gc
def items(s,kind,cast):
 it=TopExp_Explorer(s,kind)
 while it.More():
  yield cast(it.Current());it.Next()
def vertex(v):
 return [list(BRep_Tool.Pnt_s(v).Coord()),BRep_Tool.Tolerance_s(v)]
def edges(w):
 edges=[]
 for edge in items(w,TopAbs_EDGE,TopoDS.Edge):
  a=BRepAdaptor_Curve(edge)
  rec=dict(edgeType=str(a.GetType()).split('_')[-1],tol=BRep_Tool.Tolerance_s(edge),ends=[vertex(v)for v in items(edge,TopAbs_VERTEX,TopoDS.Vertex)],direction=str(edge.Orientation()).split('_')[-1],u=[a.FirstParameter(),a.LastParameter()])
  if rec['edgeType']=='Circle':
   c=a.Circle()
   rec.update(origin=c.Location().Coord(),axis=c.Axis().Direction().Coord(),radius=c.Radius(),x=c.XAxis().Direction().Coord())
  edges.append(rec)
 return edges
slug=sys.argv[1];base=Path('parts')/slug
rows=[]
for line in (base/'feature.jsonl').read_text().splitlines():
 z=json.loads(line);ix=[r['index'] for r in z['rows']if r['surface']=='Cone']
 if z['flags']!=4 or not ix:continue
 q=json.loads((base/'delabella'/f"{z['key']}.json").read_bytes())
 if q['flags']:rows.append((z,ix))
log=base/'cones.jsonl';log.touch(exist_ok=False)
def go(num):
 reader,job,asm,ranks=load(slug,num)
 for r,indices in rows:
  if r['batch']!=num:continue
  k=r['key']
  need(job['sha']==r['sha'] and r['rank']==ranks[k],k)
  s=transfer(reader,ranks[k],k)
  for i,face in enumerate(items(s,TopAbs_FACE,TopoDS.Face)):
   if i not in indices:continue
   note('edges',k,i)
   a=BRepAdaptor_Surface(face);c=a.Cone()
   rec=dict(key=k,index=i,reverse=face.Orientation()==TopAbs_REVERSED,origin=c.Location().Coord(),z=c.Axis().Direction().Coord(),x=c.XAxis().Direction().Coord(),y=c.YAxis().Direction().Coord(),radius=c.RefRadius(),angle=c.SemiAngle(),tol=BRep_Tool.Tolerance_s(face),wires=[edges(w) for w in items(face,TopAbs_WIRE,TopoDS.Wire)])
   with log.open('a')as f:f.write(json.dumps(rec,allow_nan=False)+'\n')
for num in sorted({r['batch'] for r,_ in rows}):go(num);gc.collect()
