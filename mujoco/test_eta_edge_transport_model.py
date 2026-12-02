"""Đối chiếu mô hình với các tình huống tính tay."""

import unittest

from edge_transport_model import ClockPair, fifo


NETWORK = {"capacity_bytes": 300, "background_period_ms": 10000,
           "background_payload_bytes": 50, "propagation_ms": 30, "overhead_bytes": 0}


class TransportModelTests(unittest.TestCase):
    def test_empty_link_and_two_queued_packets(self):
        first, second = fifo([(0, 0, 100), (0.05, 1, 100)], 8000, NETWORK, 173, None)
        self.assertEqual(first[:7], [1, 0, 100, 100, 0, 0, 0])
        self.assertAlmostEqual(first[7], .1)
        self.assertAlmostEqual(first[8], .13)
        self.assertAlmostEqual(second[6], .1)
        self.assertAlmostEqual(second[7], .2)
        self.assertAlmostEqual(second[8], .23)

    def test_drop_tail_counts_packet_in_service(self):
        network = {**NETWORK, "capacity_bytes": 200}
        events = fifo([(0, 0, 100), (.02, 1, 100), (.04, 2, 100), (.11, 3, 100)], 8000, network, 173, None)
        self.assertEqual([event[9] for event in events], ["delivered", "delivered", "queue_drop", "delivered"])
        self.assertIsNone(events[2][5])

    def test_clock_offset_drift_and_exact_age_boundary(self):
        clock = ClockPair(40, 28, 80, -40)
        self.assertAlmostEqual(clock.raw_source(2), 2.04016)
        self.assertAlmostEqual(clock.receiver(2), 1.98792)
        self.assertAlmostEqual(clock.truth_at_receiver(clock.receiver(2)), 2)
        common = ClockPair(0, 0, 0, 0)
        self.assertAlmostEqual(common.receiver(.12) - common.source(.02), .1)
        stamp = clock.receiver(.107)
        self.assertLess(stamp - clock.source(0), .1)
        self.assertGreater(clock.truth_at_receiver(stamp), .1)
