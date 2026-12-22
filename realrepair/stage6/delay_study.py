"""Exploratory sensitivity to the composition of two delayed development checks.
Enumerates all pairs on each source task, never changes the selected policies.
"""
from score import *

def study(out,verify=False):
    dev={r['id']:r for r in split_rows('dev')}
    bank=read(out/'locked_dev.json')['bank']
    local=read(out/'local_dev.json')
    stats=[]
    for k in bank:
        r=dev[k]
        code=local[k]['arena']['insert']['code']
        fail=[i for i,v in enumerate(r['hidden_code']) if trial(suite(r,[v]),code)[0]!='pass']
        n=len(r['hidden_code'])
        detect=sum(bool({a,b}&set(fail)) for a,b in itertools.combinations(range(n),2))
        total=math.comb(n,2)
        stats.append(dict(id=k,n=n,failures=len(fail),failed_positions=' '.join(str(i+1) for i in fail),
              possible_pairs=total,catching_pairs=detect,catch_rate=round(detect/total,6)))
    write_rows(out,'delay_sensitivity',stats,verify)
    bad=[r for r in stats if r['failures']]
    print('Expected retirements with random pairs',sum(r['catching_pairs']/r['possible_pairs'] for r in bad))
    print('Probability of catching all if drawn independently',math.prod(r['catching_pairs']/r['possible_pairs'] for r in bad))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('run'))
    p.add_argument('--verify',action='store_true')
    a=p.parse_args()
    study(a.out,a.verify)
