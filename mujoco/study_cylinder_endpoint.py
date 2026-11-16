"""Prospective isolated A1 test on MuJoCo; no live I/O or actuator authority."""
import argparse
from copy import deepcopy
from dataclasses import replace
import itertools
import json
from pathlib import Path
from calibrate_residual import digest, save
from config import load_config
from cylinder_endpoint import CylinderMonitor, HOME, END
from run_cell import Cell
from sensor_model import SensorModel

HERE = Path(__file__).resolve().parent


def record(config, rate, scale, fault, command_tick):
    cfg = deepcopy(config)
    cfg["motion"]["rates_m_s"]["a1_joint"] = rate * scale
    cell, sensors = Cell(cfg), SensorModel(config=cfg)
    period = cfg["timing"]["physics_step_s"] * cfg["timing"]["sample_steps"]
    frames, truth = [], []
    for i in range(round(2.6/period)+1):
        state = cell.observe()
        frame, _ = sensors.sample(state)
        truth.append({"time_s": frame.source_time_s, "position_m": state["a1_m"], "true_extended": frame.values[END]})
        if fault == "missing_endpoint" and i > command_tick:
            frame = replace(frame, values={**frame.values, END: False})
        frames.append(frame)
        if i == command_tick:
            cell.targets(a1_joint=cfg["geometry"]["joint_limits_m"]["a1_joint"][1])
        cell.step()
    origin = frames[command_tick].source_time_s
    travel = cfg["geometry"]["joint_limits_m"]["a1_joint"][1] - cfg["geometry"]["joint_limits_m"]["a1_joint"][0]
    return frames, truth, origin, travel


def replay(frames, origin, travel, rate, residuals, timing, case):
    monitor = CylinderMonitor(origin, travel, rate, residuals, timing)
    delay = {"delay80": 4, "delay120": 6}.get(case, 0)
    period = timing["physics_step_s"] * timing["sample_steps"]
    first, rows, eligible = None, [], 0
    for i in range(len(frames)+delay):
        now = frames[i].source_time_s if i < len(frames) else frames[-1].source_time_s+(i-len(frames)+1)*period
        frame = None if i < delay else replace(frames[i-delay], received_time_s=now)
        if frame and case == "gap" and .20-1e-9 <= frame.source_time_s-origin <= .24+1e-9:
            frame = None
        if frame and case == "quality" and frame.source_time_s-origin >= .20-1e-9:
            frame = replace(frame, values={**frame.values, END: None}, quality={**frame.quality, END: "unavailable"})
        result = monitor.observe(frame, now)
        row = {"receipt_s": now, "source_s": frame.source_time_s if frame else None, **result}
        eligible += monitor.window.last_source is not None and result["status"] != "evidence_unavailable"
        rows.append(row)
        if row["alert"] and first is None:
            first = row
    return {"first": first, "eligible_ticks": eligible, "history_valid_at_end": monitor.window.valid,
            "interval_s": monitor.window.interval}, rows


def segment(out, config, rate, scale, fault, tick):
    out.mkdir()
    frames, truth, origin, travel = record(config, rate, scale, fault, tick)
    save(out/"observation.json", [f.as_dict() for f in frames])
    save(out/"issued_command.json", {"time_s": origin, "direction": "extend", "nominal_rate_m_s": rate, "travel_m": travel})
    save(out/"evaluator_only.json", truth)
    return frames, origin, travel


def study(plan_path, out):
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    config_path = HERE/"configs/reconfigurable_cell_20261030.json"
    config = load_config(config_path)
    if plan["kind"] != "a1_endpoint_study_v1" or set(plan["calibration_rates"]) & set(plan["test_rates"]):
        raise ValueError("disjoint preset required")
    out.mkdir(parents=True, exist_ok=False)
    save(out/"protocol.json", plan)
    cal = []
    for i, (rate, tick) in enumerate(itertools.product(plan["calibration_rates"], plan["command_ticks"])):
        frames, origin, travel = segment(out/f"cal_{i}", config, rate, 1., "none", tick)
        if not frames[tick].values[HOME] or frames[tick].values[END]:
            raise ValueError("initial endpoint state is not resolved")
        elapsed = next(f.source_time_s-origin for f in frames[tick+1:] if f.values[END])
        cal.append({"rate_m_s": rate, "origin_s": origin, "elapsed_s": elapsed, "residual_s": elapsed-travel/rate})
    residuals = [min(r["residual_s"] for r in cal), max(r["residual_s"] for r in cal)]
    fixed = [min(r["elapsed_s"] for r in cal), max(r["elapsed_s"] for r in cal)]
    seal = out/"sealed_windows.json"
    save(seal, {"residuals_s": residuals, "fixed_elapsed_s": fixed, "calibration": cal, "scope": "empirical extrema, not probability guarantees"})
    sha = digest(seal)
    runs = []
    for i, (rate, tick) in enumerate(itertools.product(plan["test_rates"], plan["command_ticks"])):
        for fault, scale in plan["fault_scales"].items():
            if digest(seal) != sha:
                raise ValueError("sealed calibration changed before test")
            name = f"test_{i}_{fault}"
            frames, origin, travel = segment(out/name, config, rate, scale, fault, tick)
            for case, method in itertools.product(plan["delivery"], ("scaled", "fixed")):
                residual = residuals if method == "scaled" else [v-travel/rate for v in fixed]
                r, log = replay(frames, origin, travel, rate, residual, config["timing"], case)
                runs.append({"id": name, "fault": fault, "case": case, "method": method, "command_at_s": origin, **r})
                save(out/name/f"{case}_{method}.json", log)
    groups = {}
    for case, method, fault in itertools.product(plan["delivery"], ("scaled", "fixed"), plan["fault_scales"]):
        subset = [r for r in runs if (r["case"], r["method"], r["fault"]) == (case, method, fault)]
        groups[f"{case}/{method}/{fault}"] = {"n": len(subset), "alerts": sum(r["first"] is not None for r in subset),
            "eligible": sum(r["eligible_ticks"]>0 for r in subset), "valid_end": sum(r["history_valid_at_end"] for r in subset)}
    files = {p.relative_to(out).as_posix(): digest(p) for folder in out.iterdir() if folder.is_dir()
             for p in folder.iterdir() if p.name in ("observation.json", "issued_command.json", "evaluator_only.json")}
    report = {"recordings": len(cal)+len(runs)//(2*len(plan["delivery"])), "replays": len(runs), "groups": groups, "trials": runs,
              "residuals_s": residuals, "fixed_elapsed_s": fixed, "physical_validation": False}
    save(out/"results.json", report)
    save(out/"manifest.json", {"plan_sha256": digest(plan_path), "config_sha256": digest(config_path), "seal_sha256": sha, "inputs": files})
    print(json.dumps({k:v for k,v in report.items() if k!="trials"}), flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser();p.add_argument("--plan",type=Path,default=HERE/"experiments/a1_endpoint_20261116.json");p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();study(a.plan,a.output)
