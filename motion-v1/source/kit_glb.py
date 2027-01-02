# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import sys,json,collections,hashlib,math,struct,re
import numpy as np
if sys.flags.optimize: raise RuntimeError()
def need(x,m):
 if not x:raise ValueError(m)
def j(path):return json.loads(path.read_bytes())
def emit(o):return json.dumps(o,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def build(key):
 slug=key
 p=Path('parts')/slug;d=j(p/'assembly.json');b=j(p/'review.json');b['recs'].update(j(p/'revision.json'));members=d['members'];colors=d['colors']
 selected=list(enumerate(d['instances']))
 matids={};meshids={};raw=bytearray();nodes=[];acc=[];views=[];meshes=[];mats=[];stats=collections.Counter()
 def accessor(v,kind,target,t,ext=False):
  n=len(acc);chunk=v.tobytes();views.append(dict(buffer=0,byteOffset=len(raw),byteLength=len(chunk),target=target))
  raw.extend(chunk);raw.extend(b'\0'*(-len(raw)%4))
  a=dict(bufferView=n,componentType=t,count=len(v),type=kind)
  if ext:a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
  acc.append(a);return n
 alt={}
 def mesh(k):
  if k in meshids:return meshids[k]
  r=b['recs'][k];m=members[k];rv=(p/r.get('revision','raw')/(k+'.bin')).read_bytes();need(r['pin']==sha(rv),k)
  need(r['nt']>0 and r['done'],k)
  v=np.frombuffer(rv,'<f8',3*r['nv']).reshape(-1,3).astype('<f4');idx=np.frombuffer(rv,'<u4',offset=r['nv']*24)
  st=m['style'];rgb=colors[str(st[0])]['rgb'] if st else [0.43,0.47,0.53]
  co=tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in rgb)
  glass=False

  mk=(co,glass)
  if mk not in matids:
   matids[mk]=len(mats)
   metal=.38 if max(rgb)-min(rgb)<.06 and min(rgb)>.3 else .09
   mats.append(dict(name='body-'+str(st[0] if st else 'neutral'),pbrMetallicRoughness=dict(baseColorFactor=[*co,(1-0.749019607843137) if glass else 1],metallicFactor=metal,roughnessFactor=.26 if glass else .54),alphaMode='BLEND' if glass else 'OPAQUE',doubleSided=True))
  # Faces have their own vertices, so shared normals are confined to a source face.
  t=v[idx].reshape(-1,3,3).astype('f8');a=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm=np.zeros(v.shape)
  for col in idx.reshape(-1,3).T:np.add.at(norm,col,a)
  length=np.linalg.norm(norm,axis=1);good=length>0;norm[good]/=length[good,None]
  # Avoid manufacturing directions for collapsed vertices. Preserve geometry and omit this attribute where incomplete.
  attrs={'POSITION':accessor(v,'VEC3',34962,5126,True)}
  if good.all():attrs['NORMAL']=accessor(norm.astype('<f4'),'VEC3',34962,5126)
  index=accessor(idx.astype('<u2') if len(v)<65536 else idx,'SCALAR',34963,5123 if len(v)<65536 else 5125)
  meshids[k]=len(meshes)
  stats.update(uniqueMissing=r['holes'],bodyColorsOnly=int(bool(m['overrides'])),fallbackBodyColors=int(not st),flat=r['flat'],omittedNormal=int(not good.all()),faceCountDiscrepancies=int(r['delta']!=0),flags=int(r['flags']!=0))
  meshes.append(dict(name='solid_'+k,primitives=[dict(attributes=attrs,indices=index,material=matids[mk])],extras=dict(sourceBody=int(k),missingFaces=r['holes'],initialMissing=r.get('initialHoles',0),sourceMethod=r.get('revision','raw'),zeroArea=r['flat'])))
  return meshids[k]
 nodes.append(dict(name=key,scale=[.001]*3,children=list(range(1,len(selected)+1))))

 for ii,i in selected:
  k=str(i['solid']);m=members[k];r=b['recs'][k]
  label=' > '.join(alt[q] for q in i['path']) if alt else i['label']
  stats.update(triangles=r['nt'],vertices=r['nv'],displayedMissing=r['holes'])
  nodes.append(dict(name=key+'_'+str(ii),matrix=i['matrix'],mesh=mesh(k),extras=dict(occurrence=ii,sourcePath=i['path'],description=label,bodyName=m['label'],bodyId=int(k),missingFaces=r['holes'])))
 terms={slug:'Duender by Irbis3D | Sergei Irbenek | GPL-2.0 | https://github.com/Irbis3D/Duender'}
 info=dict(asset=dict(version='2.0',generator='3D Print Rig',copyright=terms[slug]),scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=meshes,materials=mats,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw))],extras=dict(sourceSha256=d['source']['sha256'],conversion='Tessellated bodies, computed shading, original placements, body-level color. Motion reference.',scope=key))
 h=emit(info);h+=b' '*(-len(h)%4)
 glb=struct.pack('<4sIIII',b'glTF',2,28+len(h)+len(raw),len(h),0x4e4f534a)+h+struct.pack('<II',len(raw),0x004e4942)+raw
 out=Path('kit-glb');out.mkdir(exist_ok=True);(out/(key+'.glb')).open('xb').write(glb)
 st=dict(key=key,slug=slug,placed=len(selected),unique=len(meshes),bytes=len(glb),source=info['extras'],attribution=terms[slug],digest=sha(glb),**stats)
 (out/(key+'.json')).open('xb').write(emit(st));print(key,len(selected),len(meshes),len(glb),stats)
for slug in sys.argv[1:]:build(slug)
