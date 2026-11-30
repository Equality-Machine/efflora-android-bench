#!/bin/bash
# Turns the upstream tree in /workspace/testbed into the task's start commit: the program's cleaning (.github, .idea)
# and the author's (.crowdin.yml, the translation service's sync configuration), then one commit with a fixed identity
# and date, checked against the expected id. Usage: make-start.sh EXPECTED_SHA
set -euo pipefail
cd /workspace/testbed
rm -rf .git .github .idea .crowdin.yml
git init -q -b main
git add -A -f
GIT_AUTHOR_NAME='Android Bench' GIT_AUTHOR_EMAIL='android-bench@efflora.invalid' \
GIT_COMMITTER_NAME='Android Bench' GIT_COMMITTER_EMAIL='android-bench@efflora.invalid' \
GIT_AUTHOR_DATE='2000-01-01T00:00:00+0000' GIT_COMMITTER_DATE='2000-01-01T00:00:00+0000' \
  git -c commit.gpgsign=false commit -q -m start
got=$(git rev-parse HEAD)
if [ "$got" != "$1" ]; then
  echo "start commit $got, expected $1" >&2
  exit 1
fi
echo "start commit $got"
