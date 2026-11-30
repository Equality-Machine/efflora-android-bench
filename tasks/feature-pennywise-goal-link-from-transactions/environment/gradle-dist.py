#!/usr/bin/env python3
"""Pre-places the Gradle distribution the wrapper asks for (services.gradle.org is unreachable from the build
machines) in the wrapper's cache, under the directory the wrapper derives from its distributionUrl, so ./gradlew
finds it offline. The zip comes from the Tencent mirror and is checked against the wrapper's distributionSha256Sum."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path('/workspace/testbed')
HOME = Path('/root/.gradle')
MIRROR = 'https://mirrors.cloud.tencent.com/gradle/'


def props(path):
    values = {}
    for line in path.read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().replace('\\:', ':')
    return values


def base36(number):
    digits = '0123456789abcdefghijklmnopqrstuvwxyz'
    out = ''
    while number:
        out = digits[number % 36] + out
        number //= 36
    return out or '0'


def main():
    wrapper = props(ROOT / 'gradle/wrapper/gradle-wrapper.properties')
    url, sha = wrapper['distributionUrl'], wrapper['distributionSha256Sum']
    name = url.rsplit('/', 1)[1]
    target_dir = HOME / 'wrapper/dists' / name[:-len('.zip')] / base36(int(hashlib.md5(url.encode()).hexdigest(), 16))
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / name
    part = target.with_suffix('.zip.part')
    subprocess.run(['curl', '--fail', '--location', '--show-error', '--retry', '6', '--retry-all-errors',
                    '--retry-delay', '5', '--connect-timeout', '30', '--max-time', '1800', MIRROR + name,
                    '--output', str(part)], check=True)
    digest = hashlib.sha256()
    with part.open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            digest.update(block)
    if digest.hexdigest() != sha:
        part.unlink()
        sys.exit(f'{name}: sha256 {digest.hexdigest()} != {sha}')
    part.replace(target)  # the wrapper unpacks it on its first run
    print(f'{name} cached in {target_dir}')


if __name__ == '__main__':
    main()
