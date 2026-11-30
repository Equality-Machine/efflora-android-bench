#!/usr/bin/env python3
"""Warm original instrumentation dependencies and collect public compiled signatures."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

root = Path('/workspace/testbed')
out = Path('/opt/bench/preflight/device-preparation')
out.mkdir(parents=True, exist_ok=True)
common = ['--offline', '--console=plain', '--no-daemon', '--no-watch-fs', '--no-configuration-cache',
          '--max-workers=2', '--no-parallel',
          '-Dorg.gradle.jvmargs=-Xmx6g -Xms256m -XX:MaxMetaspaceSize=1g -Dcom.android.tools.r8.threadCount=1 -XX:+UnlockExperimentalVMOptions -XX:hashCode=3',
          '-Pkotlin.compiler.execution.strategy=in-process',
          '-I', '/opt/signal-authoring/baseline.init.gradle',
          '-I', '/opt/signal-authoring/rerun-tests.init.gradle']
results = []
for name, tasks in [
    ('original-view-once-tests', [':feature:media-send:testDebugUnitTest', '--tests',
                                  'org.signal.mediasend.MediaSendFlowViewModelViewOnceTest']),
    ('original-instrumentation-assemble', [':Signal-Android:assemblePlayProdDebugAndroidTest']),
    ('strict-runtime-dependencies', [':Signal-Android:benchStrictRuntimeDependencies',
                                    ':feature:media-send:benchStrictRuntimeDependencies',
                                    '-I', '/opt/signal-authoring/strict-dependencies.init.gradle'])
]:
    command = ['python3', '/opt/signal-authoring/network-run.py', 'run', './gradlew', *tasks, *common]
    started = time.monotonic()
    with (out / (name + '.log')).open('w') as log:
        proc = subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            log.write(line)
            log.flush()
            print(line, end='', flush=True)
        code = proc.wait()
    results.append({'name': name, 'command': command, 'exit_code': code,
                    'seconds': time.monotonic() - started})
    (out / 'commands.json').write_text(json.dumps(results, indent=2) + '\n')
    if code:
        raise SystemExit(code)

junit = out / 'junit'
junit.mkdir(exist_ok=True)
for source in (root / 'feature/media-send/build/test-results').rglob('TEST-*.xml'):
    shutil.copy2(source, junit / source.name)

classes = {
    'app': [
        'org.thoughtcrime.securesms.conversation.drafts.DraftRepository',
        'org.thoughtcrime.securesms.conversation.drafts.DraftViewModel',
        'org.thoughtcrime.securesms.conversation.drafts.DraftState',
        'org.thoughtcrime.securesms.database.DraftTable',
        'org.thoughtcrime.securesms.database.ThreadTable',
        'org.thoughtcrime.securesms.conversation.ConversationSearchViewModel',
        'org.thoughtcrime.securesms.search.SearchRepository',
        'org.thoughtcrime.securesms.contacts.paged.ContactSearchViewModel',
        'org.thoughtcrime.securesms.contacts.paged.ContactSearchPagedDataSource',
        'org.thoughtcrime.securesms.mediasend.v2.MediaSelectionRepository',
        'org.thoughtcrime.securesms.mediasend.v3.MediaSendV3Repository',
        'org.thoughtcrime.securesms.mediasend.MediaUploadRepository',
        'org.thoughtcrime.securesms.conversationlist.ConversationListViewModel',
        'org.thoughtcrime.securesms.conversationlist.ConversationListDataSource',
        'org.thoughtcrime.securesms.conversationlist.ConversationListAdapter'
    ],
    'feature/media-send': [
        'org.signal.mediasend.MediaSendFlowViewModel',
        'org.signal.mediasend.preupload.PreUploadController'
    ]
}
records = {}
for module, names in classes.items():
    build = root / module / 'build'
    for name in names:
        suffix = name.replace('.', '/') + '.class'
        files = [p for p in build.rglob(name.rsplit('.', 1)[1] + '.class')
                 if str(p).endswith(suffix) and 'test' not in str(p.relative_to(build)).lower()]
        if not files:
            raise RuntimeError(f'Original compiled public signature missing: {name}')
        variants = {}
        for compiled in files:
            digest = hashlib.sha256(compiled.read_bytes()).hexdigest()
            if digest not in variants:
                variants[digest] = {
                    'class_sha256': digest, 'compiled_paths': [],
                    'javap_public': subprocess.check_output(['javap', '-public', str(compiled)], text=True)
                }
            variants[digest]['compiled_paths'].append(str(compiled.relative_to(root)))
        records[name] = {
            'module': module, 'variants': list(variants.values())
        }
(out / 'critical-public-signatures.json').write_text(json.dumps(records, indent=2) + '\n')
print('Original instrumentation APK assembled and external runtime artifacts resolved; no device run is claimed.', flush=True)
