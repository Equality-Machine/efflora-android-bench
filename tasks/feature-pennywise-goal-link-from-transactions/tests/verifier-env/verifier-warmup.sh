#!/bin/bash
# Verifier image build: warms the grading Gradle snapshot (/opt/bench/gradle-home, which already holds the start's
# cache and the mirror init script) with the test dependencies of test-deps.init.gradle, caches the Robolectric
# runtime jars for offline use, then checks offline that the start's unit tests plus the smoke tests pass with the
# injected dependencies and that the instrumented tests compile.
set -euo pipefail
export GRADLE_USER_HOME=/opt/bench/gradle-home
cd /workspace/testbed
OUT=/opt/bench/verifier-warmup
mkdir -p "$OUT" /opt/bench/robolectric-deps
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() { ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" "$@"; }
g() {
  for attempt in 1 2 3 4 5; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 20
  done
  return 1
}
mkdir -p app/src/test/java/bench/warmup app/src/androidTest/java/bench/warmup
cp /opt/bench/verifier-env/warmup/WarmupRobolectricTest.kt /opt/bench/verifier-env/warmup/WarmupHiltTest.kt app/src/test/java/bench/warmup/
cp /opt/bench/verifier-env/warmup/WarmupInstrumentedTest.kt app/src/androidTest/java/bench/warmup/
# Online: download the test dependencies and Robolectric's Android runtime jars.
BENCH_ROBOLECTRIC_ONLINE=true g :app:testStandardDebugUnitTest --tests 'bench.warmup.*'
g :app:assembleStandardDebugAndroidTest
# The connected-test task resolves AGP's test platform (UTP) only when it runs; with no device it then stops at
# "No connected devices", which is all the image build can do (there is no emulator during docker build).
for attempt in 1 2 3; do
  once :app:connectedStandardDebugAndroidTest > "$OUT/connected-online.txt" 2>&1 || true
  grep -q 'No connected devices' "$OUT/connected-online.txt" && break
  sleep 20
done
grep -q 'No connected devices' "$OUT/connected-online.txt"
find /root/.m2/repository/org/robolectric -name '*.jar' -exec cp {} /opt/bench/robolectric-deps/ \;
ls -la /opt/bench/robolectric-deps
ls /opt/bench/robolectric-deps | grep -q '^android-all-instrumented-16-'
ls /opt/bench/robolectric-deps | grep -q '^android-all-instrumented-15-'
# Offline, as at grading: every unit test of the app (the start's and the smoke tests) and the instrumented build.
rm -rf app/build/test-results
once :app:testStandardDebugUnitTest --offline
once :app:assembleStandardDebugAndroidTest --offline
once :app:connectedStandardDebugAndroidTest --offline > "$OUT/connected-offline.txt" 2>&1 || true
grep -q 'No connected devices' "$OUT/connected-offline.txt"
cp -a app/build/test-results/testStandardDebugUnitTest app/build/warmup-compose.png "$OUT/"
python3 - "$OUT/testStandardDebugUnitTest" <<'EOF'
import glob, re, sys
total = failed = 0
for path in glob.glob(sys.argv[1] + '/*.xml'):
    m = re.search(r'tests="(\d+)" skipped="\d+" failures="(\d+)" errors="(\d+)"', open(path).read())
    total += int(m[1]); failed += int(m[2]) + int(m[3])
print(f'verifier warm-up: {total} unit tests, {failed} failed')
assert total > 590 and failed == 0
EOF
test -s "$OUT/warmup-compose.png"
./gradlew --stop >/dev/null 2>&1 || true
rm -rf app/src/test/java/bench app/src/androidTest/java/bench /root/.m2
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
rm -rf "$GRADLE_USER_HOME/daemon" "$GRADLE_USER_HOME/.tmp"
test -z "$(git status --porcelain)"
