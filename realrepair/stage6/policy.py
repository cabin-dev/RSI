"""C x S x F factorial ablation. No reference functions or audit results here."""
import ast, copy, sys, itertools, argparse, json, random
from pathlib import Path
from generate import read, save, judge, public, HOME
sys.path.insert(0,str(HOME.parents[1]/'vendor'))
from pocketflow import Node,Flow
from engine import apply, definition, SAFE, compile_patch
from select5 import names
from collections import defaultdict

ARMS=['none','000','100','010','001','110','101','011','111']
LAG=2

def success(t):
    return t['verdict'][0]=='pass'

def kind(node):
    try:
        x=ast.literal_eval(node)
    except (ValueError,TypeError):
        return '?'
    return type(x).__name__

def contract(r):
    """A shallow contract from the public regression only. No inferred labels from a fix."""
    t=ast.parse(r['visible_code']).body[0].value
    if t.func.attr=='assertRaises':
        xs=t.args[2:]
        y='raises:'+ast.unparse(t.args[0])
    else:
        call=t.args[0]
        if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='type':
            xs=call.args[0].args
            y=ast.unparse(t.args[1])
        else:
            xs=call.args
            y=kind(t.args[1])
    return dict(inputs=[kind(x) for x in xs],output=y)

def learn(r,info):
    t=info['arena']['insert']
    rule=t.get('rule')
    if not success(t) or not rule or rule['kind']!='insert' or rule['path'] or rule['start']!=0:
        return None
    args=names(r)
    tree=ast.parse('\n'.join(rule['add']))
    refs={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
    used=[j for j,n in enumerate(args) if n in refs]
    if not used or refs-set(args)-set(SAFE):return None
    return dict(id=r['id'],repo=r['repo'],exception=info['original'][1].split(':')[0],
                params=args,used=used,contract=contract(r),rule=rule)

def compatible(m,r):
    u,v=m['contract'],contract(r)
    if u['output']=='?' or u['output']!=v['output']:return False
    return all(j<min(len(u['inputs']),len(v['inputs'])) and u['inputs'][j]!='?'
               and u['inputs'][j]==v['inputs'][j] for j in m['used'])

def applicable(m,r,info):
    return (m['repo'].lower()!=r['repo'].lower() and max(m['used'])<len(names(r))
            and m['exception']==info['original'][1].split(':')[0])

def bind(m,r):
    mapping=dict(zip(m['params'],names(r)))
    class Binder(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.copy_location(ast.Name(id=mapping.get(n.id,n.id),ctx=n.ctx),n)
    patch=copy.deepcopy(m['rule'])
    patch['add']=[ast.unparse(Binder().visit(ast.parse(s))) for s in patch['add']]
    return apply(definition(r['buggy'],r),patch)

def trial(r,code):
    v=judge(r,code)
    if v[0]=='timeout':raise TimeoutError(r['id'])
    return v

def materialize(rows,local,bank,dev):
    """Shared potential outcomes. Future values never enter a decision or update."""
    table={}
    for r in rows:
        k=r['id']
        rec=dict(transfers={},delayed=[])
        for source,m in bank.items():
            if applicable(m,r,local[k]):
                code=bind(m,r)
                rec['transfers'][source]=dict(code=code,verdict=trial(public(r),code),
                                              semantic=compatible(m,r))
        if dev and k in bank:
            assert bind(bank[k],r)==local[k]['arena']['insert']['code']
            for assertion in r['delay']:
                task=public(r)
                task['test']='def test_delay(self):\n    '+assertion
                rec['delayed'].append(trial(task,local[k]['arena']['insert']['code']))
        table[k]=rec
    return table

def new_state():
    return dict(entries={},pending=[])

def retire(state,table,i,forget):
    events=[]
    for k in list(state['pending']):
        e=state['entries'][k]
        if e['at']+LAG>i:continue
        obs=table[k]['delayed']
        assert len(obs)==2
        e['recheck']=[v[0] for v in obs]
        if forget and any(v[0]!='pass' for v in obs):e['active']=False
        events.append(dict(source=k,checks=e['recheck'],archived=not e['active']))
        state['pending'].remove(k)
    return events

def active(state):
    return [k for k,e in state['entries'].items() if e['active']]

def choose(state,arm,r,loc,bank):
    """No access to outcomes of transfer to the current task."""
    c,s=arm[0]=='1',arm[1]=='1'
    ranked=[]
    for source in active(state):
        e=state['entries'][source]
        if not applicable(bank[source],r,loc):continue
        ok=compatible(bank[source],r)
        net=e['net']/(e['exposures']+2)
        reason='eligible'
        if s and not ok:reason='contract'
        elif c and net<0:reason='debt'
        ranked.append(dict(source=source,compatible=ok,credit=net,reason=reason))
    if c:ranked.sort(key=lambda v:-v['credit'])
    selected=next((a['source'] for a in ranked if a['reason']=='eligible'),None)
    return ranked,selected

def action(seq,tasks,cap):
    for j,k in enumerate(seq[:cap]):
        if success(tasks[k]):return dict(used=j+1,pick=k)
    return dict(used=min(cap,len(seq)),pick=None)

def advance(state,arm,i,r,loc,bank,table,dev):
    k=r['id']
    events=retire(state,table,i,arm[-1]=='1') if dev else []
    ranked,m=choose(state,arm,r,loc,bank)
    record=dict(id=k,review=events,active_before=active(state),ranked=ranked,retrieved=m)
    options=dict(loc['arena'],**table[k]['transfers'])
    seq=[m,'insert'] if m else ['insert','rewrite']
    record['steps']=seq
    record['direct']=action(seq,options,1)
    record['two']=action(seq,options,2)
    record['pairs']=[]
    # Only after the choice, update all eligible historical items on the current public check.
    if dev:
        for v in ranked:
            if arm[1]=='1' and not v['compatible']:continue
            key=v['source']
            e=state['entries'][key]
            a=int(success(options[key]))
            b=int(success(options['insert']))
            if arm[0]=='1':
                e['exposures']+=1
                e['net']+=a-b
                record['pairs'].append(dict(source=key,with_rule=a,without_rule=b,delta=a-b,
                                            total=e['net'],n=e['exposures']))
        if arm!='none' and k in bank:
            state['entries'][k]=dict(at=i,exposures=0,net=0,active=True)
            state['pending'].append(k)
            record['admitted']=k
    record['active_after']=active(state)
    return record

class Episode(Node):
    def post(self,s,p,e):
        i=s['i']
        r=s['rows'][i]
        s['events'].append(advance(s['state'],s['arm'],i,r,s['local'][r['id']],s['bank'],s['table'],s['dev']))
        s['i']+=1
        return 'next' if s['i']<len(s['rows']) else 'end'

class Drain(Node):
    def post(self,s,p,e):
        if s['dev']:
            s['final']=retire(s['state'],s['table'],s['i']+LAG,s['arm'][-1]=='1')

def rollout(rows,local,table,bank,arm,initial=None):
    state=copy.deepcopy(initial) if initial is not None else new_state()
    u,v=Episode(),Drain()
    u-'next'>>u
    u-'end'>>v
    s=dict(rows=rows,local=local,table=table,bank=bank,arm=arm,state=state,
           dev=initial is None,events=[],i=0,final=[])
    Flow(start=u).run(s)
    if initial is not None:assert initial==state
    return dict(events=s['events'],drain=s['final'],state=state)

def compute(split,out):
    dev=split=='dev'
    rows=read('stream_'+split+'.json')
    local=read(out/('local_'+split+'.json'))
    assert set(local)=={r['id'] for r in rows}
    if dev:
        bank={r['id']:m for r in rows if (m:=learn(r,local[r['id']]))}
    else:
        frozen=read(out/'locked_dev.json')
        bank=frozen['bank']
    table=materialize(rows,local,bank,dev)
    policies={a:rollout(rows,local,table,bank,a,None if dev else frozen['policies'][a]['state']) for a in ARMS}
    return dict(bank=bank,table=table,policies=policies)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('split',choices=['dev','test'])
    p.add_argument('--out',type=Path,default=Path('run'))
    p.add_argument('--replay',action='store_true')
    a=p.parse_args()
    z=compute(a.split,a.out)
    f=a.out/('locked_'+a.split+'.json')
    if a.replay:assert z==read(f)
    else:save(f,z)
    print(a.split,len(z['bank']),'source operations',sum(len(x['transfers']) for x in z['table'].values()),'eligible pairs')
    print('active',active(z['policies']['111']['state']))
