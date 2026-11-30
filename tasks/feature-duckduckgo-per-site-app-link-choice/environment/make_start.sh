#!/bin/bash
# Rebuilds the task's start commit in /workspace/testbed:
#   upstream     duckduckgo/Android at 3e18e89bc9f7c355d5e17a1baa722534a12a7109, fetched by SHA from the gitee mirror;
#   submodules   inlined as plain files from the F-Droid source tarball (Tsinghua mirror), whose copies are the pinned
#                submodule commits (bloom_cpp 54e581a4 with Catch2 87074da7, privacy-grade f59b564d);
#   cleaning     agent instructions, CI, git hooks and tool or editor configuration taken out;
# then one commit with a fixed identity and date, checked against the start commit id. There is no start preparation.
set -euo pipefail
UPSTREAM_SHA=3e18e89bc9f7c355d5e17a1baa722534a12a7109
START_SHA=878591599a216ec91953d7cf2b30ffb67258d0da
FDROID_URL=https://mirrors.tuna.tsinghua.edu.cn/fdroid/archive/com.duckduckgo.mobile.android_52781000_src.tar.gz
FDROID_SHA256=e6da8a15310e6809273c862b9821d08154ec653210740c5f3fbee2a45373368d
FDROID_TOP=com.duckduckgo.mobile.android_52781000_src.tar.gz
BLOOM=httpsupgrade/httpsupgrade-impl/src/main/cpp/bloom_cpp
CATCH2=$BLOOM/third-party/catch2
GRADE=submodules/privacy-grade

retry() {
  local n
  for n in 1 2 3 4 5 6 7 8; do
    "$@" && return 0
    echo "attempt $n failed: $*" >&2
    sleep $((n * 5))
  done
  return 1
}

mkdir -p /workspace/testbed
cd /workspace/testbed
git init -q
retry git fetch -q --depth 1 https://gitee.com/mirrors_duckduckgo/Android.git "$UPSTREAM_SHA"
git checkout -q FETCH_HEAD
test "$(git rev-parse HEAD)" = "$UPSTREAM_SHA"
# The pinned submodule commits; the tarball's copies of them are checked by the start commit id below.
test "$(git rev-parse HEAD:$BLOOM)" = 54e581a490236ebc3498e50db37e050cbc61923c
test "$(git rev-parse HEAD:$GRADE)" = f59b564d3ab3dd5382bfbd6e06c0ffcab78dced6
rm -rf .git

retry curl -fsSL --connect-timeout 30 --max-time 900 -o /tmp/fdroid-src.tar.gz "$FDROID_URL"
echo "$FDROID_SHA256  /tmp/fdroid-src.tar.gz" | sha256sum -c -
rm -rf "$BLOOM" "$GRADE"
mkdir -p /tmp/fdroid-src
tar -xzf /tmp/fdroid-src.tar.gz -C /tmp/fdroid-src "$FDROID_TOP/$BLOOM" "$FDROID_TOP/$GRADE"
mkdir -p "$(dirname "$BLOOM")" "$(dirname "$GRADE")"
mv "/tmp/fdroid-src/$FDROID_TOP/$BLOOM" "$BLOOM"
mv "/tmp/fdroid-src/$FDROID_TOP/$GRADE" "$GRADE"
rm -rf /tmp/fdroid-src /tmp/fdroid-src.tar.gz

# Agent instructions, CI, git hooks and tool or editor configuration are not part of the task.
rm -rf .github .claude .cursor .gemini .agents .mcp.json AGENTS.md AGENT.md CLAUDE.md GEMINI.md .gitmodules \
  .editorconfig .idea .context .githooks install_tools.sh \
  submodules/.editorconfig "$GRADE/.travis.yml" httpsupgrade/httpsupgrade-impl/src/main/cpp/.editorconfig \
  "$BLOOM/.github" "$BLOOM/.gitmodules" "$CATCH2/.github" "$CATCH2/.travis.yml" "$CATCH2/appveyor.yml" \
  "$CATCH2/codecov.yml"

git init -q -b main
git add -A -f
GIT_AUTHOR_NAME="Android Bench" GIT_AUTHOR_EMAIL=android-bench@efflora.invalid \
GIT_COMMITTER_NAME="Android Bench" GIT_COMMITTER_EMAIL=android-bench@efflora.invalid \
GIT_AUTHOR_DATE=2000-01-01T00:00:00+0000 GIT_COMMITTER_DATE=2000-01-01T00:00:00+0000 \
  git -c commit.gpgsign=false commit -q -m start
echo "start commit: $(git rev-parse HEAD)"
test "$(git rev-parse HEAD)" = "$START_SHA"
