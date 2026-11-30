#!/usr/bin/env python3
"""Places the Gradle distribution of the wrapper where gradlew looks for it (services.gradle.org is not
reachable from the image builders; the Tencent mirror serves the same file, checked against the wrapper's
distributionSha256Sum)."""
import hashlib
import os
import subprocess
from pathlib import Path

WRAPPER_URL = "https://services.gradle.org/distributions/gradle-8.14.4-bin.zip"
MIRROR_URL = "https://mirrors.cloud.tencent.com/gradle/gradle-8.14.4-bin.zip"
SHA256 = "f1771298a70f6db5a29daf62378c4e18a17fc33c9ba6b14362e0cdf40610380d"


def base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n:
        out = digits[n % 36] + out
        n //= 36
    return out or "0"


def main():
    home = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    key = base36(int(hashlib.md5(WRAPPER_URL.encode()).hexdigest(), 16))
    target_dir = home / "wrapper/dists/gradle-8.14.4-bin" / key
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "gradle-8.14.4-bin.zip"
    tmp = target.with_suffix(".zip.download")
    subprocess.run(["curl", "--fail", "--location", "--silent", "--show-error", "--retry", "8", "--retry-all-errors",
                    "--retry-delay", "5", "--connect-timeout", "30", "--max-time", "900", MIRROR_URL,
                    "--output", str(tmp)], check=True)
    digest = hashlib.sha256()
    with tmp.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != SHA256:
        tmp.unlink()
        raise SystemExit("gradle distribution checksum mismatch")
    tmp.replace(target)
    print("gradle 8.14.4 cached in", target_dir, flush=True)


if __name__ == "__main__":
    main()
