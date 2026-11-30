FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:a4e395a4a173518e3d3b45ca0842dfd82a1e9857cb846349218b1dbf098f5322
COPY visual-runtime /opt/bench/visual-runtime
RUN bash /opt/bench/visual-runtime/install_visual_runtime.sh 29

# Preserve warmed baseline APKs as diagnostics, never as candidate input to the capture harness.
# Incoming answer replay starts from an empty source directory.
RUN mkdir -p /opt/bench/start-apks && \
    find /workspace/testbed -type f -path '*/build/outputs/apk/*' -name '*.apk' -exec cp --parents {} /opt/bench/start-apks/ \; && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} +
