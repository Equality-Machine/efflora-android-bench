#!/bin/bash
# Verifier image warm-up: with test-deps.init.gradle in init.d, runs the start's unit tests plus throwaway
# Robolectric smoke tests (Compose rule, native graphics, MainActivity with the media service bound) and compiles
# the instrumented tests (and resolves the test platform the connected run uses), so the offline grader has every test dependency; then re-runs the smoke tests offline.
# The smoke sources are removed again and the work tree is left clean.
set -euo pipefail
cd /workspace/testbed
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
G=(--console=plain --no-daemon --max-workers=4 '-Dorg.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g')
g() {
  for attempt in 1 2 3 4 5; do
    ./gradlew "${G[@]}" "${NET[@]}" "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 30
  done
  return 1
}
mkdir -p app/src/test/java/bench/smoke app/src/androidTest/java/bench/smoke
cp /opt/bench/smoke/test/*.kt app/src/test/java/bench/smoke/
cp /opt/bench/smoke/androidTest/*.kt app/src/androidTest/java/bench/smoke/
g :app:dependencies --configuration degoogledDebugRuntimeClasspath > /opt/bench/verifier-app-degoogledDebugRuntimeClasspath.txt
g :app:dependencies --configuration degoogledDebugUnitTestRuntimeClasspath > /opt/bench/verifier-app-degoogledDebugUnitTestRuntimeClasspath.txt
g :app:dependencies --configuration degoogledDebugAndroidTestRuntimeClasspath > /opt/bench/verifier-app-degoogledDebugAndroidTestRuntimeClasspath.txt
g :app:testDegoogledDebugUnitTest :app:assembleDegoogledDebugAndroidTest
# Unified Test Platform artifacts of connected*AndroidTest (normally resolved only with a device attached).
g -I /opt/bench/resolve-utp.init.gradle :app:benchResolveUtp
mkdir -p /opt/bench/verifier-start-test-results
cp -a app/build/test-results/testDegoogledDebugUnitTest /opt/bench/verifier-start-test-results/
./gradlew --stop >/dev/null 2>&1 || true
./gradlew "${G[@]}" --offline :app:testDegoogledDebugUnitTest --tests 'bench.smoke.*' --rerun-tasks
rm -rf app/src/test/java/bench app/src/androidTest/java/bench
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
test -z "$(git status --porcelain)"
