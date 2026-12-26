"""Compare the RCA-agent with label-free floors.

  python3 run.py                      offline, single-failure subset from the archive
  python3 run.py --dataset DIR        all queries from the OpenRCA dataset/ folder
  add --heuristic                     also run the telemetry baseline (needs --dataset)
"""
import argparse
import csv
import random
from pathlib import Path

from rcafloor import data, floor
from rcafloor.candidates import CANDIDATES
from rcafloor.heuristic import Heuristic

HERE = Path(__file__).parent


def bootstrap_ci(diffs, n=5000, seed=0):
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--dataset", type=Path)
    ap.add_argument("--heuristic", action="store_true")
    args = ap.parse_args()
    if args.heuristic and not args.dataset:
        ap.error("--heuristic needs --dataset")

    everything = []
    for split in CANDIDATES:
        archive = HERE / "data" / "archive" / f"agent-{split}.csv"
        if args.dataset:
            base = args.dataset / split.replace("Market-", "Market/")
            queries = data.from_query_csv(base / "query.csv", split)
            with open(archive, newline="") as f:
                rows_ = sorted(csv.DictReader(f), key=lambda r: float(r["row_id"]))
            preds = [r["prediction"] for r in rows_]
            stored = [float(r["score"]) for r in rows_]
            total = len(queries)
            assert len(preds) == total, f"{split}: archive and query.csv row counts differ"
        else:
            queries, preds, stored, total = data.from_archive(archive, split)
        agent = [data.strict(q, data.parse_prediction(p)) for q, p in zip(queries, preds)]
        bad = sum(a != int(s == 1) for a, s in zip(agent, stored))
        assert not bad, f"{split}: {bad} rows disagree with the archive's stored score"
        rows = {
            "agent": agent,
            "uniform": [floor.expected_strict(q, "uniform") for q in queries],
            "midpoint": [floor.expected_strict(q, "midpoint") for q in queries],
        }
        if args.heuristic:
            h = Heuristic(split, base / "telemetry")
            rows["heuristic"] = [data.strict(q, h.predict(q)) for q in queries]
        everything.append((split, total, rows))

    merged = {name: sum((r[name] for _, _, r in everything), []) for name in everything[0][2]}
    everything.append(("ALL", sum(t for _, t, _ in everything), merged))

    names = list(merged)
    print(f"{'split':<20}{'n/total':>9}" + "".join(f"{n:>11}" for n in names)
          + "   agent - midpoint (95% bootstrap CI)")
    for split, total, rows in everything:
        n = len(rows["agent"])
        lo, hi = bootstrap_ci([a - b for a, b in zip(rows["agent"], rows["midpoint"])])
        print(f"{split:<20}{f'{n}/{total}':>9}"
              + "".join(f"{sum(rows[x]) / n:>11.2%}" for x in names)
              + f"   [{lo:+.2%}, {hi:+.2%}]")


if __name__ == "__main__":
    main()
