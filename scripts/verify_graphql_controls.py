"""Replay the supplied GraphQL controls and compare UTC event times to saved A.2 REST traces."""
import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path
from uuid import uuid4

from scripts.collect_issue_timelines import CONTROLS, ROOT, commit_page, setup


def read(path):
    return json.loads(path.read_bytes())


def verify(source, reference, dest):
    status=read(source/'status.json')
    if status['status']!='RETRIEVED' or not status['authenticated_request']:
        raise ValueError('Incomplete input')
    expected={(repo,n) for repo,nums in CONTROLS.items() for n in nums}
    entries=status['completed']
    if len(entries)!=len(expected) or {(r,n) for r,n,_ in entries}!=expected:
        raise ValueError('Control set mismatch')
    dbfile=dest/'replay.sqlite'
    db=sqlite3.connect(dbfile)
    setup(db,True)
    counts=Counter()
    costs=[]
    hashes={}
    traces=[]
    comparison=read(reference/'comparison.json')
    for repo,n,npages in entries:
        owner=repo.split('/')[0]
        events=[]
        cursor=''
        for page in range(1,npages+1):
            path=source/f'{owner}-{n}-{page}.json'
            hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
            result=read(path)
            commit_page(db,repo,n,cursor,result)
            costs.append(result['data']['rateLimit']['cost'])
            nodes=result['data']['repository']['issue']['timelineItems']['nodes']
            events.extend(nodes)
            db.close()
            db=sqlite3.connect(dbfile)
            cursor,done=db.execute('SELECT cursor,done FROM task WHERE repo=? AND n=?',(repo,n)).fetchone()
            if bool(done)!=(page==npages):
                raise ValueError('Premature end or missing page')
        if len({e['id'] for e in events})!=len(events):
            raise ValueError('Duplicate event on control pages')
        week=[e for e in events if '2024-01-01'<=e['createdAt']<'2024-01-08']
        tag=f'{owner}-timeline' if n==comparison[repo]['trace_issue'] else f'{owner}-delta-{n}'
        rest=read(reference/(tag+'.json'))
        types={'ClosedEvent':'closed','ReopenedEvent':'reopened'}
        api=Counter((e['event'],e['created_at']) for e in rest if e['event'] in types.values() and '2024-01-01'<=e['created_at']<'2024-01-08')
        graph=Counter((types[e['__typename']],e['createdAt']) for e in week if e['__typename'] in types)
        if graph!=api:
            raise ValueError(f'Timestamp/type disagreement {repo} #{n}')
        for e in week:
            counts[e['__typename']]+=1
            if e['__typename']=='ClosedEvent':
                counts[str(e['stateReason'])]+=1
                counts['non_null_duplicate']+=int(e['duplicateOf'] is not None)
        traces.append(dict(repo=repo,number=n,events=week,pages=npages,
                           rest_discussion=any(e['event']=='converted_to_discussion' for e in rest)))
    if db.execute('SELECT count(*) FROM task WHERE done=0').fetchone()[0]:
        raise ValueError('Unfinished replay')
    db.close()
    summary=dict(controls=len(entries),pages=len(costs),cost=sum(costs),counts=counts,
                 input_sha256=hashes,traces=traces,rest_time_comparison='PASS',resume_after_each_page='PASS')
    (dest/'verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(dest,counts)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('--reference',type=Path,default=ROOT/'results/gharchive-plan/9923078c6e554700bdf4e14eade28954')
    args=parser.parse_args()
    dest=ROOT/'results/graphql-verification'/uuid4().hex
    dest.mkdir(parents=True)
    verify(args.source,args.reference,dest)
