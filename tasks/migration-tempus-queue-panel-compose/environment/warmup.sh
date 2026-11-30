#!/bin/bash
# Warms the offline Gradle cache on the start commit: dependency reports (recorded for the graders), the debug
# build of both flavors, and the existing JVM unit tests of the degoogled debug variant. A failing build or a
# failing unit test fails the image.
set -euo pipefail
cd /workspace/testbed
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() {
  ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" '-Dorg.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g' "$@"
}
g() {
  for attempt in 1 2 3 4 5; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 30
  done
  return 1
}
for c in degoogledDebugRuntimeClasspath tempusDebugRuntimeClasspath degoogledReleaseRuntimeClasspath \
         tempusReleaseRuntimeClasspath degoogledDebugUnitTestRuntimeClasspath; do
  g :app:dependencies --configuration $c > /opt/bench/start-app-$c.txt
done
g :app:assembleDegoogledDebug :app:assembleTempusDebug
g :app:testDegoogledDebugUnitTest
mkdir -p /opt/bench/start-test-results
cp -a app/build/test-results/testDegoogledDebugUnitTest /opt/bench/start-test-results/
# Offline re-run: proves the cache is complete for the grader's commands.
./gradlew --stop >/dev/null 2>&1 || true
/opt/bench/build.sh
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
test -z "$(git status --porcelain)"
