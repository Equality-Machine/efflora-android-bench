#!/bin/bash
set -euo pipefail
version=14-robolectric-10818077-i7
artifact=android-all-instrumented
base="https://repo.maven.apache.org/maven2/org/robolectric/$artifact/$version"
directory="/root/.m2/repository/org/robolectric/$artifact/$version"
mkdir -p "$directory"
cd "$directory"
for extension in jar jar.sha512 pom pom.sha512; do
  curl -fL --retry 4 "$base/$artifact-$version.$extension" -o "$artifact-$version.$extension"
done
printf '%s  %s\n' '7cdc0b1306e7865f1acd25a363073149654caee5b8e278c5ae37ff4724185724eff39f0b0111800b521e640bb28698d9d2e655134a801569a0f07470e7b5f455' "$artifact-$version.jar" | sha512sum -c -
