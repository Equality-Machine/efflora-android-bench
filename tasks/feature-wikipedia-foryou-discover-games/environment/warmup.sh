#!/bin/bash
# Warm the start commit for offline work: dependency reports, the alpha debug build, the existing unit tests of
# both modules (this also stores the Robolectric runtime the existing tests use in ~/.m2) and the ktlint
# classpath. A failing build fails the image; unit-test results are recorded in /opt/bench/start-test-results.
set -euo pipefail
cd /workspace/testbed
# Downloads from the mirrors occasionally lose the TLS handshake: retry inside Gradle and around it.
G=(./gradlew --console=plain --max-workers=4
   -Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000
   -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000)
retry() {
  for attempt in 1 2 3 4; do
    "$@" && return 0
    echo "attempt $attempt failed: $*" >&2
    sleep 20
  done
  return 1
}
for conf in alphaDebugRuntimeClasspath alphaDebugUnitTestRuntimeClasspath; do
  retry "${G[@]}" -q :app:dependencies --configuration "$conf" > "/opt/bench/start-app-$conf.txt"
done
retry "${G[@]}" :app:assembleAlphaDebug
# The existing Robolectric tests download their Android runtime jar from Maven Central at run time; during the
# image build it comes from the mirror instead and lands in ~/.m2, where offline runs find it.
tmp_init=/tmp/bench-warmup-unit.init.gradle
cat > "$tmp_init" <<'EOF'
allprojects {
  tasks.withType(Test).configureEach {
    ignoreFailures = true
    systemProperty 'robolectric.dependency.repo.url', 'https://maven.aliyun.com/repository/public'
  }
}
EOF
retry "${G[@]}" :app:testAlphaDebugUnitTest :analytics:testkitchen:testAlphaDebugUnitTest -I "$tmp_init" --continue
rm -f "$tmp_init"
mkdir -p /opt/bench/start-test-results
cp -a app/build/test-results/testAlphaDebugUnitTest /opt/bench/start-test-results/app
cp -a analytics/testkitchen/build/test-results/testAlphaDebugUnitTest /opt/bench/start-test-results/testkitchen 2>/dev/null || true
# ktlint is the repository's own style check; only its classpath is warmed, the result is recorded.
"${G[@]}" :app:ktlint > /opt/bench/start-ktlint.txt 2>&1 || echo "start ktlint failed" >> /opt/bench/start-ktlint.txt
./gradlew --stop
pkill -f KotlinCompileDaemon || true
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
test -z "$(git status --porcelain)"
