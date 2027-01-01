from rank import *
import gc
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
slug=sys.argv[1];base=Path('parts')/slug
def j(p):return json.loads(p.read_bytes())
f=j(base/'packed.json')
keys={int(x['body']):x['missing']for x in f['findings'] if x['missing']}
for k,row in f['normalIssues'].items():
 if row['isolatedFaces']:keys[int(k)]=sorted(set(keys.get(int(k),[])+row['isolatedFaces']))
def scan(i,targets):
 reader,job,asm,ranks=load(slug,i)
 for key in targets:
  x=j(base/'raw'/f'{key}.json')
  need(x['rank']==ranks[key]and job['sha']==x['source'],key)
  s=transfer(reader,ranks[key],key)
  it=TopExp_Explorer(s,TopAbs_FACE);ix=0;rows=[]
  while it.More():
   if ix in keys[key]:
    face=TopoDS.Face(it.Current());note('feature',key,ix)
    a=BRepAdaptor_Surface(face)
    p=GProp_GProps()
    BRepGProp.SurfaceProperties_s(face,p)
    l=GProp_GProps()
    BRepGProp.LinearProperties_s(face,l)
    length=l.Mass()
    rows.append(dict(index=ix,surface=str(a.GetType()).split('_')[-1],domain=[a.FirstUParameter(),a.LastUParameter(),a.FirstVParameter(),a.LastVParameter()],tol=BRep_Tool.Tolerance_s(face),surfaceMass=p.Mass(),edgesLength=length,areaPerimeterScale=abs(2*p.Mass()/length) if length else None))
   ix+=1;it.Next()
  data=dict(key=key,batch=i,rank=ranks[key],sha=job['sha'],flags=x['flags'],n=ix,rows=rows)
  with log.open('a')as w:w.write(json.dumps(data,allow_nan=False)+'\n')
  need(ix==len(x['spans']) and keys[key]==[r['index']for r in rows],'mismatch')
log=base/'feature.jsonl'
log.touch(exist_ok=False)
for i,b in enumerate(j(base/'assembly.json')['batches']):
 ts=[k for k in b['bodies'] if k in keys]
 if ts:scan(i,ts);gc.collect()
