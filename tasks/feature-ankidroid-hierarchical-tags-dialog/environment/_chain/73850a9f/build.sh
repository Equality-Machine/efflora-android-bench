#!/bin/bash
# Offline debug build of the app (the grader's build step; also used to rebuild the start when a build fails).
# Kotlin compiles inside the Gradle JVM (no separate Kotlin daemon) to bound the memory of the grading container.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :AnkiDroid:assemblePlayDebug --offline --console=plain --no-daemon --max-workers=4 \
  -Pkotlin.compiler.execution.strategy=in-process '-Dorg.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g -Dfile.encoding=UTF-8' "$@"
