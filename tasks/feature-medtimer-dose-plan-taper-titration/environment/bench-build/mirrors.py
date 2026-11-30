#!/usr/bin/env python3
"""intentgen build kit, step 3 of the fixed Dockerfile prefix: write down the mirrors the image's later steps use,
from the build arguments (defaults: the public mirrors the platform's image builders reach).

- $GRADLE_USER_HOME/init.d/zz-bench-mirrors.gradle: Maven repositories (mirrors.gradle.in with the URLs filled in;
  Gradle keys its dependency cache by repository URL, so the URLs stay in the image for the offline builds);
- /etc/pip.conf: the package index ($BENCH_PYPI + simple/; an http mirror is a trusted host);
- /opt/bench-build/mirrors.properties: every BENCH_* value, for a project's own scripts.

    python3 /opt/bench-build/mirrors.py
"""
import os
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
DEFAULTS = {
    "BENCH_APT_MIRROR": "http://mirrors.aliyun.com/ubuntu/",
    "BENCH_MAVEN_CENTRAL": "https://maven.aliyun.com/repository/central/",
    "BENCH_MAVEN_GOOGLE": "https://maven.aliyun.com/repository/google/",
    "BENCH_GRADLE_PLUGIN": "https://maven.aliyun.com/repository/gradle-plugin/",
    "BENCH_MAVEN_PUBLIC": "https://maven.aliyun.com/repository/public/",
    "BENCH_JITPACK": "https://jitpack.io/",
    "BENCH_GRADLE_DIST": "https://repo.huaweicloud.com/gradle/",
    "BENCH_ANDROID_REPO": "https://dl.google.com/android/repository/",
    "BENCH_PYPI": "https://mirrors.aliyun.com/pypi/",
}


def values(env=os.environ):
    """Each BENCH_* URL from the environment (the build arguments), else its default; always ending in /."""
    return {name: (env.get(name) or default).rstrip("/") + "/" for name, default in DEFAULTS.items()}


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


def main(env=os.environ, root="/"):
    urls = values(env)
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
