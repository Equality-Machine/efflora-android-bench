#!/usr/bin/env python3
"""Real-device capture of existing production screens, shared by start and answer runs.

No reference is read here. Every PNG comes from adb exec-out screencap. The fixture records
all visible node text, source APK SHA, operations and missing screens for native diagnosis.
"""
from pathlib import Path
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import time
import xml.etree.ElementTree as ET

ROOT = Path('/workspace/testbed')
LOG = Path('/logs/verifier/visual')

def adb(*args, binary=False, timeout=40):
    result = subprocess.run(['adb', *args], capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError('adb ' + ' '.join(args) + ': ' + result.stderr.decode(errors='replace')[:500])
    return result.stdout if binary else result.stdout.decode(errors='replace')

def shell(command):
    return adb('shell', command)

def file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

def nodes():
    shell('uiautomator dump /data/local/tmp/bench-visual.xml >/dev/null')
    return list(ET.fromstring(shell('cat /data/local/tmp/bench-visual.xml')).iter('node'))

def click(pattern, timeout=25):
    expression = re.compile(pattern, re.I)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for node in nodes():
            if node.get('enabled') == 'false':
                continue
            if not any(expression.search(node.get(key, '')) for key in ('text', 'content-desc')):
                continue
            bounds = re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', node.get('bounds', ''))
            if bounds:
                left, top, right, bottom = map(int, bounds.groups())
                if right > left and bottom > top:
                    shell(f'input tap {(left + right) // 2} {(top + bottom) // 2}')
                    time.sleep(1)
                    return
        time.sleep(0.5)
    raise RuntimeError('Existing UI control not reached: ' + pattern)

def screen(name, steps):
    time.sleep(2)
    visible = nodes()
    # Pin the status bar for each screen; the same commands run on reference and answer.
    for extra in ['-e command enter', '-e command clock -e hhmm 1200',
                  '-e command battery -e level 100 -e plugged false',
                  '-e command notifications -e visible false']:
        shell('am broadcast -a com.android.systemui.demo ' + extra + ' >/dev/null')
    png = adb('exec-out', 'screencap', '-p', binary=True)
    if not png.startswith(b'\x89PNG\r\n\x1a\n'):
        raise RuntimeError('Device did not produce a PNG for ' + name)
    target = LOG / 'actual' / (name + '.png')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png)
    steps.append({'screen': name, 'sha256': hashlib.sha256(png).hexdigest(),
                  'visible': [n.attrib for n in visible if n.get('text') or n.get('content-desc')]})

def package_of(apk):
    candidates = []
    sdk = os.environ.get('ANDROID_HOME', '/opt/android-sdk')
    for root in (sdk, '/opt/android-sdk', '/opt/android-sdk-linux', '/opt/android'):
        candidates.extend(glob.glob(root + '/build-tools/*/aapt2'))
        candidates.extend(glob.glob(root + '/build-tools/*/aapt'))
    for tool in reversed(sorted(set(candidates))):
        run = subprocess.run([tool, 'dump', 'badging', str(apk)], capture_output=True, text=True)
        found = re.search(r"^package: name='([^']+)'", run.stdout, re.M)
        if found:
            return found[1]
    raise RuntimeError('Cannot identify production APK using original SDK build-tools')

def start(package, activity=None):
    if activity:
        command = f'am start -W -n {package}/{activity}'
        try:
            result = shell(command)
        except RuntimeError as error:
            if 'Permission Denial' not in str(error) and 'SecurityException' not in str(error):
                raise
            result = shell(f'run-as {package} ' + command)
        if 'Permission Denial' in result or 'SecurityException' in result:
            result = shell(f'run-as {package} ' + command)
        if 'Error' in result or 'Exception' in result:
            raise RuntimeError(result[:1000])
    else:
        shell(f'monkey -p {package} -c android.intent.category.LAUNCHER 1 >/dev/null')
    time.sleep(4)

def xform(title, identity):
    return f'''<h:html xmlns="http://www.w3.org/2002/xforms" xmlns:h="http://www.w3.org/1999/xhtml" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><h:head><h:title>{title}</h:title><model><instance><data id="{identity}" version="1"><name/></data></instance><bind nodeset="/data/name" type="string"/></model></h:head><h:body><input ref="/data/name"><label>Your name</label></input></h:body></h:html>'''

def walk(kind, package, steps):
    if kind == 'feedflow':
        start(package)
        click(r'^Settings$')
        click(r'^Accounts$')
        screen('accounts_local', steps)
        click(r'^FreshRSS$')
        screen('freshrss_sign_in', steps)
        shell('input keyevent KEYCODE_BACK')
        click(r'^Miniflux$')
        screen('miniflux_sign_in', steps)
    elif kind == 'owncloud':
        start(package, 'com.owncloud.android.presentation.ui.settings.SettingsActivity')
        click(r'^Security$')
        screen('security_unlocked', steps)
        click(r'^Passcode lock$')
        screen('passcode_setup', steps)
        shell('input keyevent KEYCODE_BACK')
        click(r'^Pattern lock$')
        screen('pattern_setup', steps)
    elif kind == 'thunderbird':
        start(package, 'com.fsck.k9.ui.settings.general.GeneralSettingsActivity')
        click(r'^Display$')
        screen('display_preferences', steps)
        click(r'^(App theme|Theme)$')
        screen('theme_choices', steps)
        shell('input keyevent KEYCODE_BACK')
        shell('input keyevent KEYCODE_BACK')
        click(r'^Privacy$')
        screen('privacy_preferences', steps)
    elif kind == 'odk':
        shell('mkdir -p /sdcard/odk/forms')
        fixtures = LOG / 'fixture'
        fixtures.mkdir(parents=True, exist_ok=True)
        for title, identity in [('Water survey', 'visual_water'), ('Household survey', 'visual_household')]:
            file = fixtures / (identity + '.xml')
            file.write_text(xform(title, identity))
            adb('push', str(file), '/sdcard/odk/forms/' + file.name)
        start(package)
        # Start with the normal activity's existing Fill Blank Form action; scans and database
        # registration are performed by the app itself, never by a fake view or replacement DAO.
        click(r'^Fill Blank Form$')
        time.sleep(5)
        screen('blank_forms', steps)
        click(r'^Search(?: forms)?$')
        shell('input text Water')
        shell('input keyevent KEYCODE_BACK')
        screen('blank_forms_filtered', steps)
        click(r'^Water survey$')
        screen('existing_form_entry', steps)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    LOG.mkdir(parents=True, exist_ok=True)
    matches = sorted({p for pattern in config['apk_globs'] for p in ROOT.glob(pattern)
                      if p.is_file() and 'androidTest' not in str(p) and 'unaligned' not in p.name})
    report = {'capture_program': 'production-apk-adb-screencap', 'kind': config['kind'], 'steps': [], 'complete': False}
    try:
        if not matches:
            raise RuntimeError('Required production debug APK was not built: ' + str(config['apk_globs']))
        apk = max(matches, key=lambda p: p.stat().st_mtime_ns)
        package = package_of(apk)
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.]+', package):
            raise RuntimeError('Invalid application package reported by APK tooling')
        report.update(apk=str(apk.relative_to(ROOT)), apk_sha256=file_sha(apk), package=package)
        shell(f'pm uninstall {package} >/dev/null 2>&1 || true')
        install = adb('install', '-r', '-g', str(apk), timeout=180)
        if 'Success' not in install:
            raise RuntimeError('APK install did not succeed: ' + install)
        shell('settings put global sysui_demo_allowed 1')
        walk(config['kind'], package, report['steps'])
        actual = {p.stem for p in (LOG / 'actual').glob('*.png')}
        report['complete'] = set(config['screens']) <= actual
        if not report['complete']:
            raise RuntimeError('Missing screen set: ' + str(set(config['screens']) - actual))
    except Exception as error:
        # A missing old UI state yields real missing-screen zeroes in the visual evaluator.
        # Keep diagnosis distinct from runtime absence, which the starter marks INFRA_ERROR.
        report['error'] = str(error)
        print('visual capture failed:', error)
    (LOG / 'capture-result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 0 if report['complete'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
