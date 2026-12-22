"""Post-hoc checks. Does not change prompts, policy, selection, or frozen scores."""
from score import *

EXTRA={
'lib6-1':["self.assertEqual(is_url('HTtPs://a/b'), True)",
          "self.assertEqual(is_url('https:'), False)",
          "self.assertEqual(is_url('HTTP'), False)",
          "self.assertEqual(is_url('file:///X'), True)"],
'lib6-2':["self.assertEqual(cut_suffix('word\\n',''), 'word\\n')",
          "self.assertEqual(cut_suffix('a.b.b','.b'), 'a.b')",
          "self.assertEqual(cut_suffix('AZ','az'), 'AZ')",
          "self.assertEqual(cut_suffix('1234','234'), '1')"],
'list6-1':["self.assertEqual(list(split_before(iter([]), bool, 0)), [])",
           "self.assertEqual(list(split_before((x for x in []), bool, 0)), [])",
           "self.assertEqual(list(split_before(iter([0,1]), bool, 0)), [[0,1]])",
           "self.assertEqual(list(split_before(iter([1,1]), bool)), [[1],[1]])"],
'num6-1':["self.assertEqual(dumps(-1), '-1')",
          "self.assertEqual(dumps(46656), '1000')",
          "self.assertEqual(dumps(-1296), '-100')",
          "self.assertRaises(TypeError, dumps, None)"],
'text6-1':["self.assertEqual(camelcase('__init__'), 'Init')",
           "self.assertEqual(camelcase('ETAG____value'), 'EtagValue')",
           "self.assertEqual(camelcase('abc_DEF', False), 'abcDef')",
           "self.assertEqual(camelcase('aB_123_AB'), 'Ab123Ab')"],
'text6-2':["self.assertEqual(get_group('release.mkv'), '')",
           "self.assertEqual(get_group('chapter 12'), '')",
           "self.assertEqual(get_group(' [ABC] release '), 'ABC')",
           "self.assertEqual(get_group('v1 [x] [y]'), 'x')"]
}

def stress(out):
    locked=read(out/'locked_test.json')
    audit=read(out/'audit_test.json')['marks']
    local=read(out/'local_test.json')
    events=[]
    for i,r in enumerate(split_rows('test')):
        k=r['id']
        tests=EXTRA[k]
        assert len(set(tests))==4 and not set(tests)&set([r['visible_code']]+r['hidden_code'])
        assert trial(suite(r,tests),r['fixed'])[0]=='pass'
        results={}
        options=dict(local[k]['arena'],**locked['table'][k]['transfers'])
        for a,pol in locked['policies'].items():
            rec=pol['events'][i]
            assert rec['id']==k
            pick=rec['two']['pick']
            base=correct(audit,k,pick)
            if base and pick not in results:
                results[pick]=[trial(suite(r,[s]),options[pick]['code']) for s in tests]
            passed=int(base and all(t[0]=='pass' for t in results[pick]))
            events.append(dict(id=k,arm=a,pick=pick,primary=base,extended=passed,
                               extra_checks=results.get(pick) if base else None))
    for a in ARMS:print(a,sum(r['extended'] for r in events if r['arm']==a))
    return dict(checks=EXTRA,decisions=events)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--verify',action='store_true')
    a=p.parse_args()
    out=Path('run')
    log=stress(out)
    if a.verify:assert read(out/'stress.json')==log
    else:save(out/'stress.json',log)
