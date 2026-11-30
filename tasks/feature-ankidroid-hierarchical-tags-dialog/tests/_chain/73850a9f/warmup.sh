#!/bin/bash
# Warms the start commit so that agents and the grader can work offline: dependency reports (kept as the start
# baseline), the play debug APK, ktlint, and the full unit-test run of the app (which also caches the Robolectric
# runtime jars). A failing debug build or a failing test task fails the image; test results are recorded only.
set -euo pipefail
cd /workspace/testbed
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() {
  ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" "$@"
}
g() {
  for attempt in 1 2 3 4 5; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 30
  done
  return 1
}
for c in playDebugRuntimeClasspath playDebugUnitTestRuntimeClasspath; do
  g :AnkiDroid:dependencies --configuration "$c" > "/opt/bench/start-AnkiDroid-$c.txt"
done
g :AnkiDroid:assemblePlayDebug
# The repository's own Kotlin style check; the start result is recorded, not enforced.
once ktlintCheck > /opt/bench/start-ktlint.txt 2>&1 || echo "start ktlintCheck failed" >> /opt/bench/start-ktlint.txt
g :AnkiDroid:testPlayDebugUnitTest -I /opt/bench/warmup.init.gradle
mkdir -p /opt/bench/start-test-results
cp -a AnkiDroid/build/test-results/testPlayDebugUnitTest /opt/bench/start-test-results/
python3 - <<'EOF'
import glob, xml.etree.ElementTree as ET
tests = failed = 0
for path in glob.glob('/opt/bench/start-test-results/testPlayDebugUnitTest/*.xml'):
    root = ET.parse(path).getroot()
    tests += int(root.get('tests'))
    failed += int(root.get('failures')) + int(root.get('errors'))
print(f'start unit tests: {tests} run, {failed} failed', flush=True)
if tests < 1000:
    raise SystemExit('start unit tests did not run')
EOF
# Robolectric runtime jars for offline runs (robolectric.offline + robolectric.dependency.dir)
mkdir -p /opt/bench/robolectric-deps
find /root/.m2/repository/org/robolectric -name 'android-all*.jar' -exec cp {} /opt/bench/robolectric-deps/ \;
ls -la /opt/bench/robolectric-deps
test "$(ls /opt/bench/robolectric-deps | wc -l)" -ge 2
# Start APK identity, compared at grading time (application ID, version, SDK levels)
apk=$(ls AnkiDroid/build/outputs/apk/play/debug/*.apk | head -1)
/opt/android-sdk/build-tools/30.0.3/aapt dump badging "$apk" > /opt/bench/start-badging-playDebug.txt
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
# leftovers of the test run (e.g. AnkiDroid/ACRA-INSTALLATION) are ignored, untracked files
git clean -ffdXq
test -z "$(git status --porcelain --ignored)"
