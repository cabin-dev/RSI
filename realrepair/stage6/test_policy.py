"""Mechanism tests, excluded from any repair score."""
import unittest,copy
from policy import *

class Contracts(unittest.TestCase):
    def setUp(self):
        self.d=read('run/locked_dev.json')
        self.rows={r['id']:r for r in read('stream_dev.json')}
        self.loc=read('run/local_dev.json')
        self.bank=self.d['bank']

    def test_roles_types_outcome_and_exception(self):
        equal=self.bank['util-2']
        self.assertTrue(compatible(equal,self.rows['probe-2']))
        self.assertFalse(compatible(equal,self.rows['probe-1']))
        self.assertFalse(compatible(self.bank['django-e1d673c3'],self.rows['probe-2']))
        self.assertFalse(compatible(self.bank['lib-1'],self.rows['probe-2']))
        self.assertNotEqual(kind(ast.parse('False',mode='eval').body),kind(ast.parse('0',mode='eval').body))
        bad=dict(self.rows['probe-2'],visible_code="self.assertEqual(normalize(x), '')")
        self.assertFalse(compatible(equal,bad))

    def test_project_exclusion(self):
        r=dict(self.rows['probe-2'],repo=self.bank['util-2']['repo'])
        self.assertFalse(applicable(self.bank['util-2'],r,self.loc['probe-2']))

    def test_credit_can_recover(self):
        state=new_state()
        e=dict(at=0,net=-1,exposures=1,active=True)
        state['entries']['util-2']=e
        r=self.rows['probe-2']
        k=r['id']
        loc=copy.deepcopy(self.loc[k])
        self.assertIsNone(choose(state,'110',r,loc,self.bank)[1])
        self.assertEqual(choose(state,'010',r,loc,self.bank)[1],'util-2')
        loc['arena']['insert']['verdict']=['fail','mechanism test']
        rec=advance(state,'110',1,r,loc,self.bank,self.d['table'],True)
        self.assertEqual(rec['pairs'][0]['delta'],1)
        self.assertEqual(e['net'],0)
        self.assertEqual(choose(state,'110',r,loc,self.bank)[1],'util-2')

    def test_retirement_happens_after_lag(self):
        k='lib-1'
        s=dict(entries={k:dict(at=10,active=True)},pending=[k])
        self.assertFalse(retire(s,self.d['table'],11,True))
        keep=copy.deepcopy(s)
        retire(s,self.d['table'],12,True)
        retire(keep,self.d['table'],12,False)
        self.assertEqual(active(s),[])
        self.assertEqual(active(keep),[k])

    def test_unseen_future_does_not_change_choices(self):
        stream=list(self.rows.values())[:12]
        small={k:v for k,v in self.bank.items() if k in {r['id'] for r in stream}}
        for a in ARMS:
            z=rollout(stream,self.loc,self.d['table'],small,a)
            self.assertEqual(z['events'],self.d['policies'][a]['events'][:12])

    def test_test_set_is_read_only(self):
        for a in ARMS:
            init=self.d['policies'][a]['state']
            copy0=copy.deepcopy(init)
            rollout(list(self.rows.values())[:4],self.loc,self.d['table'],self.bank,a,init)
            self.assertEqual(copy0,init)

if __name__=='__main__':
    unittest.main()
