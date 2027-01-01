"""Rebuild the 52 Velta, Salad Fork and Tri-Zero patches from native trims and adjacent mesh edges."""
import os
if not __debug__ or os.environ.get("CAD_BUILD_WORKER") != "1":
    raise RuntimeError("Use build.py")
from common import patch_list
from loops import *
import shapely
def need(ok,label):
 if not ok:raise ValueError(label)
def face_loops(slug,q,x,v,t):
 k=q['k'];fi=q['fi']
 if slug=='velta' and k!=13944:
  key={bytes(p):i for i,p in reversed(list(enumerate(v.astype('<f4').view('V12').ravel())))}
  wire=q['wires'][0];seq=[]
  for wi,e in enumerate(wire):
   start=key[np.array(wire[(wi+1)%len(wire)]['start'],'<f4').tobytes()]
   end=key[np.array(e['start'],'<f4').tobytes()]
   cand=[(a,b) for a,b,f in edges(x,v,t)if f in e['mates']]
   a=start;path=[]
   while a!=end:
    ns=[b for i,b in cand if i==a]
    need(len(ns)==1 and a not in path,'trim chain')
    path.append(a);a=ns[0]
   seq=path+seq
  need(len(set(seq))==len(seq),'branch')
  return [seq]
 found=[];mates=set(i for e in q['wires'][0]for i in e['mates'])
 for a in next(w for w in j(cache/(slug+'-loops.json'))if w['k']==k)['loops']:
  if a['points'][0]==a['end']and set(a['adjacent'])<=mates:found.append(a)
 need({i for a in found for i in a['adjacent']}==mates,'boundary')
 need(len(found)==(2 if k in (21579, 13944) else 1),'loop count')
 return [row['points'] for row in found]
def tessellate(slug,q):
 k=q['k'];fi=q['fi']
 x,v,t=read(slug,k)
 loops0=face_loops(slug,q,x,v,t)
 order=sum(loops0,[]);pts=v[order];offset=pts.mean(0)
 if k==13944:
  z=next(c for c in map(json.loads,(Path('parts')/slug/'cones.jsonl').read_text().splitlines())if c['key']==k and c['index']==fi)
  uv=(pts-np.array(z['origin']))@np.array([z['x'],z['y']]).T
 else:uv=(pts-offset)@np.linalg.svd(pts-offset,full_matrices=False)[2][:2].T
 refs={tuple(p):i for i,p in enumerate(uv)}
 need(len(refs)==len(pts),'duplicate')
 loops=[];boundary=set();idx=0
 for ring in loops0:
  loops.append(uv[idx:idx+len(ring)])
  for a in range(len(ring)):boundary.add((idx+(a+1)%len(ring),idx+a))
  idx+=len(ring)
 loops.sort(key=lambda l:abs(shapely.Polygon(l).area),reverse=True)
 poly=shapely.Polygon(loops[0],loops[1:])
 need(poly.is_valid and poly.area>0,'projection')
 print('constrained',k,fi,len(uv),poly.area,flush=True)
 tris=shapely.constrained_delaunay_triangles(poly)
 ids=np.array([[refs[p]for p in list(g.exterior.coords)[:-1]]for g in tris.geoms])
 need(abs(tris.area-poly.area)<1e-10*poly.area and len(ids)==len(pts)+2*len(loops)-4,'bad area')
 def exterior(ids):
  seen=collections.Counter((a,b)for row in ids.tolist()for a,b in zip(row,row[1:]+row[:1]))
  need(all(n==1 for n in seen.values()),'duplicate chord')
  return set((a,b)for a,b in seen if (b,a)not in seen)
 if exterior(ids)!=boundary:ids=ids[:,::-1].copy()
 need(exterior(ids)==boundary,'winding')
 for p in (pts,pts.astype('<f4').astype(float)):
  xyz=p[ids];norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
  need(np.all(np.linalg.norm(norm,axis=1)>0),'zero area')
 with (cache/f'{slug}-{k}-{fi}.npz').open('xb') as out:np.savez(out,v=pts,t=ids)
 print('display mesh',k,fi,len(pts),len(ids),flush=True)

def main():
    slug = sys.argv[1]
    need(slug in ("velta", "salad180", "tri120"), "Unexpected input")
    wanted = set(patch_list(slug))
    for line in (cache / (slug + "-wires.jsonl")).read_text().splitlines():
        q = json.loads(line)
        # The fixed-pose mesh retains one empty native span in this body.
        if (slug, q["k"], q["fi"]) == ("tri120", 47, 112):
            continue
        name = f"{slug}-{q['k']}-{q['fi']}.npz"
        need(name in wanted, "Unexpected wire")
        tessellate(slug, q)
        wanted.remove(name)
    need(not wanted, "Incomplete patch set")


if __name__ == "__main__":
    main()
