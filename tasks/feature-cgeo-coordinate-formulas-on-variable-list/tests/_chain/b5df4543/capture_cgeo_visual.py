#!/usr/bin/env python3
"""Existing cache-navigation UI reached only through public app input and visible taps."""
from pathlib import Path
import sys
from adb_capture import find, install, run_capture, screenshot, shell, tap, wait


def main():
    apks = list(Path('/workspace/testbed/main/build/outputs/apk/basic/debug').glob('*.apk'))
    if len(apks) != 1:
        raise RuntimeError('expected one freshly built Basic debug APK: ' + str(apks))
    install(apks[0], 'cgeo.geocaching')
    shell("am start -W -a android.intent.action.VIEW -n cgeo.geocaching/.NavigateAnyPointActivity -d 'geo:48.201,9.117'", timeout=120)
    target = wait(lambda t: find(t, text='<New cache>'), 'target-chooser')[0]
    screenshot('target_chooser')
    tap(target)
    wait(lambda t: find(t, description='More options'), 'cache-details')
    screenshot('cache_details')
    overflow = wait(lambda t: find(t, description='More options'), 'details-menu')[0]
    tap(overflow)
    wait(lambda t: any(n.get('class') == 'android.widget.ListView' for n in t.iter('node')), 'details-options')
    screenshot('cache_details_options')


if __name__ == '__main__':
    sys.exit(run_capture(main))
