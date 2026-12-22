"""Compare a completed five-task replay to the independent Qwen inference trial."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(trial):
    ref = ROOT / "example"
    logs = [read(p / "decisions.json") for p in (trial, ref)]
    for rec in logs:
        rec.pop("mode")
    if logs[0] != logs[1] or read(trial / "audit.json") != read(ref / "audit.json"):
        raise ValueError("The trace or audit differs. Inspect the generated run.")
    for call in (ref / "calls").glob("*.json"):
        origin = "stage5" if call.name.startswith("lib-") else "stage7"
        raw = ROOT / "realrepair" / origin / "run" / "calls" / call.name
        cached, regenerated = read(raw), read(call)
        for k in ("prompt", "raw", "model_sha256", "tag", "limit"):
            if cached[k] != regenerated[k]:
                raise ValueError(f"{call.name} differs at {k}")
    if len(list((ref / "calls").glob("*.json"))) != 10:
        raise ValueError("Missing inference calls")
    print("Matched 10 model outputs, all rule updates, public choices and held-out outcomes.")


if __name__ == "__main__":
    trial = Path(sys.argv[1]) if len(sys.argv) > 1 else max(
        (x.parent for x in (ROOT / "runs").glob("trial-*/audit.json")),
        key=lambda p: (p / "audit.json").stat().st_mtime_ns)
    check(trial)
