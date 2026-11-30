#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleNormalDebug :app:assembleFdroidDebug --offline --console=plain --no-daemon --max-workers=4 \
  '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1g' "$@"
