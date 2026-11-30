"""Build-time checks for the dedicated grading image."""
from pathlib import Path
import shutil
import subprocess

root = Path("/workspace/testbed")
assert root.resolve() == Path("/workspace/testbed")
assert not root.is_symlink()
before = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                        capture_output=True, text=True, check=True).stdout.strip()
assert before == "86d890896e98ff55f3ec6a041bf68a7f28e7a76d"
assert Path("/opt/bench/baseline.git").is_dir()
assert Path("/opt/bench/gradle-home").is_dir()
assert any(Path("/opt/bench/robolectric-deps").glob("android-all*.jar"))
assert Path("/tests/test.patch").is_file()
# Start with no source files: an overlay must not resurrect agent deletions.
shutil.rmtree(root)
root.parent.mkdir(parents=True, exist_ok=True)
