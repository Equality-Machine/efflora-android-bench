#!/bin/bash
# Warms the start so that it builds and tests offline:
#  1. the app's internalDebug APK (pulls in every module the app uses) and the instrumented-test APKs of the modules
#     that have instrumented tests (the start's own androidTest dependencies);
#  2. the unit tests of every module, in the variant the task builds (the app's internalDebug, the libraries' debug,
#     the plain JVM modules' test), with Robolectric's Android runtime jars (the start's own unit tests use them).
# Then everything the builds left in the working tree goes, and the tree must be the start commit again.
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

# 1. The app and the start's instrumented-test APKs.
g :app:assembleInternalDebug :app:assembleInternalDebugAndroidTest :app-database:assembleDebugAndroidTest \
  :httpsupgrade-impl:assembleDebugAndroidTest :pir-impl:assembleDebugAndroidTest :sync-lib:assembleDebugAndroidTest

# 2. Every module's unit tests. Plain JVM modules with tests run `test`; the others the debug variant.
jvm_tests=()
while IFS= read -r build; do
  dir=$(dirname "$build")
  if [ -d "$dir/src/test" ] && grep -qE "org.jetbrains.kotlin.jvm|java-library" "$build"; then
    jvm_tests+=(":$(basename "$dir"):test")
  fi
done < <(find . -mindepth 2 -maxdepth 3 -name build.gradle -not -path './node_modules/*' -not -path './buildSrc/*' | sort)
echo "plain JVM test tasks: ${jvm_tests[*]}"
g testDebugUnitTest :app:testInternalDebugUnitTest "${jvm_tests[@]}" --continue -I /opt/bench/warmup.init.gradle
python3 - <<'PY'
import glob
import xml.etree.ElementTree as ET
total = bad = 0
for path in glob.glob('/workspace/testbed/**/build/test-results/*/TEST-*.xml', recursive=True):
    root = ET.parse(path).getroot()
    total += int(root.get('tests'))
    bad += int(root.get('failures')) + int(root.get('errors'))
print(f'start unit tests: {total} run, {bad} failed')
if total < 30000:
    raise SystemExit('the start unit tests did not run')
PY
ls /root/.m2/repository/org/robolectric/android-all-instrumented

./gradlew --stop || true
rm -rf /opt/bench/warmup.init.gradle
find . -type d \( -name build -o -name .gradle -o -name .kotlin -o -name .cxx \) -not -path './node_modules/*' -prune -exec rm -rf {} +
rm -rf build-cache
git status --porcelain
test -z "$(git status --porcelain)"
