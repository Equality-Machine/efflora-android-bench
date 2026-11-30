#!/bin/bash
# Offline debug build of the app (the grader's build step).
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :main:assembleBasicDebug --offline --console=plain --no-daemon \
  --max-workers=4 '-Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=1g' "$@"
