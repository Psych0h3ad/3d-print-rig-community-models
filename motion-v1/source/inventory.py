# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import sys,json,hashlib,collections,numpy as np
def j(path):return json.loads(path.read_bytes())
def need(x,m):
 if not x: raise ValueError(m)
def bodies(s):
 p=Path('parts')/s;d=j(p/'assembly.json')
 inv={str(n):b['sha']for b in d['batches']for n in b['bodies']}
 recs={}
 for k,m in d['members'].items():
  path=p/'raw'/(k+'.json')
  if not path.is_file():
   raise RuntimeError('Missing body '+k)
   continue
  r=j(path);raw=path.with_suffix('.bin').read_bytes()
  need(hashlib.sha256(raw).hexdigest()==r['sha'] and inv[k]==r['source'] and str(r['body'])==k and len(m['faces'])==r['sourceFaceCount'],k)
  nv=r['vertices'];nt=r['triangles'];need((len(raw)==nv*24+nt*12 and sum(a[0]for a in r['spans'])==nv and sum(a[1]for a in r['spans'])==nt),k)
  v=np.frombuffer(raw,'<f8',nv*3).reshape(-1,3);idx=np.frombuffer(raw,'<u4',nt*3,offset=nv*24).reshape(-1,3)
  need(np.isfinite(v).all() and (not nt or idx.max()<nv),k)
  a=v.astype('<f4');t=a[idx].astype(float)
  z=int(np.sum(~np.any(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)))
  recs[k]=dict(nv=nv,nt=nt,flat=z,holes=len(r['holes']),flags=r['flags'],done=r['done'],delta=len(r['spans'])-len(m['faces']),pin=r['sha'],min=v.min(0).tolist() if nv else None,max=v.max(0).tolist() if nv else None)
 out=[]
 for ii,i in enumerate(d['instances']):
  k=str(i['solid']);mat=np.array(i['matrix']).reshape(4,4).T
  need(np.isfinite(mat).all() and np.allclose(mat[3],[0,0,0,1]) and abs(np.linalg.det(mat[:3,:3])-1)<1e-8 and np.max(np.abs(mat[:3,:3].T@mat[:3,:3]-np.eye(3)))<1e-8,ii)
  if k not in recs or not recs[k]['nv']:out.append(None);continue
  r=recs[k];v=np.fromfile(p/'raw'/(k+'.bin'),'<f8',r['nv']*3).reshape(-1,3)
  w=v@mat[:3,:3].T+mat[:3,3]
  out.append([w.min(0).tolist(),w.max(0).tolist()])
 (p/'review.json').open('x').write(json.dumps(dict(recs=recs,bounds=out)))
 print(s,len(out),len(recs),sum(q['nt'] for q in recs.values()),'null',out.count(None),'holes',sum(q['holes']for q in recs.values()),'flags',collections.Counter(q['flags']for q in recs.values()),'flat',sum(q['flat']for q in recs.values()))
for s in sys.argv[1:]:bodies(s)
