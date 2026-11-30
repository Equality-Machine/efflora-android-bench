#!/bin/bash
set -euo pipefail
cd /workspace/testbed
git apply --check /solution/solution.patch
git apply /solution/solution.patch
