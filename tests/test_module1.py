# Owner: Richard Odoom
import unittest

from modules.module1_fcfs_sjf import fcfs, sjf, srtf
from tests.helpers import avg_wait, gantt, procs, waits


class TestFCFS(unittest.TestCase):
    def test_textbook_convoy_example(self):
        r = fcfs(procs(("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)))
        self.assertEqual(gantt(r), [("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)])
        self.assertEqual(waits(r), {"P1": 0, "P2": 24, "P3": 27})
        self.assertAlmostEqual(avg_wait(r), 17.0)

    def test_idle_gap_before_first_arrival(self):
        r = fcfs(procs(("P1", 2, 3)))
        self.assertEqual(gantt(r), [("IDLE", 0, 2), ("P1", 2, 5)])
        self.assertEqual(waits(r), {"P1": 0})

    def test_equal_arrivals_keep_input_order(self):
        r = fcfs(procs(("B", 0, 1), ("A", 0, 1)))
        self.assertEqual([s[0] for s in gantt(r)], ["B", "A"])


class TestSJF(unittest.TestCase):
    def test_textbook_example(self):
        r = sjf(procs(("P1", 0, 6), ("P2", 0, 8), ("P3", 0, 7), ("P4", 0, 3)))
        self.assertEqual(gantt(r), [("P4", 0, 3), ("P1", 3, 9), ("P3", 9, 16), ("P2", 16, 24)])
        self.assertAlmostEqual(avg_wait(r), 7.0)

    def test_non_preemptive(self):
        r = sjf(procs(("P1", 0, 5), ("P2", 1, 1)))
        self.assertEqual(gantt(r), [("P1", 0, 5), ("P2", 5, 6)])


class TestSRTF(unittest.TestCase):
    def test_textbook_example(self):
        r = srtf(procs(("P1", 0, 8), ("P2", 1, 4), ("P3", 2, 9), ("P4", 3, 5)))
        self.assertEqual(gantt(r), [("P1", 0, 1), ("P2", 1, 5), ("P4", 5, 10),
                                    ("P1", 10, 17), ("P3", 17, 26)])
        self.assertEqual(waits(r), {"P1": 9, "P2": 0, "P3": 15, "P4": 2})
        self.assertAlmostEqual(avg_wait(r), 6.5)

    def test_no_preemption_on_tie(self):
        r = srtf(procs(("P1", 0, 4), ("P2", 1, 3)))
        self.assertEqual(gantt(r), [("P1", 0, 4), ("P2", 4, 7)])


if __name__ == "__main__":
    unittest.main()
