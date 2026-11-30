#!/usr/bin/env python3
"""Collect actual build outputs without inventing baseline values."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

root = Path('/workspace/testbed')
out = Path('/opt/bench/preflight')
out.mkdir(parents=True, exist_ok=True)
metadata = root / 'app/build/outputs/apk/playProd/debug/output-metadata.json'
if not metadata.is_file():
    candidates = list((root / 'app/build/outputs/apk').rglob('output-metadata.json'))
    candidates = [x for x in candidates if 'playProd' in str(x) and 'debug' in str(x).lower()]
    if len(candidates) != 1:
        raise RuntimeError(f'Ambiguous PlayProdDebug metadata: {candidates}')
    metadata = candidates[0]
data = json.loads(metadata.read_text())
apks = []
for element in data['elements']:
    apk = metadata.parent / element['outputFile']
    if not apk.is_file():
        raise RuntimeError(f'Missing built APK: {apk}')
    dest = Path('/opt/bench/baseline-apks') / apk.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(apk, dest)
    with apk.open('rb') as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()
    apks.append({'path': str(dest), 'sha256': digest, 'bytes': apk.stat().st_size, 'filters': element.get('filters')})
    badging = subprocess.check_output(['/opt/android-sdk/build-tools/36.0.0/aapt', 'dump', 'badging', str(apk)], text=True)
    (out / ('badging-'+apk.stem+'.txt')).write_text(badging)
(out / 'apk-metadata.json').write_text(json.dumps({'metadata': data, 'apks': apks}, indent=2)+'\n')

classes = ['org.thoughtcrime.securesms.conversation.drafts.DraftRepository',
           'org.thoughtcrime.securesms.conversation.drafts.DraftViewModel',
           'org.thoughtcrime.securesms.conversation.ConversationSearchViewModel',
           'org.thoughtcrime.securesms.conversationlist.ConversationListViewModel']
signatures = {}
for name in classes:
    files = list((root / 'app/build').rglob(name.rsplit('.',1)[1]+'.class'))
    files = [x for x in files if 'test' not in str(x.relative_to(root / 'app/build')).lower()]
    if not files:
        raise RuntimeError(f'Built signature class missing: {name}')
    classfile = sorted(files)[0]
    signatures[name] = subprocess.check_output(['javap','-public',str(classfile)], text=True)
(out / 'public-signatures.json').write_text(json.dumps(signatures, indent=2)+'\n')
identity = {'commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
            'tree': subprocess.check_output(['git','rev-parse','HEAD^{tree}'],cwd=root,text=True).strip(),
            'java_version': subprocess.check_output(['java','-version'],stderr=subprocess.STDOUT,text=True)}
(out / 'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
