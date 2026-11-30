#!/usr/bin/env python3
"""Put the wrapper's Gradle distribution into the wrapper cache, fetched from a mirror the build machines reach.
The start's gradle-wrapper.properties stays as it is: the wrapper finds the unpacked distribution under the
directory named after its distributionUrl and never goes to services.gradle.org."""
import hashlib
import os
import subprocess
import sys
import zipfile
from pathlib import Path

NAME = 'gradle-9.1.0-all'
WRAPPER_URL = f'https://services.gradle.org/distributions/{NAME}.zip'
MIRRORS = [f'https://mirrors.cloud.tencent.com/gradle/{NAME}.zip',
           f'https://mirrors.aliyun.com/macports/distfiles/gradle/{NAME}.zip']
SHA256 = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('GRADLE_SHA256', '')


def wrapper_key(url):
    n = int(hashlib.md5(url.encode()).hexdigest(), 16)
    alphabet = '0123456789abcdefghijklmnopqrstuvwxyz'
    key = ''
    while n:
        key = alphabet[n % 36] + key
        n //= 36
    return key


home = Path(os.environ.get('GRADLE_USER_HOME', str(Path.home() / '.gradle')))
dist = home / 'wrapper/dists' / NAME / wrapper_key(WRAPPER_URL)
dist.mkdir(parents=True, exist_ok=True)
target = dist / f'{NAME}.zip'
for url in MIRRORS:
    tmp = target.with_suffix('.zip.part')
    if subprocess.run(['curl', '--fail', '--location', '--silent', '--show-error', '--retry', '5', '--retry-all-errors',
                       '--retry-delay', '5', '--connect-timeout', '30', '--max-time', '1800', url,
                       '--output', str(tmp)]).returncode:
        continue
    digest = hashlib.sha256()
    with tmp.open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            digest.update(block)
    print(url, digest.hexdigest())
    if SHA256 and digest.hexdigest() != SHA256:
        print('checksum mismatch', file=sys.stderr)
        tmp.unlink()
        continue
    tmp.rename(target)
    break
else:
    sys.exit('could not fetch ' + NAME)
with zipfile.ZipFile(target) as archive:
    archive.extractall(dist)
for path in (dist / 'gradle-9.1.0' / 'bin').iterdir():
    path.chmod(0o755)
(dist / f'{NAME}.zip.ok').touch()
print('cached', dist)
