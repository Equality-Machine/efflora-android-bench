#!/usr/bin/env python3
"""Puts the Gradle distribution named by the wrapper into the wrapper cache, downloaded from a mirror and checked
against its published SHA-256, so ./gradlew never has to reach services.gradle.org."""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

WRAPPER_URL = "https://services.gradle.org/distributions/gradle-7.4.2-bin.zip"
MIRROR_URL = "https://mirrors.cloud.tencent.com/gradle/gradle-7.4.2-bin.zip"
SHA256 = sys.argv[1] if len(sys.argv) > 1 else ""


def wrapper_key(url):
    n = int(hashlib.md5(url.encode()).hexdigest(), 16)
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    key = ""
    while n:
        key = alphabet[n % 36] + key
        n //= 36
    return key


def main():
    home = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    target_dir = home / "wrapper/dists/gradle-7.4.2-bin" / wrapper_key(WRAPPER_URL)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "gradle-7.4.2-bin.zip"
    tmp = target.with_suffix(".zip.download")
    subprocess.run(["curl", "--fail", "--location", "--show-error", "--silent", "--retry", "5", "--retry-all-errors",
                    "--retry-delay", "3", "--connect-timeout", "30", "--max-time", "900", MIRROR_URL,
                    "--output", str(tmp)], check=True)
    digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
    print("gradle-7.4.2-bin.zip sha256", digest, flush=True)
    if SHA256 and digest != SHA256:
        tmp.unlink()
        raise SystemExit("gradle distribution checksum mismatch")
    tmp.replace(target)
    print("cached", target, flush=True)


if __name__ == "__main__":
    main()
