"""Create the development source tree and validate its build inputs."""
import os
from pathlib import Path
import shutil
import subprocess
import sys


def git(root, *args, data=None):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(root), *args],
                          input=data, capture_output=True, check=True).stdout


def remove(path, root):
    resolved = path.resolve()
    if resolved == root or root not in resolved.parents:
        raise ValueError(f"Unsafe cleanup path: {path}")
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def prepare(root):
    root = Path(root).resolve()
    for current, dirs, _ in os.walk(root):
        if Path(current).name == "src":
            for name in ("test", "androidTest"):
                if name in dirs:
                    remove(Path(current) / name, root)
                    dirs.remove(name)
    modes = []
    for entry in git(root, "ls-tree", "-rz", "HEAD").split(b"\0"):
        if entry:
            metadata, name = entry.split(b"\t", 1)
            if metadata.startswith(b"100755 ") and (root / name.decode()).exists():
                modes.append(name.decode())
    remove(root / ".git", root)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A", "-f")
    if modes:
        git(root, "update-index", "--chmod=+x", "--", *modes)
    tree = git(root, "write-tree").decode().strip()
    raw = (f"tree {tree}\nauthor Developer <dev@localhost> 1700000000 +0000\n"
           "committer Developer <dev@localhost> 1700000000 +0000\n\nownCloud Android\n").encode()
    commit = git(root, "hash-object", "-t", "commit", "-w", "--stdin", data=raw).decode().strip()
    git(root, "update-ref", "refs/heads/main", commit)
    (root / ".git/info/exclude").write_text("build/\n.gradle/\n.kotlin/\nlocal.properties\n")
    assert b"robolectric" not in (root / "owncloudApp/build.gradle").read_bytes().lower()
    assert git(root, "rev-list", "--all", "--count").strip() == b"1"


def clean(root, gradle_home=None):
    root = Path(root).resolve()
    for current, dirs, _ in os.walk(root):
        for name in list(dirs):
            if name in ("build", ".gradle", ".kotlin"):
                remove(Path(current) / name, root)
                dirs.remove(name)
    if gradle_home:
        home = Path(gradle_home).resolve()
        for name in ("daemon", "workers"):
            remove(home / name, home)
        for path in home.rglob("*"):
            if "robolectric" in path.name.lower() or "android-all" in path.name.lower():
                raise AssertionError(f"Unexpected development dependency: {path}")
    assert not git(root, "status", "--porcelain")


if __name__ == "__main__":
    if sys.argv[1:] == ["--clean"]:
        clean("/workspace/testbed", "/root/.gradle")
        assert not Path("/root/.m2/repository/org/robolectric").exists()
        assert not Path("/opt/bench").exists()
    else:
        prepare("/workspace/testbed")
