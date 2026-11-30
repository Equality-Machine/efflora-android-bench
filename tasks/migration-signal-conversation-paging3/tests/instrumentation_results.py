"""Faithful report adapter for actual AndroidJUnitRunner status packets.

No expected F2P result is converted to a pass. A missing/ambiguous terminal status,
driver exception, INFRA marker or unqualified timeout becomes a JUnit error.
This module consumes recorded data only; it neither launches nor simulates Android.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

PREFIX = 'org.thoughtcrime.securesms.bench.paging.'
METHODS = [
    ('ConversationPagingNativeContractTest', 'productionPaging3LoadsDefaultAndArchivedWithBoundedNativeRanges', 'F2P'),
    ('ConversationPagingNativeContractTest', 'selectedConversationIdentitySurvivesContentRefreshAndTogglesOff', 'F2P'),
    ('ConversationPagingNativeContractTest', 'foldersUnreadEmptyStatesAndSelectAllIncludeUnloadedMatches', 'P2P'),
    ('ConversationPagingNativeContractTest', 'validDefaultEmptyAndArchiveOnlyStatesRemainDistinct', 'P2P'),
    ('ConversationPagingNativeContractTest', 'nativeInsertPinAndArchiveRefreshMembershipSectionsAndOrder', 'P2P'),
    ('ConversationPagingNativeContractTest', 'savedFolderFilterAndSourceRestoreThroughRealAndroidParcel', 'P2P'),
    ('ConversationPagingNativeContractTest', 'obsoleteNativeRangeCannotEnterReplacementFolderOrFilterGeneration', 'P2P_REVISED_RACE_UNQUALIFIED'),
    ('ConversationPagingRecyclerViewContractTest', 'actualDefaultAndArchivedRecyclerViewsTraverseNativePagesAndNavigate', 'F2P_MECHANISM_P2P_UI_UNQUALIFIED'),
    ('ConversationPagingRecyclerViewContractTest', 'actualDefaultRecyclerViewRefreshWhileScrolledKeepsEveryConversation', 'F2P_MECHANISM_P2P_UI_UNQUALIFIED'),
]


def packets(text):
    result, current, multiline = [], {}, None
    for line in text.splitlines():
        match = re.match(r'^INSTRUMENTATION_STATUS: ([^=]+)=(.*)$', line)
        if match:
            key, value = match.groups()
            current[key] = value
            multiline = key if key in ('stack', 'stream') else None
        elif line.startswith('INSTRUMENTATION_STATUS_CODE: '):
            try:
                current['status_code'] = int(line.split(': ', 1)[1])
            except ValueError:
                current['status_code'] = None
            result.append(current)
            current, multiline = {}, None
        elif line.startswith('INSTRUMENTATION_'):
            multiline = None
        elif multiline is not None:
            current[multiline] += '\n' + line
    return result


def parse_actual(suite, method, category, text, *, exit_code, driver_error=None,
                 started_unix_ns=None, ended_unix_ns=None, label=None):
    identity = PREFIX + suite
    all_packets = packets(text)
    matching = [item for item in all_packets if item.get('class') == identity and item.get('test') == method]
    starts = [item for item in matching if item.get('status_code') == 1]
    terminals = [item for item in matching if item.get('status_code') in (0, -1, -2, -3, -4)]
    record = {
        'suite': suite, 'class': identity, 'method': method, 'expected_category': category,
        'label': label or method, 'exit_code': exit_code,
        'started_unix_ns': started_unix_ns, 'ended_unix_ns': ended_unix_ns,
        'actual_start_packet_count': len(starts), 'actual_terminal_packet_count': len(terminals),
        'actual_status_packets': matching, 'executed_body': len(starts) == 1,
        'expected_baseline_assertion_recognized': False,
        'formal_f2p_or_p2p_qualified': False,
    }
    terminal = terminals[0] if len(terminals) == 1 else {}
    stack = terminal.get('stack', '')
    first_line = stack.splitlines()[0] if stack else ''
    if driver_error:
        status, kind, message = 'DRIVER_INFRA_ERROR', 'error', driver_error
    elif len(terminals) != 1 or (len(starts) != 1 and terminal.get('status_code') not in (-3, -4)):
        status, kind, message = 'PROTOCOL_INFRA_ERROR', 'error', 'Actual runner did not report exactly one matching start and terminal packet'
    elif exit_code != 0:
        status, kind, message = 'PROCESS_INFRA_ERROR', 'error', f'Actual adb/instrument process exit code: {exit_code}'
    elif terminal['status_code'] in (-3, -4):
        status, kind, message = 'ACTUAL_SKIPPED', 'skipped', first_line or terminal.get('stream', 'Actual runner skip/assumption status')
    elif terminal['status_code'] == 0:
        if re.search(r'\bOK \(1 test\)', text) and 'FAILURES!!!' not in text:
            status, kind, message = 'ACTUAL_PASS', None, None
        else:
            status, kind, message = 'PROTOCOL_INFRA_ERROR', 'error', 'Terminal success packet and actual one-test summary disagree'
    elif 'INFRA_ERROR' in stack or 'INFRA_ERROR' in text:
        status, kind, message = 'INFRA_OR_ADAPTATION', 'error', first_line or 'Actual runner reported INFRA_ERROR'
    elif re.search(r'Timed out waiting|deadline expired|TimeoutException', stack):
        status, kind, message = 'UNQUALIFIED_TIMEOUT_OR_DRIVER_FAILURE', 'error', first_line
    elif terminal['status_code'] == -1:
        status, kind, message = 'ACTUAL_RUNNER_ERROR', 'error', first_line or 'Actual runner error status'
    else:
        # Every actual native assertion failure stays a JUnit failure, including expected A2 ones.
        status, kind, message = 'ACTUAL_ASSERTION_FAILURE', 'failure', first_line or 'Actual runner failure status'
        legacy = 'Actual conversation range execution still runs through the legacy paged execution core'
        duplicate = 'Refreshed object created a duplicate selection for the same thread instead of toggling its identity off:'
        record['expected_baseline_assertion_recognized'] = (
            method in (METHODS[0][1], METHODS[7][1], METHODS[8][1]) and legacy in stack
        ) or (method == METHODS[1][1] and duplicate in stack)
    record.update(status=status, junit_kind=kind, message=message, actual_stack=stack)
    return record


def xml_safe(text):
    return ''.join(c for c in text if c in '\t\n\r' or 0x20 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF)


def write_junit(records, output, *, suite_name='signal.paging.native.compact.a2', scope='Actual native instrumentation only; expected baseline failures remain failures'):
    records = list(records)
    root = ET.Element('testsuite', name=suite_name, tests=str(len(records)),
                      failures=str(sum(item['junit_kind'] == 'failure' for item in records)),
                      errors=str(sum(item['junit_kind'] == 'error' for item in records)),
                      skipped=str(sum(item['junit_kind'] == 'skipped' for item in records)))
    start = min((item['started_unix_ns'] for item in records if item.get('started_unix_ns')), default=None)
    if start:
        root.set('timestamp', datetime.fromtimestamp(start / 1e9, timezone.utc).isoformat())
    properties = ET.SubElement(root, 'properties')
    ET.SubElement(properties, 'property', name='scope', value=scope)
    ET.SubElement(properties, 'property', name='gemini', value='DEFERRED')
    ET.SubElement(properties, 'property', name='actual_executed_body_count', value=str(sum(item['executed_body'] for item in records)))
    elapsed = 0.0
    for item in records:
        seconds = max(0.0, ((item.get('ended_unix_ns') or 0) - (item.get('started_unix_ns') or 0)) / 1e9)
        elapsed += seconds
        case = ET.SubElement(root, 'testcase', classname=item['class'], name=item['method'], time=f'{seconds:.6f}')
        if item['junit_kind']:
            detail = ET.SubElement(case, item['junit_kind'], type=item['status'], message=xml_safe(item.get('message') or item['status']))
            detail.text = xml_safe(item.get('actual_stack') or item.get('driver_error') or item.get('message') or '')
        ET.SubElement(case, 'system-out').text = xml_safe(item.get('actual_output', ''))
        ET.SubElement(case, 'system-err').text = json.dumps({
            'actual_start_packet_count': item['actual_start_packet_count'],
            'actual_terminal_packet_count': item['actual_terminal_packet_count'],
            'executed_body': item['executed_body'],
            'expected_baseline_assertion_recognized': item['expected_baseline_assertion_recognized'],
            'formal_f2p_or_p2p_qualified': False,
            'required_fact_export_valid': item.get('required_fact_export_valid'),
            'artifact_qualification': item.get('artifact_qualification', 'UNKNOWN_REQUIRES_RAW_EXPORT_REVIEW'),
        }, sort_keys=True)
    root.set('time', f'{elapsed:.6f}')
    ET.indent(root)
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(destination, encoding='utf-8', xml_declaration=True)


def unexecuted_records(reason):
    return [dict(parse_actual(suite, method, category, '', exit_code=None, driver_error=reason),
                 driver_error=reason, actual_output='') for suite, method, category in METHODS]


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--unexecuted-reason', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    records = unexecuted_records(args.unexecuted_reason)
    (out / 'results.json').write_text(json.dumps({'scope': 'No native body executed; author/build/driver prevented execution',
        'gemini': 'DEFERRED', 'results': records}, indent=2) + '\n')
    write_junit(records, out / 'TEST-paging-native.xml', scope='UNEXECUTED identities with explicit INFRA errors; zero actual native bodies')
