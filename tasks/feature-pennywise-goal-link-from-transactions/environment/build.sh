#!/bin/bash
# The graded build: the standard-flavor debug app, offline, with the image's Gradle cache.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleStandardDebug --offline --console=plain --no-daemon --max-workers=4 "$@"
