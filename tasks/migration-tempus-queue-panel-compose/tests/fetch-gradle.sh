#!/bin/bash
# Pre-seeds the Gradle wrapper distribution: services.gradle.org is unreachable from the image builders, so the
# same zip comes from the Tencent mirror and is put where the wrapper looks for distributionUrl's download.
set -euo pipefail
VERSION=9.8.0
SHA256=bafd5ce9cfaea0fbccfdc8439a1ac42fbd4cd9c89dc9a988228d8a2639a58e6c
URL=https://services.gradle.org/distributions/gradle-$VERSION-bin.zip
KEY=$(python3 -c "
import hashlib, sys
n = int(hashlib.md5(sys.argv[1].encode()).hexdigest(), 16); a = '0123456789abcdefghijklmnopqrstuvwxyz'; k = ''
while n: k = a[n % 36] + k; n //= 36
print(k)" "$URL")
DIR=${GRADLE_USER_HOME:-/root/.gradle}/wrapper/dists/gradle-$VERSION-bin/$KEY
mkdir -p "$DIR"
curl -fL --retry 5 --retry-all-errors --retry-delay 3 --connect-timeout 30 --max-time 900 \
  https://mirrors.cloud.tencent.com/gradle/gradle-$VERSION-bin.zip -o "$DIR/gradle-$VERSION-bin.zip.part"
echo "$SHA256  $DIR/gradle-$VERSION-bin.zip.part" | sha256sum -c -
mv "$DIR/gradle-$VERSION-bin.zip.part" "$DIR/gradle-$VERSION-bin.zip"
echo "gradle $VERSION cached in $DIR"
