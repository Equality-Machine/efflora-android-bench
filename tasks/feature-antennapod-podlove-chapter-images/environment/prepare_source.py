"""Image build, after the warm-up: the development source tree without the project's original tests.

The start commit 7b0096f8 (upstream + start preparation) is replaced by a single commit of the same tree without its
test source sets; the trusted start metadata (/opt/bench/baseline.git) and the start archive used by the
infrastructure check become that sanitized commit. Grading restores the original tests and the start commit from
the verifier's own archive (tests/restore_public_tests.py).
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path('/workspace/testbed')
BENCH = Path('/opt/bench')
START_SHA = '7b0096f8ebead834ab053937cf1c7eaa057142d3'
SANITIZED_SHA = 'be6db02a85b90936730c979324f4b9482fbe7236'
REMOVED_FILES = 66
IDENTITY = {
    'GIT_AUTHOR_NAME': 'Android Bench', 'GIT_AUTHOR_EMAIL': 'android-bench@efflora.invalid',
    'GIT_COMMITTER_NAME': 'Android Bench', 'GIT_COMMITTER_EMAIL': 'android-bench@efflora.invalid',
    'GIT_AUTHOR_DATE': '2000-01-01T00:00:00+0000', 'GIT_COMMITTER_DATE': '2000-01-01T00:00:00+0000',
}


def git(*args, env=None):
    return subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'commit.gpgsign=false', '-C', str(ROOT), *args],
                          check=True, capture_output=True, env=env).stdout


def remove(path, parent):
    resolved = path.resolve() if not path.is_symlink() else path.parent.resolve() / path.name
    assert parent.resolve() in resolved.parents, f'unsafe cleanup path: {path}'
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def is_test_source_set(name):
    return (name in ('test', 'tests', 'testFixtures') or name.startswith('androidTest')
            or name.startswith('sharedTest') or (name.startswith('test') and name[4:5].isupper()))


assert git('rev-parse', 'HEAD').decode().strip() == START_SHA
assert not git('status', '--porcelain'), 'the warmed start tree is not clean'
tracked_tests = [p for p in git('ls-files', '-z').decode().split('\0')
                 if p and any(part == 'src' and is_test_source_set(nxt)
                              for part, nxt in zip(p.split('/'), p.split('/')[1:]))]
assert len(tracked_tests) == REMOVED_FILES, len(tracked_tests)

removed_dirs = []
for here, dirs, _ in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d != '.git']
    if Path(here).name == 'src':
        for name in list(dirs):
            if is_test_source_set(name):
                remove(Path(here) / name, ROOT)
                removed_dirs.append(str((Path(here) / name).relative_to(ROOT)))
                dirs.remove(name)
    for name in list(dirs):
        if name in ('build', '.gradle'):
            remove(Path(here) / name, ROOT)
            dirs.remove(name)
print('removed test source sets:', sorted(removed_dirs))

remove(ROOT / '.git', ROOT)
git('init', '-q', '-b', 'main')
git('add', '-A', '-f')
git('commit', '-q', '-m', 'start', env=dict(os.environ, **IDENTITY))
head = git('rev-parse', 'HEAD').decode().strip()
assert head == SANITIZED_SHA, head
assert git('rev-list', '--all', '--count').strip() == b'1'
names = git('ls-tree', '-r', '--name-only', 'HEAD').decode().split('\n')
assert not any('/src/test' in n or '/src/androidTest' in n for n in names)

# Trusted start metadata and start archive: the sanitized commit.
remove(BENCH / 'baseline.git', BENCH)
shutil.copytree(ROOT / '.git', BENCH / 'baseline.git', symlinks=True)
archive = BENCH / 'state-a.tar.gz'
with open(archive, 'wb') as out:
    tar = subprocess.Popen(['git', '-C', str(ROOT), 'archive', 'HEAD'], stdout=subprocess.PIPE)
    subprocess.run(['gzip', '-n'], stdin=tar.stdout, stdout=out, check=True)
    assert tar.wait() == 0
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
(BENCH / 'state-a.sha256').write_text(f'{digest}  {archive}\n')
(ROOT / '.git/info/exclude').write_text('build/\n.gradle/\nlocal.properties\n')

# Warm-up leftovers that name or contain the original tests.
for leftover in ('start-test-results', 'start-androidtest-compile.txt', 'warmup-tests'):
    if (BENCH / leftover).exists():
        remove(BENCH / leftover, BENCH)

for p in ROOT.rglob('*'):
    if p.is_dir() and p.parent.name == 'src':
        assert not is_test_source_set(p.name), p
assert not git('status', '--porcelain')
print('development source prepared:', head)
