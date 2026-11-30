#!/bin/bash
# Warm the start commit for offline work: the debug builds of both flavors, the unit-test and instrumented-test
# compiles of the graded foss flavor, and one run of the start's own unit tests (the start uses Robolectric itself,
# so this also caches the android-all runtimes its tests ask for). Failing start tests do not fail the image;
# a failing build does. The working tree is left exactly at the start commit.
set -euo pipefail
cd /workspace/testbed
# Build-time downloads occasionally lose the connection: retry inside Gradle with backoff, and a few times outside.
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() {
  ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" "$@"
}
g() {
  for attempt in 1 2 3; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 20
  done
  return 1
}
UNIT=(:app:testFossDebugUnitTest :feature:ui:testFossDebugUnitTest :core:domain:testDebugUnitTest
      :core:database:testDebugUnitTest :core:common:testDebugUnitTest :core:datastore:testDebugUnitTest
      :core:ui:testDebugUnitTest)
g :app:assembleFossDebug :app:assembleFullDebug
g :app:assembleFossDebugAndroidTest
# The start's unit tests, once, online (Robolectric fetches its android-all runtimes from the Maven Central mirror
# into /root/.m2): results are only recorded here.
g "${UNIT[@]}" --continue -I /opt/bench/warmup.init.gradle || echo "start unit tests reported failures (recorded only)"
mkdir -p /opt/bench/start-unit-results
find . -path '*/build/test-results/*' -name 'TEST-*.xml' -exec cp {} /opt/bench/start-unit-results/ \;
ls /opt/bench/start-unit-results | wc -l
./gradlew --stop >/dev/null 2>&1 || true
git clean -ffdXq
test -z "$(git status --porcelain --ignored)"
