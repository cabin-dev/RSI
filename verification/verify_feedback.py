"""Audit the stored five-task loop and intervene on review feedback, not test scores.

Run 'python verify_feedback.py RSI' beside the extracted repository. Pass a second
argument pointing to a completed runs/trial-* directory to audit a fresh replay.
This executes the project's own tests on local Python function slices. Use the
same isolated, offline environment as the submitted experiment. No model required.
The extra input is a post-hoc mechanism probe. Never include it in benchmark scores.
"""
from pathlib import Path
from collections import Counter
import copy
import csv
import json
import sys

if not __debug__:
    raise SystemExit("Do not disable assertions")
root = Path(sys.argv[1] if len(sys.argv) > 1 else "RSI").resolve()
s7 = root / "realrepair" / "stage7"
sys.path.insert(0, str(s7))
from policy7 import old, step, rank, read
from infer7 import check

trial = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "example"
d = read(trial / "decisions.json")
events = d["events"]
assert [e["id"] for e in events] == ["lib-1","lib-2","lib-3","beets7","nanobot7"]
assert [e["train"] for e in events] == [True,True,True,False,False]
dev = read(root/"realrepair/stage6/stream_dev.json")[10:13]
targets = read(s7/"stream_test.json")[:2]
k = "lib-1"
rule = old.learn(dev[0], d["local"][k])
assert d["bank"] == {k:rule}
assert old.bind(rule, dev[0]) == d["local"][k]["arena"]["insert"]["code"]
assert old.trial(dev[0], dev[0]["buggy"])[0] == "fail"
assert old.trial(dev[0], old.bind(rule,dev[0]))[0] == "pass"
review = [check(dev[0],old.bind(rule,dev[0]),[line]) for line in dev[0]["delay"]]
assert [v[0] for v in review]==["fail","fail"]
assert d["delay"][k] == dev[0]["delay"]
for arm in ("none","keep","select","global"):
    state = old.new_state()
    for i,(row,event) in enumerate(zip(dev+targets,events)):
        p=event["policies"][arm]
        assert state == p["before"]
        system=dict(arm=arm,state=state,bank=d["bank"],table=d["outcomes"],
                    local=d["local"],delay=d["delay"],train=i<3)
        log=step(system,i if i<3 else i-3,row)
        assert log==p["decision"] and state==p["after"]
        if i>=2:
            assert state==d["frozen"][arm]
    assert not state["pending"]

# Reproduce the third round twice from the identical pre-review state.
# Set only the two review status flags to pass for a counterfactual control.
def intervene(force_pass):
    tab=copy.deepcopy(d["outcomes"])
    tab[k]["delayed"]=[["pass",*v[1:]] if force_pass else list(v) for v in review]
    system=dict(arm="select",state=copy.deepcopy(events[2]["policies"]["select"]["before"]),
                bank=d["bank"],local=d["local"],table=tab,delay=d["delay"],train=True)
    step(system,2,dev[2])
    return system["state"]

real = intervene(False)
control = intervene(True)
assert real==d["frozen"]["select"]
assert real["entries"][k]["allow"]==["str:empty"]
assert real["entries"][k]["scope"]=="only" and control["entries"][k]["scope"]=="all"
assert not real["pending"] and not control["pending"]

# Audit every original policy decision. 'ranked.reason' alone is insufficient:
# the scope check can overwrite a pre-existing type-contract rejection.
z=read(s7/"run/locked.json")
batches={"online":{a:v["events"] for a,v in z["dev"].items()},
         "folds":{a:[v for fold in z["folds"].values() for v in fold[a]] for a in z["dev"]},
         **z["groups"]}
data=[]
for group,table in batches.items():
    for idx,a in enumerate(table["select"]):
        def compare(arm):
            b=table[arm][idx]
            assert a["id"]==b["id"]
            return int(any(a[x]!=b[x] for x in ["retrieved","steps","two"]))
        data.append(dict(group=group,id=a["id"],keep=compare("keep"),none=compare("none"),
                         global_retire=compare("global"),block=compare("block")))
assert len(data)==56
counts={field:sum(r[field] for r in data) for field in ("keep","none","global_retire","block")}
assert counts==dict(keep=0,none=7,global_retire=2,block=0)
assert [r["id"] for r in data if r["global_retire"]]==["beets7","nanobot7"]

# Same target function and contract. A new leading-space input probes a
# previously untested retrieval context. It is not a new defect or model call.
additional=copy.deepcopy(targets[1])
line="self.assertEqual(_split_message(' xyzuv', 4), [' xyz', 'uv'])"
additional.update(visible_code=line,test='def test_one(self):\n    '+line)
ref=next(q for q in read(s7/"data/tasks.json") if q["id"]=="nanobot7")
assert line not in ref["hidden_code"] and line !=ref["visible_code"]
probes=[]
for row in [*targets,additional]:
    original=old.trial(row,row["buggy"])
    assert original[0]=="fail"
    patch=old.bind(rule,row)
    transfer=old.trial(row,patch)[0]
    if row is additional:
        assert old.trial(row,ref["fixed"])[0]=="pass"
    assert old.compatible(rule,row) and old.applicable(rule,row,dict(original=original))
    record=dict(id=row["id"],assertion=row["visible_code"],old=original[0],transfer=transfer)
    for label,state in [("observed",real),("forced_pass",control),("keep",d["frozen"]["keep"]),
                        ("retire",d["frozen"]["global"])]:
        # Identical selection function and original exception. No patch or test
        # verdict is supplied to rank().
        _,pick=rank(copy.deepcopy(state),"select",row,dict(original=original),d["bank"])
        record[label]=pick
    assert record["forced_pass"]==record["keep"]==k
    assert record["retire"] is None
    assert record["observed"]==(None if row is additional else k)
    assert transfer==("fail" if row is additional else "pass")
    probes.append(record)
out=dict(original_decision_counts=dict(Counter(r["group"] for r in data)),
         differences_vs_select=counts,decisions=data,probes=probes,
         observed_entry=real["entries"][k],control_entry=control["entries"][k])
Path("feedback_check.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print("State continuity, decision replay and freeze verified.")
print("Differences vs select, 56 decision points:",counts)
for p in probes:print(p)
