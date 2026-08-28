import ast
import hashlib
import json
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


def test_host_fd_worker_imports_no_candidate_or_ad_runtime():
    for filename in ("host_fd_worker.py", "utility_product.py"):
        tree = ast.parse((BENCHMARK / filename).read_text(encoding="utf-8"))
        roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots.add(node.module.split(".")[0])
        assert roots.isdisjoint({"jax", "pyfai_ad"})


def test_unused_xpad_and_mx_ceria_bundles_are_not_carried():
    paper = ROOT / "contrib" / "pyfai-benchmark" / "paper"
    assert not (paper / "paper-814645240198594562-xpad-distortion").exists()
    assert not (paper / "paper-817353561980534785-mx-ceria-translation-goniometer").exists()


def test_whitespace_exemptions_are_exact_hash_bound_inputs():
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    exempted = [line.split()[0] for line in attributes if line and not line.startswith("#")]
    assert len(exempted) == 13
    cases = {
        "paper-doi-10-12693-aphyspola-148-303-pdsi": (
            ROOT / "contrib" / "pyfai-benchmark" / "paper"
            / "paper-doi-10-12693-aphyspola-148-303-pdsi"
        ),
        "public-project-zenodo-7579679-lightform-caking": (
            ROOT / "contrib" / "pyfai-benchmark" / "paper"
            / "public-project-zenodo-7579679-lightform-caking"
        ),
    }
    for case_id, case_root in cases.items():
        manifest = json.loads((case_root / "inputs" / "SOURCE_MANIFEST.json").read_text())
        hashes = {item["path"]: item["sha256"] for item in manifest["artifacts"]}
        prefix = f"contrib/pyfai-benchmark/paper/{case_id}/inputs/"
        case_paths = [path for path in exempted if path.startswith(prefix)]
        assert case_paths
        for path in case_paths:
            relative = path.removeprefix(prefix)
            assert relative in hashes
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == hashes[relative]


def test_current_receipts_use_narrow_correctness_and_independent_fd():
    correctness = json.loads((BENCHMARK / "results" / "correctness-v2.json").read_text())
    utility = json.loads((BENCHMARK / "results" / "utility-v2.json").read_text())
    assert correctness["coverage"]["scope"] == "bounded_partial_public_sampling"
    assert len(correctness["coverage"]["partially_checked_rows"]) == 4
    assert utility["format"] == "adct-pyfai-public-utility-v2"
    assert all(row["topology_equivalence"]["status"] == "pass" for row in utility["cases"])
