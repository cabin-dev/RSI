"""Offline verifier for the bundled, reviewed tasks. Not a security sandbox."""
import ast
import builtins
import codecs
import html.entities
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
import urllib.parse

def read(file):
    return json.loads(Path(file).read_text(encoding='utf-8'))

SAFE = "abs all any bin bool bytes chr dict divmod enumerate filter float int isinstance iter len list map max min next ord pow range reversed round set sorted str sum tuple type zip ValueError TypeError OverflowError IndexError KeyError AttributeError Exception AssertionError StopIteration".split()
METHODS = set(("get append extend add copy pop items values keys count index remove reverse sort join start end sub subn search compile match fullmatch findall finditer split rsplit replace startswith endswith strip rstrip lstrip lower upper isdigit isalpha isalnum group groups groupdict encode decode format bit_count urljoin urlparse urlsplit path query fragment name2codepoint getdecoder ASCII DOTALL IGNORECASE MULTILINE S I M escape partition rpartition").split())
def compile_patch(code,name,available):
    root=ast.parse(code)
    # Remove only redundant top-level imports of already supplied modules.
    root.body=[n for n in root.body if not (
        isinstance(n,ast.Import) and all(a.name in ('re','codecs') and
        a.name in available and a.asname is None for a in n.names))]
    if len(root.body)!=1 or not isinstance(root.body[0],ast.FunctionDef) or root.body[0].name!=name:
        raise ValueError('one target function required')
    for node in ast.walk(root):
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal,ast.ClassDef,ast.With,ast.AsyncFunctionDef)):
            raise ValueError('unsupported statement')
        if isinstance(node,ast.Attribute) and (node.attr not in METHODS or not isinstance(node.ctx,ast.Load) or node.attr=='format'):
            raise ValueError('unsupported attribute '+node.attr)
        if isinstance(node,ast.Name) and node.id.startswith('__'):
            raise ValueError('private name')
        if isinstance(node,ast.FunctionDef) and node.decorator_list:
            raise ValueError('decorator')
    return compile(root,'<patch>','exec')

def check(r,code):
    env={'__builtins__':{name:getattr(builtins,name) for name in SAFE}}
    if 'test' in r:
        symbols={'re':re,'codecs':codecs,'compat_str':str,'compat_urlparse':urllib.parse,
                 'compat_html_entities':html.entities,'compat_chr':chr}
        env.update({k:v for k,v in symbols.items() if k in r['deps'].split(', ')})
        if r.get('support'):
            env['compat_str']=str
            exec(r['support'],env)
    try:
        patch=compile_patch(code,r['name'],env)
    except Exception as exc:
        return ['rejected',str(exc)[:160]]
    try:
        exec(patch,env)
        fn=env[r['name']]
        if 'cases' in r:
            for idx,(args,want) in enumerate(r['cases']):
                value=fn(*args)
                if r['name']=='flatten':
                    value=list(value)
                if value!=want:
                    return ['fail',f'case {idx}: wrong value']
        else:
            if 'extra' in r:
                for idx,(args,want) in enumerate(r['extra']):
                    if fn(*args)!=want:
                        return ['fail',f'extra {idx}: wrong value']
                return ['pass','all checks passed']
            tests={r['name']:fn,'json':json}
            if r.get('support'):
                tests['unescapeHTML']=env['unescapeHTML']
            exec(r['test'],tests)
            tests[r['test'].split('(')[0].split()[1]](unittest.TestCase())
        return ['pass','all checks passed']
    except BaseException as e:
        return ['fail',type(e).__name__+': '+str(e)[:140]]

def judge(r,code):
    try:
        proc=subprocess.run([sys.executable,'-I','-S',str(Path(__file__).resolve()),'--worker'],
            input=json.dumps([r,code]).encode(),capture_output=True,timeout=3)
    except subprocess.TimeoutExpired:
        return ['timeout','3 seconds']
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode(errors='replace')[:500])
    return json.loads(proc.stdout)

if __name__=='__main__':
    if '--worker' in sys.argv:
        r,code=json.loads(sys.stdin.buffer.read())
        print(json.dumps(check(r,code)))
    else:
        results={}
        for r in read('learn.json')+read('bugs.json'):
            a,b=judge(r,r['buggy']),judge(r,r['fixed'])
            results[r['id']]=dict(original=a,upstream=b,checks=r['n_tests'])
            if 'test' in r:
                extra=read('extra.json')[r['id']]
                more=judge(dict(r,extra=extra),r['fixed'])
                assert more[0]=='pass',(r['id'],more)
                results[r['id']]['extra']=len(extra)
            print(r['id'],a,b,r['n_tests'],flush=True)
            assert a[0] in ('fail','timeout') and b[0]=='pass'
        Path('preflight.json').write_text(json.dumps(results,indent=2))
