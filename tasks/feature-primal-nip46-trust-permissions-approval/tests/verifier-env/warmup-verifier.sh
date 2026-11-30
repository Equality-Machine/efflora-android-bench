#!/bin/bash
# Grading image only: with the test-dependency init script in place, cache everything the hidden tests may use and
# prove it works offline: a Robolectric + Hilt + Compose native-graphics screenshot test in :app, the account
# modules' host/desktop test classpaths, and the instrumented-test APKs (run on the emulator when /dev/kvm exists).
set -euo pipefail
cd /workspace/testbed
KMP_MODULES=(data/account/local data/account/remote data/account/repository domain/account)
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
g() {
  for attempt in 1 2 3 4; do
    ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
mkdir -p app/src/test/kotlin/bench/verifiersmoke app/src/androidTest/kotlin/bench/verifiersmoke
cp /opt/bench/verifier/VerifierSmokeTest.kt app/src/test/kotlin/bench/verifiersmoke/
cp /opt/bench/verifier/VerifierDeviceSmokeTest.kt app/src/androidTest/kotlin/bench/verifiersmoke/
tasks=(:app:testAospDebugUnitTest --tests bench.verifiersmoke.VerifierSmokeTest :app:assembleAospDebugAndroidTest)
for m in "${KMP_MODULES[@]}"; do
  mkdir -p "$m/src/commonTest/kotlin/bench/warmup"
  cp /opt/bench/WarmupKmpTest.kt "$m/src/commonTest/kotlin/bench/warmup/WarmupKmpTest.kt"
  tasks+=(":${m//\//:}:desktopTest" ":${m//\//:}:testAndroidHostTest")
done
g "${tasks[@]}"
# the instrumented-test runner's own artifacts (resolved only when connected tests run; no device while building)
g -I /opt/bench/verifier/utp-warmup.init.gradle :app:benchResolveTestPlatform
# offline, as in grading
rm -f /tmp/bench-verifier-smoke.png
./gradlew --offline --console=plain --no-daemon --max-workers=4 :app:testAospDebugUnitTest \
  --tests bench.verifiersmoke.VerifierSmokeTest --rerun 2>&1 | tail -n 5
test -s /tmp/bench-verifier-smoke.png
cp /tmp/bench-verifier-smoke.png /opt/bench/verifier/
if [ -e /dev/kvm ]; then
  bash /opt/bench/verifier/boot-emulator.sh
  ./gradlew --offline --console=plain --no-daemon :app:connectedAospDebugAndroidTest > /opt/bench/verifier/device-smoke.txt 2>&1 || \
    echo "device smoke failed" >> /opt/bench/verifier/device-smoke.txt
  adb emu kill || true
else
  echo "no /dev/kvm while building: the instrumented smoke test was compiled, not run" > /opt/bench/verifier/device-smoke.txt
fi
./gradlew --stop >/dev/null 2>&1 || true
rm -rf app/src/test/kotlin/bench app/src/androidTest
for m in "${KMP_MODULES[@]}"; do rm -rf "$m/src/commonTest/kotlin/bench"; done
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
rm -f release.properties
rm -rf /tmp/* /root/.gradle/daemon /root/.gradle/.tmp /root/.kotlin
test -z "$(git status --porcelain)"
