"""Local research checks for qlda; review draft, no full experiment execution."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
POLICY = 'config/harness-policy.json'
PROTECTED = ('docs/experimental-protocol.md', 'config/experiment.json', 'config/pilot.json')
PROCESSED = ('data/processed/chronology.sqlite', 'data/processed/tawos-input.sqlite',
             'data/processed/weekly-throughput.csv')
RAW = 'data/raw/TAWOS.sql.zip'
PILOT = tuple('results/pilot/' + p for p in ('forecasts.csv','cohorts.csv','completion-events.csv','reconciliation.csv'))

class Blocked(RuntimeError):
    pass

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def load_policy(root):
    policy = read_json(root / POLICY)
    if policy.get('schema_version') != 1 or set(policy.get('baseline_sha256', {})) != set(PROTECTED):
        raise Blocked('Invalid harness policy or incomplete protected file list')
    return policy

def check_lock(root, policy):
    changed = [p for p in PROTECTED if not (root/p).is_file() or sha(root/p) != policy['baseline_sha256'][p]]
    if changed:
        raise Blocked('Protocol/config drift: ' + ', '.join(changed))

def require_files(root, files):
    missing = [p for p in files if not (root/p).is_file()]
    if missing:
        raise Blocked('Missing inputs: ' + ', '.join(missing))
    for p in files:
        if p.endswith('.sqlite') and any((root/(p+s)).exists() for s in ('-wal','-shm','-journal')):
            raise Blocked('SQLite sidecar present; close writers and snapshot first: ' + p)

def inputs_for(args):
    if args.command == 'verify':
        return PROCESSED + ((RAW,'docs/sources/tawos-inventory.json') if args.stage == 5 else PILOT)
    if args.command == 'reproduce-pilot':
        return PROCESSED + PILOT
    return ()

def fingerprint_tree(root):
    files = [root/p for p in (POLICY,*PROTECTED,'AGENTS.md','ARCHITECTURE.md','docs/INDEX.md','docs/harness/WORKFLOW.md','docs/sources/tawos-inventory.json')]
    for folder in ('src','scripts','tests'):
        files.extend((root/folder).rglob('*.py'))
    return {p.relative_to(root).as_posix():sha(p) for p in sorted(set(files)) if p.is_file()}

def run_command(cwd, argv, log):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
    with log.open('w',encoding='utf-8') as out:
        result = subprocess.run(argv,cwd=cwd,env=env,stdout=out,stderr=subprocess.STDOUT,check=False)
    return result.returncode

def stage8_guard(folder=None,root=ROOT):
    if folder is None:
        raise Blocked('Step 8 requires the approved GraphQL 1.1 input; TAWOS remains blocked.')
    try:
        approval=read_json(root/'config/step8-graphql-1.1.json')
        if approval['scope']!='observed-inventory-v1.1' or approval['decision']!='approved':
            raise Blocked('Missing protocol 1.1 approval')
        if folder.resolve()!=(root/approval['input']).resolve():
            raise Blocked('Input directory differs from the accepted pilot')
        required={'config/protocol-1.1.lock.json',approval['input']+'/manifest.json',
                  approval['comparison'],'scripts/run_graphql_volume.py','src/forecast.py',
                  'src/evaluation.py','src/volume_scores.py'}
        if not required.issubset(approval['sha256']):
            raise Blocked('Incomplete GraphQL approval fingerprints')
        for name,digest in approval['sha256'].items():
            if sha(root/name)!=digest:
                raise Blocked('Approval fingerprint mismatch: '+name)
        from scripts.run_graphql_volume import load_weekly
        load_weekly(folder)
    except (OSError,KeyError,ValueError) as exc:
        raise Blocked(str(exc)) from exc

def copy_workspace(root, target, inputs):
    for folder in ('src','scripts','tests','config','docs'):
        shutil.copytree(root/folder,target/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for folder in ('results/preprocessing','results/pilot'):
        (target/folder).mkdir(parents=True)
    for name in inputs:
        if name.startswith(('data/','results/')):
            dest=target/name; dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(root/name,dest)

def doctor(root):
    if sys.version_info < (3,12):
        raise Blocked('Python >=3.12 required')
    require_files(root, (*PROTECTED, POLICY, 'scripts/check_preprocessing.py','scripts/check_pilot.py','scripts/run_pilot.py',RAW,*PROCESSED))
    if Path(sys.prefix).resolve() != (root/'.venv').resolve():
        raise Blocked('Use the project .venv for local environment readiness')
    print('PASS local environment and input presence; no network or scientific validity check')

def execute(root,args,run,manifest):
    policy=load_policy(root); check_lock(root,policy)
    if args.command=='doctor':
        doctor(root); return 0
    if args.command=='test':
        argv=[sys.executable,'-m','unittest','discover','-s','tests','-v']
        manifest['executed_commands'].append(argv)
        return run_command(root,argv,run/'test.log')
    inputs=inputs_for(args); require_files(root,inputs)
    manifest['inputs_sha256']={p:sha(root/p) for p in inputs}
    if RAW in inputs:
        expected=read_json(root/'config/experiment.json')['source']['sha256']
        if manifest['inputs_sha256'][RAW] != expected:
            raise Blocked('Source archive hash mismatch')
    # Conservative copy; existing scripts write fixed outputs, never run against originals.
    need=sum((root/p).stat().st_size for p in inputs if p.startswith('data/'))
    if shutil.disk_usage(run).free < need*2 + 64*1024**2:
        raise Blocked('Insufficient disk space for isolated input copies')
    with tempfile.TemporaryDirectory(prefix='workspace-',dir=run) as tmp:
        workspace=Path(tmp)
        # A baseline used solely for comparison must not seed the generator's output.
        copied = tuple(p for p in inputs if args.command != 'reproduce-pilot' or p not in PILOT)
        copy_workspace(root,workspace,copied)
        require_files(root,inputs)
        if any(sha(workspace/p)!=manifest['inputs_sha256'][p] for p in copied):
            raise Blocked('Input changed during copy')
        modules=(['scripts.check_preprocessing'] if args.command=='verify' and args.stage==5 else
                 ['scripts.check_pilot'] if args.command=='verify' else ['scripts.run_pilot','scripts.check_pilot'])
        code=0
        for module in modules:
            argv=[sys.executable,'-m',module]; manifest['executed_commands'].append(argv)
            code=run_command(workspace,argv,run/(module.split('.')[-1]+'.log'))
            if code: break
            if module=='scripts.run_pilot':
                missing = [p for p in PILOT if not (workspace/p).is_file()]
                if missing:
                    manifest['error']='Pilot did not generate: ' + ', '.join(missing)
                    code=1
                    break
        # Archive generated results. Saved CSVs read by verify 7 are already
        # recorded as inputs and must not appear among newly generated outputs.
        for path in (workspace/'results').rglob('*'):
            if path.is_file() and path.relative_to(workspace).as_posix() not in copied:
                dest=run/'isolated-results'/path.relative_to(workspace/'results')
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(path,dest)
        if not code and args.command=='reproduce-pilot':
            comparison={p:sha(workspace/p)==manifest['inputs_sha256'][p] for p in PILOT}
            manifest['pilot_csv_match']=comparison
            if not all(comparison.values()): code=1
        return code

def main(argv=None,root=ROOT):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for cmd in ('status','doctor','test','reproduce-pilot'): sub.add_parser(cmd)
    sub.add_parser('ready-step8').add_argument('--input',type=Path)
    verify=sub.add_parser('verify'); verify.add_argument('--stage',type=int,choices=(5,7),required=True)
    args=parser.parse_args(argv)
    if args.command in ('status','ready-step8'):
        try:
            policy=load_policy(root); check_lock(root,policy)
            if args.command=='ready-step8':
                stage8_guard(args.input,root)
                print('PASS Step 8: GraphQL 1.1 observed inventory only')
                return 0
            print(json.dumps({'policy_status':policy['status'],'research_stage':policy['research_stage'],
                              'protocol_fingerprints':'MATCH (not approval)',
                              'missing_data':[p for p in (*PROCESSED,RAW) if not (root/p).is_file()]},indent=2))
            quality=root/'results/preprocessing/quality.json'
            if quality.is_file():
                q=read_json(quality); print('Stored historical coverage:',q['completion_categories']['within_complete_week'],'/',q['first_completions'])
            return 0
        except (Blocked,OSError,ValueError,KeyError) as error:
            print('BLOCKED:',error); return 2
    run=root/'results/harness-runs'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]); run.mkdir(parents=True)
    manifest={'command':vars(args),'utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,
              'interpreter':sys.executable,'executed_commands':[],'inputs_sha256':{}}
    code=1
    try:
        manifest['source_config_sha256']=fingerprint_tree(root)
        code=execute(root,args,run,manifest)
        if fingerprint_tree(root)!=manifest['source_config_sha256']:
            code=1; manifest['error']='Source/config changed during check'
    except Blocked as error:
        code=2; manifest['error']=str(error)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
        manifest['error']=str(error); code=1
    finally:
        manifest['exit_code']=0 if code==0 else 2 if code==2 and 'error' in manifest else 1
        manifest['status']={0:'PASS',1:'FAIL',2:'BLOCKED'}[manifest['exit_code']]
        manifest['output_sha256']={p.relative_to(run).as_posix():sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(manifest['status'],manifest.get('error',''), 'Evidence:',run)
    return manifest['exit_code']

if __name__=='__main__':
    sys.exit(main())
