"""Strict structural and arithmetic checks for stored pyFAI v1 receipts."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
EXPECTED_CANDIDATE = {
    "repository": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/pyfai-ad-package-v1.git",
    "commit": "c9b148cde21937af389d9cacb5b9cb0d878e500c",
    "tree": "dcdc77eafda1076bcf83c0ea5b33b770eca3fddf",
}
EXPECTED_WHEEL = "346bcc75590780cb7e17c1d69f790151aa53dd03d1207ac2d17c89e617e6b2da"
CORRECTNESS_KEYS = {
    "artifact", "candidate_findings", "candidate_identity", "cases", "coverage",
    "derivative_evidence", "domain_negatives", "format", "host_identity", "nonclaims",
    "problem_identity", "r1_pool", "r1_receipts", "reason", "result", "supersessions",
    "triage", "unsupported_gaps", "utility_evidence",
}
UTILITY_KEYS = {
    "artifact", "benchmark_contract", "candidate_identity", "cases", "claims",
    "correctness_prerequisite", "environment", "format", "host_identity", "nonclaims",
    "problem_identity", "status", "superseded_attempts", "superseded_prerequisite_results",
}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_strict(path: Path):
    def reject_constant(value):
        raise ValueError(f"non-JSON numeric constant {value} in {path}")

    value = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_object,
        parse_constant=reject_constant,
    )

    def walk(item, location="$"):
        if isinstance(item, dict):
            for key, nested in item.items():
                walk(nested, f"{location}.{key}")
        elif isinstance(item, list):
            for index, nested in enumerate(item):
                walk(nested, f"{location}[{index}]")
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError(f"non-finite number at {location} in {path}")

    walk(value)
    return value


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close(left, right, tolerance=1e-12):
    return math.isclose(float(left), float(right), rel_tol=tolerance, abs_tol=tolerance)


def main():
    for path in sorted(RESULTS.glob("*.json")):
        load_strict(path)

    correctness_path = RESULTS / "correctness.json"
    correctness = load_strict(correctness_path)
    assert set(correctness) == CORRECTNESS_KEYS
    assert correctness["format"] == "adct-pyfai-public-correctness-v1"
    assert correctness["result"] == "public_correctness_pass"
    assert correctness["candidate_identity"] == EXPECTED_CANDIDATE
    assert correctness["artifact"]["sha256"] == EXPECTED_WHEEL
    assert len(correctness["cases"]) == 8
    assert all(case["status"] == "pass" for case in correctness["cases"])
    assert len(correctness["coverage"]["checked"]) == 16
    assert correctness["coverage"]["uncovered"] == []
    assert correctness["derivative_evidence"]["status"] == "pass"
    assert correctness["derivative_evidence"]["max_absolute_error"] <= 2e-8
    assert correctness["domain_negatives"]["status"] == "pass"
    assert len(correctness["domain_negatives"]["cases"]) == 5
    assert all(case["status"] == "pass" for case in correctness["domain_negatives"]["cases"])
    assert len(correctness["unsupported_gaps"]) == 13
    assert correctness["candidate_findings"] == []

    provenance = load_strict(ROOT / "PROVENANCE.json")
    assert provenance["format"] == "adct-pyfai-public-provenance-v1"
    assert provenance["candidate"]["merge_commit"] == EXPECTED_CANDIDATE["commit"]
    assert provenance["candidate"]["tree"] == EXPECTED_CANDIDATE["tree"]
    assert provenance["artifact"]["sha256"] == EXPECTED_WHEEL
    assert provenance["examiner_context"]["opened_or_used"] is False
    for result in provenance["results"].values():
        assert sha256(ROOT / result["path"]) == result["sha256"]

    utility = load_strict(RESULTS / "utility.json")
    assert set(utility) == UTILITY_KEYS
    assert utility["format"] == "adct-pyfai-public-utility-v1"
    assert utility["status"] == "utility_complete"
    assert utility["candidate_identity"] == EXPECTED_CANDIDATE
    assert utility["artifact"]["sha256"] == EXPECTED_WHEEL
    assert utility["correctness_prerequisite"]["result"] == "public_correctness_pass"
    assert utility["correctness_prerequisite"]["sha256"] == sha256(correctness_path)
    assert len(utility["cases"]) == 6
    assert len(utility["superseded_attempts"]) == 2
    assert len(utility["superseded_prerequisite_results"]) == 1
    for row in utility["cases"]:
        assert row["accuracy"]["pass"] is True
        assert len(row["ad"]["warmup_wall_seconds"]) == 2
        assert len(row["ad"]["raw_repetition_wall_seconds"]) == 7
        assert len(row["no_ad_fd"]["warmup_wall_seconds"]) == 2
        assert len(row["no_ad_fd"]["raw_repetition_wall_seconds"]) == 7
        assert close(
            row["ad"]["median_wall_seconds"],
            statistics.median(row["ad"]["raw_repetition_wall_seconds"]),
        )
        assert close(
            row["no_ad_fd"]["median_wall_seconds"],
            statistics.median(row["no_ad_fd"]["raw_repetition_wall_seconds"]),
        )
        expected_speedup = (
            row["no_ad_fd"]["median_wall_seconds"] / row["ad"]["median_wall_seconds"]
        )
        assert close(row["speedup"], expected_speedup)
        assert close(row["speedups"]["steady_state"]["ratio"], expected_speedup)
        assert row["fd_calibration"]["function_evaluations"] == (
            2 * row["dimensions"]["parameters"] * 7
        )
        assert row["no_ad_fd"]["primal_evaluations_per_gradient"] == (
            2 * row["dimensions"]["parameters"]
        )
        assert row["ad"]["differentiated_evaluations_per_gradient"] == 1
        assert row["ad"]["peak_rss_kib"] > 0
        assert row["no_ad_fd"]["peak_rss_kib"] > 0
        for measurement in row["speedups"].values():
            expected_class = "positive" if measurement["ratio"] > 1 else "nonpositive_preserved"
            assert measurement["classification"] == expected_class

    print("pyFAI public receipts: strict PASS")


if __name__ == "__main__":
    main()
