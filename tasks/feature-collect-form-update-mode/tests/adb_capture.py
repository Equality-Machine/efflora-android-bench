"""Bounded real-device UI operations for verifier-owned regression screenshots."""
from pathlib import Path
import os
import hashlib
import json
import re
import shlex
import subprocess
import time
import xml.etree.ElementTree as ET


class CaptureInfrastructure(RuntimeError):
    pass


class CaptureStateFailure(AssertionError):
    pass


def start():
    os.environ['PATH'] = '/opt/bench-visual-sdk/platform-tools:' + os.environ['PATH']
    os.environ['ANDROID_SERIAL'] = 'emulator-5564'
    result = subprocess.run(['bash', '/tests/visual-runtime/start_visual_emulator.sh'], check=False)
    if result.returncode:
        raise CaptureInfrastructure('independent visual emulator failed to start')
    for command in ['settings put global sysui_demo_allowed 1',
                    'am broadcast -a com.android.systemui.demo --es command enter',
                    'am broadcast -a com.android.systemui.demo --es command clock --es hhmm 1200',
                    'am broadcast -a com.android.systemui.demo --es command battery --es level 100 --es plugged false',
                    'am broadcast -a com.android.systemui.demo --es command notifications --es visible false']:
        shell(command, check=False)


def adb(*args, timeout=60, check=True):
    result = subprocess.run(['adb', '-s', 'emulator-5564', *map(str, args)], capture_output=True, timeout=timeout)
    if check and result.returncode:
        raise CaptureInfrastructure(result.stderr.decode(errors='replace')[-1500:])
    return result


def shell(command, timeout=60, check=True):
    return adb('shell', command, timeout=timeout, check=check).stdout.decode(errors='replace')


def dump():
    shell('uiautomator dump --compressed /data/local/tmp/bench-visual.xml', timeout=30, check=False)
    raw = shell('cat /data/local/tmp/bench-visual.xml', check=False)
    try:
        return ET.fromstring(raw[raw.index('<?xml'):])
    except (ValueError, ET.ParseError) as error:
        raise CaptureInfrastructure('no valid real-device hierarchy') from error


def find(tree, *, text=None, suffix=None, description=None):
    return [n for n in tree.iter('node') if (text is None or n.get('text') == text)
            and (suffix is None or n.get('resource-id', '').endswith('/' + suffix))
            and (description is None or description in n.get('content-desc', ''))]


def tap(node):
    x1, y1, x2, y2 = map(int, re.findall(r'-?\d+', node.get('bounds', '')))
    shell(f'input tap {(x1+x2)//2} {(y1+y2)//2}')


def wait(predicate, label, seconds=90):
    end = time.monotonic() + seconds
    last = None
    while time.monotonic() < end:
        try:
            last = dump()
            found = predicate(last)
            if found:
                return found
            dismiss = [n for n in last.iter('node') if n.get('clickable') == 'true'
                       and (n.get('resource-id', '').endswith('/permission_allow_button')
                            or n.get('text') in {'Allow', 'ALLOW', 'OK', 'Continue', 'Skip', 'Not now'})]
            if dismiss:
                tap(dismiss[0])
        except CaptureInfrastructure:
            pass
        time.sleep(.4)
    if last is not None:
        folder = Path('/logs/verifier/visual/runtime')
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ('timeout-' + label + '.xml')).write_text(ET.tostring(last, encoding='unicode'))
    raise CaptureStateFailure(label + ': expected existing app state was not reached')


def screenshot(name):
    folder = Path('/logs/verifier/visual/actual')
    folder.mkdir(parents=True, exist_ok=True)
    # A hierarchy and the PNG come from the same live app/device; no synthetic drawing or pixel editing.
    tree = dump()
    (folder / (name + '.xml')).write_text(ET.tostring(tree, encoding='unicode'))
    data = adb('exec-out', 'screencap', '-p').stdout
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise CaptureInfrastructure('device did not return a PNG')
    (folder / (name + '.png')).write_bytes(data)


def install(apk, app):
    adb('install', '-r', '-t', str(apk), timeout=180)
    # Native provenance of the exact fresh APK passed successfully to Android's package installer.
    info = {'package': app, 'source_apk': str(apk), 'sha256': hashlib.sha256(Path(apk).read_bytes()).hexdigest(),
            'serial': 'emulator-5564', 'fixture_sha256': {str(p.name): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in Path('/tests').glob('capture_*visual.py')}}
    output=Path('/logs/verifier/visual/apk-provenance.json');output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(info,indent=2)+'\n')
    shell('pm clear ' + shlex.quote(app))
    for permission in ('READ_EXTERNAL_STORAGE', 'WRITE_EXTERNAL_STORAGE', 'ACCESS_FINE_LOCATION'):
        shell('pm grant ' + shlex.quote(app) + ' android.permission.' + permission, check=False)


def run_capture(main):
    try:
        start()
        main()
        return 0
    except CaptureInfrastructure as error:
        marker = Path('/logs/verifier/INFRA_ERROR')
        marker.parent.mkdir(parents=True, exist_ok=True)
        with marker.open('a') as stream:
            stream.write('real-device visual capture: ' + str(error) + '\n')
        print(error)
        return 2
    except (CaptureStateFailure, subprocess.TimeoutExpired) as error:
        print(error)
        return 1
