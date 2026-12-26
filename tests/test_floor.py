import csv
import random
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rcafloor import data, floor
from rcafloor.heuristic import Heuristic
from rcafloor.telecom_v1 import reason_for

TEXT = "On March 4, 2021, between 18:00 and 18:30, there were two failures."


def query(truth):
    return data.Query("Bank", 0, "task_3", TEXT, truth)


class FloorTest(unittest.TestCase):
    def test_single_component(self):
        self.assertAlmostEqual(floor.expected_strict(query({"c": ["MG01"]})), 1 / 14)

    def test_two_distinct_components_either_order(self):
        self.assertAlmostEqual(floor.expected_strict(query({"c": ["MG01", "MG02"]})), 2 / 14**2)

    def test_exact_matches_simulation(self):
        q = query({"t": ["2021-03-04 18:10:00", "2021-03-04 18:11:00"],
                   "r": ["high CPU usage", "network latency"]})
        rng = random.Random(1)
        n = 400_000
        hits = sum(data.strict(q, floor.sample(q, rng)) for _ in range(n))
        self.assertAlmostEqual(floor.expected_strict(q), hits / n, delta=1e-4)

    def test_prediction_round_trip(self):
        preds = [{"c": "MG01"}, {"c": "MG02"}]
        self.assertEqual(data.strict(query({"c": ["MG02", "MG01"]}),
                                     data.parse_prediction(data.render(preds))), 1)

    def test_heuristic_finds_spike_in_synthetic_metrics(self):
        start = datetime(2021, 3, 4, 17, tzinfo=timezone(timedelta(hours=8))).timestamp()
        with tempfile.TemporaryDirectory() as tmp:
            metric = Path(tmp, "2021_03_04", "metric")
            metric.mkdir(parents=True)
            with open(metric / "metric_container.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["timestamp", "cmdb_id", "kpi_name", "value"])
                for minute in range(150):
                    for comp in ("MG01", "MG02"):
                        spike = comp == "MG02" and minute == 70  # 18:10
                        w.writerow([int(start + 60 * minute), comp, "cpu",
                                    99 if spike else 10 + minute % 3])
            pred = Heuristic("Bank", tmp).predict(query({"c": ["MG02"]}))
        self.assertEqual((pred[0]["c"], pred[0]["t"]), ("MG02", "2021-03-04 18:10:00"))

    def test_telecom_reason_rules(self):
        self.assertEqual(reason_for("db_003", "tnsping_result_time"), "db close")
        self.assertEqual(reason_for("db_003", "Sess_Connect"), "db connection limit")
        self.assertEqual(reason_for("docker_004", "container_cpu_used"), "CPU fault")
        self.assertEqual(reason_for("os_001", "Sent_errors_packets"), "network loss")


if __name__ == "__main__":
    unittest.main()
