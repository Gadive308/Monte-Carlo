"""Batch GraphQL collector compatible with the existing pages.sqlite format.

Raw acquisition only: never approves protocol or turns missing evidence into zero.
Use a separate output directory from the existing single-issue collector.
"""
import argparse
import getpass
import sys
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

from scripts.collect_issue_timelines import CONTROLS, LIST, store_page, setup

FIELDS = """id number createdAt timelineItems(first:100,after:$CURSOR,
itemTypes:[CLOSED_EVENT,REOPENED_EVENT,TRANSFERRED_EVENT]) {
 pageInfo {hasNextPage endCursor}
 nodes {__typename
 ... on ClosedEvent {id createdAt stateReason duplicateOf {__typename ... on Issue {id} ... on PullRequest {id}}}
 ... on ReopenedEvent {id createdAt}
 ... on TransferredEvent {id createdAt fromRepository {id nameWithOwner}}
 }
}"""


def build_query(repo, tasks, first_page_size=100):
    if not 1 <= first_page_size <= 100:
        raise ValueError("Expected first page size 1..100")
    owner, name = repo.split('/')
    variables = dict(owner=owner, repo=name)
    definitions = ['$owner:String!', '$repo:String!']
    if len(tasks) == 1 and tasks[0][0] == 0:
        variables['after'] = tasks[0][1] or None
        return LIST, variables
    aliases = []
    for i, (n, cursor) in enumerate(tasks):
        definitions += [f'$n{i}:Int!', f'$a{i}:String']
        variables.update({f'n{i}': n, f'a{i}': cursor or None})
        aliases.append(f'i{i}:issue(number:$n{i}) {{' + FIELDS.replace('first:100', f'first:{100 if cursor else first_page_size}').replace('$CURSOR', f'$a{i}') + '}')
    return ('query Batch(' + ','.join(definitions) + ') {rateLimit {cost remaining resetAt} '
            'repository(owner:$owner,name:$repo) {id ' + ' '.join(aliases) + '}}'), variables


def next_tasks(db, size, inventory_only=False):
    r = db.execute('SELECT repo,n,cursor FROM task WHERE done=0 AND n=0 ORDER BY repo LIMIT 1').fetchone()
    if r:
        return r[0], [(r[1], r[2])]
    if inventory_only:
        return None
    r = db.execute('SELECT repo FROM task WHERE done=0 ORDER BY repo,n LIMIT 1').fetchone()
    if not r:
        return None
    return r[0], db.execute('SELECT n,cursor FROM task WHERE done=0 AND repo=? ORDER BY n LIMIT ?',
                             (r[0],size)).fetchall()


def fetch(token, query, variables, request):
    request.write_text(json.dumps(dict(query=query,variables=variables)),encoding='utf-8')
    for attempt in range(3):
        r = subprocess.run(['curl.exe','-q','-sS','--max-time','90','--config','-',
                            '-H','Content-Type: application/json','-H','User-Agent: qlda-research',
                            '--data-binary','@'+str(request),'--write-out','\\n%{http_code}',
                            'https://api.github.com/graphql'],
                           input=f'header = "Authorization: Bearer {token}"',
                           capture_output=True,text=True,encoding='utf-8')
        body,_,status=r.stdout.rpartition('\n')
        if r.returncode == 0 and status == '200':
            result=json.loads(body)
            if result.get('errors'):
                raise ValueError('GraphQL returned errors; no cursor advanced. Try a smaller batch or check access/quota.')
            return result
        if r.returncode == 0 and status not in ('429','502','503','504'):
            raise ValueError(f'HTTP {status}; resume after resolving access or quota')
        if status == '429':
            raise ValueError('HTTP 429; pause for rate limit before resuming')
        time.sleep(2**attempt)
    raise ValueError('Network retries exhausted; rerun to resume')


def initialize(db, controls):
    setup(db, controls)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS batch_response(
      id INTEGER PRIMARY KEY, repo TEXT NOT NULL, utc TEXT NOT NULL,
      request TEXT NOT NULL, sha256 TEXT NOT NULL, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS batch_link(
      repo TEXT,n INTEGER,cursor TEXT,batch_id INTEGER,alias TEXT,
      PRIMARY KEY(repo,n,cursor));""")


def accept(db, repo, tasks, query, variables, result):
    """Preserve raw batch evidence, then commit each page via existing collector."""
    if result.get('errors'):
        raise ValueError('GraphQL errors; cursor unchanged')
    data=result['data']
    repository=data['repository']
    if not repository or not repository.get('id'):
        raise ValueError('Repository unavailable')
    quota=data['rateLimit']
    inventory=tasks[0][0]==0
    prepared=[]
    for i,(n,cursor) in enumerate(tasks):
        alias='issues' if inventory else f'i{i}'
        if inventory:
            single={'id':repository['id'],'issues':repository['issues']}
        else:
            issue=repository.get(alias)
            expected=db.execute('SELECT issue_id FROM task WHERE repo=? AND n=?',(repo,n)).fetchone()[0]
            if not issue or issue['number']!=n or (expected and issue['id']!=expected):
                raise ValueError(f'Issue unavailable or identity changed: {repo} #{n}')
            single={'id':repository['id'],'issue':issue}
        prepared.append((n,cursor,alias,{'data':{'repository':single,'rateLimit':quota}}))
    raw=json.dumps(result,sort_keys=True,ensure_ascii=True)
    with db:
        bid=db.execute('INSERT INTO batch_response(repo,utc,request,sha256,payload) VALUES (?,?,?,?,?)',
            (repo,datetime.now(timezone.utc).isoformat(),json.dumps(dict(query=query,variables=variables),sort_keys=True),
             hashlib.sha256(raw.encode()).hexdigest(),raw)).lastrowid
        for n,cursor,alias,single in prepared:
            single['batch_provenance']={'batch_id':bid,'alias':alias}
            store_page(db,repo,n,cursor,single)
            db.execute('INSERT INTO batch_link VALUES (?,?,?,?,?)',(repo,n,cursor,bid,alias))
    return quota


def status(db):
    for repo, inv, total, done in db.execute("""
        SELECT repo, max(CASE WHEN n=0 THEN done END),
        sum(CASE WHEN n>0 THEN 1 ELSE 0 END),
        sum(CASE WHEN n>0 AND done=1 THEN 1 ELSE 0 END)
        FROM task GROUP BY repo ORDER BY repo"""):
        print(f'{repo}: inventory={inv if inv is not None else "controls"}; timelines={done}/{total}',flush=True)
    raw=db.execute('SELECT count(*) FROM batch_response').fetchone()[0]
    pages=db.execute('SELECT count(*) FROM page').fetchone()[0]
    print(f'Raw responses={raw}; committed pages={pages}',flush=True)


def live_token():
    token=os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if not token and sys.stdin.isatty():
        token=getpass.getpass('GitHub token (hidden): ').strip()
    if not re.fullmatch(r'[A-Za-z0-9_]+',token or ''):
        raise ValueError('Enter a GitHub token in an interactive PowerShell or set GH_TOKEN for this process')
    return token


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--controls',action='store_true')
    p.add_argument('--inventory-only',action='store_true')
    p.add_argument('--status',action='store_true')
    p.add_argument('--max-requests',type=int,default=50)
    p.add_argument('--batch-size',type=int,default=10)
    p.add_argument('--first-page-size',type=int,default=100)
    p.add_argument('--resume-inventory',action='store_true',help='Require existing completed six-repo inventory')
    a=p.parse_args()
    if a.controls and a.inventory_only:
        p.error('Choose controls or inventory-only, not both')
    if not 1<=a.batch_size<=50 or not 1<=a.first_page_size<=100 or a.max_requests<1:
        p.error('Batch size 1-50, first page 1-100, positive request budget required')
    dbpath=a.out/'pages.sqlite'
    if a.resume_inventory:
        if not dbpath.is_file() or a.controls or a.inventory_only:
            p.error('Existing production inventory required')
        with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as check:
            inventories=dict(check.execute('select repo,done from task where n=0'))
            if inventories!={repo:1 for repo in CONTROLS}:
                p.error('Inventory incomplete; refusing to crawl')
    if a.status:
        if not dbpath.is_file():
            p.error('Database not found')
        with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
            status(db)
        return 0
    try:
        token=live_token()
    except ValueError as exc:
        p.error(str(exc))
    a.out.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(dbpath)
    def log(message):
        line=f'{datetime.now(timezone.utc).isoformat()} {message}'
        print(line,flush=True)
        with (a.out/'progress.log').open('a',encoding='utf-8') as f:
            print(line,file=f)
    try:
        # Refuse to mix original collector output with this batch plan.
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'settings' in tables and 'batch_response' not in tables:
            raise ValueError('Use a fresh output directory; original collector database detected')
        initialize(db,a.controls)
        with tempfile.TemporaryDirectory(dir=a.out) as temp:
            for i in range(a.max_requests):
                chosen=next_tasks(db,a.batch_size,a.inventory_only)
                if chosen is None:
                    log('INVENTORY_COMPLETE' if a.inventory_only else 'COLLECTION_COMPLETE (observed inventory only)')
                    status(db)
                    return 0
                repo,tasks=chosen
                query,variables=build_query(repo,tasks,a.first_page_size)
                result=fetch(token,query,variables,Path(temp)/'request.json')
                quota=accept(db,repo,tasks,query,variables,result)
                log(f'Request {i+1}: {repo} pages={len(tasks)} cost={quota["cost"]} remaining={quota["remaining"]} reset={quota["resetAt"]}')
                if quota['remaining']<max(5,quota['cost']*2):
                    log('PAUSED_RATE_LIMIT; rerun after reset')
                    status(db)
                    return 2
        if next_tasks(db,a.batch_size,a.inventory_only) is None:
            log('INVENTORY_COMPLETE' if a.inventory_only else 'COLLECTION_COMPLETE (observed inventory only)')
            status(db)
            return 0
        log('PAUSED_REQUEST_BUDGET; rerun to resume')
        status(db)
        return 2
    except (ValueError,KeyError,TypeError,sqlite3.Error,OSError) as e:
        # Exception text from API/OS is not needed; ensure token never logged.
        log('STOP '+str(e).replace(token,'[redacted]'))
        return 2
    finally:
        db.close()


if __name__=='__main__':
    raise SystemExit(main())
