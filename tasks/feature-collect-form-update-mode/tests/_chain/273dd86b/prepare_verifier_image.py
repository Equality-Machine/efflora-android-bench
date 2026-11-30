from pathlib import Path
import shutil, subprocess
root = Path('/workspace/testbed')
assert root.resolve() == root and not root.is_symlink()
assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).strip() == b'62395dd380091d22eb9d64b88ac4b17d695f73d9'
assert Path('/opt/bench/baseline.git').is_dir()
assert Path('/opt/bench/gradle-home').is_dir()
# An empty destination preserves production-file deletions in the transferred source snapshot.
shutil.rmtree(root)
