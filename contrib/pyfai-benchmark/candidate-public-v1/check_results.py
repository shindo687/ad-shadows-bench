"""Strict structural and arithmetic checks for stored pyFAI v1 receipts."""

from __future__ import annotations

import ast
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
CORRECTNESS_V2_KEYS = {
    "artifact", "candidate_findings", "candidate_identity", "cases", "coverage",
    "derivative_evidence", "domain_negatives", "dtype_evidence", "format",
    "host_identity", "nonclaims", "preserved_prior_results", "problem_identity",
    "r1_pool", "r1_receipts", "reason", "result", "supersessions", "triage",
    "unsupported_gaps", "utility_evidence",
}
UTILITY_V2_KEYS = {
    "artifact", "benchmark_contract", "candidate_identity", "cases", "claims",
    "correctness_prerequisite", "environment", "format", "host_identity",
    "independent_fd_worker", "nonclaims", "preserved_prior_results",
    "problem_identity", "status",
}


def object_without_duplicates(pairs):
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
        object_pairs_hook=object_without_duplicates,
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


def imported_roots(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def local_result_for_remote_path(remote_path):
    return RESULTS / Path(remote_path).name


def main():
    for path in sorted(RESULTS.glob("*.json")):
        load_strict(path)

    correctness_path = RESULTS / "correctness-v2.json"
    correctness = load_strict(correctness_path)
    assert set(correctness) == CORRECTNESS_V2_KEYS
    assert correctness["format"] == "adct-pyfai-public-correctness-v2"
    assert correctness["result"] == "public_correctness_pass"
    assert correctness["candidate_identity"] == EXPECTED_CANDIDATE
    assert correctness["artifact"]["sha256"] == EXPECTED_WHEEL
    assert len(correctness["cases"]) == 8
    assert all(case["status"] == "pass" for case in correctness["cases"])
    coverage = correctness["coverage"]
    assert coverage["scope"] == "bounded_partial_public_sampling"
    assert coverage["sampled_row_count"] == 16
    assert len(coverage["sampled_rows"]) == 16
    assert len(coverage["fully_checked_rows"]) == 12
    assert len(coverage["partially_checked_rows"]) == 4
    assert coverage["not_sampled_rows"] == []
    assert coverage["failed_rows"] == []
    assert correctness["derivative_evidence"]["status"] == "pass"
    assert correctness["derivative_evidence"]["max_absolute_error"] <= 2e-8
    assert correctness["domain_negatives"]["status"] == "pass"
    assert len(correctness["domain_negatives"]["cases"]) == 5
    assert correctness["dtype_evidence"]["status"] == "pass"
    assert len(correctness["unsupported_gaps"]) == 13
    assert correctness["candidate_findings"] == []
    assert len(correctness["preserved_prior_results"]) == 2
    for prior in correctness["preserved_prior_results"]:
        assert sha256(local_result_for_remote_path(prior["path"])) == prior["sha256"]

    host_worker = ROOT / "host_fd_worker.py"
    product = ROOT / "utility_product.py"
    assert imported_roots(host_worker).isdisjoint({"jax", "pyfai_ad"})
    assert imported_roots(product).isdisjoint({"jax", "pyfai_ad"})

    utility = load_strict(RESULTS / "utility-v2.json")
    assert set(utility) == UTILITY_V2_KEYS
    assert utility["format"] == "adct-pyfai-public-utility-v2"
    assert utility["status"] == "utility_complete"
    assert utility["candidate_identity"] == EXPECTED_CANDIDATE
    assert utility["artifact"]["sha256"] == EXPECTED_WHEEL
    assert utility["correctness_prerequisite"]["result"] == "public_correctness_pass"
    assert utility["correctness_prerequisite"]["coverage_scope"] == coverage["scope"]
    assert utility["correctness_prerequisite"]["sha256"] == sha256(correctness_path)
    assert utility["independent_fd_worker"]["sha256"] == sha256(host_worker)
    assert utility["independent_fd_worker"]["product_sha256"] == sha256(product)
    assert len(utility["preserved_prior_results"]) == 4
    for prior in utility["preserved_prior_results"]:
        assert sha256(local_result_for_remote_path(prior["path"])) == prior["sha256"]
    assert len(utility["cases"]) == 6
    for row in utility["cases"]:
        parameters = row["dimensions"]["parameters"]
        assert row["topology_equivalence"]["status"] == "pass"
        checks = row["topology_equivalence"]["checks"]
        assert checks["coefficient_max_abs"] == 0.0
        assert all(
            checks[key] is True
            for key in (
                "coefficient_shape_equal", "coefficient_dtype_equal",
                "pixel_indices_equal", "bin_indices_equal", "image_shape_equal",
                "bin_count_equal", "nnz_equal",
            )
        )
        assert row["accuracy"]["pass"] is True
        assert row["ad"]["value_dtype"] == "float64"
        assert row["ad"]["gradient_dtype"] == "float64"
        assert len(row["ad"]["warmup_wall_seconds"]) == 2
        assert len(row["ad"]["raw_repetition_wall_seconds"]) == 7
        assert len(row["no_ad_fd"]["warmup_wall_seconds"]) == 2
        assert len(row["no_ad_fd"]["raw_repetition_wall_seconds"]) == 7
        assert row["fd_calibration"]["module_audit"] == {
            "forbidden_modules_loaded": [], "pass": True,
        }
        assert row["no_ad_fd"]["module_audit"] == {
            "forbidden_modules_loaded": [], "pass": True,
        }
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
        assert row["fd_calibration"]["gradient_only_primal_evaluations"] == (
            2 * parameters * 7
        )
        assert row["no_ad_fd"]["primal_evaluations_per_gradient_only"] == 2 * parameters
        assert row["no_ad_fd"]["primal_evaluations_per_value_and_gradient"] == (
            2 * parameters + 1
        )
        assert row["ad"]["differentiated_evaluations_per_value_and_gradient"] == 1
        assert row["ad"]["peak_rss_kib"] > 0
        assert row["no_ad_fd"]["peak_rss_kib"] > 0
        for measurement in row["speedups"].values():
            expected_class = (
                "positive" if measurement["ratio"] > 1 else "nonpositive_preserved"
            )
            assert measurement["classification"] == expected_class

    provenance = load_strict(ROOT / "PROVENANCE.json")
    assert provenance["format"] == "adct-pyfai-public-provenance-v2"
    assert provenance["candidate"]["merge_commit"] == EXPECTED_CANDIDATE["commit"]
    assert provenance["candidate"]["tree"] == EXPECTED_CANDIDATE["tree"]
    assert provenance["artifact"]["sha256"] == EXPECTED_WHEEL
    assert provenance["examiner_context"]["opened_or_used"] is False
    for result in provenance["results"].values():
        assert sha256(ROOT / result["path"]) == result["sha256"]

    print("pyFAI public receipts v2: strict PASS")


if __name__ == "__main__":
    main()
