#!/bin/bash
# Warms the Gradle cache of the start commit for offline work: the debug build of the default flavor, the compile of
# its unit tests and instrumented tests (the start's own test dependencies), then the Compose toolchain and libraries
# the task statement names (warm-compose.gradle appended to catroid/build.gradle for this step only, then put back;
# once through the buildscript classpath, once through the plugins block, so both ways of adding the plugin resolve).
# Unit tests are not run here: the Robolectric runtime jars are not part of the solver's image.
set -euo pipefail
cd /workspace/testbed
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
g() {
  for attempt in 1 2 3 4; do
    ./gradlew --console=plain --no-daemon --max-workers=4 "${NET[@]}" "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 20
  done
  return 1
}
restore() { git checkout -q -- build.gradle catroid/build.gradle; }
trap restore EXIT
g :catroid:assembleCatroidDebug :catroid:compileCatroidDebugUnitTestJavaWithJavac :catroid:assembleCatroidDebugAndroidTest
# Compose through the root buildscript classpath (the start's own way of applying Kotlin plugins)
sed -i 's#classpath "org.jetbrains.kotlin:kotlin-gradle-plugin:$kotlin_version"#&\n        classpath "org.jetbrains.kotlin:compose-compiler-gradle-plugin:$kotlin_version"#' build.gradle
grep -q compose-compiler-gradle-plugin build.gradle
cat /opt/bench/warm-compose.gradle >> catroid/build.gradle
g :catroid:assembleCatroidDebug :catroid:compileCatroidDebugUnitTestJavaWithJavac :catroid:assembleCatroidDebugAndroidTest
restore
# The plugin marker of the plugins block (id 'org.jetbrains.kotlin.plugin.compose' version '2.0.21')
sed -i "s#^plugins {#plugins {\n    id 'org.jetbrains.kotlin.plugin.compose' version '2.0.21'#" catroid/build.gradle
grep -q "org.jetbrains.kotlin.plugin.compose' version" catroid/build.gradle
g :catroid:help
restore
trap - EXIT
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
git status --porcelain > /tmp/warmup-status.txt
test ! -s /tmp/warmup-status.txt
