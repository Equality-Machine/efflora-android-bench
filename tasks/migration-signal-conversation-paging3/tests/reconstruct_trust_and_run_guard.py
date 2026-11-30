#!/usr/bin/env python3
"""Reconstruct the committed private manifest, then run the unchanged complete guard."""
import hashlib,importlib.util,json,subprocess,tempfile,time,traceback
from pathlib import Path
EXPECTED_SHA256 = 'a3d6d39fb52f34211bb8e641e83c44f840d509711e07353814d520c3410b28ed'
EXPECTED_COUNT = 238121
logs=Path('/logs/verifier')
proof={'scope':'Exact private manifest reconstruction, not a reduced integrity check',
       'expected_manifest_sha256':EXPECTED_SHA256,'expected_entries':EXPECTED_COUNT,
       'started_unix_ns':time.time_ns()}
try:
    spec=importlib.util.spec_from_file_location('private_shared_guard','/tests/shared_environment_guard.py')
    guard=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    proof['stopped_candidate_processes_before_inventory']=guard.stop_candidate_processes()
    manifest=json.loads(Path('/tests/frozen-image-trust-header.json').read_text())
    manifest['entries']=guard.inventory(manifest)
    raw=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    proof['actual_entries']=len(manifest['entries'])
    proof['actual_manifest_sha256']=hashlib.sha256(raw).hexdigest()
    if len(manifest['entries'])!=EXPECTED_COUNT or proof['actual_manifest_sha256']!=EXPECTED_SHA256:
        # Preserve the actual fingerprints for comparison against the archived full original.
        import gzip
        with gzip.open(logs/'unmatched-trust-inventory.json.gz','wb') as output: output.write(raw)
        raise RuntimeError('Frozen image trust commitment differs; complete shared guard cannot proceed')
    proof['reconstructed_original_manifest_byte_identity']=True
    with tempfile.TemporaryDirectory(prefix='signal-trusted-manifest-') as temporary:
        destination=Path(temporary)/'original.json'
        destination.write_bytes(raw)
        proof['full_unchanged_guard_exit']=subprocess.run([
            '/usr/bin/python3','/tests/shared_environment_guard.py','--manifest',str(destination),
            '--avd-seed','/tests/frozen-avd-seed.json']).returncode
    if proof['full_unchanged_guard_exit']:
        raise RuntimeError('Complete shared guard rejected prerequisites')
    proof['status']='EXACT_MANIFEST_AND_FULL_SHARED_GUARD_PASSED'
except Exception as error:
    proof['status']='FAILED'
    proof['error']=str(error)
    traceback.print_exc()
finally:
    proof['finished_unix_ns']=time.time_ns()
    (logs/'manifest-reconstruction.json').write_text(json.dumps(proof,indent=2)+'\n')
if proof['status']!='EXACT_MANIFEST_AND_FULL_SHARED_GUARD_PASSED': raise SystemExit(1)
