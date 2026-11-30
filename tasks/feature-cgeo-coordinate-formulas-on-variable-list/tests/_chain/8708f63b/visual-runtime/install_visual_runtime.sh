#!/bin/bash
# Verifier-only emulator layer. The app's original SDK/JDK/cache and frozen Git tree stay intact.
set -eu
VISUAL_ANDROID_API="${1:-29}"
VISUAL_SDK=/opt/bench-visual-sdk
VISUAL_AVDS=/opt/bench-visual-avds
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl unzip openjdk-17-jre-headless \
  libpulse0 libgl1 libnss3 libxcomposite1 libxcursor1 libxi6 libxtst6 libx11-6 libxcb1 \
  libxdamage1 libxkbfile1 libasound2 libdbus-1-3 libfontconfig1 libfreetype6 libharfbuzz0b fonts-dejavu-core
rm -rf /var/lib/apt/lists/*
mkdir -p "$VISUAL_SDK/cmdline-tools" "$VISUAL_AVDS"
curl -fL --retry 5 --retry-delay 3 https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -o /tmp/bench-visual-tools.zip
unzip -q /tmp/bench-visual-tools.zip -d "$VISUAL_SDK/cmdline-tools"
mv "$VISUAL_SDK/cmdline-tools/cmdline-tools" "$VISUAL_SDK/cmdline-tools/latest"
rm /tmp/bench-visual-tools.zip
VISUAL_JAVA=/usr/lib/jvm/java-17-openjdk-amd64
(yes || true) | JAVA_HOME="$VISUAL_JAVA" "$VISUAL_SDK/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$VISUAL_SDK" --licenses >/dev/null
JAVA_HOME="$VISUAL_JAVA" "$VISUAL_SDK/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$VISUAL_SDK" \
  platform-tools emulator "system-images;android-$VISUAL_ANDROID_API;google_apis;x86_64"
printf 'no\n' | ANDROID_HOME="$VISUAL_SDK" ANDROID_SDK_ROOT="$VISUAL_SDK" ANDROID_AVD_HOME="$VISUAL_AVDS" JAVA_HOME="$VISUAL_JAVA" \
  "$VISUAL_SDK/cmdline-tools/latest/bin/avdmanager" create avd --force -n bench_visual \
  -k "system-images;android-$VISUAL_ANDROID_API;google_apis;x86_64" -d pixel
cat >> "$VISUAL_AVDS/bench_visual.avd/config.ini" <<'EOF'
hw.ramSize=2048
hw.keyboard=yes
hw.lcd.width=360
hw.lcd.height=640
hw.lcd.density=160
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect
disk.dataPartition.size=2G
showDeviceFrame=no
EOF
printf '%s\n' "$VISUAL_ANDROID_API" > "$VISUAL_SDK/bench-api.txt"
