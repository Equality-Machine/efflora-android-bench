#!/bin/bash
# Warms the start commit so that the graded tasks build offline: the app's internalDebug Kotlin compile (pulls in
# every module the app depends on) and the unit tests of duckchat-impl and duckchat-store (their test
# dependencies and the Robolectric runtime the start's own tests use). The start must compile and its unit
# tests of these two modules must pass; the results are kept in /opt/bench/start-test-results.
set -euo pipefail
cd /workspace/testbed

once() {
  ./gradlew --console=plain \
    -Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000 \
    -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000 "$@"
}
g() {
  local attempt
  for attempt in 1 2 3; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2
    sleep 30
  done
  return 1
}

g :app:compileInternalDebugKotlin
g :duckchat-impl:testDebugUnitTest :duckchat-store:testDebugUnitTest -I /opt/bench/warmup.init.gradle

mkdir -p /opt/bench/start-test-results
for module in duckchat/duckchat-impl duckchat/duckchat-store; do
  cp -a "$module/build/test-results/testDebugUnitTest" "/opt/bench/start-test-results/$(basename "$module")"
done
python3 - <<'EOF'
import glob
import xml.etree.ElementTree as ET
total = bad = 0
for path in glob.glob('/opt/bench/start-test-results/*/*.xml'):
    root = ET.parse(path).getroot()
    total += int(root.get('tests'))
    bad += int(root.get('failures')) + int(root.get('errors'))
print(f'start unit tests: {total} run, {bad} failed')
if total < 1000 or bad:
    raise SystemExit('start unit tests of duckchat-impl/duckchat-store did not all pass')
EOF
# The Robolectric runtime jars the start's tests downloaded (used offline from the local Maven repository).
ls /root/.m2/repository/org/robolectric/android-all-instrumented

./gradlew --stop || true
rm -f /opt/bench/warmup.init.gradle
find . -type d \( -name build -o -name .gradle -o -name .kotlin -o -name .cxx \) -not -path './node_modules/*' -prune -exec rm -rf {} +
rm -rf build-cache
git status --porcelain
test -z "$(git status --porcelain)"
