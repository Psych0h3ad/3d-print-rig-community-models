# SPDX-License-Identifier: GPL-2.0-only
from rank import *
import array,gc
import os
slug=sys.argv[1];folder=Path('parts')/slug;out=folder/'raw';out.mkdir(exist_ok=True)
def process(num):
 reader,job,data,ranks=load(slug,num)
 for key,rank in ranks.items():
  spec=data['members'][str(key)]
  path=out/f'{key}.json'
  if path.exists():
   need(json.loads(path.read_bytes())['source']==job['sha'],'prior output')
   continue
  shape=transfer(reader,rank,key)
  note('mesh',key)
  tess=BRepMesh_IncrementalMesh(shape,0.14,False,0.46,False)
  note('status',tess.IsDone(),tess.GetStatusFlags())
  vs=array.array('d');ids=array.array('I');spans=[];holes=[]
  ex=TopExp_Explorer(shape,TopAbs_FACE)
  while ex.More():
   face=TopoDS.Face(ex.Current());loc=TopLoc_Location()
   tri=BRep_Tool.Triangulation_s(face,loc)
   rev=face.Orientation()==TopAbs_REVERSED
   if tri is None:
    holes.append(len(spans));spans.append([0,0,rev])
   else:
    nv=tri.NbNodes();nt=tri.NbTriangles()
    offset=len(vs)//3-1;ident=loc.IsIdentity();tr=loc.Transformation()
    for j in range(1,nv+1):
     p=tri.Node(j)
     if not ident:p.Transform(tr)
     vs.extend(p.Coord())
    for j in range(1,nt+1):
     a,b,c=tri.Triangle(j).Get()
     if rev:b,c=c,b
     ids.extend((offset+a,offset+b,offset+c))
    spans.append([nv,nt,rev])
   ex.Next()
  note('write',key,len(spans),len(vs)//3,len(ids)//3)
  raw=path.with_suffix('.bin')
  with raw.open('xb')as f:vs.tofile(f);ids.tofile(f)
  rec=dict(source=job['sha'],body=key,rank=rank,shape=str(shape.ShapeType()),vertices=len(vs)//3,triangles=len(ids)//3,spans=spans,sourceFaceCount=len(spec['faces']),holes=holes,done=tess.IsDone(),flags=int(tess.GetStatusFlags()),sha=hashlib.sha256(raw.read_bytes()).hexdigest())
  with path.open('x')as f:json.dump(rec,f)
  if not len(vs) or not len(ids) or len(spans)!=len(spec['faces']) or holes or not rec['done']:note('REVIEW',key,rec['sourceFaceCount'],len(spans),holes[:5])
  del shape,ex,tess
 note('partition saved',num)
for num in map(int,sys.argv[2:]):
 process(num);gc.collect()
