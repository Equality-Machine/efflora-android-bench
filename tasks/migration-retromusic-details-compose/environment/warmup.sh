#!/bin/bash
# 预热起点：两个 flavor 的 debug 构建、一次性的 Robolectric + Compose 测试（缓存 Robolectric 运行时与测试依赖），失败即构建失败。
set -euo pipefail
cd /workspace/testbed
# 构建期下载偶发 TLS 握手失败、仓库解析失败（平台网络抖动）：Gradle 内部重试加退避，外层每次调用最多试五次。
NET=(-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
     -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
g() {
  for attempt in 1 2 3 4 5; do
    python3 /opt/bench/net.py run ./gradlew --console=plain --no-daemon --max-workers=2 "${NET[@]}" \
      '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1g' "$@" && return 0
    echo "gradle attempt $attempt failed: $*" >&2; sleep 30
  done
  return 1
}
g :app:dependencies --configuration normalDebugRuntimeClasspath > /opt/bench/start-normalDebugRuntimeClasspath.txt
g :app:dependencies --configuration fdroidDebugRuntimeClasspath > /opt/bench/start-fdroidDebugRuntimeClasspath.txt
g :appthemehelper:dependencies --configuration debugRuntimeClasspath > /opt/bench/start-appthemehelper-debugRuntimeClasspath.txt
g :app:assembleNormalDebug :app:assembleFdroidDebug
mkdir -p app/src/test/java/bench/warmup
cp /opt/bench/WarmupTest.kt app/src/test/java/bench/warmup/WarmupTest.kt
g :app:testFdroidDebugUnitTest :app:testNormalDebugUnitTest --tests 'bench.warmup.*' -I /opt/bench/warmup.init.gradle
rm -rf app/src/test
# Robolectric 运行时 jar 另存一份，判分时离线读取
mkdir -p /opt/bench/robolectric-deps
find /root/.m2/repository/org/robolectric -name 'android-all*.jar' -exec cp {} /opt/bench/robolectric-deps/ \;
ls -la /opt/bench/robolectric-deps
# 起点 APK 的声明信息，供 validate 对比 applicationId 与 SDK 级别
/opt/android-sdk/build-tools/35.0.0/aapt2 dump badging app/build/outputs/apk/fdroid/debug/*.apk > /opt/bench/start-badging-fdroid.txt
/opt/android-sdk/build-tools/35.0.0/aapt2 dump badging app/build/outputs/apk/normal/debug/*.apk > /opt/bench/start-badging-normal.txt
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
test -z "$(git status --porcelain)"
