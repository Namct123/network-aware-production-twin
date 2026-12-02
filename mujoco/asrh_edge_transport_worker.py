"""Đo lịch sử cạnh dưới FIFO hữu hạn và đồng hồ lệch nhân tạo."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys
import time


EPS = 1e-9
POLICIES = {"arrival": "base", "buffer": "base", "pad": "wide", "edges": "wide"}


def wire_samples(observations, packets, encoded):
    base, wide = [], []
    for row, sidecar in zip(observations, packets):
        t, seq = row["source_time_s"], row["sequence"]
        raw = len(encoded(row))
        extended = len(encoded({**row, "history": sidecar}))
        empty_pad = len(encoded({**row, "pad": ""}))
        pad = len(encoded({**row, "pad": "0" * (extended - empty_pad)}))
        assert pad == extended
        base.append((t, seq, raw))
        wide.append((t, seq, extended))
    return {"base": base, "wide": wide}


def transport_totals(events):
    foreground = [event for event in events if event[0]]
    return {"packets": len(foreground), "app_bytes": sum(r[2] for r in foreground),
            "wire_tx_bytes": sum(r[3] for r in foreground if r[9] == "delivered"),
            "queue_drop": sum(r[9] == "queue_drop" for r in foreground),
            "edge_drop": sum(r[9] == "edge_drop" for r in foreground),
            "background_drop": sum(not r[0] and r[9] == "queue_drop" for r in events)}


def evaluate(policy, deliveries, observations, packets, clock, config, model, settings, speed, period, age):
    from asrh_conveyor_jitter_worker import arrival_order, bounded_order, monitor_replay
    from edge_history_replay import EdgeReceiver
    from eta_monitor import EtaEventMonitor
    from signals import SignalFrame

    received = {row[1]: row[8] for row in deliveries if row[0] and row[8] is not None}
    frames = []
    for seq, at in sorted(received.items(), key=lambda row: (row[1], row[0])):
        original = observations[seq]
        mapped = clock.source(original["source_time_s"])
        now = clock.receiver(at)
        frames.append((now, seq, SignalFrame(**{**original, "source_time_s": mapped, "received_time_s": now})))
    trace = []
    edge_trace = []
    counts = Counter()

    def check_packet(seq, frame, stamp):
        t = observations[seq]["source_time_s"]
        actual_now = clock.truth_at_receiver(stamp)
        assert actual_now >= received[seq] - EPS
        actual, estimated = actual_now - t, stamp - frame.source_time_s
        truly_fresh = 0 <= actual <= age + EPS
        estimated_fresh = 0 <= estimated <= age + EPS
        counts["packet_processed"] += 1
        counts["packet_stale_admitted"] += not truly_fresh and estimated_fresh
        counts["packet_fresh_rejected"] += truly_fresh and not estimated_fresh
        trace.append([seq, received[seq], actual_now, stamp, clock.raw_source(t),
                      actual, estimated, estimated_fresh])
        return actual_now, estimated_fresh

    if policy == "edges":
        receiver = EdgeReceiver(config, model, settings, speed)
        events = set()
        for now, seq, frame in frames:
            actual_now, may_accept = check_packet(seq, frame, now)
            sidecar = packets[seq]
            cursor, blocked = receiver.cursor, receiver.blocked
            mapped_sidecar = {**sidecar, "edges": tuple((i, clock.source(t), k, v)
                                                        for i, t, k, v in sidecar["edges"])}
            receiver.receive(frame, mapped_sidecar, now)
            if may_accept and blocked is None:
                for event, t, _, _ in sidecar["edges"]:
                    if event <= cursor or event in events:
                        continue
                    actual_age, est_age = actual_now - t, now - clock.source(t)
                    accepted = event <= receiver.cursor
                    rejected_for_age = receiver.blocked == "canh_qua_tuoi" and est_age > age + EPS
                    if accepted or rejected_for_age:
                        events.add(event)
                        counts["edge_checked"] += 1
                        counts["edge_stale_admitted"] += accepted and actual_age > age + EPS
                        counts["edge_fresh_rejected"] += rejected_for_age and actual_age <= age + EPS
                        edge_trace.append([event, seq, actual_now, actual_age, est_age, accepted])
        first, eligible, obstruction = receiver.first, receiver.window is not None, receiver.blocked
    else:
        monitor = EtaEventMonitor(config, model, settings, "constant")
        monitor.pulse.core.commands.record(0.0, speed)
        monitor.speed = speed
        ordered = bounded_order(frames, period, age) if policy == "buffer" else arrival_order(frames)

        def audited():
            last = -1.0
            for at, frame, blocked, seq in ordered:
                last = max(at, last + EPS)
                if frame is not None:
                    check_packet(seq, frame, last)
                else:
                    trace.append([seq, None, clock.truth_at_receiver(last), last, None, None, None, False])
                yield at, frame, blocked, seq

        replay = monitor_replay(monitor, audited())
        candidates = [{**row, "kind": kind} for kind, row in
                      (("alert", replay["first_eta_alert"]), ("normal", replay["first_nonalert_target_edge"])) if row]
        first = min(candidates, key=lambda row: row["decision_s"], default=None)
        eligible = bool(replay["eta_samples"])
        obstruction = replay["obstruction"]["reason"] if replay["obstruction"] else None
    if first:
        decision = clock.truth_at_receiver(first["decision_s"])
        assert any(abs(t[2] - decision) <= EPS and t[1] is not None and t[1] <= decision + EPS for t in trace)
        first = {**first, "decision_s": decision,
                 "source_s": first["source_s"] / (1 + clock.source_ppm * 1e-6)}
        if "receipt_s" in first:
            first["receipt_s"] = clock.truth_at_receiver(first["receipt_s"])
    return first, eligible, dict(counts), obstruction, trace, edge_trace


def conditions(design, sizes, fall_seq, fixed, fifo):
    overhead = design["network"]["overhead_bytes"]
    for mode, missing in (("fifo", False), ("fifo", True), ("reorder", False)):
        delay = design["fixed_ms"][mode]
        delay = [delay] if isinstance(delay, int) else delay
        yield f"fixed_{mode}", None, missing, {k: fixed(v, delay, fall_seq if missing else None, overhead)
                                                for k, v in sizes.items()}
    for (link, bps), seed, missing in product(design["links_bps"].items(), design["seeds"], (False, True)):
        yield link, seed, missing, {k: fifo(v, bps, design["network"], seed, fall_seq if missing else None)
                                    for k, v in sizes.items()}


def study(request):
    home = Path.cwd() / "frozen_sources"
    for name, content in request["sources"].items():
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode())
    sys.path.insert(0, str(home))
    from asrh_edge_history_worker import encoded, new_recordings, score
    from calibrate_residual import simulate
    from edge_history_replay import publish
    from edge_transport_model import ClockPair, fifo, fixed
    from eta_monitor import calibration_context
    from study_network_jitter import load

    design = request["design"]
    config = load(home / "configs/reconfigurable_cell_20261030.json")
    model_path = home / "models/eta_residual_v1.json"
    model, settings = load(model_path), load(home / "models/eta_monitor_v1.json")
    assert settings["calibration_context"] == calibration_context(config)
    assert settings["model_sha256"] == sha256(model_path.read_bytes()).hexdigest()
    t = config["timing"]
    period = t["sample_steps"] * t["physics_step_s"]
    age = design["age_s"]
    assert t["max_age_s"] == age == .1 and design["ring_edges"] == 4
    rows, timelines, hashes = [], {}, {}
    for name, record in new_recordings(design, config, home, simulate):
        hashes[name] = sha256(encoded(record)).hexdigest()
        observations, commands = record["observations"], record["commands"]
        speed = commands[0]["command"]["long"]
        assert all(o["sequence"] == i and c["time_s"] == o["source_time_s"]
                   and c["command"]["long"] == speed for i, (o, c) in enumerate(zip(observations, commands)))
        fall = next(b for a, b in zip(observations, observations[1:])
                    if a["values"]["ps1"] and not b["values"]["ps1"])
        deadline = fall["source_time_s"] + design["deadline_s"]
        condition = name.split("_", 2)[2]
        packets = list(publish(observations, design["ring_edges"]))
        sizes = wire_samples(observations, packets, encoded)
        for link, seed, missing, network in conditions(design, sizes, fall["sequence"], fixed, fifo):
            payload = {mode: transport_totals(trace) for mode, trace in network.items()}
            network_hashes = {mode: sha256(encoded(trace)).hexdigest() for mode, trace in network.items()}
            for clock_id, clocks in design["clocks"].items():
                clock = ClockPair(**clocks)
                for policy, mode in POLICIES.items():
                    first, eligible, counts, obstruction, trace, edges = evaluate(
                        policy, network[mode], observations, packets, clock, config, model, settings, speed, period, age)
                    outcome = score(first, eligible, condition, deadline)
                    key = f"{link}/{clock_id}/{seed}/{missing}/{policy}"
                    if name.startswith("new_00_"):
                        timelines[key] = {"network": network[mode], "processing": trace, "edges": edges}
                    rows.append({"recording": name, "condition": condition, "link": link, "seed": seed,
                                 "missing": missing, "clock": clock_id, "policy": policy,
                                 "deadline_s": deadline, "obstruction": obstruction, **outcome, **payload[mode],
                                 "counts": counts, "network_sha256": network_hashes[mode],
                                 "processing_sha256": sha256(encoded([trace, edges])).hexdigest()})
    assert len(hashes) == 12 and len(rows) == 2160
    groups = {}
    for link, clock, missing, policy in sorted({(r["link"], r["clock"], r["missing"], r["policy"]) for r in rows}):
        selected = [r for r in rows if (r["link"], r["clock"], r["missing"], r["policy"]) == (link, clock, missing, policy)]
        summed = {k: sum(r[k] for r in selected) for k in ("eligible", "correct_before_deadline", "false_alarm",
                  "detected", "abstained", "app_bytes", "wire_tx_bytes", "packets", "queue_drop", "edge_drop", "background_drop")}
        counters = Counter()
        for r in selected:
            counters.update(r["counts"])
        delays = [(r["first"]["decision_s"] - r["first"]["source_s"]) * 1000 for r in selected
                  if r["first"] and r["first"]["kind"] == "alert"]
        breaches = [r for r in selected if any(r["counts"].get(k, 0) for k in
                    ("packet_stale_admitted", "edge_stale_admitted"))]
        groups[f"{link}/{clock}/{missing}/{policy}"] = {
            **summed, "replays": len(selected), "normal": sum(r["condition"] == "none" for r in selected),
            "faults": sum(r["condition"] != "none" for r in selected), "age": dict(counters),
            "breach_cycles": len(breaches), "breach_correct": sum(r["correct_before_deadline"] for r in breaches),
            "median_alert_ms": median(delays) if delays else None}
    decisions = {}
    for key, edge in groups.items():
        if not key.endswith("/edges") or "/True/" not in key:
            continue
        prefix = key.removesuffix("edges")
        differences = {p: (edge["correct_before_deadline"] - groups[prefix+p]["correct_before_deadline"])
                       / edge["replays"] for p in ("arrival", "buffer", "pad")}
        decisions[prefix.rstrip("/")] = {"differences": differences, "qualifies": min(differences.values()) >= .15
                                         and not edge["breach_cycles"]}
    main = all(decisions[f"near/{clock}/True"]["qualifies"] for clock in ("accept_stale", "reject_fresh"))
    action = "giu_cau_hinh" if main else "gioi_han_mien" if any(v["qualifies"] for v in decisions.values()) else "dung"
    return {"virtual": True, "stage": "exploratory", "recording_sha256": hashes,
            "groups": groups, "decision": action, "points": decisions, "rows": rows, "example_timelines": timelines}


if __name__ == "__main__":
    started = time.process_time()
    result = study(json.load(sys.stdin))
    print(json.dumps({"result": result, "cpu_seconds": time.process_time() - started}, allow_nan=False))
