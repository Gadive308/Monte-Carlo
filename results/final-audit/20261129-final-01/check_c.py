from inputs import *
from math import isclose

def avg(a):
    return mean(a) if a else None

def score(r,k):
    y,d=r['actual'],r[k]
    if d is None: return 'no_finite_deadline'
    if y is not None: return 'hit' if y<=d else 'miss'
    return 'miss' if r['observed']>=d else 'unknown'

def calc(cases,m):
    out={}
    matches=[]
    errors=[]
    for c in cases:
        y,p,ref=c[m]['actual'],c[m]['point'],c['all']['point']
        if None not in (p,y):
            errors.append(abs(p-y))
            if ref is not None: matches.append((abs(p-y),abs(ref-y)))
    out.update(total=len(cases),censored=sum(c[m]['actual'] is None for c in cases),nonfinite=sum(c[m]['point'] is None for c in cases),paired_n=len(matches),mae_n=len(errors),mae=avg(errors),paired_mae=avg([a for a,b in matches]),paired_all_mae=avg([b for a,b in matches]),mae_delta_all=avg([a-b for a,b in matches]))
    if m=='baseline': return out
    widths=[c[m]['p90']-c[m]['p10'] for c in cases if None not in (c[m]['p90'],c[m]['p10'])]
    out.update(interval_n=len(widths),median_width=median(widths) if widths else None)
    for pct in [50,80,90]:
        k='p'+str(pct)
        q=pct/100
        status=Counter()
        common=[]
        both=[]
        losses=[]
        for c in cases:
            flags={name:score(c[name],k) for name in methods[1:]}
            status[flags[m]]+=1
            hit=int(flags[m]=='hit')
            if all(f in ('hit','miss') for f in flags.values()): common.append(hit)
            if flags['all'] in ('hit','miss') and flags[m] in ('hit','miss'): both.append(hit-int(flags['all']=='hit'))
            y=c[m]['actual']
            if y is not None and all(c[z][k] is not None for z in methods[1:]):
                e=y-c[m][k]
                losses.append(q*e if e>=0 else (q-1)*e)
        h,miss,u=[status[z] for z in ('hit','miss','unknown')]
        finite=h+miss+u
        known=h/(h+miss) if h+miss else None
        fields=dict(hit=h,miss=miss,unknown=u,no_finite_deadline=status['no_finite_deadline'],nominal=q,known_coverage=known,calibration_gap=None if known is None else known-q,lower=h/finite if finite else None,upper=(h+u)/finite if finite else None,common_n=len(common),common_coverage=avg(common),pinball_n=len(losses),pinball=avg(losses),paired_known_n=len(both),coverage_delta_all=avg(both),eligible_total=len(cases),censored_rate=out['censored']/len(cases))
        out.update({k+'_'+key:v for key,v in fields.items()})
    return out

def groups():
    grouped=defaultdict(list)
    for _,rows in blocks():
        if rows[0]['status']!='eligible': continue
        for b in (5,10,20):
            c={r['method']:r for r in rows if r['B']==b}
            a=c['all']
            tags=[('overall','all'),('year',a['origin'][:4]),('cv',a['cv_group']),('shift',a['shift'])]
            if date.fromisoformat(a['origin']) in grid[::7]: tags.append(('stability','28_weeks'))
            for dim,label in tags: grouped[a['repo'],b,dim,label].append(c)
    return {(r,b,d,s,m):calc(cs,m) for (r,b,d,s),cs in grouped.items() for m in methods}

def check(x,y):
    assert (x in ('',None) and y is None) or (x not in ('',None) and y is not None and isclose(float(x),y,abs_tol=1e-12)),(x,y)

def macro(g,b,d,s,m,k):
    return avg([row[k] for (repo,bb,dd,ss,mm),row in g.items() if (bb,dd,ss,mm)==(b,d,s,m) and row[k] is not None])

if __name__=='__main__':
    g=groups()
    checks=Counter()
    for name,rows in [('metrics',read(F/'metrics.json')),('repo-strata',csvrows(ROB/'repo-strata.csv'))]:
        seen=set()
        for r in rows:
            key=(r['repo'],int(r['B']),r['dimension'],r['stratum'],r['method'])
            assert key not in seen
            seen.add(key)
            for k,v in r.items():
                if k in ('repo','B','dimension','stratum','method'):continue
                fields={k+'_'+j:w for j,w in v.items()} if isinstance(v,dict) else {k:v}
                for j,w in fields.items():
                    if j in g[key]:check(w,g[key][j]);checks[name]+=1
                    else: assert w in ('',None),(key,j,w)
        assert seen==set(g)
    for name,rows in [('equal_repo',read(F/'equal_repo.json')),('equal-repo',csvrows(ROB/'equal-repo.csv'))]:
        for row in rows:
            b,d,s,m,k=int(row['B']),row['dimension'],row['stratum'],row['method'],row['metric']
            subset=[v for (_,bb,dd,ss,mm),v in g.items() if (bb,dd,ss,mm)==(b,d,s,m)]
            valid=[v for v in subset if v[k] is not None]
            check(row['value'],avg([v[k] for v in valid]))
            assert int(row.get('contributing_repos',row.get('repos')))==len(valid)
            if 'n' in row:
                denom={'paired_mae':'paired_n','mae_delta_all':'paired_n','median_width':'interval_n'}.get(k)
                if denom is None:
                    q,stat=k.split('_',1)
                    denom=q+{'common_coverage':'_common_n','pinball':'_pinball_n','lower':'_eligible_total','upper':'_eligible_total'}[stat]
                assert int(row['n'])==sum(v[denom] for v in valid)
                assert (int(row['eligible_repos']),int(row['eligible']),int(row['censored']))==(len(subset),sum(v['total'] for v in subset),sum(v['censored'] for v in subset))
            checks[name]+=1
    save('C.json',dict(groups=len(g),checks=checks))
    print(len(g),checks)

