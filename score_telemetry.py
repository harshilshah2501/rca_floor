"""Score the no-AI Telecom baselines against the agent and the guessing floor."""
import csv
import hashlib
from pathlib import Path

from rcafloor import data, floor
from rcafloor.heuristic import Heuristic
from rcafloor.telecom_v1 import TelecomV1
from run import bootstrap_ci

HERE = Path(__file__).parent
BASE = HERE / "data" / "dataset" / "Telecom"

queries = data.from_query_csv(BASE / "query.csv", "Telecom")
with open(HERE / "data" / "archive" / "agent-Telecom.csv", newline="") as f:
    agent = [data.parse_prediction(r["prediction"])
             for r in sorted(csv.DictReader(f), key=lambda r: float(r["row_id"]))]
runs = {"agent": agent}
for name, cls in (("z-score v0", Heuristic), ("rules v1", TelecomV1)):
    model = cls("Telecom", BASE / "telemetry")
    runs[name] = [model.predict(q) for q in queries]

frozen = hashlib.sha256((HERE / "rcafloor" / "telecom_v1.py").read_bytes()).hexdigest()[:12]
print("telecom_v1.py", frozen)
scores = {n: [data.strict(q, p) for q, p in zip(queries, ps)] for n, ps in runs.items()}
print(f"{'method':<16}{'strict':>8}{'component':>11}{'reason':>8}{'time':>8}")
for name, preds in runs.items():
    cols = []
    for field in "crt":
        hits = [data.strict(data.Query(q.split, q.row, q.task, q.instruction,
                                       {field: q.truth[field]}), p)
                for q, p in zip(queries, preds) if field in q.truth]
        cols.append(f"{sum(hits)}/{len(hits)}")
    print(f"{name:<16}{sum(scores[name]) / len(queries):>8.2%}{cols[0]:>11}{cols[1]:>8}{cols[2]:>8}")
guess = [floor.expected_strict(q, "midpoint") for q in queries]
print(f"{'guessing floor':<16}{sum(guess) / len(queries):>8.2%}")
for name in ("z-score v0", "rules v1"):
    for other, ref in (("floor", guess), ("agent", scores["agent"])):
        lo, hi = bootstrap_ci([a - b for a, b in zip(scores[name], ref)])
        print(f"{name} - {other}: 95% CI [{lo:+.2%}, {hi:+.2%}]")

(HERE / "results").mkdir(exist_ok=True)
for name, preds in runs.items():
    if name != "agent":
        with open(HERE / "results" / f"telecom-{name.replace(' ', '-')}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["row_id", "prediction"])
            w.writerows((i, data.render(p)) for i, p in enumerate(preds))
