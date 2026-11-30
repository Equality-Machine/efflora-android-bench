#!/usr/bin/env python3
"""Trusted test-side preflight (this task's own; tests/infra_guard.py is the grading kit's guard, run last). Candidate
paths never replace verifier, Git, or caches."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


def checked_directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise RuntimeError(f'INFRA_ERROR: expected real source directory at {path}')
    return path.resolve(strict=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', default='/workspace/testbed')
    parser.add_argument('--trusted-git', default='/opt/bench/baseline.git')
    parser.add_argument('--tests', default='/tests')
    args = parser.parse_args()
    source = checked_directory(Path(args.source))
    tests = checked_directory(Path(args.tests))
    records = json.loads((tests / 'verifier-sha256.json').read_text())
    actual = {str(p.relative_to(tests / 'verifier')) for p in (tests / 'verifier').rglob('*')
              if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    if len(records) != 23 or actual != set(records):
        raise RuntimeError('INFRA_ERROR: official verifier file inventory changed')
    for relative, expected in records.items():
        target = tests / 'verifier' / relative
        if target.is_symlink() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise RuntimeError(f'INFRA_ERROR: official verifier checksum mismatch: {relative}')
    source_links = []
    for parent, names, files in os.walk(source, followlinks=False):
        names[:] = [name for name in names if name not in ('.git', 'build', '.gradle', '.kotlin')]
        for name in names + files:
            if name in ('.git', 'local.properties'):
                continue
            path = Path(parent) / name
            if path.is_symlink():
                source_links.append(str(path.relative_to(source)))
                resolved = path.resolve(strict=False)
                if not resolved.is_relative_to(source):
                    raise RuntimeError(f'INFRA_ERROR: transferred source symlink escapes workspace: {path.relative_to(source)}')
    git = source / '.git'
    git_was_present = git.exists() or git.is_symlink()
    if git.exists() or git.is_symlink():
        # Transfer implementations may retain the image's Git directory. Never trust it, or any
        # submission-supplied replacement; restore the private baseline metadata in all cases.
        if git.is_symlink() or not git.is_dir():
            git.unlink()
        else:
            shutil.rmtree(git)
    trusted = checked_directory(Path(args.trusted_git))
    shutil.copytree(trusted, git, symlinks=True)
    result = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    with (tests / 'spec.toml').open('rb') as stream:
        expected_base = tomllib.load(stream)['before_commit']['sha']
    if result != expected_base:
        raise RuntimeError('INFRA_ERROR: restored trusted Git does not match State A')
    override = Path('/tmp/open_test.patch')
    if override.exists() or override.is_symlink():
        override.unlink()
    audit = {'source': str(source), 'base_commit': result, 'verifier_files': len(records),
             'preexisting_git_replaced_from_private_baseline': git_was_present,
             'default_official_test_restore': True, 'keep_tests': False, 'submission_source_links': sorted(source_links)}
    log = Path('/logs/verifier/infra-preflight.json')
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps(audit, indent=2) + '\n')


if __name__ == '__main__':
    main()
