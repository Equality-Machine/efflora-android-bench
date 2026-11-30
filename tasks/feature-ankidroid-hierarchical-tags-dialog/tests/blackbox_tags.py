#!/usr/bin/env python3
"""Anki tags regression through real APK UI on API 21 and API 29. No application mocks."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import time
import traceback
import xml.etree.ElementTree as ET

APP = 'com.ichi2.anki'
ALL = ['programming', 'learn', 'flags', 'faces', 'colors', 'meat', 'names', 'electrical', 'playground', 'cars']
SELECTED = {'colors', 'faces', 'programming'}


class InfrastructureError(RuntimeError):
    pass


class ProductFailure(AssertionError):
    pass


def command(args, timeout=40, check=True):
    result = subprocess.run(list(map(str, args)), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if check and result.returncode:
        raise InfrastructureError(f'{args[:5]}: {result.stderr.decode(errors="replace")[-1200:]}')
    return result


class Device:
    def __init__(self, serial, folder):
        self.serial = serial
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)
        self.events = []

    def adb(self, *args, timeout=40, check=True):
        return command(['adb', '-s', self.serial, *args], timeout, check)

    def shell(self, *args, timeout=40, check=True):
        return self.adb('shell', shlex.join(list(map(str, args))), timeout=timeout, check=check).stdout.decode(errors='replace')

    def event(self, name, **values):
        entry = {'event': name, **values}
        self.events.append(entry)
        print(json.dumps(entry, ensure_ascii=False), flush=True)

    def dump(self):
        self.shell('rm', '-f', '/data/local/tmp/tags-blackbox.xml', check=False)
        self.shell('uiautomator', 'dump', '--compressed', '/data/local/tmp/tags-blackbox.xml', timeout=30, check=False)
        text = self.shell('cat', '/data/local/tmp/tags-blackbox.xml', check=False)
        try:
            return ET.fromstring(text[text.index('<?xml'):])
        except (ValueError, ET.ParseError):
            raise InfrastructureError('uiautomator did not return a valid hierarchy')

    def save(self, name, tree=None):
        try:
            if tree is None:
                tree = self.dump()
            (self.folder / (name + '.xml')).write_text(ET.tostring(tree, encoding='unicode'))
        except Exception as exc:
            (self.folder / (name + '.dump-error.txt')).write_text(str(exc))
        result = self.adb('exec-out', 'screencap', '-p', check=False)
        if result.returncode == 0:
            (self.folder / (name + '.png')).write_bytes(result.stdout)

    def crash(self):
        text = self.shell('logcat', '-d', '-v', 'threadtime', check=False)
        (self.folder / 'logcat.txt').write_text(text)
        return bool(re.search(r'FATAL EXCEPTION[^\n]*\n(?:[^\n]*\n){0,3}[^\n]*Process: ' + re.escape(APP) + r'[,\s]', text))

    @staticmethod
    def find(tree, suffix=None, text=None):
        return [node for node in tree.iter('node')
                if (suffix is None or node.get('resource-id', '').endswith('/' + suffix))
                and (text is None or node.get('text') == text)]

    def tap(self, node):
        coordinates = list(map(int, re.findall(r'-?\d+', node.get('bounds', ''))))
        if len(coordinates) != 4 or coordinates[2] <= coordinates[0] or coordinates[3] <= coordinates[1]:
            raise InfrastructureError('target has no visible bounds')
        self.shell('input', 'tap', (coordinates[0] + coordinates[2]) // 2,
                   (coordinates[1] + coordinates[3]) // 2)

    def wait(self, predicate, label, seconds=60, dismiss=False):
        deadline = time.monotonic() + seconds
        last = None
        while time.monotonic() < deadline:
            try:
                last = self.dump()
                result = predicate(last)
                if result:
                    return result
                if dismiss:
                    allowed_ids = {'permission_allow_button', 'permission_allow_foreground_only_button'}
                    labels = {'OK', 'Ok', 'Continue', 'Get started', 'No', 'No thanks', 'Not now', 'Later', 'Skip', 'Allow', 'ALLOW'}
                    buttons = [n for n in last.iter('node')
                               if n.get('enabled') == 'true' and n.get('clickable') == 'true'
                               and (n.get('resource-id', '').split('/')[-1] in allowed_ids
                                    or n.get('text') in labels)]
                    if buttons:
                        self.event('dismiss_startup', label=buttons[0].get('text'), id=buttons[0].get('resource-id'))
                        self.tap(buttons[0])
            except InfrastructureError:
                pass
            if self.crash():
                raise ProductFailure(f'{label}: application crashed; see logcat')
            time.sleep(0.3)
        self.save('timeout-' + re.sub(r'[^A-Za-z0-9_-]', '-', label), last)
        if last is None:
            raise InfrastructureError(f'{label}: no valid UI hierarchy could be captured')
        raise ProductFailure(f'{label}: expected UI state did not appear')

    def launch_note(self, front, tags):
        self.shell('am', 'start', '-W', '-f', '0x18000000', '-n', APP + '/.NoteEditor', '--ei', 'CALLER', '3',
                   '--es', 'CONTENTS', front + '\x1fblackbox back', '--esa', 'TAGS', ','.join(tags), timeout=90)
        self.wait(lambda tree: self.find(tree, 'CardEditorTagButton'), 'note-editor', 120, dismiss=True)
        self.save('editor-' + front)

    def open_tags(self, label):
        button = self.wait(lambda tree: self.find(tree, 'CardEditorTagButton'), 'tags-button')[0]
        self.tap(button)
        self.wait(lambda tree: self.find(tree, 'tags_dialog_tags_list'), 'tags-dialog-' + label)

    def assert_selected(self, expected, label):
        button = self.wait(lambda tree: self.find(tree, 'CardEditorTagButton'), 'selected-tags')[0]
        text = button.get('text', '')
        actual = set(re.findall(r'[a-z]+', text)) & set(ALL)
        self.event('assert_selected', step=label, expected=sorted(expected), actual=sorted(actual), text=text)
        if actual != set(expected):
            raise ProductFailure(f'{label}: visible selected tags differ: {text}')

    def assert_tags(self, selected, label):
        expected = sorted(ALL, key=lambda x: (x not in selected, x.lower()))
        tree = self.dump()
        containers = self.find(tree, 'tags_dialog_tags_list')
        if not containers:
            raise ProductFailure(f'{label}: tags list disappeared')
        rows = self.find(containers[0], 'tags_dialog_tag_item_text')
        actual = [r.get('text') for r in rows]
        self.save(label, tree)
        self.event('assert_tags', step=label, expected=expected, actual=actual)
        if actual != expected:
            raise ProductFailure(f'{label}: expected order {expected}, got {actual}')
        return tree

    def run(self, apk):
        self.adb('install', '-r', '-t', str(apk), timeout=180)
        self.shell('pm', 'clear', APP)
        for permission in ['android.permission.READ_EXTERNAL_STORAGE', 'android.permission.WRITE_EXTERNAL_STORAGE']:
            self.shell('pm', 'grant', APP, permission, check=False)
        self.shell('logcat', '-c')
        self.shell('wm', 'size', '720x1600')
        self.shell('wm', 'density', '160')
        # Fix SystemUI independently of app state before any screenshot.
        self.shell('settings', 'put', 'global', 'sysui_demo_allowed', '1', check=False)
        for extras in [('command', 'enter'), ('command', 'clock', 'hhmm', '1200'),
                       ('command', 'battery', 'level', '100', 'plugged', 'false'),
                       ('command', 'notifications', 'visible', 'false')]:
            args = ['am', 'broadcast', '-a', 'com.android.systemui.demo']
            for index in range(0, len(extras), 2):
                args.extend(['--es', extras[index], extras[index + 1]])
            self.shell(*args, check=False)
        for key in ['window_animation_scale', 'transition_animation_scale', 'animator_duration_scale']:
            self.shell('settings', 'put', 'global', key, '0')
        self.shell('input', 'keyevent', 'KEYCODE_WAKEUP')
        self.shell('input', 'keyevent', 'KEYCODE_MENU')
        self.shell('wm', 'dismiss-keyguard', check=False)

        # Public, pre-existing NoteEditor Intent extras supply ordinary note input. Saving goes through the UI.
        self.launch_note('blackbox-seed', ALL)
        # Frozen NoteEditor shows two first-use, touch-dismissable tutorial overlays. The title's
        # empty centre is outside their focal areas and has no underlying action at this resolution.
        self.save('first-use-before-dismiss')
        for _ in range(2):
            self.shell('input', 'tap', '360', '60')
            self.dump()
        self.event('dismiss_note_editor_tutorials', count=2)
        self.assert_selected(ALL, 'seed-input')
        self.tap(self.wait(lambda tree: self.find(tree, 'action_save'), 'save-seed')[0])
        self.wait(lambda tree: not any(n.get('text') == 'blackbox-seed' for n in tree.iter('node')),
                  'seed-saved', 90)
        self.event('seed_saved', registered_tags=ALL)

        self.launch_note('blackbox-target', ['programming', 'faces', 'colors'])
        self.assert_selected(SELECTED, 'initial-selected')
        self.open_tags('initial')
        self.assert_tags(SELECTED, 'initial-order')

        # Change selection in the actual dialog; reopening must sort from the new state.
        for name in ['colors', 'cars']:
            tree = self.dump()
            rows = self.find(tree, 'tags_dialog_tag_item_text', name)
            if len(rows) != 1:
                raise ProductFailure(f'cannot identify exactly one tag row {name}')
            self.tap(rows[0])
        tree = self.dump()
        positive = [n for n in tree.iter('node') if n.get('resource-id') == 'android:id/button1'
                    or n.get('resource-id', '').endswith('/md_buttonDefaultPositive')]
        if len(positive) != 1:
            raise InfrastructureError('dialog positive button was not identifiable')
        self.tap(positive[0])
        self.wait(lambda tree: self.find(tree, 'CardEditorTagButton'), 'confirmed-tags')
        self.assert_selected({'cars', 'faces', 'programming'}, 'confirmed-selected')
        self.open_tags('reopened')
        self.assert_tags({'cars', 'faces', 'programming'}, 'reopened-order')
        if self.crash():
            raise ProductFailure('application emitted a fatal exception during the walk')
        self.event('walk_passed')


def run_api(api, apk, root):
    folder = root / ('api' + str(api))
    folder.mkdir(parents=True, exist_ok=True)
    serial = 'emulator-5564'
    device = Device(serial, folder)
    executable = Path(os.environ.get('ANDROID_HOME', '/opt/android-sdk')) / 'emulator/emulator'
    if not os.access('/dev/kvm', os.W_OK):
        raise InfrastructureError('/dev/kvm is not writable; emulator walk not executed')
    sdcard = Path('/tmp/anki-blackbox-sdcard-api' + str(api) + '.img')
    sdcard.unlink(missing_ok=True)
    command([executable.parent / 'mksdcard', '512M', sdcard])
    with (folder / 'emulator.log').open('wb') as log:
        process = subprocess.Popen([str(executable), '-avd', 'tags_api' + str(api), '-port', '5564',
                                    '-no-window', '-no-audio', '-no-boot-anim', '-no-snapshot',
                                    '-gpu', 'swiftshader_indirect', '-accel', 'on', '-memory', '2048', '-cores', '2',
                                    '-sdcard', str(sdcard)],
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 360
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise InfrastructureError(f'emulator exited {process.returncode}; see emulator.log')
                ready = device.shell('getprop', 'sys.boot_completed', check=False).strip()
                if ready == '1':
                    break
                time.sleep(2)
            else:
                raise InfrastructureError('emulator boot timeout')
            actual = device.shell('getprop', 'ro.build.version.sdk').strip()
            if actual != str(api):
                raise InfrastructureError(f'expected SDK {api}, actual {actual}')
            device.event('emulator_booted', sdk=actual, serial=serial)
            device.run(apk)
            return {'api': api, 'status': 'passed', 'events': device.events}
        except ProductFailure as exc:
            device.save('failure')
            return {'api': api, 'status': 'failed', 'reason': str(exc), 'events': device.events}
        finally:
            (folder / 'events.json').write_text(json.dumps(device.events, ensure_ascii=False, indent=2) + '\n')
            try:
                device.adb('emu', 'kill', timeout=10, check=False)
            except subprocess.TimeoutExpired:
                pass
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.terminate()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apk', type=Path)
    parser.add_argument('--apis', default='21,29')
    parser.add_argument('--out', type=Path, default=Path('/logs/verifier/blackbox-tags'))
    args = parser.parse_args()
    apk_dir = Path('/workspace/testbed/AnkiDroid/build/outputs/apk/play/debug')
    apks = list(apk_dir.glob('*.apk'))
    args.out.mkdir(parents=True, exist_ok=True)
    result = {'status': 'infra_error', 'apis': [], 'scope': 'real APK UI, public Intent input and visible row assertions; no static mocks'}
    code = 2
    try:
        result['apks'] = {}
        for api in map(int, args.apis.split(',')):
            abi = {21: 'x86', 29: 'x86_64'}[api]
            if args.apk:
                apk = args.apk
            else:
                candidates = [p for p in apks if p.name.endswith('-' + abi + '-debug.apk')]
                if len(candidates) != 1:
                    raise InfrastructureError(f'exactly one freshly built {abi} Play debug APK required; found {apks}')
                apk = candidates[0]
            if not apk.is_file():
                raise InfrastructureError(f'APK missing: {apk}')
            result['apks'][str(api)] = {'abi': abi, 'file': apk.name,
                'sha256': hashlib.sha256(apk.read_bytes()).hexdigest()}
            result['apis'].append(run_api(api, apk, args.out))
        result['status'] = 'passed' if all(x['status'] == 'passed' for x in result['apis']) else 'failed'
        code = 0 if result['status'] == 'passed' else 1
    except Exception as exc:
        result['reason'] = str(exc)
        result['traceback'] = traceback.format_exc()
    (args.out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
