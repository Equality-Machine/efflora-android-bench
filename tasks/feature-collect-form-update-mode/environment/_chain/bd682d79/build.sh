#!/bin/bash
# The grading build: the debug APK and the unit-test sources, offline.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :collect_app:assembleDebug :collect_app:compileDebugUnitTestJavaWithJavac \
  --offline --console=plain --no-daemon --max-workers=4 \
  '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1536m' "$@"
