#!/bin/bash
# Offline debug build of the app (the build the grading runs first).
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app-ose:assembleOseDebug --offline --console=plain --no-daemon --max-workers=4 "$@"
