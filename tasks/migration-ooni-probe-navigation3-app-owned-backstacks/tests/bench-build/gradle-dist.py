#!/usr/bin/env python3
"""intentgen build kit: put the Gradle distribution the project's wrapper names into the wrapper's cache, so the
wrapper never downloads it (services.gradle.org is out of the platform's image builders' reach). Run it once the
project is in place, before the first ./gradlew:

    python3 /opt/bench-build/gradle-dist.py [PROJECT_DIR] [--sha256 HEX]

PROJECT_DIR (default /workspace/testbed) holds gradle/wrapper/gradle-wrapper.properties. The zip comes from
$BENCH_GRADLE_DIST (a build argument: a folder of gradle-<version>-bin.zip and -all.zip; default Huawei Cloud's),
else from that default, and must match a sha256: --sha256, else the properties' distributionSha256Sum, else the
mirror's <zip>.sha256. It lands where the wrapper would have put its own download:
<zipStoreBase>/<zipStorePath>/gradle-<version>-<type>/<md5 of distributionUrl in base 36>/.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit

DEFAULT = "https://repo.huaweicloud.com/gradle/"
NAME = re.compile(r"^gradle-[0-9][0-9A-Za-z.+-]*-(?:bin|all)\.zip$")
HEX = re.compile(r"\b([0-9a-fA-F]{64})\b")
ESCAPES = {"t": "\t", "n": "\n", "r": "\r", "f": "\f"}
CURL = ["curl", "-fsSL", "--retry", "3", "--retry-delay", "5", "--connect-timeout", "30",
        "--speed-limit", "1024", "--speed-time", "120"]


def _unescape(text):
    out, i = [], 0
    while i < len(text):
        char = text[i]
        if char == "\\" and i + 1 < len(text):
            following = text[i + 1]
            if following == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", text[i + 2:i + 6]):
                out.append(chr(int(text[i + 2:i + 6], 16)))
                i += 6
                continue
            out.append(ESCAPES.get(following, following))
            i += 2
            continue
        out.append(char)
        i += 1
    return "".join(out)


def properties(text):
    """A Java .properties file as a dict (comments, continuation lines, = : or blank separators, escapes)."""
    logical, current = [], ""
    for raw in text.splitlines():
        line = raw.lstrip()
        if not current and (not line or line[0] in "#!"):
            continue
        trailing = len(line) - len(line.rstrip("\\"))
        if trailing % 2:
            current += line[:-1]
            continue
        logical.append(current + line)
        current = ""
    if current:
        logical.append(current)
    values = {}
    for line in logical:
        i = 0
        while i < len(line) and line[i] not in "=: \t\f":
            i += 2 if line[i] == "\\" else 1
        key, rest = line[:i], line[i:].lstrip(" \t\f")
        if rest[:1] in ("=", ":"):
            rest = rest[1:].lstrip(" \t\f")
        values[_unescape(key)] = _unescape(rest)
    return values


def dist_hash(url):
    """The wrapper's folder name for a distribution URL: md5 of the URL (without user info), base 36."""
    parts = urlsplit(url)
    if parts.username is not None or parts.password is not None:
        url = urlunsplit(parts._replace(netloc=parts.hostname + (f":{parts.port}" if parts.port else "")))
    number = int(hashlib.md5(url.encode("utf-8")).hexdigest(), 16)
    digits, out = "0123456789abcdefghijklmnopqrstuvwxyz", ""
    while number:
        number, rest = divmod(number, 36)
        out = digits[rest] + out
    return out or "0"


def target(project, props, env=os.environ):
    """(zip file name, folder the wrapper looks in) for the project's wrapper properties."""
    url = props.get("distributionUrl")
    if not url:
        raise SystemExit("bench-build: gradle-wrapper.properties has no distributionUrl")
    name = urlsplit(url).path.rsplit("/", 1)[-1]
    if not NAME.match(name):
        raise SystemExit(f"bench-build: {url} does not name a gradle-<version>-bin.zip or -all.zip")
    home = Path(env.get("GRADLE_USER_HOME") or Path.home() / ".gradle")
    base = Path(project) if props.get("zipStoreBase") == "PROJECT" else home
    return name, base / props.get("zipStorePath", "wrapper/dists") / name[:-len(".zip")] / dist_hash(url)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def mirrors(env=os.environ, default=DEFAULT):
    first = (env.get("BENCH_GRADLE_DIST") or default).rstrip("/") + "/"
    return [first] + ([default] if first != default else [])


def fetch(mirror, name, folder, expected, run=subprocess.run):
    """Download mirror+name into folder and check it; returns the problem, or None when it is in place."""
    want = expected
    if want is None:
        done = run([*CURL, "--max-time", "60", f"{mirror}{name}.sha256"], capture_output=True, text=True)
        found = HEX.search(done.stdout or "") if done.returncode == 0 else None
        if not found:
            return f"no --sha256, no distributionSha256Sum and no {mirror}{name}.sha256"
        want = found.group(1)
    part = folder / f"{name}.part"
    part.unlink(missing_ok=True)
    done = run([*CURL, f"{mirror}{name}", "-o", str(part)])
    if done.returncode != 0 or not part.is_file():
        part.unlink(missing_ok=True)
        return f"downloading {mirror}{name} failed (curl exit {done.returncode})"
    got = sha256(part)
    if got != want.lower():
        part.unlink()
        return f"{mirror}{name} has sha256 {got}, expected {want.lower()}"
    part.replace(folder / name)
    return None


def main(argv=None, env=os.environ, default=DEFAULT, run=subprocess.run):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", nargs="?", default="/workspace/testbed")
    parser.add_argument("--sha256", help="the distribution's sha256 (gradle.org/release-checksums)")
    args = parser.parse_args(argv)
    wrapper = Path(args.project) / "gradle" / "wrapper" / "gradle-wrapper.properties"
    if not wrapper.is_file():
        raise SystemExit(f"bench-build: {wrapper} does not exist")
    props = properties(wrapper.read_text(encoding="utf-8"))
    name, folder = target(args.project, props, env)
    expected = args.sha256 or props.get("distributionSha256Sum") or None
    folder.mkdir(parents=True, exist_ok=True)
    problems = []
    for mirror in mirrors(env, default):
        problem = fetch(mirror, name, folder, expected, run)
        if problem is None:
            print(f"bench-build: {name} from {mirror} in {folder}", flush=True)
            return 0
        print(f"bench-build: {problem}", file=sys.stderr, flush=True)
        problems.append(problem)
    raise SystemExit("bench-build: no Gradle distribution: " + "; ".join(problems))


if __name__ == "__main__":
    sys.exit(main())
