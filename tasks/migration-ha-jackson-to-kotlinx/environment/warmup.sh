#!/bin/bash
# Warm every cache the agent and the grader need, record start-state facts, then leave the workspace exactly at the
# start commit.
#  1) the start state: dependency metadata of every configuration (lockfile writes work offline), every module's
#     debug build, the unit tests (Robolectric runtimes for the SDK levels in use), ktlint;
#  2) the declared kotlinx.serialization 1.8.1 + Retrofit 2.11.0 converter toolchain, through a throw-away edit that
#     adds them next to Jackson (serialization plugin in every Android module, core library desugaring in :common,
#     one @Serializable probe class), rewrites the lockfiles, builds and runs the probe; reverted afterwards.
set -uo pipefail
cd /workspace/testbed
B=/opt/bench
mkdir -p $B/start
NETOPTS='-Dorg.gradle.internal.repository.max.retries=8 -Dorg.gradle.internal.repository.initial.backoff=2000 -Dorg.gradle.internal.http.connectionTimeout=60000 -Dorg.gradle.internal.http.socketTimeout=120000'
g() {
  local i
  for i in 1 2 3 4 5 6; do
    python3 $B/net.py run ./gradlew --console=plain --no-daemon --no-configuration-cache --max-workers=4 \
      '-Dorg.gradle.jvmargs=-Xmx6g -XX:MaxMetaspaceSize=1536m -Dfile.encoding=UTF-8' $NETOPTS "$@" && return 0
    echo "gradle attempt $i failed: $*"; sleep 60
  done
  return 1
}
CONFIGS=(":common debugRuntimeClasspath" ":app fullDebugRuntimeClasspath" ":app minimalDebugRuntimeClasspath"
         ":wear debugRuntimeClasspath" ":automotive fullDebugRuntimeClasspath" ":automotive minimalDebugRuntimeClasspath")
classpaths() {  # $1 = file prefix
  local prefix=$1 c mod conf
  for c in "${CONFIGS[@]}"; do
    mod=${c% *}; conf=${c#* }
    g -q $mod:dependencies --configuration $conf > $B/start/$prefix-${mod#:}-$conf.txt || return 1
  done
}
BUILD=(:common:assembleDebug :app:assembleFullDebug :app:assembleMinimalDebug :wear:assembleDebug
       :automotive:assembleFullDebug :automotive:assembleMinimalDebug)
TESTS=(:common:testDebugUnitTest :app:testFullDebugUnitTest :wear:testDebugUnitTest)

set -e
# 1) start state
classpaths classpath-start
g alldependencies > $B/start/alldependencies.log
g "${BUILD[@]}"
for m in common app wear; do
  mkdir -p $m/src/test/kotlin/bench/warmup
  cp $B/WarmupTest.kt $m/src/test/kotlin/bench/warmup/WarmupTest.kt
done
g "${TESTS[@]}" -I $B/warmup.init.gradle
mkdir -p $B/start/test-results
for m in common app wear; do cp -r $m/build/test-results $B/start/test-results/$m 2>/dev/null || true; done
rm -rf common/src/test/kotlin/bench app/src/test/kotlin/bench wear/src/test/kotlin/bench
g :lint:test -I $B/warmup.init.gradle || echo "lint tests: warm-up incomplete"
g ktlintCheck --continue || echo "ktlint: warm-up incomplete (style findings are fine)"
mkdir -p $B/robolectric-deps
find /root/.m2/repository/org/robolectric -name 'android-all*.jar' -exec cp {} $B/robolectric-deps/ \;
ls -la $B/robolectric-deps
set +e

# 2) kotlinx.serialization 1.8.1 + Retrofit 2.11.0 converter (declared in gradle/libs.versions.toml)
python3 - <<'PY'
from pathlib import Path


def edit(rel, old, new):
    p = Path(rel)
    t = p.read_text()
    assert t.count(old) == 1, (rel, old)
    p.write_text(t.replace(old, new))


edit('build.gradle.kts', '    alias(libs.plugins.ksp).apply(false)\n',
     '    alias(libs.plugins.ksp).apply(false)\n    alias(libs.plugins.kotlin.serialization).apply(false)\n')
conv = 'build-logic/convention/src/main/kotlin/AndroidCommonConventionPlugin.kt'
edit(conv, '            apply(plugin = libs.plugins.ksp.getPluginId())\n',
     '            apply(plugin = libs.plugins.ksp.getPluginId())\n'
     '            apply(plugin = libs.plugins.kotlin.serialization.getPluginId())\n')
edit(conv, '                    targetCompatibility(libs.versions.javaVersion.get())\n',
     '                    targetCompatibility(libs.versions.javaVersion.get())\n'
     '                    isCoreLibraryDesugaringEnabled = true\n')
edit(conv, '                    "lintChecks"(project(":lint"))\n',
     '                    "lintChecks"(project(":lint"))\n'
     '                    "coreLibraryDesugaring"(libs.tools.desugar.jdk)\n'
     '                    "implementation"(libs.kotlinx.serialization.json)\n')
edit('common/build.gradle.kts', '    api(libs.retrofit)\n',
     '    api(platform("com.squareup.retrofit2:retrofit-bom:2.11.0"))\n'
     '    api("com.squareup.retrofit2:retrofit:2.11.0")\n'
     '    implementation(libs.retrofit.converter.kotlinx.serialization)\n')
# With the plugin applied, the dormant @Serializable on the web view's NavigateTo message (its parent class is not
# serializable) stops compiling; the warm-up only needs the toolchain, so the annotation goes.
edit('app/src/main/kotlin/io/homeassistant/companion/android/webview/externalbus/ExternalBusMessage.kt',
     '@Serializable\nclass NavigateTo', 'class NavigateTo')
probe = Path('common/src/main/kotlin/bench/serializationwarmup/Probe.kt')
probe.parent.mkdir(parents=True)
probe.write_text('''package bench.serializationwarmup

import java.time.ZonedDateTime
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNamingStrategy
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

@Serializable
data class Probe(val entityId: String, val attributes: Map<String, String> = emptyMap(), val radius: Double? = null)

@OptIn(kotlinx.serialization.ExperimentalSerializationApi::class)
val probeJson = Json {
    ignoreUnknownKeys = true
    namingStrategy = JsonNamingStrategy.SnakeCase
}

fun probeRoundTrip(): String = probeJson.encodeToString(Probe.serializer(), Probe("light.a", mapOf("b" to "c"), 1.5)) +
    ZonedDateTime.parse("2025-01-01T10:00:00.123456+00:00").toInstant().toEpochMilli()

fun probeRetrofit(): Retrofit = Retrofit.Builder().baseUrl("http://localhost/")
    .addConverterFactory(probeJson.asConverterFactory("application/json".toMediaType())).build()
''')
test = Path('common/src/test/kotlin/bench/serializationwarmup/ProbeTest.kt')
test.parent.mkdir(parents=True)
test.write_text('''package bench.serializationwarmup

import org.junit.Assert.assertTrue
import org.junit.Test

class ProbeTest {
    @Test
    fun roundTrip() {
        assertTrue(probeRoundTrip().startsWith("{\\"entity_id\\":\\"light.a\\""))
        probeRetrofit()
    }
}
''')
PY
WITH=ok
g alldependencies --write-locks > $B/start/alldependencies-with.log || WITH=locks-failed
classpaths classpath-with || WITH="$WITH,classpath-failed"
g "${BUILD[@]}" || WITH="$WITH,build-failed"
g :common:testDebugUnitTest --tests 'bench.serializationwarmup.*' -I $B/warmup.init.gradle || WITH="$WITH,test-run-failed"
ls common/build/test-results/testDebugUnitTest/ 2>/dev/null
cp -r common/build/test-results/testDebugUnitTest $B/start/with-test-results 2>/dev/null
git diff --stat > $B/start/with-lockfile-diff.txt
echo "$WITH" > $B/start/with-warmup.status
echo "SERIALIZATION WARMUP: $WITH"
git checkout -q -- . && git clean -fdxq -e local.properties

# leave the workspace exactly at the start commit
./gradlew --stop >/dev/null 2>&1
find . -type d \( -name build -o -name .gradle -o -name .kotlin \) -prune -exec rm -rf {} +
git status --porcelain
test -z "$(git status --porcelain)"
