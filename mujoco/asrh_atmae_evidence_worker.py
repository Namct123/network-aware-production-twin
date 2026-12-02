"""Tính đối chứng cùng hiệu chỉnh và kiểm toán mẫu số MQTT cho ATMAE."""

from collections import Counter
from hashlib import sha256
import json
from math import ceil, sqrt
from pathlib import Path
from random import Random
from statistics import mean, median
import sys
import time


def radius(scores, alpha, mode):
    n = len(scores)
    k = n if mode == "max" else ceil((n + (mode == "conformal")) * (1 - alpha))
    return {"n": n, "rank": k, "radius_s": sorted(scores)[k - 1] if k <= n else None}


def wilson(k, n):
    if not n:
        return None
    z = 1.95996398454
    p = k / n
    center = (p + z*z/(2*n)) / (1+z*z/n)
    half = z*sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1+z*z/n)
    return [max(0, center-half), min(1, center+half)]


def mqtt_audit(logs):
    groups = {}
    for mode in ("normal", "missing", "delay40", "delay80", "delay100", "delay120", "silent"):
        rows = []
        for i in range(1, 21):
            name = f"{mode}-{i}"
            plant = logs[name + "-plant.jsonl"]
            twin = logs.get(name + "-twin.jsonl", {})
            at, local = twin.get("alert_time_s"), plant.get("local_matched_alert_s")
            rows.append({"id": name, "twin_alert": at is not None, "local_decision": local is not None,
                         "accepted": plant["pause_origin"] == "twin_request_validated",
                         "fallback": plant["pause_origin"] == "local_timeout",
                         "request_arrived": plant["request_arrived_s"] is not None,
                         "request_checked": plant["request_checked_s"] is not None,
                         "twin_s": at, "local_s": local,
                         "delta_ms": (at-local)*1000 if at is not None and local is not None else None})
        paired = [row["delta_ms"] for row in rows if row["delta_ms"] is not None]
        groups[mode] = {**{k: sum(r[k] for r in rows) for k in
                           ("twin_alert", "local_decision", "accepted", "fallback")},
                        "runs": len(rows), "paired": len(paired), "twin_earlier": sum(d < 0 for d in paired),
                        "delta_median_ms": median(paired) if paired else None, "rows": rows}
    return groups


def assess(samples, center, width, EventWindow, onset):
    if not samples:
        return {"eligible": False, "alert": None, "abstain": True, "delay_s": None}
    anchor = samples[0][0]
    confirmed_edge = False
    alert = None
    if width is None:
        # Infinite conformal set covers all times; no mismatch can be issued.
        return {"eligible": True, "alert": None, "abstain": not any(not a[1] and b[1]
                for a, b in zip(samples, samples[1:])), "delay_s": None}
    window = EventWindow([max(anchor, center-width), center+width], anchor)
    for t, level in samples:
        confirmed_edge |= window.previous is False and level
        result = window.observe(t, level)
        if result["alert"]:
            alert = {"t": t, "kind": result["finding"]}
            break
    return {"eligible": True, "alert": alert, "abstain": alert is None and not confirmed_edge,
            "delay_s": alert["t"]-onset if alert else None}


def comparison(rows, rng):
    normal = [r for r in rows if r["condition"] == "none"]
    cells = Counter()
    clusters = {}
    diffs = []
    for row in normal:
        a, b = bool(row["outcomes"]["max"]["alert"]), bool(row["outcomes"]["conformal"]["alert"])
        cells[f"{int(a)}{int(b)}"] += 1
        clusters.setdefault(row["hash"], []).append(int(b)-int(a))
        diffs.append(int(b)-int(a))
    blocks = list(clusters.values())
    draws = sorted(mean(v for block in rng.choices(blocks, k=len(blocks)) for v in block)
                   for _ in range(10000))
    return {"cells": {key: cells[key] for key in ("00", "01", "10", "11")},
            "normal": len(normal), "clusters": len(blocks), "difference": mean(diffs),
            "bootstrap_95": [draws[249], draws[9749]]}


def summarize(rows, mode):
    normal = [r["outcomes"][mode] for r in rows if r["condition"] == "none"]
    faults = [r["outcomes"][mode] for r in rows if r["condition"] != "none"]
    injected = sum(r["onset"] is not None for r in rows if r["condition"] != "none")
    fa = sum(bool(r["alert"]) for r in normal)
    eligible = sum(r["eligible"] for r in normal)
    lags = [r["delay_s"] for r in faults if r["delay_s"] is not None]
    return {"normal": len(normal), "eligible_normal": eligible, "false": fa, "eligible_wilson_95": wilson(fa, eligible),
            "normal_abstain": sum(r["abstain"] for r in normal), "faults": len(faults),
            "injected_faults": injected, "eligible_faults": sum(r["eligible"] for r in faults), "detected": len(lags),
            "fault_abstain": sum(r["abstain"] for r in faults), "median_fault_s": median(lags) if lags else None}


def study(request):
    home = Path.cwd() / "sources"
    for name, source in request["sources"].items():
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.encode())
    sys.path.insert(0, str(home))
    from calibrate_residual import simulate
    from config import load_config
    from eta_monitor import EtaEventMonitor
    from event_window import EventWindow
    from signals import SignalFrame

    design = request["design"]
    config = load_config(home / "configs/reconfigurable_cell_20261030.json")
    assert config["timing"]["max_age_s"] == 0.1 and request["monitor_settings"]["confirm_samples"] == 2
    model_path = home / "models/eta_residual_v1.json"
    assert sha256(model_path.read_bytes()).hexdigest() == request["monitor_settings"]["model_sha256"]
    model = json.loads(model_path.read_bytes())
    plan = json.loads((home / "experiments/interval_calibration_20261105.json").read_bytes())
    spec = design["fixture"]
    plan["command_distance_m"] = spec["command_distance_m"]
    gap = config["geometry"]["ps_y_m"]["ps2"] - config["geometry"]["ps_y_m"]["ps1"] - config["geometry"]["product_size_m"][1]
    spot = Path.cwd() / "records"
    spot.mkdir()
    calibration = {}
    records = {}
    normal_hashes = {}
    for name in ("pulse_cal", "edge_fit", "edge_cal", "pulse_test", "edge_test"):
        size = design["cohorts"][name]
        rng = Random(design["seeds"][name])
        anchored_high = name.startswith("edge")
        for index in range(size):
            speed, gain, friction, start = (rng.uniform(*spec[k]) for k in
                    ("speed", "gain", "friction", "edge_start_y" if anchored_high else "pulse_start_y"))
            for condition in design["conditions"] if name.endswith("_test") else ("none",):
                key = f"{name}-{index:02d}-{condition}"
                folder = spot / key
                result = simulate(folder, config, {"speed": speed, "gain": gain, "friction": friction,
                                                  "fault": condition}, {**plan, "start_y_m": start})
                raw, issued = ((folder / filename).read_bytes() for filename in
                               ("observations.jsonl", "issued_commands.jsonl"))
                digest = sha256(raw+b"\0"+issued).hexdigest()
                if condition == "none":
                    previous_group = normal_hashes.setdefault(digest, name)
                    if previous_group != name:
                        raise ValueError(f"Bản ghi trùng qua nhóm: {key} / {previous_group}")
                frames = [SignalFrame(**json.loads(line)) for line in raw.splitlines()]
                target = next((b.source_time_s for a,b in zip(frames,frames[1:])
                               if not a.values["ps2"] and b.values["ps2"]), None)
                onset = result["anchor_s"]
                timeline = []
                center = None
                if anchored_high:
                    assert all(f.quality["ps1"] == f.quality["ps2"] == "good" for f in frames)
                    assert all(b.sequence == a.sequence+1 and
                               0 < b.source_time_s-a.source_time_s <= config["timing"]["max_sample_gap_s"]+1e-9
                               for a,b in zip(frames,frames[1:]))
                    fall = next((b.source_time_s for a,b in zip(frames,frames[1:])
                                 if a.values["ps1"] and not b.values["ps1"]), None)
                    if frames[0].values["ps1"] and fall is not None:
                        center = fall + gap / speed
                        timeline = [(f.source_time_s, f.values["ps2"]) for f in frames if f.source_time_s >= fall]
                else:
                    monitor = EtaEventMonitor(config, model, request["monitor_settings"], "constant")
                    monitor.pulse.core.commands.record(0.0, speed)
                    monitor.speed = speed
                    for f in frames:
                        verdict = monitor.observe(f, f.source_time_s)
                        if verdict["basis"] == "eta_constant":
                            timeline.append((f.source_time_s, f.values["ps2"]))
                        elif timeline:
                            break
                    if timeline:
                        fit = monitor.pulse.fit
                        center = max(fit["at_s"], fit["at_s"]+gap/(speed*fit["gain_point"])+model["constant_bias_s"])
                row = {"id": key, "group": name, "condition": condition, "hash": digest,
                       "center": center, "target": target, "onset": onset, "timeline": timeline,
                       "source_condition": index, "fixture": [speed, gain, friction, start]}
                if name.endswith("_test"):
                    records[key] = row
                else:
                    calibration.setdefault(name, {}).setdefault(digest, row)
    def usable(name):
        return [r for r in calibration[name].values() if r["center"] is not None and r["target"] is not None]
    bias = mean(r["target"]-r["center"] for r in usable("edge_fit"))
    errors = {"pulse": [abs(r["target"]-r["center"]) for r in usable("pulse_cal")],
              "edge": [abs(r["target"]-(r["center"]+bias)) for r in usable("edge_cal")]}
    radii = {name: {mode: radius(scores, alpha, method) for mode, alpha, method in
                    (("max", .1, "max"), ("conformal", .1, "conformal"),
                     ("empirical", .1, "empirical"), ("conformal05", .05, "conformal"))}
             for name, scores in errors.items()}
    sensitivity = {str(n): {method: radius(errors["pulse"][:n], .1, method)
                            for method in ("max", "conformal", "empirical")}
                   for n in design["pulse_prefixes"] if n <= len(errors["pulse"])}
    outcome = {"pulse": [], "edge": []}
    for row in records.values():
        group = row["group"].split("_")[0]
        center = row["center"] + (bias if group == "edge" else 0) if row["center"] is not None else None
        def run(width):
            return assess(row["timeline"], center, width, EventWindow, row["onset"])
        row["outcomes"] = {mode: run(r["radius_s"]) for mode, r in radii[group].items()}
        if group == "pulse":
            row["prefix_outcomes"] = {n: {mode: run(spec["radius_s"]) for mode, spec in modes.items()}
                                      for n, modes in sensitivity.items()}
        row.pop("timeline")
        outcome[group].append(row)
    results = {group: {mode: summarize(rows, mode) for mode in radii[group]} for group, rows in outcome.items()}
    paired = comparison(outcome["pulse"], Random(design["seeds"]["bootstrap"]))
    for n, group in sensitivity.items():
        for mode, item in group.items():
            item["false"] = sum(bool(r["prefix_outcomes"][n][mode]["alert"]) for r in outcome["pulse"]
                                if r["condition"] == "none")
    flags = [(r["outcomes"]["max"]["delay_s"], r["outcomes"]["conformal"]["delay_s"]) for r in outcome["pulse"]
             if r["condition"] != "none"]
    both = [b-a for a,b in flags if a is not None and b is not None]
    timing = {"both": len(both), "only_max": sum(a is not None and b is None for a,b in flags),
              "only_conformal": sum(a is None and b is not None for a,b in flags),
              "delta_s": {"median": median(both), "min": min(both), "max": max(both)} if both else None}
    ranks_v2 = {str(n): {str(a): ceil((n+1)*(1-a)) for a in (.1,.05)} for n in (60,40,20,4)}
    return {"radii": radii, "summary": results, "paired": paired, "timing": timing, "sensitivity": sensitivity,
            "calibration_unique": {n: len(v) for n,v in calibration.items()},
            "calibration_usable": {n: len(usable(n)) for n in calibration}, "edge_bias_s": bias,
            "calibration_rows": {n: [{k:v for k,v in row.items() if k!="timeline"} for row in v.values()]
                                 for n,v in calibration.items()},
            "rows": outcome, "mqtt": mqtt_audit(request["mqtt"]), "mqtt_verified_logs": len(request["mqtt_log_hashes"]),
            "source_hashes": request["source_hashes"], "mqtt_candidate": request["mqtt_candidate"],
            "mqtt_source_sha256": request["mqtt_source_sha256"], "v2_implied_ranks": ranks_v2,
            "v1_mae_ms": {n: request["ml"]["splits"][n]["mae_ms"] for n in ("test","shift")},
            "v1_radii_s": request["monitor_settings"]["radii_s"]}


if __name__ == "__main__":
    start = time.process_time()
    result = study(json.load(sys.stdin))
    print(json.dumps({"result": result, "cpu_seconds": time.process_time()-start}, allow_nan=False))
