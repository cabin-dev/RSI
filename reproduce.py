"""Replay the experiment and compare newly computed evidence with the published records."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
VERIFY = ROOT / "verification"


def run(out, label, *args):
    print(f"Running {label} ...", flush=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
    with (out / (label + ".log")).open("w", encoding="utf-8") as log:
        with subprocess.Popen([sys.executable, *args], cwd=out, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8") as proc:
            for line in proc.stdout:
                log.write(line)
                log.flush()
                print(line, end="", flush=True)
            if proc.wait():
                raise SystemExit(f"{label} failed. See {log.name}")


def read_result(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return json.load(f) if path.suffix == ".json" else list(csv.reader(f))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="Skip the full stage 6/7 replay")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Assertions must be enabled. Remove -O and unset PYTHONOPTIMIZE.")
    RUNS.mkdir(exist_ok=True)
    out = Path(mkdtemp(prefix="verification-", dir=RUNS))
    print("Verification output:", out, flush=True)
    before = set(RUNS.glob("trial-*"))
    run(out, "loop", ROOT / "run_loop.py")
    created = set(RUNS.glob("trial-*")) - before
    if len(created) != 1:
        raise SystemExit("Expected one new trial. Run one reproduction at a time.")
    trial = created.pop()
    run(out, "check_run", ROOT / "check_run.py", trial)
    if not args.quick:
        run(out, "full_replay", ROOT / "run_loop.py", "--full")
    run(out, "audit_pool", VERIFY / "audit_pool.py", ROOT)
    run(out, "audit_routes", VERIFY / "audit_routes.py", ROOT)
    run(out, "verify_feedback", VERIFY / "verify_feedback.py", ROOT, trial)
    for name in ("pool_by_task.csv", "routes.csv", "scope_audit.csv", "feedback_check.json"):
        reference = VERIFY / "expected" / name
        if read_result(out / name) != read_result(reference):
            raise SystemExit(f"Mismatch: compare {out / name} with {reference}")
        print("Matched", name)
    print("QUICK PASS (full replay skipped)" if args.quick else "FULL PASS")
    print("Trial:", trial)
    print("Verification output:", out)


if __name__ == "__main__":
    main()
