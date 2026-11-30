#!/bin/bash
# Graded build: the app (internalDebug, which compiles every module the app uses) and the unit-test sources of
# the two modules whose tests are run.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:compileInternalDebugKotlin :duckchat-impl:compileDebugUnitTestKotlin \
  :duckchat-store:compileDebugUnitTestKotlin --offline --console=plain --no-daemon "$@"
