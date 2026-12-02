"""Prepare GraphQL volume evidence with explicit dated attribution and weekly QA."""
import argparse
import csv
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

from scripts.collect_issue_timelines import CONTROLS, ROOT


def classify(events):
    prior_unknown = False
    by_time = defaultdict(list)
    for e in events:
        by_time[e['createdAt']].append(e)
    for t, group in sorted(by_time.items()):
        closes=[e for e in group if e['__typename']=='ClosedEvent']
        if not closes:
            continue
        if len(group)>1:
            yield t,None,'ambiguous_timestamp'
            prior_unknown=True
            continue
        e=closes[0]
        reason=e['stateReason']
        if e['duplicateOf'] and reason=='COMPLETED':
            yield t,e['id'],'duplicate_conflict'
            prior_unknown=True
            continue
        if reason in ('NOT_PLANNED','DUPLICATE') or e['duplicateOf']:
            continue
        if reason!='COMPLETED':
            yield t,e['id'],'unknown_reason'
            prior_unknown=True
            continue
        yield t,e['id'],'uncertain_first' if prior_unknown else 'candidate'
        return


FIRST=date(2023,1,2)
STOP=date(2024,12,30)


def validate_pages(db):
    """Walk from the first cursor, including inventory. Reject gaps and detached pages."""
    inventory={}
    seen_pages=0
    source_hash=hashlib.sha256()
    tasks={}
    for repo,n,expected,final,done in db.execute('select repo,n,issue_id,cursor,done from task order by repo,n'):
        if not done or repo not in CONTROLS:
            raise ValueError('Incomplete or unexpected task')
        cursor=''
        visited=set()
        while True:
            if cursor in visited:
                raise ValueError('Repeated cursor')
            visited.add(cursor)
            row=db.execute('select sha256,payload from page where repo=? and n=? and cursor=?',(repo,n,cursor)).fetchone()
            if not row or hashlib.sha256(row[1].encode()).hexdigest()!=row[0]:
                raise ValueError('Missing or corrupt page')
            source_hash.update(json.dumps([repo,n,cursor,row[0]]).encode()+b'\n')
            result=json.loads(row[1])
            if result.get('errors'):
                raise ValueError('Partial GraphQL response')
            repository=result['data']['repository']
            cutoff=False
            if n:
                issue=repository['issue']
                if issue['number']!=n or issue['id']!=expected:
                    raise ValueError('Issue identity mismatch')
                tasks[repo,n]=(expected,issue['createdAt'])
                conn=issue['timelineItems']
            else:
                conn=repository['issues']
                for issue in conn['nodes']:
                    if issue['createdAt']>='2025-01-01T00:00:00Z':
                        cutoff=True
                    else:
                        key=(repo,issue['number'])
                        identity=(issue['id'],issue['createdAt'])
                        if cutoff or inventory.setdefault(key,identity)!=identity:
                            raise ValueError('Invalid inventory order or identity')
            seen_pages+=1
            info=conn['pageInfo']
            cursor=info['endCursor'] or ''
            if cutoff or not info['hasNextPage']:
                if cursor!=final:
                    raise ValueError('Terminal cursor mismatch')
                break
    if tasks!=inventory or seen_pages!=db.execute('select count(*) from page').fetchone()[0]:
        raise ValueError('Inventory, tasks and pages disagree')
    return source_hash.hexdigest()


def prepare(db, anchors, quality, out, scopes=None):
    scopes=scopes or {}
    conservative=set()
    if db.execute('select count(*) from task where done=0').fetchone()[0]:
        raise ValueError('Unfinished collection')
    if db.execute('select count(*) from task where n=0 and done=1').fetchone()[0]!=len(CONTROLS):
        raise ValueError('A controls-only run cannot establish weekly volume')
    source_hash=validate_pages(db)
    counts=Counter()
    unknown=set()
    issues=defaultdict(dict)
    with (out/'events.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['issue_id','utc','event_id','repo','decision'])
        for repo,n,digest,body in db.execute('select repo,n,sha256,payload from page order by repo,n,cursor'):
            if hashlib.sha256(body.encode()).hexdigest()!=digest:
                raise ValueError('Page hash mismatch')
            if not n:
                continue
            issue=json.loads(body)['data']['repository']['issue']
            for e in issue['timelineItems']['nodes']:
                old=issues[issue['id']].setdefault(e['id'],e)
                if old!=e:
                    raise ValueError('Conflicting event ID')
        for i,events in sorted(issues.items()):
            for t,event_id,decision in classify(events.values()):
                if not '2023-01-01T00:00:00Z'<=t<'2025-01-01T00:00:00Z':
                    continue
                day=date.fromisoformat(t[:10])
                monday=day-timedelta(days=day.weekday())
                anchor=anchors.get(event_id)
                if anchor and anchor[1:]!=(i,t):
                    raise ValueError('Dated anchor does not match issue and event timestamp')
                repo=anchor[0] if anchor else None
                scope=scopes.get((i,t),set(CONTROLS))
                if not scope or not scope<=set(CONTROLS) or (repo and repo not in scope):
                    raise ValueError('Invalid or contradictory repository evidence')
                if not repo and decision=='candidate':
                    decision='unknown_repo'
                writer.writerow([i,t,event_id,repo,decision])
                if decision=='candidate':
                    counts[repo,monday]+=1
                else:
                    # Without event-time attribution any of the study repos could be affected.
                    conservative.update((r,monday) for r in ((repo,) if repo else CONTROLS))
                    for affected in (repo,) if repo else scope:
                        unknown.add((affected,monday))
    with (out/'weekly.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['repo','monday','observed_candidates','throughput','coverage'])
        for key,state in sorted(quality.items()):
            usable=state=='verified' and key not in unknown
            w.writerow([*key,counts[key],counts[key] if usable else '',state if key not in unknown else 'uncertain_event'])

    impact={}
    for repo in sorted(CONTROLS):
        certified={key for key,state in quality.items() if key[0]==repo and state=='verified'}
        impact[repo]=dict(qa_verified=len(certified),usable_blanket=len(certified-conservative),
                          usable_scoped=len(certified-unknown),recovered=len(certified & (conservative-unknown)))
    (out/'coverage-impact.json').write_text(json.dumps(impact,indent=2))
    return source_hash


LOCK = ROOT/'config/protocol-1.1.lock.json'


def file_hash(path):
    with path.open('rb') as stream:
        digest=hashlib.sha256()
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
        return digest.hexdigest()


def locked_inputs():
    lock=json.loads(LOCK.read_text())
    for name,digest in lock['files'].items():
        if file_hash(ROOT/name)!=digest:
            raise ValueError(f'Protocol 1.1 fingerprint mismatch: {name}')
    return lock


def prepare_observed(database):
    from scripts.diagnose_graphql_coverage import diagnose
    lock=locked_inputs()
    if file_hash(database)!=lock['backup_sha256']:
        raise ValueError('Expected sealed Data QA backup')
    out=ROOT/'results/graphql-weekly'/uuid4().hex
    out.mkdir(parents=True)
    with (out/'events.csv').open('x',newline='',encoding='utf-8') as events, (out/'weekly.csv').open('x',newline='',encoding='utf-8') as weeks:
        ew,ww=csv.writer(events),csv.writer(weeks)
        ew.writerow(['issue_id','utc','event_id','repo','decision','assignment_basis','next_transfer_utc','possible_repos'])
        ww.writerow(['repo','monday','observed_candidates','throughput','coverage'])
        result=diagnose(database,ew,ww)
    prior=json.loads((ROOT/lock['conditional_replay']).read_text())
    if result!=prior:
        raise ValueError('Replay differs from accepted Data QA evidence')
    (out/'coverage-impact.json').write_text(json.dumps(result['repo'],indent=2))
    files={name:file_hash(out/name) for name in ('events.csv','weekly.csv','coverage-impact.json')}
    (out/'manifest.json').write_text(json.dumps(dict(population='observed-inventory-v1.1',
        lock_sha256=file_hash(LOCK),source=str(database.resolve()),source_sha256=lock['backup_sha256'],files=files),indent=2))
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('database',type=Path)
    p.add_argument('--anchors',type=Path,help='CSV: event_id,repo,issue_id,utc,evidence')
    p.add_argument('--quality',type=Path,help='CSV: repo,monday,status,evidence')
    p.add_argument('--scopes',type=Path,help='Optional audited bounds: issue_id,utc,repos,evidence (pipe-separated repo names)')
    p.add_argument('--observed-inventory',action='store_true',help='Locked retrospective protocol 1.1')
    a=p.parse_args()
    if a.observed_inventory:
        if a.anchors or a.quality or a.scopes:
            p.error('Observed inventory uses the sealed replay rules')
        print(prepare_observed(a.database))
        raise SystemExit(0)
    if not a.anchors or not a.quality:
        p.error('Strict attribution requires --anchors and --quality')
    scopes={}
    if a.scopes:
        with a.scopes.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                key=(row['issue_id'],row['utc'])
                repos=set(row['repos'].split('|'))
                if key in scopes or not repos<=set(CONTROLS) or not all(key) or not row['evidence'].strip():
                    raise ValueError('Invalid repository scope')
                scopes[key]=repos
    if a.database.resolve()==(ROOT/'results/graphql-batch-data/pages.sqlite').resolve():
        p.error('Use a completed offline SQLite backup, separate from the collection directory')
    anchors={}
    quality={}
    for path,store in [(a.anchors,anchors),(a.quality,quality)]:
        with path.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                if row['repo'] not in CONTROLS or not row['evidence'].strip():
                    raise ValueError('Invalid repo or missing evidence')
                if store is anchors:
                    key,value=row['event_id'],(row['repo'],row['issue_id'],row['utc'])
                    if not key: raise ValueError('Missing event ID')
                else:
                    key=(row['repo'],date.fromisoformat(row['monday']))
                    value=row['status']
                    if key[1].weekday() or value not in ('verified','missing','uncertain'):
                        raise ValueError('Invalid coverage')
                if key in store: raise ValueError('Duplicate input key')
                store[key]=value
    out=ROOT/'results/graphql-weekly'/uuid4().hex
    out.mkdir(parents=True)
    db=sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True)
    for repo in CONTROLS:
        day=FIRST
        while day<STOP:
            quality.setdefault((repo,day),'missing')
            day+=timedelta(weeks=1)
    if any(not FIRST<=day<STOP for repo,day in quality):
        raise ValueError('Coverage outside full study weeks')
    db.execute('begin')
    source_hash=prepare(db,anchors,quality,out,scopes)
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'weekly.csv',out/'events.csv',out/'coverage-impact.json')}
    (out/'manifest.json').write_text(json.dumps(dict(population='completion-time-v1',files=files,source=str(a.database.resolve()),page_chain_sha256=source_hash,
        input_sha256={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in [('anchors',a.anchors),('quality',a.quality),('scopes',a.scopes)] if p},
        tasks=db.execute('select count(*) from task').fetchone()[0]),indent=2))
    db.close()
    print(out)
