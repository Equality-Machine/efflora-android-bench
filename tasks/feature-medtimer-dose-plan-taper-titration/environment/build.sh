#!/bin/bash
# Offline debug build of the graded flavor (foss), as the grading build runs it.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleFossDebug --offline --console=plain --no-daemon --max-workers=4 "$@"
