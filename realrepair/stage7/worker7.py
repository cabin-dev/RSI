"""Only for the bundled, reviewed tasks. Not a security sandbox."""
import sys, json, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import judge
judge.METHODS.update(('isspace','rfind'))

def run(task,code):
    try:
        p=subprocess.run([sys.executable,'-I','-S',str(Path(__file__).resolve())],
                         input=json.dumps([task,code]).encode(),capture_output=True,
                         timeout=3,check=True)
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(task['id']) from exc
    return json.loads(p.stdout)

if __name__=='__main__':
    print(json.dumps(judge.check(*json.loads(sys.stdin.buffer.read()))))
