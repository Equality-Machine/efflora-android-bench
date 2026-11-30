#!/bin/bash
# Warm every cache the agent and the grader need, record start-state facts, then leave the workspace exactly at the
# start commit: the debug APK, the unit-test sources, the instrumented-test APK (recorded only), the dependency
# report, and one full run of the app's unit tests (Robolectric runtimes, JaCoCo agent, test libraries).
set -uo pipefail
cd /workspace/testbed
B=/opt/bench
mkdir -p $B/start
NETOPTS='-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000 -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000'
once() {
  python3 $B/net.py run ./gradlew --console=plain --no-daemon --max-workers=4 \
    '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1536m' $NETOPTS "$@"
}
g() {
  local i
  for i in 1 2 3 4 5 6; do
    once "$@" && return 0
    echo "gradle attempt $i failed: $*"; sleep 60
  done
  return 1
}

set -e
g -q :collect_app:dependencies --configuration debugRuntimeClasspath > $B/start/classpath-debugRuntimeClasspath.txt
g -q :collect_app:dependencies --configuration debugUnitTestRuntimeClasspath > $B/start/classpath-debugUnitTestRuntimeClasspath.txt
g :collect_app:assembleDebug :collect_app:compileDebugUnitTestJavaWithJavac
# The instrumented tests are not graded; compile them once so their libraries are cached for agents that touch them.
once :collect_app:assembleDebugAndroidTest > $B/start/androidtest-assemble.txt 2>&1 || \
  echo "start assembleDebugAndroidTest failed" >> $B/start/androidtest-assemble.txt
# Robolectric runtimes, fetched once from Maven Central (Robolectric 4.3's own downloader still points at the
# retired JCenter); unit tests read them offline from here (warmup.init.gradle, /tests/test.init.gradle, and the
# init script installed for local runs below)
mkdir -p $B/robolectric-deps
for v in 9-robolectric-4913185-2 10-robolectric-5803371; do
  curl -fL --retry 8 --retry-all-errors --retry-delay 10 --connect-timeout 30 \
    https://repo1.maven.org/maven2/org/robolectric/android-all/$v/android-all-$v.jar -o $B/robolectric-deps/android-all-$v.jar
  test "$(stat -c %s $B/robolectric-deps/android-all-$v.jar)" -gt 10000000
done
ls -la $B/robolectric-deps
# The start state's unit tests, run once to fill the caches. A test JVM that dies does not fail the image; every
# run is recorded under $B/start for the environment probe to hand back.
TC=collect_app/src/test/java/org/odk/collect/android/application/TestCollect.java
summarize() {  # $1 = label
  python3 - collect_app/build/test-results/testDebugUnitTest $B/start/unit-tests-$1.txt <<'PY2'
import glob, sys, xml.etree.ElementTree as ET
rows = []
for f in sorted(glob.glob(sys.argv[1] + '/TEST-*.xml')):
    for case in ET.parse(f).getroot().iter('testcase'):
        bad = [c.tag for c in case if c.tag in ('failure', 'error', 'skipped')]
        rows.append(f"{'FAIL' if bad else 'PASS'} {case.attrib.get('classname')}#{case.attrib.get('name')} {case.attrib.get('time')}")
open(sys.argv[2], 'w').write('\n'.join(rows) + '\n')
print('unit tests:', len(rows), 'failing:', sum(r.startswith('FAIL') for r in rows))
PY2
  mkdir -p $B/start/test-results-$1
  cp collect_app/build/test-results/testDebugUnitTest/*.xml $B/start/test-results-$1/ 2>/dev/null || true
}
run_tests() {  # $1 = label, $2 = forks
  rm -rf collect_app/build/test-results/testDebugUnitTest
  set +e
  once :collect_app:testDebugUnitTest -I $B/warmup.init.gradle -PbenchForks=$2 --continue --stacktrace \
    > $B/start/unit-test-run-$1.txt 2>&1
  echo "gradle exit status: $?" >> $B/start/unit-test-run-$1.txt
  set -e
  summarize $1
  tail -5 $B/start/unit-test-run-$1.txt
}
run_tests prepared 4
if grep -q 'finished with non-zero exit value' $B/start/unit-test-run-prepared.txt; then
  # a test JVM died: run once more in one JVM, where the last started test points at the cause
  run_tests prepared-serial 1
fi
if grep -q 'finished with non-zero exit value' $B/start/unit-test-run-prepared.txt || \
   grep -q '^FAIL' $B/start/unit-tests-prepared.txt; then
  # compare with the upstream TestCollect, then put the start state back
  cp $TC /tmp/TestCollect.prepared
  cp $B/TestCollect.orig.java $TC
  run_tests upstream-testcollect 4
  cp /tmp/TestCollect.prepared $TC
fi
cp $B/start/unit-tests-prepared.txt $B/start/unit-tests.txt
# Local test runs (the agent's): Robolectric runtimes from disk. The grader removes ~/.gradle/init.d and uses
# /tests/test.init.gradle instead.
mkdir -p /root/.gradle/init.d
cp $B/robolectric-offline.gradle /root/.gradle/init.d/robolectric-offline.gradle
set +e

# leave the workspace exactly at the start commit
./gradlew --stop >/dev/null 2>&1
find . -type d \( -name build -o -name .gradle \) -prune -exec rm -rf {} +
git status --porcelain
test -z "$(git status --porcelain)"
