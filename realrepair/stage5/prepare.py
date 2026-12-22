"""Normalize snapshots and check old and official behavior independently of the agent."""
from engine import *
import os
from agent3 import visible
sys.path.insert(0,str(HERE.parent/'stage4'))
from frozen4 import tasks as previous
from collections import Counter

def dataset(split):
    if split=='dev':
        here=os.getcwd()
        try:
            os.chdir(HERE.parent/'stage4')
            rows=previous()
        finally:
            os.chdir(here)
        for r in rows:
            r['visible_code']=visible(r)
        return rows
    rows=[]
    for f in sorted(Path('data').glob('*.json')):
        for r in __import__('json').loads(f.read_text(encoding='utf-8-sig')):
            r.setdefault('deps','none')
            checks=r['hidden_code']
            r['hidden_test']='def test_hidden(self):\n    '+'\n    '.join(checks)
            r['n_hidden']=len(checks)
            assert len(set(checks))==len(checks)>=6 and r['visible_code'] not in checks
            rows.append(r)
    return sorted(rows,key=lambda r:r['id'])

def hidden(r):
    return dict(public(r),test=r['hidden_test'])

def check_data(split):
    rows=dataset(split)
    if split=='test':
        prev={r['repo'].lower() for r in dataset('dev')}|{'ytdl-org/youtube-dl','rg3/youtube-dl','jkoppel/quixbugs'}
        assert not prev & {r['repo'].lower() for r in rows}
    assert rows and len(rows)==len({r['id'] for r in rows})==len({r['fixed_commit'] for r in rows})
    checks=[]
    for r in rows:
        assert all(re.fullmatch('[a-fA-F0-9]{40}',r[k]) for k in ('fixed_commit','buggy_commit'))
        old=judge(public(r),r['buggy'])
        control=judge(public(r),r['fixed'])
        reference=judge(hidden(r),r['fixed'])
        assert old[0]=='fail' and control[0]==reference[0]=='pass',(r['id'],old,control,reference)
        checks.append(dict(id=r['id'],repo=r['repo'],old=old,reference=control,reference_hidden=reference,
                           held_out=r['n_hidden']))
    print(split,len(rows),'tasks',len(set(r['repo'] for r in rows)),'projects',sum(r['n_hidden'] for r in rows),'held-out assertions.')
    return checks

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('split',choices=['dev','test'])
    a=p.parse_args()
    checks=check_data(a.split)
    save('public_'+a.split+'.json',[public(r) for r in dataset(a.split)])
    save('preflight_'+a.split+'.json',checks)
