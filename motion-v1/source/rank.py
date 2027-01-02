# SPDX-License-Identifier: GPL-2.0-only
from native_base import *
import re
def load(slug,num):
 base=Path('parts')/slug;data=json.loads((base/'assembly.json').read_bytes())
 job=data['batches'][num];s=Path(job['file']);raw=s.read_bytes();note("read",slug,num,job['entities'])
 need(hashlib.sha256(raw).hexdigest()==job['sha'],'input pin')
 wanted=set(job['bodies'])
 ranks={};count=0
 for count,match in enumerate(re.finditer(rb'(?m)^#(\d+)=',raw),1):
  k=int(match[1])
  if k in wanted:ranks[k]=count
 del raw
 reader=STEPControl_Reader()
 status=reader.ReadFile(str(s.resolve()))
 note('read status',status)
 need(status==IFSelect_RetDone,'file')
 n=reader.StepModel().NbEntities()
 note("entity count",n,count,job['entities'])
 need(n==count==job['entities'] and set(ranks)==wanted,'rank inventory')
 return reader,job,data,ranks
def transfer(reader,rank,key):
 note('body',key,'occ rank',rank)
 reader.ClearShapes()
 flag=reader.TransferOne(rank)
 num=reader.NbShapes()
 note('rank result',num,flag)
 need(num==1 and flag,('body transfer',rank,key))
 shape=reader.Shape(1)
 need(not shape.IsNull(),key)
 return shape
