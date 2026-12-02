"""Step 9: summarize saved protocol 1.1 predictions without running forecasts."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import fmean
from uuid import uuid4

from scripts.harness import ROOT, read_json, sha, stage8_guard
from scripts.run_graphql_volume import ANCHOR, WEEK, METHODS, LEVELS, summaries
from src.evaluation import Observation, score_deadline


def export(path, rows):
    with path.open('x', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)


def main():
    approval = read_json(ROOT/'config/step8-graphql-1.1.json')
    weekly = ROOT/approval['input']
    stage8_guard(weekly)
    source = ROOT/'results/graphql-full'/weekly.name
    out = ROOT/'results/graphql-robustness'/uuid4().hex
    out.mkdir(parents=True)
    impact = read_json(weekly/'coverage-impact.json')
    inputs = {}
    rows = []
    blocks = {}
    origins = Counter()
    for repo in impact:
        for j in range(20):
            day = str(ANCHOR+j*4*WEEK)
            p = source/(repo.replace('/', '_')+'-'+day+'.json')
            block = read_json(p)
            data = block['rows']
            inputs[p.name] = sha(p)
            if hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()!=block['sha256']:
                raise ValueError(f'Corrupt checkpoint {p}')
            eligible = data[0]['status']=='eligible'
            expected = {(b,m) for b in (5,10,20) for m in (METHODS if eligible else (None,))}
            if (len(data)!=len(expected) or {(r['B'],r.get('method')) for r in data}!=expected or
                any((r['repo'],r['origin'],r['status'])!=(repo,day,'eligible' if eligible else 'insufficient_history') for r in data)):
                raise ValueError(f'Invalid checkpoint design {p}')
            origins[repo,'grid']+=1
            if j%7==0:
                origins[repo,'grid28']+=1
            if eligible:
                origins[repo,'eligible']+=1
                origins[repo,'eligible28']+=int(j%7==0)
                origins[repo,data[0]['cv_group']]+=1
                origins[repo,data[0]['shift']]+=1
                origins[repo,day[:4]]+=1
                for b in (5,10,20):
                    sample=[r for r in data if r['B']==b]
                    if len({(r['actual'],r['observed']) for r in sample})!=1 or any(
                        r['point'] is None or (r['method']!='baseline' and any(r[k] is None for k in ('p10','p50','p80','p90'))) for r in sample):
                        raise ValueError('Saved methods do not share the registered finite sample')
                    blocks[repo,day,b]=sample
            rows.extend(data)
    metrics=summaries(rows)
    saved=read_json(source/'metrics.json')
    if metrics!=saved:
        raise ValueError('Recomputed strata differ from Step 8')
    details=[]
    aggregate=defaultdict(list)
    for r in metrics:
        repo,b,dim,label,m=(r[k] for k in ('repo','B','dimension','stratum','method'))
        flat={k:v for k,v in r.items() if not isinstance(v,dict)}
        flat['mae_delta_all']=r['paired_mae']-r['paired_all_mae'] if r['paired_n'] else None
        for q in LEVELS if m!='baseline' else ():
            k=f'p{round(q*100)}'
            flat.update({k+'_'+name:v for name,v in r[k].items()})
            hits=[]
            for (repository,day,size),sample in blocks.items():
                if (repo,b)!=(repository,size):
                    continue
                s=sample[0]
                include={'overall':True,'stability':(date.fromisoformat(day)-ANCHOR).days%196==0,
                         'year':day[:4]==label,'cv':s['cv_group']==label,'shift':s['shift']==label}
                if not include[dim]:
                    continue
                obs=Observation(s['observed'],s['actual'])
                scores={v['method']:score_deadline(obs,v[k]) for v in sample if v['method']!='baseline'}
                if all(v in ('hit','miss') for v in scores.values()):
                    hits.append(scores[m]=='hit')
            flat[k+'_common_n']=len(hits)
            flat[k+'_common_coverage']=fmean(hits) if hits else None
        details.append(flat)
        aggregate[b,dim,label,m].append(flat)
    macro=[]
    for (b,dim,label,m),group in sorted(aggregate.items()):
        base=dict(B=b,dimension=dim,stratum=label,method=m)
        for measure,denom in [('paired_mae','paired_n'),('mae_delta_all','paired_n')]+(
                [('median_width','interval_n')]+[(f'p{q}_{metric}',f'p{q}_{n}') for q in (50,80,90)
                 for metric,n in [('pinball','pinball_n'),('common_coverage','common_n'),
                                  ('lower','eligible_total'),('upper','eligible_total')]] if m!='baseline' else []):
            valid=[x for x in group if x[measure] is not None]
            macro.append(dict(base,metric=measure,value=fmean(x[measure] for x in valid) if valid else None,
                              contributing_repos=len(valid),eligible_repos=len(group),n=sum(x[denom] for x in valid),
                              eligible=sum(x['total'] for x in group),censored=sum(x['censored'] for x in group)))
    export(out/'repo-strata.csv',details)
    export(out/'equal-repo.csv',macro)
    labels=sorted({k for _,k in origins}|{'high','zero','both_zero','from_zero','up','down','stable'})
    export(out/'origins.csv',[dict(repo=r,**{k:origins[r,k] for k in labels}) for r in sorted(impact)])
    with (weekly/'events.csv').open(encoding='utf-8-sig',newline='') as f:
        events=Counter((r['repo'],r['assignment_basis'],r['decision']) for r in csv.DictReader(f))
    export(out/'attribution.csv',[dict(repo=r,basis=b,decision=d,events=n) for (r,b,d),n in sorted(events.items())])
    report=dict(checkpoints=len(inputs),eligible_origins=len(blocks)//3,forecasts=sum(map(len,blocks.values())),
                censored=sum(x['actual'] is None for s in blocks.values() for x in s),matched_metric_groups=len(metrics),
                source=str(source),python=sys.version,script_sha256=sha(Path(__file__)),input_sha256=inputs,
                metrics_sha256=sha(source/'metrics.json'),weekly_manifest_sha256=sha(weekly/'manifest.json'),
                output_sha256={p.name:sha(p) for p in out.glob('*.csv')})
    (out/'verification.json').write_text(json.dumps(report,indent=2))
    print(out)


if __name__=='__main__':
    main()
