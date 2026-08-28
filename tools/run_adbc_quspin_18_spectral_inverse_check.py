#!/usr/bin/env python3
"""Run the Q18 checker from one fixed, non-circular authority contract."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import types
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
AUTHORIZATION_RELATIVE_PATH = (
    "benchmark/adbc-quspin-18-spectral-inverse-authority-v1.json"
)
EXPECTED_AUTHORIZATION_SHA256 = (
    "b79554b6dbfc8e5a83369f8cb961f021a01f29f81a2f1616b5cb2f755ef4fe6f"
)
AUTHORITY_RELATIVE_PATHS = {
    "specification": "benchmark/adbc-quspin-18-spectral-inverse-v1.json",
    "manifest": (
        "evidence/inputs/adbc-quspin-18-spectral-inverse-v1/target-manifest.json"
    ),
    "summary": (
        "evidence/probes/adbc-quspin-18-spectral-inverse-v1/"
        "numeric-reference-summary.json"
    ),
    "finite_difference_calibration": (
        "evidence/probes/adbc-quspin-18-spectral-inverse-v1/"
        "finite-difference-calibration.json"
    ),
    "reference": (
        "evidence/probes/adbc-quspin-18-spectral-inverse-v1/artifacts/"
        "l4-p3-numeric-reference.npz"
    ),
}
EXECUTION_RELATIVE_PATHS = {
    "builder": "tools/build_adbc_quspin_18_spectral_inverse_reference.py",
    "checker": "tools/check_adbc_quspin_18_spectral_inverse_reference.py",
    "reference_module": (
        "src/ad_shadows_bench/quspin_q18_spectral_inverse_reference.py"
    ),
}
EXTERNAL_OBSERVED_MODE = "external-observed-result"
FROZEN_REFERENCE_SELF_CHECK_MODE = "frozen-reference-self-check"
SELF_CHECK_ACKNOWLEDGEMENT = (
    "I_UNDERSTAND_FROZEN_REFERENCE_SELF_CHECK_IS_NOT_A_RELEASE_REVIEW"
)
THREAD_ENVIRONMENT = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)


class ContractError(ValueError):
    """Fail-closed authorization or execution-contract error."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


class StrictArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ContractError(
            "invalid_cli_arguments",
            "the formal caller received invalid command-line arguments",
        )


@dataclass(frozen=True)
class FileSnapshot:
    data: bytes
    sha256: str
    device: int
    inode: int
    size: int


def _fail(
    code: str, message: str, *, details: dict[str, Any] | None = None
) -> None:
    raise ContractError(code, message, details=details)


def _reject_nonstandard_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def _reject_duplicate_json_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_json_bytes(payload: bytes) -> dict[str, Any]:
    value = json.loads(
        payload.decode("utf-8"),
        parse_constant=_reject_nonstandard_json_constant,
        object_pairs_hook=_reject_duplicate_json_keys,
    )
    if type(value) is not dict:
        raise ValueError("top-level JSON value must be an object")
    return value


def _json_text(value: Any, *, indent: int | None = None) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        indent=indent,
        separators=(",", ":") if indent is None else None,
        allow_nan=False,
    )


def _stable_stat_identity(value: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _read_stable_regular_file(path: Path, *, role: str) -> FileSnapshot:
    """Hash and retain bytes from one opened, stable regular file."""

    absolute = Path(os.path.abspath(os.fspath(path)))
    try:
        path_stat = os.lstat(absolute)
    except OSError as error:
        _fail(
            "file_unavailable",
            "a required formal-caller file is unavailable",
            details={"role": role, "error_type": type(error).__name__},
        )
    if stat.S_ISLNK(path_stat.st_mode):
        _fail(
            "symbolic_link_forbidden",
            "symbolic links are forbidden at the formal-caller boundary",
            details={"role": role},
        )
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_BINARY", 0)
    try:
        descriptor = os.open(absolute, flags)
    except OSError as error:
        _fail(
            "file_open_failed",
            "a required formal-caller file could not be opened safely",
            details={"role": role, "error_type": type(error).__name__},
        )
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            _fail(
                "non_regular_file_forbidden",
                "only regular files are accepted by the formal caller",
                details={"role": role},
            )
        if (path_stat.st_dev, path_stat.st_ino) != (before.st_dev, before.st_ino):
            _fail(
                "file_replaced_during_open",
                "a formal-caller file changed while it was opened",
                details={"role": role},
            )
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
        payload = b"".join(chunks)
        if (
            _stable_stat_identity(before) != _stable_stat_identity(after)
            or len(payload) != before.st_size
        ):
            _fail(
                "unstable_file_snapshot",
                "a formal-caller file changed while its bytes were captured",
                details={"role": role},
            )
    finally:
        os.close(descriptor)
    return FileSnapshot(
        data=payload,
        sha256=hashlib.sha256(payload).hexdigest(),
        device=before.st_dev,
        inode=before.st_ino,
        size=before.st_size,
    )


def _same_type_and_value(actual: Any, expected: Any) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            _same_type_and_value(actual[key], expected[key]) for key in expected
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same_type_and_value(left, right)
            for left, right in zip(actual, expected, strict=True)
        )
    return bool(actual == expected)


def _require_exact(actual: Any, expected: Any, *, field: str) -> None:
    if not _same_type_and_value(actual, expected):
        _fail(
            "authorization_field_mismatch",
            "the fixed authorization record has an invalid field",
            details={
                "field": field,
                "expected_type": type(expected).__name__,
                "actual_type": type(actual).__name__,
            },
        )


def _validated_sha256(value: Any, *, field: str) -> str:
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        _fail(
            "authorization_sha256_invalid",
            "the fixed authorization record contains an invalid SHA256",
            details={"field": field},
        )
    return value


def _validate_authorization_document(document: dict[str, Any]) -> None:
    expected_top_level = {
        "authorization_id",
        "authorities",
        "boundary",
        "caller_contract",
        "evaluation_modes",
        "execution_bindings",
        "non_claims",
        "problem_id",
        "schema",
        "workflow_id",
    }
    if set(document) != expected_top_level:
        _fail(
            "authorization_top_level_mismatch",
            "the fixed authorization record has unexpected top-level fields",
        )
    for field, expected in {
        "authorization_id": "ADBC-QUSPIN-18-SPECTRAL-INVERSE-AUTHORITY-V1",
        "problem_id": "ADBC-QUSPIN-18",
        "schema": "adbc-quspin-18-spectral-inverse-authority-authorization-v1",
        "workflow_id": "QUSPIN-WF-15-SPECTRAL-INVERSE",
    }.items():
        _require_exact(document[field], expected, field=field)
    _require_exact(
        document["boundary"],
        {
            "candidate_accessed": False,
            "candidate_call_count": 0,
            "formal_performance_measurement_count": 0,
            "formal_scaling_registration_count": 0,
            "registered_execution_scale": "L4_P3",
        },
        field="boundary",
    )
    _require_exact(
        document["caller_contract"],
        {
            "authorization_path_override_allowed": False,
            "authorization_sha256_is_fixed_in_caller_source": True,
            "checker_and_reference_module_execute_from_verified_byte_snapshots": True,
            "expected_authority_sha256_values_are_read_only_from_this_record": True,
            "expected_authority_sha256_values_are_not_derived_from_target_files": True,
            "same_open_bytes_used_for_authorization_sha256_and_parse": True,
        },
        field="caller_contract",
    )
    _require_exact(
        document["evaluation_modes"],
        {
            EXTERNAL_OBSERVED_MODE: {
                "byte_identical_frozen_reference_copy_forbidden": True,
                "release_review_eligible": False,
            },
            FROZEN_REFERENCE_SELF_CHECK_MODE: {
                "exact_nonrelease_acknowledgement_required": True,
                "release_review_eligible": False,
                "self_check_cannot_substitute_for_independent_release_review": True,
            },
        },
        field="evaluation_modes",
    )
    _require_exact(
        document["non_claims"],
        [
            "This authorization does not contain a Candidate result.",
            "This authorization does not register a performance measurement.",
            "A frozen-reference self-check is not an independent release review.",
        ],
        field="non_claims",
    )

    authorities = document["authorities"]
    if type(authorities) is not dict or set(authorities) != set(
        AUTHORITY_RELATIVE_PATHS
    ):
        _fail(
            "authorization_authority_set_mismatch",
            "the fixed authorization record has the wrong authority set",
        )
    for name, expected_path in AUTHORITY_RELATIVE_PATHS.items():
        entry = authorities[name]
        if type(entry) is not dict or set(entry) != {"path", "sha256"}:
            _fail(
                "authorization_authority_entry_mismatch",
                "a fixed authority entry has the wrong structure",
                details={"authority_name": name},
            )
        _require_exact(entry["path"], expected_path, field=f"authorities.{name}.path")
        _validated_sha256(entry["sha256"], field=f"authorities.{name}.sha256")

    execution = document["execution_bindings"]
    if type(execution) is not dict or set(execution) != set(EXECUTION_RELATIVE_PATHS):
        _fail(
            "authorization_execution_set_mismatch",
            "the fixed authorization record has the wrong execution-file set",
        )
    for name, expected_path in EXECUTION_RELATIVE_PATHS.items():
        entry = execution[name]
        if type(entry) is not dict or set(entry) != {
            "executed_by_caller",
            "path",
            "sha256",
        }:
            _fail(
                "authorization_execution_entry_mismatch",
                "an execution-file entry has the wrong structure",
                details={"execution_name": name},
            )
        _require_exact(
            entry["executed_by_caller"],
            name in {"checker", "reference_module"},
            field=f"execution_bindings.{name}.executed_by_caller",
        )
        _require_exact(
            entry["path"], expected_path, field=f"execution_bindings.{name}.path"
        )
        _validated_sha256(
            entry["sha256"], field=f"execution_bindings.{name}.sha256"
        )


def load_authorization(
    *,
    repository_root: Path = ROOT,
    expected_authorization_sha256: str = EXPECTED_AUTHORIZATION_SHA256,
) -> tuple[dict[str, Any], dict[str, FileSnapshot]]:
    """Load one fixed authorization snapshot and verify executable bytes."""

    root = repository_root.resolve(strict=True)
    authorization_snapshot = _read_stable_regular_file(
        root / AUTHORIZATION_RELATIVE_PATH,
        role="authorization_contract",
    )
    if authorization_snapshot.sha256 != expected_authorization_sha256:
        _fail(
            "authorization_contract_sha256_mismatch",
            "the authorization record differs from the digest fixed in the caller",
            details={
                "expected_sha256": expected_authorization_sha256,
                "actual_sha256": authorization_snapshot.sha256,
            },
        )
    try:
        document = _load_json_bytes(authorization_snapshot.data)
    except (UnicodeError, json.JSONDecodeError, ValueError) as error:
        _fail(
            "authorization_contract_json_invalid",
            "the digest-verified authorization record is not strict JSON",
            details={"error_type": type(error).__name__},
        )
    _validate_authorization_document(document)

    snapshots: dict[str, FileSnapshot] = {
        "authorization": authorization_snapshot
    }
    for name, relative_path in EXECUTION_RELATIVE_PATHS.items():
        snapshot = _read_stable_regular_file(
            root / relative_path, role=f"execution:{name}"
        )
        snapshots[name] = snapshot
        expected = document["execution_bindings"][name]["sha256"]
        if snapshot.sha256 != expected:
            _fail(
                "execution_binding_sha256_mismatch",
                "an execution file differs from the fixed authorization record",
                details={
                    "execution_name": name,
                    "expected_sha256": expected,
                    "actual_sha256": snapshot.sha256,
                },
            )
    return document, snapshots


def _checker_arguments(document: dict[str, Any], args: argparse.Namespace) -> list[str]:
    authorities = document["authorities"]
    result = [
        str(ROOT / EXECUTION_RELATIVE_PATHS["checker"]),
        "--observed",
        os.fspath(args.observed),
        "--mode",
        args.mode,
        "--expected-specification-sha256",
        authorities["specification"]["sha256"],
        "--expected-manifest-sha256",
        authorities["manifest"]["sha256"],
        "--expected-summary-sha256",
        authorities["summary"]["sha256"],
        "--expected-finite-difference-calibration-sha256",
        authorities["finite_difference_calibration"]["sha256"],
        "--expected-reference-sha256",
        authorities["reference"]["sha256"],
    ]
    if args.acknowledgement is not None:
        result.extend(["--acknowledgement", args.acknowledgement])
    return result


def _execute_verified_checker(
    document: dict[str, Any],
    snapshots: dict[str, FileSnapshot],
    args: argparse.Namespace,
) -> tuple[int, dict[str, Any]]:
    """Execute only the already verified checker and reference-module bytes."""

    package_name = "ad_shadows_bench"
    module_name = f"{package_name}.quspin_q18_spectral_inverse_reference"
    package = types.ModuleType(package_name)
    package.__package__ = package_name
    package.__path__ = [os.fspath(ROOT / "src/ad_shadows_bench")]
    reference_module = types.ModuleType(module_name)
    reference_module.__file__ = os.fspath(
        ROOT / EXECUTION_RELATIVE_PATHS["reference_module"]
    )
    reference_module.__package__ = package_name
    reference_module.__loader__ = None
    reference_module.__spec__ = None

    old_package = sys.modules.get(package_name)
    old_reference_module = sys.modules.get(module_name)
    old_argv = sys.argv[:]
    old_sys_path = sys.path[:]
    old_thread_values = {name: os.environ.get(name) for name in THREAD_ENVIRONMENT}
    old_no_bytecode = os.environ.get("PYTHONDONTWRITEBYTECODE")
    output = io.StringIO()
    exit_code = 2
    try:
        for name in THREAD_ENVIRONMENT:
            os.environ[name] = "1"
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
        sys.modules[package_name] = package
        sys.modules[module_name] = reference_module
        setattr(
            package,
            "quspin_q18_spectral_inverse_reference",
            reference_module,
        )
        exec(
            compile(
                snapshots["reference_module"].data,
                reference_module.__file__,
                "exec",
            ),
            reference_module.__dict__,
        )
        sys.argv = _checker_arguments(document, args)
        checker_globals = {
            "__builtins__": __builtins__,
            "__file__": os.fspath(ROOT / EXECUTION_RELATIVE_PATHS["checker"]),
            "__name__": "__main__",
            "__package__": None,
        }
        try:
            with redirect_stdout(output):
                exec(
                    compile(
                        snapshots["checker"].data,
                        checker_globals["__file__"],
                        "exec",
                    ),
                    checker_globals,
                )
        except SystemExit as error:
            if error.code is None:
                exit_code = 0
            elif type(error.code) is int:
                exit_code = error.code
            else:
                _fail(
                    "checker_exit_code_invalid",
                    "the verified checker returned a non-integer exit code",
                )
    except ContractError:
        raise
    except BaseException as error:
        _fail(
            "verified_checker_execution_failed",
            "the verified checker raised an unhandled exception",
            details={"error_type": type(error).__name__},
        )
    finally:
        sys.argv = old_argv
        sys.path[:] = old_sys_path
        if old_package is None:
            sys.modules.pop(package_name, None)
        else:
            sys.modules[package_name] = old_package
        if old_reference_module is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = old_reference_module
        for name, value in old_thread_values.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        if old_no_bytecode is None:
            os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
        else:
            os.environ["PYTHONDONTWRITEBYTECODE"] = old_no_bytecode

    try:
        checker_result = _load_json_bytes(output.getvalue().encode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError) as error:
        _fail(
            "checker_terminal_json_invalid",
            "the verified checker did not produce one strict JSON object",
            details={"error_type": type(error).__name__},
        )
    checker_result["formal_caller"] = {
        "authorization_contract": {
            "path": AUTHORIZATION_RELATIVE_PATH,
            "sha256": EXPECTED_AUTHORIZATION_SHA256,
        },
        "authorization_path_override_allowed": False,
        "candidate_accessed": False,
        "checker_executed_from_verified_byte_snapshot": True,
        "expected_authority_sha256_source": "fixed_authorization_record",
        "formal_performance_measurement_count": 0,
        "reference_module_executed_from_verified_byte_snapshot": True,
        "thread_environment": {name: "1" for name in THREAD_ENVIRONMENT},
    }
    return exit_code, checker_result


def _parse_args() -> argparse.Namespace:
    parser = StrictArgumentParser(
        prog="run_adbc_quspin_18_spectral_inverse_check.py",
        description=__doc__,
    )
    parser.add_argument("--observed", type=Path, required=True)
    parser.add_argument(
        "--mode",
        required=True,
        choices=(EXTERNAL_OBSERVED_MODE, FROZEN_REFERENCE_SELF_CHECK_MODE),
    )
    parser.add_argument("--acknowledgement")
    return parser.parse_args()


def _failure_document(error: ContractError) -> dict[str, Any]:
    return {
        "schema": "adbc-quspin-18-formal-caller-failure-v1",
        "problem_id": "ADBC-QUSPIN-18",
        "phase": "formal_authorization_caller",
        "failure_code": error.code,
        "message": str(error),
        "details": error.details,
        "candidate_accessed": False,
        "formal_performance_measurement_count": 0,
        "passed": False,
    }


def main() -> int:
    try:
        args = _parse_args()
        document, snapshots = load_authorization()
        exit_code, result = _execute_verified_checker(document, snapshots, args)
    except ContractError as error:
        print(_json_text(_failure_document(error), indent=2))
        return 2
    print(_json_text(result, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
