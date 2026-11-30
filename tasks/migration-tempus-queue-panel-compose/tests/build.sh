#!/bin/bash
# Offline debug build of both product flavors (the grader's build step).
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleDegoogledDebug :app:assembleTempusDebug --offline --console=plain --no-daemon \
  --max-workers=4 '-Dorg.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g' "$@"
