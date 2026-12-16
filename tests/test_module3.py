# Owner: Abraham Teye
import os
import unittest

from core.loader import load
from core.metrics import summary
from modules.module1_fcfs_sjf import fcfs
from modules.module2_rr_priority import round_robin
from modules.module3_mlfq import context_switch_study, mlfq, parse_quanta
from tests.helpers import gantt, procs, waits

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class TestMLFQ(unittest.TestCase):
    def test_demotion_through_three_levels(self):
        r = mlfq(procs(("P1", 0, 5), ("P2", 0, 3), ("P3", 0, 8)), quanta=(2, 4, 0))
        self.assertEqual(gantt(r), [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 6),
                                    ("P1", 6, 9), ("P2", 9, 10), ("P3", 10, 16)])
        self.assertEqual(waits(r), {"P1": 4, "P2": 7, "P3": 8})

    def test_new_arrival_preempts_lower_level(self):
        r = mlfq(procs(("P1", 0, 10), ("P2", 3, 2)), quanta=(2, 4, 0))
        self.assertEqual(gantt(r), [("P1", 0, 3), ("P2", 3, 5), ("P1", 5, 12)])

    def test_boost_moves_everything_to_top(self):
        r = mlfq(procs(("P1", 0, 6), ("P2", 0, 6)), quanta=(1, 2, 0), boost_period=4)
        self.assertEqual(gantt(r), [("P1", 0, 1), ("P2", 1, 2), ("P1", 2, 4), ("P2", 4, 5),
                                    ("P1", 5, 6), ("P2", 6, 8), ("P1", 8, 9), ("P2", 9, 10),
                                    ("P1", 10, 11), ("P2", 11, 12)])
        self.assertEqual(waits(r), {"P1": 5, "P2": 6})
        boosts = [line for line in r.log if "priority boost" in line]
        self.assertEqual(len(boosts), 2)

    def test_one_level_matches_fcfs_and_round_robin(self):
        ps = load(os.path.join(DATA, "basic.csv"))
        self.assertEqual(gantt(mlfq(ps, quanta=(0,))), gantt(fcfs(ps)))
        for q in (1, 2, 4, 8):
            self.assertEqual(gantt(mlfq(ps, quanta=(q,))), gantt(round_robin(ps, quantum=q)))

    def test_edge_case_file_with_idle_gaps(self):
        r = mlfq(load(os.path.join(DATA, "edge_case.csv")))
        self.assertEqual(gantt(r), [("IDLE", 0, 3), ("P1", 3, 4), ("P2", 4, 5), ("P3", 5, 6),
                                    ("IDLE", 6, 10), ("P4", 10, 14), ("P5", 14, 15), ("P6", 15, 16)])
        self.assertEqual(waits(r), {"P1": 0, "P2": 1, "P3": 2, "P4": 0, "P5": 4, "P6": 4})
        self.assertAlmostEqual(summary(r)["utilization"], 56.25)

    def test_parse_and_validate_quanta(self):
        self.assertEqual(parse_quanta("4, 8, 0"), (4, 8, 0))
        with self.assertRaises(ValueError):
            mlfq(procs(("P1", 0, 1)), quanta=(0, 4))

    def test_bad_quanta_text_is_rejected(self):
        self.assertEqual(parse_quanta("2 4 0"), (2, 4, 0))
        self.assertEqual(parse_quanta("3,,6"), (3, 6))
        for text in ["4,a", "4,-1", "2.5"]:
            with self.assertRaises(ValueError):
                parse_quanta(text)
        with self.assertRaises(ValueError):
            mlfq(procs(("P1", 0, 1)), quanta=())
        with self.assertRaises(ValueError):
            mlfq(procs(("P1", 0, 1)), boost_period=-1)


class TestContextSwitchCost(unittest.TestCase):
    def test_fcfs_with_cost_one(self):
        r = fcfs(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)), cs_cost=1)
        self.assertEqual(gantt(r), [("P1", 0, 24), ("CS", 24, 25), ("P2", 25, 28),
                                    ("CS", 28, 29), ("P3", 29, 32)])
        self.assertEqual(r.context_switches, 2)
        self.assertEqual(waits(r), {"P1": 0, "P2": 25, "P3": 29})

    def test_no_switch_after_idle(self):
        r = fcfs(procs(("P1", 0, 2), ("P2", 5, 1)), cs_cost=3)
        self.assertEqual(gantt(r), [("P1", 0, 2), ("IDLE", 2, 5), ("P2", 5, 6)])
        self.assertEqual(r.context_switches, 0)

    def test_bad_cost_is_rejected(self):
        for cost in (-1, 1.5, "2"):
            with self.assertRaises(ValueError):
                fcfs(procs(("P1", 0, 2)), cs_cost=cost)
            with self.assertRaises(ValueError):
                mlfq(procs(("P1", 0, 2)), cs_cost=cost)

    def test_small_quantum_pays_more_overhead(self):
        ps = procs(("P1", 0, 10), ("P2", 0, 10))
        small = summary(round_robin(ps, quantum=1, cs_cost=1))
        large = summary(round_robin(ps, quantum=5, cs_cost=1))
        self.assertGreater(small["context_switches"], large["context_switches"])
        self.assertLess(small["utilization"], large["utilization"])

    def test_study_covers_every_cost_and_algorithm(self):
        rows = context_switch_study(procs(("P1", 0, 3), ("P2", 1, 2)), costs=(0, 2))
        self.assertEqual(len(rows), 2 * 6)
        self.assertEqual({r["cs_cost"] for r in rows}, {0, 2})


if __name__ == "__main__":
    unittest.main()
