"""Post-hoc sensitivity analysis. Does an unchanged correct answer justify retention?"""
import sys,csv,itertools
from evaluate7 import split_rows,check,write_rows
from policy7 import OUT,read,accepts,review

def diagnose(verify):
    lock=read(OUT/'locked.json')
    bank=lock['bank']
    dev={r['id']:r for r in split_rows('dev')}
    with open(OUT/'source_checks.csv',encoding='utf8') as f:records=list(csv.DictReader(f))
    details=[]
    for k in bank:
        tasks=[x for x in records if x['id']==k]
        r=dev[k]
        for x in tasks:
            x['original']=int(check(r,r['buggy'],[x['test']])[0]=='pass')
            x['passed']=int(x['passed'])
        for i,j in itertools.combinations(range(len(tasks)),2):
            evidence=[tasks[i],tasks[j]]
            reserved=[x for t,x in enumerate(tasks) if t not in (i,j)]
            seed=lock['dev']['select']['state']['entries'][k]['seed']
            for arm in ('keep','global','block','select','causal'):
                e=dict(seed=seed,scope='all')
                review(e,bank[k],[x['test'] for x in evidence],
                       ['pass' if x['passed'] else 'fail' for x in evidence],arm)
                if arm=='causal' and e['scope']=='only':
                    useful={x['context'] for x in evidence if x['passed'] and not x['original']}
                    e['allow']=sorted(set(e['allow']) & (useful|{seed}))
                    if not e['allow']:e['scope']='off'
                allowed=[x for x in reserved if accepts(e,x['context'])]
                details.append(dict(id=k,i=i,j=j,arm=arm,seed=int(accepts(e,seed)),
                    allowed=len(allowed),errors=sum(1-x['passed'] for x in allowed),
                    gains=sum(x['passed']-x['original']>0 for x in allowed),
                    regressions=sum(x['passed']-x['original']<0 for x in allowed),
                    remaining=len(reserved)))
    with open(OUT/'sensitivity.csv',encoding='utf8') as f:
        primary=list(csv.DictReader(f))
    for x,y in zip(primary,[row for row in details if row['arm']!='causal']):
        assert x['id']==y['id'] and x['arm']==y['arm']
        assert (int(x['wrong']),int(x['seed_allowed']))==(y['errors'],y['seed'])
    summary=[]
    for k in bank:
        for a in ('keep','global','block','select','causal'):
            part=[x for x in details if x['arm']==a and x['id']==k]
            summary.append(dict(id=k,arm=a,pairs=len(part),
                **{c:sum(x[c] for x in part) for c in ('seed','allowed','errors','gains','regressions','remaining')}))
    for name,rows in [('diagnostic',summary),('originals',records),('diagnostic_detail',details)]:
        write_rows(OUT,name,rows,verify)
    print('Checked',len(records),'original outcomes and',len(details),'feedback pair/arm combinations')
if __name__=='__main__':diagnose('--verify' in sys.argv)
