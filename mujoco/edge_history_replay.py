"""Giao diện thăm dò cho lịch sử cạnh quang phía phát trong replay."""

from collections import deque
from itertools import groupby

from eta_ml import predict_from_pulse
from event_window import EventWindow


CHANNELS = ("ps1", "ps2")
EPS = 1e-9


def publish(observations, capacity):
    """Lưu cạnh từ hai mức quan sát liên tiếp, kể cả khi gói đó sẽ mất."""
    recent = deque(maxlen=capacity)
    initial = None
    previous = None
    cursor = 0
    complete = True
    for row in observations:
        levels = tuple(row["values"][k] for k in CHANNELS)
        good = all(row["quality"][k] == "good" and type(v) is bool
                   for k, v in zip(CHANNELS, levels))
        complete = complete and good
        if initial is None:
            initial = levels
        elif complete:
            for channel, (old, new) in enumerate(zip(previous, levels)):
                if old != new:
                    cursor += 1
                    recent.append((cursor, row["source_time_s"], channel, new))
        previous = levels
        yield {"initial": initial, "cursor": cursor, "edges": tuple(recent),
               "complete": complete}


class EdgeReceiver:
    def __init__(self, config, model, settings, speed):
        self.age = config["timing"]["max_age_s"]
        geometry = config["geometry"]
        self.distance = geometry["ps_y_m"]["ps2"] - geometry["ps_y_m"]["ps1"] - geometry["product_size_m"][1]
        self.length = geometry["product_size_m"][1]
        self.model, self.settings, self.speed = model, settings, speed
        self.levels = None
        self.cursor = 0
        self.watermark = -1.0
        self.rise = None
        self.window = None
        self.first = None
        self.blocked = None
        self.stale_packets = self.ignored_old = 0
        self.edges = self.recovered = 0
        self.edge_age_max = 0.0

    def _check_target(self, at, now, receipt):
        if self.window is None or self.window.last_source == at:
            return
        previous = self.window.previous
        outcome = self.window.observe(at, self.levels[1])
        if self.first is None and (outcome["alert"] or (previous is False and self.levels[1])):
            self.first = {"kind": "alert" if outcome["alert"] else "normal", "finding": outcome["finding"],
                          "source_s": at, "decision_s": now, "receipt_s": receipt}

    def receive(self, frame, packet, now):
        source = frame.source_time_s
        receipt = frame.received_time_s
        if not (receipt <= now and 0 <= now - source <= self.age + EPS):
            self.stale_packets += 1
            return
        if source <= self.watermark:
            self.ignored_old += 1
            return
        if self.blocked is not None:
            return
        if not packet["complete"]:
            self.blocked = "chuoi_chat_luong_khong_day_du"
            return
        edges = [row for row in packet["edges"] if row[0] > self.cursor]
        if (packet["cursor"] < self.cursor or len(edges) != packet["cursor"] - self.cursor
                or any(i != self.cursor + offset for offset, (i, *_) in enumerate(edges, 1))):
            self.blocked = "thieu_id_canh"
            return
        if any(now - at > self.age + EPS for _, at, _, _ in edges):
            self.blocked = "canh_qua_tuoi"
            return
        if any(not self.watermark < at <= source for _, at, _, _ in edges):
            self.blocked = "moc_canh_khong_hop_le"
            return
        if self.levels is None:
            self.levels = list(packet["initial"])
        for at, same_time in groupby(edges, key=lambda row: row[1]):
            target_changed = False
            for _, _, channel, level in same_time:
                self.edges += 1
                self.recovered += at < source - EPS
                self.edge_age_max = max(self.edge_age_max, now - at)
                self.levels[channel] = level
                if channel == 1:
                    target_changed = True
                elif level and self.window is None:
                    self.rise = at
                elif not level and self.rise is not None and self.window is None:
                    duration = at - self.rise
                    fit = {"at_s": at, "pulse_start_s": self.rise,
                           "gain_point": self.length / (self.speed * duration)}
                    learned = predict_from_pulse(self.model, fit, self.speed, self.distance)
                    if not learned["inside_training_feature_box"]:
                        self.blocked = "ngoai_mien_hieu_chinh"
                        return
                    point = max(at, at + self.distance / (self.speed * fit["gain_point"])
                                + self.model["constant_bias_s"])
                    radius = self.settings["radii_s"]["constant"]
                    self.window = EventWindow([max(at, point - radius), point + radius], at,
                                              self.settings["confirm_samples"])
            if target_changed or (self.window is not None and self.window.last_source is None):
                self._check_target(at, now, receipt)
        self._check_target(source, now, receipt)
        self.cursor = packet["cursor"]
        self.watermark = source
