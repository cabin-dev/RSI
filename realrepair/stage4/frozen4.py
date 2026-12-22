"""Cross-project evaluation adapter. Run from realrepair/stage4."""
from pathlib import Path
import ast, json, sys, hashlib, argparse
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'stage3'))
from agent3 import LLM, read, save, one_test, reflect_prompt, sha, EXPECTED
from infer import prompt
from judge import judge
from edits import BUDGET, preference, candidates

def verify_freeze(exe=None,model=None):
    for line in Path('frozen.txt').read_text().splitlines():
        h,name=line.split()
        if name=='coder.gguf': file=model
        elif name=='llama-completion.exe': file=exe
        elif name in ['judge.py','infer.py']: file=Path('..')/name
        elif name=='edits.json': file=Path('../stage3/run/edits.json')
        elif name=='protocol.md': file=Path(name)
        else: file=Path('../stage3')/name
        if file:
            assert sha(file)==h.lower(),name
    assert BUDGET==4

def assertion(name,pair):
    inputs,y=pair
    return f"self.assertEqual({name}({', '.join(map(repr,inputs))}), {y!r})"

def tasks():
    rows=[]
    for f in sorted(Path('data').glob('*.json')):
        for d in json.loads(f.read_text(encoding='utf-8-sig')):
            if 'visible_code' in d:
                visible=d['visible_code']
                hidden=d['hidden_code']
            else:
                visible=assertion(d['name'],d['visible'])
                hidden=[assertion(d['name'],p) for p in d['hidden']]
            # Original agent3.visible() exposes only the final assertion.
            d['test']='def test_one(self):\n    '+'\n    '.join(hidden+[visible])
            d['hidden_test']='def test_hidden(self):\n    '+'\n    '.join(hidden)
            d['n_hidden']=len(hidden)
            d.setdefault('deps','none')
            rows.append(d)
    assert len({r['id'] for r in rows})==len(rows)==10
    return sorted(rows,key=lambda r:r['id'])

def preflight():
    verify_freeze()
    rec=[]
    for r in tasks():
        a=judge(one_test(r),r['buggy'])
        b=judge(r,r['fixed'])
        print(r['id'],a,b,flush=True)
        assert a[0]=='fail' and b[0]=='pass',r['id']
        rec.append(dict(id=r['id'],old_visible=a,reference_all=b,hidden=r['n_hidden']))
    files=sorted(Path('data').glob('*'))+[Path('protocol.md'),Path('frozen.txt')]
    save('lock.json',dict(files={f.as_posix():sha(f) for f in files},fixtures=rec))

def check_lock():
    verify_freeze()
    for f,h in read('lock.json')['files'].items(): assert sha(f)==h,f

def draft(llm,r):
    raw=llm.call(r,'minimal',prompt(r,'minimal'))
    return raw.split('```',1)[0].split('<|im_end|>')[0].split('> EOF by user')[0].strip()

def lesson(llm,r,code,fb):
    if fb[0]=='pass':return ''
    # agent3.baseline normally reads the previous experiment's file. Instead
    # supply the freshly generated candidate, leaving prompt logic intact.
    import agent3
    old=agent3.baseline
    try:
        agent3.baseline=lambda row:code
        p=reflect_prompt(r,fb)
    finally:
        agent3.baseline=old
    return agent3.scrub(llm.call(r,'lesson',p,100)).strip()

def generate(llm):
    check_lock()
    events=[]
    for r in tasks():
        code=draft(llm,r)
        fb=judge(one_test(r),code)
        note=lesson(llm,r,code,fb)
        events.append(dict(id=r['id'],code=code,feedback=fb,lesson=note))
        save(llm.out/'observations.json',events)
        print(r['id'],fb[0],repr(note[:65]),flush=True)
    return events

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('exe',nargs='?')
    a.add_argument('model',nargs='?')
    a.add_argument('--out',type=Path,default=Path('run'))
    a.add_argument('--preflight',action='store_true')
    a.add_argument('--replay',action='store_true')
    args=a.parse_args()
    if args.preflight:preflight()
    else:
        verify_freeze(args.exe,args.model)
        generate(LLM(args))
