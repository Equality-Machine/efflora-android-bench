#!/bin/bash
# services.gradle.org is not reachable from the image builders: put the wrapper's distribution (same file, from the
# Tencent mirror, checked against the official sha256) where ./gradlew looks for it, so the wrapper never downloads.
set -euo pipefail
URL='https://services.gradle.org/distributions/gradle-5.6.3-bin.zip'
MIRROR='https://mirrors.cloud.tencent.com/gradle/gradle-5.6.3-bin.zip'
SHA='60a6d8f687e3e7a4bc901cc6bc3db190efae0f02f0cc697e323e0f9336f224a3'
key=$(python3 -c 'import hashlib,sys
n=int(hashlib.md5(sys.argv[1].encode()).hexdigest(),16); a="0123456789abcdefghijklmnopqrstuvwxyz"; s=""
while n: s=a[n%36]+s; n//=36
print(s)' "$URL")
dir="${GRADLE_USER_HOME:-/root/.gradle}/wrapper/dists/gradle-5.6.3-bin/$key"
mkdir -p "$dir"
curl -fL --retry 5 --retry-all-errors --retry-delay 3 --connect-timeout 30 -sS "$MIRROR" -o "$dir/gradle-5.6.3-bin.zip.part"
echo "$SHA  $dir/gradle-5.6.3-bin.zip.part" | sha256sum -c -
mv "$dir/gradle-5.6.3-bin.zip.part" "$dir/gradle-5.6.3-bin.zip"
echo "gradle 5.6.3 seeded in $dir"
