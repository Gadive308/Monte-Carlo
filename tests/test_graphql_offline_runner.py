import csv
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.collect_issue_timelines import CONTROLS, setup,commit_page
from scripts.prepare_graphql_volume import prepare, validate_pages,FIRST
from scripts.run_graphql_volume import ROOT,ANCHOR,STOP,WEEK,evaluate,run


class OfflineVolume(unittest.TestCase):
    def test_locked_retrospective_adapter(self):
        from scripts.diagnose_graphql_coverage import diagnose
        from scripts.prepare_graphql_volume import file_hash, locked_inputs, prepare_observed
        from scripts.run_graphql_volume import load_weekly
        lock=locked_inputs()
        current,previous=list(CONTROLS)[:2]
        def event(kind,day,**fields):
            return dict(__typename=kind,id=kind+day,createdAt=day+'T00:00:00Z',**fields)
        def close(day,reason='COMPLETED'):
            return event('ClosedEvent',day,stateReason=reason,duplicateOf=None)
        def move(day,source):
            return event('TransferredEvent',day,fromRepository={'nameWithOwner':source})
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'fixture.sqlite'
            db=sqlite3.connect(source)
            db.execute('create table task(repo,n)')
            db.execute('create table page(repo,n,cursor,payload)')
            db.executemany('insert into task values (?,0)',[(r,) for r in CONTROLS])
            histories=[
                [close('2023-01-03'),move('2024-02-01',previous)],
                [close('2023-01-04'),event('ReopenedEvent','2023-01-05'),close('2023-01-06')],
                [close('2022-12-31'),close('2023-01-06')],
                [close('2023-01-10',None)],
                [close('2023-01-17'),move('2023-01-17',previous)],
                [close('2023-01-24'),move('2024-01-01','external/repo')],
            ]
            for i,nodes in enumerate(histories,1):
                issue=dict(id=str(i),timelineItems=dict(nodes=nodes))
                db.execute('insert into page values (?,?,?,?)',(current,i,'',json.dumps(dict(data=dict(repository=dict(issue=issue))))))
            db.commit()
            db.close()
            with self.assertRaisesRegex(ValueError,'sealed'):
                prepare_observed(source)
            prior=diagnose(source)
            (root/'prior.json').write_text(json.dumps(prior))
            fixture=dict(lock,conditional_replay='prior.json',backup_sha256=file_hash(source))
            with patch('scripts.prepare_graphql_volume.ROOT',root), patch('scripts.prepare_graphql_volume.locked_inputs',return_value=fixture):
                folder=prepare_observed(source)
            with patch('scripts.run_graphql_volume.locked_inputs',return_value=fixture):
                series=load_weekly(folder)
            self.assertEqual(series[current][FIRST],1)
            self.assertEqual(series[previous][FIRST],1)
            self.assertNotIn(FIRST+WEEK,series[current])
            self.assertEqual(series[previous][FIRST+WEEK],0)
            self.assertTrue(all(FIRST+2*WEEK not in weeks for weeks in series.values()))
            self.assertTrue(all(weeks[FIRST+3*WEEK]==0 for weeks in series.values()))
            with self.assertRaisesRegex(ValueError,'provenance'):
                load_weekly(folder)

    def setUp(self):
        self.cfg=json.loads((ROOT/'config/experiment.json').read_text())
        self.cfg['simulation']['iterations']=30

    def test_temporal_isolation_boundary_and_resume(self):
        series={'fixture':{FIRST+i*WEEK:i%3 for i in range(104)}}
        earlier=evaluate(series,'fixture',ANCHOR,5,self.cfg)
        series['fixture'][ANCHOR]=100
        later=evaluate(series,'fixture',ANCHOR,5,self.cfg)
        for a,b in zip(earlier,later):
            self.assertEqual({k:v for k,v in a.items() if k not in ('actual','observed')},
                             {k:v for k,v in b.items() if k not in ('actual','observed')})
            self.assertEqual(b['actual'],1)
        series['fixture'][STOP]=1000
        for i in (1,2): series['fixture'][STOP-i*WEEK]=0
        for row in evaluate(series,'fixture',STOP-2*WEEK,5,self.cfg):
            self.assertEqual((row['observed'],row['actual']),(2,None))
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/s for s in ('one','two')]
            for out in paths+[paths[0]]: run(series,[ANCHOR],self.cfg,out)
            for name in ('metrics.json','equal_repo.json','fixture-2023-07-03.json'):
                self.assertEqual((paths[0]/name).read_bytes(),(paths[1]/name).read_bytes())
            self.assertEqual(len((paths[0]/'progress.log').read_text().splitlines()),1)

    def test_transferred_id_and_broken_pagination(self):
        repo,next_repo=list(CONTROLS)[:2]
        db=sqlite3.connect(':memory:')
        setup(db,False)
        issue=dict(id='stable',number=1,createdAt='2020-01-02T00:00:00Z')
        def connection(nodes,end=None):
            return dict(nodes=nodes,pageInfo=dict(hasNextPage=bool(end),endCursor=end))
        for r in CONTROLS:
            commit_page(db,r,0,'',dict(data=dict(repository=dict(issues=connection([issue] if r==repo else [])))))
        transfer=dict(id='move',createdAt='2023-01-03T00:00:00Z',__typename='TransferredEvent',fromRepository={'nameWithOwner':repo})
        closed=dict(id='c',createdAt='2023-01-04T00:00:00Z',__typename='ClosedEvent',duplicateOf=None,stateReason='COMPLETED')
        for cursor,conn in [('',connection([transfer],'more')),('more',connection([closed]))]:
            commit_page(db,repo,1,cursor,dict(data=dict(repository=dict(issue=dict(issue,timelineItems=conn)))))
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            prepare(db,{'c':(next_repo,'stable',closed['createdAt'])},{(r,FIRST):'verified' for r in (repo,next_repo)},out)
            with (out/'weekly.csv').open() as f:
                self.assertEqual({r['repo']:r['throughput'] for r in csv.DictReader(f)},{repo:'0',next_repo:'1'})
            qa={(r,FIRST):'verified' for r in CONTROLS}
            prepare(db,{},qa,out,{('stable',closed['createdAt']):{repo,next_repo}})
            impact=json.loads((out/'coverage-impact.json').read_text())
            self.assertEqual(sum(r['recovered'] for r in impact.values()),4)
            self.assertEqual(impact[repo]['usable_scoped'],0)
            prepare(db,{},qa,out)
            impact=json.loads((out/'coverage-impact.json').read_text())
            self.assertFalse(any(r['usable_scoped'] for r in impact.values()))
            db.execute("delete from page where cursor='more'")
            with self.assertRaises(ValueError):validate_pages(db)

    def test_complete_synthetic_grid_and_validation(self):
        from scripts.run_graphql_volume import load_weekly
        from scripts.prepare_graphql_volume import prepare
        from unittest.mock import patch
        import runpy,sys
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            snapshot=root/'snapshot.sqlite'
            db=sqlite3.connect(snapshot)
            setup(db,False)
            for repo in CONTROLS:
                commit_page(db,repo,0,'',dict(data=dict(repository=dict(issues=dict(nodes=[],
                    pageInfo=dict(hasNextPage=False,endCursor=None))))))
            db.close()
            a=root/'anchors.csv'; a.write_text('event_id,repo,issue_id,utc,evidence\n')
            q=root/'quality.csv'; q.write_text('repo,monday,status,evidence\nnumpy/numpy,2023-01-02,verified,fixture\n')
            args=['prepare',str(snapshot),'--anchors',str(a),'--quality',str(q)]
            with patch('scripts.collect_issue_timelines.ROOT',root),patch.object(sys,'argv',args):
                runpy.run_module('scripts.prepare_graphql_volume',run_name='__main__')
            folder=next((root/'results/graphql-weekly').iterdir())
            data=load_weekly(folder)
            self.assertEqual(data['numpy/numpy'],{FIRST:0})
            self.assertFalse(data['scipy/scipy'])
            with (folder/'weekly.csv').open('a') as f: f.write('tampered')
            with self.assertRaisesRegex(ValueError,'checksum'):
                load_weekly(folder)

    def test_first_completion_before_window_not_recounted(self):
        from scripts.prepare_graphql_volume import classify
        old=dict(id='1',createdAt='2022-12-30T23:59:59Z',__typename='ClosedEvent',stateReason='COMPLETED',duplicateOf=None)
        late=dict(old,id='2',createdAt='2023-05-01T00:00:00Z')
        self.assertEqual([r[1] for r in classify([late,old])],['1'])

    def test_pinball_uses_identical_origins_per_quantile(self):
        from scripts.run_graphql_volume import summaries
        series={'r':{FIRST+i*WEEK:3 for i in range(104)}}
        rows=[r for i in range(3) for r in evaluate(series,'r',ANCHOR+i*4*WEEK,5,self.cfg)]
        for r in rows:
            if r['origin']==str(ANCHOR) and r['method']=='w4':
                r['p80']=None
            if r['origin']==str(ANCHOR+8*WEEK):
                r['actual']=None
        for r in summaries(rows):
            if r['method']!='baseline' and r['dimension']=='overall':
                self.assertEqual((r['p80']['pinball_n'],r['p90']['pinball_n']),(1,2))
                self.assertEqual(r['p80']['censored_rate'],1/3)

    def test_pilot_uses_calendar_only(self):
        from scripts.run_graphql_volume import pilot_selection
        weeks={FIRST+i*WEEK:0 for i in range(104)}
        repo,dates=pilot_selection({'z':weeks,'a':dict.fromkeys(weeks,999)})
        self.assertEqual(repo,'a')
        self.assertEqual(dates,[ANCHOR,ANCHOR+24*WEEK,ANCHOR+52*WEEK])
        with self.assertRaises(ValueError):
            pilot_selection({'z':{}})
