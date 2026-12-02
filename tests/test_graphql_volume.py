import sqlite3
import unittest
from datetime import date,timedelta
from src.evaluation import Observation
from src.volume_scores import paired_mae, calibration, pinball, historical_cv
from scripts.collect_issue_timelines import setup, commit_page


class GraphVolumeTests(unittest.TestCase):
    def test_partial_response_retains_cursor(self):
        db=sqlite3.connect(':memory:')
        setup(db,True)
        with self.assertRaises(ValueError):
            commit_page(db,'numpy/numpy',24451,'',{'errors':[{'type':'RATE_LIMITED'}]})
        self.assertEqual(db.execute('select count(*) from page').fetchone()[0],0)
        self.assertEqual(db.execute("select count(*) from task where cursor='' and done=0").fetchone()[0],10)

    def test_inventory_keeps_old_open_or_reopened_issues(self):
        db=sqlite3.connect(':memory:')
        setup(db,False)
        nodes=[dict(id='i1',number=1,createdAt='2022-01-01T00:00:00Z'),dict(id='i2',number=2,createdAt='2025-01-01T00:00:00Z')]
        result={'data':{'repository':{'issues':dict(nodes=nodes,pageInfo=dict(hasNextPage=True,endCursor='c'))}}}
        commit_page(db,'numpy/numpy',0,'',result)
        self.assertEqual(db.execute("select n,done from task where repo='numpy/numpy' order by n").fetchall(),[(0,1),(1,0)])

    def test_scoring_denominators_and_censoring(self):
        rows=[(Observation(2,2),3),(Observation(1),3),(Observation(4),3),(Observation(4),None)]
        r=calibration(rows,.8)
        self.assertEqual((r['hit'],r['miss'],r['unknown'],r['no_finite_deadline']),(1,1,1,1))
        self.assertEqual((r['lower'],r['upper']),(1/3,2/3))
        self.assertEqual(paired_mae([(4,2,5),(4,None,3),(None,2,4)]),(1,2,1))
        self.assertAlmostEqual(pinball(5,3,.8),1.6)
        self.assertAlmostEqual(pinball(2,3,.8),.2)
        self.assertIsNone(pinball(None,3,.8))

    def test_cv_excludes_origin_and_missing_week(self):
        t=date(2024,1,1)
        weekly={t-timedelta(weeks=k):1 for k in range(1,9)}
        weekly[t]=100
        self.assertEqual(historical_cv(weekly,t),0)
        del weekly[t-timedelta(weeks=1)]
        self.assertIsNone(historical_cv(weekly,t))

class FirstCompletionTests(unittest.TestCase):
    def test_reopen_and_unknown_prior(self):
        from scripts.prepare_graphql_volume import classify
        def event(n,reason):
            return dict(__typename='ClosedEvent',id=str(n),createdAt=f'2024-01-0{n}T00:00:00Z',stateReason=reason,duplicateOf=None)
        seq=[event(1,'NOT_PLANNED'),event(2,'COMPLETED'),dict(__typename='ReopenedEvent',id='3',createdAt='2024-01-03T00:00:00Z'),event(4,'COMPLETED')]
        self.assertEqual([r[1:] for r in classify(seq)],[('2','candidate')])
        seq[0]['stateReason']=None
        self.assertEqual([r[2] for r in classify(seq)],['unknown_reason','uncertain_first'])

    def test_uncertified_week_is_blank(self):
        from scripts.prepare_graphql_volume import prepare
        from pathlib import Path
        import tempfile,csv
        db=sqlite3.connect(':memory:')
        setup(db,False)
        for repo, in db.execute('select repo from task').fetchall():
            commit_page(db,repo,0,'',{'data':{'repository':{'issues':{'nodes':[],
                        'pageInfo':{'hasNextPage':False,'endCursor':None}}}}})
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            prepare(db,{}, {('numpy/numpy',date(2024,1,1)):'missing',('numpy/numpy',date(2024,1,8)):'verified'},p)
            with (p/'weekly.csv').open() as f: rows=list(csv.DictReader(f))
            self.assertEqual([r['throughput'] for r in rows],['','0'])
