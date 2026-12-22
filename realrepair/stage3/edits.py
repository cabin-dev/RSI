"""Exploratory: synthesize edit instances, test them, remember validated edits.
This intentionally does not import the hidden-test scorer. The operator inventory
is hand-designed after inspecting pilot failures. Revalidate on new projects.
"""
from agent3 import *
import copy
from collections import defaultdict
from difflib import unified_diff

BUDGET=4

def candidates(source):
    tree=ast.parse(source)
    func=next(n for n in tree.body if isinstance(n,ast.FunctionDef))
    seen={ast.dump(tree)}
    def emit(tag,old,new):
        x=copy.deepcopy(tree)
        class Replace(ast.NodeTransformer):
            def visit(self,n):
                if type(n)==type(old) and (n.lineno,n.col_offset)==(old.lineno,old.col_offset):
                    return new
                return super().visit(n)
        x=Replace().visit(x)
        if ast.dump(x) not in seen:
            seen.add(ast.dump(x))
            yield tag,ast.unparse(ast.fix_missing_locations(x))
    # Generic conditional return mutations. No literal copied from a test.
    for branch in [n for n in ast.walk(func) if isinstance(n,ast.If)]:
        for node in branch.body:
            if not isinstance(node,ast.Return):continue
            if isinstance(node.value,(ast.List,ast.Dict,ast.Tuple,ast.Set)):
                empty={ast.List:'[]',ast.Dict:'{}',ast.Tuple:'()',ast.Set:'set()'}[type(node.value)]
                yield from emit('empty_container',node,ast.parse('return '+empty).body[0])
            for arg in func.args.args:
                yield from emit('return_argument',node,ast.parse('return '+arg.arg).body[0])
    # Numeric identity guard; do not memorize specific values.
    for arg in func.args.args:
        x=copy.deepcopy(func)
        x.body.insert(0,ast.parse(f'if isinstance({arg.arg}, (int, float)): return {arg.arg}').body[0])
        yield from emit('numeric_guard',func,x)
    # Mutations of regex literals. Escape malformed sequences or weaken
    # one exclusion in one negated character class. Do not copy test inputs.
    for call in ast.walk(func):
        if not (isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute)
                and isinstance(call.func.value,ast.Name) and call.func.value.id=='re' and call.args):continue
        n=call.args[0]
        if not isinstance(n,ast.Constant) or not isinstance(n.value,str):continue
        pattern=n.value
        try:re.compile(pattern)
        except re.error:
            for j,c in enumerate(pattern):
                if c=='\\':
                    yield from emit('escape_pattern',n,ast.Constant(pattern[:j]+'\\'+pattern[j:]))
        for m in re.finditer(r'\[\^([^\\\]]{2,})\]',pattern):
            for j in range(m.start(1),m.end(1)):
                new=pattern[:j]+pattern[j+1:]
                try:re.compile(new)
                except re.error:continue
                yield from emit('relax_exclusion',n,ast.Constant(new))

def preference(tag,lesson):
    # Fixed vocabulary. The model supplies the actual wording, not the edits.
    keywords={'empty_container':'empty list option unset missing',
              'return_argument':'unchanged argument input',
              'numeric_guard':'number numeric integer type',
              'escape_pattern':'escape encoding decode',
              'relax_exclusion':'regex regular expression pattern'}
    return len(set(keywords[tag].split()) & set(re.findall('[a-z]+',lesson.lower())))

def main(out):
    lessons={x['id']:x for x in read(out/'lessons.json')}
    memory=defaultdict(int)
    history=[]
    for r in read('../bugs.json'):
        k=r['id']
        source=baseline(r)
        item=lessons[k]
        incident=item['feedback'][1].split(':')[0]
        rules=item['lesson'] or ''
        pool=list(candidates(source)) if rules else []
        # All policies share the immutable pool and tester, and may test
        # at most four candidates each. Cache identical executions.
        priority=lambda j:preference(pool[j][0],rules)
        dynamic=lambda j:priority(j)+memory[(incident,pool[j][0])]
        order=list(range(len(pool)))
        orders={'fixed':order,'guided':sorted(order,key=priority,reverse=True),
                'library':sorted(order,key=dynamic,reverse=True)}
        record=dict(id=k,pool_size=len(pool),arms={},attempts={})
        for arm,seq in orders.items():
            checked=[]
            selected=source
            accepted=None
            for j in seq[:BUDGET]:
                label,code=pool[j]
                if j not in record['attempts']:
                    verdict=judge(one_test(r),code)
                    assert verdict[0]!='timeout'
                    record['attempts'][j]=dict(op=label,code=code,check=verdict)
                checked.append(j)
                if record['attempts'][j]['check'][0]=='pass':
                    selected,accepted=code,j
                    break
            record['arms'][arm]=dict(checked=checked,selected=accepted,code=selected)
        selected=record['arms']['library']['selected']
        if selected is not None:
            op,code=pool[selected]
            memory[incident,op]+=1
            record['induced']=dict(condition=incident,operator=op,source=k,
                example_diff=''.join(unified_diff(source.splitlines(True),code.splitlines(True))))
        history.append(record)
        save(out/'edits.json',history)
        print(k,{a:(v['checked'],v['selected']) for a,v in record['arms'].items()},flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('run'))
    main(p.parse_args().out)
