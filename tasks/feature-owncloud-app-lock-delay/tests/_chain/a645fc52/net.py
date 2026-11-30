#!/usr/bin/env python3
"""Build-time network helpers.

cache-gradle  put the Gradle 7.3 distribution of the start commit's wrapper into the wrapper cache, fetched from a
              mirror the image builders can reach (services.gradle.org is not), verified against the official sha256.
run CMD...    run CMD with the build proxy (if any) passed on to the JVM.
"""
import hashlib, os, subprocess, sys, urllib.parse
from pathlib import Path

# The URL the wrapper asks for (gradle/wrapper/gradle-wrapper.properties) decides the cache directory name.
WRAPPER_URL = "https://services.gradle.org/distributions/gradle-7.3-bin.zip"
MIRRORS = [
    "https://mirrors.cloud.tencent.com/gradle/gradle-7.3-bin.zip",
    "https://mirrors.aliyun.com/gradle/distributions/v7.3.0/gradle-7.3-bin.zip",
]
GRADLE_SHA256 = "de8f52ad49bdc759164f72439a3bf56ddb1589c4cde802d3cec7d6ad0e0ee410"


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


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cache_gradle():
    n = int(hashlib.md5(WRAPPER_URL.encode()).hexdigest(), 16)
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    key = ""
    while n:
        key = alphabet[n % 36] + key
        n //= 36
    home = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    d = home / "wrapper/dists/gradle-7.3-bin" / key
    d.mkdir(parents=True, exist_ok=True)
    target = d / "gradle-7.3-bin.zip"
    tmp = target.with_suffix(".zip.download")
    for url in MIRRORS * 2:
        tmp.unlink(missing_ok=True)
        r = subprocess.run(["curl", "--fail", "--location", "--show-error", "--retry", "5", "--retry-all-errors",
                            "--retry-delay", "3", "--connect-timeout", "30", "--max-time", "900", url,
                            "--output", str(tmp)])
        if r.returncode == 0:
            got = sha256(tmp)
            if got == GRADLE_SHA256:
                tmp.replace(target)
                print("gradle 7.3 cached from", url, flush=True)
                return
            print(f"checksum mismatch from {url}: {got}", flush=True)
    tmp.unlink(missing_ok=True)
    raise SystemExit("could not fetch a verified gradle-7.3-bin.zip")


if __name__ == "__main__":
    if sys.argv[1:] == ["cache-gradle"]:
        cache_gradle()
    elif len(sys.argv) >= 3 and sys.argv[1] == "run":
        os.execvpe(sys.argv[2], sys.argv[2:], java_env(os.environ))
    else:
        raise SystemExit("usage: net.py cache-gradle | run CMD...")
