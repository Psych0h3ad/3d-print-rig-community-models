from pathlib import Path
import numpy as np,sys,json,collections,os
cache = Path('patch-work')
def j(p):return json.loads(p.read_bytes())
def read(s,k):
 f=Path('refined/parts')/s/'raw'/str(k)
 x=j(f.with_suffix('.json'));n=x['vertices']
 with f.with_suffix('.bin').open('rb')as g:
  a=np.fromfile(g,'<f8',3*n).reshape(-1,3);t=np.fromfile(g,'<u4').reshape(-1,3)
 return x,a,t
def edges(x,v,t):
 pts=v.astype('<f4');key=pts.view('V12').ravel()
 codes={};keys=[]
 for i,p in enumerate(key):
  data=bytes(p);a=codes.setdefault(data,i);keys.append(a)
 faces=np.repeat(np.arange(len(x['spans'])),[i[1]for i in x['spans']])
 at=collections.defaultdict(list)
 for fi,(a,b,c)in zip(faces,np.array(keys)[t].tolist()):
  for i,j in ((a,b),(b,c),(c,a)):
   if i==j:continue
   if at[j,i]:at[j,i].pop()
   else:at[i,j].append(int(fi))
 return [(i,j,fi)for (i,j),ls in at.items()for fi in ls]
def loops(e):
 pending=set(range(len(e)));out=[]
 while pending:
  a=pending.pop();chain=[e[a]]
  while chain[-1][1]!=chain[0][0]:
   ns=[i for i in pending if e[i][0]==chain[-1][1]]
   if len(ns)!=1:break
   a=ns[0];pending.remove(a);chain.append(e[a])
  out.append(chain)
 return out
def run(slug):
 rows=[json.loads(l)for l in (cache/(slug+'-wires.jsonl')).read_text().splitlines()]
 summary=[]
 for k in dict.fromkeys(x['k']for x in rows):
  x,v,t=read(slug,k);e=edges(x,v,t);ls=loops(e)
  parts=[dict(points=[i[0]for i in l],end=l[-1][1],adjacent=[i[2]for i in l])for l in ls]
  summary.append(dict(k=k,loops=parts))
 (cache/(slug+'-loops.json')).write_text(json.dumps(summary))
if __name__=='__main__':run(sys.argv[1])
