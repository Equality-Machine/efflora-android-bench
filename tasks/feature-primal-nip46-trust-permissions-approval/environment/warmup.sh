#!/bin/bash
# Warm the start commit for offline work: the aosp debug build, the app's unit tests (Robolectric runtime included),
# the host and desktop tests of the account modules (through a throwaway test), the instrumented-test APK, ktlint
# and detekt. A failing debug build or app unit-test run fails the image; the rest is recorded only.
set -euo pipefail
cd /workspace/testbed
KMP_MODULES=(data/account/local data/account/remote data/account/repository domain/account)
once() {
  ./gradlew --console=plain --no-daemon --max-workers=4 \
    -Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000 \
    -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000 \
    -I /opt/bench/warmup.init.gradle "$@"
}
g() {
  for attempt in 1 2 3 4; do
    once "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
g :app:dependencies --configuration aospDebugRuntimeClasspath > /opt/bench/start-app-aospDebugRuntimeClasspath.txt
g :app:assembleAospDebug :app:testAospDebugUnitTest
mkdir -p /opt/bench/start-test-results
cp -a app/build/test-results/testAospDebugUnitTest /opt/bench/start-test-results/
python3 - <<'EOF'
import glob, re, sys
total = bad = 0
for path in glob.glob('app/build/test-results/testAospDebugUnitTest/*.xml'):
    m = re.search(r'tests="(\d+)" skipped="\d+" failures="(\d+)" errors="(\d+)"', open(path).read())
    total += int(m.group(1)); bad += int(m.group(2)) + int(m.group(3))
print('start app unit tests:', total, 'failed:', bad)
sys.exit(1 if bad or total == 0 else 0)
EOF
tasks=()
for m in "${KMP_MODULES[@]}"; do
  mkdir -p "$m/src/commonTest/kotlin/bench/warmup"
  cp /opt/bench/WarmupKmpTest.kt "$m/src/commonTest/kotlin/bench/warmup/WarmupKmpTest.kt"
  p=":${m//\//:}"
  tasks+=("$p:desktopTest" "$p:testAndroidHostTest")
done
g "${tasks[@]}"
for m in "${KMP_MODULES[@]}"; do rm -rf "$m/src/commonTest/kotlin/bench"; rmdir -p "$m/src/commonTest/kotlin" 2>/dev/null || true; done
once :app:assembleAospDebugAndroidTest > /opt/bench/start-androidtest-assemble.txt 2>&1 || \
  echo "start androidTest assemble failed" >> /opt/bench/start-androidtest-assemble.txt
once ktlintCheck --continue > /opt/bench/start-ktlint.txt 2>&1 || echo "start ktlintCheck failed" >> /opt/bench/start-ktlint.txt
once detekt --continue > /opt/bench/start-detekt.txt 2>&1 || echo "start detekt failed" >> /opt/bench/start-detekt.txt
./gradlew --stop >/dev/null 2>&1 || true
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
rm -f release.properties
rm -rf /tmp/* /root/.gradle/daemon /root/.kotlin
test -z "$(git status --porcelain)"
