from inputs import *
from check_c import groups,macro
from statistics import quantiles
import sqlite3

g=groups()
extra=[]
def verify(label,x,y,tol=0):
    extra.append(dict(label=label,calculated=x,published=y,match=abs(x-y)<=tol+1e-12))
for dim,s,m,metric,val in [('cv','low','w16','p80_pinball',.181),('cv','mid','w16','p80_pinball',.125),('cv','mid','all','p80_pinball',.125),('cv','mid','w4','p80_pinball',.350),('shift','stable','all','p80_common_coverage',.8333),('shift','up','all','p80_common_coverage',1),('stability','28_weeks','all','p80_common_coverage',.9167),('stability','28_weeks','all','p80_pinball',.167),('year','2023','all','p80_common_coverage',.6857),('year','2024','all','p80_common_coverage',.9167),('year','2023','all','p80_pinball',.466),('year','2024','all','p80_pinball',.175)]+[('cv','mid',m,'p80_common_coverage',.875) for m in methods[1:]]:
    verify('/'.join((dim,s,m,metric)),macro(g,20,dim,s,m,metric),val,.00005 if 'coverage' in metric else .0005)
series=weekly()
verify('missing in 2024 H2',sum(v is None for s in series.values() for d,v in s.items() if d>=date(2024,7,1)),47)
for repo,year,quarter,expected,n in [('pandas-dev/pandas',2023,1,39,13),('pandas-dev/pandas',2024,4,12,10),('matplotlib/matplotlib',2023,2,17,13),('matplotlib/matplotlib',2023,4,7,13)]:
    a=[v for d,v in series[repo].items() if d.year==year and (d.month-1)//3+1==quarter and v is not None]
    verify(f'{repo}/{year}Q{quarter} median',median(a),expected)
    verify(f'{repo}/{year}Q{quarter} count',len(a),n)
for repo in ['pandas-dev/pandas','scipy/scipy']:
    s=series[repo]
    vals=[v for v in s.values() if v is not None]
    q1,_,q3=quantiles(vals,n=4,method='inclusive')
    highs=sum(v>q3+1.5*(q3-q1) for v in vals)
    lows=sum(v<q1-1.5*(q3-q1) for v in vals)
    if repo.startswith('pandas'):
        verify('Pandas Q1',q1,20);verify('Pandas Q3',q3,38.25);verify('Pandas high outliers',highs,6)
        assert s[date(2023,3,27)]==max(vals)==154
    else:verify('SciPy outliers',highs+lows,0)
assert series['sympy/sympy'][date(2023,6,19)]==0
assert [series['sympy/sympy'][date(2023,9,25)+i*WEEK] for i in range(4)]==[5,4,5,6]
assert [series['scikit-learn/scikit-learn'][date(2024,12,16)+i*WEEK] for i in range(2)]==[6,4]
for r in csvrows(RESULT/'report-eda'/'weekly_throughput.csv'):
    assert series[r['repository']][date.fromisoformat(r['week_start_utc'])]==(int(r['throughput']) if r['throughput'] else None)
qa=csvrows(QA/'verified'/'repository-qa.csv')
verify('calendar 2y candidates',sum(int(r['candidate']) for r in qa),9340)
verify('calendar edges',sum(int(r['outside_full_weeks']) for r in qa),16)
traces=read(QA/'verified'/'conditional-replay.json')['transfers']
with sqlite3.connect((QA/'backup.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
    moved={db.execute('select issue_id from task where repo=? and n=?',(r['repo'],r['n'])).fetchone()[0] for r in traces}
verify('candidate issues with transfer',sum(r['decision']=='candidate' and r['issue_id'] in moved for r in csvrows(W/'events.csv')),4)
sym=[]
for p,rows in blocks():
    c={r.get('method'):r for r in rows if r['B']==20}
    if 'all' not in c:continue
    a=c['all']
    if a['point']==c['baseline']['point'] and a['actual'] is not None and a['point']<a['actual']<=a['p80']:
        sym.append((a['origin'],a['repo']))
assert min(sym)==('2023-09-25','sympy/sympy')
folder=RESULT/'harness-runs'/'graphql11-d0faf36cc6174b2a8ddfd619ca801c25'
pilot=blocks(P)
choices=read(HERE/'A.json')['repo']
repo=min(choices,key=lambda r:(-len(choices[r]['pilot']),r))
dates=choices[repo]['pilot']
assert {(x[0]['repo'],x[0]['origin']) for _,x in pilot}=={(repo,d) for d in (dates[0],dates[(len(dates)-1)//2],dates[-1])}
for name in ['replay','final-runner-pilot']:
    for p,rows in pilot: assert rows==read(folder/name/p.name)['rows']==read(F/p.name)['rows']
    for name2 in ['metrics.json','equal_repo.json']:assert sha(P/name2)==sha(folder/name/name2)
verify('pilot rows',sum(len(rows) for _,rows in pilot),54)
save('D-extra.json',extra)
print(len(extra),[x for x in extra if not x['match']])
assert all(x['match'] for x in extra)

