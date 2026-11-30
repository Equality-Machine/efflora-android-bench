#!/bin/bash
# Warm the start commit's own builds into the Gradle cache (online, through the build kit's mirrors and the shipped
# jitpack folder): the debug app, the dependency reports, the instrumented test APKs (compiled only) and the unit tests
# of every module that has them (run once, so that Robolectric's android-all jars land in /root/.m2). A failing app
# build fails the image; the start's own test results are only recorded. Then the app once more offline.
set -euo pipefail
cd /workspace/testbed
G=(./gradlew --console=plain --no-daemon --max-workers=4
   -Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
   -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
g() {
  for attempt in 1 2 3; do
    "${G[@]}" "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
g :app-ose:assembleOseDebug
g :app-ose:dependencies buildEnvironment :app-ose:buildEnvironment :core:buildEnvironment > /dev/null
# every module, also those the app does not use (the feature flag templates, the preconfigured settings API): their
# debug builds and instrumented test APKs
g assembleDebug assembleDebugAndroidTest
mkdir -p /opt/bench/start-tests
status=0
# the unit tests of every module (most have none; their test tasks still resolve the test classpaths)
"${G[@]}" -I /opt/bench/warmup.init.gradle --continue testDebugUnitTest \
  > /opt/bench/start-tests/unit-tests.log 2>&1 || status=$?
echo "start unit tests: gradle exited $status" >> /opt/bench/start-tests/unit-tests.log
tail -n 30 /opt/bench/start-tests/unit-tests.log
ls /root/.m2/repository/org/robolectric/android-all-instrumented/
# the offline build the grading runs first
./gradlew :app-ose:assembleOseDebug --offline --console=plain --no-daemon --max-workers=4
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
git status --porcelain --ignored > /tmp/leftover.txt
if [ -s /tmp/leftover.txt ]; then cat /tmp/leftover.txt; exit 1; fi
rm -f /tmp/leftover.txt
