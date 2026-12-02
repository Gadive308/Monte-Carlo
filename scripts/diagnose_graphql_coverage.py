"""Conditional coverage only. Does not create quality labels or run forecasts."""
import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import date,timedelta
from itertools import groupby
from pathlib import Path

from scripts.prepare_graphql_volume import classify,FIRST,STOP
from scripts.run_graphql_volume import ANCHOR,WEEK


def diagnose(snapshot, event_writer=None, week_writer=None):
    db=sqlite3.connect(snapshot.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    repos=[r for r, in db.execute('select repo from task where n=0')]
    bad=defaultdict(set)
    counts=Counter()
    traces=[]
    totals=Counter()
    for (repo,n),pages in groupby(db.execute('select repo,n,payload from page where n>0 order by repo,n,cursor'),lambda row:row[:2]):
        events={}
        for _,_,body in pages:
            issue=json.loads(body)['data']['repository']['issue']
            events.update({e['id']:e for e in issue['timelineItems']['nodes']})
        moves=sorted((e for e in events.values() if e['__typename']=='TransferredEvent'),key=lambda e:e['createdAt'])
        if moves:
            traces.append(dict(repo=repo,n=n,moves=[[e['createdAt'],e['fromRepository']] for e in moves]))
        for utc,event_id,reason in classify(events.values()):
            day=date.fromisoformat(utc[:10])
            week=day-timedelta(days=day.weekday())
            if not FIRST<=week<STOP:
                continue
            later=[e for e in moves if e['createdAt']>=utc]
            if not later:
                possible={repo}
            else:
                first=later[0]['createdAt']
                possible={(e['fromRepository'] or {}).get('nameWithOwner') for e in later if e['createdAt']==first}
                if first==utc or None in possible:
                    possible=set(repos)
            if reason=='candidate':
                totals['count']+=1
                totals['candidate_issues_with_move']+=bool(moves)
            assigned=next(iter(possible)) if len(possible)==1 else None
            if reason=='candidate' and assigned in repos:
                counts[assigned,week]+=1
            if event_writer is not None:
                event_writer.writerow([issue['id'],utc,event_id,assigned,reason,
                                       'next_transfer' if later else 'inventory_repo',
                                       later[0]['createdAt'] if later else '', '|'.join(sorted(possible))])
            if reason!='candidate' or len(possible)!=1:
                for r in possible: bad[r].add(week)
    weeks={FIRST+i*WEEK for i in range((STOP-FIRST)//WEEK)}
    grid=[ANCHOR+4*j*WEEK for j in range(20)]
    summary={}
    for r in repos:
        ok=weeks-bad[r]
        if week_writer is not None:
            for week in sorted(weeks):
                count=counts[r,week]
                week_writer.writerow([r,week,count,count if week in ok else '',
                                      'observed_inventory' if week in ok else 'uncertain_event'])
        summary[r]=dict(conditional_weeks=len(ok),conditional_hist=sum(all(t-j*WEEK in ok for j in range(1,27)) for t in grid),
                        conditional_pilot=sum(all(t+j*WEEK in ok for j in range(-26,26)) for t in grid))
    db.close()
    return dict(assumption='Observed inventory; complete visible transfer history; retrospective only. Not QA certification.',
                repo=summary,totals=totals,transfers=traces)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    data=diagnose(args.snapshot)
    with args.output.open('x',encoding='utf-8') as f:json.dump(data,f,indent=2)
