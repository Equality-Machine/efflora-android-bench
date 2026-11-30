#!/usr/bin/env python3
"""Withdraw rewards for explicit infrastructure failures, never infer them from a low score."""
import json
import re
from pathlib import Path

root=Path('/logs/verifier')
problems=[]
for path in sorted(root.glob('infra-error-*.json')):
    problems.append({'file':path.name,'evidence':json.loads(path.read_text())})
# v5 visual kit (visual_judge.py, visual.sh, visual_contract.py, pixel_check.py) marks its infrastructure failures
# (judge unavailable, no key, incomplete references, every screen black) in this file.
marker=root/'INFRA_ERROR'
if marker.is_file():
    problems.append({'visual_kit':'INFRA_ERROR','lines':marker.read_text(errors='replace').splitlines()[:20]})
quality=root/'code_quality.json'
if quality.is_file():
    data=json.loads(quality.read_text());reason=str(data.get('reasoning',''))
    if reason.startswith(('Unexpected error during code quality check:', 'GEMINI_API_KEY not set.', 'google-genai/pydantic missing', 'No evaluation returned from model.', 'Could not evaluate chunks due to errors.')):
        problems.append({'official_global_check':'code_quality','error':reason})
stdout=root/'test-stdout.txt'
if stdout.is_file():
    text=stdout.read_text(errors='replace')
    for token in ('Skipping cheating check.', 'Unexpected error during check:', 'Skipping penalty.'):
        if token in text: problems.append({'official_global_check':'cheating','error_marker':token})
    for number,line in enumerate(text.splitlines(),1):
        if 'gemini' not in line.lower(): continue
        error=re.search(r'HTTP(?:/\d(?:\.\d)?)?[\s"\x27:]+([45]\d{2})\b',line)
        if error:
            model=re.search(r'/models/([^:/\s"\x27?]+)',line)
            path=re.search(r'https?://[^/\s]+([^\s"\x27?]*)',line)
            redacted=re.sub(r'([?&](?:key|api_key|token|access_token)=)[^&\s"\x27]+',r'\1<redacted>',line,flags=re.IGNORECASE)
            problems.append({'official_global_check':'gemini_request','classification':'REQUEST_ERROR_REQUIRES_COMPLETENESS_REVIEW','http_status':int(error.group(1)),
                             'source':stdout.name,'line_number':number,'raw_line':redacted,
                             'model':model.group(1) if model else None,'request_path':path.group(1) if path else None})
scores=root/'detailed_scores.json'
if scores.is_file():
    data=json.loads(scores.read_text())
    for key,value in data.items():
        if isinstance(value,dict) and str(value.get('status','')).startswith('INFRA_FAILURE'):
            problems.append({'official_instance':key,'status':value['status'],'diagnostics':value.get('diagnostics',[])})
        elif isinstance(value,str) and value.startswith('Error:'):
            problems.append({'official_instance':key,'error':value})
else:
    problems.append({'error':'INFRA_ERROR: official result file was not produced'})
if problems:
    (root/'reward.txt').unlink(missing_ok=True)
    (root/'infra-status.json').write_text(json.dumps({'status':'INFRA_ERROR','reward_withdrawn':True,'problems':problems},indent=2)+'\n')
    print('INFRA_ERROR: reward withdrawn; inspect /logs/verifier/infra-status.json')
    raise SystemExit(1)
print('Official score retained; no explicit infrastructure failure was found.')
