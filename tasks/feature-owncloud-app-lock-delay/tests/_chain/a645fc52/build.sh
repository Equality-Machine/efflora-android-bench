#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :owncloudApp:assembleDebug --offline --console=plain --no-daemon \
  --max-workers=4 '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1g' "$@"
