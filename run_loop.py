"""Run the small experiment directly from raw model outputs or local inference."""
import argparse
import copy
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parent
RR = ROOT / "realrepair"
S7 = RR / "stage7"
sys.path.insert(0, str(S7))
from infer7 import old, engine, read, save, public, check
from policy7 import step, mature, accepts

ARMS = ("none", "keep", "global", "select")


def generate(r, model):
    # The model sees only the public task and the actual failure on the old code.
    task = public(r)
    failure = old.trial(task, task["buggy"])
    assert failure[0] == "fail", (r["id"], failure)
    arena = {}
    for mode, tag in [("insert", "feedback1"), ("rewrite", "rewrite1")]:
        prompt = engine.ask(task, failure, True, mode)
        raw = model.run(task, tag, prompt)
        arena[mode] = engine.tryedit(task, raw, mode)
        assert arena[mode]["verdict"][0] != "timeout"
    return {"original": failure, "arena": arena}


def run(args):
    out = Path(mkdtemp(prefix="trial-", dir=ROOT / "runs"))
    fresh = None
    if args.infer:
        exe, model = map(lambda x: str(Path(x).resolve()), args.infer)
        fresh = engine.Model(argparse.Namespace(exe=exe, model=model, replay=False, out=out))
    dev = read(RR / "stage6/stream_dev.json")[10:13]
    target = read(S7 / "stream_test.json")[:2]
    assert {r["repo"] for r in dev}.isdisjoint(r["repo"] for r in target)
    # The small run starts empty. The original step numbers are metadata only.
    bank, table, local, delay, events = {}, {}, {}, {}, []
    systems = {a: dict(arm=a, state=old.new_state(), bank=bank, local=local,
                       table=table, delay=delay, train=True) for a in ARMS}
    pending = {}
    trace = dict(mode="inference" if fresh else "raw replay", events=events,
                 bank=bank, local=local, outcomes=table, delay=delay)

    def recheck(t):
        for k, (due, r) in list(pending.items()):
            if t < due:
                continue
            code = local[k]["arena"]["insert"]["code"]
            table[k]["delayed"] = [check(r, code, [v]) for v in delay[k]]
            print("  Review", k, [v[0] for v in table[k]["delayed"]], flush=True)
            del pending[k]

    def task(t, r, train):
        k = r["id"]
        model = fresh or engine.Model(argparse.Namespace(
            replay=True, out=(RR / "stage5" if train else S7) / "run"))
        local[k] = generate(r, model)
        # Potential outcomes are shared. rank() never sees a transfer's verdict.
        table.update(old.materialize([r], local, bank, False))
        if train:
            m = old.learn(r, local[k])
            if m:
                bank[k] = m
                delay[k] = r["delay"]
                pending[k] = (t + old.LAG, r)
                print("  New rule", k, m["rule"]["add"], flush=True)
        rec = dict(id=k, train=train, assertion=r["visible_code"], policies={})
        for a, s in systems.items():
            before = copy.deepcopy(s["state"])
            decision = step(s, t, r)
            if not train:
                assert before == s["state"]
            rec["policies"][a] = dict(before=before, decision=decision,
                                      after=copy.deepcopy(s["state"]))
        events.append(rec)
        sel = rec["policies"]["select"]
        print(k, "public pick:", sel["decision"]["two"]["pick"],
              "scope:", {k:v["scope"] for k,v in sel["after"]["entries"].items()}, flush=True)

    for t, r in enumerate(dev):
        recheck(t)
        task(t, r, True)
    recheck(len(dev) + old.LAG)
    for s in systems.values():
        mature(s, len(dev) + old.LAG)
        assert not s["state"]["pending"]
        s["train"] = False
    trace["frozen"] = {a:copy.deepcopy(s["state"]) for a,s in systems.items()}
    for t, r in enumerate(target):
        task(t, r, False)
    save(out / "decisions.json", trace)
    # The evaluator is invoked only after the last public choice has been stored.
    refs = {r["id"]:r for r in read(S7 / "data/tasks.json")}
    results = []
    for e in events:
        if e["train"]:
            continue
        k = e["id"]
        r = refs[k]
        assert check(r,r["fixed"],[r["visible_code"]] + r["hidden_code"])[0]=="pass"
        options = dict(local[k]["arena"], **table[k]["transfers"])
        scored = {}
        for a, p in e["policies"].items():
            pick = p["decision"]["two"]["pick"]
            if pick and pick not in scored:
                scored[pick] = [check(r, options[pick]["code"], [line])
                                for line in r["hidden_code"]]
            verdicts = scored.get(pick, [])
            passed = sum(v[0] == "pass" for v in verdicts)
            ok = bool(pick and passed == len(r["hidden_code"]))
            print(k, a, pick, "hidden", passed, "/", len(r["hidden_code"]), "strict", ok)
            results.append(dict(id=k, arm=a, pick=pick, strict=ok, hidden=verdicts))
    save(out / "audit.json", results)
    print("Saved", out)
    if not fresh:
        # Outcome assertions only. No published selection or score is used as input.
        entry = trace["frozen"]["select"]["entries"]["lib-1"]
        assert accepts(entry, "str:empty") and not accepts(entry, "str:blank")
        assert not accepts(entry, "str:text")
        assert not trace["frozen"]["global"]["entries"]["lib-1"]["active"]
        sel = [v for v in results if v["arm"] == "select"]
        assert [(v["pick"], v["strict"]) for v in sel] == [("lib-1", True), ("lib-1", False)]
        print("Replay checks passed.")


def verify_full():
    for cwd, commands in [(RR / "stage6", ["verify6.py --replay", "stress6.py --verify"]),
                          (S7, ["-m unittest test_policy7 -v", "infer7.py --replay",
                                "policy7.py --verify", "evaluate7.py --verify", "diagnose7.py --verify"])]:
        for cmd in commands:
            print(cwd.name, cmd, flush=True)
            subprocess.run([sys.executable, *cmd.split()], cwd=cwd, check=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Do not disable asserts with -O.")
    os.environ["PYTHONUTF8"] = "1"
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--infer", nargs=2, metavar=("EXE", "GGUF"), help="Run local llama.cpp from scratch")
    mode.add_argument("--full", action="store_true", help="Verify the full stage 6/7 evidence")
    args = parser.parse_args()
    if args.full:
        verify_full()
    else:
        (ROOT / "runs").mkdir(exist_ok=True)
        run(args)
