#!/usr/bin/env python3
from pathlib import Path
import json

root = Path(__file__).resolve().parent
expected = json.loads((root / "expected.json").read_text())
fresh = json.loads((root / "fresh-output.json").read_text())
assert fresh["status"] == "PASS" and fresh["workflow_id"] == expected["workflow_id"]
assert fresh["preprocess_manual_max_abs_error"] < expected["preprocess_atol"]
assert fresh["rebin_vs_direct_max_abs_error"] < expected["rebin_direct_atol"]
assert fresh["candidate_imports"] == fresh["candidate_calls"] == 0
print(f"{fresh['workflow_id']} PASS")

