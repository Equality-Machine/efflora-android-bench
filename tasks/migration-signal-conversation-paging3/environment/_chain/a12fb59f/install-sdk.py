#!/usr/bin/env python3
"""Install current SDK tools and the exact major.minor platform package."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import zipfile

url = 'https://dl.google.com/android/repository/commandlinetools-linux-15859902_latest.zip'
digest = '4e4c464f145a7512b57d088ac6c278c03c9eea610886b35a5e0804e74eedf583'
archive = Path('/tmp/signal-sdk-tools.zip')
subprocess.run(['curl', '-fL', '--retry', '4', '--connect-timeout', '30', '--max-time', '900', url, '-o', str(archive)], check=True)
with archive.open('rb') as stream:
    actual = hashlib.sha256(stream.read()).hexdigest()
if actual != digest:
    raise RuntimeError('SDK command line tools archive checksum mismatch')
temporary = Path('/tmp/signal-sdk-tools')
temporary.mkdir(exist_ok=True)
subprocess.run(['unzip', '-q', str(archive), '-d', str(temporary)], check=True)
dest = Path('/opt/android-sdk/cmdline-tools/latest')
shutil.rmtree(dest)
shutil.move(str(temporary / 'cmdline-tools'), dest)
archive.unlink()
temporary.rmdir()
sdkmanager = str(dest / 'bin/sdkmanager')
subprocess.run([sdkmanager, '--licenses'], input='y\n'*100, text=True, check=True)
subprocess.run([sdkmanager, 'platforms;android-37.0', 'build-tools;36.0.0'], check=True)
target = Path('/usr/lib/jvm/java-21-openjdk-amd64')
if not target.exists():
    target.symlink_to('/opt/signal-jdk21')
