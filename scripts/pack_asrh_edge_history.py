"""Đóng gói dữ liệu lịch sử, mã và lưới mô phỏng cho ASRH."""

import argparse
import json
from pathlib import Path

from pack_asrh_conveyor_jitter import LAB, prepare


EXTRA = ("asrh_conveyor_jitter_worker.py", "edge_history_replay.py", "calibrate_residual.py",
         "sensor_model.py", "run_cell.py", "model_profile.py", "production_cell.xml",
         "experiments/interval_calibration_20261105.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    request = prepare(args.archive)
    request.pop("baseline_receipt")
    request["design"] = json.loads((LAB / "experiments/asrh_edge_history_design.json").read_bytes())
    request["sources"].update({name: (LAB / name).read_text(encoding="utf-8") for name in EXTRA})
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(request, stream, ensure_ascii=False, allow_nan=False)
