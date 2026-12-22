"""Flatten locked evidence and compute descriptive factorial contrasts."""
from score import *

def summarize(out,verify):
    dev=read(out/'locked_dev.json')
    test=read(out/'locked_test.json')
    dm=read(out/'audit_dev.json')['marks']
    tm=read(out/'audit_test.json')['marks']
    bad={i for i in dev['bank'] if dm[i]['insert']['unseen'][0]!='pass'}
    dev_rows=read('stream_dev.json')
    test_rows=read('stream_test.json')
    timeline, pairlog, results, contrasts=[],[],[],[]
    metrics={}
    for arm in ARMS:
        p=dev['policies'][arm]
        q=test['policies'][arm]
        dev_d=decisions(dev_rows,p,dm,arm,bad)
        test_d=decisions(test_rows,q,tm,arm,bad)
        x,y,z=summary(dev_d),summary(test_d),bank_stats(arm,p,bad)
        metrics[arm]=dict(dev_first=x['first_strict'],dev_strict=x['strict'],test_first=y['first_strict'],
                      test_strict=y['strict'],test_retrieved=y['retrieved'],test_used=y['used'],
                      retained_errors=z['bad_retained'],bad_exposure=z['bad_exposure'])
        for i,(e,d) in enumerate(zip(p['events'],dev_d)):
            timeline.append(dict(arm=arm,step=i+1,id=e['id'],new=e.get('admitted',''),
                archived=' '.join(x['source'] for x in e['review'] if x['archived']),
                retained=d['active'],bad=d['bad_active'],bad_ids=' '.join(sorted(bad&set(e['active_after']))),
                selected=e['retrieved'] or '',accepted=d['accepted'],strict=d['strict']))
            for rec in e['pairs']:pairlog.append(dict(arm=arm,step=i+1,target=e['id'],**rec))
        for e,d in zip(q['events'],test_d):
            for v in e['ranked']:
                k=e['id']
                name=v['source']
                sel=name==e['retrieved']
                results.append(dict(arm=arm,id=k,source=name,reason=v['reason'],compatible=v['compatible'],
                              credit=round(v['credit'],5),selected=int(sel),
                              source_audit_failed=int(name in bad),
                              public=int(success(test['table'][k]['transfers'][name])),
                              strict=tm[k].get(name,{}).get('strict',0)))
    for j,letter in enumerate('CSF'):
        on=[a for a in ARMS if a!='none' and a[j]=='1']
        off=[a[:j]+'0'+a[j+1:] for a in on]
        contrasts.append(dict(factor=letter,**{k:statistics.mean(metrics[a][k]-metrics[b][k]
                       for a,b in zip(on,off)) for k in metrics['111']}))
    for name,rows in [('timeline',timeline),('counterfactual',pairlog),('retrieval',results),('factorial',contrasts)]:
        write_rows(out,name,rows,verify)
    print('Logged',len(timeline),'steps',len(pairlog),'pairs',len(results),'potential transfers')
if __name__=='__main__':summarize(Path('run'),'--verify' in sys.argv)
