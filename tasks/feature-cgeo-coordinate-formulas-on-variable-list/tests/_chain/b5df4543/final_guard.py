#!/usr/bin/env python3
"""Fail-closed final postflight for the four-dimension standard (Python 3.10+, stdlib only).

Run after the original evaluator and existing infra guard. Never creates/raises a reward. Temporary
capture exports and infrastructure/incomplete measurements remove BOTH supported reward files.
Only trusted /tests/final_guard_contract.json determines mandatory output names.
"""
from pathlib import Path
import argparse,hashlib,json,math,re,sys

EARLY_FAILURES={'AGENT_NO_PATCH','AGENT_FAILED_BUILD','AGENT_FAILED_TO_APPLY_PATCH','AGENT_FAILED_AFTER_CMD'}
FULL_STATUSES={'PASSED','PASSED_FLAKY','AGENT_FAILED_TEST','AGENT_FAILED_VALIDATION','AGENT_MISSING_REQUIRED_TEST_RESULTS'}
NUMBER=re.compile(r'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$')
KEY=re.compile(r'^[A-Za-z_][A-Za-z0-9_.-]*(?:#[A-Za-z0-9_.-]+)+$')


def number(value,label,*,text=False):
    if isinstance(value,str):
        if not text:raise ValueError(label+': JSON numeric field is a string')
        if value.lower()=='pass':return 1.
        if value.lower()=='fail':return 0.
        if not NUMBER.fullmatch(value):raise ValueError(label+': unmeasured/invalid value '+repr(value))
    if type(value) not in (str,int,float):raise ValueError(label+': not numeric (booleans are invalid)')
    value=float(value)
    if not math.isfinite(value) or not 0.<=value<=1.:raise ValueError(label+': expected finite value in [0,1]')
    return value


def close(a,b):return abs(float(a)-float(b))<=0.00011


def load_json(path):
    with path.open() as f:return json.load(f)


def parse_checks(path,contract):
    checks={};occurrences={};errors=[]
    for i,line in enumerate(path.read_text().splitlines(),1):
        text=line.strip()
        if not text or text.startswith('#'):continue
        try:
            key,value=text.split(':',1);key=key.strip()
            if not KEY.fullmatch(key):raise ValueError('invalid check key')
            score=number(value.split('|',1)[0].strip(),key,text=True)
            occurrences.setdefault(key,[]).append({'line':i,'value':score})
            checks[key]=min(checks.get(key,1.),score)  # failure always dominates
        except (ValueError,TypeError) as e:errors.append('validate_results line '+str(i)+': '+str(e))
    for key,records in occurrences.items():
        if len(records)>1:
            allowed=contract.get('allow_identical_duplicates',{}).get(key,1)
            if len(records)>allowed or any(r['value']!=records[0]['value'] for r in records):
                errors.append('non-unique/conflicting check '+key+'; canonical failure-dominant value='+str(checks[key]))
    return checks,occurrences,errors


def reward_value(path):
    if path.suffix=='.txt':return number(path.read_text().strip(),'reward.txt',text=True)
    obj=load_json(path)
    if isinstance(obj,dict):
        if set(obj)=={'reward'}:obj=obj['reward']
        elif set(obj)=={'score'}:obj=obj['score']
        elif len(obj)==1:obj=next(iter(obj.values()))
        else:raise ValueError('reward.json must contain one unambiguous numeric reward')
    return number(obj,'reward.json')


def audit(tests,out,contract_path,report=None):
    if report is None:report={'schema_version':1,'valid':False,'scored':False,'reasons':[],'canonical_checks':{},'p2p_evidence':{}}
    errors=report['reasons']
    contract=load_json(contract_path)
    if contract.get('schema_version')!=1:raise ValueError('unsupported final guard contract')
    report['task_name']=contract.get('task_name');report['contract_sha256']=hashlib.sha256(contract_path.read_bytes()).hexdigest()
    for relative,want in contract['source_hashes'].items():
        path=tests/relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=want:errors.append('trusted contract input differs: '+relative)
    if (out/'INFRA_ERROR').exists():errors.append('INFRA_ERROR: '+(out/'INFRA_ERROR').read_text(errors='replace')[:1500])
    if (tests/'CAPTURE_REFERENCE').exists():errors.append('CAPTURE_REFERENCE export is intentionally unscored')
    if (out/'WALK_INCOMPLETE').exists():errors.append('WALK_INCOMPLETE: actual walkthrough did not finish')
    details=load_json(out/'detailed_scores.json')
    if not isinstance(details,dict) or len(details)!=1:raise ValueError('detailed_scores.json must contain exactly one instance result')
    result=next(iter(details.values()))
    if not isinstance(result,dict):raise ValueError('evaluator detail is not a measured result object')
    status=result.get('status');report['status']=status
    if not isinstance(status,str):raise ValueError('missing evaluator status')
    if status.startswith('INFRA_'):errors.append('official evaluator infrastructure status: '+status)
    partial=number(result.get('partial_score'),'partial_score');report['partial_score']=partial
    binary=number(result.get('score'),'binary score')
    if binary not in (0.,1.):errors.append('binary evaluator score is fractional')
    primary=out/contract.get('primary_reward_file','reward.txt')
    if not primary.is_file():errors.append('primary evaluator reward file is absent (possibly already withdrawn)')
    for name in ('reward.txt','reward.json'):
        path=out/name
        if path.exists():
            try:
                if not close(reward_value(path),partial):errors.append(name+' disagrees with detailed partial_score')
            except (ValueError,OSError,TypeError) as e:errors.append(str(e))
    validation=result.get('validation_results')
    if status in EARLY_FAILURES:
        if partial!=0. or number(result.get('score'),'binary score')!=0.:errors.append('early candidate failure has non-zero reward')
        if validation not in ({},None):errors.append('early failure unexpectedly contains completed validation results')
        report['p2p_evidence']={'classification':'candidate_prevalidation_failure','required_count':contract['p2p']['required_count'],'individual_tests_claimed_executed':False}
        report['valid']=not errors;report['scored']=not errors;return report
    if status not in FULL_STATUSES:errors.append('unknown or non-final evaluator status: '+str(status))
    if not isinstance(validation,dict):raise ValueError('missing validation_results object')
    checks,occurrences,parse_errors=parse_checks(out/'validate_results.txt',contract);errors.extend(parse_errors)
    report['canonical_checks']=checks.copy();report['duplicate_checks']={k:v for k,v in occurrences.items() if len(v)>1}
    for key,value in checks.items():
        try:
            if key not in validation or not close(number(validation[key],'detailed validation '+key),value):errors.append('detailed validation does not equal canonical check: '+key)
        except (ValueError,TypeError) as e:errors.append(str(e))
    if set(validation)!=set(checks):errors.append('detailed validation keys differ from measured text keys')
    required=contract['required'];screens=contract['visual']['screens']
    expected=set(required['rules']+required['requirements']+required['regression']+list(required['multipliers'])+required['pixels'])
    missing=sorted(expected-set(checks))
    if missing:errors.append('missing mandatory check rows: '+', '.join(missing))
    for key in required['rules']+list(required['multipliers']):
        if key in checks and checks[key] not in (0.,1.):errors.append('binary rule/penalty is fractional: '+key)
    # Read the OFFICIAL schema: a list of per-image records under details. A reported zero is valid;
    # llm_error/error metadata means unmeasured infrastructure, even when no producer made a marker.
    vision=load_json(out/'visual_score.json')
    if not isinstance(vision,dict) or not isinstance(vision.get('details'),list):raise ValueError('official visual_score.details is missing/unreadable')
    for key in ('error','errors','llm_error'):
        if vision.get(key):errors.append('official visual error: '+str(vision[key])[:300])
    if vision.get('visual_total')!=len(screens):errors.append('official visual_total differs from fixed screen count')
    image_results={};explicit_missing_details=set()
    for item in vision['details']:
        if not isinstance(item,dict):errors.append('visual detail is not an object');continue
        reason=str(item.get('reasoning',''))
        if item.get('method')=='llm_error' or reason.startswith('Error during LLM evaluation:') or any(item.get(k) for k in ('error','errors','llm_error')):errors.append('official visual judge error: '+str(item.get('image','')))
        image=item.get('image')
        if not isinstance(image,str):errors.append('visual detail has no image name');continue
        name=Path(image).stem
        if name not in screens or name in image_results:errors.append('unknown/duplicate visual detail: '+name);continue
        try:
            image_results[name]=number(item.get('score'),'visual detail '+name)
            if item.get('method') in ('missing_actual','missing_screenshot') and image_results[name]==0.:
                explicit_missing_details.add(name)
        except ValueError as e:errors.append(str(e))
    anonymous={k:v for k,v in checks.items() if re.fullmatch(r'visual#missing_screenshot_[1-9][0-9]*',k)}
    if any(v!=0. for v in anonymous.values()):errors.append('missing screenshot placeholder is not explicit zero')
    absent_rows=[];missing_actual=[]
    for name in screens:
        key='visual#'+name;actual=out/'visual/actual'/(name+'.png');ref=tests/'visual/ref'/(name+'.png')
        expected_sha=contract['visual']['reference_sha256'].get(name)
        if not expected_sha or not ref.is_file() or hashlib.sha256(ref.read_bytes()).hexdigest()!=expected_sha:errors.append('reference PNG is absent/unfrozen/different: '+name)
        if not actual.is_file():
            missing_actual.append(name)
            if key not in checks:absent_rows.append(name)
            elif checks[key]!=0.:errors.append('missing actual PNG has nonzero visual row: '+name)
            if name in image_results and name not in explicit_missing_details:errors.append('visual claims to have judged an absent actual PNG: '+name)
        else:
            if key not in checks:errors.append('missing named visual row for existing actual PNG: '+name)
            if name not in image_results:errors.append('missing official visual detail for actual PNG: '+name)
            elif key in checks and checks[key]>image_results[name]+0.00011:errors.append('final visual row exceeds measured score: '+name)
    # The old official evaluator emits anonymous missing_screenshot_N=0 rows. They may cover only
    # genuine missing actual PNGs, with an exact one-for-one count; never cover a missing judged row.
    if len(anonymous)!=len(absent_rows):errors.append('anonymous missing-screenshot zero count does not match genuinely absent per-screen rows')
    for name in absent_rows:checks['visual#'+name]=0.
    report['missing_actual_visual_zero']=missing_actual;report['canonical_checks']=checks
    categories={'functional':required['rules'],'requirements':required['requirements'],'visual':required['visual']+required['pixels'],'regression':required['regression']}
    for category,keys in categories.items():
        unknown=[k for k in checks if k.startswith(category+'#') and k not in keys and k not in anonymous]
        if unknown:errors.append('undeclared weighted '+category+' rows: '+', '.join(unknown))
    breakdown=result.get('scoring_breakdown')
    if not isinstance(breakdown,dict) or not isinstance(breakdown.get('categories'),dict):raise ValueError('weighted scoring breakdown is missing/unreadable')
    stats=breakdown['categories'];weights=contract['base_weights'];weight_sum=sum(weights.values());base=0.
    p2p=contract['p2p']['required_count']
    for category,weight in weights.items():
        stat=stats.get(category)
        if not isinstance(stat,dict):errors.append('missing category detail: '+category);continue
        expected_total=len(categories[category])+(p2p if category=='regression' else 0)
        total=stat.get('total');passed=stat.get('passed')
        if type(total) not in (int,float) or type(passed) not in (int,float) or not math.isfinite(total) or not math.isfinite(passed) or total!=expected_total or not 0<=passed<=total:
            errors.append('category denominator/results incomplete: '+category);continue
        if category!='regression':
            canonical=sum(checks.get(k,0.) for k in categories[category])
            if not close(passed,canonical):errors.append('category passed sum disagrees with canonical rows: '+category)
        else:
            p2p_passed=passed-sum(checks.get(k,0.) for k in categories[category])
            if not 0<=p2p_passed<=p2p:errors.append('P2P regression summary out of bounds')
            report['p2p_evidence']={'classification':'official_required_P2P_denominator_including_unexecuted_as_failed','required_count':p2p,'official_passed_equivalent':p2p_passed,'individual_tests_claimed_executed':False,'candidate_test_failure_status':status in {'AGENT_FAILED_TEST','AGENT_MISSING_REQUIRED_TEST_RESULTS'}}
        rate=passed/total if total else 0.
        if not close(number(stat.get('score'),'category score '+category),round(rate,4)) or not close(number(stat.get('weight'),'category weight '+category),round(weight/weight_sum,4)):errors.append('category rate/weight differs from contract: '+category)
        contribution=round(rate*weight/weight_sum,4);base+=contribution
        if not close(number(stat.get('contribution'),'category contribution '+category),contribution):errors.append('category contribution mismatch: '+category)
    base=round(base,4);expected_score=base;expected_penalties={}
    for key,factor in required['multipliers'].items():
        if key in checks and checks[key]<1.:
            expected_score*=factor;expected_penalties['validate#'+key]=factor
    applied=breakdown.get('multipliers_applied')
    if not isinstance(applied,list):errors.append('missing multiplier application details')
    else:
        actual_penalties={}
        for item in applied:
            if not isinstance(item,dict) or not isinstance(item.get('name'),str):errors.append('unreadable multiplier detail');continue
            if item['name'] in actual_penalties:errors.append('duplicate applied multiplier: '+item['name'])
            actual_penalties[item['name']]=number(item.get('value'),'applied multiplier '+item['name'])
        if actual_penalties!=expected_penalties:errors.append('applied multipliers differ from mandatory failure-dominant gates')
    if not close(partial,round(expected_score,4)) or not close(number(breakdown.get('base_score'),'base_score'),base):errors.append('published partial score disagrees with complete canonical measurements')
    log=(out/'evaluator.log').read_text(errors='replace') if (out/'evaluator.log').exists() else ''
    for marker in ('Skipping cheating check.','[cheating#patch] Unexpected error during check:','[cheating#patch] No cheating detected in chunks or chunk checks failed.','Gradle build daemon disappeared unexpectedly','java.lang.OutOfMemoryError','No space left on device'):
        if marker in log:errors.append('evaluator infrastructure evidence: '+marker)
    report['valid']=not errors;report['scored']=not errors
    return report


def run(tests,out,contract):
    report={'schema_version':1,'valid':False,'scored':False,'reasons':[],'canonical_checks':{},'p2p_evidence':{}}
    try:report=audit(tests,out,contract,report)
    except Exception as e:
        report['valid']=False;report['scored']=False
        report['reasons'].append('final postflight evidence unreadable: '+str(e))
    out.mkdir(parents=True,exist_ok=True)
    if not report['valid']:
        for name in ('reward.txt','reward.json'):(out/name).unlink(missing_ok=True)
        marker=out/'INFRA_ERROR';message='final_guard: '+' | '.join(report['reasons'])[:12000]+'\n'
        with marker.open('a') as f:f.write(message)
    (out/'final_guard_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(('final postflight accepted' if report['valid'] else 'final postflight withdrew BOTH rewards')+': '+str(report.get('status','')))
    return 0 if report['valid'] else 2


def main():
    p=argparse.ArgumentParser();p.add_argument('--tests',default='/tests');p.add_argument('--out',default='/logs/verifier');p.add_argument('--contract');a=p.parse_args();tests=Path(a.tests)
    return run(tests,Path(a.out),Path(a.contract) if a.contract else tests/'final_guard_contract.json')
if __name__=='__main__':sys.exit(main())
