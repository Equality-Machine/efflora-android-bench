#!/bin/bash
# Rebuilds the task's start commit in /workspace/testbed: upstream source at a fixed SHA (gitee mirror), the
# git submodules inlined from the F-Droid source tarball (byte-identical to the pinned submodule commits),
# agent/CI/tool configuration removed, single commit with a fixed identity and date.
set -euo pipefail
UPSTREAM_SHA=ea55880ec4de9dee389de7279b5b325696cadf20
START_SHA=20f86e6c97ac05f6f2f37548f715e42425b93ff7
FDROID_URL=https://mirrors.tuna.tsinghua.edu.cn/fdroid/archive/com.duckduckgo.mobile.android_52781000_src.tar.gz
FDROID_SHA256=e6da8a15310e6809273c862b9821d08154ec653210740c5f3fbee2a45373368d
FDROID_TOP=com.duckduckgo.mobile.android_52781000_src.tar.gz
BLOOM=httpsupgrade/httpsupgrade-impl/src/main/cpp/bloom_cpp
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
# Pinned submodule commits, checked against the tarball content below.
test "$(git rev-parse HEAD:$BLOOM)" = 54e581a490236ebc3498e50db37e050cbc61923c
test "$(git rev-parse HEAD:$GRADE)" = f59b564d3ab3dd5382bfbd6e06c0ffcab78dced6
rm -rf .git

retry curl -fsSL --connect-timeout 30 --max-time 600 -o /tmp/fdroid-src.tar.gz "$FDROID_URL"
echo "$FDROID_SHA256  /tmp/fdroid-src.tar.gz" | sha256sum -c -
rm -rf "$BLOOM" "$GRADE"
mkdir -p /tmp/fdroid-src
tar -xzf /tmp/fdroid-src.tar.gz -C /tmp/fdroid-src "$FDROID_TOP/$BLOOM" "$FDROID_TOP/$GRADE"
mkdir -p "$(dirname "$BLOOM")" "$(dirname "$GRADE")"
mv "/tmp/fdroid-src/$FDROID_TOP/$BLOOM" "$BLOOM"
mv "/tmp/fdroid-src/$FDROID_TOP/$GRADE" "$GRADE"
rm -rf /tmp/fdroid-src /tmp/fdroid-src.tar.gz

# Agent instructions, CI and tool configuration are not part of the task.
rm -rf .github .cursor .claude AGENTS.md .gitmodules CLAUDE.md .idea \
  "$BLOOM/.github" "$BLOOM/.gitmodules" "$BLOOM/third-party/catch2/.github" \
  "$BLOOM/third-party/catch2/.travis.yml" "$BLOOM/third-party/catch2/appveyor.yml" \
  "$BLOOM/third-party/catch2/codecov.yml" "$GRADE/.travis.yml"

git init -q -b main
git add -A -f
GIT_AUTHOR_NAME="Android Bench" GIT_AUTHOR_EMAIL=android-bench@efflora.invalid \
GIT_COMMITTER_NAME="Android Bench" GIT_COMMITTER_EMAIL=android-bench@efflora.invalid \
GIT_AUTHOR_DATE=2000-01-01T00:00:00+0000 GIT_COMMITTER_DATE=2000-01-01T00:00:00+0000 \
  git -c commit.gpgsign=false commit -q -m start
echo "start commit: $(git rev-parse HEAD)"
test "$(git rev-parse HEAD)" = "$START_SHA"
