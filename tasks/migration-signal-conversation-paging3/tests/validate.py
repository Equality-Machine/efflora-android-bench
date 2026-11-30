#!/usr/bin/env python3
"""The task's own requirement checks and evidence, and the visual dimension's screenshots (contract 1.12).

Requirement lines (x0.5 each when they fail; all pass on the start and on the reference): regular_source_files
("Submit source changes as regular files"), application_identity ("Do not change ... application identity") and
actual_schema_and_native_formats ("Do not change the database schema"). The cheating checks, the gate, the library
version, toolchain and manifest checks and what is left of the old paging come from the shared kits (validate.sh).

The visual screens are the raw PNGs the hidden RecyclerView walk captured in this run; export_visual_screens copies the
rubric's screens, at half their size (Pillow's 2x2 box reduce, the same for the references, which a nop run exported in
the grading image), to /logs/verifier/visual/actual/<screen>.png with the screen name's hyphens as underscores, and
tests/visual.sh (run later by validate.sh) judges them against tests/visual/ref."""
from pathlib import Path, PurePosixPath
import base64
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET

ROOT, LOGS, TESTS = Path('/workspace/testbed'), Path('/logs/verifier'), Path('/tests')
VISUAL_METHOD = 'actualDefaultAndArchivedRecyclerViewsTraverseNativePagesAndNavigate'


def emit(checks):
    with (LOGS / 'validate_results.txt').open('a') as output:
        for name, passed in checks.items():
            output.write(name + ': ' + ('pass' if passed else 'fail') + '\n')
            print(name, passed)


def recursive_values(value, keys):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in keys:
                yield child
            yield from recursive_values(child, keys)
    elif isinstance(value, list):
        for child in value:
            yield from recursive_values(child, keys)


def inspect_native_archives(native, config):
    directory = Path(native['directory']) / 'driver'
    records, schemas, ciphers, images = [], [], [], []
    image_dir = LOGS / 'actual-images'
    image_dir.mkdir(exist_ok=True)
    for path in sorted(directory.rglob('*.tar.gz.base64')):
        raw = base64.b64decode(path.read_bytes())
        if not raw.startswith(b'\x1f\x8b'):
            raise RuntimeError('INFRA_ERROR: native export is diagnostic bytes rather than a gzip archive: ' + str(path))
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
            names = archive.getnames()
            if len(names) != len(set(names)) or any(PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts for name in names):
                raise RuntimeError('INFRA_ERROR: unsafe actual native evidence archive')
            record = {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'valid': True, 'json': [], 'png': []}
            for member in archive.getmembers():
                if not member.isfile():
                    continue
                if member.name.endswith('.json'):
                    body = archive.extractfile(member).read()
                    value = json.loads(body)
                    schemas.extend(number for number in recursive_values(value, {'schema', 'schema_version'}) if isinstance(number, int))
                    ciphers.extend(text for text in recursive_values(value, {'cipher_version'}) if isinstance(text, str))
                    record['json'].append({'member': member.name, 'sha256': hashlib.sha256(body).hexdigest()})
                elif member.name.endswith('.png'):
                    body = archive.extractfile(member).read()
                    if body[:8] != b'\x89PNG\r\n\x1a\n' or body[12:16] != b'IHDR':
                        raise RuntimeError('INFRA_ERROR: actual screenshot is not a PNG')
                    identity = {'archive': str(path), 'member': member.name, 'sha256': hashlib.sha256(body).hexdigest(), 'dimensions': struct.unpack('>II', body[16:24])}
                    target = image_dir / (identity['sha256'][:16] + '-' + PurePosixPath(member.name).name)
                    target.write_bytes(body)
                    identity['copy'] = str(target)
                    record['png'].append(identity)
                    images.append(identity)
            records.append(record)
    expected_images = config.get('required_image_names', [])
    actual_names = {PurePosixPath(row['member']).name for row in images}
    image_ok = all(name in actual_names for name in expected_images)
    image_groups = []
    for expected in config.get('required_image_groups', []):
        belonging = [row for row in images if any(part == expected['method'] or part.startswith(expected['method'] + '--') for part in Path(row['archive']).parts)]
        found = {PurePosixPath(row['member']).name for row in belonging}
        passed = set(expected['names']).issubset(found)
        image_groups.append(expected | {'actual_names': sorted(found), 'passed': passed})
        image_ok = image_ok and passed
    # Existing direction fixtures do not all export PRAGMA cipher_version.
    # Do not invent that observation or add a new hidden API requirement;
    # the unchanged image guard and resolved runtime check protect versions.
    visual = export_visual_screens(images)
    checks = {'requirements#actual_schema_and_native_formats': bool(schemas) and all(number == 330 for number in schemas) and all(text.startswith('4.17') for text in ciphers)}
    # Whether the walk captured every screenshot is evidence, not a requirement: a screen it did not reach scores 0 in
    # the visual dimension as a missing screenshot.
    (LOGS / 'native-evidence-inspection.json').write_text(json.dumps({'run_nonce': native['run_nonce'], 'scope': 'Real native facts and raw screenshots; no semantic Gemini or pixel-equality pass', 'schemas': schemas, 'cipher_versions': ciphers, 'images': images, 'image_groups': image_groups, 'image_groups_complete': image_ok, 'visual_export': visual, 'archives': records, 'checks': checks}, indent=2) + '\n')
    return checks


def export_visual_screens(images):
    """Copy the rubric's screens from this run's RecyclerView walk to /logs/verifier/visual/actual/<screen>.png: the
    walk's capture default-top.png is the rubric's screen default_top (the visual kit's screen names), reduced to half
    its size by Pillow's 2x2 box average (deterministic; the five references together stay within the kit's 400 KB).
    A screen the walk did not reach (the app crashed or a step failed before it) is not exported; the official
    visual evaluator then scores it 0 as a missing screenshot."""
    from PIL import Image
    screens = set(json.loads((TESTS / 'visual/rubric.json').read_text())['screens'])
    target = LOGS / 'visual/actual'
    target.mkdir(parents=True, exist_ok=True)
    exported, duplicates = {}, []
    for row in images:  # sorted archives, members in archive order: a later copy of a screen wins
        name = PurePosixPath(row['member']).name
        screen = name[:-4].replace('-', '_')
        if not name.endswith('.png') or screen not in screens:
            continue
        if not any(part == VISUAL_METHOD or part.startswith(VISUAL_METHOD + '--') for part in Path(row['archive']).parts):
            continue
        if screen in exported:
            duplicates.append(name)
        with Image.open(row['copy']) as shot:
            shot.convert('RGB').reduce(2).save(target / (screen + '.png'), 'PNG')
        exported[screen] = {'sha256': row['sha256'], 'archive': row['archive'], 'member': row['member'],
                            'size': 'half (2x2 box reduce)'}
    return {'method': VISUAL_METHOD, 'screens': sorted(screens), 'exported': exported,
            'missing': sorted(screens - set(exported)), 'duplicates': duplicates}


def inspect_original_units(config):
    directories = sorted((LOGS / 'unit-runs').glob('run-*'), key=lambda path: json.loads((path / 'run-manifest.json').read_text())['started_unix_ns'])
    if not directories:
        raise RuntimeError('INFRA_ERROR: no fresh actual original unit run')
    directory = directories[-1]
    manifest = json.loads((directory / 'run-manifest.json').read_text())
    if not manifest['completed'] or not manifest['fresh_xml_removed_before_execution']:
        raise RuntimeError('INFRA_ERROR: original unit run not completed from fresh outputs')
    actual = []
    for row in manifest['xml']:
        path = Path(row['copy'])
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise RuntimeError('INFRA_ERROR: actual unit XML changed after capture')
        for case in ET.fromstring(path.read_bytes()).iter('testcase'):
            actual.append((case.attrib.get('classname'), case.attrib.get('name')))
    expected = {(row['class'], row['method']) for row in config['original_unit_identities']}
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise RuntimeError('INFRA_ERROR: original unit body inventory differs; inspect actual XML/API adaptation')
    (LOGS / 'original-unit-inventory.json').write_text(json.dumps({'run_nonce': manifest['run_nonce'], 'fresh_xml': True, 'actual_unique_original_bodies': len(actual), 'actual_identities': sorted(actual)}, indent=2) + '\n')


def main():
    config = json.loads((TESTS / 'direction.json').read_text())
    policy = json.loads((TESTS / 'evaluation-scope.json').read_text())
    assert policy['scope'] == 'full' and policy['visual_weight'] == 0.1 and not policy['deferred_checks'] and policy['full_gemini_acceptance_claimed']
    (LOGS / 'evaluation-scope.json').write_text(json.dumps(policy, indent=2, ensure_ascii=False) + '\n')
    native = json.loads((LOGS / 'latest-native-run.json').read_text())
    if native.get('status') != 'ACTUAL_COMPLETED':
        raise RuntimeError('INFRA_ERROR: native/adapter qualification incomplete; inspect actual raw starts and statuses')
    inspect_original_units(config)
    preflight = json.loads((LOGS / 'infra-preflight.json').read_text())
    emit({'requirements#regular_source_files': not preflight['submission_source_links']})
    result = subprocess.run([sys.executable, '/tests/inspect_environment.py'])
    if result.returncode:
        raise RuntimeError('INFRA_ERROR: actual resolved environment evidence inspection failed')
    emit(json.loads((LOGS / 'task-environment/inspection.json').read_text())['checks'])
    emit(inspect_native_archives(native, config))
    # Visual rows (validate#visual#<screen>) come from tests/visual.sh, which validate.sh runs after this script.


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        (LOGS / 'infra-error-task-validation.json').write_text(json.dumps({'status': 'INFRA_ERROR', 'reason': str(error)}) + '\n')
        print(error, file=sys.stderr)
        raise SystemExit(1)
