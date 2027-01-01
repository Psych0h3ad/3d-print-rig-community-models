import sys,os,json,gc
from pathlib import Path
cache = Path('patch-work')
from rank import *
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve,BRepAdaptor_Curve2d
from OCP.TopAbs import TopAbs_WIRE,TopAbs_EDGE,TopAbs_VERTEX
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.BRep import BRep_Tool
from OCP.gp import gp_Pnt,gp_Vec
def items(s,t,cast):
 it=TopExp_Explorer(s,t)
 while it.More():yield cast(it.Current());it.Next()
def j(p):return json.loads(p.read_bytes())
s=sys.argv[1];d=Path('parts')/s;rd=Path('refined/parts')/s
targets={int(v['body']):v['missing']for v in j(rd/'packed.json')['findings']if v['missing']}
records=[json.loads(l)for l in (d/'feature.jsonl').read_text().splitlines()]
log=cache/(s+'-wires.jsonl')
need(not log.exists(),'output exists')
def dump(x):
 with log.open('a')as f:f.write(json.dumps(x,allow_nan=False)+'\n')
def inspect(num):
 reader,job,data,ranks=load(s,num)
 for row in records:
  k=row['key']
  if row['batch']!=num or k not in targets:continue
  need(job['sha']==row['sha']and row['rank']==ranks[k],k)
  shape=transfer(reader,ranks[k],k)
  allfaces=list(items(shape,TopAbs_FACE,TopoDS.Face))
  for fi in targets[k]:
   note('new boundary',s,k,fi);face=allfaces[fi];ad=BRepAdaptor_Surface(face)
   meta=next(v for v in row['rows']if v['index']==fi)
   a=dict(source=job['sha'],k=k,fi=fi,reverse=face.Orientation()==TopAbs_REVERSED,meta=meta,wires=[])
   for w in items(face,TopAbs_WIRE,TopoDS.Wire):
    wire=[];a['wires'].append(wire)
    ee=BRepTools_WireExplorer(w,face)
    while ee.More():
     e=ee.Current();note('curve',len(wire))
     mates=[i for i,o in enumerate(allfaces)if i!=fi and any(e.IsSame(p)for p in items(o,TopAbs_EDGE,TopoDS.Edge))]
     z=dict(rev=e.Orientation()==TopAbs_REVERSED,mates=mates,tol=BRep_Tool.Tolerance_s(e),degen=BRep_Tool.Degenerated_s(e),start=BRep_Tool.Pnt_s(ee.CurrentVertex()).Coord())
     wire.append(z)
     pc=BRepAdaptor_Curve2d(e,face);lo=pc.FirstParameter();hi=pc.LastParameter()
     z.update(t=[lo,hi],pc=str(pc.GetType()).split('_')[-1])
     if not z['degen']:
      curve=BRepAdaptor_Curve(e);z['type']=str(curve.GetType()).split('_')[-1]
      z['edgeRange']=[curve.FirstParameter(),curve.LastParameter()]
     points=[];z['points']=points
     for step in range(33):
      t=lo if step==0 else hi if step==32 else lo+(hi-lo)*(step/32)
      u,v=pc.Value(t).Coord();p=gp_Pnt();du=gp_Vec();dv=gp_Vec();ad.D1(u,v,p,du,dv)
      xyz=curve.Value(t).Coord() if not z['degen'] and z['edgeRange'][0]<=t<=z['edgeRange'][1]else None
      points.append([t,u,v,p.Coord(),xyz,du.Crossed(dv).Coord()])
     ee.Next()
    a.setdefault('expected',[]).append(sum(1 for e in items(w,TopAbs_EDGE,TopoDS.Edge)))
   dump(a);need(len(allfaces)==row['n'],k)
for num in sorted({r['batch']for r in records if r['key']in targets}):inspect(num);gc.collect()
