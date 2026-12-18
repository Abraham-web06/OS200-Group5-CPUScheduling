# Owner: Seth Nimako-Agyeman
import os
import tempfile
import unittest

from core.compare import ALGORITHMS, comparison_table, run_all
from core.loader import load
from core.metrics import summary, validate
from core.process import Process

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class TestLoader(unittest.TestCase):
    def test_all_data_files_load_and_run(self):
        for name in os.listdir(DATA):
            with self.subTest(file=name):
                ps = load(os.path.join(DATA, name))
                for r in run_all(ps):
                    validate(r)

    def test_csv_and_json_give_same_processes(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "p.csv")
            json_path = os.path.join(tmp, "p.json")
            with open(csv_path, "w") as fh:
                fh.write("PID, Arrival_Time, Burst_Time\nP1,0,5\nP2,2,3\n")
            with open(json_path, "w") as fh:
                fh.write('[{"pid":"P1","arrival":0,"burst":5},{"pid":"P2","arrival":2,"burst":3}]')
            self.assertEqual(load(csv_path), load(json_path))

    def test_bad_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for content in ("pid,arrival,burst\nP1,0,0\n",
                            "pid,arrival,burst\nP1,-1,3\n",
                            "pid,arrival,burst\nP1,0,2\nP1,1,2\n",
                            "pid,arrival\nP1,0\n"):
                path = os.path.join(tmp, "bad.csv")
                with open(path, "w") as fh:
                    fh.write(content)
                with self.subTest(content=content), self.assertRaises(ValueError):
                    load(path)


class TestComparison(unittest.TestCase):
    def test_every_algorithm_in_one_table(self):
        ps = [Process("P1", 0, 8, 3), Process("P2", 1, 4, 1), Process("P3", 2, 9, 4)]
        results = run_all(ps, quantum=3)
        self.assertEqual([r.algorithm for r in results][:4], ["FCFS", "SJF", "SRTF", "RR"])
        self.assertEqual(len(results), len(ALGORITHMS))
        table = comparison_table(results)
        for name in ("FCFS", "SJF", "SRTF", "RR (q=3)", "MLFQ"):
            self.assertIn(name, table)

    def test_metrics_formulas(self):
        ps = [Process("P1", 0, 24), Process("P2", 0, 3), Process("P3", 0, 3)]
        s = summary(run_all(ps, selected=["FCFS"])[0])
        self.assertAlmostEqual(s["avg_turnaround"], 27.0)
        self.assertAlmostEqual(s["avg_response"], 17.0)
        self.assertAlmostEqual(s["utilization"], 100.0)

    def test_max_waiting_shows_starvation(self):
        from modules.module2_rr_priority import priority
        ps = load(os.path.join(DATA, "starvation.csv"))
        self.assertEqual(summary(priority(ps, aging_interval=0))["max_waiting"], 15)
        self.assertEqual(summary(priority(ps, aging_interval=2))["max_waiting"], 6)


    def test_unknown_setting_lists_valid_ones(self):
        ps = [Process("P1", 0, 2)]
        with self.assertRaises(ValueError) as e:
            run_all(ps, quantm=3)
        self.assertIn("quantum", str(e.exception))
        with self.assertRaises(ValueError):
            run_all(ps, selected=["LIFO"])


if __name__ == "__main__":
    unittest.main()
