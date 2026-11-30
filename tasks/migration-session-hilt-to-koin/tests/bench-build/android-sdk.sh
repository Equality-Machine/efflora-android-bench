#!/bin/sh
# intentgen build kit, step 2 of the fixed Dockerfile prefix: the Android command-line tools (checked against the
# sha1 Google's repository lists), an sdkmanager in /opt/bench-build/bin that downloads from $BENCH_ANDROID_REPO
# (a build argument, default Google's repository; sdkmanager reads it as SDK_TEST_BASE_URL) with Java 17 or later,
# the licenses, then the SDK packages given. Later steps that call sdkmanager go through the same mirror.
#   sh /opt/bench-build/android-sdk.sh 'platforms;android-36' 'build-tools;36.0.0' ...
set -eu
default=https://dl.google.com/android/repository/
repo="${BENCH_ANDROID_REPO:-$default}"
repo="${repo%/}/"
tools=commandlinetools-linux-11076708_latest.zip
sha1=d313adb7aedccf6cf0cfca51ec180f0059f5f8f8
sdk="${ANDROID_HOME:-/opt/android-sdk}"
fetch() {
  rm -f /tmp/cmdline-tools.zip
  curl -fsSL --retry 4 --retry-delay 5 --connect-timeout 30 --speed-limit 1024 --speed-time 120 \
    "$1$tools" -o /tmp/cmdline-tools.zip && echo "$sha1  /tmp/cmdline-tools.zip" | sha1sum -c - >/dev/null
}
if ! fetch "$repo"; then
  [ "$repo" != "$default" ] || exit 1
  echo "bench-build: $repo$tools failed; using $default" >&2
  fetch "$default"
fi
mkdir -p "$sdk/cmdline-tools"
unzip -q /tmp/cmdline-tools.zip -d "$sdk/cmdline-tools"
mv "$sdk/cmdline-tools/cmdline-tools" "$sdk/cmdline-tools/latest"
rm /tmp/cmdline-tools.zip
java=""
for version in 25 21 17; do
  if [ -x "/usr/lib/jvm/java-$version-openjdk-amd64/bin/java" ]; then
    java="/usr/lib/jvm/java-$version-openjdk-amd64"
    break
  fi
done
[ -n "$java" ] || { echo "bench-build: sdkmanager needs Java 17 or later" >&2; exit 1; }
mkdir -p /opt/bench-build/bin
cat > /opt/bench-build/bin/sdkmanager <<EOF
#!/bin/sh
# intentgen build kit: sdkmanager with Java 17 or later, downloading from \$BENCH_ANDROID_REPO (default Google's).
# An empty proxy variable makes sdkmanager exit ("could not be parsed"): unset it.
[ -n "\${HTTP_PROXY-x}" ] || unset HTTP_PROXY
[ -n "\${HTTPS_PROXY-x}" ] || unset HTTPS_PROXY
[ -n "\${http_proxy-x}" ] || unset http_proxy
[ -n "\${https_proxy-x}" ] || unset https_proxy
repo="\${BENCH_ANDROID_REPO:-$default}"
export JAVA_HOME=$java SDK_TEST_BASE_URL="\${repo%/}/"
exec $sdk/cmdline-tools/latest/bin/sdkmanager "\$@"
EOF
chmod 755 /opt/bench-build/bin/sdkmanager
if ! yes | /opt/bench-build/bin/sdkmanager --licenses > /tmp/sdkmanager.log 2>&1 ||
   ! /opt/bench-build/bin/sdkmanager --install "$@" >> /tmp/sdkmanager.log 2>&1; then
  tail -n 40 /tmp/sdkmanager.log
  exit 1
fi
rm -f /tmp/sdkmanager.log
for package in "$@"; do
  path="$sdk/$(printf '%s' "$package" | tr ';' '/')"
  [ -d "$path" ] || { echo "bench-build: sdkmanager did not install $package ($path)" >&2; exit 1; }
done
