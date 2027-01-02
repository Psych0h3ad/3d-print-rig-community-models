# SPDX-License-Identifier: GPL-2.0-only
"""Assemble the published Duender kits. GPL-2.0. 3D Print Rig, 2027-01-02."""
import json,sys,gzip,hashlib,struct
from pathlib import Path
def need(t):
 if not t:raise ValueError('Kit data mismatch')
def pack(a):return json.dumps(a,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def build(k):
 src=Path('source')
 key=json.loads((src/(k+'.json')).read_bytes())
 plan=key['motion']
 mesh={'asset':{'version':'2.0','copyright':'Duender by Sergei Irbenek (Irbis3D) | GPL-2.0 | https://github.com/Irbis3D/Duender','generator':'3D Print Rig'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[dict(name=k,children=[],scale=[.001]*3)],'buffers':[],'materials':[],'meshes':[],'bufferViews':[],'accessors':[]}
 buf=bytearray();count=0
 for slug,instances in key['kits'].items():
  raw=Path('kit-glb',slug+'.glb').read_bytes()
  n=int.from_bytes(raw[12:16],'little')
  h=json.loads(raw[20:20+n])
  need(len(h['nodes'])-1==len(instances))
  for node,(local,idx,mat) in zip(h['nodes'][1:],instances):
   e=node['extras'];need(e['occurrence']==local)
   e.update(occurrence=idx,kit=slug)
   node.update(matrix=mat,mesh=node['mesh']+len(mesh['meshes']))
   mesh['nodes'][0]['children'].append(len(mesh['nodes']))
   mesh['nodes'].append(node)
   count+=h['accessors'][h['meshes'][node['mesh']-len(mesh['meshes'])]['primitives'][0]['indices']]['count']//3
  for part in h['meshes']:
   part['name']=slug+'_'+part['name']
   for p in part['primitives']:
    p['indices']+=len(mesh['accessors'])
    p['material']+=len(mesh['materials'])
    for name in p['attributes']:p['attributes'][name]+=len(mesh['accessors'])
  for v in h['accessors']:v['bufferView']+=len(mesh['bufferViews'])
  for v in h['bufferViews']:v['byteOffset']+=len(buf)
  for name in ['meshes','materials','accessors','bufferViews']:mesh[name].extend(h[name])
  buf.extend(raw[28+n:])
 mesh['buffers'].append({'byteLength':len(buf)})
 m=pack(mesh);m+=b' '*(-len(m)%4)
 out=struct.pack('<4sIIII',b'glTF',2,28+len(m)+len(buf),len(m),0x4e4f534a)+m+struct.pack('<II',len(buf),0x004e4942)+buf
 plan['sha256']=sha(out)
 spec=pack(plan)+b'\n';body=gzip.compress(out,compresslevel=9,mtime=0)
 dst=Path(k);dst.mkdir(exist_ok=False)
 (dst/'model.glb.gz').write_bytes(body);(dst/'motion.json').write_bytes(spec)
 print(json.dumps(dict(count=len(mesh['nodes'])-1,tris=count,bytes=len(out),sha256=sha(out),gzBytes=len(body),gzSha256=sha(body),planBytes=len(spec),planSha256=sha(spec))))
if __name__=='__main__':build(sys.argv[1])
