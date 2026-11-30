"""Cloud-only owned JDWP forward from actual package PID; no enumeration gate.

Every PID is observed from the actual APK's package while the actual selected
instrumentation process is running. A forward never substitutes for SocketAttach
or public LoadParams entry/getter evidence.
"""
import json
from pathlib import Path
import time


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


class OwnedTargetTransport:
    def __init__(self, adb, serial, port, app_package, instrumentation_runner, native, directory, actual_apk_identity):
        self.adb, self.serial, self.port = adb, serial, str(port)
        self.app_package, self.native = app_package, native
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        if actual_apk_identity.get('app_package') != app_package or not instrumentation_runner.startswith(actual_apk_identity.get('test_package', '') + '/'):
            raise RuntimeError('INFRA_ERROR: actual APK/package/instrumentation identity mismatch')
        self.sequence, self.pid, self.created = 0, None, False
        self.info = {'actual_app_package': app_package,
                     'actual_instrumentation_runner': instrumentation_runner,
                     'actual_apk_identity_record': actual_apk_identity,
                     'serial': serial, 'local_port': 'tcp:' + self.port,
                     'enumeration_required': False, 'enumeration_invoked': False,
                     'actual_pid_observations': [], 'owned_forward_created': False,
                     'owned_forward_removed_or_absence_verified': False,
                     'status': 'PREPARED_NOT_ATTACHED', 'started_unix_ns': time.time_ns()}
        self.save()

    def save(self):
        write_json(self.directory / 'transport-result.json', self.info)

    def command(self, label, arguments, timeout=15):
        self.sequence += 1
        prefix = self.directory / f'{self.sequence:03d}-{label}'
        started = time.time_ns()
        try:
            result = self.adb(*arguments, timeout=timeout, check=False)
        except Exception as error:
            # Timeout stdout/stderr are real partial output, never reconstructed values.
            stdout, stderr = getattr(error, 'stdout', None), getattr(error, 'stderr', None)
            def raw(value):
                return value if isinstance(value, bytes) else (value or '').encode()
            prefix.with_suffix('.stdout.raw').write_bytes(raw(stdout))
            prefix.with_suffix('.stderr.raw').write_bytes(raw(stderr))
            write_json(prefix.with_suffix('.command.json'), {'adb_arguments': list(arguments),
                'serial': self.serial, 'started_unix_ns': started, 'ended_unix_ns': time.time_ns(),
                'timeout_seconds': timeout, 'error': repr(error)})
            raise
        prefix.with_suffix('.stdout.raw').write_bytes(result.stdout.encode())
        prefix.with_suffix('.stderr.raw').write_bytes(result.stderr.encode())
        record = {'adb_arguments': list(arguments), 'serial': self.serial,
                  'started_unix_ns': started, 'ended_unix_ns': time.time_ns(),
                  'timeout_seconds': timeout, 'exit_code': result.returncode,
                  'stdout': result.stdout, 'stderr': result.stderr}
        write_json(prefix.with_suffix('.command.json'), record)
        return result, record

    def observe_pid(self, label, timeout=8):
        result, record = self.command(label, ('shell', 'pidof', self.app_package), timeout)
        self.info['actual_pid_observations'].append(record)
        self.save()
        values = result.stdout.strip().split()
        if result.returncode == 0 and len(values) == 1 and values[0].isdigit() and int(values[0]) > 0:
            return values[0]
        return None

    def require_same_pid(self, label):
        if self.pid is None or self.observe_pid(label) != self.pid:
            raise RuntimeError('INFRA_ERROR: actual target package PID identity changed or became ambiguous')
        if self.native.poll() is not None:
            raise RuntimeError('INFRA_ERROR: owned instrumentation process ended before target verification')

    def forward_list(self, label):
        result, record = self.command(label, ('forward', '--list'))
        if result.returncode != 0:
            raise RuntimeError('INFRA_ERROR: cannot inspect actual ADB forward list')
        entries = [line.split() for line in result.stdout.splitlines() if line.strip()]
        if any(len(entry) != 3 for entry in entries):
            raise RuntimeError('INFRA_ERROR: unknown actual ADB forward list representation')
        return entries, record

    def open(self, startup_timeout_seconds=60):
        try:
            deadline = time.monotonic() + startup_timeout_seconds
            while time.monotonic() < deadline:
                if self.native.poll() is not None:
                    raise RuntimeError('INFRA_ERROR: owned debug-wait instrumentation ended before actual PID discovery')
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                self.pid = self.observe_pid('actual-package-pidof', timeout=min(8, remaining))
                if self.pid is not None:
                    break
                time.sleep(min(0.1, max(0, deadline - time.monotonic())))
            if self.pid is None:
                raise RuntimeError('INFRA_ERROR: actual package pidof did not produce one real PID')
            self.info['selected_actual_package_pid'] = self.pid
            self.require_same_pid('pidof-confirm-before-forward')
            entries, before = self.forward_list('forward-list-before')
            if any(entry[1] == 'tcp:' + self.port for entry in entries):
                raise RuntimeError('INFRA_ERROR: requested local port already has an unowned forward; no rebind/remove')
            # --no-rebind prevents replacing somebody else's mapping after the before-list check.
            result, created = self.command('create-owned-forward',
                ('forward', '--no-rebind', 'tcp:' + self.port, 'jdwp:' + self.pid))
            if result.returncode != 0:
                raise RuntimeError('INFRA_ERROR: actual owned JDWP forward creation failed')
            self.created = True
            self.info['owned_forward_created'] = True
            self.info['actual_forward_created_unix_ns'] = time.time_ns()
            self.save()
            expected = [self.serial, 'tcp:' + self.port, 'jdwp:' + self.pid]
            entries, after = self.forward_list('forward-list-after-create')
            if expected not in entries:
                raise RuntimeError('INFRA_ERROR: created actual JDWP mapping was not present in forward list')
            self.require_same_pid('pidof-confirm-after-forward')
            self.info.update(status='ACTUAL_PID_AND_FORWARD_VERIFIED_NOT_ATTACHED',
                             expected_owned_forward=expected)
            self.save()
            return self.pid
        except Exception as error:
            self.info.update(status='TRANSPORT_INFRA_OR_ADAPTATION', error=repr(error))
            self.save()
            raise

    def after_actual_attach(self):
        # Called only after this fresh JDI controller wrote actual SocketAttach/class-scan ready.
        self.require_same_pid('pidof-confirm-after-controller-ready')
        self.info.update(status='ACTUAL_CONTROLLER_READY_PID_RECHECKED',
                         actual_controller_ready_verified_unix_ns=time.time_ns())
        self.save()

    def close(self):
        try:
            if not self.created:
                self.info['forward_cleanup_status'] = 'NOT_CREATED_NO_REMOVAL_NEEDED'
                return self.info
            expected = [self.serial, 'tcp:' + self.port, 'jdwp:' + self.pid]
            entries, before = self.forward_list('forward-list-before-owned-cleanup')
            local = [entry for entry in entries if entry[1] == 'tcp:' + self.port]
            if not local:
                self.info.update(forward_cleanup_status='OWNED_MAPPING_ALREADY_ABSENT_CONFIRMED',
                                 owned_forward_removed_or_absence_verified=True)
            elif local == [expected]:
                result, removed = self.command('remove-owned-forward', ('forward', '--remove', 'tcp:' + self.port))
                self.info['forward_cleanup_exit_code'] = result.returncode
                if result.returncode != 0:
                    raise RuntimeError('INFRA_ERROR: owned forward removal failed')
                entries, after = self.forward_list('forward-list-after-owned-cleanup')
                if expected in entries:
                    raise RuntimeError('INFRA_ERROR: owned mapping still present after removal')
                self.info.update(forward_cleanup_status='OWNED_MAPPING_REMOVED_AND_ABSENCE_VERIFIED',
                                 owned_forward_removed_or_absence_verified=True)
            else:
                raise RuntimeError('INFRA_ERROR: local forward ownership changed; refusing unowned removal')
        except Exception as error:
            self.info.update(forward_cleanup_status='CLEANUP_INFRA_OR_ADAPTATION', cleanup_error=repr(error),
                             owned_forward_removed_or_absence_verified=False)
        finally:
            self.info['cleanup_finished_unix_ns'] = time.time_ns()
            self.save()
        return self.info
