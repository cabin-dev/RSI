"""Post-selection evaluation. Audit inputs are read only here and during data preflight."""
from policy import *
from fixtures import split_rows, suite, sha
import csv, io, math, statistics

def audit(split,out,rows,lock,local):
    result={}
    refs={v['id']:v for v in split_rows(split)}
    assert list(refs)==[r['id'] for r in rows]
    for r in rows:
        k=r['id']
        answers=dict(local[k]['arena'],**lock['table'][k]['transfers'])
        h=refs[k]
        record={}
        for key,x in answers.items():
            if not success(x):continue
            # The independent audit excludes BOTH the visible test and the delayed tests.
            unseen=trial(suite(h,h['audit']),x['code'])
            delay=trial(suite(h,h['delay']),x['code']) if h['delay'] else None
            if k in lock['bank'] and key=='insert' and split=='dev':
                assert (delay[0]=='pass')==all(t[0]=='pass' for t in lock['table'][k]['delayed'])
            record[key]=dict(unseen=unseen,delay=delay,
                             strict=int(unseen[0]=='pass' and (not delay or delay[0]=='pass')))
        result[k]=record
    return result

def correct(audit,k,pick):
    return audit[k][pick]['strict'] if pick else 0

def decisions(rows,pol,marks,arm,bad):
    res=[]
    for r,e in zip(rows,pol['events']):
        k=r['id']
        assert k==e['id']
        m=e['retrieved']
        j=e['direct']['pick']
        pick=e['two']['pick']
        res.append(dict(id=k,repo=r['repo'],arm=arm,retrieved=m or '',first=e['steps'][0],
                accepted=pick or '',used=e['two']['used'],visible=int(bool(pick)),
                first_strict=correct(marks,k,j),strict=correct(marks,k,pick),
                reuse_strict=int(bool(m) and j==m and correct(marks,k,j)),
                wrong_retrieval=int(m in bad),pairs=len(e['pairs']),
                active=len(e['active_after']),bad_active=len(set(e['active_after'])&bad)))
    return res

def summary(dec):
    groups={r['repo'] for r in dec}
    sums={k:sum(d[k] for d in dec) for k in ('first_strict','visible','strict','used','pairs',
                                            'wrong_retrieval','reuse_strict')}
    macro=statistics.mean(statistics.mean(d['strict'] for d in dec if d['repo']==repo) for repo in sorted(groups))
    return dict(arm=dec[0]['arm'],n=len(dec),**sums,retrieved=sum(bool(v['retrieved']) for v in dec),
                solved_projects=len({r['repo'] for r in dec if r['strict']}),macro=round(macro,6))

def paired(all_dec,a):
    full=all_dec['111']
    other=all_dec[a]
    wins,losses=[],[]
    for r,s in zip(full,other):
        assert r['id']==s['id']
        if r['strict']>s['strict']:wins.append(r['id'])
        if r['strict']<s['strict']:losses.append(r['id'])
    w,l=len(wins),len(losses)
    n=w+l
    p=min(1.,2*sum(math.comb(n,j) for j in range(min(w,l)+1))/2**n)
    return dict(control=a,wins=w,losses=l,ties=len(full)-n,delta_pp=round(100*(w-l)/len(full),4),
                exact_two_sided=round(p,6),win_ids=' '.join(wins),loss_ids=' '.join(losses))

def bank_stats(arm,pol,bad):
    entries=pol['state']['entries']
    kept=set(active(pol['state']))
    removed=set(entries)-kept
    wrong=len(kept&bad)
    curve=[len(set(e['active_after'])&bad) for e in pol['events']]
    return dict(arm=arm,admitted=len(entries),retained=len(kept),bad_retained=wrong,
            good_retained=len(kept)-wrong,error_rate=round(wrong/len(kept),5) if kept else '',
            bad_exposure=sum(curve),max_bad=max(curve),archived=len(removed),
            wrong_archive=len(removed-bad),retired_ids=' '.join(sorted(removed)))

def write_rows(out,f,rows,verify):
    path=out/(f+'.csv')
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    if verify:assert path.read_text(encoding='utf8')==s.getvalue(),path
    else:path.write_bytes(s.getvalue().encode('utf8'))

def runscore(split,out,verify=False):
    rows=read('stream_'+split+'.json')
    local=read(out/('local_'+split+'.json'))
    f=out/('locked_'+split+'.json')
    h=sha(f)
    lock=read(f)
    marks=audit(split,out,rows,lock,local)
    assert h==sha(f)
    meta=dict(locked_sha=h,marks=marks)
    path=out/('audit_'+split+'.json')
    if verify:assert read(path)==meta
    else:save(path,meta)
    dev_marks=read(out/'audit_dev.json')['marks']
    bad={i for i in lock['bank'] if dev_marks[i]['insert']['unseen'][0]!='pass'}
    all_dec={a:decisions(rows,pol,marks,a,bad) for a,pol in lock['policies'].items()}
    sums=[summary(d) for d in all_dec.values()]
    write_rows(out,'decisions_'+split,[r for x in all_dec.values() for r in x],verify)
    write_rows(out,'summary_'+split,sums,verify)
    write_rows(out,'paired_'+split,[paired(all_dec,a) for a in ARMS if a!='111'],verify)
    if split=='dev':
        stats=[bank_stats(a,p,bad) for a,p in lock['policies'].items()]
        write_rows(out,'memory',stats,verify)
        print('Sources failing independent audit:',sorted(bad))
    print(split,'arm first public strict retrieved reused')
    for r in sums:print(*(r[k] for k in ('arm','first_strict','visible','strict','retrieved','reuse_strict')))
    return bad

def sensitivity(out,verify=False):
    rows=read('stream_dev.json')
    local=read(out/'local_dev.json')
    frozen=read(out/'locked_dev.json')
    marks=read(out/'audit_dev.json')['marks']
    bad={i for i in frozen['bank'] if marks[i]['insert']['unseen'][0]!='pass'}
    holdout=read('stream_test.json')
    test=read(out/'locked_test.json')
    tlocal=read(out/'local_test.json')
    tmarks=read(out/'audit_test.json')['marks']
    records=[]
    for seed in range(30):
        stream=rows[:]
        random.Random(seed).shuffle(stream)
        for a in ARMS:
            z=rollout(stream,local,frozen['table'],frozen['bank'],a)
            d=summary(decisions(stream,z,marks,a,bad))
            y=rollout(holdout,tlocal,test['table'],test['bank'],a,z['state'])
            u=summary(decisions(holdout,y,tmarks,a,bad))
            records.append(dict(seed=seed,arm=a,dev_strict=d['strict'],dev_first=d['first_strict'],
              dev_bad_exposure=bank_stats(a,z,bad)['bad_exposure'],test_first=u['first_strict'],
              test_strict=u['strict'],test_retrieval=u['retrieved'],test_reuse=u['reuse_strict']))
    write_rows(out,'order_runs',records,verify)
    stats=[]
    for a in ARMS:
        s=[x for x in records if x['arm']==a]
        stats.append(dict(arm=a,**{k+'_'+name:round(fn(v[k] for v in s),4) for k in list(s[0])[2:]
                              for name,fn in [('avg',statistics.mean),('min',min),('max',max)]}))
    write_rows(out,'order_summary',stats,verify)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('split',choices=['dev','test','order'])
    p.add_argument('--out',type=Path,default=Path('run'))
    p.add_argument('--verify',action='store_true')
    a=p.parse_args()
    if a.split=='order':sensitivity(a.out,a.verify)
    else:runscore(a.split,a.out,a.verify)
