"""Telemetry baseline v0 (no AI): robust z-score over metrics. Kept as first scored.

Ranks (component, minute) by robust z-score of container/node metrics inside the
query window against the rest of the same day. No labels are read. The reason is
drawn at random. Known weakness: a series with zero MAD saturates the score.
See telecom_v1.py for the second attempt.
"""
import csv
import random
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .candidates import CANDIDATES
from .data import TIME_FMT

CST = timezone(timedelta(hours=8))  # OpenRCA telemetry is UTC+8


def _series(day_dir):
    """(component, kpi) -> [(epoch seconds, value)] from the metric CSVs."""
    out = defaultdict(list)
    for path in sorted(Path(day_dir, "metric").glob("metric_*.csv")):
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                comp = row.get("cmdb_id")
                kpi = row.get("kpi_name") or row.get("name")
                if not comp or not kpi or "value" not in row:
                    continue  # service-level wide tables are skipped for now
                if path.name == "metric_container.csv" and "." in comp:
                    comp = comp.split(".", 1)[1]  # Market: node-1.adservice-0
                try:
                    ts, value = float(row["timestamp"]), float(row["value"])
                except (TypeError, ValueError):
                    continue
                out[comp, kpi].append((ts / 1000 if ts > 1e11 else ts, value))
    return out


class Heuristic:
    def __init__(self, split, telemetry_dir):
        self.split, self.root, self._cache = split, Path(telemetry_dir), {}

    def predict(self, query, seed=0):
        start, end = query.window()
        day = start.strftime("%Y_%m_%d")
        if day not in self._cache:
            self._cache = {day: _series(self.root / day)}  # one day in memory
        lo, hi = (d.replace(tzinfo=CST).timestamp() for d in (start, end))
        comps, reasons = CANDIDATES[self.split]
        best = {}  # component -> (score, timestamp)
        for (comp, _), points in self._cache[day].items():
            inside = [(t, v) for t, v in points if lo <= t <= hi]
            outside = [v for t, v in points if not lo <= t <= hi]
            if comp not in comps or not inside or len(outside) < 30:
                continue
            med = statistics.median(outside)
            mad = statistics.median(abs(v - med) for v in outside) or 1e-9
            score, ts = max((min(abs(v - med) / mad, 1e6), t) for t, v in inside)
            if score > best.get(comp, (0, 0))[0]:
                best[comp] = (score, ts)
        rng = random.Random(seed + query.row)
        top = sorted(best, key=lambda c: -best[c][0])[: query.k]
        return [{"t": datetime.fromtimestamp(best[c][1], CST).strftime(TIME_FMT),
                 "c": c, "r": rng.choice(reasons).strip()} for c in top]
