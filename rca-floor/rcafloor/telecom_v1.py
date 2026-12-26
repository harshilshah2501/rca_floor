"""Telecom rules, no AI. FROZEN before first scoring: do not tune on the 51 labels.

Designed from the metric files and the candidate reason names only:
  * scale = max(1.4826*MAD, mean abs deviation, 1% of |median|, 0.001), because many series
    have MAD 0 and would otherwise turn any blip into an infinite score; z is capped at 50
  * component score = sum of its 3 highest KPI peaks inside the window
  * time = first minute where the component's top KPI reaches half of its peak
  * reason = keyword rule on the top KPI (below)
"""
import re
import statistics
from datetime import datetime

from .candidates import CANDIDATES
from .data import TIME_FMT
from .heuristic import CST, Heuristic, _series


def reason_for(component, kpi):
    if component.startswith("db_"):
        return "db close" if re.search("tnsping|On_Off", kpi, re.I) else "db connection limit"
    if re.search("cpu|Processor_load", kpi, re.I):
        return "CPU fault"
    if re.search("error|queue", kpi, re.I):
        return "network loss"
    return "network delay"


class TelecomV1(Heuristic):
    def predict(self, query, seed=0):
        start, end = query.window()
        day = start.strftime("%Y_%m_%d")
        if day not in self._cache:
            self._cache = {day: _series(self.root / day)}
        lo, hi = (d.replace(tzinfo=CST).timestamp() for d in (start, end))
        peaks = {}  # component -> [(peak z, kpi, onset)]
        for (comp, kpi), points in self._cache[day].items():
            inside = sorted((t, v) for t, v in points if lo <= t <= hi)
            outside = [v for t, v in points if not lo <= t <= hi]
            if comp not in CANDIDATES[self.split][0] or not inside or len(outside) < 30:
                continue
            med = statistics.median(outside)
            dev = [abs(v - med) for v in outside]
            scale = max(1.4826 * statistics.median(dev), statistics.fmean(dev),
                        0.01 * abs(med), 0.001)
            z = [(t, min(abs(v - med) / scale, 50)) for t, v in inside]
            peak = max(s for _, s in z)
            onset = next(t for t, s in z if s >= peak / 2)
            peaks.setdefault(comp, []).append((peak, kpi, onset))
        if not peaks:
            return []
        ranked = sorted(peaks, key=lambda c: (-sum(p for p, _, _ in sorted(peaks[c])[-3:]), c))
        out = []
        for comp in ranked[: query.k]:
            _, kpi, onset = max(peaks[comp])
            out.append({"t": datetime.fromtimestamp(onset, CST).strftime(TIME_FMT),
                        "c": comp, "r": reason_for(comp, kpi)})
        return out
