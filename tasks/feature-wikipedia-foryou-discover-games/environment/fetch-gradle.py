#!/usr/bin/env python3
"""Pre-seed the Gradle wrapper distribution the start commit asks for.

gradle-wrapper.properties points at services.gradle.org, which the image builders cannot reach. The same zip is
fetched from a mirror, checked, and put where the wrapper looks for it (wrapper/dists/<name>/<base36 md5 of the
distribution URL>/), so ./gradlew never downloads anything and the start commit stays untouched.
"""
import hashlib
import os
import subprocess
from pathlib import Path

WRAPPER_URL = "https://services.gradle.org/distributions/gradle-9.6.0-bin.zip"
MIRROR_URL = "https://mirrors.cloud.tencent.com/gradle/gradle-9.6.0-bin.zip"
SHA256 = "bbaeb2fef8710818cf0e261201dab964c572f92b942812df0c3620d62a529a01"


def base36(n):
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n:
        out = alphabet[n % 36] + out
        n //= 36
    return out or "0"


def main():
    key = base36(int(hashlib.md5(WRAPPER_URL.encode()).hexdigest(), 16))
    home = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    target_dir = home / "wrapper/dists/gradle-9.6.0-bin" / key
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "gradle-9.6.0-bin.zip"
    tmp = target_dir / "gradle-9.6.0-bin.zip.part"
    subprocess.run(["curl", "--fail", "--location", "--show-error", "--silent", "--retry", "6", "--retry-all-errors",
                    "--retry-delay", "5", "--connect-timeout", "30", "--max-time", "1200", MIRROR_URL,
                    "--output", str(tmp)], check=True)
    digest = hashlib.sha256()
    with tmp.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    print("gradle-9.6.0-bin.zip sha256", digest.hexdigest(), "->", target_dir, flush=True)
    if SHA256 and digest.hexdigest() != SHA256:
        tmp.unlink()
        raise SystemExit("gradle distribution checksum mismatch")
    tmp.replace(target)


if __name__ == "__main__":
    main()
