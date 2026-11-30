"""Restore only canonical test paths from verifier-owned Git objects."""
from pathlib import Path, PurePosixPath
import subprocess
root = Path('/workspace/testbed').resolve()
assert root == Path('/workspace/testbed') and not root.is_symlink()
def git(*args):
    return subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True).stdout
assert git('rev-parse','HEAD').strip() == b'62395dd380091d22eb9d64b88ac4b17d695f73d9'
# Resources outside test source sets that exist only for the original tests (removed from the development tree).
TEST_ONLY_FILES = {'material/src/debug/res/layout/material_banner_attr_test.xml'}
restored = 0
for raw in git('ls-tree','-rz','HEAD').split(b'\0'):
    if not raw: continue
    meta, name = raw.split(b'\t',1)
    path = PurePosixPath(name.decode())
    test_set = any(path.parts[i]=='src' and path.parts[i+1] in ('test','tests','androidTest','androidTests','testFixtures') for i in range(len(path.parts)-1))
    if not test_set and str(path) not in TEST_ONLY_FILES:
        continue
    mode, kind, oid = meta.split()
    assert kind == b'blob' and mode in (b'100644',b'100755')
    target = root / str(path)
    assert target.resolve().is_relative_to(root) and target.resolve() != root
    if target.is_symlink(): target.unlink()
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(git('cat-file','blob',oid.decode()))
    target.chmod(int(mode[-3:],8))
    restored += 1
assert restored == 474, restored
print('Canonical public test files restored:', restored)
