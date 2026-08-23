"""Regression controls for independent review findings F-001 through F-004."""

from __future__ import annotations

import copy
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np


REPOSITORY = Path(__file__).parents[1]
V1 = REPOSITORY / "templates/adct-task-repo/route-open-v1.0"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10_review_fixes", V1 / "verify_scope_v1.py")
ROUTE = _load_module("_adct_route_v10_review_fixes", V1 / "verify_route_contract_v1.py")
ISSUANCE = _load_module("_adct_issuance_v10_review_fixes", V1 / "verify_issuance_v1.py")
SNAPSHOT = _load_module("_adct_snapshot_v10_review_fixes", V1 / "snapshot_contract.py")


def _scope() -> dict:
    return copy.deepcopy(SCOPE.EXAMPLE)


def _policy() -> dict:
    return copy.deepcopy(ROUTE.POLICY_EXAMPLE)


def _issued_tuple(seed: str) -> dict:
    receipt = copy.deepcopy(ISSUANCE.RECEIPT_EXAMPLE)
    repository = f"https://authority.invalid/{seed}/task"
    ready_commit = seed * 40
    ready_tree = chr(ord(seed) + 1) * 40
    scope_sha256 = ROUTE.document_sha256(SCOPE.EXAMPLE)
    route_policy_sha256 = ROUTE.document_sha256(ROUTE.POLICY_EXAMPLE)
    acceptance_sha256 = ROUTE.file_sha256(V1 / "PACKAGE_QUALITY_CONTRACT_V1.md")
    receipt["repository"] = repository
    receipt["ready_authority"].update(
        {"ready_commit": ready_commit, "ready_tree": ready_tree}
    )
    closure = receipt["git_object_closure"]
    closure["ready_commit"] = ready_commit
    closure["ready_tree"] = ready_tree
    closure["ready_content"].update(
        {
            "scope_sha256": scope_sha256,
            "route_policy_sha256": route_policy_sha256,
            "task_local_acceptance_sha256": acceptance_sha256,
        }
    )
    return receipt


def _candidate_documents(receipt: dict) -> tuple[dict, dict]:
    declaration = copy.deepcopy(ROUTE.DECLARATION_EXAMPLE)
    delivery = copy.deepcopy(ROUTE.DELIVERY_EXAMPLE)
    authority = ROUTE.ready_authority_from_issuance(receipt)
    declaration["ready_authority"] = copy.deepcopy(authority)
    delivery["ready_authority"] = copy.deepcopy(authority)
    delivery["route_declaration_sha256"] = ROUTE.document_sha256(declaration)
    return declaration, delivery


def _engineering_tuple(seed: str) -> tuple[dict, dict]:
    candidate = {
        "repository": f"https://authority.invalid/{seed}/candidate",
        "commit": seed * 40,
        "tree": chr(ord(seed) + 1) * 40,
    }
    review = {
        "repository": f"https://authority.invalid/{seed}/issuance-review",
        "commit": chr(ord(seed) + 2) * 40,
        "tree": chr(ord(seed) + 3) * 40,
    }
    expected = {
        "schema_version": "adct-engineering-review-expected-authority-v1.0",
        "candidate_authority": candidate,
        "issuance_review_authority": review,
    }
    receipt = copy.deepcopy(ROUTE.ENGINEERING_RECEIPT_EXAMPLE)
    receipt.update(
        {
            "candidate_repository": candidate["repository"],
            "candidate_commit": candidate["commit"],
            "candidate_tree": candidate["tree"],
            "issuance_review_repository": review["repository"],
            "issuance_review_commit": review["commit"],
            "issuance_review_tree": review["tree"],
        }
    )
    return receipt, expected


class ExplicitAuthorityControls(unittest.TestCase):
    def test_two_nonexample_candidate_authority_tuples_pass(self):
        for seed in ("3", "6"):
            with self.subTest(seed=seed):
                issuance = _issued_tuple(seed)
                declaration, delivery = _candidate_documents(issuance)
                self.assertEqual(
                    ROUTE.candidate_contract_errors(
                        _scope(),
                        _policy(),
                        declaration,
                        delivery,
                        issuance,
                        scope_sha256=ROUTE.document_sha256(SCOPE.EXAMPLE),
                        route_policy_sha256=ROUTE.document_sha256(
                            ROUTE.POLICY_EXAMPLE
                        ),
                        acceptance_sha256=ROUTE.file_sha256(
                            V1 / "PACKAGE_QUALITY_CONTRACT_V1.md"
                        ),
                    ),
                    [],
                )

    def test_every_ready_authority_field_is_bound(self):
        issuance = _issued_tuple("3")
        baseline_declaration, baseline_delivery = _candidate_documents(issuance)
        replacement = {
            "ready_task_repository": "https://authority.invalid/changed",
            "ready_task_commit": "a" * 40,
            "ready_task_tree": "b" * 40,
            "scope_sha256": "c" * 64,
            "route_policy_sha256": "d" * 64,
            "task_local_acceptance_sha256": "e" * 64,
        }
        for document_name in ("declaration", "delivery"):
            for field, changed in replacement.items():
                with self.subTest(document=document_name, field=field):
                    declaration = copy.deepcopy(baseline_declaration)
                    delivery = copy.deepcopy(baseline_delivery)
                    target = declaration if document_name == "declaration" else delivery
                    target["ready_authority"][field] = changed
                    self.assertTrue(
                        ROUTE.candidate_contract_errors(
                            _scope(),
                            _policy(),
                            declaration,
                            delivery,
                            issuance,
                            scope_sha256=ROUTE.document_sha256(SCOPE.EXAMPLE),
                            route_policy_sha256=ROUTE.document_sha256(
                                ROUTE.POLICY_EXAMPLE
                            ),
                            acceptance_sha256=ROUTE.file_sha256(
                                V1 / "PACKAGE_QUALITY_CONTRACT_V1.md"
                            ),
                        )
                    )

    def test_every_issued_authority_input_field_is_bound(self):
        issuance = _issued_tuple("3")
        declaration, delivery = _candidate_documents(issuance)
        mutations = {
            "ready_task_repository": lambda value: value.__setitem__(
                "repository", "https://authority.invalid/changed"
            ),
            "ready_task_commit": lambda value: (
                value["ready_authority"].__setitem__("ready_commit", "a" * 40),
                value["git_object_closure"].__setitem__("ready_commit", "a" * 40),
            ),
            "ready_task_tree": lambda value: (
                value["ready_authority"].__setitem__("ready_tree", "b" * 40),
                value["git_object_closure"].__setitem__("ready_tree", "b" * 40),
            ),
            "scope_sha256": lambda value: value["git_object_closure"][
                "ready_content"
            ].__setitem__("scope_sha256", "c" * 64),
            "route_policy_sha256": lambda value: value["git_object_closure"][
                "ready_content"
            ].__setitem__("route_policy_sha256", "d" * 64),
            "task_local_acceptance_sha256": lambda value: value[
                "git_object_closure"
            ]["ready_content"].__setitem__(
                "task_local_acceptance_sha256", "e" * 64
            ),
        }
        for field, mutation in mutations.items():
            with self.subTest(field=field):
                changed = copy.deepcopy(issuance)
                mutation(changed)
                self.assertTrue(
                    ROUTE.candidate_contract_errors(
                        _scope(),
                        _policy(),
                        declaration,
                        delivery,
                        changed,
                        scope_sha256=ROUTE.document_sha256(SCOPE.EXAMPLE),
                        route_policy_sha256=ROUTE.document_sha256(
                            ROUTE.POLICY_EXAMPLE
                        ),
                        acceptance_sha256=ROUTE.file_sha256(
                            V1 / "PACKAGE_QUALITY_CONTRACT_V1.md"
                        ),
                    )
                )

    def test_two_nonexample_engineering_authority_tuples_pass(self):
        for seed in ("3", "6"):
            with self.subTest(seed=seed):
                receipt, expected = _engineering_tuple(seed)
                self.assertEqual(
                    ROUTE.engineering_receipt_errors(receipt, expected), []
                )

    def test_every_engineering_identity_field_is_bound(self):
        receipt, expected = _engineering_tuple("3")
        fields = (
            "candidate_repository",
            "candidate_commit",
            "candidate_tree",
            "issuance_review_repository",
            "issuance_review_commit",
            "issuance_review_tree",
        )
        for field in fields:
            with self.subTest(field=field):
                candidate = copy.deepcopy(receipt)
                candidate[field] = (
                    "https://authority.invalid/changed"
                    if field.endswith("repository")
                    else "f" * 40
                )
                self.assertTrue(
                    ROUTE.engineering_receipt_errors(candidate, expected)
                )


class ExactGitClosureControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="adct-v1-git-closure-")
        self.repository = Path(self.temporary.name) / "task"
        self.fixture = ISSUANCE.build_self_test_fixture(self.repository)

    def tearDown(self):
        self.temporary.cleanup()

    def _errors(self, review=None, receipt=None):
        return ISSUANCE.freeze_ready_errors(
            review or self.fixture["review"],
            receipt or self.fixture["receipt"],
            self.repository,
        )

    def test_real_commit_tree_parent_and_content_closure_passes(self):
        self.assertEqual(self._errors(), [])
        # The validator consumes committed tree bytes, not a mutable worktree alias.
        (self.repository / "PACKAGE_SCOPE.json").write_text("{}\n", encoding="utf-8")
        self.assertEqual(self._errors(), [])

    def test_self_parent_and_child_equal_parent_are_rejected(self):
        receipt = copy.deepcopy(self.fixture["receipt"])
        author = receipt["author_authority"]["commit"]
        receipt["freeze_authority"].update(
            {"commit": author, "parent_commit": author}
        )
        receipt["git_object_closure"].update(
            {"freeze_commit": author, "freeze_parent_commit": author}
        )
        self.assertTrue(self._errors(receipt=receipt))

    def test_commit_tree_and_ready_freeze_tree_contradictions_are_rejected(self):
        receipt = copy.deepcopy(self.fixture["receipt"])
        receipt["ready_authority"]["ready_tree"] = receipt["freeze_authority"][
            "tree"
        ]
        receipt["git_object_closure"]["ready_tree"] = receipt[
            "freeze_authority"
        ]["tree"]
        self.assertTrue(self._errors(receipt=receipt))

    def test_wrong_committed_content_digest_is_rejected(self):
        receipt = copy.deepcopy(self.fixture["receipt"])
        receipt["git_object_closure"]["ready_content"]["scope_sha256"] = "0" * 64
        self.assertTrue(self._errors(receipt=receipt))

    def test_merge_ready_commit_is_rejected(self):
        receipt = copy.deepcopy(self.fixture["receipt"])
        closure = receipt["git_object_closure"]
        environment = {
            **os.environ,
            "GIT_AUTHOR_NAME": "ADCT review fixture",
            "GIT_AUTHOR_EMAIL": "adct@example.invalid",
            "GIT_COMMITTER_NAME": "ADCT review fixture",
            "GIT_COMMITTER_EMAIL": "adct@example.invalid",
        }
        merge_commit = subprocess.check_output(
            [
                "git",
                "-C",
                str(self.repository),
                "commit-tree",
                closure["ready_tree"],
                "-p",
                closure["freeze_commit"],
                "-p",
                receipt["author_authority"]["commit"],
            ],
            input=b"synthetic merge\n",
            env=environment,
        ).decode("ascii").strip()
        receipt["ready_authority"]["ready_commit"] = merge_commit
        closure["ready_commit"] = merge_commit
        self.assertTrue(self._errors(receipt=receipt))


class NumericPolicyParityControls(unittest.TestCase):
    VALID = {
        "real": ("float16", "float32", "float64"),
        "complex": ("complex64", "complex128"),
        "integer": (
            "int8",
            "int16",
            "int32",
            "int64",
            "uint8",
            "uint16",
            "uint32",
            "uint64",
        ),
    }

    def test_closed_dtype_set_has_schema_semantic_runtime_parity(self):
        for numeric_type, dtypes in self.VALID.items():
            for dtype in dtypes:
                with self.subTest(numeric_type=numeric_type, dtype=dtype):
                    scope = _scope()
                    policy = scope["required_entries"][0][
                        "output_validation_contract"
                    ]["products"][0]
                    policy.update({"numeric_type": numeric_type, "dtype": dtype})
                    self.assertEqual(SCOPE.validation_errors(scope), ([], []))
                    runtime = SNAPSHOT.TaskFrozenOutputPolicy(
                        numeric_type=numeric_type,
                        dtype=dtype,
                        shape=(),
                        finite=True,
                    )
                    value = np.asarray(1, dtype=np.dtype(dtype))
                    np.testing.assert_array_equal(
                        SNAPSHOT.validate_numeric_output(value, runtime), value
                    )

    def test_kind_mismatches_fail_scope_and_runtime(self):
        controls = (
            ("real", "complex128"),
            ("real", "int64"),
            ("complex", "float64"),
            ("integer", "float64"),
        )
        for control in controls:
            numeric_type, dtype = control[:2]
            with self.subTest(numeric_type=numeric_type, dtype=dtype):
                scope = _scope()
                policy = scope["required_entries"][0][
                    "output_validation_contract"
                ]["products"][0]
                policy.update({"numeric_type": numeric_type, "dtype": dtype})
                self.assertTrue(any(SCOPE.validation_errors(scope)))
                with self.assertRaises((TypeError, ValueError)):
                    SNAPSHOT.TaskFrozenOutputPolicy(numeric_type, dtype, (), True)

    def test_invalid_or_unsupported_dtypes_fail_closed(self):
        invalid = (
            "bool",
            "object",
            "str",
            "bytes",
            "datetime64[ns]",
            "timedelta64[ns]",
            "V8",
            "float128",
            "not-a-dtype",
        )
        for dtype in invalid:
            with self.subTest(dtype=dtype):
                scope = _scope()
                policy = scope["required_entries"][0][
                    "output_validation_contract"
                ]["products"][0]
                policy["dtype"] = dtype
                self.assertTrue(any(SCOPE.validation_errors(scope)))
                with self.assertRaises((TypeError, ValueError)):
                    SNAPSHOT.TaskFrozenOutputPolicy("real", dtype, (), True)
        with self.assertRaises((TypeError, ValueError)):
            SNAPSHOT.TaskFrozenOutputPolicy(
                "real", np.dtype([("field", "float64")]), (), True
            )


class SnapshotRepresentationControls(unittest.TestCase):
    SUPPORTED_DTYPES = (
        "bool",
        "int8",
        "int16",
        "int32",
        "int64",
        "uint8",
        "uint16",
        "uint32",
        "uint64",
        "float16",
        "float32",
        "float64",
        "complex64",
        "complex128",
    )

    def test_mapping_keys_must_be_strings_and_round_trip_exactly(self):
        with self.assertRaisesRegex(TypeError, "mapping keys must be strings"):
            SNAPSHOT.VerifiedSnapshot.capture({1: "value"})
        value = {"1": {"nested": [1, b"two", None]}}
        material = SNAPSHOT.VerifiedSnapshot.capture(value).materialize()
        self.assertEqual(material, value)
        self.assertIsInstance(next(iter(material)), str)

    def test_every_supported_array_dtype_round_trips_exactly(self):
        for dtype in self.SUPPORTED_DTYPES:
            with self.subTest(dtype=dtype):
                value = np.asarray([[0, 1], [2, 3]], dtype=np.dtype(dtype))
                snapshot = SNAPSHOT.VerifiedSnapshot.capture(value)
                material = snapshot.materialize()
                self.assertEqual(material.dtype, value.dtype)
                self.assertEqual(material.shape, value.shape)
                self.assertEqual(material.tobytes(), value.tobytes())
                self.assertIsNot(material, value)

    def test_unsupported_object_flexible_and_structured_arrays_fail_at_capture(self):
        invalid = (
            np.asarray([object()], dtype=object),
            np.asarray(["text"], dtype="U4"),
            np.asarray([b"text"], dtype="S4"),
            np.asarray(["2026-08-23"], dtype="datetime64[D]"),
            np.asarray([1], dtype="timedelta64[D]"),
            np.asarray([(1.0,)], dtype=[("field", "float64")]),
            np.asarray([b"12345678"], dtype="V8"),
        )
        for value in invalid:
            with self.subTest(dtype=str(value.dtype)):
                with self.assertRaisesRegex(TypeError, "unsupported ndarray dtype"):
                    SNAPSHOT.VerifiedSnapshot.capture(value)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
