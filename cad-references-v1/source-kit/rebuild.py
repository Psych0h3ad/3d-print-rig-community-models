"""Select compatible alternate tessellations and reconstruct eligible cone rings."""
from pathlib import Path
import json,sys,os,math,hashlib,collections
import numpy as np
if not __debug__ or sys.flags.optimize or os.getenv('CAD_BUILD_WORKER')!='1':raise ValueError('Use build.py')
slug=sys.argv[1]
base=Path('parts')/slug
dest=Path('refined')/base
cache=dest/'raw'
cache.mkdir(exist_ok=False,parents=True)
def need(ok,txt):
 if not ok:raise ValueError(txt)
def j(p):return json.loads(p.read_bytes())
def h(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(p,d):
 with p.open('x',encoding='utf8')as f:json.dump(d,f,ensure_ascii=False,allow_nan=False)
def read(meta,x):
 file=meta.with_suffix('.bin');need(h(file)==x['sha'],'raw hash')
 with file.open('rb')as f:
  return np.fromfile(f,'<f8',x['vertices']*3).reshape(-1,3),np.fromfile(f,'<u4').reshape(-1,3)
def unit(v):return v/np.linalg.norm(v)
def pointkey(v):return tuple(map(float,np.array(v,np.float32)))
def annulus(c,v,tr,rev):
 need(c['reverse']==rev and len(c['wires'])==1,'wire')
 edges=c['wires'][0];circles=[e for e in edges if e['edgeType']=='Circle'];lines=[e for e in edges if e['edgeType']=='Line']
 need(len(lines)==2 and len(lines)+len(circles)==len(edges) and len(circles)>=2,'noncircular trim')
 tol=c['tol'];orig,dx,dy,dz=map(np.array,[c['origin'],c['x'],c['y'],c['z']])
 need(np.linalg.norm(np.cross(dx,dy)-dz)<1e-12,'basis')
 ends=lines[0]['ends']
 need(lines[1]['ends']==ends and lines[0]['direction']!=lines[1]['direction'],'no seam')
 z=sorted(float(np.dot(np.array(p)-orig,dz))for p,_ in ends)
 need(z[1]-z[0]>tol,'height')
 rings=[]
 for i,t in enumerate(z):
  center=orig+dz*t;r=c['radius']+t*math.tan(c['angle'])
  need(r>tol,'apex')
  boundary=[e for e in circles if np.linalg.norm(center-e['origin'])<=tol]
  need(boundary and abs(sum(e['u'][1]-e['u'][0] for e in boundary)-2*math.pi)*r<=tol,'partial')
  for e in boundary:
   need(abs(e['radius']-r)<=tol and np.linalg.norm(np.cross(dz,e['axis']))*r<=tol,'radius or axis')
   for p,_ in e['ends']:need(abs(np.linalg.norm(p-center)-r)<=tol,'end radius')
   for k,u in enumerate(e['u']):
    pt=np.array(e['origin'])+e['radius']*(math.cos(u)*np.array(e['x'])+math.sin(u)*np.cross(e['axis'],e['x']))
    need(np.linalg.norm(pt-e['ends'][k][0])<=tol,'parameter')
  winding=[]
  for e in boundary:
   need(e['u'][1]>e['u'][0] and e['direction'] in ('FORWARD','REVERSED'),'arc')
   winding.append(np.sign(np.dot(e['axis'],dz))*(1 if e['direction']=='FORWARD'else -1))
   for _,(end,_) in enumerate(e['ends']):
    need(sum(np.linalg.norm(np.array(end)-ee['ends'][k][0])<=tol for ee in boundary for k in (0,1))==2,'edge join')
  need(len(set(winding))==1 and winding[0]==(1 if bool(i)==bool(rev)else -1),'trim winding')
  need(any(np.linalg.norm(np.array(e['ends'][k][0])-p)<=tol for e in boundary for k in (0,1)for p,_ in ends),'seam disconnect')
  diff=v-center
  mask=(np.abs(diff@dz)<=tol)&(np.abs(np.linalg.norm(diff,axis=1)-r)<=tol)
  directed=collections.Counter()
  for row in tr[mask[tr].sum(1)>=2]:
   for a,b in zip(row,(row[1],row[2],row[0])):
    if mask[a] and mask[b]:
     k,l=pointkey(v[a]),pointkey(v[b])
     if k!=l:directed[k,l]+=1
  bd=[(a,b)for (a,b),n in directed.items() if n-directed[b,a]>0]
  lookup={pointkey(v[j]):v[j]for j in np.where(mask)[0]}
  need(len(bd)>5 and len(set(a for a,b in bd))==len(bd) and set(a for a,b in bd)==set(b for a,b in bd),'open neighbor')
  def theta(p):return math.atan2(np.dot(p-center,dy),np.dot(p-center,dx))%(2*math.pi)
  ring=sorted((theta(lookup[a]),a)for a,b in bd)
  need(max((ring[(j+1)%len(ring)][0]-a)%(math.pi*2) for j,(a,k)in enumerate(ring))<math.pi/2,'sector')
  inc=bool(i)^bool(rev)
  for j,(ang,a) in enumerate(ring):
   b=ring[(j+1)%len(ring)][1]
   if not inc:a,b=b,a
   need(directed[a,b]==1 and directed[b,a]==0,'adjacency or winding')
  rings.append((ring,lookup,len(boundary)))
 need(sum(d[2]for d in rings)==len(circles),'extra trim')
 # Reuse existing rendered boundary coordinates; add no holes, caps or bridging to other surfaces.
 ang=[];pv=[];ids=[]
 for ring,lookup,_ in rings:
  ar=[a for a,b in ring]
  offs=int(np.argmin(np.abs(np.angle(np.exp(1j*np.array(ar))))))
  loc=ring[offs:]+ring[:offs];a0=loc[0][0]-(math.tau if loc[0][0]>math.pi else 0)
  ang.append([a0+(a-loc[0][0])%math.tau for a,k in loc]+[a0+math.tau])
  cur=[]
  for a,k in loc:cur.append(len(pv));pv.append(lookup[k])
  cur.append(cur[0]);ids.append(cur)
 pv=np.array(pv);ft=[];a=b=0
 while a<len(ids[0])-1 or b<len(ids[1])-1:
  lo,hi=ids[0][a],ids[1][b]
  if b==len(ids[1])-1 or a<len(ids[0])-1 and ang[0][a+1]<=ang[1][b+1]:
   a+=1;face=[lo,ids[0][a],hi]
  else:b+=1;face=[lo,ids[1][b],hi]
  if rev:face.reverse()
  ft.append(face)
 for arr in [pv,pv.astype('<f4').astype(float)]:
  tri=arr[np.array(ft)];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
  mid=tri.mean(1)-orig;rad=mid-np.outer(mid@dz,dz);expected=rad/np.linalg.norm(rad,axis=1)[:,None]-math.tan(c['angle'])*dz
  need(np.all(np.sum(normal*expected,axis=1)*(-1 if rev else 1)>0),'normal')
 return pv,np.array(ft,dtype='int64')
def render(p,x,cs,d):
 v,tr=read(p,x)
 parts={};errors={}
 for c in cs:
  i=c['index'];need(i in x['holes'],'not missing')
  try:parts[i]=annulus(c,v,tr,x['spans'][i][2])
  except ValueError as e:errors[i]=str(e)
 if not parts:return {},errors
 spans=[];vs=[];ts=[];va=ta=offset=0
 for i,(nv,nt,rev) in enumerate(x['spans']):
  vv,tt=parts.get(i,(v[va:va+nv],tr[ta:ta+nt].astype('int64')-va))
  need(not len(tt) or tt.min()>=0 and tt.max()<len(vv),'span locality')
  spans.append([len(vv),len(tt),rev]);vs.append(vv);ts.append(tt+offset);offset+=len(vv)
  va+=nv;ta+=nt
 nv=np.vstack(vs);nt=np.vstack(ts).astype('<u4')
 binary=d.with_suffix('.bin')
 with binary.open('xb')as f:nv.tofile(f);nt.tofile(f)
 additions={str(i):[len(a),len(b)]for i,(a,b)in parts.items()}
 record(d,dict(x,spans=spans,vertices=len(nv),triangles=len(nt),holes=sorted(set(x['holes'])-parts.keys()),initialHoles=x['holes'],conePreview=additions,initialSha=x['sha'],sha=h(binary)))
 return additions,errors
cones=collections.defaultdict(list)
for line in (base/'cones.jsonl').read_text().splitlines():
 r=json.loads(line);cones[str(r['key'])].append(r)
log=dict(alternate={},reconstructed={},held={})
os.link(base/'assembly.json',dest/'assembly.json')
for k in j(base/'assembly.json')['members']:
 p=base/'raw'/(k+'.json');alt=base/'delabella'/p.name;d=cache/p.name
 if alt.exists():
  x=j(p);y=j(alt)
  if y['done'] and not y['flags'] and not y['holes'] and all(nv and nt for nv,nt,_ in y['spans']):
   need(all(x[field]==y[field]for field in ('body','rank','source','sourceFaceCount','shape'))and [r[2]for r in x['spans']]==[r[2]for r in y['spans']],'alternate shape')
   v,t=read(alt,y);q=v.astype('<f4').astype(float)[t];a=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
   if (a==0).sum()<=j(base/'packed.json')['degenerate'].get(k,0):
    log['alternate'][k]=x['holes'];p=alt
  elif k in cones:
   ok,held=render(p,x,cones[k],d)
   if held:log['held'][k]=held
   if ok:log['reconstructed'][k]=ok;continue
 os.link(p,d);os.link(p.with_suffix('.bin'),d.with_suffix('.bin'))
record(dest/'display.json',log)
print(slug, 'alternate bodies', len(log['alternate']), 'ring bodies', len(log['reconstructed']))
