#!/usr/bin/env python3
"""Check the produced APK's application identity ("Do not change ... application identity"): the application id the
native run installed and the namespace Gradle resolved. The toolchain, SDK levels and resolved library versions are
the shared kit's deps_check.py (validate.sh), compared with tests/start-deps.json."""
import json
from pathlib import Path


def main():
    base = Path('/logs/verifier/task-environment')
    facts = json.loads((base/'toolchain.json').read_text())
    manifest = json.loads(Path('/logs/verifier/latest-native-run.json').read_text())
    checks = {'requirements#application_identity': manifest.get('application_id')=='org.thoughtcrime.securesms' and facts['namespace']=='org.thoughtcrime.securesms'}
    details = {'checks':checks,'actual_toolchain':facts,'application_id':manifest.get('application_id')}
    (base/'inspection.json').write_text(json.dumps(details,indent=2)+'\n')
    for key,value in checks.items():print(key,value)


if __name__=='__main__':main()
