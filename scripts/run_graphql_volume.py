"""Offline implementation of the proposed GraphQL volume experiment."""
import argparse
import csv
import hashlib
import json
import os
from collections import defaultdict
from datetime import date,timedelta
from pathlib import Path
from statistics import fmean

from scripts.collect_issue_timelines import ROOT,CONTROLS
from scripts.prepare_graphql_volume import FIRST,STOP,LOCK,file_hash,locked_inputs
from src.forecast import forecast,PointForecast,past_weeks
from src.evaluation import Observation,observe_volume
from src.volume_scores import pinball,calibration,historical_cv,paired_mae

WEEK=timedelta(weeks=1)
ANCHOR=date(2023,7,3)
METHODS=('all','w4','w8','w12','w16','baseline')
LEVELS=(.5,.8,.9)


def load_weekly(folder):
    p=folder/'weekly.csv'
    manifest=json.loads((folder/'manifest.json').read_text())
    usable='verified'
    if manifest.get('population')=='observed-inventory-v1.1':
        lock=locked_inputs()
        if manifest.get('lock_sha256')!=file_hash(LOCK) or manifest.get('source_sha256')!=lock['backup_sha256']:
            raise ValueError('Observed-inventory provenance mismatch')
        usable='observed_inventory'
    elif manifest.get('population')!='completion-time-v1':
        raise ValueError('Rebuild weekly input using completion-time population')
    for filename in ('events.csv','weekly.csv','coverage-impact.json'):
        if hashlib.sha256((folder/filename).read_bytes()).hexdigest()!=manifest['files'][filename]:
            raise ValueError('Input checksum mismatch')
    series={repo:{} for repo in CONTROLS}
    seen=set()
    with p.open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            day=date.fromisoformat(r['monday'])
            repo=r['repo']
            if repo not in series or day.weekday() or not FIRST<=day<STOP or (repo,day) in seen:
                raise ValueError('Invalid calendar')
            seen.add((repo,day))
            if r['coverage']==usable:
                n=int(r['throughput'])
                if n<0 or n!=int(r['observed_candidates']):
                    raise ValueError('Invalid observed count')
                series[repo][day]=n
            elif r['throughput'] or r['coverage'] not in ('missing','uncertain','uncertain_event'):
                raise ValueError('Invalid missing cell')
    if len(seen)!=len(series)*((STOP-FIRST)//WEEK):
        raise ValueError('Incomplete coverage grid')
    return series


def pilot_selection(series):
    """Eligibility uses presence of certified weeks only, including zero weeks."""
    eligible={}
    for repo,weeks in sorted(series.items()):
        grid=[ANCHOR+j*4*WEEK for j in range(20)]
        eligible[repo]=[t for t in grid if all(t+k*WEEK in weeks for k in range(-26,26))]
    repo=min(eligible,key=lambda r:(-len(eligible[r]),r))
    dates=eligible[repo]
    if len(dates)<3:
        raise ValueError('Pilot requires three eligible origins in one repository')
    return repo,[dates[0],dates[(len(dates)-1)//2],dates[-1]]


def evaluate(series,repo,t,b,cfg):
    # Freeze the input available before the origin for all six forecasts.
    history={d:v for d,v in series[repo].items() if d<t}
    try:
        past_weeks(history,t,26)
    except ValueError:
        return [dict(repo=repo,origin=str(t),B=b,status='insufficient_history')]
    cv=historical_cv(history,t)
    cv_group='zero' if cv is None else 'low' if cv<.5 else 'mid' if cv<1 else 'high'
    recent=fmean(history[t-i*WEEK] for i in range(1,5))
    old=fmean(history[t-i*WEEK] for i in range(5,17))
    shift=('both_zero' if recent==0 else 'from_zero') if old==0 else (
        'up' if recent>=1.5*old else 'down' if recent<=.5*old else 'stable')
    rows=[]
    for method in METHODS:
        f=forecast({repo:history},repo,t,b,method,cfg)
        row=dict(repo=repo,origin=str(t),B=b,status='eligible',method=method,cv=cv,cv_group=cv_group,shift=shift)
        if isinstance(f,PointForecast):
            row['point']=f.weeks
        else:
            for q in (.1,*LEVELS):
                row[f'p{round(100*q)}']=f.quantile(q)
            row.update(point=row['p50'],beyond=f.beyond_horizon,zero_history=f.zero_history)
        rows.append(row)
    outcome=observe_volume(series[repo],t,b,min(26,(STOP-t)//WEEK))
    for row in rows:
        row.update(actual=outcome.completion_week,observed=outcome.observed_weeks)
    return rows


def summaries(rows):
    finite=defaultdict(set)
    groups=defaultdict(list)
    for r in rows:
        if r['status']=='eligible':
            if r['method']!='baseline' and r['actual'] is not None:
                for q in LEVELS:
                    if r[f'p{round(100*q)}'] is not None:
                        finite[r['repo'],r['origin'],r['B'],q].add(r['method'])
            for dimension,label in [('overall','all'),('year',r['origin'][:4]),('cv',r['cv_group']),('shift',r['shift'])]:
                groups[r['repo'],r['B'],dimension,label,r['method']].append(r)
            if (date.fromisoformat(r['origin'])-ANCHOR).days%196==0:
                groups[r['repo'],r['B'],'stability','28_weeks',r['method']].append(r)
    output=[]
    for (repo,b,dim,label,method),data in sorted(groups.items()):
        ref={r['origin']:r for r in groups[repo,b,dim,label,'all']}
        paired=[(r['actual'],r['point'],ref[r['origin']]['point']) for r in data]
        n,mae,reference=paired_mae(paired)
        row=dict(repo=repo,B=b,dimension=dim,stratum=label,method=method,total=len(data),
                 censored=sum(r['actual'] is None for r in data),nonfinite=sum(r['point'] is None for r in data),
                 paired_n=n,paired_mae=mae,paired_all_mae=reference)
        valid=[abs(r['actual']-r['point']) for r in data if None not in (r['actual'],r['point'])]
        row.update(mae=fmean(valid) if valid else None,mae_n=len(valid))
        if method!='baseline':
            widths=[r['p90']-r['p10'] for r in data if r['p90'] is not None and r['p10'] is not None]
            from statistics import median
            row.update(interval_n=len(widths),median_width=median(widths) if widths else None)
            for q in LEVELS:
                key=f'p{round(100*q)}'
                obs=[(Observation(r['observed'],r['actual']),r[key]) for r in data]
                score=calibration(obs,q)
                losses=[pinball(r['actual'],r[key],q) for r in data
                        if finite[repo,r['origin'],b,q]==set(METHODS)-{'baseline'}]
                score.update(censored_rate=row['censored']/len(data),eligible_total=len(data),
                             pinball=fmean(losses) if losses else None,pinball_n=len(losses),
                             calibration_gap=None if score['known_coverage'] is None else score['known_coverage']-q)
                common=[(r,ref[r['origin']]) for r in data if r[key] is not None and ref[r['origin']][key] is not None]
                known_pairs=[]
                from src.evaluation import score_deadline
                for a,baseline in common:
                    observation=Observation(a['observed'],a['actual'])
                    pair=(score_deadline(observation,a[key]),score_deadline(observation,baseline[key]))
                    if 'unknown' not in pair:
                        known_pairs.append(int(pair[0]=='hit')-int(pair[1]=='hit'))
                score.update(paired_known_n=len(known_pairs),coverage_delta_all=fmean(known_pairs) if known_pairs else None)
                row[key]=score
        output.append(row)
    return output


def write(path,obj):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
    os.replace(tmp,path)


def run(series,origins,cfg,out):
    out.mkdir(parents=True,exist_ok=True)
    signature=hashlib.sha256(json.dumps([cfg,[str(t) for t in origins],
        [(r,sorted((str(d),n) for d,n in s.items())) for r,s in sorted(series.items())],
        [hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/forecast.py',ROOT/'src/evaluation.py',ROOT/'src/volume_scores.py')]],sort_keys=True).encode()).hexdigest()
    plan=out/'plan.json'
    if plan.exists() and json.loads(plan.read_text())!=signature:
        raise ValueError('Existing output is for another input or runner')
    write(plan,signature)
    rows=[]
    for repo in sorted(series):
        for t in origins:
            path=out/f"{repo.replace('/','_')}-{t}.json"
            if not path.exists():
                block=[r for b in cfg['targets']['sizes'] for r in evaluate(series,repo,t,b,cfg)]
                write(path,dict(rows=block,sha256=hashlib.sha256(json.dumps(block,sort_keys=True).encode()).hexdigest()))
                with (out/'progress.log').open('a') as f: print(repo,t,file=f)
            chunk=json.loads(path.read_text())
            if hashlib.sha256(json.dumps(chunk['rows'],sort_keys=True).encode()).hexdigest()!=chunk['sha256']:
                raise ValueError('Corrupt checkpoint')
            rows.extend(chunk['rows'])
    report=summaries(rows)
    write(out/'metrics.json',report)
    macro=defaultdict(list)
    for r in report:
        for metric in ['mae','paired_mae','paired_all_mae','median_width']:
            if r.get(metric) is not None:
                macro[r['B'],r['dimension'],r['stratum'],r['method'],metric].append(r[metric])
        for q in ('p50','p80','p90'):
            for metric in ('known_coverage','lower','upper','pinball','calibration_gap'):
                v=r.get(q,{}).get(metric)
                if v is not None: macro[r['B'],r['dimension'],r['stratum'],r['method'],q+'_'+metric].append(v)
    write(out/'equal_repo.json',[dict(B=b,dimension=d,stratum=s,method=m,metric=k,value=fmean(v),repos=len(v))
                                 for (b,d,s,m,k),v in sorted(macro.items())])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=('validate','select-pilot','synthetic','pilot','full'))
    p.add_argument('--input',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--repo',choices=sorted(CONTROLS))
    p.add_argument('--origins',nargs='+',type=date.fromisoformat)
    p.add_argument('--approved-pilot',action='store_true',help='Only after human approval of repo, dates and data rules')
    args=p.parse_args()
    cfg=json.loads((ROOT/'config/experiment.json').read_text())
    if args.mode in ('validate','select-pilot'):
        if not args.input: p.error('--input required')
        series=load_weekly(args.input)
        if args.mode=='select-pilot':
            repo,dates=pilot_selection(series)
            print(json.dumps(dict(repo=repo,origins=list(map(str,dates)))))
        else:
            print({r:len(s) for r,s in series.items()})
        return
    grid=[ANCHOR+i*4*WEEK for i in range(20)]
    if args.mode=='full':
        from scripts.harness import Blocked,stage8_guard
        try:
            stage8_guard(args.input)
        except Blocked as exc:
            p.exit(2,f'BLOCKED: {exc}\n')
    if args.mode in ('pilot','full'):
        if not args.input or not args.out: p.error('--input and --out required')
        if args.mode=='pilot' and not args.approved_pilot:
            p.exit(2,'BLOCKED: pilot requires prior approval of rules, repo and origins\n')
        series=load_weekly(args.input)
        if args.mode=='pilot':
            repo,dates=pilot_selection(series)
            if (args.repo and args.repo!=repo) or (args.origins and args.origins!=dates):
                p.error('Manual selection disagrees with registered pilot rule')
            run({repo:series[repo]},dates,cfg,args.out)
        else:
            run(series,grid,cfg,args.out)
        return
    if args.input or not args.out: p.error('Synthetic run expects --out only')
    series={'synthetic':{FIRST+i*WEEK:i%6 for i in range(104)}}
    run(series,grid,cfg,args.out)


if __name__=='__main__':
    main()
