#!/bin/bash
# The build the task checks: the app's internalDebug APK (compiles every module the app uses, the two database modules
# included) and the app's internalDebug unit-test sources.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleInternalDebug :app:compileInternalDebugUnitTestKotlin \
  --offline --console=plain --no-daemon "$@"
