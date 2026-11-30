#!/bin/bash
# Real production APK screenshots on an isolated device; same fixture for start and answer.
if ! source /opt/bench/visual-runtime/start_visual_emulator.sh; then
  echo "grader: isolated visual emulator unavailable" >> /logs/verifier/INFRA_ERROR
  exit 1
fi
python3 /tests/capture_android.py --config /tests/capture-config.json
