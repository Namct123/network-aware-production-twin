"""Khóa nguồn mô phỏng và các trường MQTT dùng để chấm."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from pack_asrh_conveyor_jitter import FILES, LAB, PROJECT
from pack_asrh_edge_history import EXTRA


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_bytes())
    logs = {}
    for name, digest in receipt["raw_log_sha256"].items():
        content = (args.archive / name).read_bytes()
        if sha256(content).hexdigest() != digest:
            raise ValueError(f"Hash log không khớp: {name}")
        fields = ("alert_time_s", "pause_next_requested", "local_matched_alert_s", "request_arrived_s",
                  "request_checked_s", "pause_origin", "local_watchdog", "request_issued_s", "feed_boundary_s")
        log = json.loads(content.splitlines()[-1])
        logs[name] = {k: log[k] for k in fields if k in log}
    evidence = PROJECT / "docker/evidence"
    old_ml = evidence / "candidate-20261106-eta-ml-v2.json"
    old_monitor = evidence / "candidate-20261106-eta-monitor-v2.json"
    names = dict.fromkeys((*FILES, *EXTRA))
    sources = {name: (LAB / name).read_text(encoding="utf-8") for name in names}
    request = {"design": json.loads((PROJECT / "research_sync/atmae_evidence_design.json").read_bytes()),
               "sources": sources, "mqtt": logs, "mqtt_log_hashes": receipt["raw_log_sha256"],
               "mqtt_candidate": receipt["candidate_id"], "mqtt_source_sha256": receipt["source_sha256"],
               "ml": json.loads(old_ml.read_bytes())["study"],
               "monitor_settings": json.loads(old_monitor.read_bytes())["monitor_settings"],
               "source_hashes": {p.name: sha256(p.read_bytes()).hexdigest() for p in (args.receipt, old_ml, old_monitor)}}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(request, stream, ensure_ascii=False)
