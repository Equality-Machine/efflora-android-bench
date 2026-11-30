#!/bin/bash
# Warms the start commit for offline work: the dependency reports, the standard debug app, the existing app unit
# tests and the parser-core JVM tests. A failing app build or app unit-test run fails the image.
set -euo pipefail
cd /workspace/testbed
# Build-time downloads occasionally lose the TLS handshake: retry inside Gradle with backoff, and up to five times outside.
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
for c in standardDebugRuntimeClasspath standardDebugUnitTestRuntimeClasspath; do
  g -q :app:dependencies --configuration $c > /opt/bench/start-app-$c.txt
done
g :app:assembleStandardDebug
g :app:testStandardDebugUnitTest
mkdir -p /opt/bench/start-test-results
cp -a app/build/test-results/testStandardDebugUnitTest /opt/bench/start-test-results/
# parser-core's own JVM tests (the upstream gate runs them too); recorded only.
once :parser-core:jvmTest > /opt/bench/start-parser-core-tests.txt 2>&1 || echo "start parser-core jvmTest failed" >> /opt/bench/start-parser-core-tests.txt
# Start APK identity (application ID, version, SDK levels), compared by the grader's static checks.
apk=$(ls app/build/outputs/apk/standard/debug/*universal*.apk | head -1)
"$(ls -d /opt/android-sdk/build-tools/* | sort -V | tail -1)/aapt2" dump badging "$apk" > /opt/bench/start-badging-standardDebug.txt
grep -q "^package: name='com.pennywiseai.tracker.debug'" /opt/bench/start-badging-standardDebug.txt
./gradlew --stop >/dev/null 2>&1 || true
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
test -z "$(git status --porcelain)"
