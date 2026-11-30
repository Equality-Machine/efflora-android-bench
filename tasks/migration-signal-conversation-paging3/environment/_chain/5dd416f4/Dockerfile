FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:d23e695f948ebf9723f43e87e77413c1f9c5d5b2ebfbe6c479d8c8f30b6aadb1 AS device
FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:a12fb59f85f209cb4345c0797987dd3eb35657ed5603a969b8d94c6ae48e5aac
RUN apt-get update -o APT::Update::Error-Mode=any && apt-get install -y --no-install-recommends \
    libpulse0 libxcomposite1 libxcursor1 libxi6 libxtst6 libxcb1 libxdamage1 \
    libxkbfile1 libasound2 libdbus-1-3 libharfbuzz0b fontconfig libgbm1 && rm -rf /var/lib/apt/lists/*
COPY --from=device /opt/android-sdk/emulator /opt/android-sdk/emulator
COPY --from=device /opt/android-sdk/system-images/android-34 /opt/android-sdk/system-images/android-34
COPY --from=device /opt/signal-avd /opt/signal-avd
ENV ANDROID_AVD_HOME=/opt/signal-avd
ENV PATH=/opt/android-sdk/emulator:$PATH
COPY baseline.init.gradle strict-dependencies.init.gradle rerun-tests.init.gradle warm-device-baseline.py /opt/signal-authoring/
WORKDIR /workspace/testbed
RUN python3 /opt/signal-authoring/warm-device-baseline.py && \
    test "$(git rev-parse HEAD)" = "abf47a7183849d73d706520eeecea01381327895" && \
    test -z "$(git status --porcelain)" && \
    find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} + && \
    rm -rf /opt/bench/gradle-home && cp -a /root/.gradle /opt/bench/gradle-home
