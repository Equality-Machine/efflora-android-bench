#!/usr/bin/env python3
"""构建阶段网络：预取 Gradle 发行包并校验；给 JVM 设置代理（照 T10 build-network.py）。"""
import hashlib, os, subprocess, sys, urllib.parse
from pathlib import Path

GRADLE_URL = "https://services.gradle.org/distributions/gradle-8.14.2-bin.zip"
GRADLE_SHA256 = "7197a12f450794931532469d4ff21a59ea2c1cd59a3ec3f89c035c3c420a6999"


def java_env(src):
    env = dict(src)
    opts = []
    for proto in ("http", "https"):
        v = env.get(proto.upper() + "_PROXY") or env.get(proto + "_proxy")
        if not v:
            continue
        p = urllib.parse.urlsplit(v)
        if p.scheme != "http" or not p.hostname or p.username or p.password:
            raise ValueError("proxy must be plain http without credentials")
        opts += [f"-D{proto}.proxyHost={p.hostname}", f"-D{proto}.proxyPort={p.port or 80}"]
    if opts:
        bypass = ["localhost", "127.*", "[::1]"]
        for h in (env.get("NO_PROXY") or env.get("no_proxy") or "").split(","):
            h = h.strip()
            if not h or "/" in h or ":" in h:
                continue
            bypass += [h[1:], "*" + h] if h.startswith(".") else [h]
        opts.append("-Dhttp.nonProxyHosts=" + "|".join(bypass))
        env["JAVA_TOOL_OPTIONS"] = " ".join(filter(None, [env.get("JAVA_TOOL_OPTIONS", ""), *opts]))
    return env


def cache_gradle():
    n = int(hashlib.md5(GRADLE_URL.encode()).hexdigest(), 16)
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    key = ""
    while n:
        key = alphabet[n % 36] + key
        n //= 36
    home = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    d = home / "wrapper/dists/gradle-8.14.2-bin" / key
    d.mkdir(parents=True, exist_ok=True)
    target = d / "gradle-8.14.2-bin.zip"
    tmp = target.with_suffix(".zip.download")
    subprocess.run(["curl", "--fail", "--location", "--show-error", "--retry", "5", "--retry-all-errors",
                    "--retry-delay", "3", "--connect-timeout", "30", "--max-time", "900", GRADLE_URL,
                    "--output", str(tmp)], check=True)
    h = hashlib.sha256()
    with tmp.open("rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    if h.hexdigest() != GRADLE_SHA256:
        tmp.unlink()
        raise ValueError("gradle checksum mismatch")
    tmp.replace(target)
    print("gradle 8.14.2 cached", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["cache-gradle"]:
        cache_gradle()
    elif len(sys.argv) >= 3 and sys.argv[1] == "run":
        os.execvpe(sys.argv[2], sys.argv[2:], java_env(os.environ))
    else:
        raise SystemExit("usage: net.py cache-gradle | run CMD...")
