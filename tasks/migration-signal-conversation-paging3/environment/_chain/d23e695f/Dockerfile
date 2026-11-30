FROM --platform=linux/amd64 efflora-acr-registry-vpc.cn-hangzhou.cr.aliyuncs.com/efflora/tasks@sha256:65c6f705006e2eaed8785a12485d91840e683ef963ea09584e3d4f8745970b48
RUN apt-get update -o APT::Update::Error-Mode=any && apt-get install -y --no-install-recommends \
    libpulse0 libxcomposite1 libxcursor1 libxi6 libxtst6 libxcb1 libxdamage1 \
    libxkbfile1 libasound2 libdbus-1-3 libharfbuzz0b fontconfig libgbm1 && rm -rf /var/lib/apt/lists/*
RUN sdkmanager 'emulator' 'system-images;android-34;default;x86_64'
ENV ANDROID_AVD_HOME=/opt/signal-avd
ENV PATH=/opt/android-sdk/emulator:$PATH
RUN mkdir -p /opt/signal-avd && echo no | avdmanager create avd -n signal-author-baseline \
    -k 'system-images;android-34;default;x86_64' -d pixel_6 --force
COPY configure-avd.py /opt/signal-device/configure-avd.py
RUN python3 /opt/signal-device/configure-avd.py
