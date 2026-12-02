"""Đánh giá ghép cặp lịch sử cạnh phía phát trên bản ghi ảo."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys
import time


EPS = 1e-9


def encoded(item):
    return json.dumps(item, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def score(first, eligible, condition, deadline):
    alert = first is not None and first["kind"] == "alert"
    correct = first is not None and alert == (condition != "none")
    return {"first": first, "eligible": eligible, "false_alarm": alert and condition == "none",
            "detected": alert and condition != "none", "abstained": first is None,
            "correct_before_deadline": correct and first["decision_s"] <= deadline + EPS}


def schedules(obs, fall, rise, seeds, controls, schedule):
    for seed, fifo in product(seeds, (True, False)):
        yield "jitter_fifo" if fifo else "jitter_reorder", seed, obs, schedule(obs, seed, fifo)
    for name in ("fifo", "fresh_reorder", "edge_drop", "edge_expired", "mid_pulse", "duplicate"):
        rows = obs[rise:] if name == "mid_pulse" else obs
        arrivals = []
        for row in rows:
            seq, source = row["sequence"], row["source_time_s"]
            if name == "edge_drop" and seq == fall["sequence"]:
                continue
            delay = controls["fifo_ms"]
            if name == "fresh_reorder":
                offsets = controls["fresh_reorder_ms"]
                delay = offsets[seq % len(offsets)]
            if name == "edge_expired" and fall["source_time_s"] <= source <= fall["source_time_s"] + 0.1 + EPS:
                delay = controls["expired_ms"]
            at = source + delay / 1000
            arrivals.append((at, seq, row))
            if name == "duplicate" and seq == fall["sequence"]:
                arrivals.append((at + controls["duplicate_extra_ms"] / 1000, seq, row))
        yield name, None, rows, sorted(arrivals, key=lambda item: (item[0], item[1]))


def new_recordings(design, config, home, simulate):
    spec = design["new_fixtures"]
    segment = json.loads((home / "experiments/interval_calibration_20261105.json").read_bytes())
    segment["command_distance_m"] = spec["command_distance_m"]
    capture = Path.cwd() / "generated"
    capture.mkdir()
    grid = product(spec["speeds_m_s"], spec["gains"], spec["start_y_m"], spec["faults"])
    for index, (speed, gain, start, condition) in enumerate(grid):
        name = f"new_{index:02d}_{condition}"
        folder = capture / name
        fixture = {"speed": speed, "gain": gain, "friction": spec["friction"], "fault": condition}
        simulate(folder, config, fixture, {**segment, "start_y_m": start})
        obs = [json.loads(line) for line in (folder / "observations.jsonl").read_bytes().splitlines()]
        commands = [json.loads(line) for line in (folder / "issued_commands.jsonl").read_bytes().splitlines()]
        yield name, {"observations": obs, "commands": commands}


def study(request):
    home = Path.cwd() / "frozen_sources"
    for name, source in request["sources"].items():
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.encode())
    sys.path.insert(0, str(home))
    from asrh_conveyor_jitter_worker import arrival_order, bounded_order, monitor_replay
    from calibrate_residual import simulate
    from edge_history_replay import EdgeReceiver, publish
    from eta_monitor import EtaEventMonitor, calibration_context
    from signals import SignalFrame
    from study_network_jitter import load, schedule

    design = request["design"]
    config = load(home / "configs/reconfigurable_cell_20261030.json")
    age = design["age_s"]
    assert config["timing"]["max_age_s"] == age == 0.1
    period = config["timing"]["physics_step_s"] * config["timing"]["sample_steps"]
    model_file = home / "models/eta_residual_v1.json"
    model, settings = load(model_file), load(home / "models/eta_monitor_v1.json")
    assert sha256(model_file.read_bytes()).hexdigest() == settings["model_sha256"]
    assert settings["calibration_context"] == calibration_context(config)
    rows = []
    hashes = {}
    cohorts = (("history", request["recordings"].items(), design["historical_seeds"]),
               ("new", new_recordings(design, config, home, simulate), design["new_jitter_seeds"]))
    for cohort, records, seeds in cohorts:
        for name, record in records:
            condition = name.split("_", 2)[2]
            obs, commands = record["observations"], record["commands"]
            speed = commands[0]["command"]["long"]
            assert speed > 0 and len(obs) == len(commands)
            assert all(c["command"]["long"] == speed and c["time_s"] == o["source_time_s"]
                       and o["sequence"] == i for i, (o, c) in enumerate(zip(obs, commands)))
            fall = next(b for a, b in zip(obs, obs[1:]) if a["values"]["ps1"] and not b["values"]["ps1"])
            rise = next(i for i, o in enumerate(obs) if o["values"]["ps1"])
            deadline = fall["source_time_s"] + design["deadline_after_ps1_fall_s"]
            hashes[name] = sha256(encoded(record)).hexdigest()
            for mode, seed, source, arrival in schedules(obs, fall, rise, seeds, design["controls"], schedule):
                packets = {o["sequence"]: p for o, p in zip(source, publish(source, design["ring_edges"]))}
                base = source[0]["sequence"]
                frames = [(at, seq - base, SignalFrame(**{**o, "sequence": seq - base, "received_time_s": at}))
                          for at, seq, o in arrival]
                results = {}
                for policy, delivery in (("arrival", arrival_order(frames)),
                                         ("buffer", bounded_order(frames, period, age))):
                    monitor = EtaEventMonitor(config, model, settings, "constant")
                    monitor.pulse.core.commands.record(0.0, speed)
                    monitor.speed = speed
                    replay = monitor_replay(monitor, delivery)
                    events = [{**item, "kind": kind} for kind, item in
                              (("alert", replay["first_eta_alert"]), ("normal", replay["first_nonalert_target_edge"]))
                              if item is not None]
                    first = min(events, key=lambda e: e["decision_s"], default=None)
                    results[policy] = score(first, bool(replay["eta_samples"]), condition, deadline)
                receiver = EdgeReceiver(config, model, settings, speed)
                for at, seq, frame in frames:
                    receiver.receive(frame, packets[seq + base], at)
                results["edges"] = score(receiver.first, receiver.window is not None, condition, deadline)
                base_bytes = sum(len(encoded(o)) for o in source)
                sent_sidecars = [packets[o["sequence"]] for o in source]
                sidecar_bytes = sum(len(encoded(p)) + len(b',"history":') for p in sent_sidecars)
                rows.append({"recording": name, "cohort": cohort, "condition": condition,
                             "schedule": mode, "seed": seed, "deadline_s": deadline, "policies": results,
                             "blocked": receiver.blocked, "stale_packets": receiver.stale_packets,
                             "ignored_old": receiver.ignored_old, "recovered_edges": receiver.recovered,
                             "max_new_edge_age_s": receiver.edge_age_max,
                             "source_packets": len(source), "base_bytes": base_bytes,
                             "extra_bytes": sidecar_bytes,
                             "source_events": sent_sidecars[-1]["cursor"],
                             "edge_copies_sent": sum(len(p["edges"]) for p in sent_sidecars)})
    groups = {}
    for cohort, mode, policy in sorted({(r["cohort"], r["schedule"], p) for r in rows for p in r["policies"]}):
        selection = [r for r in rows if r["cohort"] == cohort and r["schedule"] == mode]
        values = [r["policies"][policy] for r in selection]
        group = {key: sum(v[key] for v in values) for key in
                 ("eligible", "false_alarm", "detected", "abstained", "correct_before_deadline")}
        group.update(replays=len(values), recordings=len({r["recording"] for r in selection}),
                     normal=sum(r["condition"] == "none" for r in selection),
                     faults=sum(r["condition"] != "none" for r in selection))
        alerts = [v["first"] for v in values if v["first"] and v["first"]["kind"] == "alert"]
        group["median_source_to_alert_ms"] = median([(a["decision_s"] - a["source_s"]) * 1000 for a in alerts]) if alerts else None
        groups[f"{cohort}/{mode}/{policy}"] = group

    primary = groups["new/edge_drop/edges"]
    controls = {r["recording"]: r["policies"]["edges"] for r in rows
                if r["cohort"] == "new" and r["schedule"] == "fifo"}
    gains = {key: (primary["correct_before_deadline"] - groups[f"new/edge_drop/{key}"]["correct_before_deadline"])
             / primary["replays"] for key in ("arrival", "buffer")}
    extra_false = sum(r["policies"]["edges"]["false_alarm"] and not controls[r["recording"]]["false_alarm"]
                      for r in rows if r["cohort"] == "new" and r["schedule"] == "edge_drop")
    guards = [r["policies"]["edges"]["abstained"] for r in rows
              if r["schedule"] in ("edge_expired", "mid_pulse")]
    assert len(hashes) == 60 and len(rows) == 60 * 12
    decision = {"gain": gains, "extra_false": extra_false, "guard_abstained": sum(guards),
                "guard_replays": len(guards), "continue_exploration": min(gains.values()) >= 0.15
                and not extra_false and all(guards)}
    return {"virtual": True, "stage": "exploratory", "recording_sha256": hashes,
            "groups": groups, "decision": decision, "rows": rows}


if __name__ == "__main__":
    started = time.process_time()
    result = study(json.load(sys.stdin))
    print(json.dumps({"result": result, "cpu_seconds": time.process_time() - started}, allow_nan=False))
