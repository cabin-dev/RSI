"""Use stage five prompts and stage six cache format."""
from pathlib import Path
import sys,argparse
import worker7
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'stage6'))
import policy as old, generate, engine
from engine import save,read,public,sha
old.judge=generate.judge=engine.judge=worker7.run

def check(r,code,tests):
    t=public(r)
    t['test']='def test_group(self):\n    '+'\n    '.join(tests)
    return old.trial(t,code)

def prepare(replay=False):
    rows=read('data/tasks.json')
    stream=[]
    for r in rows:
        assert old.trial(public(r),r['buggy'])[0]=='fail'
        v=check(r,r['fixed'],[r['visible_code']]+r['hidden_code'])
        assert v[0]=='pass',(r['id'],v)
        stream.append(dict(public(r),repo=r['repo'],delay=[]))
    if replay: assert stream==read('stream_test.json')
    else: save('stream_test.json',stream)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('exe',nargs='?')
    p.add_argument('model',nargs='?')
    p.add_argument('--replay',action='store_true')
    a=p.parse_args()
    a.split='test'
    a.reinfer=True
    a.out=Path('run')
    prepare(a.replay)
    z=generate.generate(a)
    for x in z.values(): x['cache']='stage7'
    f=a.out/'local_test.json'
    if a.replay: assert read(f)==z
    else: save(f,z)
