#!/bin/bash
set -uo pipefail
# Calibrated handbook shared-mode preflight; keep scoped judge credentials.
# Grading in place in the solver's container (environment_mode = "shared"). The image fingerprint and the shared
# prerequisite reset (reconstruct_trust_and_run_guard.py), then this task's trusted preflight (trusted_preflight.py:
# verifier checksums, the trusted start's Git metadata and start commit), then the grading prelude (the start's Gradle
# wrapper back, daemons stopped, old results removed, one test round), the official evaluator, the task's reward guard
# (post_guard.py) and the grading kit's infra_guard.py last.
export JAVA_HOME=/opt/signal-jdk21
export GRADLE_USER_HOME=/root/.gradle
export ANDROID_HOME=/opt/android-sdk
export ANDROID_SDK_ROOT=/opt/android-sdk
export ANDROID_AVD_HOME=/opt/signal-avd
export PATH=/opt/signal-jdk21/bin:/opt/android-sdk/emulator:/opt/android-sdk/platform-tools:/opt/android-sdk/cmdline-tools/latest/bin:/usr/bin:/bin:/usr/local/bin
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS JDK_JAVA_OPTIONS JAVA_OPTS GRADLE_OPTS PYTHONPATH PYTHONHOME CLASSPATH LD_PRELOAD BASH_ENV ENV
if ! /usr/bin/python3 - <<'CLEAR_STALE_VERIFIER_OUTPUTS'
from pathlib import Path
import shutil
root = Path('/logs/verifier')
if root.parent.is_symlink() or not root.parent.is_dir():
    raise SystemExit('INFRA_ERROR: verifier log parent is not a real directory')
if root.is_symlink() or root.is_file():
    root.unlink()
root.mkdir(parents=True, exist_ok=True)
for path in root.iterdir():
    # Preserve controller-opened stdout/stderr descriptors. The official tee
    # replaces stdout contents after preflight; all score/evidence files are fresh.
    if path.name in ('test-stdout.txt', 'test-stderr.txt') and not path.is_symlink():
        continue
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
CLEAR_STALE_VERIFIER_OUTPUTS
then
  exit 1
fi
if ! /usr/bin/python3 /tests/reconstruct_trust_and_run_guard.py; then
  rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
  exit 1
fi
mkdir -p /logs/verifier /logs/artifacts
case " $* " in *' --keep-tests '*) echo 'INFRA_ERROR: default official test restoration is mandatory'; exit 1;; esac
if ! python3 /tests/trusted_preflight.py; then
  rm -f /logs/verifier/reward.txt
  echo '{"status":"INFRA_ERROR","reason":"Trusted source/verifier/Git preflight failed"}' > /logs/verifier/infra-error-preflight.json
  exit 1
fi
cd /workspace/testbed || exit 1
. /tests/prelude.sh
# Gradle deletes cache entries unused for 30 days when a build ends (at most once a day, timed by each cache's
# gc.properties). The image's cache dates from its build, so a run more than 30 days later would lose the test-only
# dependencies the offline test build needs. Count every entry as used now and mark the caches as just cleaned.
for gradle_home in "${GRADLE_USER_HOME:-/root/.gradle}" /root/.gradle; do
  rm -rf "$gradle_home/caches/journal-1"
  find "$gradle_home/caches" -maxdepth 2 -name gc.properties -exec touch {} + 2>/dev/null
done
python3 -u /tests/verifier/evaluator.py --spec-toml-file /tests/spec.toml "$@" 2>&1 | tee /logs/verifier/test-stdout.txt /logs/verifier/evaluator.log
python3 /tests/post_guard.py || echo "grader: post_guard.py withdrew the reward (see infra-status.json)" >> /logs/verifier/INFRA_ERROR
python3 /tests/infra_guard.py
