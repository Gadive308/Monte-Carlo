"""Offline tests of batch plumbing; synthetic API responses are NOT live API tests."""
import json
import sqlite3
import unittest

from scripts.collect_issue_timelines_batch import accept, build_query, initialize, next_tasks

def response(repo, issues):
    return {'data':{'rateLimit':{'cost':1,'remaining':4999,'resetAt':'2026-11-25T00:00:00Z'},
                    'repository':{'id':repo,**issues}}}

def issue(n, cursor=None):
    return {'id':f'I{n}','number':n,'createdAt':'2023-01-01T00:00:00Z',
            'timelineItems':{'nodes':[] if not cursor else [{'id':'e','createdAt':'2024-01-01T00:00:00Z','__typename':'ReopenedEvent'}],
                             'pageInfo':{'hasNextPage':bool(cursor),'endCursor':cursor}}}

class BatchTest(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        initialize(self.db,True)
        self.repo='pandas-dev/pandas'
    def tearDown(self):
        self.db.close()
    def test_query_aliases_and_cursors(self):
        query, variables=build_query(self.repo,[(56728,''),(56676,'abc')])
        self.assertIn('i0:issue(number:$n0)',query)
        self.assertIn('i1:issue(number:$n1)',query)
        self.assertIn('after:$a1',query)
        self.assertIsNone(variables['a0'])
        self.assertEqual(variables['a1'],'abc')
    def test_commit_batch_and_resume(self):
        tasks=[(56728,''),(56676,'')]
        q,v=build_query(self.repo,tasks)
        accept(self.db,self.repo,tasks,q,v,response('R',{'i0':issue(56728,'next'),'i1':issue(56676)}))
        self.assertEqual(self.db.execute('SELECT n,cursor,done FROM task WHERE repo=? AND n IN (56728,56676) ORDER BY n',(self.repo,)).fetchall(),[(56676,'',1),(56728,'next',0)])
        q,v=build_query(self.repo,[(56728,'next')])
        accept(self.db,self.repo,[(56728,'next')],q,v,response('R',{'i0':issue(56728)}))
        self.assertEqual(self.db.execute('SELECT count(*) FROM page').fetchone()[0],3)
        self.assertEqual(self.db.execute('SELECT count(*) FROM batch_response').fetchone()[0],2)
        self.assertEqual(self.db.execute('SELECT count(*) FROM batch_link').fetchone()[0],3)
        self.assertTrue(all('batch_provenance' in json.loads(r[0]) for r in self.db.execute('SELECT payload FROM page')))
    def test_invalid_later_page_rolls_back_whole_batch(self):
        tasks=[(56728,''),(56676,'')]
        query,variables=build_query(self.repo,tasks)
        bad=issue(56676,'')
        bad['timelineItems']['pageInfo']['hasNextPage']=True
        with self.assertRaises(ValueError):
            accept(self.db,self.repo,tasks,query,variables,response('R',{'i0':issue(56728),'i1':bad}))
        for table in ('page','batch_response','batch_link'):
            self.assertEqual(self.db.execute(f'SELECT count(*) FROM {table}').fetchone()[0],0)
        self.assertEqual(self.db.execute('SELECT sum(done) FROM task').fetchone()[0],0)
        accept(self.db,self.repo,tasks,query,variables,response('R',{'i0':issue(56728),'i1':issue(56676)}))
        self.assertEqual(self.db.execute('SELECT sum(done) FROM task').fetchone()[0],2)

    def test_small_first_page_keeps_full_fields_and_continuation(self):
        tasks=[(56728,''),(56676,'saved')]
        original,v=build_query(self.repo,tasks)
        compact,v2=build_query(self.repo,tasks,10)
        self.assertEqual(v,v2)
        self.assertEqual(compact.replace('first:10,','first:100,'),original)
        self.assertIn('first:100,after:$a1',compact)
        self.assertEqual(build_query(self.repo,[(0,'saved')],10),build_query(self.repo,[(0,'saved')]))

    def test_missing_issue_no_progress(self):
        tasks=[(56728,''),(56676,'')]
        q,v=build_query(self.repo,tasks)
        with self.assertRaises(ValueError):
            accept(self.db,self.repo,tasks,q,v,response('R',{'i0':issue(56728),'i1':None}))
        self.assertEqual(self.db.execute('SELECT count(*) FROM page').fetchone()[0],0)
    def test_graphql_error_no_progress(self):
        with self.assertRaises(ValueError):
            accept(self.db,self.repo,[(56728,'')],'query',{}, {'errors':[{'message':'test'}]})
        self.assertEqual(self.db.execute('SELECT count(*) FROM page').fetchone()[0],0)
    def test_discovery_first(self):
        db=sqlite3.connect(':memory:')
        initialize(db,False)
        repo,tasks=next_tasks(db,10,True)
        self.assertEqual(tasks,[(0,'')])
        q,v=build_query(repo,tasks)
        accept(db,repo,tasks,q,v,response('R',{'issues':{'nodes':[{'id':'I1','number':1,'createdAt':'2023-01-01T00:00:00Z'},{'id':'I2','number':2,'createdAt':'2025-01-01T00:00:00Z'}],'pageInfo':{'hasNextPage':False,'endCursor':None}}}))
        self.assertEqual(db.execute('SELECT n FROM task WHERE repo=? ORDER BY n',(repo,)).fetchall(),[(0,),(1,)])
        self.assertEqual(next_tasks(db,10,True)[1],[(0,'')])
        db.close()

if __name__=='__main__':
    unittest.main()
