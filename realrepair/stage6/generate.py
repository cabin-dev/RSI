"""Generate each local candidate once, independently of all memory conditions."""
import argparse, sys
from pathlib import Path
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent/'stage5'))
from engine import read,save,judge,ask,public,Model,tryedit

def generate(a):
    model=Model(a)
    out=a.out
    rows=read('stream_'+a.split+'.json')
    old=Model(argparse.Namespace(replay=True,out=Path('../stage5/run')))
    bank={}
    for index,r in enumerate(rows):
        task=public(r)
        err=judge(task,r['buggy'])
        assert err[0]=='fail' and 'timeout' not in err[0]
        use_old=a.split=='dev' and index<21 and not a.reinfer
        sender=old if use_old else model
        attempts={}
        for mode,tag in [('insert','feedback1'),('rewrite','rewrite1')]:
            prompt=ask(task,err,True,mode)
            raw=sender.run(task,tag,prompt)
            e=tryedit(task,raw,mode)
            if e['verdict'][0]=='timeout':raise TimeoutError(r['id'])
            attempts[mode]=e
        bank[r['id']]=dict(original=err,arena=attempts,cache='stage5' if use_old else 'stage6')
        print(r['id'],[x['verdict'][0] for x in attempts.values()],flush=True)
    return bank

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('split',choices=['dev','test'])
    p.add_argument('exe',nargs='?')
    p.add_argument('model',nargs='?')
    p.add_argument('--replay',action='store_true')
    p.add_argument('--reinfer',action='store_true')
    p.add_argument('--out',type=Path,default=Path('run'))
    a=p.parse_args()
    result=generate(a)
    f=a.out/('local_'+a.split+'.json')
    if a.replay:assert read(f)==result
    else:save(f,result)
