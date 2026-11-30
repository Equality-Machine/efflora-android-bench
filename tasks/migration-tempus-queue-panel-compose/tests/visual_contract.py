#!/usr/bin/env python3
"""Strict package/reference preflight; export mode only captures, never fabricates a grading reference."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def run(tests=Path('/tests'), logs=Path('/logs/verifier')):
    tests, logs = Path(tests), Path(logs)
    rubric = json.loads((tests / 'visual/rubric.json').read_text())
    expected = set(rubric['screens'])
    actual = logs / 'visual/actual'
    export = (tests / 'CAPTURE_REFERENCE').is_file()
    refs = tests / 'visual/ref'
    if not 3 <= len(expected) <= 7:
        raise ValueError('visual contract requires 3..7 screens')
    if export:
        have = {p.stem for p in actual.glob('*.png')}
        if have != expected:
            raise ValueError('capture export incomplete: missing=' + str(sorted(expected-have)) + ', extra=' + str(sorted(have-expected)))
        manifest = {'capture_only': True, 'reference_grading_performed': False,
                    'screens': {p.stem: {'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(actual.glob('*.png'))}}
        (logs / 'visual/export-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        print('capture-only export: no reference invented and no visual judge grade claimed')
        return 0
    have = {p.stem for p in refs.glob('*.png')}
    if have != expected:
        raise ValueError('reference names differ from rubric: missing=' + str(sorted(expected-have)) + ', extra=' + str(sorted(have-expected)))
    if sum(p.stat().st_size for p in refs.glob('*.png')) > 400_000:
        raise ValueError('visual references exceed frozen 400000-byte budget')
    return 0  # validate.sh calls the unchanged visual.sh after this preflight


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tests', default='/tests')
    parser.add_argument('--logs', default='/logs/verifier')
    args = parser.parse_args()
    try:
        sys.exit(run(args.tests, args.logs))
    except Exception as error:
        logs = Path(args.logs)
        logs.mkdir(parents=True, exist_ok=True)
        with (logs / 'INFRA_ERROR').open('a') as out:
            out.write('visual contract/capture failed: ' + str(error) + '\n')
        print(str(error), file=sys.stderr)
        sys.exit(1)
