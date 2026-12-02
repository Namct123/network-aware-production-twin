"""Verify the archived conveyor inputs and freeze the replay-only data."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
LAB = PROJECT / "mujoco"
FILES = (
    "command_history.py", "config.py", "eta_ml.py", "eta_monitor.py", "event_window.py",
    "innovation.py", "parametric_cell.py", "pulse_observer.py", "signals.py", "study_network_jitter.py",
    "configs/reconfigurable_cell_20261030.json", "models/eta_residual_v1.json",
    "models/eta_monitor_v1.json",
)
CHANNELS = ("ps1", "ps2")


def prepare(archive):
    receipt_path = PROJECT / "docker/evidence/candidate-20261106-network-clock.json"
    historical_path = PROJECT / "paper/evidence/network_jitter_replay.json"
    design_path = LAB / "experiments/asrh_conveyor_design.json"
    receipt = json.loads(receipt_path.read_bytes())["recording_input_sha256"]
    manifest = json.loads((archive / "manifest.json").read_bytes())["inputs"]
    if manifest != receipt or len(receipt) != 72:
        raise ValueError("The archive manifest must match all 72 published raw input hashes")

    recordings = {}
    for name, expected in receipt.items():
        raw = (archive / name).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Archived input SHA-256 mismatch: {name}")
        case, filename = name.split("/")
        rows = [json.loads(line) for line in raw.splitlines()]
        record = recordings.setdefault(case, {})
        if filename == "observations.jsonl":
            record["observations"] = [
                {**row, **{key: {k: row[key][k] for k in CHANNELS}
                           for key in ("values", "quality")}} for row in rows
            ]
        elif filename == "issued_commands.jsonl":
            record["commands"] = [{"time_s": row["time_s"], "command": {"long": row["command"]["long"]}}
                                  for row in rows]
        else:
            raise ValueError(f"Unexpected historical input: {name}")
    historical = json.loads(historical_path.read_bytes())
    return {
        "design": json.loads(design_path.read_bytes()),
        "provenance_sha256": {path.name: sha256(path.read_bytes()).hexdigest()
                              for path in (design_path, receipt_path, historical_path, archive / "manifest.json")},
        "recording_sha256": receipt,
        "recordings": recordings,
        "baseline_receipt": historical["runs"],
        "sources": {name: (LAB / name).read_bytes().decode("utf-8") for name in FILES},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    request = prepare(args.archive)
    with args.output.open("x", encoding="utf-8", newline="\n") as destination:
        json.dump(request, destination, allow_nan=False)
        destination.write("\n")
