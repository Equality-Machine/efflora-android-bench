#!/bin/bash
# The grading build: every module's debug variants (phone app in both flavors, Wear OS, Automotive in both flavors),
# offline from the image's Gradle cache.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :common:assembleDebug :app:assembleFullDebug :app:assembleMinimalDebug :wear:assembleDebug \
  :automotive:assembleFullDebug :automotive:assembleMinimalDebug \
  --offline --console=plain --no-daemon --no-configuration-cache --max-workers=4 \
  '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1536m -Dfile.encoding=UTF-8' "$@"
