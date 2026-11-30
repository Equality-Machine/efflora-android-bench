#!/usr/bin/env python3
"""Cloud-only compact A2 qualification; separate observer replay, then eight native bodies."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
from instrumentation_results import METHODS, PREFIX, parse_actual, unexecuted_records, write_junit
from jdi_target_transport import OwnedTargetTransport

ROOT = Path('/workspace/testbed')
OUT = Path('/logs/verifier/paging-hidden-qualification')
JDI = OUT / 'jdi-smoke'
SERIAL, JDI_PORT = 'emulator-5570', '5577'
ENV = dict(os.environ, ANDROID_SERIAL=SERIAL)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


def run(command, *, timeout=120, check=True, binary=False):
    result = subprocess.run(command, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=not binary, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f'INFRA_ERROR: command failed ({result.returncode}): {command}: {str(result.stderr)[-3000:]}')
    return result


def adb(*args, **kwargs):
    return run(['adb', '-s', SERIAL, *args], **kwargs)


def package_name(apk):
    text = run(['/opt/android-sdk/build-tools/36.0.0/aapt', 'dump', 'badging', str(apk)]).stdout
    match = re.search(r"^package: name='([^']+)'", text, re.M)
    if not match:
        raise RuntimeError(f'INFRA_ERROR: no actual APK identity: {apk}')
    return match.group(1), text


def apk_from_metadata(test=False):
    metadata = [p for p in (ROOT / 'app/build/outputs/apk').rglob('output-metadata.json')
                if 'playprod' in str(p).lower() and 'debug' in str(p).lower()
                and ('androidtest' in str(p).lower()) == test]
    if len(metadata) != 1:
        raise RuntimeError(f'INFRA_ERROR: ambiguous actual APK metadata: {metadata}')
    body = json.loads(metadata[0].read_text())
    elements = [item for item in body['elements'] if any(entry.get('filterType') == 'ABI'
        and entry.get('value', entry.get('identifier')) == 'x86_64' for entry in item.get('filters', []))]
    if not elements:
        elements = [item for item in body['elements'] if not item.get('filters')]
    if len(elements) != 1:
        raise RuntimeError(f'INFRA_ERROR: ambiguous actual x86_64/universal APK: {body}')
    apk = metadata[0].parent / elements[0]['outputFile']
    return apk, {'metadata': str(metadata[0]), 'element': elements[0], 'sha256': hashlib.sha256(apk.read_bytes()).hexdigest()}


def extract_private_files(package, label):
    records = []
    for directory in ['paging-hidden-native', 'paging-hidden-ui']:
        try:
            result = adb('exec-out', 'run-as', package, 'tar', '-C', 'files/' + directory,
                         '-czf', '-', '.', check=False, binary=True)
            record = {'directory': directory, 'exit_code': result.returncode,
                      'stdout_bytes': len(result.stdout), 'stderr': result.stderr.decode(errors='replace'),
                      'actual_gzip_magic': result.stdout.startswith(b'\x1f\x8b')}
            if result.returncode == 0 and record['actual_gzip_magic']:
                destination = OUT / f'{label}--{directory}.tar.gz.base64'
                destination.write_bytes(base64.b64encode(result.stdout))
                record.update(archive_base64=destination.name, decoded_archive_sha256=hashlib.sha256(result.stdout).hexdigest())
            else:
                record['diagnostic'] = result.stdout.decode(errors='replace')[:3000]
        except Exception as error:
            record = {'directory': directory, 'export_error': repr(error), 'actual_gzip_magic': False}
        write_json(OUT / f'{label}--{directory}.export.json', record)
        records.append(record)
    return records


def record_invocation(suite, method, category, label, output, exit_code, started, driver_error=None):
    (OUT / f'{label}.instrumentation.txt').write_text(output)
    record = parse_actual(suite, method, category, output, exit_code=exit_code, driver_error=driver_error,
                          started_unix_ns=started, ended_unix_ns=time.time_ns(), label=label)
    record['actual_output'] = output
    if driver_error:
        record['driver_error'] = driver_error
    record['exports'] = extract_private_files(APP_PACKAGE, label)
    required_directory = 'paging-hidden-ui' if suite == 'ConversationPagingRecyclerViewContractTest' else 'paging-hidden-native'
    record['required_fact_export_valid'] = any(item['directory'] == required_directory and item.get('actual_gzip_magic') for item in record['exports'])
    record['artifact_qualification'] = 'AVAILABLE_FOR_RAW_REVIEW' if record['required_fact_export_valid'] else 'INFRA_REQUIRED_FACT_EXPORT_MISSING_OR_INVALID'
    try:
        log = adb('logcat', '-d', '-v', 'threadtime', check=False)
        (OUT / f'{label}.logcat.txt').write_text(log.stdout + log.stderr)
        adb('logcat', '-c', check=False)
    except Exception as error:
        record['logcat_export_error'] = repr(error)
    write_json(OUT / f'{label}.result.json', record)
    junit_path = JDI / 'native-replay.junit.xml' if label == 'jdi-smoke-native-replay' else OUT / 'native-method-results' / f'{label}.junit.xml'
    write_junit([record], junit_path, suite_name='signal.paging.actual.' + label)
    return record


def clear_fixture():
    result = adb('shell', 'pm', 'clear', APP_PACKAGE)
    if result.stdout.strip() != 'Success':
        raise RuntimeError(f'INFRA_ERROR: independent fixture reset failed: {result.stdout}')


def execute_native(suite, method, category):
    started = time.time_ns()
    output, exit_code, driver_error = '', None, None
    try:
        clear_fixture()
        command = ['adb', '-s', SERIAL, 'shell', 'am', 'instrument', '-w', '-r', '-e', 'class',
                   PREFIX + suite + '#' + method, '-e', 'clearPackageData', 'false', RUNNER]
        write_json(OUT / f'{method}.command.json', {'command': command, 'timeout_seconds': 900})
        result = run(command, timeout=900, check=False)
        output, exit_code = result.stdout + '\n' + result.stderr, result.returncode
    except subprocess.TimeoutExpired as error:
        def text(value):
            return value.decode(errors='replace') if isinstance(value, bytes) else value or ''
        output = text(error.stdout) + '\n' + text(error.stderr)
        driver_error = 'INFRA_ERROR: owned actual native instrumentation exceeded900s; no F2P/P2P attribution'
        adb('shell', 'am', 'force-stop', APP_PACKAGE, check=False)
    except Exception as error:
        driver_error = 'INFRA_ERROR: native driver/precondition failed: ' + repr(error)
    return record_invocation(suite, method, category, method, output, exit_code, started, driver_error)


def compile_observer():
    JDI.mkdir(parents=True, exist_ok=True)
    classes = JDI / 'classes'
    classes.mkdir(exist_ok=True)
    info = {'scope': 'Cloud-only author JDI compilation, separate from eight native bodies',
            'source_sha256': hashlib.sha256(Path('/tests/PagingLoadEntryObserver.java').read_bytes()).hexdigest()}
    try:
        version = run(['java', '-version'], check=False)
        (JDI / 'java-version.txt').write_text(version.stdout + version.stderr)
        command = ['javac', '--add-modules', 'jdk.jdi', '-d', str(classes), '/tests/PagingLoadEntryObserver.java']
        info['command'] = command
        result = run(command, timeout=180, check=False)
        (JDI / 'javac.stdout.txt').write_text(result.stdout)
        (JDI / 'javac.stderr.txt').write_text(result.stderr)
        info.update(exit_code=result.returncode, status='COMPILED' if result.returncode == 0 else 'AUTHOR_JDI_COMPILE_ERROR')
    except Exception as error:
        info.update(status='AUTHOR_JDI_COMPILE_INFRA_ERROR', error=repr(error))
    write_json(JDI / 'compile-result.json', info)
    return info['status'] == 'COMPILED'


def end_owned(process, label, info, timeout=20):
    if process is None:
        return
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        info.setdefault('forced_owned_process_cleanup', []).append(label)


def observer_smoke(compiled):
    info = {'scope': 'Extra attach/class-scan/cleanup smoke replay; excluded from eight normal native bodies',
            'expected_a2_conversation_paging3_mechanism': 'ABSENT',
            'conversation_load_parameter_capture_qualified': False,
            'sql_request_association': 'UNASSOCIATED_MANUAL_REVIEW',
            'getter_observation_is_not_inferred_from_zero_entries': True}
    if not compiled:
        info['status'] = 'AUTHOR_JDI_COMPILE_ERROR_NO_ATTACH_ATTEMPT'
        write_json(JDI / 'smoke-result.json', info)
        return info
    suite, method, category = METHODS[0]
    label, started = 'jdi-smoke-native-replay', time.time_ns()
    native = controller = None
    transport = None
    streams = []
    driver_error, output, exit_code = None, '', None
    try:
        clear_fixture()
        command = ['adb', '-s', SERIAL, 'shell', 'am', 'instrument', '-w', '-r', '-e', 'debug', 'true',
                   '-e', 'pagingObserverSmoke', 'true', '-e', 'class', PREFIX + suite + '#' + method,
                   '-e', 'clearPackageData', 'false', RUNNER]
        write_json(JDI / 'instrument-command.json', {'command': command, 'scope': 'One extra observer-only replay'})
        streams = [(JDI / name).open('w') for name in ('native.stdout.txt', 'native.stderr.txt', 'controller.stdout.txt', 'controller.stderr.txt')]
        native = subprocess.Popen(command, env=ENV, stdout=streams[0], stderr=streams[1])
        info.update(native_host_process_pid=native.pid, native_process_started_unix_ns=time.time_ns(),
                    actual_app_package=APP_PACKAGE, actual_instrumentation_runner=RUNNER,
                    jdwp_enumeration_required=False)
        transport = OwnedTargetTransport(adb, SERIAL, JDI_PORT, APP_PACKAGE, RUNNER, native,
            JDI / 'actual-target-transport', json.loads((OUT / 'apk-identities.json').read_text()))
        pid = transport.open(startup_timeout_seconds=60)
        info['actual_target_pid_from_package_pidof'] = pid
        info['actual_forward_verified_before_SocketAttach'] = True
        transport.require_same_pid('pidof-confirm-before-controller-spawn')
        if (JDI / 'observation/observer-ready').exists():
            raise RuntimeError('INFRA_ERROR: stale observer-ready artifact existed before this controller')
        command = ['java', '--add-modules', 'jdk.jdi', '-cp', str(JDI / 'classes'), 'PagingLoadEntryObserver',
                   JDI_PORT, str(JDI / 'observation'), label, '240']
        write_json(JDI / 'controller-command.json', {'command': command})
        controller = subprocess.Popen(command, env=ENV, stdout=streams[2], stderr=streams[3])
        info.update(controller_host_process_pid=controller.pid, controller_process_started_unix_ns=time.time_ns(),
                    actual_socket_attach_attempt_started=True)
        ready, deadline = JDI / 'observation/observer-ready', time.monotonic() + 120
        while not ready.exists() and time.monotonic() < deadline:
            if controller.poll() is not None:
                raise RuntimeError('INFRA_ERROR: controller exited before readiness; inspect actual stderr')
            time.sleep(0.1)
        if not ready.exists():
            raise RuntimeError('INFRA_ERROR: observer attach/class-scan readiness deadline expired')
        transport.after_actual_attach()
        info['actual_socket_attach_and_class_scan_ready'] = True
        info['observer_ready_before_native_fixture_and_model_release'] = True
        adb('shell', 'run-as', APP_PACKAGE, 'mkdir', '-p', 'files/paging-observer-smoke')
        adb('shell', 'run-as', APP_PACKAGE, 'touch', 'files/paging-observer-smoke/observer-ready')
        info['native_release_unix_ns'] = time.time_ns()
        native.wait(timeout=240)
        info['native_terminal_process_unix_ns'] = time.time_ns()
        (JDI / 'observation/stop-observation').touch()
        info['stop_issued_after_native_terminal_unix_ns'] = time.time_ns()
        end_owned(controller, 'jdi-controller', info)
        info.update(controller_exit_code=controller.returncode,
                    debugger_disposed_recorded=(JDI / 'observation/debugger-disposed').exists())
        summary = JDI / 'observation/observation-summary.json'
        if summary.exists():
            info['actual_observation_summary'] = json.loads(summary.read_text())
        if controller.returncode != 0 or not info['debugger_disposed_recorded'] or not summary.exists():
            raise RuntimeError('INFRA_ERROR: JDI observation/cleanup not confirmed')
        if info.get('forced_owned_process_cleanup'):
            raise RuntimeError('INFRA_ERROR: observer required forced cleanup')
        info['status'] = 'ATTACH_CLASS_SCAN_DETACH_SMOKE_ONLY'
    except Exception as error:
        info.update(status='OBSERVER_INFRA_OR_ADAPTATION', error=repr(error))
        driver_error = 'INFRA_ERROR: observer-only replay driver failed: ' + repr(error)
    finally:
        (JDI / 'observation').mkdir(parents=True, exist_ok=True)
        (JDI / 'observation/stop-observation').touch()
        try:
            end_owned(controller, 'jdi-controller-finally', info, timeout=15)
        except Exception as error:
            info.setdefault('cleanup_errors', []).append(repr(error))
        try:
            if native is not None and native.poll() is None:
                stopped = adb('shell', 'am', 'force-stop', APP_PACKAGE, check=False)
                info['owned_native_force_stop_result'] = {'exit_code': stopped.returncode,
                    'stdout': stopped.stdout, 'stderr': stopped.stderr}
                end_owned(native, 'observer-native-replay', info, timeout=15)
        except Exception as error:
            info.setdefault('cleanup_errors', []).append(repr(error))
        for stream in streams:
            try:
                stream.close()
            except Exception as error:
                info.setdefault('cleanup_errors', []).append(repr(error))
        if native is not None:
            exit_code = native.returncode
            info.update(native_process_exit_code=exit_code, native_process_observed_unix_ns=time.time_ns(),
                        native_process_end_confirmed=exit_code is not None)
            if exit_code is not None:
                info['native_process_end_observed_unix_ns'] = time.time_ns()
            output = (JDI / 'native.stdout.txt').read_text() + '\n' + (JDI / 'native.stderr.txt').read_text()
        if transport is not None:
            info['actual_target_transport'] = transport.close()
            info['owned_forward_removed_or_absence_verified'] = transport.info['owned_forward_removed_or_absence_verified']
        else:
            info['forward_cleanup_status'] = 'TRANSPORT_NOT_CREATED_NO_REMOVAL_NEEDED'
            info['owned_forward_removed_or_absence_verified'] = False
    if info.get('status') == 'ATTACH_CLASS_SCAN_DETACH_SMOKE_ONLY' and (info.get('cleanup_errors') or not info.get('owned_forward_removed_or_absence_verified')):
        info['status'] = 'OBSERVER_CLEANUP_INFRA_ERROR'
        driver_error = 'INFRA_ERROR: owned observer/forward cleanup not fully confirmed'
    replay = record_invocation(suite, method, category, label, output, exit_code, started, driver_error)
    info['actual_native_replay_result'] = {key: replay[key] for key in (
        'status', 'executed_body', 'actual_start_packet_count', 'actual_terminal_packet_count', 'expected_baseline_assertion_recognized')}
    entries = info.get('actual_observation_summary', {}).get('actual_entry_count')
    if info['status'] == 'ATTACH_CLASS_SCAN_DETACH_SMOKE_ONLY':
        if not replay['required_fact_export_valid']:
            info['status'] = 'A2_REPLAY_NATIVE_FACT_EXPORT_INFRA'
        elif not replay['expected_baseline_assertion_recognized']:
            info['status'] = 'A2_REPLAY_NOT_CANONICAL_UNQUALIFIED'
        elif entries == 0:
            info.update(expected_mechanism_absence_observed=True,
                        scope_limit='Attach/class-scan/cleanup only; zero entries do not qualify public getter capture')
        else:
            info.update(status='PAGING3_ENTRIES_REQUIRE_MANUAL_SCOPE_REVIEW', expected_mechanism_absence_observed=False)
    write_json(JDI / 'smoke-result.json', info)
    adb('shell', 'am', 'force-stop', APP_PACKAGE, check=False)
    return info


def save_results(records, smoke=None, error=None):
    write_json(OUT / 'results.json', {'scope': 'Eight compact A2 native invocations; extra observer replay is separate',
        'gemini': 'DEFERRED', 'observer_smoke': smoke, 'runner_error': error, 'results': records})
    write_junit(records, OUT / 'TEST-paging-native.xml')


def main():
    global APP_PACKAGE, RUNNER
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / 'actual-verifier-file-identities.json', {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(Path('/tests').iterdir()) if path.is_file()
    })
    if not os.access('/dev/kvm', os.R_OK | os.W_OK):
        raise RuntimeError('INFRA_ERROR: usable KVM required')
    compiled = compile_observer()
    app_apk, app_record = apk_from_metadata()
    test_apk, test_record = apk_from_metadata(test=True)
    APP_PACKAGE, app_badging = package_name(app_apk)
    test_package, test_badging = package_name(test_apk)
    (OUT / 'app-badging.txt').write_text(app_badging)
    (OUT / 'test-badging.txt').write_text(test_badging)
    write_json(OUT / 'apk-identities.json', {'app': app_record, 'test': test_record, 'app_package': APP_PACKAGE, 'test_package': test_package})
    records, smoke = [], None
    with (OUT / 'emulator.log').open('w') as log:
        emulator = subprocess.Popen(['/opt/android-sdk/emulator/emulator', '-avd', 'signal-author-baseline', '-port', '5570',
            '-no-window', '-no-audio', '-no-snapshot', '-wipe-data', '-gpu', 'swiftshader_indirect',
            '-accel', 'on', '-memory', '3072', '-cores', '4', '-timezone', 'UTC'], env=ENV, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 600
            while time.monotonic() < deadline:
                if emulator.poll() is not None:
                    raise RuntimeError('INFRA_ERROR: emulator exited before boot')
                try:
                    if adb('shell', 'getprop', 'sys.boot_completed', timeout=15, check=False).stdout.strip() == '1':
                        break
                except subprocess.TimeoutExpired:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError('INFRA_ERROR: emulator boot timeout')
            for name in ['window_animation_scale', 'transition_animation_scale', 'animator_duration_scale']:
                adb('shell', 'settings', 'put', 'global', name, '0')
            adb('shell', 'input', 'keyevent', 'KEYCODE_WAKEUP')
            adb('shell', 'wm', 'dismiss-keyguard')
            adb('shell', 'settings', 'put', 'system', 'time_12_24', '24')
            (OUT / 'compact-wm-size.txt').write_text(adb('shell', 'wm', 'size').stdout)
            (OUT / 'compact-wm-density.txt').write_text(adb('shell', 'wm', 'density').stdout)
            adb('install', '-r', '-t', str(app_apk), timeout=240)
            adb('install', '-r', '-t', str(test_apk), timeout=240)
            listing = adb('shell', 'pm', 'list', 'instrumentation').stdout
            targets = re.findall(r'^instrumentation:(\S+) \(target=' + re.escape(APP_PACKAGE) + r'\)$', listing, re.M)
            targets = [target for target in targets if target.startswith(test_package + '/')]
            if len(targets) != 1:
                raise RuntimeError(f'INFRA_ERROR: cannot select actual instrumentation: {listing}')
            RUNNER = targets[0]
            try:
                smoke = observer_smoke(compiled)
            except Exception as error:
                smoke = {'status': 'OBSERVER_DRIVER_INFRA_ERROR', 'error': repr(error), 'conversation_load_parameter_capture_qualified': False}
                write_json(JDI / 'smoke-result.json', smoke)
                adb('shell', 'am', 'force-stop', APP_PACKAGE, check=False)
            # Every normal body starts from independent pm-clear data after the observer is detached.
            for suite, method, category in METHODS:
                records.append(execute_native(suite, method, category))
                save_results(records, smoke)
            write_json(OUT / 'completion.json', {'normal_native_invocations_recorded': len(records),
                'normal_actual_executed_bodies': sum(item['executed_body'] for item in records),
                'extra_observer_replay_planned': compiled, 'formal_qualification': False, 'gemini': 'DEFERRED'})
        except Exception as error:
            missing = unexecuted_records('INFRA_ERROR: runner failed before this body: ' + repr(error))[len(records):]
            save_results(records + missing, smoke, repr(error))
            raise
        finally:
            emulator.terminate()
            try:
                emulator.wait(timeout=30)
            except subprocess.TimeoutExpired:
                emulator.kill()
                emulator.wait(timeout=10)
    print(json.dumps({'normal_native_results': [{'method': item['method'], 'status': item['status']} for item in records],
                      'observer_smoke_status': smoke.get('status') if smoke else None}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'runner-infra-error.txt').write_text(repr(error) + '\n')
        if not (OUT / 'TEST-paging-native.xml').exists():
            save_results(unexecuted_records('INFRA_ERROR: no native body executed: ' + repr(error)), error=repr(error))
        raise
