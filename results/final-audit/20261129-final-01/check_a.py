from inputs import *
import sqlite3
database = QA/'backup.sqlite'
with sqlite3.connect(database.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
    inventory = dict(db.execute('SELECT repo,count(*) FROM task WHERE n>0 AND done=1 GROUP BY repo'))
    assert db.execute('SELECT count(distinct issue_id) FROM task WHERE n>0').fetchone()[0]==sum(inventory.values())==85965
    years = Counter()
    for payload, in db.execute('SELECT payload FROM page WHERE n=0'):
        for node in json.loads(payload)['data']['repository']['issues']['nodes']:
            if node['createdAt']<'2025-01-01T00:00:00Z':
                years['pre' if node['createdAt'][:4]<'2023' else node['createdAt'][:4]]+=1
    assert sum(years.values())==sum(inventory.values())
events = csvrows(W/'events.csv')
counts = Counter()
missing = set()
ids=set()
for row in events:
    d=date.fromisoformat(row['utc'][:10])
    monday=d-timedelta(days=d.weekday())
    if row['decision']=='candidate':
        assert row['issue_id'] not in ids
        ids.add(row['issue_id'])
        counts[row['repo'],monday]+=1
    else:
        missing.update((r,monday) for r in row['possible_repos'].split('|'))
series=weekly()
assert set(inventory)==set(series)
for row in csvrows(W/'weekly.csv'):
    key = row['repo'],date.fromisoformat(row['monday'])
    assert int(row['observed_candidates'])==counts[key]
    assert (series[key[0]][key[1]] is None)==(key in missing)
    assert series[key[0]][key[1]]==(None if key in missing else counts[key])
strict=csvrows(RESULT/'graphql-weekly'/'a321134fc73940fe8c6921310d8c9a13'/'weekly.csv')
assert {(r['repo'],r['monday']) for r in strict}=={(r,d.isoformat()) for r,s in series.items() for d in s}
summary={}
for r,s in series.items():
    assert set(s)=={first+i*WEEK for i in range(104)}
    valid=[v for v in s.values() if v is not None]
    def ok(t,window):
        return all(s.get(t+j*WEEK) is not None for j in window)
    summary[r]=dict(inventory=inventory[r],valid=len(valid),volume=sum(valid),zeros=valid.count(0),history=sum(ok(t,range(-26,0)) for t in grid),pilot=[str(t) for t in grid if ok(t,range(-26,26))])
out=dict(repo=summary,years=years,candidates=len(ids),decisions=Counter(r['decision'] for r in events),basis=Counter(r['assignment_basis'] for r in events if r['decision']=='candidate'),missing=len(missing),strict_verified=sum(r['coverage']=='verified' for r in strict),strict_cells=len(strict))
save('A.json',out)
print(out)

