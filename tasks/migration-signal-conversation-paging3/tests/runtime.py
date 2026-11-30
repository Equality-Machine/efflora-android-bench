#!/usr/bin/env python3
"""Trusted offline build/test orchestration; official verifier remains unchanged."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import signal
import shutil
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET

ROOT = Path('/workspace/testbed')
TESTS = Path('/tests')
LOGS = Path('/logs/verifier')


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


def events(text):
    bundle, result, last = {}, [], None
    for line in text.splitlines():
        if line.startswith('INSTRUMENTATION_STATUS: '):
            key, sep, value = line[24:].partition('=')
            if sep:
                bundle[key], last = value, key
        elif line.startswith('INSTRUMENTATION_STATUS_CODE: '):
            result.append(bundle | {'status_code': int(line.rsplit(': ', 1)[1])})
            bundle, last = {}, None
        elif last is not None and not line.startswith('INSTRUMENTATION_'):
            bundle[last] += '\n' + line
    return result


def command(argv, log, timeout=5400):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('w') as output:
        process = subprocess.Popen(argv, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=15)
            raise RuntimeError('INFRA_ERROR: owned trusted command exceeded bounded runtime; raw evidence retained')
    print(log.read_text(errors='replace'), end='', flush=True)
    return code


def flags():
    return ['--offline', '--console=plain', '--no-daemon', '--no-watch-fs', '--no-configuration-cache', '--max-workers=2', '--no-parallel', '-Pkotlin.compiler.execution.strategy=in-process', '-Dorg.gradle.jvmargs=-Xmx6g -Xms256m -XX:MaxMetaspaceSize=1g -Dcom.android.tools.r8.threadCount=1 -XX:+UnlockExperimentalVMOptions -XX:hashCode=3', '-I', '/opt/signal-authoring/baseline.init.gradle', '-I', '/tests/rerun-tests.init.gradle', '-I', '/tests/native-capture.init.gradle', '-I', '/tests/environment-evidence.init.gradle']


def clear_native_xml():
    for path in ROOT.glob('**/androidTest-results/connected'):
        if path.is_dir():
            shutil.rmtree(path)


def install_observation(config):
    hidden = json.loads((TESTS / 'trusted-test-files.json').read_text())
    for name, expected in hidden.items():
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('INFRA_ERROR: official trusted test restoration/application differs: ' + name)
    if config['kind'] == 'media':
        sources = ['app/src/main/java/org/thoughtcrime/securesms/sms/MessageSender.java', 'app/src/main/java/org/thoughtcrime/securesms/mediasend/MediaRepository.java', 'app/src/main/java/org/thoughtcrime/securesms/database/AttachmentTable.kt']
        before = {name: (ROOT / name).read_bytes() for name in sources}
        code = command([sys.executable, '/tests/install-media-boundaries.py', '--root', str(ROOT), '--out', str(LOGS / 'observation-overlay.json')], LOGS / 'observation-install.log', timeout=120)
        if code:
            raise RuntimeError('INFRA_ERROR: existing native media boundary needs neutral adaptation')
        import difflib
        delta = ''.join(''.join(difflib.unified_diff(raw.decode().splitlines(keepends=True), (ROOT / name).read_text().splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name)) for name, raw in before.items())
        (LOGS / 'trusted-observation-overlay.patch').write_text(delta)
        write(LOGS / 'trusted-observation-identity.json', {'scope': 'Exact observer hunks only; no behavior supplied', 'sha256': hashlib.sha256(delta.encode()).hexdigest(), 'files': [{'path': name, 'before_sha256': hashlib.sha256(raw).hexdigest(), 'after_sha256': hashlib.sha256((ROOT / name).read_bytes()).hexdigest()} for name, raw in before.items()]})
    elif config['kind'] == 'paging':
        patch = TESTS / 'trusted-native-observer.patch'
        if command(['git', 'apply', '--check', str(patch)], LOGS / 'observation-check.log', timeout=120) or command(['git', 'apply', str(patch)], LOGS / 'observation-install.log', timeout=120):
            raise RuntimeError('INFRA_ERROR: existing native SQLite observation needs neutral adaptation')
        write(LOGS / 'trusted-observation-identity.json', {'scope': 'Exact sealed native cursor observer patch only', 'sha256': hashlib.sha256(patch.read_bytes()).hexdigest()})


def gradle(config, mode, extra):
    safe = [value for value in extra if value != '--rerun-tasks' and not value.startswith('-Dorg.gradle.workers.max=')]
    if mode == 'build':
        first = ['./gradlew', ':Signal-Android:assemblePlayProdDebug', ':Signal-Android:benchTaskEnvironmentEvidence', *flags()]
        if command(first, LOGS / 'production-build.log'):
            return 1
        install_observation(config)
        # The trusted observer is in application sources. Repackage the app as
        # well as the test APK after installing it; a pre-overlay APK cannot
        # supply observation events. Preserve the separately built candidate.
        apk_before = []
        for path in sorted((ROOT / 'app/build/outputs/apk').rglob('*.apk')):
            if 'androidTest' not in path.parts:
                apk_before.append({'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size})
        write(LOGS / 'candidate-before-observation-apks.json', {'apks': apk_before, 'observer_installation_preceded_only_rebuild_not_this_apk': True})
        second = ['./gradlew', ':Signal-Android:assemblePlayProdDebug', ':Signal-Android:benchCaptureDevice', *flags()]
        code = command(second, LOGS / 'native-apk-build.log')
        if code:
            write(LOGS / 'infra-error-native-test-build.json', {'status': 'INFRA_ERROR', 'reason': 'Production built separately; trusted native test API/compilation requires diagnosis', 'exit_code': code})
        return code
    directory = LOGS / 'unit-runs' / ('run-' + str(uuid.uuid4()))
    directory.mkdir(parents=True)
    xml_root = ROOT / config['unit_xml']
    if xml_root.exists():
        shutil.rmtree(xml_root)
    clear_native_xml()
    argv = ['./gradlew', config['unit_task']]
    for selector in config['unit_classes']:
        argv += ['--tests', selector]
    argv += flags() + safe
    report = {'mode': 'unit', 'run_nonce': directory.name[4:], 'command': argv, 'started_unix_ns': time.time_ns(), 'fresh_xml_removed_before_execution': True, 'completed': False}
    write(directory / 'run-manifest.json', report)
    code = command(argv, directory / 'console.log')
    report.update(completed=True, exit_code=code, finished_unix_ns=time.time_ns(), xml=[])
    for path in sorted(xml_root.rglob('*.xml')):
        target = directory / 'junit' / path.relative_to(xml_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        report['xml'].append({'source': str(path), 'copy': str(target), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    write(directory / 'run-manifest.json', report)
    text = (directory / 'console.log').read_text(errors='replace')
    if code and ('UnitTestKotlin FAILED' in text or 'UnitTestJavaWithJavac FAILED' in text):
        write(LOGS / 'infra-error-original-test-api.json', {'status': 'INFRA_ERROR', 'reason': 'Preserved original test compile/invocation needs public API compatibility review; not attributed to candidate behavior', 'run_nonce': report['run_nonce']})
    return code


def native(config, extra):
    nonce = str(uuid.uuid4())
    directory = LOGS / 'native-runs' / ('run-' + nonce)
    directory.mkdir(parents=True)
    source = Path(config['native_output'])
    if source.exists():
        shutil.rmtree(source)
    clear_native_xml()
    report = {'kind': config['kind'], 'run_nonce': nonce, 'directory': str(directory), 'started_unix_ns': time.time_ns(), 'official_compatibility_arguments': extra, 'completed': False, 'actual_native_bodies_started': 0, 'actual_native_bodies_completed': 0, 'cases': []}
    write(directory / 'run-manifest.json', report)
    code = command([sys.executable, '/tests/' + config['native_driver'], *config.get('native_arguments', [])], directory / 'console.log')
    if source.exists():
        shutil.copytree(source, directory / 'driver')
    apk_identity = source / 'apk-identities.json'
    if apk_identity.is_file():
        report['apk_identity'] = json.loads(apk_identity.read_text())
        report['application_id'] = report['apk_identity'].get('app_package')
    for pattern in config.get('native_extra_outputs', []):
        for path in sorted(LOGS.glob(pattern)):
            if path.is_file():
                shutil.copyfile(path, directory / path.name)
            elif path.is_dir():
                shutil.copytree(path, directory / path.name)
    for selector in config['native_cases']:
        relative = config['instrumentation_pattern'].format(method=selector['method'])
        path = directory / 'driver' / relative
        text = path.read_text(errors='replace') if path.is_file() else ''
        actual = [row for row in events(text) if row.get('class') == selector['class'] and row.get('test') == selector['method']]
        starts = [row for row in actual if row['status_code'] == 1]
        finishes = [row for row in actual if row['status_code'] in (0, -1, -2, -3, -4)]
        began, finished = len(starts) == 1, len(finishes) == 1
        row = selector | {'actual_start': began, 'actual_completion': finished, 'raw_path': str(path), 'raw_sha256': hashlib.sha256(text.encode()).hexdigest(), 'status_code': finishes[0]['status_code'] if finished else None, 'stack': finishes[0].get('stack', '') if finished else '', 'passed': began and finished and finishes[0]['status_code'] == 0}
        report['cases'].append(row)
        report['actual_native_bodies_started'] += int(began)
        report['actual_native_bodies_completed'] += int(began and finished)
    report['explicit_infrastructure'] = [row for row in report['cases'] if 'INFRA_ERROR' in row['stack'] or row['status_code'] in (-3, -4)]
    paired_complete = report['actual_native_bodies_completed'] == len(config['native_cases'])
    native_xml = Path(config['native_xml'])
    if native_xml.is_file():
        # Normalize only variant metadata for the unchanged official XML reader.
        tree = ET.parse(native_xml)
        suite = tree.getroot()
        # Keep every raw paired status, including errors, outside the official
        # connected tree. Its unchanged parser ignores <error>; never expose an
        # incomplete/INFRA suite there as apparent passes.
        (directory / 'actual-native-raw.xml').write_bytes(native_xml.read_bytes())
        if list(suite.iter('error')):
            report['explicit_infrastructure'].append({'reason': 'Raw native XML contains error nodes; requires attribution before official export'})
        properties = suite.find('properties')
        if properties is None:
            properties = ET.SubElement(suite, 'properties')
        if not any(p.attrib.get('name') == 'flavor' for p in properties):
            ET.SubElement(properties, 'property', name='flavor', value='playProd')
        standard = ROOT / 'app/build/outputs/androidTest-results/connected/directionContract/TEST-direction-contract.xml'
        raw = ET.tostring(suite, encoding='utf-8', xml_declaration=True)
        # Remove the driver's connected copy first so no body is counted twice.
        clear_native_xml()
        (directory / 'actual-native.xml').write_bytes(raw)
        report['native_xml_sha256'] = hashlib.sha256(raw).hexdigest()
        if paired_complete and not report['explicit_infrastructure']:
            standard.parent.mkdir(parents=True, exist_ok=True)
            standard.write_bytes(raw)
            report['official_native_exported'] = True
        else:
            report['official_native_exported'] = False
    report.update(completed=True, exit_code=code, finished_unix_ns=time.time_ns(), native_execution_completed=report['actual_native_bodies_completed'] == len(config['native_cases']))
    if report['explicit_infrastructure'] or not report['native_execution_completed'] or not native_xml.is_file() and 'native_xml_sha256' not in report:
        report['status'] = 'INFRA_ERROR_REQUIRES_RAW_ATTRIBUTION'
        write(LOGS / 'infra-error-native-runtime.json', {'status': 'INFRA_ERROR', 'reason': 'Native adapter/observer or incomplete actual body status requires raw review before grading; no fabricated starts or expected F2P', 'run_nonce': nonce, 'started': report['actual_native_bodies_started'], 'completed': report['actual_native_bodies_completed']})
    else:
        report['status'] = 'ACTUAL_COMPLETED'
    write(directory / 'run-manifest.json', report)
    write(LOGS / 'latest-native-run.json', report)
    return code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['build', 'unit', 'native'])
    args, extra = parser.parse_known_args()
    config = json.loads((TESTS / 'direction.json').read_text())
    if args.mode == 'native':
        return native(config, extra)
    return gradle(config, args.mode, extra)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        write(LOGS / 'infra-error-direction-runtime.json', {'status': 'INFRA_ERROR', 'reason': str(error)})
        raise
