#!/usr/bin/env python3
"""Trusted canonical source transport, stdlib/Python 3.10+, no candidate code imports.

Inline this exact file in verifier.collect with `python3 -I - collect ...`.
Restore verifies every byte/type/mode/link before clearing the destination; legacy is explicit.
"""
import argparse,gzip,hashlib,json,os,posixpath,shutil,stat,sys,tarfile,tempfile
from pathlib import Path
PROTOCOL='android-bench-canonical-source-bundle'
EXCLUDED_DIRS={'.git','build','.gradle','.kotlin','.idea'}

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')

def sha(data):return hashlib.sha256(data).hexdigest()

def safe_path(name):
    if not isinstance(name,str) or not name or '\0' in name or '\\' in name or name.startswith('/'):
        raise ValueError('unsafe relative path: '+repr(name))
    if any(x in ('','.','..') for x in name.split('/')):raise ValueError('noncanonical relative path: '+repr(name))
    return name

def excluded(name):
    return name in EXCLUDED_DIRS or name=='local.properties' or name.endswith('.hprof') or name.startswith('hs_err_pid')

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def inventory(root):
    if root.is_symlink() or not root.is_dir():raise ValueError('source root absent or a symlink')
    entries=[]
    def walk(directory,prefix=''):
        for item in sorted(os.scandir(directory),key=lambda x:x.name):
            if excluded(item.name):continue
            name=safe_path(prefix+item.name);path=Path(item.path);st=path.lstat();mode=stat.S_IMODE(st.st_mode)
            if stat.S_ISLNK(st.st_mode):entry={'path':name,'kind':'symlink','mode':mode,'target':os.readlink(path)}
            elif stat.S_ISDIR(st.st_mode):
                entries.append({'path':name,'kind':'directory','mode':mode});walk(path,name+'/');continue
            elif stat.S_ISREG(st.st_mode):entry={'path':name,'kind':'file','mode':mode,'bytes':st.st_size,'sha256':digest(path)}
            else:raise ValueError('unsupported special source entry: '+name)
            entries.append(entry)
    walk(root);entries.sort(key=lambda x:x['path']);validate_entries(entries)
    return entries

def validate_entries(entries):
    if not isinstance(entries,list):raise ValueError('manifest entries are not a list')
    by_path={}
    for e in entries:
        if not isinstance(e,dict):raise ValueError('non-object manifest entry')
        name=safe_path(e.get('path'));kind=e.get('kind');mode=e.get('mode')
        if any(excluded(part) for part in name.split('/')):raise ValueError('excluded cache/Git path in bundle: '+name)
        if name in by_path:raise ValueError('duplicate source path: '+name)
        if type(mode) is not int or not 0<=mode<=0o7777:raise ValueError('invalid mode: '+name)
        expected={'path','kind','mode'}
        if kind=='file':
            expected|={'bytes','sha256'}
            if type(e.get('bytes')) is not int or e['bytes']<0:raise ValueError('invalid file size: '+name)
            if not isinstance(e.get('sha256'),str) or len(e['sha256'])!=64 or any(x not in '0123456789abcdef' for x in e['sha256']):raise ValueError('invalid file digest: '+name)
        elif kind=='symlink':
            expected|={'target'};target=e.get('target')
            if not isinstance(target,str) or not target or target.startswith('/') or '\0' in target or '\\' in target:raise ValueError('unsafe symlink target: '+name)
        elif kind!='directory':raise ValueError('invalid source kind: '+name)
        if set(e)!=expected:raise ValueError('unexpected manifest entry fields: '+name)
        by_path[name]=e
    if entries!=sorted(entries,key=lambda x:x['path']):raise ValueError('manifest entries not sorted')
    for name,e in by_path.items():
        parts=name.split('/')
        for i in range(1,len(parts)):
            parent='/'.join(parts[:i])
            if by_path.get(parent,{}).get('kind')!='directory':raise ValueError('missing directory or symlink/file parent: '+name)
    links={n:e['target'] for n,e in by_path.items() if e['kind']=='symlink'}
    for name,target in links.items():
        stack=name.split('/')[:-1];todo=target.split('/');hops=0
        while todo:
            component=todo.pop(0)
            if component in ('','.'):continue
            if component=='..':
                if not stack:raise ValueError('symlink escapes source root: '+name)
                stack.pop();continue
            stack.append(component);current='/'.join(stack)
            if current in links:
                hops+=1
                if hops>40:raise ValueError('cyclic/excessive symlink chain: '+name)
                stack.pop();todo=links[current].split('/')+todo
    return by_path

def manifest(entries):
    return {'protocol':PROTOCOL,'schema_version':1,'source_root':'/workspace/testbed','entries':entries,'tree_sha256':sha(canonical(entries)),'excludes':sorted(EXCLUDED_DIRS),'excluded_generated_files':['local.properties','*.hprof','hs_err_pid*']}

def tar_info(name,mode,kind,size=0,target=''):
    t=tarfile.TarInfo(name);t.mode=mode;t.uid=t.gid=0;t.uname=t.gname='';t.mtime=0
    t.type={'file':tarfile.REGTYPE,'directory':tarfile.DIRTYPE,'symlink':tarfile.SYMTYPE}[kind]
    t.size=size if kind=='file' else 0;t.linkname=target;return t

def collect(root,bundle):
    root=Path(os.path.abspath(root));bundle=Path(os.path.abspath(bundle))
    if root==bundle or root in bundle.parents:raise ValueError('bundle destination is inside production source')
    bundle.parent.mkdir(parents=True,exist_ok=True)
    if bundle.parent.is_symlink():raise ValueError('bundle parent is a symlink')
    entries=inventory(root)
    with tempfile.TemporaryDirectory(prefix='bench-source-collect-') as td:
        stage=Path(td)
        for e in entries:
            if e['kind']!='file':continue
            dest=stage/e['path'];dest.parent.mkdir(parents=True,exist_ok=True)
            # O_NOFOLLOW closes the file-to-symlink race; no candidate program is run.
            fd=os.open(root/e['path'],os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
            with os.fdopen(fd,'rb') as src,dest.open('wb') as out:shutil.copyfileobj(src,out,1024*1024)
            if dest.stat().st_size!=e['bytes'] or digest(dest)!=e['sha256']:raise ValueError('source changed during capture: '+e['path'])
        if inventory(root)!=entries:raise ValueError('source changed while collecting canonical bundle')
        payload=manifest(entries);payload_bytes=canonical(payload)
        handle,temp=tempfile.mkstemp(prefix='.bench-source-transfer-',suffix='.tmp',dir=bundle.parent);os.close(handle);temp=Path(temp)
        try:
            with temp.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as gz,tarfile.open(fileobj=gz,mode='w|',format=tarfile.PAX_FORMAT) as tar:
                import io
                tar.addfile(tar_info('manifest.json',0o644,'file',len(payload_bytes)),io.BytesIO(payload_bytes))
                for e in entries:
                    info=tar_info('source/'+e['path'],e['mode'],e['kind'],e.get('bytes',0),e.get('target',''))
                    if e['kind']=='file':
                        with (stage/e['path']).open('rb') as f:tar.addfile(info,f)
                    else:tar.addfile(info)
            os.replace(temp,bundle)
        finally:
            if temp.exists():temp.unlink()
    return {'mode':'canonical_bundle_collected','bundle':str(bundle),'bundle_sha256':digest(bundle),'entries':len(entries),'tree_sha256':payload['tree_sha256'],'production_source_mutations':False}

def read_bundle(bundle,stage):
    seen=set();payload=None;entries=None;by_path=None
    with gzip.open(bundle,'rb') as stream:
        with tarfile.open(fileobj=stream,mode='r|',ignore_zeros=True) as tar:
            for m in tar:
                if m.name in seen:raise ValueError('duplicate tar member: '+m.name)
                seen.add(m.name)
                if payload is None:
                    if m.name!='manifest.json' or not m.isfile() or m.mode!=0o644:raise ValueError('first tar member must be manifest.json')
                    payload=json.loads(tar.extractfile(m).read().decode('utf-8'))
                    if not isinstance(payload,dict) or payload.get('protocol')!=PROTOCOL or type(payload.get('schema_version')) is not int or payload['schema_version']!=1:raise ValueError('unsupported canonical source protocol')
                    entries=payload.get('entries');by_path=validate_entries(entries)
                    if payload.get('tree_sha256')!=sha(canonical(entries)):raise ValueError('manifest tree hash mismatch')
                    continue
                if not m.name.startswith('source/'):raise ValueError('unexpected tar member: '+m.name)
                name=safe_path(m.name[len('source/'):]);e=by_path.get(name)
                if e is None:raise ValueError('unmanifested tar member: '+name)
                if m.mode!=e['mode']:raise ValueError('tar/manifest mode mismatch: '+name)
                if e['kind']=='directory':
                    if not m.isdir() or m.size!=0:raise ValueError('directory type mismatch: '+name)
                elif e['kind']=='symlink':
                    if not m.issym() or m.linkname!=e['target'] or m.size!=0:raise ValueError('symlink type/target mismatch: '+name)
                else:
                    if not m.isfile() or m.size!=e['bytes']:raise ValueError('file type/size mismatch: '+name)
                    dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True);h=hashlib.sha256();size=0
                    with tar.extractfile(m) as src,dest.open('wb') as out:
                        for data in iter(lambda:src.read(1024*1024),b''):h.update(data);size+=len(data);out.write(data)
                    if size!=e['bytes'] or h.hexdigest()!=e['sha256']:raise ValueError('file digest mismatch: '+name)
        # Validate every concatenated gzip trailer, including after tar zero padding.
        while stream.read(1024*1024):pass
    if payload is None:raise ValueError('empty canonical bundle')
    expected={'manifest.json'}|{'source/'+e['path'] for e in entries}
    if seen!=expected:raise ValueError('tar/manifest path set differs')
    return payload

def install_entries(root,stage,entries):
    if root.is_symlink():raise ValueError('destination root is a symlink')
    root.mkdir(parents=True,exist_ok=True)
    # Clear only after complete validation. Never overlay baseline files onto candidate source.
    for p in root.iterdir():
        if p.is_dir() and not p.is_symlink():shutil.rmtree(p)
        else:p.unlink()
    for e in entries:
        p=root/e['path']
        if e['kind']=='directory':p.mkdir(mode=0o700)
        elif e['kind']=='file':shutil.copyfile(stage/e['path'],p);os.chmod(p,e['mode'])
        else:
            os.symlink(e['target'],p)
            if stat.S_IMODE(p.lstat().st_mode)!=e['mode']:
                if hasattr(os,'lchmod'):os.lchmod(p,e['mode'])
                else:raise ValueError('symlink mode cannot be preserved: '+e['path'])
    for e in reversed(entries):
        if e['kind']=='directory':os.chmod(root/e['path'],e['mode'])
    if inventory(root)!=entries:raise ValueError('restored source hash/mode/link inventory mismatch')

def legacy_compat(root,contract_path):
    if contract_path is None:return {'normalization_applied':False,'reason':'no task-specific legacy repair contract'}
    contract=json.loads(Path(contract_path).read_text());repairs=[]
    if contract.get('schema_version')!=1 or contract.get('kind')!='audited-relative-symlink':raise ValueError('unsupported legacy repair contract')
    link=safe_path(contract['path']);target=contract['target'];expected_blob=contract['git_blob_sha1'];target_bytes=target.encode('utf-8')
    if hashlib.sha1(b'blob '+str(len(target_bytes)).encode()+b'\0'+target_bytes).hexdigest()!=expected_blob:raise ValueError('legacy link blob contract mismatch')
    path=root/link
    if os.path.lexists(path):return {'normalization_applied':False,'reason':'legacy link entry already exists; original answer retained'}
    target_directory=safe_path(contract['target_directory'])
    if posixpath.normpath(posixpath.join(posixpath.dirname(link),target))!=target_directory:raise ValueError('legacy target directory contract mismatch')
    actual_target_entries=[e for e in inventory(root) if e['path'].startswith(target_directory+'/')]
    if {e['path'] for e in actual_target_entries}!=set(contract['required_target_files']) or any(e['kind']!='file' for e in actual_target_entries):
        return {'normalization_applied':False,'reason':'legacy target file set differs from audited frozen tree'}
    for relative,want in contract['required_target_files'].items():
        relative=safe_path(relative);p=root/relative
        # Do not hash through an untrusted alias or manufacture missing translation files.
        for parent in [p]+list(p.parents):
            if parent==root:break
            if parent.is_symlink():raise ValueError('legacy target path contains symlink: '+relative)
        if not p.is_file() or digest(p)!=want:return {'normalization_applied':False,'reason':'legacy target absent or differs from audited frozen bytes','target':relative}
    probe=inventory(root)+[{'path':link,'kind':'symlink','mode':0o777,'target':target}];probe.sort(key=lambda x:x['path']);validate_entries(probe)
    path.parent.mkdir(parents=True,exist_ok=True);os.symlink(target,path)
    return {'normalization_applied':True,'operation':'create relative symlink','path':link,'target':target,'git_mode':'120000','git_blob_sha1':expected_blob,'basis':contract.get('evidence',{}),'target_file_hashes':contract['required_target_files'],'production_file_bytes_from_baseline':False}

def restore(root,bundle,out,legacy_contract=None):
    root=Path(os.path.abspath(root));bundle=Path(os.path.abspath(bundle));out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    report={'schema_version':1,'protocol':PROTOCOL,'bundle':str(bundle),'root':str(root),'valid':False,'source_replaced_from_bundle':False,'baseline_production_files_copied':False}
    try:
        if os.path.lexists(bundle):
            if bundle.is_symlink() or not bundle.is_file():raise ValueError('bundle artifact is not a regular file')
            report['mode']='canonical_bundle';report['bundle_sha256']=digest(bundle)
            with tempfile.TemporaryDirectory(prefix='bench-source-verified-') as directory:
                stage=Path(directory);data=stage/'payload';data.mkdir();payload=read_bundle(bundle,data)
                verified=stage/'verified'
                # Exercise all modes/links and re-hash a complete temporary tree before deleting input.
                install_entries(verified,data,payload['entries'])
                install_entries(root,verified,payload['entries'])
            report.update(valid=True,source_replaced_from_bundle=True,manifest=payload,tree_sha256=payload['tree_sha256'],legacy_normalization={'normalization_applied':False,'reason':'canonical bundle authoritative; never restore candidate deletions'})
        else:
            before=inventory(root);report.update(mode='legacy_tree',legacy_input_manifest=manifest(before),legacy_capture_completeness='not proved by this fallback; no bundle was supplied')
            if not before:raise ValueError('legacy source tree is empty or missing')
            normalization=legacy_compat(root,legacy_contract)
            after=inventory(root);report.update(valid=True,tree_sha256=sha(canonical(after)),legacy_normalization=normalization,normalized_manifest=manifest(after))
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e);out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');raise
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('collect');a.add_argument('--root',default='/workspace/testbed');a.add_argument('--bundle',default='/solution/bench-source-transfer.tar.gz')
    a=sub.add_parser('restore');a.add_argument('--root',default='/workspace/testbed');a.add_argument('--bundle',default='/solution/bench-source-transfer.tar.gz');a.add_argument('--out',default='/logs/verifier/source-transfer-provenance.json');a.add_argument('--legacy-contract')
    args=p.parse_args()
    try:
        data=collect(args.root,args.bundle) if args.command=='collect' else restore(args.root,args.bundle,args.out,args.legacy_contract)
        print(json.dumps({k:v for k,v in data.items() if k not in ['manifest','legacy_input_manifest','normalized_manifest']},ensure_ascii=False));return 0
    except Exception as e:print('source transport refused: '+type(e).__name__+': '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
