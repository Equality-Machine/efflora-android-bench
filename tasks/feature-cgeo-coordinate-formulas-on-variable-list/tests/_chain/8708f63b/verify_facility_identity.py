#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess
c=json.loads(Path('/tests/facility-inheritance.json').read_text())
result=subprocess.run(['git','--git-dir=/opt/bench/baseline.git','rev-parse','HEAD'],capture_output=True,text=True)
assert result.returncode==0,('trusted baseline Git unreadable',result.stderr)
head=result.stdout.strip();assert head==c['development_git_head'],(head,c['development_git_head'])
if c['cache_protocol']=='root_gradle_with_frozen_mirror':
 assert Path('/root/.gradle/caches/modules-2').is_dir(),'original /root Gradle module cache missing'
 mirror=Path('/root/.gradle/init.d/mirrors.gradle');frozen=Path('/opt/bench/mirrors.init.gradle')
 assert mirror.is_file() and frozen.is_file() and mirror.read_bytes()==frozen.read_bytes(),'original frozen mirror init differs'
else:
 assert c['cache_protocol']=='private_opt_gradle_snapshot'
 assert Path('/opt/bench/gradle-home/caches/modules-2').is_dir(),'original grader-only Gradle snapshot missing'
assert Path('/opt/bench-visual-sdk/emulator/emulator').is_file(),'trusted SDK emulator missing'
assert Path('/opt/bench-visual-sdk/platform-tools/adb').is_file(),'trusted SDK adb missing'
assert Path('/opt/bench-visual-avds/bench_visual.avd/config.ini').is_file(),'trusted SDK AVD missing'
root=Path('/workspace/testbed');assert root.is_dir() and not any(root.iterdir()),'answer replay directory must be empty'
if c.get('raw_commit'):
 raw=c['raw_commit'].encode();actual=hashlib.sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert actual==c['before_sha']
else:assert head==c['before_sha']
Path('/opt/bench/verified-facility-identity.json').write_text(json.dumps({'development_git_head':head,'before_sha':c['before_sha'],'empty_answer_directory':True,'original_cache_protocol_verified':c['cache_protocol'],'inheritance':c},indent=2)+'\n')
