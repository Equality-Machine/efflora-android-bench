#!/usr/bin/env python3
"""Run unmodified upstream checks; only used for author-side baseline health."""
import argparse
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import time

p = argparse.ArgumentParser()
p.add_argument('--offline', action='store_true')
p.add_argument('--out', type=Path, default=Path('/opt/bench/preflight'))
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
root = Path('/workspace/testbed')
common = ['--console=plain', '--no-daemon', '--no-watch-fs', '--no-configuration-cache', '--max-workers=2', '--no-parallel',
          '-Dorg.gradle.jvmargs=-Xmx6g -Xms256m -XX:MaxMetaspaceSize=1g -Dcom.android.tools.r8.threadCount=1 -XX:+UnlockExperimentalVMOptions -XX:hashCode=3',
          '-Pkotlin.compiler.execution.strategy=in-process', '-I', '/opt/signal-authoring/baseline.init.gradle', '-I', '/opt/signal-authoring/rerun-tests.init.gradle']
if args.offline:
    common.append('--offline')
commands = [
    ('assemble', [':Signal-Android:assemblePlayProdDebug']),
    ('app-tests', [':Signal-Android:testPlayProdDebugUnitTest', '--tests', 'org.thoughtcrime.securesms.conversation.drafts.*',
                   '--tests', 'org.thoughtcrime.securesms.search.SearchRepositoryTest',
                   '--tests', 'org.thoughtcrime.securesms.contacts.paged.*',
                   '--tests', 'org.thoughtcrime.securesms.conversationlist.*']),
    ('media-tests', [':feature:media-send:testDebugUnitTest', '--tests', 'org.signal.mediasend.MediaSendFlowViewModelMultiCaptureTest',
                     '--tests', 'org.signal.mediasend.MediaValidatorTest', '--tests', 'org.signal.mediasend.screens.edit.MediaEditViewModelTest',
                     '--tests', 'org.signal.mediasend.screens.edit.MediaEditStateTest']),
    ('dependencies', [':Signal-Android:benchResolvedDependencies', ':feature:media-send:benchResolvedDependencies'])
]
results = []
for name, task_args in commands:
    command = ['python3', '/opt/signal-authoring/network-run.py', 'run', './gradlew', *task_args, *common]
    print(json.dumps({'step': name, 'command': command}), flush=True)
    started = time.monotonic()
    with (args.out / (name + '.log')).open('w') as log:
        proc = subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            log.write(line)
            log.flush()
            print(line, end='', flush=True)
        code = proc.wait()
    results.append({'name': name, 'command': command, 'exit_code': code, 'seconds': time.monotonic()-started,
                    'max_rss_kib_children': resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss})
    (args.out / 'commands.json').write_text(json.dumps(results, indent=2)+'\n')
    if code:
        raise SystemExit(code)

target = args.out / 'junit'
target.mkdir(exist_ok=True)
for module in ['app', 'feature/media-send']:
    for source in (root / module / 'build/test-results').rglob('TEST-*.xml'):
        shutil.copy2(source, target / (module.replace('/', '_')+'__'+source.name))
print('Author baseline health commands completed; this is not migration validation.', flush=True)
