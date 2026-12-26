"""Reproduce the review's retrospective decomposition using immutable published logs.

Run: python audit_pool.py path/to/RSI
No model, network, generated-code execution, or third-party packages needed.
"""
import csv
import json
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve() / "realrepair"
six, seven = [root / stage / "run" for stage in ("stage6", "stage7")]

def load(path):
    return json.loads(path.read_text(encoding="utf8"))

with (seven/"decisions.csv").open(encoding="utf8") as f:
    rows = list(csv.DictReader(f))
dev = load(six / "audit_dev.json")["marks"]
test = load(seven / "audit.json")["marks"]
assert len(rows)==392
choices=[]
for group, count in [("folds",23),("previous",6),("new",4)]:
    target = [x for x in rows if x["group"]==group and x["arm"]=="select"]
    assert len(target)==len({x["id"] for x in target})==count
    ids = {x["id"] for x in target}
    marks = dev if group=="folds" else test
    correct = {k:{op for op,item in marks[k].items() if item["strict"]} for k in ids}
    local = {k for k in ids if correct[k] & {"insert","rewrite"}}
    transfer = {k for k in ids if correct[k] - {"insert","rewrite"}}
    any_ok = local | transfer
    actual = {x["id"] for x in target if int(x["strict"])}
    for x in target:
        k=x["id"]
        assert int(x["strict"])==int(x["picked"] in correct[k])
        choices.append([group,k,x["picked"],int(k in actual),int(k in local),int(k in transfer),
                        " ".join(sorted(correct[k]))])
    assert actual <= any_ok
    for a in {x["arm"] for x in rows}:
        assert actual=={x["id"] for x in rows if x["group"]==group and x["arm"]==a and int(x["strict"])}
    print(group, "n", count, "local",len(local), "transfer",len(transfer),
          "union", len(any_ok), "selected",len(actual), "no_solution",len(ids-any_ok),
          "missed", sorted(any_ok-actual),"transfer_only",sorted(transfer-local))
    print("  successful transfer targets",sorted(transfer))
with open("pool_by_task.csv","w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f)
    w.writerow(["group","id","picked","actual","local_success_exists","transfer_success_exists","strict_options"])
    w.writerows(choices)
for k in ("text6-2","beets7","nanobot7"):
    print(k, {j:(v["base"],v["strict"]) for j,v in test[k].items()})
