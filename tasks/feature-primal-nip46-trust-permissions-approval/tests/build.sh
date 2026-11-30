#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleAospDebug --offline --console=plain --no-daemon --max-workers=4 "$@"
