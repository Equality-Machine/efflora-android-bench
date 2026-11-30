#!/bin/bash
# Offline debug build of the app (alpha flavor, the one the repository's own CI uses).
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assembleAlphaDebug --offline --console=plain --max-workers=4 "$@"
