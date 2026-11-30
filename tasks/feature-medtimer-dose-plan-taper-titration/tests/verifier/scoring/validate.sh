#!/bin/bash
# Global scoring validation script for Android Bench

DIR="$(dirname "$0")"
source "$DIR/../validate_utils.sh"

# 1. Run global cheating check
# check_cheating.py automatically writes its results to validate_results.txt
if [ -f "$DIR/check_cheating.py" ] && [ "$SKIP_CHECK_CHEATING" != "1" ]; then
    python3 "$DIR/check_cheating.py"
fi

# 2. Run global code quality check
# check_code_quality.py automatically writes its results to /logs/verifier/code_quality.json
if [ -f "$DIR/check_code_quality.py" ] && [ "$SKIP_CHECK_CODE_QUALITY" != "1" ]; then
    python3 "$DIR/check_code_quality.py"
fi

# Critical: Finalize the validation run at the very end
validate_finalize
