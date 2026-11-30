"""Prepare a development-only source tree from the pinned build inputs."""
from pathlib import Path
import os, shutil, subprocess

root = Path('/workspace/testbed').resolve()
assert root == Path('/workspace/testbed') and not root.is_symlink()

def git(*args):
    return subprocess.run(['git', '-c', 'core.autocrlf=false', '-C', str(root), *args],
                          check=True, capture_output=True).stdout

def remove(path, parent):
    assert path.resolve().is_relative_to(parent.resolve()) and path.resolve() != parent.resolve()
    if path.is_symlink() or path.is_file(): path.unlink()
    elif path.exists(): shutil.rmtree(path)

# Keep only generic offline runtime dependencies outside the source tree.
runtime = Path('/opt/runtime')
runtime.mkdir(exist_ok=True)
for name in ('robolectric-deps', 'cacerts.jks'):
    src = Path('/opt/bench')/name
    dst = runtime/name
    assert src.exists() and not dst.exists()
    shutil.move(str(src), str(dst))
init = Path('/root/.gradle/init.d/robolectric-offline.gradle')
assert init.is_file()
init.write_text(init.read_text().replace('/opt/bench/', '/opt/runtime/'))

def is_test_source_set(name):
    # Gradle test source sets and their variants: test, testDebug, tests, testFixtures, androidTest,
    # androidTestDebug, sharedTest, ...
    return name.startswith(('test', 'androidTest', 'sharedTest'))

# Resources outside test source sets that exist only for the original tests (restored for grading).
TEST_ONLY_FILES = ['material/src/debug/res/layout/material_banner_attr_test.xml']
for rel in TEST_ONLY_FILES:
    target = root/rel
    assert target.is_file(), rel
    remove(target, root)
    parent = target.parent
    while parent != root and not any(parent.iterdir()):
        parent.rmdir()
        parent = parent.parent

for here, dirs, files in os.walk(root):
    dirs[:] = [d for d in dirs if d != '.git']
    if Path(here).name == 'src':
        for name in list(dirs):
            if is_test_source_set(name):
                remove(Path(here)/name, root); dirs.remove(name)
    for name in list(dirs):
        if name in ('build', '.gradle', '.kotlin'):
            remove(Path(here)/name, root); dirs.remove(name)

remove(root/'.git', root)
git('init', '-q', '-b', 'main')
git('add', '-A', '-f')
env = dict(os.environ, GIT_AUTHOR_DATE='1700000000 +0000', GIT_COMMITTER_DATE='1700000000 +0000')
subprocess.run(['git', '-C', str(root), '-c', 'user.name=bench', '-c', 'user.email=bench@example.com',
                'commit', '-qm', 'ODK Collect'], env=env, check=True, capture_output=True)
(root/'.git/info/exclude').write_text('build/\n.gradle/\n.kotlin/\nlocal.properties\n')
remove(Path('/opt/bench'), Path('/opt'))
for name in ('daemon', 'workers'):
    remove(Path('/root/.gradle')/name, Path('/root/.gradle'))
for p in list(Path('/tmp').iterdir()):
    if p == Path(__file__): continue
    remove(p, Path('/tmp'))
for p in root.rglob('*'):
    assert not (p.is_dir() and p.parent.name == 'src' and is_test_source_set(p.name)), p
for rel in TEST_ONLY_FILES:
    assert not (root/rel).exists(), rel
assert not git('status', '--porcelain')
assert git('rev-list', '--all', '--count').strip() == b'1'
assert not any(b'/src/test/' in x or b'/src/androidTest/' in x for x in git('ls-tree','-r','--name-only','HEAD').splitlines())
print('Development source prepared:', git('rev-parse','HEAD').decode().strip())
