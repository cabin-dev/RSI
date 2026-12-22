"""Online updates and frozen cross-project predictions. No audit tests in this module."""
import argparse, ast, copy
from infer7 import old, read, save, Path, sha

ARMS=('none','keep','global','block','select','select_noC','select_noS')
SIX=Path('../stage6')
OUT=Path('run')

def bucket(x):
    if isinstance(x,str):
        return 'str:'+('empty' if not x else 'blank' if not x.strip() else 'text')
    if type(x) in (int,float):
        return type(x).__name__+(':-' if x<0 else ':+' if x>0 else ':0')
    if isinstance(x,(list,tuple,set,dict,bytes)):
        return type(x).__name__+(':nonempty' if x else ':empty')
    return type(x).__name__

def context(m,line):
    test=ast.parse(line).body[0].value
    if test.func.attr=='assertRaises':
        args=test.args[2:]
    else:
        call=test.args[0]
        if isinstance(call.func,ast.Name) and call.func.id=='type':call=call.args[0]
        args=call.args
    try:
        return '|'.join(bucket(ast.literal_eval(args[j])) for j in m['used'])
    except (ValueError,TypeError,IndexError):
        return '?'

def review(entry,m,lines,results,arm):
    """Negative evidence dominates positive evidence in a conflicting bucket."""
    good={entry['seed']}
    bad=set()
    assert len(lines)==len(results)==2
    for line,result in zip(lines,results):
        (good if result=='pass' else bad).add(context(m,line))
    entry.update(recheck=results,deny=sorted(bad),allow=sorted(good-bad-{'?'}))
    if bad and arm!='keep':
        entry['scope']='off' if arm=='global' else 'block' if arm=='block' else 'only'
        if entry['scope']=='only' and not entry['allow']: entry['scope']='off'
    entry['active']=entry['scope']!='off'

def accepts(e,key):
    mode=e['scope']
    if mode=='all':return True
    if mode=='off' or key=='?' or key in e['deny']:return False
    return mode=='block' or key in e['allow']

def mature(s,i):
    state=s['state']
    reviews=[]
    for k in list(state['pending']):
        e=state['entries'][k]
        if i<e['at']+old.LAG:continue
        review(e,s['bank'][k],s['delay'][k],
               [v[0] for v in s['table'][k]['delayed']],s['arm'])
        state['pending'].remove(k)
        reviews.append(dict(source=k,**copy.deepcopy(e)))
    return reviews

def rank(state,arm,r,loc,bank):
    flags=('0' if arm=='select_noC' else '1')+('0' if arm=='select_noS' else '1')
    ranked,_=old.choose(state,flags,r,loc,bank)
    for item in ranked:
        k=item['source']
        item['context']=key=context(bank[k],r['visible_code'])
        if not accepts(state['entries'][k],key):
            item['reason']='scope'
    return ranked,next((v['source'] for v in ranked if v['reason']=='eligible'),None)

def step(s,i,r):
    arm,state,bank=s['arm'],s['state'],s['bank']
    k=r['id']
    loc=s['local'][k]
    events=mature(s,i) if s['train'] else []
    ranked,m=rank(state,arm,r,loc,bank)
    options=dict(loc['arena'],**s['table'][k]['transfers'])
    seq=[m,'insert'] if m else ['insert','rewrite']
    log=dict(id=k,review=events,ranked=ranked,retrieved=m,steps=seq,
             direct=old.action(seq,options,1),two=old.action(seq,options,2),pairs=[])
    if s['train'] and arm!='none':
        # As in stage 6, credit can recover from debt. Excluded contexts earn no credit.
        for v in ranked:
            if v['reason'] in ('scope','contract') or arm=='select_noC':continue
            j=v['source']
            e=state['entries'][j]
            a,b=int(old.success(options[j])),int(old.success(options['insert']))
            e['exposures']+=1
            e['net']+=a-b
            log['pairs'].append(dict(source=j,with_rule=a,without_rule=b,delta=a-b,
                                     total=e['net'],n=e['exposures']))
        if k in bank:
            state['entries'][k]=dict(at=i,active=True,scope='all',net=0,exposures=0,
                seed=context(bank[k],r['visible_code']),allow=[],deny=[])
            state['pending'].append(k)
            log['admitted']=k
    log['active_after']=old.active(state)
    return log

class Episode(old.Node):
    def post(self,s,p,e):
        i=s['i']
        s['events'].append(step(s,i,s['rows'][i]))
        s['i']+=1
        return 'next' if s['i']<len(s['rows']) else 'end'

class Drain(old.Node):
    def post(self,s,p,e):
        if s['train']:s['drain']=mature(s,s['i']+old.LAG)

def play(rows,local,table,bank,arm,initial=None):
    train=initial is None
    state=old.new_state() if train else copy.deepcopy(initial)
    s=dict(rows=rows,local=local,table=table,bank=bank,arm=arm,state=state,
           train=train,delay={r['id']:r.get('delay',[]) for r in rows},events=[],i=0,drain=[])
    u,v=Episode(),Drain()
    u-'next'>>u
    u-'end'>>v
    old.Flow(start=u).run(s)
    if not train:assert state==initial
    assert not state['pending']
    return {k:s[k] for k in ('state','events','drain')}

def compute():
    dev=read(SIX/'stream_dev.json')
    prev=read(SIX/'stream_test.json')
    new=read('stream_test.json')
    assert len({r['repo'].lower() for r in new})==4
    assert not {r['repo'].lower() for r in new}&{r['repo'].lower() for r in dev+prev}
    local={**read(SIX/'run/local_dev.json'),**read(SIX/'run/local_test.json'),
           **read(OUT/'local_test.json')}
    assert len(local)==len(dev+prev+new)
    bank={r['id']:m for r in dev if (m:=old.learn(r,local[r['id']]))}
    prior=read(SIX/'run/locked_dev.json')
    assert bank==prior['bank']
    table={**prior['table'],**read(SIX/'run/locked_test.json')['table'],
           **old.materialize(new,local,bank,False)}
    train={a:play(dev,local,table,bank,a) for a in ARMS}
    for a,code in [('keep','110'),('global','111'),('none','none')]:
        for x,y in zip(train[a]['events'],prior['policies'][code]['events']):
            for key in ('id','retrieved','direct','two','active_after','pairs'):
                assert x[key]==y[key],(a,key,x['id'])
    groups={}
    for label,rows in [('previous',prev),('new',new)]:
        groups[label]={a:play(rows,local,table,bank,a,train[a]['state'])['events'] for a in ARMS}
    # Remove every task and source from the held-out project before chronological replay.
    folds={}
    for repo in sorted({r['repo'].lower() for r in dev}):
        part=[r for r in dev if r['repo'].lower()!=repo]
        test=[r for r in dev if r['repo'].lower()==repo]
        small={k:v for k,v in bank.items() if v['repo'].lower()!=repo}
        fold={}
        for a in ARMS:
            st=play(part,local,table,small,a)['state']
            assert all(bank[k]['repo'].lower()!=repo for k in st['entries'])
            fold[a]=play(test,local,table,small,a,st)['events']
        folds[repo]=fold
    return dict(bank=bank,dev=train,groups=groups,folds=folds,
                new_table={r['id']:table[r['id']] for r in new})

if __name__=='__main__':
    v=compute()
    f=OUT/'locked.json'
    if '--verify' in __import__('sys').argv:assert v==read(f)
    else:save(f,v)
    print(len(v['folds']),'project folds. Decisions SHA256',sha(f))
