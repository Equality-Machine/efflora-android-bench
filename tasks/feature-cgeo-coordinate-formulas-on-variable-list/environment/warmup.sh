#!/bin/bash
# Warm the start commit for offline work: dependency reports, the debug APK, the JVM unit tests (results kept as the
# start record), checkstyle. A failing debug build or a failing unit-test run fails the image.
set -euo pipefail
cd /workspace/testbed
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() {
  ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" '-Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=1g' "$@"
}
g() {
  for attempt in 1 2 3 4 5; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 30
  done
  return 1
}
for c in basicDebugRuntimeClasspath basicDebugUnitTestRuntimeClasspath; do
  g :main:dependencies --configuration $c > /opt/bench/start-main-$c.txt
done
g :main:assembleBasicDebug
# Start APK identity (application ID and SDK levels), compared by the requirement checks.
/opt/android-sdk/build-tools/30.0.2/aapt dump badging main/build/outputs/apk/basic/debug/cgeo-debug.apk \
  > /opt/bench/start-badging-debug.txt
grep -q "package: name='cgeo.geocaching'" /opt/bench/start-badging-debug.txt
g :main:testBasicDebugUnitTest -I /opt/bench/warmup.init.gradle
mkdir -p /opt/bench/start-test-results
cp -a main/build/test-results/testBasicDebugUnitTest /opt/bench/start-test-results/
# The repository's own style check (recorded only; caches the checkstyle tool for offline use).
once :main:checkstyle > /opt/bench/start-checkstyle.txt 2>&1 || echo "start checkstyle failed" >> /opt/bench/start-checkstyle.txt
# Offline check: the same build again without network must still work.
once --offline :main:compileBasicDebugUnitTestJavaWithJavac
find . -type d \( -name build -o -name .gradle -o -name build-cache \) -prune -exec rm -rf {} +
rm -f main/usage.txt
test -z "$(git status --porcelain --ignored --untracked-files=all)" || \
  { git status --porcelain --ignored --untracked-files=all; exit 1; }
