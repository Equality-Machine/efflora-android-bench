#!/usr/bin/env python3
"""Real APK settings states, through existing menu and preference interactions."""
from pathlib import Path
import sys
from adb_capture import find, install, run_capture, screenshot, shell, tap, wait


def main():
    apks = list(Path('/workspace/testbed/collect_app/build/outputs/apk/debug').glob('*.apk'))
    if len(apks) != 1:
        raise RuntimeError('one freshly built Collect debug APK required: ' + str(apks))
    install(apks[0], 'org.odk.collect.android')
    # Debug APK also exposes LeakCanary as a launcher; use the real public app entrypoint.
    shell('am start -W -n org.odk.collect.android/.activities.SplashScreenActivity', timeout=120)
    overflow = wait(lambda tree: find(tree, description='More options'), 'collect-main-menu')[0]
    tap(overflow)
    settings = wait(lambda tree: find(tree, text='General Settings'), 'general-settings-entry')[0]
    tap(settings)
    management = wait(lambda tree: find(tree, text='Form management'), 'general-settings')[0]
    screenshot('general_settings')
    tap(management)
    wait(lambda tree: find(tree, text='Form update'), 'form-management')
    screenshot('form_management')
    def auto_send(tree):
        rows = find(tree, text='Auto send')
        if rows:
            return rows
        shell('input swipe 180 550 180 200 350')
        return []
    item = wait(auto_send, 'auto-send-preference', seconds=30)[0]
    tap(item)
    wait(lambda tree: find(tree, text='Off') or find(tree, text='Wi-Fi only'), 'auto-send-dialog')
    screenshot('auto_send_dialog')


if __name__ == '__main__':
    sys.exit(run_capture(main))
