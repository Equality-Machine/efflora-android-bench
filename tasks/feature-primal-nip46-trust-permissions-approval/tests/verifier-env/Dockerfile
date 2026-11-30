# Grading layer (appended to environment/Dockerfile): emulator libraries, the official evaluator's Python
# packages, the API 35 emulator with its AVD, and the hidden tests' dependencies, injected by an init script in
# the warmed Gradle home and cached for offline grading.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpulse0 libxkbfile1 libxcomposite1 libxcursor1 libxdamage1 libxi6 libxtst6 libxrandr2 libasound2 \
      libdbus-1-3 libbsd0 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libegl1 libdrm2 libgbm1 libx11-xcb1 && \
    rm -rf /var/lib/apt/lists/*
RUN pip3 install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ \
      tomli==2.2.1 google-genai==2.29.0 pydantic==2.13.5 Pillow==11.3.0 numpy==2.2.6
RUN yes | sdkmanager 'emulator' 'system-images;android-35;default;x86_64' >/dev/null && \
    echo no | avdmanager create avd -n test_emulator_35 -k 'system-images;android-35;default;x86_64' -d pixel_6 --force && \
    printf 'hw.ramSize=4096\ndisk.dataPartition.size=6G\nhw.gpu.enabled=yes\nhw.gpu.mode=swiftshader_indirect\nhw.keyboard=yes\n' \
      >> /root/.android/avd/test_emulator_35.avd/config.ini && \
    /opt/android-sdk/emulator/emulator -list-avds | grep -qx test_emulator_35
ENV EMULATOR_NAME=test_emulator_35
COPY verifier-env/test-deps.init.gradle /opt/bench/gradle-home/init.d/
COPY verifier-env/warmup-verifier.sh verifier-env/boot-emulator.sh verifier-env/utp-warmup.init.gradle \
     verifier-env/VerifierSmokeTest.kt verifier-env/VerifierDeviceSmokeTest.kt /opt/bench/verifier/
RUN GRADLE_USER_HOME=/opt/bench/gradle-home bash /opt/bench/verifier/warmup-verifier.sh
