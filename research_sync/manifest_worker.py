"""Đối chiếu byte Git đã khóa với hồ sơ lịch sử."""

import base64
from collections import Counter
from hashlib import sha256
import json
import sys
import time


def audit(request):
    rows = []
    for path, source in request["sources"].items():
        git_bytes = base64.b64decode(source["git_bytes"], validate=True)
        if b"\r" in git_bytes or not git_bytes.endswith(b"\n"):
            raise ValueError(f"Byte Git ngoài quy ước LF: {path}")
        expected = source["historical_sha256"]
        variants = {"git": git_bytes, "crlf": git_bytes.replace(b"\n", b"\r\n"),
                    "final_crlf": git_bytes[:-1] + b"\r\n"}
        status = next((key for key, data in variants.items() if sha256(data).hexdigest() == expected), "unknown")
        rows.append({"path": path, "historical_sha256": expected,
                     "git_sha256": sha256(git_bytes).hexdigest(), "match": status,
                     "receipt": source.get("receipt")})
    counts = dict(Counter(row["match"] for row in rows))
    if counts != {"git": 4, "crlf": 30, "final_crlf": 4}:
        raise ValueError(f"Phân bố khác mốc kiểm toán: {counts}")
    if any(row["receipt"]["sha256"] != row["historical_sha256"]
           for row in rows if row["match"] == "final_crlf"):
        raise ValueError("Hash của biên nhận khác hash của manifest lịch sử")
    return {"source_commit": request["source_commit"], "counts": counts, "rows": rows}


if __name__ == "__main__":
    started = time.process_time()
    result = audit(json.load(sys.stdin))
    print(json.dumps({"result": result, "cpu_seconds": time.process_time() - started}))
