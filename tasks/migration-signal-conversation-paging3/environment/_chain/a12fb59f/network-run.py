#!/usr/bin/env python3
"""构建阶段网络：校验 Gradle 下载并设置 JVM 代理。"""
import hashlib
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path

GRADLE_URL = "https://services.gradle.org/distributions/gradle-9.3.1-all.zip"
GRADLE_SHA256 = "17f277867f6914d61b1aa02efab1ba7bb439ad652ca485cd8ca6842fccec6e43"


def java_environment(source):
    env = dict(source)
    options = []
    for protocol in ("http", "https"):
        value = env.get(protocol.upper() + "_PROXY") or env.get(protocol + "_proxy")
        if not value:
            continue
        proxy = urllib.parse.urlsplit(value)
        if proxy.scheme != "http" or not proxy.hostname or proxy.username or proxy.password:
            raise ValueError("Build proxy must be an HTTP proxy without embedded credentials")
        options.extend([f"-D{protocol}.proxyHost={proxy.hostname}",
                        f"-D{protocol}.proxyPort={proxy.port or 80}"])
    if options:
        bypass = ["localhost", "127.*", "[::1]"]
        for host in (env.get("NO_PROXY") or env.get("no_proxy") or "").split(","):
            host = host.strip()
            if not host or "/" in host or ":" in host:
                continue
            if host.startswith("."):
                bypass.extend([host[1:], "*" + host])
            else:
                bypass.append(host)
        options.append("-Dhttp.nonProxyHosts=" + "|".join(bypass))
        env["JAVA_TOOL_OPTIONS"] = " ".join(filter(None, [env.get("JAVA_TOOL_OPTIONS", ""), *options]))
    return env


def cache_gradle():
    # Gradle Wrapper 使用 URL 的无符号 MD5，并编码为 36 进制缓存目录。
    number = int(hashlib.md5(GRADLE_URL.encode()).hexdigest(), 16)
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    key = ""
    while number:
        key = alphabet[number % 36] + key
        number //= 36
    home = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    directory = home / "wrapper/dists/gradle-9.3.1-all" / key
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "gradle-9.3.1-all.zip"
    temporary = target.with_suffix(".zip.download")
    subprocess.run([
        "curl", "--fail", "--location", "--show-error", "--retry", "5",
        "--retry-all-errors", "--retry-delay", "3", "--retry-max-time", "900",
        "--connect-timeout", "30", "--max-time", "600", GRADLE_URL,
        "--output", str(temporary),
    ], check=True)
    digest = hashlib.sha256()
    with temporary.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != GRADLE_SHA256:
        temporary.unlink()
        raise ValueError("Gradle distribution checksum mismatch")
    temporary.replace(target)
    print("Gradle 9.3.1 distribution cached and SHA-256 verified", flush=True)


def main():
    if sys.argv[1:] == ["cache-gradle"]:
        cache_gradle()
        return
    if len(sys.argv) < 3 or sys.argv[1] != "run":
        raise SystemExit("Usage: build-network.py cache-gradle | run COMMAND [ARGS...]")
    os.execvpe(sys.argv[2], sys.argv[2:], java_environment(os.environ))


if __name__ == "__main__":
    main()
