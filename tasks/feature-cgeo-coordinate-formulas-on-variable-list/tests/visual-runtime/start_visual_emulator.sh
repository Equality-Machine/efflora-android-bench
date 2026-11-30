#!/bin/bash
# Source this file before the task's genuine adb screenshot fixture.
# Builds use their original JAVA_HOME/ANDROID_HOME; only capture uses the independent runtime.
bench_start_visual_emulator() {
  local visual_sdk=/opt/bench-visual-sdk
  local visual_logs=/logs/verifier/visual/runtime
  mkdir -p "$visual_logs"
  if [ ! -x "$visual_sdk/emulator/emulator" ]; then
    echo "visual emulator runtime is absent" >> /logs/verifier/INFRA_ERROR
    return 1
  fi
  export PATH="$visual_sdk/platform-tools:$visual_sdk/emulator:$PATH"
  export ANDROID_AVD_HOME=/opt/bench-visual-avds
  export ANDROID_SERIAL=emulator-5564
  local visual_acceleration=off
  if [ -c /dev/kvm ] && [ -r /dev/kvm ] && [ -w /dev/kvm ]; then
    visual_acceleration=on
  fi
  printf 'acceleration=%s\nserial=%s\n' "$visual_acceleration" "$ANDROID_SERIAL" > "$visual_logs/runtime-selection.txt"
  adb start-server > "$visual_logs/adb.log" 2>&1 || return 1
  if ! adb -s "$ANDROID_SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' | grep -qx 1; then
    ANDROID_HOME="$visual_sdk" ANDROID_SDK_ROOT="$visual_sdk" "$visual_sdk/emulator/emulator" -avd bench_visual -port 5564 -no-window -no-audio \
      -no-boot-anim -no-snapshot -no-metrics -gpu swiftshader_indirect -accel "$visual_acceleration" -cores 4 -memory 2048 \
      > "$visual_logs/emulator.log" 2>&1 < /dev/null &
    echo "$!" > "$visual_logs/emulator.pid"
    local ready=0
    local iteration
    for iteration in $(seq 1 180); do
      if adb -s "$ANDROID_SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' | grep -qx 1; then ready=1; break; fi
      if ! kill -0 "$(cat "$visual_logs/emulator.pid")" 2>/dev/null; then break; fi
      sleep 2
    done
    if [ "$ready" != 1 ]; then
      echo "visual emulator boot unavailable; inspect visual/runtime/emulator.log" >> /logs/verifier/INFRA_ERROR
      return 1
    fi
  fi
  adb shell settings put global window_animation_scale 0 >/dev/null
  adb shell settings put global transition_animation_scale 0 >/dev/null
  adb shell settings put global animator_duration_scale 0 >/dev/null
  adb shell settings put secure show_ime_with_hard_keyboard 0 >/dev/null
  adb shell input keyevent 82 >/dev/null
  adb shell getprop > "$visual_logs/device-properties.txt"
}
bench_start_visual_emulator
