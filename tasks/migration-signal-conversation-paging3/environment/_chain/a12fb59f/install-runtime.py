#!/usr/bin/env python3
"""Install pinned JDK and Gradle archives during the cloud image build."""
import hashlib
import os
import subprocess
import tarfile
from pathlib import Path

JDK_URL = "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.12.1%2B1/OpenJDK21U-jdk_x64_linux_hotspot_21.0.12.1_1.tar.gz"
JDK_SHA = "ce79869e1307ed8ee1e2baa86a412b1eb5b75d10a01006d788a6f968bcfaee94"
GRADLE_URL = "https://services.gradle.org/distributions/gradle-9.6.0-all.zip"
GRADLE_SHA = "87a2216cc1f9122192d4e0fe905ffdf1b4c72cff797e9f733b174e157cadd396"

def fetch(url, digest, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-fL", "--retry", "4", "--connect-timeout", "30", "--max-time", "900", url, "-o", str(target)], check=True)
    with target.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()
    if actual != digest:
        raise RuntimeError(f"Archive checksum mismatch: {target}")

jdk = Path("/tmp/signal-jdk21.tar.gz")
fetch(JDK_URL, JDK_SHA, jdk)
dest = Path("/opt/signal-jdk21")
dest.mkdir(parents=True, exist_ok=True)
subprocess.run(["tar", "-xzf", str(jdk), "--strip-components=1", "-C", str(dest)], check=True)
jdk.unlink()

# Gradle Wrapper uses base-36 encoding of the unsigned URL MD5 for its cache key.
number = int(hashlib.md5(GRADLE_URL.encode()).hexdigest(), 16)
key = ""
alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
while number:
    key = alphabet[number % 36] + key
    number //= 36
gradle_home = Path(os.environ.get("GRADLE_USER_HOME", "/root/.gradle"))
fetch(GRADLE_URL, GRADLE_SHA, gradle_home / "wrapper/dists/gradle-9.6.0-all" / key / "gradle-9.6.0-all.zip")
