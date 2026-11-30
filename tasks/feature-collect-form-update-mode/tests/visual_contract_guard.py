#!/usr/bin/env python3
"""Require genuine frozen reference assets; capture-only exports never issue a score."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from PIL import Image

ROOT = Path('/tests/visual')
OUT = Path('/logs/verifier/visual')
INSTRUCTION_SHA256 = '1507812d8ed066551f8a7cb74b5df4cd11d8da87278021ab6b489962fac2ff95'


def image_info(path):
    with Image.open(path) as image:
        image.load()
        if image.width <= 32 or image.height <= 32 or max(image.convert('L').getextrema()) == 0:
            raise ValueError(f'{path.name}: invalid/black screen')
        return {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'width': image.width, 'height': image.height}


def infra(reason):
    marker = Path('/logs/verifier/INFRA_ERROR')
    marker.parent.mkdir(parents=True, exist_ok=True)
    with marker.open('a') as stream:
        stream.write(reason + '\n')
    print(reason, file=sys.stderr)
    return 2


def main():
    try:
        rubric = json.loads((ROOT / 'rubric.json').read_text())
        screens = rubric['screens']
        assert isinstance(screens, dict) and 3 <= len(screens) <= 7, 'expected 3..7 screens'
        if Path('/tests/CAPTURE_REFERENCE').exists():
            records = {name: image_info(OUT / 'actual' / (name + '.png')) for name in screens}
            spec = tomllib.loads(Path('/tests/spec.toml').read_text())
            head = subprocess.run(['git', '-C', '/workspace/testbed', 'rev-parse', 'HEAD'],
                                  capture_output=True, text=True, check=True).stdout.strip()
            before = spec['before_commit']
            expected_head = before['sha'] if isinstance(before, dict) else before
            assert head == expected_head, 'reference capture did not use frozen start'
            manifest = {'mode': 'reference_capture_only', 'scored': False, 'before_commit': head,
                        'instruction_sha256': INSTRUCTION_SHA256,
                        'test_patch_sha256': hashlib.sha256(Path('/tests/test.patch').read_bytes()).hexdigest(),
                        'screens': records}
            OUT.mkdir(parents=True, exist_ok=True)
            (OUT / 'reference-capture.json').write_text(json.dumps(manifest, indent=2) + '\n')
            return infra('reference capture only: PNGs exported, no grading reward is issued')
        for name in screens:
            image_info(ROOT / 'ref' / (name + '.png'))
        # Missing candidate screenshots are scored explicitly as zero by the immutable visual kit,
        # rather than normalized away. Broken reference assets are infrastructure failures above.
        return 0
    except Exception as error:
        return infra('visual baseline assets/capture unavailable: ' + str(error))


if __name__ == '__main__':
    sys.exit(main())
