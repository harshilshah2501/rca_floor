"""Expected strict score of a guesser that reads neither labels nor telemetry.

It knows the candidate lists, the 30-minute window and the number of failures.
Components and reasons are drawn uniformly and independently for each failure.
Time is either uniform in the window ("uniform") or the window midpoint ("midpoint").
"""
import itertools
import random
from datetime import datetime, timedelta

from .candidates import CANDIDATES
from .data import TIME_FMT, strict


def _p_slot(query, truth_ids, time_mode):
    """P(one guessed failure matches all the true failures in truth_ids at once)."""
    comps, reasons = CANDIDATES[query.split]
    p = 1.0
    for field, values in query.truth.items():
        wanted = [values[j] for j in truth_ids]
        if field == "t":
            start, end = query.window()
            times = [datetime.strptime(v, TIME_FMT) for v in wanted]
            lo = max(times) - timedelta(seconds=60)
            hi = min(times) + timedelta(seconds=60)
            if time_mode == "midpoint":
                p *= float(lo <= start + (end - start) / 2 <= hi)
            else:
                overlap = (min(hi, end) - max(lo, start)).total_seconds()
                p *= max(0.0, overlap) / (end - start).total_seconds()
        else:
            pool = [x.strip() for x in (comps if field == "c" else reasons)]
            p *= 1 / len(pool) if len(set(wanted)) == 1 and wanted[0] in pool else 0.0
    return p


def expected_strict(query, time_mode="uniform", trials=200_000, seed=0):
    k = query.k
    if k > 3:  # inclusion-exclusion over k! orderings gets too large
        rng = random.Random(seed)
        return sum(strict(query, sample(query, rng, time_mode)) for _ in range(trials)) / trials
    perms = list(itertools.permutations(range(k)))
    total = 0.0
    for size in range(1, len(perms) + 1):
        for subset in itertools.combinations(perms, size):
            p = 1.0
            for slot in range(k):
                p *= _p_slot(query, {perm[slot] for perm in subset}, time_mode)
                if not p:
                    break
            total += (-1) ** (size + 1) * p
    return total


def sample(query, rng, time_mode="uniform"):
    comps, reasons = CANDIDATES[query.split]
    start, end = query.window()
    out = []
    for _ in range(query.k):
        offset = (end - start) / 2 if time_mode == "midpoint" else (end - start) * rng.random()
        out.append({"t": (start + offset).strftime(TIME_FMT),
                    "c": rng.choice(comps).strip(), "r": rng.choice(reasons).strip()})
    return out
