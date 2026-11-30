FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:25790cde4319df7e1f1e63010ea13f9d9b19f5e062d9149201a5f9e196b82d62 AS trusted_visual_sdk_cache
FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:a4e395a4a173518e3d3b45ca0842dfd82a1e9857cb846349218b1dbf098f5322
# Preserve this task's accepted private Git/Gradle environment; donor contributes only SDK/AVD files.
COPY --from=trusted_visual_sdk_cache /opt/bench-visual-sdk /opt/bench-visual-sdk
COPY --from=trusted_visual_sdk_cache /opt/bench-visual-avds /opt/bench-visual-avds
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpulse0 libgl1 libnss3 libxcomposite1 libxcursor1 libxi6 libxtst6 libx11-6 libxcb1 \
      libxdamage1 libxkbfile1 libasound2 libdbus-1-3 libfontconfig1 libfreetype6 libharfbuzz0b fonts-dejavu-core && \
    rm -rf /var/lib/apt/lists/*
RUN rm -rf /tests
COPY . /tests
COPY visual-runtime/start_visual_emulator.sh /opt/bench/visual-runtime/start_visual_emulator.sh
RUN mkdir -p /workspace/testbed && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} + && \
    python3 /tests/verify_facility_identity.py && chmod +x /tests/test.sh
