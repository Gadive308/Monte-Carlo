from inputs import *
from math import ceil, isclose
import random

series=weekly()
cv_counts=Counter()
shift_counts=Counter()
censored=[]
seen=set()
n=0
spot={}
for path,rows in blocks():
    repo=rows[0]['repo']
    t=date.fromisoformat(rows[0]['origin'])
    s=series[repo]
    assert (repo,t) not in seen and t in grid
    seen.add((repo,t))
    h=[]
    d=t-WEEK
    while s.get(d) is not None:
        h.insert(0,s[d])
        d-=WEEK
    if len(h)<26:
        assert len(rows)==3 and {r['B'] for r in rows}=={5,10,20} and all(r['status']=='insufficient_history' for r in rows)
        continue
    assert len(rows)==18 and {(r['method'],r['B']) for r in rows}=={(m,b) for m in methods for b in (5,10,20)}
    cv=pstdev(h[-8:])/mean(h[-8:])
    label='low' if cv<.5 else 'mid' if cv<1 else 'high'
    ratio=mean(h[-4:])/mean(h[-16:-4])
    shift='up' if ratio>=1.5 else 'down' if ratio<=.5 else 'stable'
    cv_counts[label]+=1
    shift_counts[shift]+=1
    for r in rows:
        b=r['B']
        assert (r['repo'],r['origin'],r['cv_group'],r['shift'])==(repo,str(t),label,shift) and isclose(r['cv'],cv)
        actual=None
        cumulative=0
        observed=0
        for i in range(26):
            v=s.get(t+i*WEEK)
            if v is None: break
            cumulative+=v
            observed+=1
            if cumulative>=b:
                actual=observed
                break
        assert (actual,observed)==(r['actual'],r['observed'])
        if r['method']=='baseline':
            assert r['point']==ceil(b*len(h)/sum(h)) and 'p50' not in r
            if actual is None: censored.append([repo,str(t),b,observed])
        else:
            assert r['point']==r['p50']
            if (repo,str(t),b)==('sympy/sympy','2023-09-25',20):
                m=r['method']
                key=f'20261124|{repo}|{t}T00:00:00Z|{m}|{b}'
                rng=random.Random(int(hashlib.sha256(key.encode()).hexdigest(),16))
                pool=h if m=='all' else h[-int(m[1:]):]
                times=[]
                for i in range(10000):
                    count=0
                    for j in range(1,105):
                        count+=rng.choice(pool)
                        if count>=b: break
                    times.append(j if count>=b else 105)
                times.sort()
                quantiles=[times[i-1] for i in (1000,5000,8000,9000)]
                assert quantiles==[r[q] for q in ('p10','p50','p80','p90')] and times.count(105)==r['beyond']
                spot[m]=quantiles
        n+=1
assert seen=={(r,t) for r in series for t in grid}
save('B.json',dict(blocks=len(seen),rows=n,cv=cv_counts,shift=shift_counts,censored=censored,spot=spot))
print(n, cv_counts,shift_counts,censored,spot)

