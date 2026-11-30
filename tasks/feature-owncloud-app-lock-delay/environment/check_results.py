#!/usr/bin/env python3
"""Image build check: every JUnit result in the given directory passed and the warm-up test ran."""
import glob
import sys
import xml.etree.ElementTree as ET

files = glob.glob(sys.argv[1] + '/TEST-*.xml')
bad, total = [], 0
for f in files:
    for case in ET.parse(f).getroot().iter('testcase'):
        total += 1
        if case.find('failure') is not None or case.find('error') is not None:
            bad.append(f"{case.get('classname')}.{case.get('name')}")
warm = [f for f in files if 'bench.warmup' in f]
print(f'start unit tests: {total} cases, {len(bad)} failing, warm-up result files: {len(warm)}')
if bad or not warm:
    print('\n'.join(bad))
    sys.exit(1)
