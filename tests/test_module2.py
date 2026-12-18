# Owner: Seth Nimako-Agyeman
import os
import unittest

from core.loader import load
from modules.module2_rr_priority import priority, round_robin
from tests.helpers import avg_wait, gantt, procs, waits

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class TestRoundRobin(unittest.TestCase):
    def test_textbook_example_q4(self):
        r = round_robin(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)), quantum=4)
        self.assertEqual(gantt(r), [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 30)])
        self.assertEqual(waits(r), {"P1": 6, "P2": 4, "P3": 7})
        self.assertAlmostEqual(avg_wait(r), 17 / 3)

    def test_new_arrival_goes_before_preempted_process(self):
        r = round_robin(procs(("P1", 0, 4), ("P2", 1, 2)), quantum=2)
        self.assertEqual(gantt(r), [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 6)])

    def test_large_quantum_behaves_like_fcfs(self):
        ps = procs(("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 1))
        r = round_robin(ps, quantum=100)
        self.assertEqual(gantt(r), [("P1", 0, 5), ("P2", 5, 8), ("P3", 8, 9)])

    def test_same_arrival_file_q4(self):
        r = round_robin(load(os.path.join(DATA, "same_arrival.json")), quantum=4)
        self.assertEqual(gantt(r), [("P1", 0, 4), ("P2", 4, 5), ("P3", 5, 7), ("P4", 7, 8),
                                    ("P5", 8, 12), ("P1", 12, 16), ("P5", 16, 17), ("P1", 17, 19)])
        self.assertEqual(waits(r), {"P1": 9, "P2": 4, "P3": 5, "P4": 7, "P5": 12})
        self.assertAlmostEqual(avg_wait(r), 7.4)

    def test_invalid_quantum(self):
        with self.assertRaises(ValueError):
            round_robin(procs(("P1", 0, 1)), quantum=0)


class TestPriority(unittest.TestCase):
    TEXTBOOK = (("P1", 0, 10, 3), ("P2", 0, 1, 1), ("P3", 0, 2, 4),
                ("P4", 0, 1, 5), ("P5", 0, 5, 2))

    def test_textbook_example_no_aging(self):
        r = priority(procs(*self.TEXTBOOK), aging_interval=0)
        self.assertEqual([s[0] for s in gantt(r)], ["P2", "P5", "P1", "P3", "P4"])
        self.assertAlmostEqual(avg_wait(r), 8.2)

    def test_aging_changes_the_order(self):
        ps = procs(("P1", 0, 4, 1), ("P2", 0, 1, 3), ("P3", 3, 1, 2))
        no_aging = priority(ps, aging_interval=0)
        self.assertEqual(gantt(no_aging), [("P1", 0, 4), ("P3", 4, 5), ("P2", 5, 6)])
        aged = priority(ps, aging_interval=1)
        self.assertEqual(gantt(aged), [("P1", 0, 4), ("P2", 4, 5), ("P3", 5, 6)])

    def test_preemptive(self):
        r = priority(procs(("P1", 0, 5, 3), ("P2", 2, 1, 1)), preemptive=True)
        self.assertEqual(gantt(r), [("P1", 0, 2), ("P2", 2, 3), ("P1", 3, 6)])

    def test_aging_lets_a_waiting_process_preempt(self):
        ps = procs(("P1", 0, 6, 2), ("P2", 0, 2, 4))
        plain = priority(ps, aging_interval=0, preemptive=True)
        self.assertEqual(gantt(plain), [("P1", 0, 6), ("P2", 6, 8)])
        aged = priority(ps, aging_interval=1, preemptive=True)
        self.assertEqual(gantt(aged), [("P1", 0, 3), ("P2", 3, 5), ("P1", 5, 8)])
        self.assertEqual(waits(aged), {"P1": 2, "P2": 3})

    def test_aging_prevents_starvation(self):
        ps = procs(("L", 0, 4, 3), ("H1", 0, 3, 1), ("H2", 3, 3, 1), ("H3", 6, 3, 1),
                   ("H4", 9, 3, 1), ("H5", 12, 3, 1))
        starved = waits(priority(ps, aging_interval=0))["L"]
        aged = waits(priority(ps, aging_interval=2))["L"]
        self.assertEqual(starved, 15)
        self.assertEqual(aged, 6)


if __name__ == "__main__":
    unittest.main()
