"""Collect public issue timelines, recording pages and resume cursors atomically."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from scripts.probe_github_graphql import CONTROLS, QUERY

LIST = """query Inventory($owner:String!,$repo:String!,$after:String) {
 rateLimit {cost remaining resetAt}
 repository(owner:$owner,name:$repo) {id issues(first:100,after:$after,orderBy:{field:CREATED_AT,direction:ASC}) {
 nodes {id number createdAt} pageInfo {hasNextPage endCursor}
 }} }"""
HISTORY = QUERY.replace('first:2','first:100')
END = '2025-01-01T00:00:00Z'
ROOT = Path(__file__).resolve().parents[1]


def setup(db, controls):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS settings(signature TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS task(repo TEXT,n INTEGER,issue_id TEXT,cursor TEXT DEFAULT '',done INTEGER DEFAULT 0,
      PRIMARY KEY(repo,n));
    CREATE TABLE IF NOT EXISTS page(repo TEXT,n INTEGER,cursor TEXT,utc TEXT,sha256 TEXT,payload TEXT,
      PRIMARY KEY(repo,n,cursor));""")
    signature = hashlib.sha256(json.dumps([LIST,HISTORY,END,CONTROLS,controls,1]).encode()).hexdigest()
    with db:
        stored=db.execute('SELECT signature FROM settings').fetchall()
        if stored and stored != [(signature,)]:
            raise ValueError('Directory belongs to a different plan')
        db.execute('INSERT OR IGNORE INTO settings VALUES (?)',(signature,))
        for repo, numbers in CONTROLS.items():
            for n in numbers if controls else [0]:
                db.execute('INSERT OR IGNORE INTO task(repo,n) VALUES (?,?)',(repo,n))


def commit_page(db,repo,n,cursor,result):
    with db:
        store_page(db,repo,n,cursor,result)


def store_page(db,repo,n,cursor,result):
    """Caller owns the transaction including any batch evidence and links."""
    if result.get('errors'):
        raise ValueError('GraphQL returned errors; cursor unchanged')
    repository=result['data']['repository']
    if not repository:
        raise ValueError('Repository unavailable')
    if n:
        issue=repository['issue']
        expected=db.execute('SELECT issue_id FROM task WHERE repo=? AND n=?',(repo,n)).fetchone()[0]
        if not issue or issue['number']!=n or (expected and issue['id']!=expected):
            raise ValueError('Issue unavailable or identity changed')
        conn=issue['timelineItems']
    else:
        conn=repository['issues']
    nodes=conn['nodes']
    info=conn['pageInfo']
    done=not info['hasNextPage']
    if not done and (not info['endCursor'] or info['endCursor']==cursor or not nodes):
        raise ValueError('Invalid pagination')
    body=json.dumps(result,sort_keys=True)
    db.execute('INSERT INTO page VALUES (?,?,?,?,?,?)',(repo,n,cursor,datetime.now(timezone.utc).isoformat(),
               hashlib.sha256(body.encode()).hexdigest(),body))
    if not n:
        for row in nodes:
            if row['createdAt']>=END:
                done=True
                break
            db.execute('INSERT OR IGNORE INTO task(repo,n,issue_id) VALUES (?,?,?)',(repo,row['number'],row['id']))
    db.execute('UPDATE task SET done=?,cursor=?,issue_id=coalesce(issue_id,?) WHERE repo=? AND n=?',
               (done,info['endCursor'] or '',issue['id'] if n else None,repo,n))


def fetch(token,repo,n,cursor,request):
    owner,name=repo.split('/')
    variables=dict(owner=owner,repo=name,after=cursor or None)
    if n:
        variables['n']=n
    request.write_text(json.dumps(dict(query=HISTORY if n else LIST,variables=variables)),encoding='utf-8')
    for attempt in range(3):
        r=subprocess.run(['curl.exe','-q','-s','--max-time','45','--config','-','-H','Content-Type: application/json',
                          '--data-binary','@'+str(request),'--write-out','\\n%{http_code}','https://api.github.com/graphql'],
                         input=f'header = "Authorization: Bearer {token}"',capture_output=True,text=True,encoding='utf-8')
        body,_,status=r.stdout.rpartition('\n')
        if not r.returncode and status=='200':
            return json.loads(body)
        if not r.returncode and status not in ('502','503','504'):
            raise ValueError(f'HTTP {status}; resume after resolving access or quota')
        time.sleep(2**attempt)
    raise ValueError('Network retries exhausted')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--controls',action='store_true')
    p.add_argument('--max-pages',type=int,default=100)
    args=p.parse_args()
    token=os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if not token or not re.fullmatch('[A-Za-z0-9_]+',token) or args.max_pages<1:
        p.error('Set GH_TOKEN locally and supply a positive page budget')
    args.out.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(args.out/'pages.sqlite')
    def log(msg):
        msg=f'{datetime.now(timezone.utc).isoformat()} {msg}'
        print(msg,flush=True)
        with (args.out/'progress.log').open('a',encoding='utf-8') as f:
            print(msg,file=f)
    try:
        setup(db,args.controls)
        with tempfile.TemporaryDirectory(dir=args.out) as tmp:
            for _ in range(args.max_pages):
                row=db.execute('SELECT repo,n,cursor FROM task WHERE done=0 ORDER BY n,repo LIMIT 1').fetchone()
                if row is None:
                    log('COMPLETE discovery plan and all queued timelines')
                    return
                repo,n,cursor=row
                result=fetch(token,repo,n,cursor,Path(tmp)/'query.json')
                commit_page(db,repo,n,cursor,result)
                quota=result['data']['rateLimit']
                log(f'Committed {repo} #{n} remaining={quota["remaining"]} reset={quota["resetAt"]}')
                if quota['remaining']<5:
                    log('Paused for quota; rerun after reset')
                    return
        log('Page budget reached; rerun the same command to resume')
    except (ValueError,KeyError,sqlite3.Error) as e:
        log(f'STOP {e}')
        raise SystemExit(2)
    finally:
        db.close()


if __name__=='__main__':
    main()
