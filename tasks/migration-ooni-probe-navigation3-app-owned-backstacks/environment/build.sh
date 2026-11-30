#!/bin/bash
# Offline debug build of the Android app (full flavour, the one the test commands use).
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :androidApp:assembleFullDebug --offline --console=plain "$@"
