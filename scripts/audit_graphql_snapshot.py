"""Data QA of a sealed GraphQL backup. Never queries the acquisition database."""
import argparse,csv,hashlib,json,sqlite3
from collections import Counter,defaultdict
from datetime import datetime,timedelta
from pathlib import Path
from scripts.prepare_graphql_volume import validate_pages,classify,FIRST,STOP
from scripts.collect_issue_timelines import ROOT,CONTROLS


def read(p): return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def write_csv(path,fields,rows):
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def audit(folder,out):
    p=folder/'backup.sqlite'
    assert sha(p)==read(folder/'backup-manifest.json')['backup_sha256']
    db=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
    chain=validate_pages(db)
    unique=db.execute('select count(*),count(distinct issue_id) from task where n>0').fetchone()
    assert unique[0]==unique[1]
    pages=db.execute('select count(*) from page').fetchone()[0]
    links=db.execute('select count(*) from batch_link').fetchone()[0]
    repo_ids={}
    checked=batches=0
    replayed=[]
    for bid,repo,req,h,raw in db.execute('select id,repo,request,sha256,payload from batch_response'):
        batches+=1
        assert hashlib.sha256(raw.encode()).hexdigest()==h
        result=json.loads(raw)
        assert not result.get('errors')
        r=result['data']['repository']
        assert repo_ids.setdefault(repo,r['id'])==r['id']
        v=json.loads(req)['variables']
        assert v['owner']+'/'+v['repo']==repo
        aliases=set()
        for n,c,a,b in db.execute('select l.n,l.cursor,l.alias,p.payload from batch_link l join page p using(repo,n,cursor) where batch_id=? and l.repo=?',(bid,repo)):
            page=json.loads(b)
            assert page['batch_provenance']==dict(batch_id=bid,alias=a)
            assert a not in aliases
            aliases.add(a)
            assert (v['after'] if n==0 else v['a'+a[1:]])==(c or None)
            if n: assert n==v['n'+a[1:]]
            assert page['data']==dict(rateLimit=result['data']['rateLimit'],repository={'id':r['id'],('issue' if n else 'issues'):r[a]})
            checked+=1
        for alias in set(r)-{'id'}-aliases:
            idx=alias[1:]
            n=v['n'+idx]
            c=v['a'+idx] or ''
            saved=db.execute('select payload from page where repo=? and n=? and cursor=?',(repo,n,c)).fetchone()
            assert saved
            recovered=json.loads(saved[0])['data']['repository']['issue']
            assert r[alias]==recovered
            replayed.append([bid,alias,repo,n])
    assert checked==pages==links

    prior=ROOT/'results/gharchive-plan/9923078c6e554700bdf4e14eade28954'
    lookup=defaultdict(list)
    for idx,row in enumerate(read(prior/'mirror.json')['data']):
        if row['action']=='closed':
            lookup[row['repo_name'],row['number']].append((row['utc'].replace(' ','T')+'Z',f'{prior.relative_to(ROOT).as_posix()}/mirror.json#data[{idx}]',None))
    for path in sorted((ROOT/'results/alternative-data').glob('*/archive-issues.json')):
        for idx,row in enumerate(read(path)):
            if row['action']=='closed':
                lookup[row['repo']['name'],row['number']].append((row['utc'],f'{path.relative_to(ROOT).as_posix()}#[{idx}]',row['issue_created']))
    for path in (prior/'raw11').glob('*.jsonl'):
        for idx,line in enumerate(path.read_text().splitlines()):
            r=json.loads(line)
            if r['action']=='closed': lookup[r['repo'],r['number']].append((r['utc'],f'{path.relative_to(ROOT).as_posix()}#line{idx+1}',r['issue_created']))

    stats=defaultdict(Counter); evidence=[]; sensitivity=Counter(); anchor_checks=Counter()
    controls=[]; all_ids={}; reasons=Counter()
    ref=ROOT/'results/graphql-probes/3ab8ea1052a24688bc96841c0ff39988'
    from itertools import groupby
    for (repo,n),group in groupby(db.execute('select repo,n,payload from page where n>0 order by repo,n,cursor'),lambda x:x[:2]):
        s=stats[repo];s['issues']+=1;events={}
        for _,_,body in group:
            i=json.loads(body)['data']['repository']['issue']
            for e in i['timelineItems']['nodes']:
                assert e['id'] and e['createdAt']>=i['createdAt']
                assert all_ids.setdefault(e['id'],i['id'])==i['id']
                if e['id'] in events:
                    assert events[e['id']]==e
                    s['repeated_rows']+=1
                events[e['id']]=e
        rows=list(events.values()); s['events']+=len(rows)
        transfers=sorted((e for e in rows if e['__typename']=='TransferredEvent'),key=lambda e:e['createdAt'])
        s['with_transfer' if transfers else 'without_transfer']+=1
        for e in rows:
            s[e['__typename']]+=1
            if e['__typename']=='ClosedEvent':
                reasons[str(e['stateReason'])]+=1
                s['null_reason']+=e['stateReason'] is None
                s['duplicate']+=bool(e['duplicateOf'] or e['stateReason']=='DUPLICATE')
        if n in CONTROLS[repo]:
            prior_events={e['id']:e for file in ref.glob(f"{repo.split('/')[0]}-{n}-*.json") for e in read(file)['data']['repository']['issue']['timelineItems']['nodes']}
            assert prior_events==events
            controls.append([repo,n,len(rows),len(transfers)])
        for t,eid,decision in classify(rows):
            if not '2023'<=t<'2025': continue
            s[decision]+=1
            if decision!='candidate':continue
            s['old_candidates']+=i['createdAt']<'2023'
            day=datetime.fromisoformat(t).date()
            s['outside_full_weeks']+=not FIRST<=day<STOP
            # Current owner for no later move, otherwise source of first subsequent transfer.
            later=[e for e in transfers if e['createdAt']>t]
            inferred=repo
            if later:
                owners={((e['fromRepository'] or {}).get('nameWithOwner')) for e in later if e['createdAt']==later[0]['createdAt']}
                inferred=next(iter(owners)) if len(owners)==1 else None
            sensitivity['unknown' if not inferred else 'study' if inferred in CONTROLS else 'outside']+=1
            if inferred!=repo: sensitivity['different_from_query_repo']+=1
            # A unique public close on historical repo+number within two seconds;
            # reject ambiguous temporal matches or discordant issue creation date.
            matches=[]
            for utc,path,created in lookup.get((repo,n),[]):
                offset=abs((datetime.fromisoformat(t)-datetime.fromisoformat(utc)).total_seconds())
                if offset>2 or (created and created!=i['createdAt']):continue
                nearby=[e for e in rows if e['__typename']=='ClosedEvent' and abs((datetime.fromisoformat(e['createdAt'])-datetime.fromisoformat(utc)).total_seconds())<=2]
                if len(nearby)==1:matches.append((path,offset))
            if matches:
                s['anchored']+=1
                anchor_checks['inferred_agrees' if inferred==repo else 'inferred_disagrees']+=1
                anchor_checks['exact' if min(delta for _,delta in matches)==0 else 'near']+=1
                evidence.append(dict(event_id=eid,repo=repo,issue_id=i['id'],utc=t,evidence='; '.join(f'{path} (delta={delta:g}s)' for path,delta in matches)))
        # Absence of events does not certify repo visibility.
    cols='issues events ClosedEvent ReopenedEvent TransferredEvent duplicate null_reason with_transfer without_transfer candidate old_candidates outside_full_weeks anchored unknown_repo uncertain_first unknown_reason duplicate_conflict ambiguous_timestamp verified_weeks'.split()
    for s in stats.values():s['unknown_repo']=s['candidate']-s['anchored']
    write_csv(out/'repository-qa.csv',['repo']+cols,[dict(repo=r,**{k:s[k] for k in cols}) for r,s in sorted(stats.items())])
    write_csv(out/'anchors.csv',['event_id','repo','issue_id','utc','evidence'],evidence)
    write_csv(out/'scopes.csv',['issue_id','utc','repos','evidence'],[])
    write_csv(out/'quality.csv',['repo','monday','status','evidence'],[])
    summary=dict(raw_aliases_reconciled_to_committed_page=replayed,chain_sha256=chain,batches=batches,pages=pages,links=links,issues=unique[0],unique_event_ids=len(all_ids),reasons=reasons,
        controls=controls,anchor_checks=anchor_checks,transfer_sensitivity=sensitivity,script_sha256=sha(Path(__file__)))
    (out/'qa.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
    db.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('backup_folder',type=Path);parser.add_argument('out',type=Path)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False);audit(args.backup_folder,args.out)
