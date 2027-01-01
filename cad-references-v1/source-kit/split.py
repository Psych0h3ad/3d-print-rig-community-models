"""Partition these STEP assemblies without renumbering entities."""
import sys,json,hashlib,re,array,collections,itertools
from common import source
from pathlib import Path
import numpy as np
if sys.flags.optimize:raise RuntimeError()
def need(x,v):
 if not x:raise ValueError(v)
slug = sys.argv[1]
rec = source(slug)
step = Path(sys.argv[2]) / slug / rec["step"]
need(step.stat().st_size == rec["size"], "STEP length")
work=Path('parts')/slug;work.mkdir(exist_ok=True,parents=True)
b=step.read_bytes();need(hashlib.sha256(b).hexdigest()==rec['sha256'],'file')
pos=array.array('I',[0]*10)
head=b[:b.index(b'#10=')]
for m in re.finditer(rb'(?m)^#([0-9]+)=',b):
 n=int(m[1]);need(n==len(pos),('index',n,len(pos)));pos.append(m.start())
last=len(pos)-1;pos.append(b.rindex(b'ENDSEC;'))
print('Indexed',slug,last)
def raw(i):return b[pos[i]:pos[i+1]].rstrip()
def r(i):return raw(i).split(b'=',1)[1].replace(b'\n',b'').replace(b'\r',b'')
def by(pattern):
 return [int(s)for s in re.findall(rb'(?m)^#(\d+)=(?:'+pattern+rb')\(',b)]
text=re.compile(rb"'((?:[^']|'')*)'")
def name(i):
 m=text.search(r(i))
 return m[1].replace(b"''",b"'").decode('UTF-8','replace') if m else ''
ref=re.compile(rb'#(\d+)')
def refs(s):
 if b"'" in s:s=text.sub(b'',s)
 return list(map(int,ref.findall(s)))
def rr(i):return refs(r(i))
def xyz(i):
 a=r(i)
 return list(map(float,a[a.rfind(b'(')+1:a.rfind(b'))')].split(b',')))
def axis(i):
 p,z,x=rr(i);u=np.array(xyz(z));v=np.array(xyz(x))
 def unit(t):return t/np.linalg.norm(t)
 Z=unit(u);Y=unit(np.cross(Z,v));X=np.cross(Y,Z)
 f=np.eye(4);f[:3,3]=xyz(p);f[:3,:3]=np.column_stack([X,Y,Z])
 need(abs(np.linalg.det(f)-1)<1.e-10 and r(i).startswith(b'AXIS2_PLACEMENT_3D'),i)
 return f
def closure(seed):
 seen=set();todo=list(seed)
 while todo:
  i=todo.pop()
  if i in seen:continue
  seen.add(i);s=raw(i)
  todo.extend(refs(s.split(b'=',1)[1]))
 return seen
sdrs=by(b'SHAPE_DEFINITION_REPRESENTATION')
rep_pd={};pd_rep={};rep_pds={}
for i in sdrs:
 p,rep=rr(i);pd,=rr(p);rep_pd[rep]=pd;pd_rep[pd]=rep;rep_pds[rep]=p
need(len(rep_pd)==len(sdrs)==len(pd_rep),'pd')
edges=collections.defaultdict(list);children=set()
for cr in by(b'CONTEXT_DEPENDENT_SHAPE_REPRESENTATION'):
 rel,ps=rr(cr);na,=rr(ps);parent,child=rr(na)
 a,d,t=rr(rel)
 need((a,d)==(pd_rep[child],pd_rep[parent]),(cr,a,d,parent,child))
 x,y=rr(t)
 mat=axis(y)@np.linalg.inv(axis(x))
 edges[d].append((a,na,mat));children.add(a)
root,=set(rep_pd)-children
solid=set(by(b'MANIFOLD_SOLID_BREP|BREP_WITH_VOIDS|SHELL_BASED_SURFACE_MODEL'))
parts=collections.defaultdict(list);ctx={};prod={}
def add(k,rep):
 ids=rr(rep)
 for i in ids[:-1]:
  if i in solid:
   parts[k].append(i);ctx[i]=ids[-1];prod[i]=rep_pds[k]
for rep in rep_pd:add(rep,rep)
for i in by(b'SHAPE_REPRESENTATION_RELATIONSHIP'):
 a,d=rr(i);add(a,d)
need(set(ctx)==solid,('unbound',len(solid),len(ctx),sorted(solid-set(ctx))[:5]))
colors={i:dict(name=name(i),rgb=list(map(float,r(i).rsplit(b',',3)[-3:-1]+[r(i).rsplit(b',',1)[1][:-2]]))) for i in by(b'COLOUR_RGB')}
styles={};assignments={}
for i in by(b'STYLED_ITEM'):
 *sty,t=rr(i);s=tuple(sty)
 if s not in assignments:assignments[s]=sorted(set(colors)&closure(sty))
 if assignments[s]:styles[t]=assignments[s]
print('root',root,'definitions',len(solid),'styles',len(styles),len(colors))
instances=[]
def visit(rep,trace,world):
 for i in parts[rep]:
  instances.append(dict(solid=i,path=trace,label=' > '.join(name(k) for k in trace) or name(rep_pd[rep]),matrix=world.T.flatten().tolist()))
 for child,key,local in edges[rep]:visit(child,trace+[key],world@local)
visit(root,[],np.eye(4))
need({p['solid']for p in instances}==solid,'orphans')
allfaces=set(by(b'ADVANCED_FACE'));members={};batches=[];batch=[];deps=set();fr={}
def flush():
 if not batch:return
 num=len(batches);s=work/f'c{num:03}.step'
 grouped=collections.defaultdict(list)
 for i in batch:grouped[(ctx[i],prod[i],r(i).startswith(b'SHELL_BASED'))].append(i)
 meta=closure([x for cn,p,sf in grouped for x in (cn,p)])
 extra=[];n=last+100
 for (cn,p,sf),ids in grouped.items():
  unitrefs=closure([cn]);need(any(b'SI_UNIT(.MILLI.,.METRE.)' in r(u) for u in unitrefs),('unknown unit',cn))
  tp='SHAPE_REPRESENTATION' if sf else 'ADVANCED_BREP_SHAPE_REPRESENTATION'
  extra.append(("#%d=%s('',("%(n,tp)+','.join('#'+str(h)for h in ids)+"),#%d);\n#%d=SHAPE_DEFINITION_REPRESENTATION(#%d,#%d);\n"%(cn,n+1,p,n)).encode());n+=2
 with s.open('wb')as f:
  f.write(head)
  for i in sorted(deps|meta):f.write(raw(i)+b'\n')
  f.writelines(extra);f.write(b'ENDSEC;\nEND-ISO-10303-21;\n')
 batches.append(dict(file=s.as_posix(),size=s.stat().st_size,sha=hashlib.sha256(s.read_bytes()).hexdigest(),bodies=batch[:],groups=len(grouped),entities=len(deps|meta)+len(extra)*2))
 batch.clear();deps.clear()
for i in sorted(solid):
 scope=closure([i]);faces=sorted(scope&allfaces)
 need(len(faces)>0,i)
 fr[i]=len(faces)
 members[i]=dict(label=name(i),kind=r(i).split(b'(')[0].decode(),style=styles.get(i),faces=faces,overrides={u:styles[u]for u in faces if u in styles})
 if batch and (len(deps)+len(scope)>48000 or len(batch)>=120):flush()
 deps.update(scope);batch.append(i)
flush()
print('instances',len(instances),'counts',sum(fr.values()),'of',len(allfaces),'batches',len(batches),'max',max(x['entities']for x in batches),'maxfaces',max(fr.values()),'colored',sum(bool(m['style']) for m in members.values()))
data=dict(slug=slug,source=rec,root=root,colors=colors,members=members,instances=instances,batches=batches,sourceFaces=len(allfaces),unboundFaces=sorted(allfaces-set(itertools.chain(*(m['faces']for m in members.values())))))
(work/'assembly.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
print('unused',len(data['unboundFaces']))
