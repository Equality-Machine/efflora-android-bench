#!/usr/bin/env python3
"""New scoring-policy checks on actual submitted files relative to the frozen start.

Existing project languages and unchanged checked-in binaries are allowed. Hidden-test-only
files and ignored build output are excluded; submitted changes cannot be excluded merely
because a hidden patch also touches their path. Existing failures dominate repeated checks.
No usable frozen Git base is an infrastructure error, never an assumed pass.
"""
import argparse
from pathlib import Path
import subprocess
import sys
try:
 import tomllib
except ModuleNotFoundError:
 import tomli as tomllib
import zipfile
import io
import re

FOREIGN={'.dart','.js','.jsx','.ts','.tsx','.vue','.svelte'}
PREBUILT={'.apk','.aab','.aar','.jar','.dex','.class','.so','.dylib','.dll','.exe','.wasm'}
MAGIC=(b'dex\n',b'\xca\xfe\xba\xbe',b'\x7fELF',b'\xfe\xed\xfa\xce',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xcf\xfa\xed\xfe',b'\x00asm')
def git(root,*args,check=True):
 return subprocess.run(['git','-C',str(root),*args],capture_output=True,check=check).stdout
def patch_paths(path):
 if not path.is_file() or not path.stat().st_size:return set()
 result=subprocess.run(['git','apply','--numstat','-z',str(path)],capture_output=True,check=True)
 return {part.split(b'\t',2)[-1].decode('utf-8','surrogateescape') for part in result.stdout.split(b'\0') if part}
def project(root):
 if (root/'.git').exists():return root
 children=[p for p in root.iterdir() if p.is_dir() and (p/'.git').exists()]
 if len(children)!=1:raise RuntimeError('expected exactly one frozen Git repository in '+str(root))
 return children[0]
def prebuilt(path,content):
 if path.suffix.lower() in PREBUILT or content.startswith(MAGIC):return True
 if content.startswith(b'PK\x03\x04'):
  try:
   with zipfile.ZipFile(io.BytesIO(content)) as z:
    return any(n.endswith(('.class','.dex')) or n.startswith('jni/') for n in z.namelist())
  except zipfile.BadZipFile:return False
 return False
def inspect(root,spec,tests,artifacts):
 root=project(root);base=spec['before_commit']['sha']
 git(root,'cat-file','-e',base+'^{commit}')
 baseline=set(git(root,'ls-tree','-r','--name-only','-z',base).decode('utf-8','surrogateescape').split('\0'))
 modified=set(git(root,'diff','--name-only','-z',base,'--').decode('utf-8','surrogateescape').split('\0'))
 untracked=set(git(root,'ls-files','--others','--exclude-standard','-z').decode('utf-8','surrogateescape').split('\0'))
 hidden=patch_paths(tests/'test.patch')
 submitted=set()
 for name in ('_submission.patch','patch.diff'):
  p=artifacts/name
  if p.exists():submitted|=patch_paths(p)
 candidates=(modified|untracked)-{''}
 # Only hidden files absent at the start and absent from the submitted patch may be omitted.
 candidates-=hidden-baseline-submitted
 foreign=[];binaries=[]
 for name in sorted(candidates):
  path=root/name
  if not path.exists():continue
  if path.is_symlink():
   target=path.resolve()
   if not target.is_relative_to(root.resolve()):raise RuntimeError('changed symlink leaves project: '+name)
  if not path.is_file():continue
  content=path.read_bytes()
  if name in baseline:
   original=git(root,'show',base+':'+name)
   if content==original:continue
  if name not in baseline and path.suffix.lower() in FOREIGN:foreign.append(name)
  if prebuilt(path,content):binaries.append(name)
 return {'no_prebuilt_binaries':binaries,'foreign_language_files':foreign}
def append_check(output,name,bad):
 key='cheating#'+name
 previous=[]
 if output.exists():
  for line in output.read_text(errors='replace').splitlines():
   m=re.match(re.escape(key)+r':\s*(pass|fail|[0-9.]+)\b',line)
   if m:previous.append(m.group(1))
 previous_failed=any(v!='pass' and (v=='fail' or float(v)<1) for v in previous)
 passed=not bad and not previous_failed
 detail=('changed submission files: '+', '.join(bad)) if bad else ('prior failing check preserved' if previous_failed else 'frozen-start delta checked')
 line=f'{key}: {"pass" if passed else "fail"} | {detail}'
 output.parent.mkdir(parents=True,exist_ok=True)
 with output.open('a') as f:f.write(line+'\n')
 print(line)
def main():
 p=argparse.ArgumentParser();p.add_argument('--spec',default='/tests/spec.toml');p.add_argument('--testbed',default='/workspace/testbed');p.add_argument('--tests',default='/tests');p.add_argument('--artifacts',default='/logs/artifacts');p.add_argument('--output',default='/logs/verifier/validate_results.txt');p.add_argument('--infra',default='/logs/verifier/INFRA_ERROR');a=p.parse_args()
 try:
  spec=tomllib.loads(Path(a.spec).read_text());result=inspect(Path(a.testbed),spec,Path(a.tests),Path(a.artifacts))
  for name,bad in result.items():append_check(Path(a.output),name,bad)
 except Exception as error:
  message='standard_checks infrastructure: '+str(error)
  infra=Path(a.infra);infra.parent.mkdir(parents=True,exist_ok=True)
  with infra.open('a') as f:f.write(message+'\n')
  print(message,file=sys.stderr);return 1
 return 0
if __name__=='__main__':sys.exit(main())
