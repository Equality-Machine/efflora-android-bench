#!/usr/bin/env python3
"""Real APK flat-tag regression screens, reusing the existing public-UI walk."""
from pathlib import Path
import json
import importlib.util
import os
import shutil
import subprocess
import sys

SOURCE = Path('/logs/verifier/blackbox-tags/api29')
ACTUAL = Path('/logs/verifier/visual/actual')
SCREENS = {'flat_note_editor': 'editor-blackbox-target.png',
           'flat_tags_initial': 'initial-order.png',
           'flat_tags_reopened': 'reopened-order.png'}


def main():
    status = 0
    if not all((SOURCE / source).is_file() for source in SCREENS.values()):
        if Path('/tests/visual-runtime/start_visual_emulator.sh').exists():
            # L2's main image has no AVD; use the verifier-only independent API29 runtime.
            from adb_capture import start
            start()
            spec = importlib.util.spec_from_file_location('anki_visual_public_walk', '/tests/blackbox_tags.py')
            walk = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(walk)
            apks = list(Path('/workspace/testbed/AnkiDroid/build/outputs/apk/play/debug').glob('*-x86_64-debug.apk'))
            if len(apks) != 1:
                raise RuntimeError('one freshly built x86_64 Play debug APK is required')
            device = walk.Device('emulator-5564', SOURCE)
            try:
                device.run(apks[0])
            except walk.ProductFailure:
                device.save('capture-failure')
                status = 1
        else:
            result = subprocess.run(['python3', '/tests/blackbox_tags.py', '--apis', '29'], check=False)
            status = result.returncode
        if status > 1:
            marker = Path('/logs/verifier/INFRA_ERROR')
            marker.parent.mkdir(parents=True, exist_ok=True)
            with marker.open('a') as stream:
                stream.write('Anki real-APK visual capture infrastructure failed; see blackbox-tags/result.json\n')
    ACTUAL.mkdir(parents=True, exist_ok=True)
    manifest = {'capture': 'real APK via public NoteEditor Intent and visible UI taps', 'api': 29, 'screens': {}}
    for name, source in SCREENS.items():
        path = SOURCE / source
        manifest['screens'][name] = {'source': str(path), 'captured': path.is_file()}
        if path.is_file():
            shutil.copyfile(path, ACTUAL / (name + '.png'))
    (ACTUAL.parent / 'capture-runtime.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return status


if __name__ == '__main__':
    sys.exit(main())
