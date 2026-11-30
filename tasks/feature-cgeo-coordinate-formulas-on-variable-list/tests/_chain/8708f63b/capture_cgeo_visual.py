#!/usr/bin/env python3
"""Existing cache-navigation UI reached only through public app input and visible taps."""
from pathlib import Path
import sys
import json
import time
from adb_capture import dump, find, install, run_capture, screenshot, shell, tap, wait


def choose_new_cache():
    # The old export remained on this exact chooser after tapping a pre-screenshot node.
    # Re-read the live bounds AFTER the screenshot, and use only real UI input.
    actions = []
    try:
        target = wait(lambda tree: find(tree, text='<New cache>'), 'fresh-new-cache-target')[0]
        actions.append({'input': 'tap_fresh_target', 'bounds': target.get('bounds')})
        tap(target)
        for _ in range(6):
            tree = dump()
            if not find(tree, text='Add target to'):
                return
            time.sleep(.3)
        # AlertDialog's list is focusable. Home (122), not Android Home (3), selects
        # its FIRST row before Enter; an already selected row must not choose ZZ0.
        if find(dump(), text='Add target to'):
            for key in (20, 122, 66):
                actions.append({'input': 'keyevent', 'keycode': key})
                shell('input keyevent ' + str(key))
    finally:
        out = Path('/logs/verifier/visual/fixture-actions.json')
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({'fixture': 'cgeo-public-target-chooser', 'actions': actions}, indent=2) + '\n')


def main():
    apks = list(Path('/workspace/testbed/main/build/outputs/apk/basic/debug').glob('*.apk'))
    if len(apks) != 1:
        raise RuntimeError('expected one freshly built Basic debug APK: ' + str(apks))
    install(apks[0], 'cgeo.geocaching')
    shell("am start -W -a android.intent.action.VIEW -n cgeo.geocaching/.NavigateAnyPointActivity -d 'geo:48.201,9.117'", timeout=120)
    wait(lambda t: find(t, text='<New cache>'), 'target-chooser')
    screenshot('target_chooser')
    choose_new_cache()
    wait(lambda t: find(t, description='More options'), 'cache-details')
    screenshot('cache_details')
    overflow = wait(lambda t: find(t, description='More options'), 'details-menu')[0]
    tap(overflow)
    wait(lambda t: any(n.get('class') == 'android.widget.ListView' for n in t.iter('node')), 'details-options')
    screenshot('cache_details_options')


if __name__ == '__main__':
    sys.exit(run_capture(main))
