"""Paired benchmark on saved real pages. --live additionally queries only the fixed sample."""
import argparse
import hashlib
import json
import sqlite3
import statistics
import tempfile
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from scripts.collect_issue_timelines import ROOT, commit_page
from scripts.collect_issue_timelines_batch import initialize, build_query, accept, fetch, live_token

DATA=ROOT/'results/graphql-batch-data'


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def baseline(db,repo,tasks,query,variables,response):
    # Reproduce the original durable writes: raw batch, page+cursor, then link.
    raw=json.dumps(response,sort_keys=True)
    with db:
        batch=db.execute('insert into batch_response(repo,utc,request,sha256,payload) values(?,?,?,?,?)',
                         (repo,datetime.now().isoformat(),json.dumps(dict(query=query,variables=variables),sort_keys=True),hashlib.sha256(raw.encode()).hexdigest(),raw)).lastrowid
    for idx,(n,c) in enumerate(tasks):
        alias=f'i{idx}'
        data=response['data']
        page=dict(data=dict(repository=dict(id=data['repository']['id'],issue=data['repository'][alias]),rateLimit=data['rateLimit']),
                  batch_provenance=dict(batch_id=batch,alias=alias))
        commit_page(db,repo,n,c,page)
        with db:
            db.execute('insert into batch_link values(?,?,?,?,?)',(repo,n,c,batch,alias))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--live',action='store_true')
    args=p.parse_args()
    try:
        token=live_token() if args.live else None
    except ValueError as exc:
        p.error(str(exc))
    out=ROOT/'results/timeline-benchmarks'/uuid4().hex
    out.mkdir(parents=True)
    print(out,flush=True)
    db=sqlite3.connect((DATA/'pages.sqlite').as_uri()+'?mode=ro',uri=True)
    db.execute('begin')
    counts=Counter()
    for payload, in db.execute('select payload from page where n=0'):
        for i in json.loads(payload)['data']['repository']['issues']['nodes']:
            counts['before_2023' if i['createdAt']<'2023' else 'during_2023_24' if i['createdAt']<'2025' else 'after_end']+=1
    queue=db.execute('select repo,count(*),sum(done) from task where n>0 group by repo order by repo').fetchall()
    sample={}
    rows=db.execute("select n,payload,sha256 from page where repo='matplotlib/matplotlib' and n>0 and cursor='' order by n limit 120")
    repo='matplotlib/matplotlib'
    for n,body,sha in rows:
        assert hashlib.sha256(body.encode()).hexdigest()==sha
        data=json.loads(body)['data']
        rid=data['repository']['id']
        issue=data['repository']['issue']
        assert not issue['timelineItems']['pageInfo']['hasNextPage'] and len(issue['timelineItems']['nodes'])<10
        sample[n]=issue
    assert len(sample)==120
    # Check every legacy projection has a matching raw response and link.
    orphans=db.execute("""select count(*) from page p left join batch_link l using(repo,n,cursor)
                   left join batch_response b on b.id=l.batch_id where b.id is null""").fetchone()[0]
    assert orphans==0
    for raw,h in db.execute('select payload,sha256 from batch_response'):
        assert hashlib.sha256(raw.encode()).hexdigest()==h
    for body,h in db.execute('select payload,sha256 from page'):
        assert hashlib.sha256(body.encode()).hexdigest()==h
    stats=dict(inventory=counts,queue=queue,missing_links=orphans,inventory_pages=db.execute('select count(*) from page where n=0').fetchone()[0],
               sample_sha=digest(sample),sample_issue_numbers=list(sample),live=args.live,results=[])
    db.close()
    modes=[('legacy20',20,100),('atomic20',20,100),('atomic40',40,10)]
    repeats=2 if args.live else 3
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for repeat in range(repeats):
            for mode,size,first in modes[::(-1 if repeat%2 else 1)]:
                dest=sqlite3.connect(Path(tmp)/f'{repeat}-{mode}.sqlite')
                initialize(dest,False)
                with dest:
                    dest.executemany('insert into task(repo,n,issue_id) values(?,?,?)',[(repo,n,i['id']) for n,i in sample.items()])
                start=time.perf_counter()
                requests=cost=0
                for offset in range(0,len(sample),size):
                    tasks=[(n,'') for n in list(sample)[offset:offset+size]]
                    q,v=build_query(repo,tasks,first)
                    if args.live:
                        result=fetch(token,q,v,Path(tmp)/'query.json')
                    else:
                        result={'data':{'repository':{'id':rid,**{f'i{j}':sample[n] for j,(n,c) in enumerate(tasks)}},'rateLimit':{'cost':1,'remaining':100,'resetAt':''}}}
                    if result['data']['rateLimit']['remaining']<5:
                        raise ValueError('Quota low; benchmark stopped')
                    (baseline if mode=='legacy20' else accept)(dest,repo,tasks,q,v,result)
                    requests+=1
                    cost+=result['data']['rateLimit']['cost']
                elapsed=time.perf_counter()-start
                observed={n:json.loads(b)['data']['repository']['issue'] for n,b in dest.execute('select n,payload from page')}
                # Cursor strings are opaque; compare event IDs, order, content, identity and finality.
                for n,i in observed.items():
                    assert i['timelineItems']['nodes']==sample[n]['timelineItems']['nodes']
                    assert not i['timelineItems']['pageInfo']['hasNextPage']
                    assert all(i[k]==sample[n][k] for k in ('id','number','createdAt'))
                assert observed.keys()==sample.keys()
                dest.close()
                stats['results'].append(dict(mode=mode,requests=requests,points=cost if args.live else None,seconds=elapsed))
                (out/'results.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    for mode,_,_ in modes:
        print(mode,statistics.median(r['seconds'] for r in stats['results'] if r['mode']==mode))
    print('PASS: identical sampled issues, ordered events and final page status')


if __name__=='__main__':
    main()
