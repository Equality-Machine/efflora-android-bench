#!/bin/bash
# Warms the start in /workspace/testbed for offline builds: the lite debug APK, every module's existing unit tests (their
# results are recorded, not enforced), then the same build once more with a throwaway Compose setup over the start
# (compose-overlay.sh), so the Compose toolchain the task names is in the cache. The start's tree ends exactly as it was.
set -euo pipefail
cd /workspace/testbed
GRADLE=(./gradlew --console=plain --no-daemon --max-workers=4 '-Dorg.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g'
        -Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
        -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
g() {
  local attempt
  for attempt in 1 2 3; do
    "${GRADLE[@]}" "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
mkdir -p /opt/bench
g :presentation:dependencies --configuration liteDebugRuntimeClasspath > /opt/bench/start-presentation-liteDebugRuntimeClasspath.txt
g :presentation:assembleLiteDebug
# The start's own unit tests of every module (the lite debug variant; plain JVM modules: test).
g --continue -I /opt/bench/warmup.init.gradle :generator:test :generator-api:test :util:testLiteDebugUnitTest \
  :domain:testLiteDebugUnitTest :data:testLiteDebugUnitTest :presentation:testLiteDebugUnitTest \
  > /opt/bench/start-unit-tests.log 2>&1 || { tail -n 60 /opt/bench/start-unit-tests.log; exit 1; }
grep -E 'tests completed|BUILD' /opt/bench/start-unit-tests.log || true
# The Compose toolchain (Kotlin Compose compiler plugin 2.4.21, Compose BOM 2026.09.00 and the libraries next to it),
# over a throwaway copy of the build files that git restores afterwards.
bash /opt/bench/compose-overlay.sh
g :presentation:assembleLiteDebug :presentation:compileLiteDebugUnitTestKotlin
git checkout -q -- .
git clean -fdq
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
if [ -n "$(git status --porcelain)" ]; then
  git status --porcelain >&2
  echo "the warm-up left changes in the start" >&2
  exit 1
fi
