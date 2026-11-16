"""Advisory A1 extension monitor with source-time endpoint evidence."""
import math
from event_window import EventWindow

HOME, END = "a1_retracted", "a1_extended"


class CylinderMonitor:
    def __init__(self, command_at, travel, rate, residuals, timing):
        values = (command_at, travel, rate, *residuals)
        if not all(type(v) in (int, float) and math.isfinite(v) for v in values) or command_at < 0 or min(travel, rate) <= 0:
            raise ValueError("finite command timestamp and positive travel/rate required")
        lo, hi = residuals
        self.command_at = command_at
        self.window = EventWindow([max(command_at, command_at + travel/rate + lo),
                                  command_at + travel/rate + hi], command_at)
        self.timing = timing
        self.previous = None
        self.anchored = False

    def observe(self, frame, now):
        old = self.previous
        if frame is None and old is None and not self.anchored:
            return {"status": "awaiting_first_packet", "alert": False}
        valid = (frame is not None and frame.received_time_s <= now
                 and 0 <= now-frame.source_time_s <= self.timing["max_age_s"] + 1e-9
                 and all(frame.quality.get(k) == "good" for k in (HOME, END))
                 and not (frame.values[HOME] and frame.values[END])
                 and (old is None or (frame.sequence == old.sequence+1
                      and 0 < frame.source_time_s-old.source_time_s <= self.timing["max_sample_gap_s"]+1e-9)))
        if not valid:
            # Do not restart one command after losing evidence.
            return self.window.observe(None, None, eligible=False)
        self.previous = frame
        if frame.source_time_s <= self.command_at + 1e-9:
            self.anchored = frame.values[HOME] and not frame.values[END]
            return {"status": "command_anchor_ready" if self.anchored else "command_anchor_unavailable", "alert": False}
        if not self.anchored or not self.window.valid:
            return self.window.observe(None, None, eligible=False)
        if self.window.last_source is None:
            self.window.observe(self.command_at, False)
        return self.window.observe(frame.source_time_s, frame.values[END])
