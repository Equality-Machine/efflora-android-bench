#!/bin/bash
# The task's build: the lite flavor's debug APK, offline.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :presentation:assembleLiteDebug --offline --console=plain --no-daemon --max-workers=4 \
  '-Dorg.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g' "$@"
