# SPDX-License-Identifier: GPL-2.0-only
from kit_seams import *
reviews={}
for key,r in b.items():
 if not r['holes']:continue
 micro=r['holes']==2;part='micro' if micro else 'tips'
 q,v,idx=mesh(folder/part/key)
 need(str(q['body'])==key and q['source']==j(folder/'raw'/(key+'.json'))['source'] and idx.max()<len(v) and np.isfinite(v).all(),key)
 if micro:
  need(q['done'] and not q['flags'] and not q['holes'] and len(q['spans'])==6,key)
  for w in (v,v.astype('<f4')):
   ed=edges(w,idx)
   need(all(u!=z and ed[z,u]==ed[u,z]==1 for u,z in ed),('micro seam',key))
 else:
  need(q['prior']==r['pin'] and v.shape[0]==r['nv']+56 and idx.shape[0]==r['nt']+56,key)
  rr,rv,ri=mesh(folder/'raw'/key);need(np.array_equal(rv,v[:-56]) and np.array_equal(ri,idx[:-56]),key)
 tri=v.astype('f4')[idx].astype('f8')
 flat=int(np.sum(~np.any(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)))
 if micro:need(flat==0,key)
 reviews[key]=dict(r,pin=q['sha'],nv=len(v),nt=len(idx),flat=flat,holes=0,revision=part,initialHoles=r['holes'],initialFlags=r['flags'],flags=0 if micro else r['flags'])
print('changed',len(reviews),sum(r['flat']for r in reviews.values()),'f32 degenerate retained')
(folder/'revision.json').open('x').write(json.dumps(reviews))
