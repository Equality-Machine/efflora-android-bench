#!/usr/bin/env python3
"""intentgen build kit, step 3 of the fixed Dockerfile prefix: write down the mirrors the image's later steps use,
from the build arguments (defaults: the public mirrors the platform's image builders reach).

- $GRADLE_USER_HOME/init.d/zz-bench-mirrors.gradle: Maven repositories (mirrors.gradle.in with the URLs filled in;
  Gradle keys its dependency cache by repository URL, so the URLs stay in the image for the offline builds);
- /etc/pip.conf: the package index ($BENCH_PYPI + simple/; an http mirror is a trusted host). An index that does not
  answer gives way to the default, then to FALLBACKS (as apt.sh does for apt), and the build log says so;
- /opt/bench-build/mirrors.properties: every BENCH_* value, for a project's own scripts.

    python3 /opt/bench-build/mirrors.py
"""
import os
from pathlib import Path
import urllib.error
import urllib.request
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
DEFAULTS = {
    "BENCH_APT_MIRROR": "http://repo.huaweicloud.com/ubuntu/",
    "BENCH_MAVEN_CENTRAL": "https://maven.aliyun.com/repository/central/",
    "BENCH_MAVEN_GOOGLE": "https://maven.aliyun.com/repository/google/",
    "BENCH_GRADLE_PLUGIN": "https://maven.aliyun.com/repository/gradle-plugin/",
    "BENCH_MAVEN_PUBLIC": "https://maven.aliyun.com/repository/public/",
    "BENCH_JITPACK": "https://jitpack.io/",
    "BENCH_GRADLE_DIST": "https://repo.huaweicloud.com/gradle/",
    "BENCH_ANDROID_REPO": "https://dl.google.com/android/repository/",
    "BENCH_PYPI": "https://mirrors.cloud.tencent.com/pypi/",
}
# Aliyun's public mirror: the platform's builders reach it, but Aliyun limits it to about 1 Mbps for traffic from its
# own network (measured 2026-11-17: 48 KB/s for pip, against 4.5 MB/s from Tencent Cloud's)
FALLBACKS = {"BENCH_PYPI": "https://mirrors.aliyun.com/pypi/"}
PROBE_SECONDS = 15


def values(env=os.environ):
    """Each BENCH_* URL from the environment (the build arguments), else its default; always ending in /."""
    return {name: (env.get(name) or default).rstrip("/") + "/" for name, default in DEFAULTS.items()}


def answers(url, timeout=PROBE_SECONDS):
    """None when url answers (any status below 500), else why not."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bench-build"}),
                                    timeout=timeout) as response:
            response.read(1)
        return None
    except urllib.error.HTTPError as error:
        return None if error.code < 500 else f"HTTP {error.code}"
    except (urllib.error.URLError, OSError, ValueError) as error:
        return f"{type(error).__name__}: {getattr(error, 'reason', error)}"


def index_that_answers(urls, answers=answers):
    """urls with BENCH_PYPI moved to the first of (its value, the default, the fallback) whose index answers for one
    small project; unchanged when none answers (pip then says why)."""
    chosen = urls["BENCH_PYPI"]
    tried = []
    for url in dict.fromkeys([chosen, DEFAULTS["BENCH_PYPI"], FALLBACKS["BENCH_PYPI"]]):
        url = url.rstrip("/") + "/"
        problem = answers(url + "simple/pip/")
        if problem is None:
            if tried:
                print(f"bench-build: the package index {tried[0][0]} does not answer ({tried[0][1]}); using {url}")
            return {**urls, "BENCH_PYPI": url}
        tried.append((url, problem))
    print("bench-build: no package index answers: " + "; ".join(f"{url} ({problem})" for url, problem in tried))
    return urls


def init_script(urls):
    text = (HERE / "mirrors.gradle.in").read_text(encoding="utf-8")
    for name, url in urls.items():
        if "'" in url or "\\" in url:
            raise SystemExit(f"bench-build: {name}={url!r} cannot go into a Gradle string")
        text = text.replace(f"@{name}@", url)
    return text


def pip_conf(urls):
    index = urls["BENCH_PYPI"] + "simple/"
    lines = ["[global]", f"index-url = {index}", "timeout = 60", "retries = 5"]
    parts = urlsplit(index)
    if parts.scheme == "http":
        lines.append(f"trusted-host = {parts.hostname}")
    return "\n".join(lines) + "\n"


def main(env=os.environ, root="/", answers=answers):
    urls = index_that_answers(values(env), answers)
    root = Path(root)
    home = root / (env.get("GRADLE_USER_HOME") or "/root/.gradle").lstrip("/")
    targets = {home / "init.d" / "zz-bench-mirrors.gradle": init_script(urls),
               root / "etc" / "pip.conf": pip_conf(urls),
               root / "opt" / "bench-build" / "mirrors.properties":
                   "".join(f"{name}={url}\n" for name, url in urls.items())}
    for path, text in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"bench-build: wrote {path}")
    for name, url in urls.items():
        print(f"bench-build: {name}={url}")


if __name__ == "__main__":
    main()
