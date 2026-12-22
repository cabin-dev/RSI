"""Run in realrepair/stage6 on CPython 3.10 without -O."""
from score import *
from fixtures import preflight,export
from generate import generate
from delay_study import study

FROZEN='a716054ac9b61b747254bf830b1339b102302258bd5e34464bd8f56b186fb28a'

def check_file(f,digest):
    assert sha(f)==digest,f
    for p,h in read(f).items():assert sha(p)==h,p

def verify_split(split,out,replay=False):
    rows=read('stream_'+split+'.json')
    assert rows==export(split)
    assert all(len(r['delay'])==(2 if split=='dev' else 0) for r in rows)
    assert len({(r['repo'],r['name']) for r in rows})==len(rows)
    z=read(out/('locked_'+split+'.json'))
    ab=read(out/('audit_'+split+'.json'))
    assert ab['locked_sha']==sha(out/('locked_'+split+'.json'))
    local=read(out/('local_'+split+'.json'))
    assert len(local)==len(rows)
    assert set(z['policies'])==set(ARMS)
    for i,r in enumerate(rows):
        k=r['id']
        info=local[k]
        assert info['original'][0]=='fail'
        old=split=='dev' and i<21
        folder=Path('../stage5/run') if old else out
        assert info['cache']==('stage5' if old else 'stage6')
        assert public(r).keys()=={'id','name','prompt','deps','buggy','visible_code','test'}
        from engine import ask,EXPECTED,attempt
        for method,tag in [('insert','feedback1'),('rewrite','rewrite1')]:
            record=read(folder/'calls'/(k+'_'+tag+'.json'))
            assert record['prompt']==ask(public(r),info['original'],True,method)
            assert record['model_sha256']==EXPECTED and record['limit']==340
            e=info['arena'][method]
            if e['rule']:
                assert attempt(r,record['raw'],method)==(e['rule'],e['code'])
        for key,t in z['table'][k]['transfers'].items():
            m=z['bank'][key]
            assert applicable(m,r,info)
            assert t['code']==bind(m,r) and compatible(m,r)==t['semantic']
    final=read(out/'locked_dev.json')
    assert final['bank']==z['bank']
    scores={}
    errors={k for k,x in read(out/'audit_dev.json')['marks'].items() if k in z['bank'] and x['insert']['unseen'][0]!='pass'}
    for a in ARMS:
        init=final['policies'][a]['state'] if split=='test' else None
        pol=rollout(rows,local,z['table'],z['bank'],a,init)
        assert pol==z['policies'][a],a
        scores[a]=decisions(rows,pol,ab['marks'],a,errors)
        assert all(v['used'] in (1,2) for v in scores[a])
        if split=='test':assert pol['state']==init
    write_rows(out,'decisions_'+split,[r for vv in scores.values() for r in vv],True)
    write_rows(out,'summary_'+split,[summary(v) for v in scores.values()],True)
    write_rows(out,'paired_'+split,[paired(scores,a) for a in ARMS if a!='111'],True)
    if split=='dev':
        write_rows(out,'memory',[bank_stats(a,p,errors) for a,p in z['policies'].items()],True)
    if replay:
        assert preflight(split)==read('checks_'+split+'.json')
        assert generate(argparse.Namespace(replay=True,out=out,split=split,reinfer=False))==local
        assert compute(split,out)==z
        runscore(split,out,True)
        if split=='dev':study(out,True)
    print('Verified',split,len(rows),'tasks',len(rows)*len(ARMS),'decisions',flush=True)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O')
    p=argparse.ArgumentParser()
    p.add_argument('--replay',action='store_true')
    p.add_argument('--part',choices=['dev','test','all'],default='all')
    a=p.parse_args()
    check_file('frozen.json',FROZEN)
    out=Path('run')
    if a.part!='test':verify_split('dev',out,a.replay)
    if a.part!='dev':
        check_file('test_lock.json',Path('test_lock.sha256').read_text().strip())
        verify_split('test',out,a.replay)
        assert len(list((out/'calls').glob('*.json')))==4+2*len(read('stream_test.json'))
        sensitivity(out,True)
        print('Verified order analysis: 30 orders x 9 conditions.')
