#!/bin/bash
# Rebuild the start commit from the packed working tree: one commit, fixed identity and date, message "start".
set -euo pipefail
EXPECTED=$1
mkdir -p /workspace/testbed
cd /workspace/testbed
tar -xJf /opt/bench/start.tar.xz -C /workspace/testbed
git init -q -b main
git add -A -f
GIT_AUTHOR_NAME='Android Bench' GIT_AUTHOR_EMAIL='android-bench@efflora.invalid' \
GIT_COMMITTER_NAME='Android Bench' GIT_COMMITTER_EMAIL='android-bench@efflora.invalid' \
GIT_AUTHOR_DATE='2000-01-01T00:00:00+0000' GIT_COMMITTER_DATE='2000-01-01T00:00:00+0000' \
  git -c commit.gpgsign=false -c core.autocrlf=false -c core.filemode=true commit -q -m start
actual=$(git rev-parse HEAD)
[ "$actual" = "$EXPECTED" ] || { echo "start commit $actual != $EXPECTED" >&2; exit 1; }
cp -a .git /opt/bench/baseline.git
git archive HEAD | gzip -n > /opt/bench/state-a.tar.gz
sha256sum /opt/bench/state-a.tar.gz > /opt/bench/state-a.sha256
printf 'build/\n.gradle/\n.kotlin/\nlocal.properties\n' >> .git/info/exclude
rm -f /opt/bench/start.tar.xz
