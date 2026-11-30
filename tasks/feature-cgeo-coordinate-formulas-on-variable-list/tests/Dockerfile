# Self-contained build (efflora-android-bench): the private platform images this Dockerfile used to
# start FROM are rebuilt here as the stages below, from the Dockerfiles and contexts that built them
# (contexts under _chain/<digest8>/). See docs/images.md.
# ===== chain stage c_a4e395a4: main image of cgeo-coordinate-formulas-on-variable-list(-l1/-l2) = this task's environment/ =====
# c:geo: fixed start commit rebuilt from the upstream sources (gitee mirror), graded in a separate container;
# hidden tests and the reference solution never enter the image.
FROM --platform=linux/amd64 ubuntu:22.04@sha256:08ea48a03a3e78ebc7cd526e6a275053223aadd88bfc09cc49b06d5281525fde AS c_a4e395a4
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 TZ=UTC \
    JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64 \
    ANDROID_HOME=/opt/android-sdk ANDROID_SDK_ROOT=/opt/android-sdk
# Only mirrors the platform image builders can reach: Aliyun for apt and PyPI.
RUN sed -i -e 's#http://archive.ubuntu.com/ubuntu#http://mirrors.aliyun.com/ubuntu#g' \
           -e 's#http://security.ubuntu.com/ubuntu#http://mirrors.aliyun.com/ubuntu#g' /etc/apt/sources.list && \
    apt-get update && apt-get install -y --no-install-recommends \
      openjdk-11-jdk-headless openjdk-17-jre-headless ca-certificates curl wget git unzip zip python3 python3-pip \
      procps bash && \
    update-alternatives --set java /usr/lib/jvm/java-11-openjdk-amd64/bin/java && \
    rm -rf /var/lib/apt/lists/*
RUN pip3 install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ \
      tomli==2.2.1 google-genai==2.29.0 pydantic==2.13.5 Pillow==11.3.0 numpy==2.2.6
ENV PATH=/opt/android-sdk/cmdline-tools/latest/bin:/opt/android-sdk/platform-tools:/usr/lib/jvm/java-11-openjdk-amd64/bin:$PATH
# AGP 4.2.1 / compileSdk 30: platform 30 and the default build tools 30.0.2 (dl.google.com).
RUN mkdir -p /opt/android-sdk/cmdline-tools && \
    curl -fL --retry 4 https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -o /tmp/sdk.zip && \
    unzip -q /tmp/sdk.zip -d /opt/android-sdk/cmdline-tools && \
    mv /opt/android-sdk/cmdline-tools/cmdline-tools /opt/android-sdk/cmdline-tools/latest && rm /tmp/sdk.zip && \
    export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 && \
    yes | sdkmanager --licenses >/dev/null && \
    sdkmanager 'platform-tools' 'platforms;android-30' 'build-tools;30.0.2'
COPY _chain/a4e395a4/start-prep.patch /opt/bench/
ARG UPSTREAM_SHA=3b59e0b51618805b9509a7494f130ecef178dcf8
ARG START_SHA=b7ea4da054cd9aac07e467b2d36e020cc3164241
# The start commit: upstream tree without CI / IDE / tool configuration, plus the start preparation (an empty
# keys.xml so that the debug build compiles), committed as one commit with a fixed identity.
RUN mkdir -p /workspace/testbed && cd /workspace/testbed && git init -q && \
    (git fetch -q --depth 1 https://gitee.com/mirrors/cgeo.git ${UPSTREAM_SHA} || \
     (sleep 20 && git fetch -q --depth 1 https://gitee.com/mirrors/cgeo.git ${UPSTREAM_SHA})) && \
    git checkout -q FETCH_HEAD && \
    rm -rf .github .idea Jenkinsfile .codacy.yml && \
    git apply /opt/bench/start-prep.patch && \
    rm -rf .git && git init -q -b main && git add -A -f && \
    GIT_AUTHOR_NAME='Android Bench' GIT_AUTHOR_EMAIL=android-bench@efflora.invalid \
    GIT_COMMITTER_NAME='Android Bench' GIT_COMMITTER_EMAIL=android-bench@efflora.invalid \
    GIT_AUTHOR_DATE='2000-01-01T00:00:00+0000' GIT_COMMITTER_DATE='2000-01-01T00:00:00+0000' \
      git -c commit.gpgsign=false commit -q -m start && \
    test "$(git rev-parse HEAD)" = "$START_SHA" && \
    cp -a .git /opt/bench/baseline.git && \
    git archive HEAD | gzip -n > /opt/bench/state-a.tar.gz && \
    sha256sum /opt/bench/state-a.tar.gz > /opt/bench/state-a.sha256 && \
    printf 'build/\n.gradle/\nbuild-cache/\nlocal.properties\n' >> .git/info/exclude
WORKDIR /workspace/testbed
# Gradle 6.8.3 from the Tencent mirror into the wrapper cache; every repository redirected to Aliyun / Tencent
# mirrors by an init script that stays active (offline builds look the cache up under these repositories).
COPY _chain/a4e395a4/gradle-dist.sh _chain/a4e395a4/mirrors.init.gradle _chain/a4e395a4/warmup.sh _chain/a4e395a4/warmup.init.gradle /opt/bench/
RUN bash /opt/bench/gradle-dist.sh && \
    mkdir -p /root/.gradle/init.d && cp /opt/bench/mirrors.init.gradle /root/.gradle/init.d/mirrors.gradle && \
    bash /opt/bench/warmup.sh
# Development workspace: the warmed start without the project's own tests (tests/src, tests/src-android, tests/res,
# tests/AndroidManifest.xml), committed as the single development commit; grading restores them byte for byte.
COPY _chain/a4e395a4/prepare_source.py /opt/bench/
RUN python3 /opt/bench/prepare_source.py && rm /opt/bench/prepare_source.py
COPY _chain/a4e395a4/build.sh /opt/bench/build.sh
RUN chmod +x /opt/bench/build.sh

# ===== chain stage c_25790cde: verify image of preview 42a2b9cd (11-03 r3-capture, frozen 3a92c257) =====
FROM c_a4e395a4 AS c_25790cde
COPY _chain/25790cde/visual-runtime /opt/bench/visual-runtime
RUN bash /opt/bench/visual-runtime/install_visual_runtime.sh 29

# Preserve warmed baseline APKs as diagnostics, never as candidate input to the capture harness.
# Incoming answer replay starts from an empty source directory.
RUN mkdir -p /opt/bench/start-apks && \
    find /workspace/testbed -type f -path '*/build/outputs/apk/*' -name '*.apk' -exec cp --parents {} /opt/bench/start-apks/ \; && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} +

# ===== chain stage c_b5df4543: verify image of preview 87791028 (11-03 facility-r3-capture, frozen 79d2375a) =====
FROM c_25790cde AS c_b5df4543_trusted_visual_sdk_cache
FROM c_a4e395a4 AS c_b5df4543
# Preserve this task's accepted private Git/Gradle environment; donor contributes only SDK/AVD files.
COPY --from=c_b5df4543_trusted_visual_sdk_cache /opt/bench-visual-sdk /opt/bench-visual-sdk
COPY --from=c_b5df4543_trusted_visual_sdk_cache /opt/bench-visual-avds /opt/bench-visual-avds
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpulse0 libgl1 libnss3 libxcomposite1 libxcursor1 libxi6 libxtst6 libx11-6 libxcb1 \
      libxdamage1 libxkbfile1 libasound2 libdbus-1-3 libfontconfig1 libfreetype6 libharfbuzz0b fonts-dejavu-core && \
    rm -rf /var/lib/apt/lists/*
RUN rm -rf /tests
COPY _chain/b5df4543/ /tests
COPY _chain/b5df4543/visual-runtime/start_visual_emulator.sh /opt/bench/visual-runtime/start_visual_emulator.sh
RUN mkdir -p /workspace/testbed && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} + && \
    python3 /tests/verify_facility_identity.py && chmod +x /tests/test.sh

# ===== chain stage c_8708f63b: verify image of preview 4980a57e (11-03 facility-r4-capture, frozen 156a29cd) =====
FROM c_b5df4543 AS c_8708f63b
# This successful corrected facility retains the exact accepted grader's Git/cache plus independent SDK.
# No old CAPTURE_REFERENCE or old verifier may survive into this candidate.
RUN rm -rf /tests
COPY _chain/8708f63b/ /tests
COPY _chain/8708f63b/visual-runtime/start_visual_emulator.sh /opt/bench/visual-runtime/start_visual_emulator.sh
RUN mkdir -p /workspace/testbed && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} + && \
    python3 /tests/verify_facility_identity.py && chmod +x /tests/test.sh
# ===== this task =====
FROM c_8708f63b
# Inherit the successful original-grader/cache/SDK facility, never the solver source as a cache substitute.
RUN rm -rf /tests
COPY . /tests
RUN rm -rf /tests/_chain
COPY visual-runtime/start_visual_emulator.sh /opt/bench/visual-runtime/start_visual_emulator.sh
RUN mkdir -p /workspace/testbed && \
    find /workspace/testbed -mindepth 1 -maxdepth 1 -exec rm -rf {} + && \
    python3 /tests/verify_facility_identity.py && chmod +x /tests/test.sh
