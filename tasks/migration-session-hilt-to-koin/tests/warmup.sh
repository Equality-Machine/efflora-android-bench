#!/bin/bash
# Warms the offline Gradle cache of the solver's image, then puts the start back exactly:
#  1. the start as it is: the debug builds of the play and website flavors, the instrumented-test compile and the
#     start's own unit tests (their Robolectric runtime jars land in /root/.m2);
#  2. the start plus the Koin BOM 4.1.1 and koin-android, koin-androidx-compose, koin-androidx-workmanager (a probe
#     source that uses them is compiled and packaged, Hilt still present);
#  3. the same without the Hilt Gradle plugin, the Hilt/Dagger KSP processors and the Hilt libraries: every debug
#     classpath is resolved and downloaded (dependency versions move when Hilt goes away).
set -euo pipefail
cd /workspace/testbed
G=(--console=plain --no-daemon '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1g'
   -Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000)
g() {
  local attempt
  for attempt in 1 2 3; do
    ./gradlew "${G[@]}" "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
resolve_all() { g :app:benchResolveAll -I /opt/bench/warmup-resolve.init.gradle; }

# 1. the start
g :app:assemblePlayDebug :app:compileWebsiteDebugJavaWithJavac :app:compilePlayDebugAndroidTestKotlin
resolve_all
g :app:testPlayDebugUnitTest :content-descriptions:testDebugUnitTest -I /opt/bench/warmup.init.gradle
python3 - <<'EOF'
import glob, xml.etree.ElementTree as ET
tests = failed = 0
for path in glob.glob('/workspace/testbed/app/build/test-results/testPlayDebugUnitTest/*.xml'):
    root = ET.parse(path).getroot()
    tests += int(root.get('tests')); failed += int(root.get('failures')) + int(root.get('errors'))
print(f'start unit tests: {tests} run, {failed} failed')
EOF
ls /root/.m2/repository/org/robolectric/android-all-instrumented/

# 2. Koin next to Hilt
python3 /opt/bench/koin_warmup_edit.py add-koin
mkdir -p app/src/main/java/bench/warmup
cp /opt/bench/KoinWarmupProbe.kt app/src/main/java/bench/warmup/KoinWarmupProbe.kt
g :app:assemblePlayDebug :app:compileWebsiteDebugJavaWithJavac :app:compilePlayDebugUnitTestKotlin
resolve_all

# 3. Koin without Hilt
python3 /opt/bench/koin_warmup_edit.py drop-hilt
rm -rf app/src/main/java/bench
resolve_all

# back to the start
git checkout -q -- .
git clean -fdxq
test -z "$(git status --porcelain --ignored)"
test "$(git rev-parse HEAD)" = "$(git --git-dir=/opt/bench/baseline.git rev-parse HEAD)"
rm -rf /root/.gradle/daemon
