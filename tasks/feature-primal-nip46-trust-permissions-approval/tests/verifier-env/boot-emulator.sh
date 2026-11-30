#!/bin/bash
# Boot the grading AVD the way the official evaluator does (cold, wiped, headless) and wait for boot_completed.
set -u
AVD=${EMULATOR_NAME:-test_emulator_35}
nohup "$ANDROID_HOME/emulator/emulator" -avd "$AVD" -no-snapshot -wipe-data -no-window > /tmp/emulator.log 2>&1 &
adb wait-for-device
for _ in $(seq 1 120); do
  [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && { echo "emulator $AVD booted"; exit 0; }
  sleep 5
done
echo "emulator $AVD did not boot" >&2
tail -n 30 /tmp/emulator.log >&2
exit 1
