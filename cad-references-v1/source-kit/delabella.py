from rank import *
import array,gc
slug=sys.argv[1];folder=Path('parts')/slug;out=folder/'delabella';out.mkdir(exist_ok=True)
from OCP.IMeshTools import IMeshTools_Parameters,IMeshTools_MeshAlgoType_Delabella
evidence=[json.loads(line)for line in (folder/'feature.jsonl').read_text().splitlines()]
selected={v['key']:v for v in evidence if v['flags']==4}
def process(num):
 reader,job,data,ranks=load(slug,num)
 for key,rank in ranks.items():
  if key not in selected:continue
  need(job['sha']==selected[key]['sha']and rank==selected[key]['rank'],'input')
  spec=data['members'][str(key)]
  path=out/f'{key}.json'
  need(not path.exists(), 'duplicate body output')
  shape=transfer(reader,rank,key)
  note('mesh',key)
  opts=IMeshTools_Parameters()
  opts.Deflection=.01;opts.Angle=.23;opts.InParallel=False;opts.Relative=False
  opts.MeshAlgo=IMeshTools_MeshAlgoType_Delabella
  note('alternate',opts.MeshAlgo,opts.Deflection,opts.Angle)
  tess=BRepMesh_IncrementalMesh(shape,opts)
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
  rec=dict(mesher="Delabella",deflection=.01,angle=.23,source=job['sha'],body=key,rank=rank,shape=str(shape.ShapeType()),vertices=len(vs)//3,triangles=len(ids)//3,spans=spans,sourceFaceCount=len(spec['faces']),holes=holes,done=tess.IsDone(),flags=int(tess.GetStatusFlags()),sha=hashlib.sha256(raw.read_bytes()).hexdigest())
  with path.open('x')as f:json.dump(rec,f)
  del shape,ex,tess
 note('partition saved',num)
for num in sorted({v["batch"]for v in selected.values()}):
 process(num);gc.collect()
