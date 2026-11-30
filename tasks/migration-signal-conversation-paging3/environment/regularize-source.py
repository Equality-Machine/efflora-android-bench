"""Mechanical source-only preparation; no migration implementation or tests."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tarfile
root=Path('/workspace/testbed')
if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!='abf47a7183849d73d706520eeecea01381327895':raise RuntimeError('Unexpected original image source')
for child in root.iterdir():
 if child.is_dir() and not child.is_symlink():shutil.rmtree(child)
 else:child.unlink()
shutil.copytree('/opt/bench/baseline.git',root/'.git')
subprocess.run(['git','-C',str(root),'reset','--hard','abf47a7183849d73d706520eeecea01381327895'],check=True)
shutil.rmtree(root/'.git')
changes=[]
for name,target_name in [('wire-handler/gradle','../gradle'),('wire-handler/gradlew','../gradlew'),('wire-handler/gradlew.bat','../gradlew.bat')]:
 p=root/name
 if not p.is_symlink() or os.readlink(p)!=target_name:raise RuntimeError('Unexpected original tooling link '+name)
 target=p.resolve(strict=True)
 if not target.is_relative_to(root):raise RuntimeError('Tooling link escapes trusted tree')
 p.unlink()
 if target.is_dir():shutil.copytree(target,p)
 else:shutil.copy2(target,p)
 changes.append({'path':name,'previous_target':target_name})
subprocess.run(['git','init','-q','-b','main',str(root)],check=True)
subprocess.run(['git','-C',str(root),'config','user.name','bench'],check=True)
subprocess.run(['git','-C',str(root),'config','user.email','bench@example.com'],check=True)
subprocess.run(['git','-C',str(root),'add','-A','-f'],check=True)
env={**os.environ,'GIT_AUTHOR_DATE':'2026-10-18T00:00:00Z','GIT_COMMITTER_DATE':'2026-10-18T00:00:00Z'}
subprocess.run(['git','-C',str(root),'commit','-qm','Prepare Signal source with regularized tooling links'],env=env,check=True)
head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
tree=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD^{tree}'],text=True).strip()
if head!='e28a6c3cc88329be8fc86c8dc107d9a06edbb7a8' or tree!='0b6686c6cfff03cfe7b28bdb64d62a77095210ac':raise RuntimeError('Prepared source differs from checked candidate '+head+' '+tree)
shutil.rmtree('/opt/bench/baseline.git');shutil.copytree(root/'.git','/opt/bench/baseline.git')
with open('/opt/bench/state-a.tar.gz','wb') as output:
 archive=subprocess.Popen(['git','-C',str(root),'archive','HEAD'],stdout=subprocess.PIPE)
 subprocess.run(['gzip','-n'],stdin=archive.stdout,stdout=output,check=True)
 archive.stdout.close()
 if archive.wait():raise RuntimeError('Source archive failed')
with (root/'.git/info/exclude').open('a') as f:f.write('\nbuild/\n.gradle/\n.kotlin/\nlocal.properties\n')
Path('/opt/bench/source-preparation-regularized.json').write_text(json.dumps({'before':'abf47a7183849d73d706520eeecea01381327895','commit':head,'tree':tree,'changes':changes,'scope':'Three tooling links materialized; production contents unchanged'},indent=2)+'\n')
print('Verified regularized source '+head+' '+tree,flush=True)
