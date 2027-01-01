"""Serialize the per-body face arrays in source millimeters with instancing."""
from common import source
from pathlib import Path
import numpy as np,struct,sys,json,hashlib,re,os
if sys.flags.optimize:raise ValueError()
def need(c,m):
 if not c:raise ValueError(m)
def j(f):return json.loads(f.read_bytes())
def h(f):
 with f.open("rb")as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def save(f,v):f.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,indent=1),'utf8')
def rgb(a):return a/12.92 if a<=0.04045 else ((a+0.055)/1.055)**2.4
labels = {'salad180':'Salad Fork 1.1 ・ 180', 'tri120':'Tri-Zero ・ Alpha 6',
          'legacy':'VORON Legacy', 'tridex':'Tridex ・ v13', 'velta':'Doron Velta R2 ・ v20'}
d=Path('models');d.mkdir(exist_ok=True)
def pack(slug):
 path=Path('parts')/slug;asm=j(path/'assembly.json');pin=source(slug);doc=dict(asset=dict(version='2.0',generator='3D Print Rig · STEP review',extras=dict(units='millimeter',up='Z',revision=pin['commit'],source=asm['source']['cad']['url'],source_sha256=asm['source']['sha256'])),scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[],buffers=[])
 colors={};meshmap={};triangles={};findings=[];stylefaces=0;normalstats={};degenerate={};occurrences={};nativecount=0
 for k,c in asm['colors'].items():
  n=c['name'];metal=bool(re.search('Steel|Brass|Aluminum|Copper|Nickel|Chrome|Iron|Titanium|Metal',n,re.I))
  alpha=.30 if re.search(r'glass.*clear|transparent|acrylic.*clear|clear.*acrylic|glass.*tinted',n,re.I) else 1.
  mat=dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[rgb(x) for x in c['rgb']]+[alpha],metallicFactor=.61 if metal else .04,roughnessFactor=.35 if metal else .47),doubleSided=True)
  if alpha!=1:mat['alphaMode']='BLEND'
  colors[int(k)]=len(doc['materials']);doc['materials'].append(mat)
 binfile=path/'export.bin'
 with binfile.open('wb')as f:
  def attr(arr,kind,typ):
   need(arr.dtype in (np.float32,np.uint16,np.uint32) and np.isfinite(arr).all(),kind)
   n=len(doc['bufferViews']);iv=kind=='SCALAR'
   doc['bufferViews'].append(dict(buffer=0,byteOffset=f.tell(),byteLength=arr.nbytes,target=34963 if iv else 34962))
   a=dict(bufferView=n,componentType=typ,count=len(arr),type=kind)
   if not iv:a.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
   doc['accessors'].append(a)
   f.write(arr.tobytes());f.write(b'\0'*(-f.tell()%4))
   return n
  for k,s in asm['members'].items():
   meta=path/'raw'/(k+'.json');x=j(meta);raw=meta.with_suffix('.bin')
   need(x['sha']==h(raw),k)
   nv=x['vertices'];nt=x['triangles'];need(nv>0 and nt>0,k);nativecount+=len(x['spans'])
   with raw.open('rb')as stream:
    a=np.fromfile(stream,dtype='<f8',count=nv*3).reshape(-1,3);idx=np.fromfile(stream,dtype='<u4').reshape(-1,3)
   need(len(idx)==nt and int(idx.max())<nv and np.isfinite(a).all(),k)
   av=np.zeros_like(a);p=a[idx];n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
   for col in idx.T:np.add.at(av,col,n)
   norm=np.linalg.norm(av,axis=1);bad=norm==0;count=int(bad.sum())
   if count:
    normalstats[k]=dict(noArea=count,isolatedFaces=[])
    v0=t0=0
    for fi,(v,t,rev) in enumerate(x['spans']):
     inds=np.nonzero(bad[v0:v0+v])[0]+v0
     if len(inds):
      subset=n[t0:t0+t];nz=np.flatnonzero(np.linalg.norm(subset,axis=1)>0)
      if len(nz):av[inds]=subset[nz[0]]
      else:
       normalstats[k]['isolatedFaces'].append(fi)
       av[inds]=[0,0,1]
     v0+=v;t0+=t
    norm=np.linalg.norm(av,axis=1)
   nor=(av/norm[:,None]).astype('<f4');need(np.isfinite(nor).all(),k)
   pos=a.astype('<f4');points=pos[idx].astype('f8')
   z=int(np.count_nonzero(np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)==0))
   if z:degenerate[k]=z
   if x['holes'] or x['flags'] or len(x['spans'])!=x['sourceFaceCount'] or not x['done']:
    findings.append(dict(body=k,missing=x['holes'],flag=x['flags'],native=len(x['spans']),source=x['sourceFaceCount'],done=x['done']))
   stylefaces+=len(s['overrides']);need(len(s['style'])==1,('style',k,s['style']))
   attrset=dict(POSITION=attr(pos,'VEC3',5126),NORMAL=attr(nor,'VEC3',5126))
   prim=dict(attributes=attrset,indices=attr(idx.ravel().astype('<u2'if nv<=65535 else '<u4'),'SCALAR',5123 if nv<=65535 else 5125),material=colors[s['style'][0]],mode=4)
   meshmap[k]=len(doc['meshes']);triangles[k]=nt
   doc['meshes'].append(dict(name='STEP '+k+' '+s['label'],primitives=[prim],extras=dict(stepId=int(k),body=s['kind'],sourceFaces=len(s['faces']))))
  doc['buffers']=[dict(byteLength=f.tell())]
 for i,row in enumerate(asm['instances']):
  key=str(row['solid']);occurrences[key]=occurrences.get(key,0)+1
  label=row['label'].split(' > ')[-1]+' · '+asm['members'][key]['label']+' · #'+key+'@'+str(i+1)
  doc['nodes'].append(dict(name=label,mesh=meshmap[key],matrix=row['matrix'],extras=dict(stepId=int(key),occurrence=row['path'],sourceLabel=row['label'])))
  doc['scenes'][0]['nodes'].append(i)
 dest=d/(slug+'.glb')
 js=json.dumps(doc,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode();js+=b' '*(-len(js)%4);bs=binfile.stat().st_size
 need(not dest.exists(),'no overwrite')
 with dest.open('xb')as f,binfile.open('rb')as b:
  f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+bs,len(js),b'JSON'))
  f.write(js);f.write(struct.pack('<I4s',bs,b'BIN\0'))
  while chunk:=b.read(512*1024):f.write(chunk)
 parts=len(doc['nodes']);tris=sum(triangles[k]*v for k,v in occurrences.items());missing=sum(len(r['missing'])for r in findings)
 row=dict(id=slug,label=labels[slug],parts=parts,triangles=tris,sha256=h(dest),bytes=dest.stat().st_size)
 save(path/'packed.json',dict(row=row,meshes=len(meshmap),nativeFaceCount=nativecount,sourceFaces=asm['sourceFaces'],missing=missing,findings=findings,normalIssues=normalstats,sourceFaceColorOverridesNotRepresented=stylefaces,degenerate=degenerate))
 print(slug,parts,len(meshmap),tris,dest.stat().st_size,len(findings),missing,len(normalstats),sum(degenerate.values()))

if __name__ == "__main__":
    pack(sys.argv[1])
