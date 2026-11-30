#!/usr/bin/env python3
"""重算 migration-signal-conversation-paging3 评分时核对的镜像指纹，写进 tests/reconstruct_trust_and_run_guard.py。

这道题的判分先清点镜像里 /opt/bench、/opt/android-sdk、JDK 等目录下每个文件的内容哈希，与
EXPECTED_SHA256 / EXPECTED_COUNT 比对，对不上就判 0 分。Gradle 缓存、日志等是构建时生成的，每次构建都不一样，
所以仓库里的值只对应 Efflora 平台构建的那份镜像。自己构建后先跑一次本脚本（见 docs/images.md）。

用法（<镜像> 是评分实际用的那份，Harbor 构建的是 hb__<environment/ 的内容哈希>）：
    python3 scripts/signal_fingerprint.py <镜像>           # 算指纹并写入常量
    python3 scripts/signal_fingerprint.py --check <镜像>   # 只打印，不改文件
"""
import json
import re
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent.parent / "tasks/migration-signal-conversation-paging3/tests"
GUARD = TESTS / "reconstruct_trust_and_run_guard.py"
# 与 reconstruct_trust_and_run_guard.py 的清点方式逐行相同。
INNER = r"""
import hashlib, importlib.util, json
from pathlib import Path
spec = importlib.util.spec_from_file_location('g', '/tests/shared_environment_guard.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
g.stop_candidate_processes()
m = json.loads(Path('/tests/frozen-image-trust-header.json').read_text())
m['entries'] = g.inventory(m)
raw = (json.dumps(m, indent=2, sort_keys=True) + '\n').encode()
print(json.dumps({'entries': len(m['entries']), 'sha256': hashlib.sha256(raw).hexdigest()}))
"""
SHA_RE = re.compile(r"^EXPECTED_SHA256 = '[0-9a-f]{64}'$", re.M)
COUNT_RE = re.compile(r"^EXPECTED_COUNT = \d+$", re.M)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    images = [a for a in argv if a != "--check"]
    if len(images) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    out = subprocess.run(
        ["docker", "run", "--rm", "--platform", "linux/amd64", "-v", f"{TESTS}:/tests:ro",
         "--entrypoint", "/usr/bin/python3", images[0], "-c", INNER],
        check=True, capture_output=True, text=True).stdout
    fp = json.loads(out.strip().splitlines()[-1])
    print(f"entries={fp['entries']} sha256={fp['sha256']}")
    if check:
        return 0
    text = GUARD.read_text()
    if len(SHA_RE.findall(text)) != 1 or len(COUNT_RE.findall(text)) != 1:
        raise SystemExit(f"{GUARD}: 找不到唯一的 EXPECTED_SHA256 / EXPECTED_COUNT")
    text = SHA_RE.sub(f"EXPECTED_SHA256 = '{fp['sha256']}'", text)
    text = COUNT_RE.sub(f"EXPECTED_COUNT = {fp['entries']}", text)
    GUARD.write_text(text)
    print(f"已写入 {GUARD.relative_to(TESTS.parent.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
