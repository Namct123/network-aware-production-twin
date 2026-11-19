"""Replay archived conveyor traces under bounded synthetic jitter."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from config import load_config
from eta_monitor import EtaEventMonitor
from signals import SignalFrame

HERE = Path(__file__).resolve().parent
SEEDS = (11, 23, 47)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def schedule(observations, seed, fifo):
    rng = Random(seed)
    deliveries = []
    latest = 0.0
    for row in observations:
        delay = min(0.12, max(0.06, rng.lognormvariate(-2.5257286443, 0.25)))
        arrival = row["source_time_s"] + delay
        if fifo:
            arrival = max(arrival, latest + 1e-6)
        latest = arrival
        deliveries.append((arrival, row["sequence"], row))
    return sorted(deliveries, key=lambda item: (item[0], item[1]))


def replay(deliveries, commands, config, model, settings, age_gate):
    cfg = deepcopy(config)
    if not age_gate:
        cfg["timing"]["max_age_s"] = 1.0  # All scheduled deliveries are under 1 s.
    monitor = EtaEventMonitor(cfg, model, settings, "constant")
    assert commands[0]["time_s"] == 0.0
    speed = commands[0]["command"]["long"]
    assert speed > 0 and all(row["command"]["long"] == speed for row in commands)
    monitor.pulse.core.commands.record(0.0, speed)
    monitor.speed = speed
    active = late = out_of_order = 0
    alert = False
    highest = -1
    last_time = -1.0
    for arrival, sequence, row in deliveries:
        now = max(arrival, last_time + 1e-9)
        last_time = now
        late += now - row["source_time_s"] > 0.1 + 1e-9
        out_of_order += sequence < highest
        highest = max(highest, sequence)
        delivered = SignalFrame(**{**row, "received_time_s": now})
        result = monitor.observe(delivered, now)
        eligible = result["basis"] == "eta_constant"
        active += eligible
        alert |= eligible and result["alert"]
    return {"usable": bool(active), "alert": alert, "late_samples": late,
            "out_of_order_samples": out_of_order, "samples": len(deliveries)}


def study(recordings):
    config = load_config(HERE / "configs/reconfigurable_cell_20261030.json")
    assert config["timing"]["max_age_s"] == 0.1
    model_file = HERE / "models/eta_residual_v1.json"
    model, settings = load(model_file), load(HERE / "models/eta_monitor_v1.json")
    assert sha256(model_file.read_bytes()).hexdigest() == settings["model_sha256"]
    inputs = load(recordings / "manifest.json")["inputs"]
    results = []
    for folder in sorted(recordings.glob("condition_*")):
        if not folder.is_dir():
            continue
        for name in ("observations.jsonl", "issued_commands.jsonl"):
            assert sha256((folder / name).read_bytes()).hexdigest() == inputs[f"{folder.name}/{name}"]
        obs = rows(folder / "observations.jsonl")
        commands = rows(folder / "issued_commands.jsonl")
        assert len(obs) == len(commands)
        assert all(o["source_time_s"] == c["time_s"] for o, c in zip(obs, commands))
        for seed in SEEDS:
            for fifo in (True, False):
                deliveries = schedule(obs, seed, fifo)
                for gate in (True, False):
                    result = replay(deliveries, commands, config, model, settings, gate)
                    assert (not fifo or not result["out_of_order_samples"])
                    assert (not result["alert"] or result["usable"])
                    results.append({"case": folder.name, "seed": seed,
                                    "fifo": fifo, "age_gate": gate, **result})
    assert len(results) == 36 * len(SEEDS) * 4
    groups = []
    for fifo in (True, False):
        for gate in (True, False):
            group = [r for r in results if (r["fifo"], r["age_gate"]) == (fifo, gate)]
            normal = [r for r in group if r["case"].endswith("_none")]
            faults = [r for r in group if not r["case"].endswith("_none")]
            groups.append({"fifo": fifo, "age_gate": gate, "normal_runs": len(normal),
                           "fault_runs": len(faults), "normal_usable": sum(r["usable"] for r in normal),
                           "fault_usable": sum(r["usable"] for r in faults),
                           "normal_findings": sum(r["alert"] for r in normal),
                           "fault_findings": sum(r["alert"] for r in faults),
                           **{k: sum(r[k] for r in group) for k in
                              ("late_samples", "out_of_order_samples", "samples")}})
    assert any(g["out_of_order_samples"] for g in groups if not g["fifo"])
    assert all(0 < g["late_samples"] < g["samples"] for g in groups)
    return {"scope": "post-hoc synthetic arrival replay; no field-network measurement",
            "recordings": 36, "seeds": SEEDS, "replays": len(results),
            "groups": groups, "runs": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = study(args.recordings)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["groups"], indent=2))
