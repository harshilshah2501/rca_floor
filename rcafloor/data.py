"""Load queries and score predictions the way OpenRCA's main/evaluate.py does."""
import csv
import itertools
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from .candidates import CANDIDATES

TIME_FMT = "%Y-%m-%d %H:%M:%S"
FIELDS = {"task_1": "t", "task_2": "r", "task_3": "c", "task_4": "tr",
          "task_5": "tc", "task_6": "cr", "task_7": "tcr"}
_PATTERNS = {
    "c": r"The (?:\d+-th|only) predicted root cause component is ([^\n]+)",
    "r": r"The (?:\d+-th|only) predicted root cause reason is ([^\n]+)",
    "t": r"The (?:\d+-th|only) root cause occurrence time is within 1 minutes \(i.e., <=1min\) of ([^\n]+)",
}
_KEYS = {"t": "root cause occurrence datetime", "c": "root cause component",
         "r": "root cause reason"}


@dataclass
class Query:
    split: str
    row: int
    task: str
    instruction: str
    truth: dict  # field letter -> list of values, one per failure

    @property
    def k(self):
        return len(next(iter(self.truth.values())))

    def window(self):
        """(start, end) of the 30-minute window named in the instruction, or None."""
        clocks = re.findall(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", self.instruction)
        date = re.search(r"(January|February|March|April|May|June|July|August|September|October|"
                         r"November|December) (\d{1,2}), (\d{4})", self.instruction)
        if len(clocks) < 2 or not date:
            return None
        day = datetime.strptime(" ".join(date.groups()), "%B %d %Y")
        start, end = (day.replace(hour=int(h), minute=int(m)) for h, m in clocks[:2])
        if end <= start:
            end += timedelta(days=1)
        return start, end


def from_query_csv(path, split):
    """Full benchmark: dataset/<system>/query.csv from the OpenRCA download."""
    out = []
    with open(path, newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            found = {k: re.findall(p, row["scoring_points"]) for k, p in _PATTERNS.items()}
            out.append(Query(split, i, row["task_index"], row["instruction"],
                             {k: [s.strip() for s in v] for k, v in found.items() if v}))
    return out


def from_archive(path, split):
    """Offline subset rebuilt from rca/archive/agent-*.csv: SINGLE-failure rows only.

    The archive keeps scoring values as de-duplicated sets (passed/failed), so the
    pairing of fields in multi-failure rows cannot be recovered from it.
    Returns (queries, predictions, stored_scores, total_rows).
    """
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    queries, preds, stored = [], [], []
    reasons = {r.strip() for r in CANDIDATES[split][1]}
    for i, row in enumerate(rows):
        values = [v.strip() for v in (row["passed"] + "\n" + row["failed"]).split("\n") if v.strip()]
        truth = {}
        for v in values:
            key = ("t" if re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", v)
                   else "r" if v in reasons else "c")
            truth.setdefault(key, []).append(v)
        single = re.search(r"\b(?:a|one|1|single) (?:single )?(?:failure|fault)\b",
                           row["instruction"], re.I)
        if single and set(truth) == set(FIELDS[row["task_index"]]) \
                and all(len(v) == 1 for v in truth.values()):
            queries.append(Query(split, i, row["task_index"], row["instruction"], truth))
            preds.append(row["prediction"])
            stored.append(float(row["score"]))
    return queries, preds, stored, len(rows)


def parse_prediction(text):
    pattern = (r'{\s*(?:"root cause occurrence datetime":\s*"(.*?)")?,?\s*'
               r'(?:"root cause component":\s*"(.*?)")?,?\s*'
               r'(?:"root cause reason":\s*"(.*?)")?\s*}')
    return [dict(zip("tcr", m)) for m in re.findall(pattern, text)]


def _match(field, guess, truth):
    if field != "t":
        return guess == truth
    try:
        delta = datetime.strptime(guess, TIME_FMT) - datetime.strptime(truth, TIME_FMT)
    except ValueError:
        return False
    return abs(delta.total_seconds()) <= 60


def strict(query, preds):
    """1 if some ordering of the predictions matches every asked field."""
    if len(preds) != query.k:
        return 0
    return int(any(
        all(_match(f, p[f], v[i]) for f, v in query.truth.items() for i, p in enumerate(perm))
        for perm in itertools.permutations(preds)))


def render(preds):
    body = ", ".join(
        f'"{i}": {{' + ", ".join(f'"{_KEYS[f]}": "{p[f]}"' for f in "tcr" if f in p) + "}"
        for i, p in enumerate(preds, 1))
    return "{" + body + "}"
