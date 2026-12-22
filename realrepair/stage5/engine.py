"""Two-step repair agent. Its input is a public task, never a reference solution."""
from pathlib import Path
import ast, argparse, copy, re, subprocess, sys, time
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'stage3'),str(HERE.parent)]
from agent3 import save, chat, scrub, EXPECTED, sha, read
from judge import compile_patch, judge, SAFE
from edits import candidates
BINARY='c9f805df41afa51e578fe6287c9cc67d2f1bbf6029c4e48e06e6ffea478e66ed'
LIMIT=340

class Model:
    def __init__(self,a):
        self.a=a
        if not a.replay:
            assert sha(a.model)==EXPECTED and sha(a.exe)==BINARY
    def run(self,r,tag,p):
        f=self.a.out/'calls'/(r['id']+'_'+tag+'.json')
        if f.exists():
            z=read(f)
            assert [z[k] for k in ('id','tag','prompt','model_sha256','limit')]==[r['id'],tag,p,EXPECTED,LIMIT],f
            return z['raw']
        if self.a.replay: raise FileNotFoundError(f)
        start=time.perf_counter()
        cmd=[self.a.exe,'-m',self.a.model,'-ngl','0','-t','6','-c','2048','--temp','0','--seed','11',
             '--no-escape','-n',str(LIMIT),'--no-display-prompt','--no-warmup','--no-conversation','-r','```','-p',p]
        proc=subprocess.run(cmd,capture_output=True,timeout=180,check=True)
        raw=proc.stdout.decode('utf8','replace').replace('\r\n','\n')
        save(f,dict(id=r['id'],tag=tag,prompt=p,model_sha256=EXPECTED,raw=raw,limit=LIMIT,
               seconds=round(time.perf_counter()-start,3),timing=[l for l in proc.stderr.decode(errors='replace').splitlines() if 'eval time' in l]))
        return raw

def public(r):
    # No fixed code, hidden tests or history in the agent process inputs.
    t={k:r[k] for k in ('id','name','prompt','deps','buggy','visible_code')}
    t['test']='def test_one(self):\n    '+t['visible_code']
    return t

def ask(r,original,feedback,style,last=None):
    data=('Required behavior: '+r['prompt']+'\nAvailable globals: '+r['deps']+
          '\nOriginal Python code:\n'+r['buggy']+'\nRegression test: '+r['visible_code'])
    if feedback:
        data+='\nActual failure on original: '+original[1]
    if last:
        data+='\nPrevious attempt:\n'+last['code']
        if feedback:
            data+='\nExecution result of this attempt: '+last['verdict'][1]
        data+='\nTry a different correction. Start again from the original.'
    head=r['buggy'].splitlines()[0]
    if style=='insert':
        system='You write Python patches. Output only the NEW lines to insert at the very start of the function body. No markdown explanation.'
        data+='\nGenerate an early guard, argument normalization or special case to fix the failure for all similar inputs. All original statements will follow your insertion unchanged. Write only the inserted statements. Do not repeat the function definition or the rest of the body. No imports or hardcoded test answers.'
        prefix='```python\n'
    else:
        system='You repair Python functions. Return the corrected implementation only. No imports, tests or explanation.'
        data+='\nFix the underlying bug for all inputs. Preserve working behavior and the exact signature. Change the faulty logic without hardcoding the test. Return the complete fixed function.'
        prefix='```python\n'+head+'\n'
    return chat(system,data,prefix)

def clean(raw):
    return scrub(raw).split('[end of text]')[0].rstrip()

def definition(code,r):
    tree=ast.parse(code)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):
        raise ValueError('expected one function')
    fn=tree.body[0]
    if fn.name!=r['name'] or fn.decorator_list: raise ValueError('changed target')
    return fn

def attempt(r,raw,style):
    import textwrap
    old=definition(r['buggy'],r)
    text=clean(raw)
    if style=='insert':
        parts=ast.parse(textwrap.dedent(text)).body
        if not parts or any(isinstance(s,(ast.FunctionDef,ast.ClassDef,ast.Expr,ast.Import,ast.ImportFrom,ast.Return,ast.Raise)) for s in parts):
            raise ValueError('invalid insertion or unconditional exit')
        if len(parts)>6: raise ValueError('insertion too long')
        new=copy.deepcopy(old)
        new.body=parts+new.body
    else:
        new=definition(text.strip() if text.lstrip().startswith('def ') else r['buggy'].splitlines()[0]+'\n'+text,r)
        if ast.dump(old.args)!=ast.dump(new.args): raise ValueError('changed signature')
        new.returns=old.returns
    rule=induce(old,new,style)
    code=apply(old,rule)
    if ast.dump(new)!=ast.dump(definition(code,r)): raise ValueError('roundtrip mismatch')
    compile_patch(code,r['name'],r['deps'].split(', '))
    return rule,code

def induce(a,b,style):
    """Find a contiguous statement edit. Keep the smallest enclosing suite."""
    dump=ast.dump
    if dump(a)==dump(b): raise ValueError('identical AST')
    def delta(x,y,path):
        lo=0
        while lo<min(len(x),len(y)) and dump(x[lo])==dump(y[lo]): lo+=1
        hi=0
        while hi<min(len(x),len(y))-lo and dump(x[-1-hi])==dump(y[-1-hi]): hi+=1
        u,v=x[lo:len(x)-hi],y[lo:len(y)-hi]
        if len(u)==len(v)==1 and type(u[0])==type(v[0]):
            for field in ('body','orelse','finalbody'):
                if not hasattr(u[0],field):continue
                z=copy.deepcopy(u[0])
                setattr(z,field,getattr(v[0],field))
                if dump(z)==dump(v[0]):
                    return delta(getattr(u[0],field),getattr(v[0],field),path+[lo,field])
        kind='insert' if not u else ('delete' if not v else 'replace')
        if not path and len(u)==len(x):kind='whole_body'
        return dict(kind=kind,path=path,start=lo,remove=[ast.unparse(n) for n in u],
                    add=[ast.unparse(n) for n in v],origin=style)
    return delta(a.body,b.body,[])

def apply(fn,rule):
    fn=copy.deepcopy(fn)
    body=fn.body
    path=rule['path']
    for i in range(0,len(path),2):
        body=getattr(body[path[i]],path[i+1])
    a=rule['start']
    b=a+len(rule['remove'])
    assert [ast.unparse(n) for n in body[a:b]]==rule['remove']
    body[a:b]=[ast.parse(s).body[0] for s in rule['add']]
    return ast.unparse(fn)

def tryedit(r,raw,style):
    try:
        rule,code=attempt(r,raw,style)
    except (ValueError,TypeError,SyntaxError,IndexError,RecursionError) as e:
        return dict(rule=None,code=clean(raw),verdict=['rejected',str(e)[:140]])
    return dict(rule=rule,code=code,verdict=judge(r,code))

def trace(r,m,arm):
    f=m.a.out/'traces'/(r['id']+'_'+arm+'.json')
    original=judge(r,r['buggy'])
    assert original[0]=='fail',r['id']
    steps=[]
    for j,style in enumerate(['rewrite' if arm=='rewrite' else 'insert','rewrite']):
        p=ask(r,original,arm!='masked',style,steps[-1] if steps else None)
        raw=m.run(r,arm+str(j+1),p)
        e=tryedit(r,raw,style)
        steps.append(e)
        if e['verdict'][0]=='pass': break
    z=dict(id=r['id'],arm=arm,original=original,steps=steps)
    if m.a.replay:
        assert z==read(f),f
    else: save(f,z)
    print(r['id'],arm,[(x['rule']['kind'] if x['rule'] else None,x['verdict'][0]) for x in steps],flush=True)
    return z
