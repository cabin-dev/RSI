"""Local Qwen generation. This process never executes generated text."""
import argparse, hashlib, json, re, subprocess, time
from pathlib import Path

EXPECTED = 'cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046'
MEM = {
    'base':'',
    'minimal':'Preserve all working branches. Locate the smallest incorrect expression or missing guard, and change only what the defect requires.',
    'trace':'Mentally trace a boundary input and a normal input. Check termination, missing values and the exact return type before writing the correction.',
    'rewrite':'Rebuild the logic from the behavioral contract using direct, readable Python rather than copying flawed control flow.'
}
def read(name):
    return json.loads(Path(name).read_text(encoding='utf-8'))
def prompt(row,arm):
    s = 'You repair Python 3 functions. Return one complete corrected function with its original signature. No explanation, tests or imports.'
    reminder = ('\nRepair experience: '+MEM[arm]) if MEM[arm] else ''
    task = row['prompt']+'\nAvailable globals: '+row.get('deps','none')+'.'+reminder+'\nBuggy function:\n'+row['buggy']
    return '<|im_start|>system\n'+s+'<|im_end|>\n<|im_start|>user\n'+task+'<|im_end|>\n<|im_start|>assistant\n```python\n'
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):
            h.update(block)
    return h.hexdigest()
def generate(exe,model,folder,split):
    folder.mkdir(exist_ok=True,parents=True)
    assert sha(model)==EXPECTED
    for r in read(split+'.json'):
        for arm in MEM:
            f=folder/(r['id']+'_'+arm+'.json')
            p=prompt(r,arm)
            if f.exists():
                assert read(f)['prompt']==p
                continue
            t=time.perf_counter()
            cmd=[exe,'-m',model,'-ngl','0','-t','6','-c','2048','--temp','0','--seed','11',
                 '-n','340','--no-display-prompt','--no-warmup','--no-conversation',
                 '-r','```','-p',p]
            proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
            log=proc.stderr.decode('utf-8','replace')
            if proc.returncode: raise RuntimeError(log[-1200:])
            raw=proc.stdout.decode('utf-8','replace').replace('\r\n','\n')
            code=raw.split('```',1)[0].split('<|im_end|>')[0].split('> EOF by user')[0].strip()
            rec=dict(id=r['id'],arm=arm,model_sha256=EXPECTED,prompt=p,raw=raw,code=code,
                     seconds=round(time.perf_counter()-t,3),
                     timing=[l for l in log.splitlines() if 'eval time' in l])
            f.write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8')
            print(r['id'],arm,len(code),rec['seconds'],repr(code[:34]),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('model')
    ap.add_argument('--out',type=Path,default=Path('completions'))
    ap.add_argument('--split',choices=['learn','bugs','both'],default='both')
    a=ap.parse_args()
    for split in (['learn','bugs'] if a.split=='both' else [a.split]):
        generate(a.exe,a.model,a.out,split)
