#!/usr/bin/env python3
"""Dependency-free repository-hygiene checks for the sanitized import."""

from __future__ import annotations

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "collection-metadata" / "SANITIZED_MANIFEST.json"


def files() -> list[Path]:
    return sorted(path for path in ROOT.rglob("*") if path.is_file())


class SanitizedCollectionTests(unittest.TestCase):
    def test_01_source_identities_and_counts(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["base_commit"], "246594e6fa9b31f1cba5048468d1a2d7f4c4b9ec")
        self.assertEqual(data["source_commit"], "8e94556d371234a479acd6ba7513f3cd6685fed3")
        self.assertEqual(data["source_path_count"], 183)
        self.assertEqual(data["proposal_path_count"], len(files()))

    def test_02_scope_is_regular_files_only(self):
        self.assertTrue(all(path.is_file() and not path.is_symlink() for path in files()))
        self.assertTrue(all(ROOT in path.parents for path in files()))

    def test_03_forbidden_artifacts_are_absent(self):
        suffixes = {".pdf", ".gz", ".tgz", ".zip", ".so", ".pyc", ".o", ".a"}
        parts = {"__pycache__", ".pytest_cache", "build"}
        magic = (b"\x7fELF", b"%PDF", b"PK\x03\x04", b"\x1f\x8b")
        for path in files():
            self.assertNotIn(path.suffix.lower(), suffixes, path)
            self.assertTrue(parts.isdisjoint(path.parts), path)
            self.assertFalse(path.read_bytes()[:4].startswith(magic), path)

    def test_04_json_is_strict(self):
        def reject(value):
            raise ValueError(value)
        for path in files():
            if path.suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"), parse_constant=reject)

    def test_05_python_source_compiles(self):
        for path in files():
            if path.suffix == ".py":
                compile(path.read_text(encoding="utf-8"), str(path), "exec")

    def test_06_no_local_paths_or_credential_shapes(self):
        terms = ["api[_-]?key", "pass" + "word", "BEGIN [A-Z ]*PRIVATE " + "KEY"]
        pattern = re.compile(r"/(?:home|tmp|mnt)/|AKIA[0-9A-Z]{16}|" + "|".join(terms), re.I)
        for path in files():
            self.assertIsNone(pattern.search(path.read_text(encoding="utf-8", errors="ignore")), path)

    def test_07_candidate_access_is_zero(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["candidate_access"], {"imports": 0, "calls": 0, "runs": 0})
        pattern = re.compile(r"^\s*(?:from|import)\s+.*candidate", re.I | re.M)
        for path in files():
            if path.suffix == ".py":
                self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")), path)

    def test_08_license_and_provenance_pointers_exist(self):
        required = [
            "paper/paper-812599004821979136-webina-five-benchmarks/inputs/SOURCE_MANIFEST.json",
            "paper/paper-812599004821979136-webina-five-benchmarks/inputs/paper-assets/LICENSE.md",
            "paper/paper-864979936962674891-vina-gpu2-ripk-screen/input/paper-assets/LICENSE",
            "paper/paper-885126591464604320-ac2-vina-pdbbind/README.md"
        ]
        self.assertTrue(all((ROOT / path).is_file() for path in required))

    def test_09_case_claim_files_are_fail_closed(self):
        claims = [
            "README.md",
            "paper/paper-1162457460435320832-hthq-ten-target-screen/README.md",
            "paper/paper-812599004821979136-webina-five-benchmarks/SOURCE_RECORD.md",
            "paper/paper-864979936962674891-vina-gpu2-ripk-screen/README.md",
            "paper/paper-885126591464604320-ac2-vina-pdbbind/README.md"
        ]
        marker = "non-runnable historical evidence"
        self.assertTrue(all(marker in (ROOT / path).read_text(encoding="utf-8").lower() for path in claims))

    def test_10_stored_partial_marker_is_preserved(self):
        path = ROOT / "paper/paper-812599004821979136-webina-five-benchmarks/fresh-output.json"
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["status"], "PARTIAL")

    def test_11_black_box_outcomes_and_non_runnable_contract(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        rows = data["black_box_source_test_runs"]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["exit_code"] == 1 for row in rows))
        self.assertTrue(all(row["blocker"].startswith("ModuleNotFoundError:") for row in rows))
        contract = data["delivery_contract"]
        self.assertEqual(contract["classification"], "NON_RUNNABLE_HISTORICAL_EVIDENCE_SNAPSHOT")
        self.assertEqual(contract["runnable_cases"], [])
        self.assertFalse(contract["retained_python_files_are_runnable_entrypoints"])
        self.assertTrue(all(not (ROOT / path).exists() for path in contract["absent_runners"]))
        self.assertTrue(all(not (ROOT / path).exists() for path in contract["absent_required_assets"]))
        self.assertTrue(all((ROOT / path).is_file() for path in contract["retained_non_runnable_python"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
