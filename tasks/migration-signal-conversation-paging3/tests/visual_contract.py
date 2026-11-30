#!/usr/bin/env python3
"""Fail closed when real visual fixtures are absent; preserve capture provenance for exports."""
from pathlib import Path
import base64
import hashlib
import json
import os
import sys

TESTS = Path(os.environ.get('BENCH_TESTS', '/tests'))
LOG = Path(os.environ.get('BENCH_VERIFIER_LOG', '/logs/verifier'))

def main():
    visual = TESTS / 'visual'
    actual = LOG / 'visual/actual'
    refs = {p.stem: p for p in (visual / 'ref').glob('*.png')}
    shots = {p.stem: p for p in actual.glob('*.png')}
    export = os.environ.get('BENCH_CAPTURE_REFERENCE') == '1' or (TESTS / 'CAPTURE_REFERENCE').exists()
    if export:
        destination = LOG / 'visual-ref'
        destination.mkdir(parents=True, exist_ok=True)
        manifest = []
        for name, p in sorted(shots.items()):
            data = p.read_bytes()
            (destination / (name + '.b64.txt')).write_text(base64.b64encode(data).decode() + '\n')
            manifest.append({'screen': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        (destination / 'capture-manifest.json').write_text(json.dumps({'mode': 'reference-export-only', 'screens': manifest}, indent=2) + '\n')
        try:
            expected = set(json.loads((visual / 'rubric.json').read_text())['screens'])
        except (OSError, ValueError, KeyError, TypeError):
            expected = set()
        if not 3 <= len(shots) <= 7 or set(shots) != expected:
            LOG.mkdir(parents=True, exist_ok=True)
            with (LOG / 'INFRA_ERROR').open('a') as f:
                f.write('grader: reference capture did not produce the exact 3–7 rubric screens\n')
            return 1
        print('visual reference export:', len(manifest), 'real screenshots')
        return 0
    issues = []
    try:
        rubric = json.loads((visual / 'rubric.json').read_text())
        screens = rubric['screens']
        if not isinstance(screens, dict) or not 3 <= len(screens) <= 7:
            issues.append('rubric must name 3 to 7 screens')
        if set(screens) != set(refs):
            issues.append('reference PNG set differs from rubric screens')
        for name, p in refs.items():
            if p.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
                issues.append('invalid PNG reference: ' + name)
    except (OSError, ValueError, KeyError, TypeError) as error:
        issues.append('missing or malformed visual rubric: ' + str(error))
    if not 3 <= len(refs) <= 7:
        issues.append('package has no complete real reference set')
    if issues:
        LOG.mkdir(parents=True, exist_ok=True)
        with (LOG / 'INFRA_ERROR').open('a') as f:
            f.write('grader: visual fixture incomplete: ' + '; '.join(issues) + '\n')
        with (LOG / 'validate_results.txt').open('a') as f:
            f.write('visual#fixture_complete: fail | ' + '; '.join(issues) + '\n')
        print('; '.join(issues), file=sys.stderr)
    return 0

if __name__ == '__main__':
    sys.exit(main())
