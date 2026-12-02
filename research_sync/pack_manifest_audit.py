"""Đóng gói byte Git tại mốc lịch sử để ASRH kiểm toán ngoại tuyến."""

import argparse
import base64
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = "df58a9f657dd1ae30fbf193a2f8018b865fc8e65"
MANIFEST = "paper/evidence/source_manifest.json"
STARTUP = "docker/evidence/candidate-20261107-startup-eta.json"
A1 = "docker/evidence/candidate-20261116-a1-endpoint.json"


def blob(path):
    return subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)


def request():
    historical = json.loads(blob(MANIFEST))
    sources = {}
    for row in [*historical["literature_records"], *(r for group in historical["sources"].values() for r in group)]:
        path = row["path"]
        if path in sources:
            assert sources[path]["historical_sha256"] == row["sha256"]
            continue
        sources[path] = {"historical_sha256": row["sha256"],
                         "git_bytes": base64.b64encode(blob(path)).decode("ascii")}
    startup, a1 = (json.loads(blob(path)) for path in (STARTUP, A1))
    for path, value, receipt in (
        ("mujoco/experiments/startup_eta_20261107.json", startup["plan_sha256"], STARTUP),
        ("mujoco/experiments/a1_endpoint_20261116.json", a1["manifest"]["plan_sha256"], A1),
        *((path, a1["runtime_source_manifest"]["files"][path], A1)
          for path in ("mujoco/cylinder_endpoint.py", "mujoco/study_cylinder_endpoint.py")),
    ):
        sources[path]["receipt"] = {"path": receipt, "sha256": value}
    return {"source_commit": BASE, "sources": sources}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(request(), stream, ensure_ascii=False)
