"""Check deadline and timestamp semantics of the conveyor replay adapter."""

from types import SimpleNamespace
import unittest

from asrh_conveyor_jitter_worker import bounded_order


class ConveyorBoundedReceiverTests(unittest.TestCase):
    def test_exact_deadline_releases_contiguous_frames_without_rewriting_receipt(self):
        for delay in (0, 0.001):
            with self.subTest(delay=delay):
                packets = [(0.06, 0), (0.10, 2), (0.02 + 0.1 + delay, 1)]
                deliveries = [(at, seq, SimpleNamespace(source_time_s=seq * 0.02, received_time_s=at))
                              for at, seq in packets]
                decisions = list(bounded_order(deliveries, 0.02, 0.1))
                if delay == 0:
                    self.assertEqual([row[3] for row in decisions], [0, 1, 2])
                    self.assertTrue(all(row[2] is None for row in decisions))
                    self.assertEqual(decisions[2][1].received_time_s, 0.10)
                    self.assertGreater(decisions[2][0], decisions[1][0])
                else:
                    self.assertEqual([row[3] for row in decisions], [0, 1])
                    self.assertEqual(decisions[-1][2], "gap_deadline")
                    self.assertAlmostEqual(decisions[-1][0], 0.12)

    def test_ordered_next_packet_cannot_pass_when_stale(self):
        stale = SimpleNamespace(source_time_s=0, received_time_s=0.12)
        self.assertEqual(list(bounded_order([(0.12, 0, stale)], 0.02, 0.1)),
                         [(0.12, stale, "stale_at_release", 0)])
