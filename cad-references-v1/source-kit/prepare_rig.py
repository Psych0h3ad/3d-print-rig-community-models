"""Append stable part keys and emit a fixed-pose assembly manifest and profile."""
from common import source as source_record, expected, verify
from pathlib import Path
import json,sys,struct,shutil,hashlib
if not __debug__ or sys.flags.optimize:raise RuntimeError()
def need(ok,txt):
 if not ok:raise ValueError(txt)
def h(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def j(p):return json.loads(p.read_bytes())
def save(p,d):
 with p.open('x',encoding='utf8')as f:json.dump(d,f,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def read(f):
 magic,v,sz,n,t=struct.unpack('<4sIII4s',f.read(20))
 need(magic==b'glTF'and v==2 and sz==Path(f.name).stat().st_size and n%4==0 and t==b'JSON','glb')
 return json.loads(f.read(n))
slug=sys.argv[1]
root=Path('community')/slug;root.mkdir(parents=True)
src=Path('preview')/(slug+'.glb');dest=root/'model.glb'
m=j(Path('final/parts')/slug/'oriented.json')
need(m['sha256']==h(src),'oriented order')
ref=source_record(slug)
source=dict(repository='https://github.com/'+ref['repository'],revision=ref['commit'],path=ref['cad']['path'],source_step_sha256=ref['sha256'],archive_sha256=ref['cad']['sha256'],license_file_sha256=ref['license']['sha256'])
mid='reference_'+slug
parts=[]
with src.open('rb')as f:
 doc=read(f);n=len(doc['nodes'])-1
 need(n==m['parts']and doc['asset']['extras']['source_sha256']==ref['sha256'],'identity')
 for i,node in enumerate(doc['nodes'][:-1]):
  extras=node['extras'];k=str(i+1);mesh=doc['meshes'][node['mesh']];step=extras['stepId']
  need(step==mesh['extras']['stepId'],'key')
  node['extras']['part_key']=k
  parts.append(dict(key=k,name=node['name'],source_label=extras['sourceLabel'],group='fixed',source=dict(step_id=step,assembly_path=extras['occurrence'],source_ordinal=i+1),mesh=node['mesh'],mesh_name=mesh['name'],native_matrix_mm=node['matrix']))
 meta=json.dumps(doc,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode();meta+=b' '*(-len(meta)%4)
 with dest.open('xb')as g:
  g.write(struct.pack('<4sIII4s',b'glTF',2,20+len(meta)+src.stat().st_size-f.tell(),len(meta),b'JSON'));g.write(meta);shutil.copyfileobj(f,g,524288)
with src.open('rb')as f,dest.open('rb')as g:
 orig=read(f);new=read(g)
 for i,rec in enumerate(parts):
  need(new['nodes'][i]['extras'].pop('part_key')==rec['key'],'key')
 need(new==orig and hashlib.file_digest(f,'sha256').digest()==hashlib.file_digest(g,'sha256').digest(),'changed')
manifest=dict(machine_id=mid,source=source,parts=parts,native_leaf_count=n,reference_leaves=[],review=m['preview'])
basis=[[int(abs(x)==i)*(1 if x>0 else -1) for i in (1,2,3)]for x in m['axes']]
profile=dict(machine_id=mid,source=source,label=m['label'],motion_preview=False,axes={},motions={'fixed':[0,0,0]},origin_mm=[0]*3,basis=basis,configurations=dict(stock=dict(label='Original')),preview_only=True)
save(root/'assembly_manifest.json',manifest);save(root/'machine_profile.json',profile)
for name, pin in expected(slug)['files'].items():
 verify(root / name, pin)
print(mid, n, 'parts')
