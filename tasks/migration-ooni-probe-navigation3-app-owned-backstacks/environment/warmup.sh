#!/bin/bash
# Warm the start commit's Gradle cache for offline work: both Android flavours the build selects by task name
# (fdroid when a requested task names "Fdroid", full otherwise), the desktop app, the start's own JVM tests and the
# compile of the start's own instrumented tests, then the same builds once more offline. Mirrors sometimes answer
# "not found" for an artifact the first time, and the desktop natives (pom packaging) then come without their jar:
# a failed attempt is retried with --refresh-dependencies, and the two jars are checked at the end.
set -euo pipefail
cd /workspace/testbed
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
once() {
  ./gradlew --console=plain --no-daemon --max-workers=8 "${NET[@]}" -I /opt/bench/warmup.init.gradle "$@"
}
g() {
  local attempt
  for attempt in 1 2 3 4; do
    if [ "$attempt" = 1 ]; then once "$@" && return 0; else once --refresh-dependencies "$@" && return 0; fi
    echo "warmup: gradle attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
# A requested task naming "Fdroid" drops the Sentry SDK from :composeApp's common code, which the desktop code needs:
# the desktop app and its tests build only in invocations without fdroid tasks (the full flavour).
FDROID=(:androidApp:assembleFdroidDebug :androidApp:assembleFdroidDebugAndroidTest :androidApp:testFdroidDebugUnitTest)
FULL=(:androidApp:assembleFullDebug :androidApp:assembleFullDebugAndroidTest :androidApp:testFullDebugUnitTest
      :composeApp:desktopTest :desktopApp:test :desktopApp:compileKotlin :androidApp:benchResolveDeviceTestTools)
g "${FDROID[@]}"
g "${FULL[@]}"
# ktlint resolves its engine when it runs; the start's own result does not matter here
once :composeApp:ktlintCheck :androidApp:ktlintCheck :desktopApp:ktlintCheck --continue > /tmp/ktlint.log 2>&1 || true
for jar in oonimkall-linux-3.31.1.jar passport-linux-0.1.8.jar; do
  test -n "$(find /root/.gradle/caches/modules-2 -name "$jar" -size +1M)" || { echo "warmup: $jar missing" >&2; exit 1; }
done
# The same builds offline, from clean outputs
find . -type d \( -name build -o -name .kotlin \) -not -path './.git/*' -prune -exec rm -rf {} +
once --offline "${FDROID[@]}"
once --offline "${FULL[@]}"
./gradlew --stop >/dev/null 2>&1 || true
find . -type d \( -name build -o -name .kotlin -o -name .gradle \) -not -path './.git/*' -prune -exec rm -rf {} +
