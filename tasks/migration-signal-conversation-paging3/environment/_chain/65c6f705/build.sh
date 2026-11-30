#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :Signal-Android:assemblePlayProdDebug --offline --console=plain --no-daemon --no-watch-fs --no-configuration-cache --max-workers=4 \
  '-Dorg.gradle.jvmargs=-Xmx8g -Xms256m -XX:MaxMetaspaceSize=2g -Dcom.android.tools.r8.threadCount=1 -XX:+UnlockExperimentalVMOptions -XX:hashCode=3' \
  '-Pkotlin.daemon.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g' "$@"
