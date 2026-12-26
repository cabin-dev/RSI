"""Recheck route coverage, admissions and paired changes without running candidate code.
Usage: python audit_routes.py RSI      (standard library, assertions enabled)
"""
import csv
import json
import sys
from pathlib import Path
from collections import Counter

if not __debug__:
    raise RuntimeError("Run without -O to retain the consistency checks")
root = Path(sys.argv[1] if len(sys.argv) > 1 else "RSI")
s6 = root / "realrepair/stage6/run"
s7 = root / "realrepair/stage7/run"

def readjson(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def readcsv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def writecsv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

z = readjson(s7 / "locked.json")
marks = readjson(s6 / "audit_dev.json")["marks"]
external = readjson(s7 / "audit.json")["marks"]
assert marks.keys().isdisjoint(external)
marks.update(external)
records = readcsv(s7 / "decisions.csv")
assert len(records) == 392 and len(z["folds"]) == 17
rows = []
arms = list(z["dev"])
assert len(arms) == 7
for group, n in [("folds",23), ("previous",6), ("new",4)]:
    for arm in arms:
        events = ([e for f in z["folds"].values() for e in f[arm]]
                  if group == "folds" else z["groups"][group][arm])
        dec = {x["id"]:x for x in records if x["arm"]==arm and x["group"]==group}
        assert len(events)==len(dec)==len({e["id"] for e in events})==n
        for e in events:
            k = e["id"]
            x = dec[k]
            seq = e["steps"]
            assert seq == ([e["retrieved"], "insert"] if e["retrieved"] else ["insert","rewrite"])
            score = marks[k] # only candidates passing the public test have entries
            valid = {a for a, v in score.items() if v["strict"]}
            picked = next((a for a in seq if a in score), None)
            used = seq.index(picked)+1 if picked else len(seq)
            assert e["two"] == {"pick":picked,"used":used}
            assert (picked or "") == x["picked"] and used == int(x["attempts"])
            solved = int(picked in valid)
            assert solved == int(x["strict"])
            within = int(bool(valid.intersection(seq)))
            assert solved <= within <= int(bool(valid))
            failure = ("solved" if solved else "no_public" if not picked else
                       "no_strict" if not valid else "outside_route" if not within else "early_stop")
            rows.append(dict(group=group,arm=arm,id=k,first=seq[0],second=seq[1],
                             used=used,picked=picked,strict=solved,within=within,
                             any_valid=int(bool(valid)),valid=" ".join(sorted(valid)),status=failure))
        batch = [r for r in rows if r["group"]==group and r["arm"]==arm]
        if arm in ("select","none"):
            print(group, arm, dict(Counter(r["status"] for r in batch)),
                  "within",sum(r["within"] for r in batch),"pool",sum(r["any_valid"] for r in batch))
assert len(rows)==231
for arm in arms:
    one = [r for r in rows if r["arm"]==arm]
    assert len(set(r["id"] for r in one))==33
    assert [r["id"] for r in one if r["any_valid"] and not r["strict"]]==["text6-2"]
for arm in ("none","select"):
    print(next(r for r in rows if r["arm"]==arm and r["id"]=="text6-2"))
writecsv("routes.csv",rows)

checks = [x for x in readcsv(s7/"originals.csv") if x["phase"]=="audit"]
assert len(checks)==42
assert all(x["select"]==x["global"] for x in checks)
summary=[]
for arm in ("keep","global","block","select"):
    accept=[x for x in checks if int(x[arm])]
    reject=[x for x in checks if not int(x[arm])]
    lost=[x for x in reject if int(x["passed"]) and not int(x["original"])]
    d=dict(arm=arm,allowed=len(accept),wrong=sum(1-int(x["passed"]) for x in accept),
           blocked_pass=sum(int(x["passed"]) for x in reject),lost=len(lost),
           blocked_regressions=sum(int(x["original"]) and not int(x["passed"]) for x in reject),
           lost_checks=" | ".join(x["test"] for x in lost))
    print(d)
    summary.append(d)
writecsv("scope_audit.csv",summary)
print("Paired transfer and local outcomes",[(e["id"],e["pairs"]) for e in z["dev"]["select"]["events"] if e["pairs"]])
for arm in ("global","select","keep"):
    print(arm,[(g,[(e["id"],e["retrieved"]) for e in z["groups"][g][arm] if e["retrieved"]]) for g in ("previous","new")])
