"""Failure-conditioned experience induction. Run from realrepair/stage3."""
from pathlib import Path
import argparse, ast, json, re, sys, subprocess, time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from infer import read, EXPECTED, sha
from judge import judge

def save(f,x):
    f=Path(f)
    f.parent.mkdir(exist_ok=True,parents=True)
    f.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf8')

def visible(r):
    """Last regression (for JSONP include the two preparatory statements)."""
    statements=ast.parse(r['test']).body[0].body
    body=statements[-(3 if r['name']=='strip_jsonp' else 1):]
    return '\n'.join(ast.unparse(n) for n in body)

def one_test(r):
    return dict(r,test='def test_one(self):\n'+'\n'.join('    '+l for l in visible(r).splitlines()))

def baseline(r):
    return read(Path('../completions')/(r['id']+'_minimal.json'))['code']

def chat(sysmsg,user,prefix):
    return ('<|im_start|>system\n'+sysmsg+'<|im_end|>\n<|im_start|>user\n'+user+
            '<|im_end|>\n<|im_start|>assistant\n'+prefix)

def description(r,fb):
    return ('Goal: '+r['prompt']+'\nAvailable names: '+r['deps']+
            '\nFailed Python candidate:\n'+baseline(r)+'\nRegression: '+visible(r)+
            '\nObserved failure: '+fb[1])

def reflect_prompt(r,fb):
    return chat('You are a Python debugger writing a reusable repair lesson after a failed test.',
        description(r,fb)+'\nIdentify the precise cause. Give one concrete general repair rule with a Python expression. Do not repeat the test inputs or write a full function. At most 45 words.',
        'Repair lesson: ')

def repair_prompt(r,fb,lesson):
    header=r['buggy'].splitlines()[0]
    notes=('\nAdvice from a previous failure: '+lesson) if lesson else ''
    return chat('You fix Python code. Output one function only. No imports, tests or commentary.',
        description(r,fb)+notes+'\nReplace the incorrect implementation. Address the failure and keep existing behavior for other inputs. Do not hardcode the example. Write the corrected function.',
        '```python\n'+header+'\n')

def scrub(raw):
    return raw.split('<|im_end|>')[0].split('> EOF by user')[0].split('```')[0].strip('\r\n')

def finish(r,raw):
    code=scrub(raw).rstrip()
    if code.lstrip().startswith('def '+r['name']+'('):return code.strip()
    return r['buggy'].splitlines()[0]+'\n'+code

class LLM:
    def __init__(self,args):
        self.args=args
        self.out=args.out
        if not args.replay:
            assert sha(args.model)==EXPECTED
    def call(self,r,arm,prompt,limit=340):
        f=self.out/'calls'/(r['id']+'_'+arm+'.json')
        if f.exists():
            record=read(f)
            assert record['prompt']==prompt and record['model_sha256']==EXPECTED
        else:
            if self.args.replay: raise FileNotFoundError(f)
            start=time.perf_counter()
            cmd=[self.args.exe,'-m',self.args.model,'-ngl','0','-t','6','-c','2048','--temp','0','--seed','11',
                 '-n',str(limit),'--no-display-prompt','--no-warmup','--no-conversation','-r','```','-p',prompt]
            p=subprocess.run(cmd,capture_output=True,check=True,timeout=180)
            raw=p.stdout.decode('utf8','replace').replace('\r\n','\n')
            record=dict(id=r['id'],arm=arm,prompt=prompt,raw=raw,limit=limit,model_sha256=EXPECTED,
                seconds=round(time.perf_counter()-start,3),timing=[l for l in p.stderr.decode(errors='replace').splitlines() if 'eval time' in l])
            save(f,record)
        return record['raw']

def feedback(r):
    v=judge(one_test(r),baseline(r))
    if v[0]=='timeout':raise RuntimeError('Check Python worker latency before continuing')
    return v

def learn(r,llm):
    fb=feedback(r)
    if fb[0]=='pass':return dict(id=r['id'],feedback=fb,lesson=None)
    rule=scrub(llm.call(r,'lesson',reflect_prompt(r,fb),100)).strip()
    print('lesson',r['id'],repr(rule),flush=True)
    return dict(id=r['id'],feedback=fb,lesson=rule)

def retry(r,llm,fb,lesson,arm):
    if fb[0]=='pass':
        return baseline(r)
    return finish(r,llm.call(r,arm,repair_prompt(r,fb,lesson)))

def run(llm):
    rows=read('../bugs.json')
    state=[]
    for r in rows:
        x=learn(r,llm)
        state.append(x)
        save(llm.out/'lessons.json',state)
    for r,x in zip(rows,state):
        for arm,note in [('plain',''),('self',x['lesson'])]:
            patch=retry(r,llm,x['feedback'],note,arm)
            print(arm,r['id'],repr(patch[:70]),flush=True)

def options():
    p=argparse.ArgumentParser()
    p.add_argument('exe',nargs='?')
    p.add_argument('model',nargs='?')
    p.add_argument('--replay',action='store_true')
    p.add_argument('--out',type=Path,default=Path('run'))
    return p.parse_args()

if __name__=='__main__':
    run(LLM(options()))
