#!/usr/bin/env python3
"""Record the exact incoming answer/source tree before trusted Git or hidden-test setup.

This writes evidence only; it never cleans, normalizes or changes a submitted file.
"""
from pathlib import Path
import argparse,hashlib,json,os,stat
EXCLUDED_DIRS={'.git','build','.gradle','.kotlin','.idea'}
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for data in iter(lambda:stream.read(1024*1024),b''):h.update(data)
 return h.hexdigest()
def snapshot(root):
 root=root.resolve();records=[]
 if not root.is_dir():raise ValueError('incoming source tree is absent: '+str(root))
 for folder,dirs,files in os.walk(root,followlinks=False):
  parent=Path(folder)
  links=[d for d in dirs if (parent/d).is_symlink()]
  dirs[:]=[d for d in dirs if d not in EXCLUDED_DIRS and d not in links]
  for name in sorted(files+links):
   path=parent/name
   if name=='local.properties' or name.endswith('.hprof') or name.startswith('hs_err_pid'):continue
   info=path.lstat();record={'path':str(path.relative_to(root)),'mode':stat.S_IMODE(info.st_mode)}
   if path.is_symlink():record.update(kind='symlink',target=os.readlink(path))
   elif path.is_file():record.update(kind='file',bytes=info.st_size,sha256=digest(path))
   else:record.update(kind='special')
   records.append(record)
 records.sort(key=lambda r:r['path'])
 if not records:raise ValueError('incoming source tree is empty; answer artifact was not replayed')
 tree=hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return {'schema_version':1,'stage':'incoming_answer_before_hidden_setup','source_root':str(root),'files':records,'entries':len(records),'tree_sha256':tree,'excludes':sorted(EXCLUDED_DIRS),'source_mutations_performed':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='/workspace/testbed');p.add_argument('--out',default='/logs/verifier/source-snapshot-manifest.json');a=p.parse_args()
 data=snapshot(Path(a.root));out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 print('incoming source evidence: '+str(data['entries'])+' entries; sha256='+data['tree_sha256'])
