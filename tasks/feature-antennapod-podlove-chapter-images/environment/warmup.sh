#!/bin/bash
# Warm the start commit for offline work: dependency reports, the debug builds of both flavors, the existing unit
# tests of :core (both flavors), the instrumented-test compile, and throwaway Robolectric tests in :core and :app
# (they cache the Robolectric runtime, its android-all jar and the JVM test dependencies). A failing debug build
# fails the image.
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
for c in freeDebugRuntimeClasspath playDebugRuntimeClasspath freeDebugUnitTestRuntimeClasspath; do
  g :app:dependencies --configuration $c > /opt/bench/start-app-$c.txt
done
g :core:dependencies --configuration freeDebugUnitTestRuntimeClasspath > /opt/bench/start-core-freeDebugUnitTestRuntimeClasspath.txt
g :app:assembleDebug
once :app:compileFreeDebugAndroidTestJavaWithJavac :app:compilePlayDebugAndroidTestJavaWithJavac \
  > /opt/bench/start-androidtest-compile.txt 2>&1 || echo "start androidTest compile failed" >> /opt/bench/start-androidtest-compile.txt
mkdir -p core/src/test/java/bench/warmup app/src/test/java/bench/warmup app/src/test/java/de/danoeh/antennapod/core/service/playback
cp /opt/bench/warmup-tests/WarmupCoreTest.java core/src/test/java/bench/warmup/
cp /opt/bench/warmup-tests/WarmupAppTest.java app/src/test/java/bench/warmup/
cp /opt/bench/warmup-tests/BenchWarmupServiceTest.java app/src/test/java/de/danoeh/antennapod/core/service/playback/
g :core:testFreeDebugUnitTest :core:testPlayDebugUnitTest :app:testFreeDebugUnitTest :app:testPlayDebugUnitTest \
  -I /opt/bench/warmup.init.gradle
mkdir -p /opt/bench/start-test-results
for m in core app; do
  for t in testFreeDebugUnitTest testPlayDebugUnitTest; do
    mkdir -p /opt/bench/start-test-results/$m
    cp -a $m/build/test-results/$t /opt/bench/start-test-results/$m/ || true
  done
done
# The throwaway Robolectric tests must have run and passed in both modules (they prove the offline JVM test stack).
for f in core/build/test-results/testFreeDebugUnitTest/TEST-bench.warmup.WarmupCoreTest.xml \
         app/build/test-results/testFreeDebugUnitTest/TEST-bench.warmup.WarmupAppTest.xml \
         app/build/test-results/testFreeDebugUnitTest/TEST-de.danoeh.antennapod.core.service.playback.BenchWarmupServiceTest.xml; do
  grep -q 'failures="0" errors="0"' "$f" || { echo "warm-up test failed: $f" >&2; cat "$f" >&2; exit 1; }
done
rm -rf core/src/test/java/bench app/src/test
# Keep the Robolectric runtime jar for offline grading
mkdir -p /opt/bench/robolectric-deps
find /root/.m2/repository/org/robolectric -name 'android-all-*.jar' -exec cp {} /opt/bench/robolectric-deps/ \;
ls -la /opt/bench/robolectric-deps
test -s /opt/bench/robolectric-deps/android-all-9-robolectric-4913185-2.jar
# Start APK identity, compared by the requirements check (application ID, version and SDK levels)
/opt/android-sdk/build-tools/28.0.3/aapt dump badging app/build/outputs/apk/free/debug/app-free-debug.apk \
  > /opt/bench/start-badging-free-debug.txt
find . -type d \( -name build -o -name .gradle \) -prune -exec rm -rf {} +
rm -f app/src/main/assets/LICENSE.txt local.properties
test -z "$(git status --porcelain)" || { git status --porcelain >&2; exit 1; }
