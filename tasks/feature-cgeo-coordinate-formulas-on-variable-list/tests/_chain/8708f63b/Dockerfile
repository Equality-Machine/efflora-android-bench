FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:b5df4543fdc89068c10a43f9b8e5d5dad015c11c0eda7b0cfad795c67af2d5a1
# This successful corrected facility retains the exact accepted grader's Git/cache plus independent SDK.
# No old CAPTURE_REFERENCE or old verifier may survive into this candidate.
RUN rm -rf /tests
COPY . /tests
COPY visual-runtime/start_visual_emulator.sh /opt/bench/visual-runtime/start_visual_emulator.sh
RUN mkdir -p /workspace/testbed && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} + && \
    python3 /tests/verify_facility_identity.py && chmod +x /tests/test.sh
