"""Read locked decisions first. No evaluation output flows into policy7."""
import sys, os, itertools, statistics
from policy7 import OUT, SIX, ARMS, read, save, old, sha, accepts, context, review
from infer7 import check
from fixtures import split_rows
from score import write_rows

def source_audit(dev,z):
    """Measure a retrieval permission per source query, not correctness of whole functions."""
    rows=[]
    for r in dev:
        k=r['id']
        if k not in z['bank']:continue
        m=z['bank'][k]
        for phase in ('delay','audit'):
            for test in r[phase]:
                v=check(r,old.bind(m,r),[test])
                key=context(m,test)
                record=dict(id=k,phase=phase,test=test,context=key,passed=int(v[0]=='pass'))
                for a in ARMS:
                    e=z['dev'][a]['state']['entries'].get(k)
                    record[a]=int(bool(e) and accepts(e,key))
                rows.append(record)
    # Exhaust all pairs of feedback examples for each rule independently.
    sensitivity=[]
    for k,m in z['bank'].items():
        full=[r for r in rows if r['id']==k]
        for i,j in itertools.combinations(range(len(full)),2):
            for a in ('keep','global','block','select'):
                e=dict(seed=z['dev'][a]['state']['entries'][k]['seed'],scope='all')
                review(e,m,[full[t]['test'] for t in (i,j)],
                       ['pass' if full[t]['passed'] else 'fail' for t in (i,j)],a)
                others=[r for b,r in enumerate(full) if b not in (i,j)]
                allowed=[r for r in others if accepts(e,r['context'])]
                sensitivity.append(dict(id=k,i=i,j=j,arm=a,scope=e['scope'],
                    seed_allowed=int(accepts(e,e['seed'])),available=len(allowed),
                    wrong=sum(1-r['passed'] for r in allowed),remaining=len(others),
                    errors=sum(1-r['passed'] for r in others)))
    return rows,sensitivity

def audit_groups(z,prev,new):
    results={}
    for name,rows,local,table in [
        ('previous',prev,read(SIX/'run/local_test.json'),read(SIX/'run/locked_test.json')['table']),
        ('new',new,read(OUT/'local_test.json'),z['new_table'])]:
        for r in rows:
            k=r['id']
            checks=r['hidden_code']
            stress=read(SIX/'run/stress.json')['checks'][k] if name=='previous' else []
            assert check(r,r['fixed'],[r['visible_code']]+checks+stress)[0]=='pass'
            cand=dict(local[k]['arena'],**table[k]['transfers'])
            results[k]={}
            for j,t in cand.items():
                if not old.success(t):continue
                basic=check(r,t['code'],checks)
                extra=check(r,t['code'],stress) if stress else None
                detail=[check(r,t['code'],[x]) for x in checks] if name=='new' else []
                results[k][j]=dict(base=int(basic[0]=='pass'),detail=detail,
                    strict=int(basic[0]=='pass' and (not extra or extra[0]=='pass')),
                    hidden=basic,stress=extra)
    return results

def tally(z,marks,refs):
    decisions=[]
    summary=[]
    for group in ('online','folds','previous','new'):
        for a in ARMS:
            if group=='online':events=z['dev'][a]['events']
            elif group=='folds':events=[e for f in z['folds'].values() for e in f[a]]
            else:events=z['groups'][group][a]
            batch=[]
            for e in events:
                k=e['id']
                src=e['retrieved']
                pick=e['two']['pick']
                strict=marks[k][pick]['strict'] if pick else 0
                base=marks[k][pick].get('base',strict) if pick else 0
                batch.append(dict(group=group,arm=a,id=k,repo=refs[k]['repo'],source=src or '',
                    picked=pick or '',public=int(bool(pick)),base=base,strict=strict,
                    first=strict*int(e['two']['used']==1),retrieved=int(bool(src)),
                    reused=int(bool(src) and pick==src and strict),attempts=e['two']['used'],
                    calls=e['two']['used']-int(bool(src))))
            assert len({r['id'] for r in batch})==len(batch)
            repos={v['repo'] for v in batch}
            macro=statistics.mean(statistics.mean(v['strict'] for v in batch if v['repo']==repo)
                                  for repo in sorted(repos))
            summary.append(dict(group=group,arm=a,n=len(batch),projects=len(repos),
                **{key:sum(v[key] for v in batch) for key in
                ('public','base','strict','first','retrieved','reused','attempts','calls')},
                macro=round(macro,5)))
            decisions+=batch
    return decisions,summary

def main(verify):
    h=sha(OUT/'locked.json')
    z=read(OUT/'locked.json')
    dev=split_rows('dev')
    start=os.getcwd()
    try:
        os.chdir(SIX)
        prev=split_rows('test')
    finally:os.chdir(start)
    new=read('data/tasks.json')
    marks=read(SIX/'run/audit_dev.json')['marks']
    newmarks=audit_groups(z,prev,new)
    marks.update(newmarks)
    refs={r['id']:r for r in dev+prev+new}
    decisions,summary=tally(z,marks,refs)
    probes,pairs=source_audit(dev,z)
    audit=[r for r in probes if r['phase']=='audit']
    bad={r['id'] for r in audit if not r['passed']}
    memory=[]
    for a in ARMS:
        state=z['dev'][a]['state']
        active=set(old.active(state))
        allowed=[r for r in audit if r[a]]
        memory.append(dict(arm=a,active=len(active),restricted=sum(e['scope'] in ('only','block')
            for e in state['entries'].values()),incomplete=len(active&bad),
            exposure=sum(len(set(e['active_after'])&bad) for e in z['dev'][a]['events']),
            allowed=len(allowed),wrong=sum(1-r['passed'] for r in allowed),
            blocked_correct=sum(r['passed'] for r in audit if not r[a]),
            all_wrong=sum(1-r['passed'] for r in audit),total=len(audit)))
    assert sha(OUT/'locked.json')==h
    report=dict(lock=h,marks=newmarks)
    if verify:assert read(OUT/'audit.json')==report
    else:save(OUT/'audit.json',report)
    for name,rows in [('decisions',decisions),('summary',summary),('memory',memory),
                      ('source_checks',probes),('sensitivity',pairs)]:
        write_rows(OUT,name,rows,verify)
    print('Verified' if verify else 'Scored',len(decisions),'decisions,',len(audit),'held-out source checks')

if __name__=='__main__':main('--verify' in sys.argv)
