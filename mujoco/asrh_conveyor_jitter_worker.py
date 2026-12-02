"""Compare the A1 receiver policy on the archived conveyor jitter schedules."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import time


EPS = 1e-9


def arrival_order(deliveries):
    for receipt, sequence, frame in deliveries:
        yield receipt, frame, None, sequence


def bounded_order(deliveries, period, age_limit):
    """Release a contiguous fresh prefix with the same deadline rule as A1."""
    next_sequence = 0
    last_source = -period
    last_decision = -1.0
    pending = {}
    for receipt, sequence, frame in deliveries:
        deadline = last_source + period + age_limit
        if pending and receipt > deadline + EPS:
            yield deadline, None, "gap_deadline", next_sequence
            return
        pending[sequence] = frame
        while next_sequence in pending:
            ready = pending.pop(next_sequence)
            now = max(receipt, last_decision + EPS)
            if now - ready.source_time_s > age_limit + EPS:
                yield now, ready, "stale_at_release", next_sequence
                return
            yield now, ready, None, next_sequence
            last_decision = now
            last_source = ready.source_time_s
            next_sequence += 1
    if pending:
        yield last_source + period + age_limit, None, "gap_deadline", next_sequence


def monitor_replay(monitor, ordered):
    eligible = fallback = 0
    last = -1.0
    first_alert = first_edge = obstruction = None
    max_prefix_age_s = None
    issues = Counter()
    last_sequence = None
    discontinuities = 0
    for at, frame, blocked, sequence in ordered:
        now = max(at, last + EPS)
        last = now
        previous = monitor.window.previous if monitor.window is not None else None
        result = monitor.observe(frame, now)
        if result["data_issue"]:
            issues[result["data_issue"]] += 1
        if blocked is not None:
            assert result["basis"] is None and not result["alert"]
            obstruction = {"reason": blocked, "time_s": now, "sequence": sequence}
            break
        age = now - frame.source_time_s
        discontinuities += last_sequence is not None and sequence != last_sequence + 1
        last_sequence = sequence
        max_prefix_age_s = age if max_prefix_age_s is None else max(max_prefix_age_s, age)
        fallback += result["basis"] == "engineering_pulse_fallback"
        if result["basis"] != "eta_constant":
            continue
        assert age <= monitor.pulse.core.config["timing"]["max_age_s"] + EPS
        eligible += 1
        if result["alert"] and first_alert is None:
            first_alert = {"finding": result["finding"], "source_s": frame.source_time_s,
                           "decision_s": now, "receipt_s": frame.received_time_s}
        if (previous is False and frame.values["ps2"] is True and monitor.window.seen
                and monitor.window.valid and not result["alert"] and first_edge is None):
            first_edge = {"source_s": frame.source_time_s, "decision_s": now}
    return {"eta_samples": eligible, "fallback_samples": fallback,
            "pulse_fit": monitor.pulse.fit is not None, "first_eta_alert": first_alert,
            "first_nonalert_target_edge": first_edge, "insufficient": first_alert is None and first_edge is None,
            "max_prefix_age_s": max_prefix_age_s, "obstruction": obstruction,
            "data_issues": dict(issues), "sequence_discontinuities": discontinuities}


def summarize(rows):
    groups = {}
    changes = {}
    for schedule_name in sorted({row["schedule"] for row in rows}):
        cases = [r for r in rows if r["schedule"] == schedule_name]
        for policy in ("arrival", "bounded"):
            results = [(r["condition"], r[policy]) for r in cases]
            groups[f"{schedule_name}/{policy}"] = {
                "replays": len(results),
                "recordings": len({row["case"] for row in cases}),
                "recordings_with_eta": len({row["case"] for row in cases if row[policy]["eta_samples"]}),
                "eligible": sum(bool(r["eta_samples"]) for _, r in results),
                "normal_alerts": sum(r["first_eta_alert"] is not None for c, r in results if c == "none"),
                "fault_alerts": sum(r["first_eta_alert"] is not None for c, r in results if c != "none"),
                "insufficient": sum(r["insufficient"] for _, r in results),
                "no_eta": sum(not r["eta_samples"] for _, r in results),
                "any_fallback": sum(bool(r["fallback_samples"]) for _, r in results),
                "pulse_fit": sum(r["pulse_fit"] for _, r in results),
                "obstructions": dict(Counter(r["obstruction"]["reason"] for _, r in results if r["obstruction"])),
            }
        changes[schedule_name] = {
            "alert_changed": sum(bool(r["arrival"]["first_eta_alert"]) != bool(r["bounded"]["first_eta_alert"])
                                 for r in cases),
            "insufficient_changed": sum(r["arrival"]["insufficient"] != r["bounded"]["insufficient"]
                                        for r in cases),
            "eta_available_changed": sum(bool(r["arrival"]["eta_samples"]) != bool(r["bounded"]["eta_samples"])
                                        for r in cases),
            "paired_alert_delta_ms": [
                round((r["bounded"]["first_eta_alert"]["decision_s"]
                       - r["arrival"]["first_eta_alert"]["decision_s"]) * 1000, 6)
                for r in cases if r["arrival"]["first_eta_alert"] and r["bounded"]["first_eta_alert"]
            ],
        }
    return groups, changes


def control_deliveries(observations, edge, design):
    controls = design["controls_ms"]
    for name in ("ordered", "fresh_reorder", "drop", "stale"):
        arrivals = []
        for row in observations:
            seq, source = row["sequence"], row["source_time_s"]
            if name == "drop" and seq == edge:
                continue
            delay = controls["ordered"]
            if name == "fresh_reorder":
                delay = controls[name][seq % len(controls[name])]
            if name == "stale" and seq == edge:
                delay = controls[name]
            arrivals.append((source + delay / 1000, seq, row))
        yield name, None, sorted(arrivals)


def study(request):
    base = Path.cwd() / "frozen_sources"
    for name, contents in request["sources"].items():
        path = base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents.encode())
    sys.path.insert(0, str(base))
    from config import load_config
    from eta_monitor import EtaEventMonitor
    from signals import SignalFrame
    from study_network_jitter import SEEDS, load, schedule

    config = load_config(base / "configs/reconfigurable_cell_20261030.json")
    timing = config["timing"]
    age_limit = request["design"]["max_age_s"]
    period = timing["sample_steps"] * timing["physics_step_s"]
    assert age_limit == timing["max_age_s"] == 0.1
    model_path = base / "models/eta_residual_v1.json"
    model, settings = load(model_path), load(base / "models/eta_monitor_v1.json")
    assert sha256(model_path.read_bytes()).hexdigest() == settings["model_sha256"]
    historical = {(r["case"], r["seed"], r["fifo"], r["age_gate"]): r
                  for r in request["baseline_receipt"]}
    assert len(historical) == len(request["baseline_receipt"]) == 432
    design = request["design"]
    assert len(request["recordings"]) == design["recordings"] == 36
    assert SEEDS == tuple(design["seeds"])

    def evaluate(ordered, speed, gate=True):
        cfg = config
        if not gate:
            cfg = deepcopy(config)
            cfg["timing"]["max_age_s"] = 1.0
        monitor = EtaEventMonitor(cfg, model, settings, "constant")
        monitor.pulse.core.commands.record(0.0, speed)
        monitor.speed = speed
        return monitor_replay(monitor, ordered)

    results = []
    historical_results = []
    for name, record in request["recordings"].items():
        observations, commands = record["observations"], record["commands"]
        assert len(observations) == len(commands) and observations
        speed = commands[0]["command"]["long"]
        assert speed > 0 and all(c["command"]["long"] == speed for c in commands)
        assert all(row["sequence"] == i and abs(row["source_time_s"] - i * period) < EPS
                   and row["source_time_s"] == commands[i]["time_s"] for i, row in enumerate(observations))

        edge = next(b["sequence"] for a, b in zip(observations, observations[1:])
                    if a["values"]["ps1"] and not b["values"]["ps1"])
        scenarios = [("fifo_jitter" if fifo else "reorder_jitter", seed, schedule(observations, seed, fifo))
                     for seed in SEEDS for fifo in (True, False)]
        scenarios.extend(control_deliveries(observations, edge, design))
        for scenario, seed, scheduled in scenarios:
            deliveries = [(at, seq, SignalFrame(**{**source, "received_time_s": at}))
                          for at, seq, source in scheduled]
            row = {"case": name, "condition": name.split("_", 2)[2], "seed": seed,
                   "schedule": scenario, "ps1_falling_sequence": edge}
            row["arrival"] = evaluate(arrival_order(deliveries), speed)
            row["bounded"] = evaluate(bounded_order(deliveries, period, age_limit), speed)
            if seed is not None:
                fifo = scenario == "fifo_jitter"
                last_time, high_sequence = -1.0, -1
                late = reordered = 0
                for at, sequence, frame in deliveries:
                    last_time = max(at, last_time + EPS)
                    late += last_time - frame.source_time_s > age_limit + EPS
                    reordered += sequence < high_sequence
                    high_sequence = max(high_sequence, sequence)
                for gate in (True, False):
                    replayed = row["arrival"] if gate else evaluate(arrival_order(deliveries), speed, gate=False)
                    actual = (bool(replayed["eta_samples"]), bool(replayed["first_eta_alert"]),
                              late, reordered, len(deliveries))
                    expected = tuple(historical[name, seed, fifo, gate][k] for k in
                                     ("usable", "alert", "late_samples", "out_of_order_samples", "samples"))
                    if actual != expected:
                        raise ValueError(f"Biên nhận cũ không khớp: {name}/{seed}/{fifo}/{gate}")
                    historical_results.append({"case": name, "seed": seed, "fifo": fifo, "age_gate": gate,
                                               "late_samples": late, "out_of_order_samples": reordered, **replayed})
            results.append(row)
    assert len(historical_results) == len(historical)
    groups, changes = summarize(results)
    return {"stage": "exploratory", "virtual": True, "max_age_s": age_limit, "sample_period_s": period,
            "recordings": len(request["recordings"]), "matched_pairs": len(results),
            "replays": 2 * len(results), "baseline_rows_verified": len(historical),
            "provenance_sha256": request["provenance_sha256"], "groups": groups, "changes": changes,
            "pairs": results, "historical_trace": historical_results}


if __name__ == "__main__":
    started = time.process_time()
    result = study(json.load(sys.stdin))
    print(json.dumps({"result": result, "cpu_seconds": time.process_time() - started}, allow_nan=False))
