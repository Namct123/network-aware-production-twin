"""Đường truyền và phép quy đổi thời gian cho mô phỏng phát lại."""

from collections import deque
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class ClockPair:
    source_offset_ms: float
    correction_ms: float
    source_ppm: float
    receiver_ppm: float

    @property
    def origin(self):
        return (self.source_offset_ms - self.correction_ms) / 1000

    def source(self, t):
        # Sau khi trừ hiệu chỉnh và quy về mốc phiên nguồn.
        return t * (1 + self.source_ppm * 1e-6)

    def raw_source(self, t):
        return self.source(t) + self.source_offset_ms / 1000

    def receiver(self, t):
        return t * (1 + self.receiver_ppm * 1e-6) - self.origin

    def truth_at_receiver(self, stamp):
        return (stamp + self.origin) / (1 + self.receiver_ppm * 1e-6)


def fifo(samples, bps, network, seed, omitted):
    """FIFO drop-tail tính cả byte của gói đang truyền."""
    period = network["background_period_ms"] / 1000
    offset = Random(seed).random() * period
    background = [(offset + i * period, 0, i, network["background_payload_bytes"])
                  for i in range(int(samples[-1][0] / period) + 1) if offset + i * period <= samples[-1][0]]
    items = sorted(background + [(t, 1, seq, size) for t, seq, size in samples])
    queued = deque()
    used = 0
    events = []
    for send, foreground, seq, size in items:
        wire = size + network["overhead_bytes"]
        start = end = arrival = entered = None
        while queued and queued[0][0] <= send:
            used -= queued.popleft()[1]
        if foreground and seq == omitted:
            status = "edge_drop"
        elif used + wire > network["capacity_bytes"]:
            status = "queue_drop"
        else:
            status = "delivered"
            entered = send
            start = max(send, queued[-1][0] if queued else send)
            end = start + wire * 8 / bps
            arrival = end + network["propagation_ms"] / 1000
            queued.append((end, wire))
            used += wire
        events.append([foreground, seq, size, wire, send, entered, start, end, arrival, status])
    return events


def fixed(samples, delays_ms, omitted, overhead):
    return [[1, seq, size, size + overhead, t, None, None, None,
             None if seq == omitted else t + delays_ms[seq % len(delays_ms)] / 1000,
             "edge_drop" if seq == omitted else "delivered"]
            for t, seq, size in samples]
