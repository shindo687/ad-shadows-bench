#!/usr/bin/env python3
"""Validate review-authorized scope freeze followed by a distinct ready child."""

from __future__ import annotations

import argparse
import copy
import importlib.util
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contract_common import (  # noqa: E402
    document_sha256,
    file_sha256,
    load_json,
    loads_json,
    schema_error_messages,
)


def _load_scope():
    path = ROOT / "verify_scope_v1.py"
    spec = importlib.util.spec_from_file_location("_adct_scope_v10_for_issuance", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


SCOPE = _load_scope()


def _load_route():
    path = ROOT / "verify_route_contract_v1.py"
    spec = importlib.util.spec_from_file_location("_adct_route_v10_for_issuance", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ROUTE = _load_route()
REVIEW_SCHEMA = load_json(ROOT / "maturity-review-v1.0.schema.json")
RECEIPT_SCHEMA = load_json(ROOT / "issuance-receipt-v1.0.schema.json")

AUTHOR_AUTHORITY = {
    "repository": "https://example.invalid/adct-synthetic-ready",
    "commit": "0" * 40,
    "tree": "9" * 40,
}
REVIEW_AUTHORITY = {
    "repository": "https://example.invalid/adct-synthetic-maturity-review",
    "commit": "8" * 40,
    "tree": "7" * 40,
}
FREEZE_AUTHORITY = {
    "commit": "6" * 40,
    "tree": "5" * 40,
    "parent_commit": AUTHOR_AUTHORITY["commit"],
}
READY_COMMIT_AUTHORITY = {
    "ready_commit": "1" * 40,
    "ready_tree": "2" * 40,
    "parent_commit": FREEZE_AUTHORITY["commit"],
}


def expected_handoff_sha256() -> str:
    path = ROOT / "EXAMINER_HANDOFF.json"
    if path.is_file():
        return document_sha256(load_json(path))
    # Bootstrap-only placeholder; materialize_examples.py replaces this after
    # generating the handoff in a clean template checkout.
    return "c" * 64


HANDOFF_SHA256 = expected_handoff_sha256()

FREEZE_SCOPE_EXAMPLE = copy.deepcopy(SCOPE.EXAMPLE)
FREEZE_SCOPE_EXAMPLE["readiness"] = {
    "scope_frozen": True,
    "task_ready": False,
    "candidate_may_start": False,
    "official_final_may_open": False,
}
READY_SCOPE_EXAMPLE = copy.deepcopy(SCOPE.EXAMPLE)


def normalized_issuance_authority_sha256(
    scope: dict[str, Any],
    policy: dict[str, Any],
    public_sanity_sha256: str,
) -> str:
    """Bind normalized science, route policy, fixture, and source identities."""

    return document_sha256(
        {
            "normalized_scope": SCOPE.normalized_scientific_authority(scope),
            "route_policy": policy,
            "public_sanity_fixture_sha256": public_sanity_sha256,
            "source_input_identities": {
                "upstream": scope["upstream"],
                "included_public_symbol_ledger": scope["scope_boundary"][
                    "included_public_symbol_ledger"
                ],
            },
        }
    )


PUBLIC_SANITY_SHA256 = file_sha256(ROOT / "sanity_check_route_open.py")
NORMALIZED_AUTHORITY_SHA256 = normalized_issuance_authority_sha256(
    READY_SCOPE_EXAMPLE, ROUTE.POLICY_EXAMPLE, PUBLIC_SANITY_SHA256
)

REVIEW_EXAMPLE = {
    "schema_version": "adct-maturity-review-v1.0",
    "author_repository": AUTHOR_AUTHORITY["repository"],
    "author_commit": AUTHOR_AUTHORITY["commit"],
    "author_tree": AUTHOR_AUTHORITY["tree"],
    "review_repository": REVIEW_AUTHORITY["repository"],
    "review_commit": REVIEW_AUTHORITY["commit"],
    "review_tree": REVIEW_AUTHORITY["tree"],
    "verdict": "AUTHORIZE_SCOPE_FREEZE",
    "reviewed_normalized_scientific_authority_sha256": NORMALIZED_AUTHORITY_SHA256,
}
RECEIPT_EXAMPLE = {
    "schema_version": "adct-issuance-receipt-v1.0",
    "repository": AUTHOR_AUTHORITY["repository"],
    "author_authority": {
        "commit": AUTHOR_AUTHORITY["commit"],
        "tree": AUTHOR_AUTHORITY["tree"],
    },
    "maturity_review_authority": copy.deepcopy(REVIEW_AUTHORITY),
    "freeze_authority": copy.deepcopy(FREEZE_AUTHORITY),
    "ready_authority": copy.deepcopy(READY_COMMIT_AUTHORITY),
    "normalized_scientific_authority_sha256": NORMALIZED_AUTHORITY_SHA256,
    "examiner_handoff_sha256": HANDOFF_SHA256,
    "verdict": "ISSUED_TASK_READY",
    "official_final_may_open": False,
}


def _schema_errors(schema: dict[str, Any], instance: dict[str, Any]) -> list[str]:
    return schema_error_messages(Draft202012Validator(schema), instance)


def freeze_ready_errors(
    freeze_scope: dict[str, Any],
    ready_scope: dict[str, Any],
    review: dict[str, Any],
    receipt: dict[str, Any],
    *,
    freeze_policy: dict[str, Any] | None = None,
    ready_policy: dict[str, Any] | None = None,
    freeze_public_sanity_sha256: str | None = None,
    ready_public_sanity_sha256: str | None = None,
) -> list[str]:
    errors: list[str] = []
    for label, scope in (("freeze", freeze_scope), ("ready", ready_scope)):
        schema, semantic = SCOPE.validation_errors(scope)
        errors.extend(f"{label}: {item}" for item in (*schema, *semantic))
    errors.extend(f"review: {item}" for item in _schema_errors(REVIEW_SCHEMA, review))
    errors.extend(
        f"issuance receipt: {item}"
        for item in _schema_errors(RECEIPT_SCHEMA, receipt)
    )
    if errors:
        return errors

    expected_freeze = {
        "scope_frozen": True,
        "task_ready": False,
        "candidate_may_start": False,
        "official_final_may_open": False,
    }
    expected_ready = {
        "scope_frozen": True,
        "task_ready": True,
        "candidate_may_start": True,
        "official_final_may_open": False,
    }
    if freeze_scope["readiness"] != expected_freeze:
        errors.append("freeze commit must be scope_frozen but not task_ready")
    if ready_scope["readiness"] != expected_ready:
        errors.append("ready child must open candidate start but keep final closed")

    freeze_policy = freeze_policy or ROUTE.POLICY_EXAMPLE
    ready_policy = ready_policy or ROUTE.POLICY_EXAMPLE
    freeze_digest = normalized_issuance_authority_sha256(
        freeze_scope,
        freeze_policy,
        freeze_public_sanity_sha256 or PUBLIC_SANITY_SHA256,
    )
    ready_digest = normalized_issuance_authority_sha256(
        ready_scope,
        ready_policy,
        ready_public_sanity_sha256 or PUBLIC_SANITY_SHA256,
    )
    if freeze_digest != ready_digest:
        errors.append("freeze-to-ready changed normalized scientific authority")
    if review["reviewed_normalized_scientific_authority_sha256"] != freeze_digest:
        errors.append("maturity review does not bind exact normalized authority")
    if receipt["normalized_scientific_authority_sha256"] != ready_digest:
        errors.append("issuance receipt does not bind exact normalized authority")

    expected_author = {
        "commit": review["author_commit"],
        "tree": review["author_tree"],
    }
    if receipt["repository"] != review["author_repository"]:
        errors.append("issuance repository differs from reviewed author repository")
    if receipt["author_authority"] != expected_author:
        errors.append("issuance author authority differs from external review")
    expected_review = {
        "repository": review["review_repository"],
        "commit": review["review_commit"],
        "tree": review["review_tree"],
    }
    if receipt["maturity_review_authority"] != expected_review:
        errors.append("issuance receipt differs from exact maturity review")
    if receipt["freeze_authority"]["parent_commit"] != review["author_commit"]:
        errors.append("freeze commit is not the reviewed author child")
    if (
        receipt["ready_authority"]["parent_commit"]
        != receipt["freeze_authority"]["commit"]
    ):
        errors.append("ready commit is not the separate freeze child")
    if (
        receipt["ready_authority"]["ready_commit"]
        == receipt["freeze_authority"]["commit"]
    ):
        errors.append("freeze and ready must be distinct commits")
    if receipt["examiner_handoff_sha256"] != expected_handoff_sha256():
        errors.append("issuance receipt does not bind exact examiner handoff")
    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--freeze-scope", type=Path, default=ROOT / "PACKAGE_SCOPE.freeze.example.json"
    )
    parser.add_argument(
        "--ready-scope", type=Path, default=ROOT / "PACKAGE_SCOPE.v1.0.example.json"
    )
    parser.add_argument(
        "--review", type=Path, default=ROOT / "MATURITY_REVIEW.example.json"
    )
    parser.add_argument(
        "--freeze-policy", type=Path, default=ROOT / "ROUTE_POLICY.example.json"
    )
    parser.add_argument(
        "--ready-policy", type=Path, default=ROOT / "ROUTE_POLICY.example.json"
    )
    parser.add_argument(
        "--freeze-public-sanity",
        type=Path,
        default=ROOT / "sanity_check_route_open.py",
    )
    parser.add_argument(
        "--ready-public-sanity",
        type=Path,
        default=ROOT / "sanity_check_route_open.py",
    )
    parser.add_argument(
        "--receipt", type=Path, default=ROOT / "ISSUANCE_RECEIPT.example.json"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    errors = freeze_ready_errors(
        load_json(args.freeze_scope),
        load_json(args.ready_scope),
        load_json(args.review),
        load_json(args.receipt),
        freeze_policy=load_json(args.freeze_policy),
        ready_policy=load_json(args.ready_policy),
        freeze_public_sanity_sha256=file_sha256(args.freeze_public_sanity),
        ready_public_sanity_sha256=file_sha256(args.ready_public_sanity),
    )
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("route-open v1.0 freeze-to-ready issuance controls: PASS")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
