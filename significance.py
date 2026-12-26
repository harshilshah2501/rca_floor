"""Exact test: how likely is guessing alone to pass at least as many queries as the agent?

Under guessing, query i passes with probability p_i (the midpoint floor), independently,
so the number of passes follows a Poisson-binomial distribution.
"""
import csv
from pathlib import Path

from rcafloor import data, floor
from rcafloor.candidates import CANDIDATES

HERE = Path(__file__).parent


def tail(probs, observed):
    """P(number of successes >= observed)."""
    dist = [1.0]
    for p in probs:
        dist = [(dist[i] if i < len(dist) else 0) * (1 - p) + (dist[i - 1] * p if i else 0)
                for i in range(len(dist) + 1)]
    return sum(dist[observed:])


def main():
    groups = {}
    for split in CANDIDATES:
        base = HERE / "data" / "dataset" / split.replace("Market-", "Market/")
        queries = data.from_query_csv(base / "query.csv", split)
        with open(HERE / "data" / "archive" / f"agent-{split}.csv", newline="") as f:
            rows = sorted(csv.DictReader(f), key=lambda r: float(r["row_id"]))
        passed = [data.strict(q, data.parse_prediction(r["prediction"])) for q, r in zip(queries, rows)]
        probs = [floor.expected_strict(q, "midpoint") for q in queries]
        groups[split] = (passed, probs)
    market = [groups[s] for s in ("Market-cloudbed-1", "Market-cloudbed-2")]
    groups["Market (both)"] = tuple(sum(x, []) for x in zip(*market))
    groups["ALL"] = tuple(sum(x, []) for x in zip(*[groups[s] for s in CANDIDATES]))
    print(f"{'group':<20}{'n':>5}{'passed':>8}{'expected by guessing':>23}{'p-value':>10}")
    for name, (passed, probs) in groups.items():
        print(f"{name:<20}{len(passed):>5}{sum(passed):>8}{sum(probs):>23.2f}{tail(probs, sum(passed)):>10.2g}")


if __name__ == "__main__":
    main()
