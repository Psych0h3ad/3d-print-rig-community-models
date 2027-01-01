"""Project source-space data into glTF meters. Do not touch any child transform, drawing or buffer."""
import sys,hashlib,json,struct,shutil
from common import expected as output_pins
from pathlib import Path
import numpy as np
if not __debug__ or sys.flags.optimize:raise ValueError()
def need(ok,text):
 if not ok:raise RuntimeError(text)
s=sys.argv[1];folder=Path('final/parts')/s
g=Path('preview');g.mkdir(exist_ok=True)
src=Path('final/models')/(s+'.glb');target=g/src.name
def read(f):
 magic,v,sz,n,t=struct.unpack('<4sIII4s',f.read(20))
 need(magic==b'glTF'and v==2 and sz==Path(f.name).stat().st_size and n%4==0 and t==b'JSON','glb')
 return json.loads(f.read(n))
def check(p):return json.loads(p.read_bytes())
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def checked_pack(folder):
    data = check(folder / 'packed.json')
    row = data['row']
    need(row['id'] == s and row['sha256'] == (folder / 'matched.sha256').read_text(), 'part mapping')
    need((folder / 'bounds.json').is_file(), 'missing mesh bounds')
    return data


base = Path('refined/parts') / s
original = checked_pack(base)
updated = checked_pack(folder)
index = updated['row']
need(sha(src) == index['sha256'] == output_pins(s)['flat_glb_sha256'], 'packed GLB digest')
rings = check(base / 'ring-check.json')
selection = check(base / 'display.json')
count = sum(len(indices) for indices in selection['alternate'].values())
boundary = sum(len(indices) for indices in check(folder / 'filled.json').values())
need(original['missing'] == updated['missing'] + boundary, 'missing span count')
need(rings['rings'] == rings['negative'], 'ring seam check')
need(original['meshes'] == updated['meshes'] and
     original['sourceFaces'] == updated['sourceFaces'], 'topology inventory')
# Preserve the exact public serialization order of the aggregate mesh counts.
index['preview'] = dict(rings=rings['rings'], remeshed=count, missing=updated['missing'],
                        degenerate=sum(updated['degenerate'].values()),
                        sourceFaces=original['sourceFaces'], bodies=original['meshes'],
                        boundaryFaces=boundary)
with src.open('rb')as f:
 doc=read(f);offset=f.tell()
 # Rows are unit directions of right, up, front in original CAD space
 r,u,a={'salad180':(-2,3,-1),'tri120':(1,3,-2),'legacy':(-3,2,1),'velta':(1,3,-2),'tridex':(1,3,-2)}[s]
 rot=np.stack([np.eye(3)[abs(d)-1]*np.sign(d)for d in (r,u,a)])
 need(np.linalg.det(rot)==1,'handedness')
 matrix=np.eye(4);matrix[:3,:3]=rot*.001
 old=doc['scenes'][0]['nodes'];n=len(doc['nodes'])
 need(old==list(range(n)),'rows')
 doc['nodes'].append(dict(name=index['label'],children=old,matrix=matrix.T.ravel().tolist()))
 doc['scenes'][0]['nodes']=[n]
 doc['asset']['extras'].update(units='meter',up='Y',sourceUnits='millimeter',sourceRightUpFront=[r,u,a],sourceFrameParent=n,sourceBuffer=sha(src),meshReview=index['preview'])
 meta=json.dumps(doc,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode('utf8');meta+=b' '*(-len(meta)%4)
 with target.open('xb')as out:
  out.write(struct.pack('<4sIII4s',b'glTF',2,20+len(meta)+src.stat().st_size-offset,len(meta),b'JSON'))
  out.write(meta);shutil.copyfileobj(f,out,512*1024)
with src.open('rb')as f,target.open('rb')as t:
 x=read(f);y=read(t)
 root=y['nodes'].pop();ids=y['scenes'][0]['nodes']
 need(ids==[n]and root['children']==old,'order');y['scenes'][0]['nodes']=root['children']
 ext=y['asset']['extras'];y['asset']['extras']=x['asset']['extras']
 need(x==y and all(ext[k]==x['asset']['extras'][k]for k in ('source','revision','source_sha256')),'other json')
 binary=hashlib.file_digest(f,'sha256').hexdigest()
 need(binary==hashlib.file_digest(t,'sha256').hexdigest(),'old binary')
 m=np.array(root['matrix']).reshape(4,4).T
 need(np.array_equal(m,matrix),'frame')
 sizes=check(folder/'bounds.json')['size']
 expected=np.abs(rot)@sizes
 need(np.array_equal(np.cross(rot[0],rot[1]),rot[2]),'source axes')
 index.update(originalReference=index['sha256'],sha256=sha(target),bytes=target.stat().st_size,dimensionsMM=[expected[0],expected[2],expected[1]],axes=[r,u,a])
 print(s,index['dimensionsMM'],n,flush=True)
 (folder/'oriented.json').write_text(json.dumps(index, ensure_ascii=False, allow_nan=False),'utf8')
