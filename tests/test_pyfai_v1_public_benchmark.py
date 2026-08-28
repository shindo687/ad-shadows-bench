import hashlib
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "contrib" / "pyfai-benchmark" / "candidate-public-v1"


def test_stored_pyfai_public_receipts_are_strict_and_recomputable():
    subprocess.run(
        [sys.executable, str(BENCHMARK / "check_results.py")],
        cwd=ROOT,
        check=True,
    )


def test_frozen_public_pool_and_thin_adapter_are_byte_preserved():
    assert hashlib.sha256((BENCHMARK / "frozen-r1" / "cases.json").read_bytes()).hexdigest() == (
        "4e8bda7d7fa1b6d81af6f411ae0ade9fb5b6842f26d38b6f4d528e7ee9a077b6"
    )
    assert hashlib.sha256((BENCHMARK / "adapter.py").read_bytes()).hexdigest() == (
        "ea5802c8efdd4a7c514b1be64b7a3cd39949e7af4f709ccdbdb6f83c2c4ab06f"
    )


def test_public_runner_has_no_candidate_source_or_custody_dependency():
    runner = (BENCHMARK / "run_correctness.py").read_text(encoding="utf-8")
    utility = (BENCHMARK / "run_utility.py").read_text(encoding="utf-8")
    for forbidden in ("ADCT_custody", "hidden-cases", "private-receipts", "inputs/candidate/src"):
        assert forbidden not in runner
        assert forbidden not in utility
