FROM efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:a645fc52d20a14c5e7f79ad243baac77f0246c68e4708c816b6a0c0687ee2cde
WORKDIR /workspace/testbed

# Independent verifier-only display runtime; the original app SDK/JDK/cache remain in place.
COPY install_visual_runtime.sh start_visual_emulator.sh /opt/bench/visual-runtime/
RUN bash /opt/bench/visual-runtime/install_visual_runtime.sh 29
RUN python3 -m pip install --no-cache-dir tomli==2.2.1 google-genai==2.29.0 pydantic==2.13.5 Pillow==11.3.0 numpy==2.2.6
COPY . /tests/

# r3: a complete incoming source artifact must populate an empty working tree.
# Trusted Git and caches remain outside the source directory. This preserves deletions
# even when the platform transfers the directory by overlay rather than replacement.
RUN cd /workspace/testbed && find . -type f -name '*.apk' -print0 | tar --null -T - -cf /opt/bench/start-apks.tar
RUN if [ ! -d /opt/bench/baseline.git ]; then cp -a /workspace/testbed/.git /opt/bench/baseline.git; fi && \
    test "$(git --git-dir=/opt/bench/baseline.git rev-parse HEAD)" = "6974903dc93860d58a40d5b0ca0d4bcfce0fdc26" && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf -- {} + && \
    mkdir -p /workspace/testbed
