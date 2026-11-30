#!/bin/bash
# Builds the app the way grading does (debug build of the default flavor, offline).
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :catroid:assembleCatroidDebug --offline --console=plain --no-daemon --max-workers=4 "$@"
