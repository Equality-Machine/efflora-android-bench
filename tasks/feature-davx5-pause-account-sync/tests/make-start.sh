#!/bin/bash
# Builds the task's start in /workspace/testbed: upstream DAVx5 at UPSTREAM_SHA with its l10n submodule
# (bitfireAT/davx5-translations at L10N_SHA) inlined as plain files, without agent instructions, CI and tool
# configuration, committed once with a fixed identity and date; the commit id must be START_COMMIT. Its .git is kept
# as /opt/bench/baseline.git (the grading restores it).
#   bash make-start.sh UPSTREAM_SHA L10N_SHA START_COMMIT
set -euo pipefail
upstream=$1 l10n=$2 start=$3
# The two source trees come from /opt/bench/upstream (environment/upstream/: deterministic tarballs of the davx5-ose
# checkout at $upstream and of `git archive` of davx5-translations at $l10n, the start's l10n gitlink; sha256-checked;
# the platform's image builders cannot reach GitHub).
(cd /opt/bench/upstream && sha256sum -c --quiet SHA256SUMS)
rm -rf /workspace/testbed && mkdir -p /workspace/testbed
cd /workspace/testbed
tar -xzf "/opt/bench/upstream/davx5-ose-$upstream.tar.gz"
rm -rf l10n && mkdir l10n
tar -xzf "/opt/bench/upstream/davx5-translations-$l10n.tar.gz" -C l10n
rm -rf /opt/bench/upstream
# cleaning: agent instructions, CI, tool configuration, the AI review guide
rm -rf AGENTS.md .idea .gitmodules .github synctools/AGENTS.md core/AGENTS.md l10n/.github REVIEW.md
# the start's own tests that cannot pass offline: two taken out by intentgen (time zone, DNS), and the two jtx Board
# provider test classes, which skip at class level without the jtx Board app and so never complete the run
rm -f core/src/androidTest/kotlin/at/bitfire/davdroid/network/Android10ResolverTest.kt \
  synctools/src/test/kotlin/at/bitfire/synctools/mapping/calendar/handler/EndTimeHandlerTest.kt \
  synctools/src/androidTest/kotlin/at/bitfire/synctools/storage/jtx/JtxCollectionTest.kt \
  synctools/src/androidTest/kotlin/at/bitfire/synctools/storage/jtx/JtxRecurringCollectionTest.kt
rm -rf .git
git init -q -b main
git add -A -f
GIT_AUTHOR_NAME="Android Bench" GIT_AUTHOR_EMAIL=android-bench@efflora.invalid \
GIT_COMMITTER_NAME="Android Bench" GIT_COMMITTER_EMAIL=android-bench@efflora.invalid \
GIT_AUTHOR_DATE=2000-01-01T00:00:00+0000 GIT_COMMITTER_DATE=2000-01-01T00:00:00+0000 \
  git -c commit.gpgsign=false commit -q -m start
head=$(git rev-parse HEAD)
[ "$head" = "$start" ] || { echo "start commit is $head, expected $start" >&2; git status --short | head; exit 1; }
rm -rf /opt/bench/baseline.git
cp -a .git /opt/bench/baseline.git
printf 'build/\n.gradle/\n.kotlin/\nlocal.properties\n' >> .git/info/exclude
echo "start commit $head"
