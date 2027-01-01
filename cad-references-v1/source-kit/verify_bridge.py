from pathlib import Path
import numpy as np
from collections import Counter
import sys,hashlib,json
if not __debug__ or sys.flags.optimize:raise ValueError()
def need(ok,txt):
 if not ok:raise RuntimeError(txt)
def j(p):return json.loads(p.read_bytes())
slug=sys.argv[1];base=Path('parts')/slug;f=Path('refined')/base;log=j(f/'display.json')
def read(p):
 x=j(p);raw=p.with_suffix('.bin').read_bytes()
 need(x['sha']==hashlib.sha256(raw).hexdigest(),'digest')
 return x,np.frombuffer(raw,'<f8',count=x['vertices']*3).reshape(-1,3),np.frombuffer(raw,'<u4',offset=x['vertices']*24).reshape(-1,3).astype('int64')
def edges(v,ids):
 pts=v.astype('<f4').view('V12').reshape(-1)
 edges=Counter()
 for a,b,c in ids:
  a,b,c=bytes(pts[a]),bytes(pts[b]),bytes(pts[c])
  edges.update(((a,b),(b,c),(c,a)))
 return edges
def check(e,k):
 for (a,b),n in e.items():
  if a==b or n!=1 or e[b,a]!=1:raise ValueError(k)
totals=Counter()
for name,extras in log['reconstructed'].items():
 src,v,t=read(base/'raw'/(name+'.json'));out,w,u=read(f/'raw'/(name+'.json'))
 need(src['sha']==out['initialSha'] and src['holes']==out['initialHoles'] and len(src['spans'])==len(out['spans']),'identity')
 ii=jj=aa=bb=0
 for ix,((n,m,r),(a,b,d)) in enumerate(zip(src['spans'],out['spans'])):
  need(r==d,'orientation')
  if str(ix) in extras:
   need(n==m==0 and a==b and ix in src['holes'] and ix not in out['holes'],'origin')
   pts=w[aa:aa+a];added=u[bb:bb+b]-aa
   need(added.min()==0 and added.max()==a-1,'local')
   e=edges(pts,added)
   keys=set(pts.astype('<f4').view('V12').reshape(-1).tobytes()[s:s+12]for s in range(0,12*a,12))
   marked=np.array([bytes(p) in keys for p in v.astype('<f4').view('V12').reshape(-1)])
   for k,z in edges(v,t[marked[t].sum(axis=1)>=2]).items():
    if k[0] in keys and k[1] in keys:e[k]+=z
   check(e,(name,ix,'seam'))
   neg=e.copy();neg.subtract([next(iter(neg))])
   try:check(neg,'missing edge')
   except ValueError:totals['negative']+=1
   else:raise ValueError('invalid accepted')
   totals['rings']+=1;totals['facesAdded']+=b
  else:
   need(n==a and m==b and v[ii:ii+n].tobytes()==w[aa:aa+a].tobytes() and np.array_equal(t[jj:jj+m]-ii,u[bb:bb+b]-aa),'other span')
   totals['preservedSpans']+=1
  ii+=n;jj+=m;aa+=a;bb+=b
 need((ii,jj,aa,bb)==tuple(map(len,(v,t,w,u))),'counts')
need(totals['rings']==totals['negative']==sum(len(v) for v in log['reconstructed'].values()),'ring count')
(f/'ring-check.json').write_text(json.dumps(totals))
