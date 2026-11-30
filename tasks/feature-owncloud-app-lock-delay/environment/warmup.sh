#!/bin/bash
# Warm the start commit: dependency reports, the debug build, ktlint, the androidTest compile, the existing unit
# tests of every module plus a throwaway Robolectric test (caches the Robolectric runtime and the JVM UI test
# dependencies). A failing debug build, a failing app unit test or a failing warm-up test fails the image.
set -euo pipefail
cd /workspace/testbed
# Build-time downloads occasionally lose the TLS handshake: retry inside Gradle with backoff, and up to five times outside.
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() {
  python3 /opt/bench/net.py run ./gradlew --console=plain --no-daemon --max-workers=2 "${NET[@]}" \
    '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1g' "$@"
}
g() {
  for attempt in 1 2 3 4 5; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 30
  done
  return 1
}
for c in debugRuntimeClasspath releaseRuntimeClasspath debugUnitTestRuntimeClasspath; do
  g :owncloudApp:dependencies --configuration $c > /opt/bench/start-owncloudApp-$c.txt
done
g :owncloudApp:assembleDebug
# ktlint (the repository's own Kotlin style check); the start result is recorded, not enforced here.
once :owncloudApp:ktlintCheck > /opt/bench/start-ktlint.txt 2>&1 || echo "start ktlintCheck failed" >> /opt/bench/start-ktlint.txt
# Compile the instrumented tests too, so their dependencies are cached for agents that touch them.
once :owncloudApp:compileDebugAndroidTestKotlin > /opt/bench/start-androidtest-compile.txt 2>&1 || \
  echo "start androidTest compile failed" >> /opt/bench/start-androidtest-compile.txt
# Unit tests of the other modules (recorded only).
once :owncloudDomain:testDebugUnitTest :owncloudData:testDebugUnitTest -I /opt/bench/warmup.init.gradle \
  > /opt/bench/start-module-tests.txt 2>&1 || echo "start module unit tests failed" >> /opt/bench/start-module-tests.txt
mkdir -p owncloudApp/src/test/java/bench/warmup
cp /opt/bench/WarmupTest.kt owncloudApp/src/test/java/bench/warmup/WarmupTest.kt
g :owncloudApp:testDebugUnitTest -I /opt/bench/warmup.init.gradle
mkdir -p /opt/bench/start-test-results
cp -a owncloudApp/build/test-results/testDebugUnitTest /opt/bench/start-test-results/
rm -rf owncloudApp/src/test/java/bench
# Every start unit test and the warm-up test must pass (the warm-up proves the app starts under Robolectric).
python3 /opt/bench/check_results.py /opt/bench/start-test-results/testDebugUnitTest
# Keep the Robolectric runtime jars for offline grading
mkdir -p /opt/bench/robolectric-deps
find /root/.m2/repository/org/robolectric -name 'android-all*.jar' -exec cp {} /opt/bench/robolectric-deps/ \;
ls -la /opt/bench/robolectric-deps
ls /opt/bench/robolectric-deps | grep -q jar
# Start APK identity, compared by validate (applicationId and SDK levels)
apk=$(ls owncloudApp/build/outputs/apk/debug/*.apk | head -1)
/opt/android-sdk/build-tools/30.0.3/aapt dump badging "$apk" > /opt/bench/start-badging-debug.txt
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
test -z "$(git status --porcelain)"
