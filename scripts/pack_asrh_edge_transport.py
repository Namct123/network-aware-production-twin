"""Đóng gói ứng viên đã khóa và nguồn mô phỏng cho ASRH."""

import argparse
import json
from pathlib import Path
import subprocess

from pack_asrh_conveyor_jitter import FILES, LAB
from pack_asrh_edge_history import EXTRA


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    design = json.loads((LAB / "experiments/asrh_edge_transport_design.json").read_bytes())
    names = (*FILES, *EXTRA, "asrh_edge_history_worker.py")
    sources = {name: subprocess.check_output(
        ["git", "show", f"{design['candidate_sha']}:mujoco/{name}"], cwd=LAB).decode()
               for name in names}
    sources["edge_transport_model.py"] = (LAB / "edge_transport_model.py").read_text(encoding="utf-8")
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump({"design": design, "sources": sources}, stream, ensure_ascii=False)
