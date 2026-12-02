"""Kiểm tra tuổi cạnh, lỗ hổng, gói trùng và phiên bắt đầu giữa xung."""

import json
from pathlib import Path
import unittest

from config import load_config
from edge_history_replay import EdgeReceiver, publish
from signals import SignalFrame


HERE = Path(__file__).resolve().parent


class EdgeHistoryTests(unittest.TestCase):
    def receiver(self):
        return EdgeReceiver(load_config(HERE / "configs/reconfigurable_cell_20261030.json"),
                            json.loads((HERE / "models/eta_residual_v1.json").read_bytes()),
                            json.loads((HERE / "models/eta_monitor_v1.json").read_bytes()), 0.16)

    def series(self, states, capacity=4):
        rows = [{"source_time_s": at, "values": {"ps1": up, "ps2": down},
                 "quality": {"ps1": "good", "ps2": "good"}} for at, up, down in states]
        return rows, list(publish(rows, capacity))

    def deliver(self, receiver, rows, packets, i, delay):
        row = rows[i]
        receipt = row["source_time_s"] + delay
        receiver.receive(SignalFrame(sequence=i, received_time_s=receipt, **row), packets[i], receipt)

    def test_recovered_edge_keeps_original_time_and_ignores_duplicate(self):
        rows, packets = self.series([(0, False, False), (.02, True, False), (.42, False, False),
                                     (.44, False, False)])
        receiver = self.receiver()
        for i in (0, 1, 3, 3):
            self.deliver(receiver, rows, packets, i, .06)
        self.assertIsNotNone(receiver.window)
        self.assertEqual(receiver.window.available, .42)
        self.assertEqual(receiver.recovered, 1)
        self.assertEqual(receiver.ignored_old, 1)
        self.assertIsNone(receiver.first)

    def test_expired_edge_and_missing_ids_abstain(self):
        states = [(0, False, False), (.02, True, False), (.42, False, False), (.46, False, False)]
        for capacity, received, reason in ((4, (0, 1, 3), "canh_qua_tuoi"),
                                           (1, (0, 3), "thieu_id_canh")):
            with self.subTest(reason=reason):
                rows, packets = self.series(states, capacity)
                receiver = self.receiver()
                for i in received:
                    self.deliver(receiver, rows, packets, i, .08)
                self.assertEqual(receiver.blocked, reason)
                self.assertIsNone(receiver.first)

    def test_start_high_and_stale_packet_never_supply_an_edge(self):
        rows, packets = self.series([(0, True, False), (.4, False, False), (1.6, False, True)])
        receiver = self.receiver()
        for i in range(len(rows)):
            self.deliver(receiver, rows, packets, i, .12 if i == 1 else .06)
        self.assertEqual(receiver.stale_packets, 1)
        self.assertIsNone(receiver.window)
        self.assertIsNone(receiver.first)
