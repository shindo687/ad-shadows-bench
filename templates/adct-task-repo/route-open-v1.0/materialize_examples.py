#!/usr/bin/env python3
"""Deterministically materialize the checked-in v1.0 public examples."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import canonical_json_bytes  # noqa: E402


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_module("_adct_scope_v10_materializer", ROOT / "verify_scope_v1.py")
ROUTE = _load_module("_adct_route_v10_materializer", ROOT / "verify_route_contract_v1.py")
ISSUANCE = _load_module("_adct_issuance_v10_materializer", ROOT / "verify_issuance_v1.py")
LEDGER = _load_module("_adct_ledger_v10_materializer", ROOT / "verify_review_ledger_v1.py")


def _documents() -> dict[str, Any]:
    return {
        "PACKAGE_SCOPE.freeze.example.json": ISSUANCE.FREEZE_SCOPE_EXAMPLE,
        "PACKAGE_SCOPE.v1.0.example.json": SCOPE.EXAMPLE,
        "ROUTE_POLICY.example.json": ROUTE.POLICY_EXAMPLE,
        "ROUTE_DECLARATION.example.json": ROUTE.DECLARATION_EXAMPLE,
        "CANDIDATE_DELIVERY.example.json": ROUTE.DELIVERY_EXAMPLE,
        "ENGINEERING_REVIEW_RECEIPT.example.json": ROUTE.ENGINEERING_RECEIPT_EXAMPLE,
        "ENGINEERING_EXPECTED_AUTHORITY.example.json": ROUTE.ENGINEERING_EXPECTED_AUTHORITY_EXAMPLE,
        "MATURITY_REVIEW.example.json": ISSUANCE.REVIEW_EXAMPLE,
        "REVIEW_LEDGER.example.json": LEDGER.EXAMPLE,
    }


def materialize(check: bool = False) -> list[str]:
    failures: list[str] = []
    for relative, value in _documents().items():
        path = ROOT / relative
        expected = canonical_json_bytes(value)
        if check:
            if not path.is_file() or path.read_bytes() != expected:
                failures.append(f"stale generated example: {relative}")
        else:
            path.write_bytes(expected)

    # Handoff generation requires the canonical scope/policy examples above.
    handoff_module = _load_module(
        "_adct_handoff_v10_materializer", ROOT / "examiner_handoff.py"
    )
    handoff_path = ROOT / "EXAMINER_HANDOFF.json"
    handoff_bytes = canonical_json_bytes(handoff_module.generate_handoff(ROOT))
    if check:
        if not handoff_path.is_file() or handoff_path.read_bytes() != handoff_bytes:
            failures.append("stale generated example: EXAMINER_HANDOFF.json")
    else:
        handoff_path.write_bytes(handoff_bytes)

    issuance_receipt = dict(ISSUANCE.RECEIPT_EXAMPLE)
    handoff_sha256 = handoff_module.document_sha256(handoff_module.generate_handoff(ROOT))
    issuance_receipt["examiner_handoff_sha256"] = handoff_sha256
    issuance_receipt["git_object_closure"] = dict(
        issuance_receipt["git_object_closure"]
    )
    issuance_receipt["git_object_closure"]["ready_content"] = dict(
        issuance_receipt["git_object_closure"]["ready_content"]
    )
    issuance_receipt["git_object_closure"]["ready_content"][
        "examiner_handoff_sha256"
    ] = handoff_sha256
    issuance_path = ROOT / "ISSUANCE_RECEIPT.example.json"
    issuance_bytes = canonical_json_bytes(issuance_receipt)
    if check:
        if not issuance_path.is_file() or issuance_path.read_bytes() != issuance_bytes:
            failures.append("stale generated example: ISSUANCE_RECEIPT.example.json")
    else:
        issuance_path.write_bytes(issuance_bytes)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    failures = materialize(args.check)
    if failures:
        for failure in failures:
            print(failure, file=sys.stderr)
        return 1
    print("route-open v1.0 examples: " + ("CURRENT" if args.check else "WRITTEN"))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
