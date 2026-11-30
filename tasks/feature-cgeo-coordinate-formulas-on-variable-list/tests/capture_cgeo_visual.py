#!/usr/bin/env python3
"""Existing chooser and history-details UI through the app's real exported Activity."""
from pathlib import Path
import json
import sys
from adb_capture import find, install, run_capture, screenshot, shell, tap, wait


def open_existing_history_details():
    # Frozen NavigateAnyPointActivity.onCreate opens ZZ0 history when no geo data
    # was supplied. A fresh public Activity avoids its older non-activating chooser.
    actions = [
        {'input': 'force_stop', 'package': 'cgeo.geocaching'},
        {'input': 'public_activity_no_data', 'component': 'cgeo.geocaching/.NavigateAnyPointActivity'},
    ]
    output = Path('/logs/verifier/visual/fixture-actions.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({'fixture': 'cgeo-public-no-data-history-route', 'actions': actions}, indent=2) + '\n')
    shell('am force-stop cgeo.geocaching')
    shell('am start -W -n cgeo.geocaching/.NavigateAnyPointActivity', timeout=120)


def main():
    apks = list(Path('/workspace/testbed/main/build/outputs/apk/basic/debug').glob('*.apk'))
    if len(apks) != 1:
        raise RuntimeError('expected one freshly built Basic debug APK: ' + str(apks))
    install(apks[0], 'cgeo.geocaching')
    shell("am start -W -a android.intent.action.VIEW -n cgeo.geocaching/.NavigateAnyPointActivity -d 'geo:48.201,9.117'", timeout=120)
    wait(lambda t: find(t, text='<New cache>'), 'target-chooser')
    screenshot('target_chooser')
    open_existing_history_details()
    wait(lambda t: find(t, description='More options'), 'history-cache-details')
    screenshot('cache_details')
    overflow = wait(lambda t: find(t, description='More options'), 'history-details-menu')[0]
    tap(overflow)
    wait(lambda t: any(n.get('class') == 'android.widget.ListView' for n in t.iter('node')), 'history-details-options')
    screenshot('cache_details_options')


if __name__ == '__main__':
    sys.exit(run_capture(main))
