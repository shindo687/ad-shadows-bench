#!/usr/bin/env python3
from pathlib import Path
import json

root = Path(__file__).resolve().parent
expected = json.loads((root / "expected.json").read_text())
fresh = json.loads((root / "fresh-output.json").read_text())
assert fresh["status"] == "PASS" and fresh["workflow_id"] == expected["workflow_id"]
assert fresh["peak_abs_error_rad"] < expected["peak_abs_error_limit_rad"]
assert fresh["roundtrip_profile_correlation"] > expected["roundtrip_correlation_min"]
assert fresh["candidate_imports"] == fresh["candidate_calls"] == 0
print(f"{fresh['workflow_id']} PASS")

