#!/bin/bash
# The project's offline build: the play debug APK plus the website flavor's debug compile, so that every source set a
# debug build uses (main, debug, play, firebaseCommon, website, nonPlayCommon) compiles.
set -euo pipefail
cd "${REPO_DIR:-/workspace/testbed}"
exec ./gradlew :app:assemblePlayDebug :app:compileWebsiteDebugJavaWithJavac --offline --console=plain "$@"
