#!/usr/bin/env python3
"""Restore the handbook's shared-mode test prerequisites in an Efflora container.

This checks a private manifest captured from the frozen image before using its
Git/cache/toolchain files. It does not provide separate-container isolation.
Never run cleanup against a developer machine.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import stat
import time

IMAGE = 'sha256:f39f9e2d677448cdc7d725df8e7ef79f2d24fdbaee879d2eac7a22209656ae9e'


def fingerprint(path):
    info = path.lstat()
    record = {'mode': stat.S_IMODE(info.st_mode)}
    if stat.S_ISLNK(info.st_mode):
        record.update(kind='symlink', target=os.readlink(path))
    elif stat.S_ISREG(info.st_mode):
        digest = hashlib.sha256()
        with path.open('rb') as source:
            while block := source.read(1024 * 1024):
                digest.update(block)
        record.update(kind='file', bytes=info.st_size, sha256=digest.hexdigest())
    elif stat.S_ISDIR(info.st_mode):
        record.update(kind='directory')
    else:
        record.update(kind='special')
    return record


def inventory(manifest):
    actual = {}
    for name in manifest['roots']:
        root = Path(name)
        if not root.exists():
            continue
        actual[str(root)] = fingerprint(root)
        for parent, directories, files in os.walk(root, followlinks=False):
            directories[:] = [name for name in directories if name != '__pycache__']
            for name in sorted(directories + files):
                if not name.endswith(('.pyc', '.pyo')):
                    path = Path(parent) / name
                    actual[str(path)] = fingerprint(path)
    for name in manifest['explicit_files']:
        path = Path(name)
        if path.exists() or path.is_symlink():
            actual[str(path)] = fingerprint(path)
            resolved = path.resolve()
            if resolved != path:
                actual[str(resolved)] = fingerprint(resolved)
    return actual


def process_kind(pid):
    try:
        args = (Path('/proc') / str(pid) / 'cmdline').read_bytes().split(b'\0')
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return None
    decoded = [value.decode(errors='replace') for value in args if value]
    if not decoded:
        return None
    java_classes = ('org.gradle.launcher.daemon.bootstrap.GradleDaemon',
                    'org.jetbrains.kotlin.daemon.KotlinCompileDaemon',
                    'worker.org.gradle.process.internal.worker.GradleWorkerMain')
    if Path(decoded[0]).name == 'java':
        return next((name for name in java_classes if name in decoded), None)
    if decoded[0].startswith('/opt/android-sdk/emulator/') and (
            'qemu-system' in Path(decoded[0]).name or Path(decoded[0]).name == 'emulator'):
        return 'candidate-emulator'
    if Path(decoded[0]).name == 'adb' and 'fork-server' in decoded:
        return 'candidate-adb-server'
    return None


def stop_candidate_processes():
    selected = []
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit() and int(entry.name) != os.getpid():
            kind = process_kind(entry.name)
            if kind:
                selected.append({'pid': int(entry.name), 'kind': kind})
    for row in selected:
        try:
            os.kill(row['pid'], signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and any(process_kind(row['pid']) == row['kind'] for row in selected):
        time.sleep(0.1)
    for row in selected:
        if process_kind(row['pid']) == row['kind']:
            try:
                os.kill(row['pid'], signal.SIGKILL)
            except ProcessLookupError:
                pass
    return selected


def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--avd-seed', type=Path)
    parser.add_argument('--source', type=Path, default=Path('/workspace/testbed'))
    parser.add_argument('--logs', type=Path, default=Path('/logs/verifier'))
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    if platform.system() != 'Linux' or not Path('/proc/self').exists():
        raise SystemExit('INFRA_ERROR: shared guard is restricted to the cloud Linux container')
    if args.source != Path('/workspace/testbed') or args.source.is_symlink() or not args.source.is_dir():
        raise SystemExit('INFRA_ERROR: unexpected source path; cleanup was not attempted')
    if args.logs.is_symlink():
        raise SystemExit('INFRA_ERROR: verifier log directory must not be a symlink')
    args.logs.mkdir(parents=True, exist_ok=True)
    audit = {'scope': 'Handbook shared-mode prerequisite reset, not independent-container isolation',
             'started_unix_ns': time.time_ns(), 'check_only': args.check_only,
             'source_production_files_rewritten': False}
    try:
        manifest = json.loads(args.manifest.read_text())
        if manifest['image_digest'] != IMAGE:
            raise RuntimeError('Private canonical manifest identifies a different image')
        audit['private_manifest_sha256'] = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
        audit['stopped_candidate_processes'] = stop_candidate_processes()
        actual = inventory(manifest)
        expected = manifest['entries']
        audit['baseline_integrity'] = {
            'expected_entries': len(expected), 'actual_entries': len(actual),
            'missing': sorted(set(expected) - set(actual)),
            'extra': sorted(set(actual) - set(expected)),
            'different': [{'path': name, 'expected': expected[name], 'actual': actual[name]}
                          for name in sorted(set(actual) & set(expected)) if actual[name] != expected[name]]}
        if any(audit['baseline_integrity'][key] for key in ('missing', 'extra', 'different')):
            raise RuntimeError('Frozen image toolchain/Git/cache integrity differs; attribution requires review before tests')
        if args.check_only:
            audit['status'] = 'INTEGRITY_CHECK_PASSED_NO_RESET'
            return
        if args.avd_seed is None:
            raise RuntimeError('Private original AVD seed is required before cleanup')
        seed = json.loads(args.avd_seed.read_text())
        if seed['image_digest'] != IMAGE or seed['root'] != '/opt/signal-avd':
            raise RuntimeError('Private original AVD seed identifies a different image/path')
        decoded_seed = {}
        for name, entry in seed['captured'].items():
            path = Path(name)
            if path.is_absolute() or '..' in path.parts:
                raise RuntimeError('Unsafe private AVD seed path')
            raw = base64.b64decode(entry['base64'], validate=True)
            if hashlib.sha256(raw).hexdigest() != entry['sha256']:
                raise RuntimeError('Private AVD seed checksum mismatch')
            decoded_seed[name] = raw
        if not {'signal-author-baseline.ini', 'signal-author-baseline.avd/config.ini'} <= set(decoded_seed):
            raise RuntimeError('Private original AVD configuration is incomplete')
        userdata = Path('/opt/android-sdk/system-images/android-34/default/x86_64/userdata.img')
        original_userdata = next((row for row in seed['inventory']
                                  if row['path'] == 'signal-author-baseline.avd/userdata.img'), None)
        if original_userdata is None or original_userdata['bytes'] != expected[str(userdata)]['bytes']:
            raise RuntimeError('Original AVD initial userdata does not match the verified system-image size')
        # Only generated outputs and local SDK pointers are discarded. Candidate
        # production/build source files remain available to the official checks.
        removed = []
        for parent, directories, files in os.walk(args.source, followlinks=False):
            directories[:] = [name for name in directories if name != '.git']
            for name in list(directories):
                if name in ('build', '.gradle', '.kotlin'):
                    path = Path(parent) / name
                    remove(path)
                    removed.append(str(path.relative_to(args.source)))
                    directories.remove(name)
            if 'local.properties' in files:
                path = Path(parent) / 'local.properties'
                remove(path)
                removed.append(str(path.relative_to(args.source)))
        audit['discarded_generated_source_paths'] = removed
        live_cache = Path('/root/.gradle')
        remove(live_cache)
        shutil.copytree('/opt/bench/gradle-home', live_cache, symlinks=True)
        audit['gradle_user_home_restored_from_verified_snapshot'] = True
        # Device state from the answer phase is discarded. The actual native
        # driver still launches with -wipe-data and -no-snapshot.
        avd = Path('/opt/signal-avd')
        remove(avd)
        avd.mkdir()
        restored = []
        for name, entry in seed['captured'].items():
            path = Path(name)
            destination = avd / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(decoded_seed[name])
            destination.chmod(entry['mode'])
            restored.append(name)
        shutil.copyfile(userdata, avd / 'signal-author-baseline.avd/userdata.img')
        audit['initial_avd_userdata_from_verified_system_image'] = str(userdata)
        audit['restored_original_avd_text_files'] = restored
        audit['status'] = 'SHARED_PREREQUISITES_RESET'
    except Exception as error:
        audit.update(status='INFRA_ERROR', reason=str(error),
                     candidate_failure_inferred=False, attribution_requires_review=True)
        (args.logs / 'reward.txt').unlink(missing_ok=True)
        (args.logs / 'infra-error-shared-prerequisites.json').write_text(json.dumps(audit, indent=2) + '\n')
        raise
    finally:
        audit['finished_unix_ns'] = time.time_ns()
        (args.logs / 'shared-prerequisites.json').write_text(json.dumps(audit, indent=2) + '\n')
        print(json.dumps({key: value for key, value in audit.items() if key != 'baseline_integrity'}, indent=2))


if __name__ == '__main__':
    main()
