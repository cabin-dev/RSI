"""Use only public traces. Make a write-once decision before held-out evaluation."""
from engine import *
sys.path.insert(0,str(HERE.parents[1]/'vendor'))
from pocketflow import Node, Flow

def load_trace(folder,r,arm='feedback'):
    return read(folder/'traces'/(r['id']+'_'+arm+'.json'))

def names(r):
    a=definition(r['buggy'],r).args
    return [v.arg for v in a.posonlyargs+a.args]

def family(z):
    return z['original'][1].split(':',1)[0]

def train_bank(folder):
    archive=[]
    for r in read('public_dev.json'):
        z=load_trace(folder,r)
        for i,t in enumerate(z['steps']):
            rule=t['rule']
            if not rule:continue
            record=dict(id=r['id'],step=i+1,exception=family(z),rule=rule,parameters=names(r))
            key=rule['kind']=='insert' and rule['start']==0 and not rule['path']
            refs={n.id for n in ast.walk(ast.parse('\n'.join(rule['add']))) if isinstance(n,ast.Name)}
            record['used']=[j for j,n in enumerate(names(r)) if n in refs]
            if t['verdict'][0]!='pass':status='failed'
            elif not key or not record['used'] or refs-set(names(r))-set(SAFE):status='nonportable'
            else:status='active'
            archive.append(dict(record,status=status))
    return archive

def transfer(r,archive,exc):
    fn=definition(r['buggy'],r)
    pool=[]
    for item in archive:
        if item['status']!='active' or item['exception']!=exc:continue
        if max(item['used'])>=len(names(r)):continue
        mapping=dict(zip(item['parameters'],names(r)))
        class Bind(ast.NodeTransformer):
            def visit_Name(self,n):
                return ast.copy_location(ast.Name(id=mapping.get(n.id,n.id),ctx=n.ctx),n)
        rule=copy.deepcopy(item['rule'])
        rule['add']=[ast.unparse(Bind().visit(ast.parse(s))) for s in rule['add']]
        code=apply(fn,rule)
        pool.append(dict(source=item['id'],rule=rule,code=code,verdict=judge(r,code)))
        if pool[-1]['verdict'][0]=='pass' or len(pool)==2:break
    return pool

def signature(code):
    return ast.dump(ast.parse(code))

def decision(steps,cap):
    for i,x in enumerate(steps[:cap]):
        if x['verdict'][0]=='pass':return dict(pick=i,used=i+1)
    return dict(pick=None,used=min(len(steps),cap))

class Propose(Node):
    def post(self,s,p,e):
        row=s['rows'][s['i']]
        out=s['out']
        pools={a:load_trace(out,row,a)['steps'] for a in ('feedback','masked','rewrite')}
        pools['old']=[dict(source=op,code=c,verdict=judge(row,c)) for op,c in candidates(row['buggy'])]
        if s['split']=='test':
            pools['transfer']=transfer(row,s['bank'],family(load_trace(out,row)))
        s['current']=dict(id=row['id'],pools=pools)
        return 'choose'

class Choose(Node):
    def post(self,s,p,e):
        item=s['current']
        old={signature(t['code']) for t in item['pools']['old']}
        plans={}
        for a,steps in item['pools'].items():
            for t in steps:
                t['outside_five']=bool(t.get('rule') and signature(t['code']) not in old)
            plans[a]=decision(steps,2)
            if a in ('feedback','masked','rewrite'):
                plans[a+'1']=decision(steps,1)
            if a=='old':
                plans['old4']=decision(steps,4)
        item['choices']=plans
        s['locked'].append(item)
        s['i']+=1
        return 'next' if s['i']<len(s['rows']) else None

def select(split,out,bank):
    u,v=Propose(),Choose()
    u-'choose'>>v
    v-'next'>>u
    s=dict(split=split,rows=read('public_'+split+'.json'),i=0,out=out,locked=[],bank=bank)
    Flow(start=u).run(s)
    return s['locked']

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('split',choices=['dev','test','bank'])
    p.add_argument('--out',type=Path,default=Path('run'))
    a=p.parse_args()
    bank=train_bank(a.out)
    if a.split=='bank':
        save(a.out/'bank.json',bank)
        print('Active',sum(x['status']=='active' for x in bank),'from',len(bank),'edits.')
    else:
        assert read(a.out/'bank.json')==bank
        save(a.out/('selected_'+a.split+'.json'),select(a.split,a.out,bank))
