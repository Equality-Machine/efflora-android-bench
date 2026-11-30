#!/bin/bash
# Put the Gradle distribution named by the wrapper (services.gradle.org, unreachable for the image builders) into
# the wrapper cache, fetched from the Tencent mirror and checked against the official SHA-256.
set -euo pipefail
URL='https://services.gradle.org/distributions/gradle-6.8.3-all.zip'
MIRROR='https://mirrors.cloud.tencent.com/gradle/gradle-6.8.3-all.zip'
SHA256='9af5c8e7e2cd1a3b0f694a4ac262b9f38c75262e74a9e8b5101af302a6beadd7'
grep -qF "distributionUrl=${URL/:/\\:}" /workspace/testbed/gradle/wrapper/gradle-wrapper.properties
key=$(python3 -c 'import hashlib,sys
n=int(hashlib.md5(sys.argv[1].encode()).hexdigest(),16); a="0123456789abcdefghijklmnopqrstuvwxyz"; s=""
while n: s=a[n%36]+s; n//=36
print(s)' "$URL")
dir="${GRADLE_USER_HOME:-$HOME/.gradle}/wrapper/dists/gradle-6.8.3-all/$key"
mkdir -p "$dir"
curl -fL --retry 5 --retry-all-errors --retry-delay 3 --connect-timeout 30 -o "$dir/gradle-6.8.3-all.zip.part" "$MIRROR"
echo "$SHA256  $dir/gradle-6.8.3-all.zip.part" | sha256sum -c -
mv "$dir/gradle-6.8.3-all.zip.part" "$dir/gradle-6.8.3-all.zip"
