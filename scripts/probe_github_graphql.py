"""Bounded GitHub GraphQL feasibility probe for the A.2 controls."""
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = {'numpy/numpy':[24451], 'scipy/scipy':[19634], 'pandas-dev/pandas':[56728,56676,56652],
            'matplotlib/matplotlib':[19723,26734,25967], 'sympy/sympy':[26022],
            'scikit-learn/scikit-learn':[2896]}
QUERY = """query Probe($owner:String!, $repo:String!, $n:Int!, $after:String) {
  rateLimit { cost remaining resetAt }
  repository(owner:$owner,name:$repo) { id issue(number:$n) {
    id number createdAt timelineItems(first:2,after:$after,itemTypes:[CLOSED_EVENT,REOPENED_EVENT,TRANSFERRED_EVENT]) {
      pageInfo { hasNextPage endCursor }
      nodes { __typename
        ... on ClosedEvent { id createdAt stateReason duplicateOf { __typename ... on Issue { id } ... on PullRequest { id } } }
        ... on ReopenedEvent { id createdAt }
        ... on TransferredEvent { id createdAt fromRepository { id nameWithOwner } }
      }
    }
  }}
}"""


def main():
    out = ROOT / 'results/graphql-probes' / uuid4().hex
    out.mkdir(parents=True)
    print(out, flush=True)
    token = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if token and not re.fullmatch(r'[A-Za-z0-9_]+',token):
        raise SystemExit('Unexpected token format')
    # Pass the credential only on stdin. Do not follow redirects or read curlrc.
    config = f'header = "Authorization: Bearer {token}"' if token else ''
    meta = dict(started=datetime.now(timezone.utc).isoformat(),authenticated_request=bool(token),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), completed=[],status='INCOMPLETE')
    def record():
        (out/'status.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    record()
    request_path = out/"query.json"
    for repo, numbers in CONTROLS.items():
        owner, name = repo.split('/')
        for n in numbers:
            cursor = None
            for page in range(1,21):
                variables = dict(owner=owner,repo=name,n=n,after=cursor)
                request_path.write_text(json.dumps(dict(query=QUERY, variables=variables)),encoding='utf-8')
                call=subprocess.run(['curl.exe','-q','-sS','--config','-','--max-time','30',
                                     '-H','Content-Type: application/json','--data-binary','@'+str(request_path),
                                     '--write-out','\\n%{http_code}','https://api.github.com/graphql'],
                                    input=config,capture_output=True,text=True,encoding='utf-8')
                if call.returncode:
                    meta.update(status='NETWORK_ERROR',curl_exit=call.returncode,failed_at=[repo,n,page])
                    record()
                    return 1
                body,code=call.stdout.rsplit('\n',1)
                if code!='200':
                    meta.update(status='BLOCKED',http=int(code),failed_at=[repo,n,page])
                    record()
                    return 2
                result=json.loads(body)
                if result.get('errors'):
                    meta.update(status='GRAPHQL_ERROR',error_types=[e.get('type') for e in result['errors']],
                                messages=[e['message'].replace(token,'[redacted]') if token else e['message'] for e in result['errors']])
                    record()
                    return 1
                (out/f'{owner}-{n}-{page}.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
                repo_data=result['data'].get('repository') or {}
                issue=repo_data.get('issue')
                if not issue:
                    meta.update(status='ISSUE_UNAVAILABLE',failed_at=[repo,n,page])
                    record()
                    return 2
                info=issue['timelineItems']['pageInfo']
                if not info['hasNextPage']:
                    break
                if not info['endCursor'] or info['endCursor']==cursor or result['data']['rateLimit']['remaining']<2:
                    meta.update(status='PAGINATION_BLOCKED',failed_at=[repo,n,page])
                    record()
                    return 2
                cursor=info['endCursor']
            else:
                meta.update(status='PAGE_CAP',failed_at=[repo,n,20])
                record()
                return 2
            meta['completed'].append([repo,n,page])
            record()
    meta['status']='RETRIEVED'
    record()
    return 0


if __name__=='__main__':
    raise SystemExit(main())
