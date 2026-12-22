import csv, unittest
from policy7 import context,review,accepts,read,OUT,old,sha,SIX,ARMS
from infer7 import public,engine

class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.z=read(OUT/'locked.json')
        self.m=self.z['bank']['lib-1']
        self.e=self.z['dev']['select']['state']['entries']['lib-1']

    def test_context(self):
        tests=["''","'  '","'a'","0","False","[]","user_input"]
        self.assertEqual([context(self.m,'self.assertEqual(f('+v+'), [])') for v in tests],
            ['str:empty','str:blank','str:text','int:0','bool','list:empty','?'])

    def test_feedback_and_veto(self):
        self.assertEqual(self.e['scope'],'only')
        self.assertTrue(accepts(self.e,'str:empty'))
        for k in ('str:blank','str:text','?','list:empty'):
            self.assertFalse(accepts(self.e,k))
        e=dict(seed='int:-',scope='all')
        review(e,self.m,['self.assertIs(f(-4), True)','self.assertIs(f(-2), False)'],
               ['fail','pass'],'select')
        self.assertFalse(e['active'])
        self.assertEqual(e['allow'],[])

    def test_delayed(self):
        v=self.z['dev']['select']
        for k,e in v['state']['entries'].items():
            t=e['at']+old.LAG
            reviews=[i for i,x in enumerate(v['events']) for item in x['review'] if item['source']==k]
            if t<len(v['events']):self.assertEqual(reviews,[t])
            else:self.assertIn(k,[r['source'] for r in v['drain']])

    def test_public_only(self):
        local=read(OUT/'local_test.json')
        for r,t in zip(read('data/tasks.json'),read('stream_test.json')):
            self.assertEqual(t,dict(public(r),repo=r['repo'],delay=[]))
            for tag,method in [('feedback1','insert'),('rewrite1','rewrite')]:
                raw=read(OUT/'calls'/(t['id']+'_'+tag+'.json'))
                self.assertEqual(raw['prompt'],engine.ask(public(r),local[t['id']]['original'],True,method))
                self.assertEqual(raw['model_sha256'],engine.EXPECTED)

    def test_separation(self):
        for repo,fold in self.z['folds'].items():
            for a in ARMS:
                for e in fold[a]:
                    for v in e['ranked']:
                        self.assertNotEqual(self.z['bank'][v['source']]['repo'].lower(),repo)
        self.assertEqual(sha(OUT/'locked.json'),read(OUT/'audit.json')['lock'])
        for name in ['dev','test']:
            self.assertEqual(sha(SIX/'run'/('locked_'+name+'.json')),
                             read(SIX/'run'/('audit_'+name+'.json'))['locked_sha'])

    def test_reuse_and_failure(self):
        scores=read(OUT/'audit.json')['marks']
        local=read(OUT/'local_test.json')
        for k in ['beets7','nanobot7']:
            self.assertEqual(self.z['new_table'][k]['transfers']['lib-1']['code'],
                             local[k]['arena']['insert']['code'])
        self.assertEqual(scores['beets7']['lib-1']['strict'],1)
        self.assertEqual(scores['nanobot7']['lib-1']['strict'],0)

    def test_budget(self):
        with open(OUT/'decisions.csv',encoding='utf8') as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),len(ARMS)*(23+23+6+4))
        self.assertTrue(all(1<=int(x['attempts'])<=2 for x in rows))
        for group in ('online','folds','previous','new'):
            answers=[{x['id'] for x in rows if x['group']==group and x['arm']==a and int(x['strict'])} for a in ARMS]
            self.assertTrue(all(ans==answers[0] for ans in answers))
