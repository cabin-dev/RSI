"""Data preparation only. The online policy has no dependency on this module."""
import ast,sys,json,argparse,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'stage5'))
from prepare import dataset, public, save, read, judge, sha

def load(f):
    return json.loads(Path(f).read_text(encoding='utf-8-sig'))

def split_rows(split):
    if split=='dev':
        start=os.getcwd()
        try:
            os.chdir(ROOT.parent/'stage5')
            rows=dataset('dev')+dataset('test')
        finally:
            os.chdir(start)
        assert len(rows)==21
        for r in rows:
            r['hidden_code']=r['hidden_test'].strip().splitlines()[1:]
            r['hidden_code']=[v.strip() for v in r['hidden_code']]
            assert len(r['hidden_code'])==r['n_hidden']
        rows+=load('../stage5/probe/probe5.json')
    else:
        rows=[]
        prior={r['repo'].lower() for r in split_rows('dev')}|{'jkoppel/quixbugs','ytdl-org/youtube-dl','rg3/youtube-dl'}
        for f in sorted(Path('data').glob('*.json')):
            rows.extend(load(f))
        rows.sort(key=lambda r:r['id'])
        assert all(r['repo'].lower() not in prior for r in rows)
    assert rows and len(rows)==len({r['id'] for r in rows})==len({(r['repo'].lower(),r['name']) for r in rows})
    assert len({r['fixed_commit'] for r in rows})==len(rows)
    for r in rows:
        r.setdefault('deps','none')
        checks=r['hidden_code']
        assert r['visible_code'] not in checks and len(checks)==len(set(checks))>=(6 if split=='dev' else 8)
        r['audit']=checks[2:] if split=='dev' else checks
        r['delay']=checks[:2] if split=='dev' else []
    return rows

def export(split):
    return [dict(public(r),repo=r['repo'],delay=r['delay']) for r in split_rows(split)]

def suite(r,lines):
    return dict(public(r),test='def test_checks(self):\n    '+'\n    '.join(lines))

def preflight(split):
    checks=[]
    for r in split_rows(split):
        a=judge(public(r),r['buggy'])
        b=judge(suite(r,[r['visible_code']]+r['hidden_code']),r['fixed'])
        assert a[0]=='fail' and b[0]=='pass',(r['id'],a,b)
        if split=='test':
            assert judge(suite(r,r['hidden_code'][:2]),r['buggy'])[0]=='pass',r['id']
        checks.append(dict(id=r['id'],repo=r['repo'],old=a,reference=b,delay=len(r['delay']),audit=len(r['audit'])))
    print(split,len(checks),'functions',len({v['repo'] for v in checks}),'projects',
          sum(v['delay'] for v in checks),'delayed',sum(v['audit'] for v in checks),'reserved')
    return checks

if __name__=='__main__':
    s=sys.argv[1]
    assert s in ('dev','test')
    rows=export(s)
    save('stream_'+s+'.json',rows)
    save('checks_'+s+'.json',preflight(s))
