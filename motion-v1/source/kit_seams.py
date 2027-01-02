# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import sys,re,json,collections,hashlib,math
import numpy as np
if not __debug__:raise RuntimeError()
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def j(f):return json.loads(Path(f).read_bytes())
folder=Path('parts')/sys.argv[1];out=folder/'tips';out.mkdir(exist_ok=True)
a=j(folder/'assembly.json');b=j(folder/'review.json')['recs']
def mesh(path):
 r=j(path.with_suffix('.json'));raw=path.with_suffix('.bin').read_bytes()
 need(sha(raw)==r['sha'],'prior')
 return r,np.frombuffer(raw,'<f8',r['vertices']*3).reshape(-1,3),np.frombuffer(raw,'<u4',offset=r['vertices']*24).reshape(-1,3)
def edges(v,idx):
 _,ii=np.unique(v,axis=0,return_inverse=True);t=ii.reshape(-1)[idx]
 return collections.Counter(zip(t.flatten(),t[:,[1,2,0]].flatten()))
def make_tip(key,jb,rows):
 name=str(key)
 if (out/(name+'.json')).exists():return
 r,v,idx=mesh(folder/'raw'/name);need(r['source']==jb['sha'] and r['holes']==[2] and r['spans'][2]==[0,0,False],key)
 def refs(n):return list(map(int,re.findall(rb'#(\d+)',rows[n])))
 def xyz(n):return np.array(list(map(float,rows[n].rsplit(b'(',1)[1].split(b')')[0].split(b','))))
 def axis(n):
  p,z,x=refs(n);u=xyz(z);u=u/np.linalg.norm(u);y=np.cross(u,xyz(x));y/=np.linalg.norm(y)
  return xyz(p),np.column_stack((np.cross(y,u),y,u))
 fs=refs(refs(key)[0])
 need(set(fs)==set(a['members'][name]['faces']) and len(fs)==20,'source')
 cones=[x for x in fs if rows[refs(x)[-1]].startswith(b'CONICAL_SURFACE')]
 need(cones==[fs[2]] and rows[fs[2]].endswith(b',.T.)'),('cone',key,cones))
 loop,cone=refs(fs[2]);origin,axes=axis(refs(cone)[0])
 radius,semi=map(float,rows[cone][:-1].rsplit(b',',2)[-2:])
 curves=[refs(z)[0]for z in refs(refs(loop)[0])]
 circle=[e for e in curves if rows[refs(e)[-1]].startswith(b'CIRCLE')]
 line=[e for e in curves if rows[refs(e)[-1]].startswith(b'LINE')]
 need(len(curves)==5 and len(circle)==3 and len(line)==2 and line[0]==line[1],'wire')
 zz=[]
 for n in circle:
  c=refs(n)[-1];ctr,fr=axis(refs(c)[0]);z=(ctr-origin)@axes
  need(np.linalg.norm(z[:2])<1e-7 and abs(abs(np.dot(fr[:,2],axes[:,2]))-1)<1e-12,'circle')
  rad=float(rows[c][:-1].rsplit(b',',1)[1])
  need(abs(rad-(radius+z[2]*math.tan(semi)))<1e-7,'cone bound')
  zz.append(z[2])
 # Preserve the exact existing cylinder and end disk vertices in the exported stitch.
 local=(v-origin)@axes
 rings=[]
 for z in [max(zz),min(zz)]:
  pick=np.flatnonzero(np.abs(local[:,2]-z)<1e-7)
  pts=local[pick]
  need(len(pick)>0 and np.max(abs(np.linalg.norm(pts[:,:2],axis=1)-radius-z*math.tan(semi)))<1e-7,('radius',key,z))
  _,ix=np.unique(pts,axis=0,return_index=True);pick=pick[ix]
  angle=np.arctan2(local[pick,1],local[pick,0]);order=np.argsort(angle)
  need(len(ix)==28 and np.max(abs(np.diff(np.r_[angle[order],angle[order][0]+2*np.pi])-math.pi/14))<1e-8,('ring',key,len(ix)))
  rings.append(pick[order])
 ro,ri=rings
 dirs=lambda e:local[e,:2]/np.linalg.norm(local[e,:2],axis=1)[:,None]
 phase=np.argmin(np.linalg.norm(dirs(ri)-dirs(ro)[0],axis=1))
 ri=np.roll(ri,-int(phase))
 need(np.max(abs(dirs(ro)-dirs(ri)))<1e-8,('phase',key))
 patch=v[np.r_[ro,ri]]
 tris=np.array([t for i in range(28) for q in [(i+1)%28] for t in [[i,i+28,q],[q,i+28,q+28]]],'<u4')
 loc=(patch-origin)@axes;tri=loc[tris];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 need(np.min(np.sum(norm[:,:2]*tri.mean(axis=1)[:,:2],axis=1))>0 and np.max(norm[:,2])<0,'winding')
 vt=np.vstack([v,patch]);it=np.vstack([idx,tris+len(v)]).astype('<u4')
 for vertices in [vt,vt.astype('f4')]:
  _,vi=np.unique(vertices,axis=0,return_inverse=True);vi=vi.reshape(-1)
  ed=edges(vertices,it);prior=edges(vertices,idx)
  for ring in (ro,ri):
   for i,h in zip(vi[ring],np.roll(vi[ring],-1)):
    need(prior[i,h]+prior[h,i]==1 and ed[i,h]==ed[h,i]==1,('source seam',key,i,h))
 raw=vt.astype('<f8').tobytes()+it.tobytes()
 rec=dict(body=key,source=jb['sha'],prior=r['sha'],vertices=len(vt),triangles=len(it),sha=sha(raw),derived='cone sides from source surface and both unchanged oriented rings. Prior faces retained.',sourceFace=fs[2],cone=cone,rings=[ro.tolist(),ri.tolist()],patchFacets=56)
 (out/(name+'.bin')).write_bytes(raw);(out/(name+'.json')).write_text(json.dumps(rec))
for jb in a['batches']:
 keys=[k for k in jb['bodies']if str(k)in b and b[str(k)]['holes']==1 and not (out/(str(k)+'.json')).exists()]
 if keys:
  raw=Path(jb['file']).read_bytes();need(sha(raw)==jb['sha'],'batch')
  rows={int(k):v.replace(b'\n',b'').replace(b'\r',b'') for k,v in re.findall(rb'(?ms)^#(\d+)=(.*?);\r?$',raw)}
  for key in keys:make_tip(key,jb,rows)
print('tips',len(list(out.glob('*.json'))))
