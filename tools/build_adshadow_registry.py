#!/usr/bin/env python3
"""Build the deterministic, non-authoritative AD shadow registry view v0.

Inputs are limited to committed public bench artifacts: the C-4 capability
matrix, the independently reviewed C-6b relation manifest, public problem and
adapter metadata, and identity-only projections from ``results/verified``.
The tool never imports an adapter, host, candidate, runner, grader, or scorer.

CI has exactly two read-only entry points::

    python3 tools/build_adshadow_registry.py --check-schema
    python3 tools/build_adshadow_registry.py --check

The first validates the closed Draft 2020-12 schema, the tracked instance, and
semantic negative controls.  The second rebuilds JSON and Markdown in memory
and compares raw UTF-8 bytes, including newline bytes.
"""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


REPO = Path(__file__).resolve().parents[1]
MATRIX_PATH = REPO / "benchmark/lcm-capability-matrix.json"
RELATION_PATH = REPO / "evidence/probes/2026-08-19-reviewed-relation-manifest.md"
RELATION_REVIEW_PATH = REPO / "evidence/probes/2026-08-19-reviewed-relation-manifest-review.md"
PROBLEMS_PATH = REPO / "benchmark/problems.json"
SCHEMA_PATH = REPO / "benchmark/adshadow-registry-view.schema.json"
JSON_PATH = REPO / "generated/adshadow-registry.json"
MARKDOWN_PATH = REPO / "generated/adshadow-registry.md"

INPUT_REVISION = "518036b0c6c5dec4b894170117a3e69b82aac8fc"
RELATION_AUTHOR_REVISION = "d33ac49df71e25ef7b834cf81bb3ee9664eed7d7"
RELATION_REVIEW_REVISION = "d9b051eb3973f297263e3543dac503288e38c6ee"
MATRIX_SHA256 = "74e2195c65d77e7c16ab661616b7666d1eaef4c0e407d97ddbf0e6afb3e43d1d"
RELATION_SHA256 = "1fbbde562bf4aaa0eec6691ef4c2e5e0a2d7d124f8e158d83f2a0a91fe6d41d4"
RELATION_REVIEW_SHA256 = "ba9584201d4ecf7403e42df576be166fe820b256849e76c5d213825af60f7768"
PROBLEMS_SHA256 = "0e1b295bae2f050146cd601aaf96bc523a9f559f2602b48d07aa6413ab053579"
ADAPTER_INDEX_SHA256 = "1dccf411f2ea77acef6327211aaa5c8b656ed6b1322f54da707ff1d77623d391"
SNAPSHOT_INDEX_SHA256 = "2d8129661ce6fd7bbeabc15d1cb29bc6dc3671472e1dfb5ed41be80a165d125c"

HOSTS = ("QuSpin", "FiPy", "BoltzTraP2", "MDAnalysis", "pymatgen")
FIRST_WAVE_HOSTS = ("QuSpin", "FiPy")
RELATION_STATUSES = ("exact", "component", "proposed_new_entry", "unmatched")
STATE_FIELDS = (
    "role",
    "graded",
    "runner_status",
    "fixture_status",
    "dtype_status",
    "mechanical_check_status",
)

TOP_LEVEL_KEYS = {
    "schema_version",
    "view_status",
    "generated_by",
    "ordering_policy",
    "generated_from",
    "summary",
    "benchmark_targets",
    "capability_candidates",
    "public_protocols",
    "public_tasks",
    "input_gaps",
    "non_claims",
}


class RegistryError(ValueError):
    """Raised when a public input or derived view violates the v0 contract."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require_digest(label: str, observed: str, expected: str) -> None:
    if observed != expected:
        raise RegistryError(f"{label} digest drift: {observed}")


def _repo_path(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def _load_object(path: Path) -> dict:
    try:
        value = json.loads(path.read_bytes())
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RegistryError(f"{_repo_path(path)} is not valid UTF-8 JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise RegistryError(f"{_repo_path(path)} must contain a JSON object")
    return value


def _canonical_json(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def _file_index(paths: list[Path]) -> list[dict[str, str]]:
    return [
        {"path": _repo_path(path), "sha256": _sha256(path)}
        for path in sorted(paths, key=_repo_path)
    ]


def _index_sha256(paths: list[Path]) -> str:
    return _index_records_sha256(_file_index(paths))


def _index_records_sha256(records: list[dict[str, str]]) -> str:
    compact = json.dumps(
        records, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    return hashlib.sha256(compact).hexdigest()


def _adapter_input_paths() -> list[Path]:
    return list((REPO / "adapters/candidates").glob("*.py")) + list(
        (REPO / "adapters").glob("capabilities_*.py")
    )


def _snapshot_paths() -> list[Path]:
    return list((REPO / "results/verified").glob("*.json"))


def _assert_reviewed_inputs() -> None:
    expected = {
        MATRIX_PATH: MATRIX_SHA256,
        RELATION_PATH: RELATION_SHA256,
        RELATION_REVIEW_PATH: RELATION_REVIEW_SHA256,
        PROBLEMS_PATH: PROBLEMS_SHA256,
    }
    for path, expected_digest in expected.items():
        _require_digest(_repo_path(path), _sha256(path), expected_digest)

    indexes = {
        "public adapter metadata": (
            _index_sha256(_adapter_input_paths()),
            ADAPTER_INDEX_SHA256,
        ),
        "verified snapshot": (
            _index_sha256(_snapshot_paths()),
            SNAPSHOT_INDEX_SHA256,
        ),
    }
    for label, (observed_digest, expected_digest) in indexes.items():
        _require_digest(label, observed_digest, expected_digest)

    review = RELATION_REVIEW_PATH.read_text(encoding="utf-8")
    required_receipts = (
        f"`{RELATION_AUTHOR_REVISION}`",
        f"`{RELATION_SHA256}`",
        "`independent_review/pass`",
        "0 exact / 9 component / 15 proposed_new_entry / 30 unmatched",
    )
    missing = [receipt for receipt in required_receipts if receipt not in review]
    if missing:
        raise RegistryError(f"C-6b independent-review receipt drift: {missing!r}")


def _generated_sources() -> list[dict]:
    return [
        {
            "kind": "capability_matrix",
            "locator": _repo_path(MATRIX_PATH),
            "revision": INPUT_REVISION,
            "sha256": _sha256(MATRIX_PATH),
        },
        {
            "kind": "reviewed_relation_manifest",
            "locator": _repo_path(RELATION_PATH),
            "revision": RELATION_AUTHOR_REVISION,
            "sha256": _sha256(RELATION_PATH),
        },
        {
            "kind": "relation_review",
            "locator": _repo_path(RELATION_REVIEW_PATH),
            "revision": RELATION_REVIEW_REVISION,
            "sha256": _sha256(RELATION_REVIEW_PATH),
        },
        {
            "kind": "problem_manifest",
            "locator": _repo_path(PROBLEMS_PATH),
            "revision": INPUT_REVISION,
            "sha256": _sha256(PROBLEMS_PATH),
        },
        {
            "kind": "public_adapter_metadata",
            "locator": "adapters/",
            "revision": INPUT_REVISION,
            "sha256": _index_sha256(_adapter_input_paths()),
        },
        {
            "kind": "verified_snapshot_index",
            "locator": "results/verified/",
            "revision": INPUT_REVISION,
            "sha256": _index_sha256(_snapshot_paths()),
        },
    ]


def _parse_relation_rows() -> list[dict]:
    text = RELATION_PATH.read_text(encoding="utf-8")
    start = "## 4. Reviewed manifest"
    stop = "## 5. Summary and C-7 handoff"
    if text.count(start) != 1 or text.count(stop) != 1:
        raise RegistryError("C-6b manifest section boundaries drifted")
    section = text.split(start, 1)[1].split(stop, 1)[0]
    header = (
        "| capability ID | host | exact inventory entry slug(s) | source locator | "
        "relation status | reviewer-visible rationale |"
    )
    if section.count(header) != 1:
        raise RegistryError("C-6b manifest table header drifted")

    rows = []
    for line in section.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 6:
            raise RegistryError(f"C-6b row does not have six cells: {line}")
        capability_cell, host, slug_cell, locator_cell, status_cell, rationale = cells
        capability_match = re.fullmatch(r"`([^`]+)`", capability_cell)
        status_match = re.fullmatch(r"`([^`]+)`", status_cell)
        if not capability_match or not status_match:
            raise RegistryError(f"C-6b identifier/status cell drift: {line}")
        if slug_cell == "[]":
            slugs = []
        else:
            slugs = re.findall(r"`([^`]+)`", slug_cell)
            expected_slug_cell = "[" + ", ".join(f"`{slug}`" for slug in slugs) + "]"
            if not slugs or slug_cell != expected_slug_cell:
                raise RegistryError(f"C-6b slug list is not canonical: {slug_cell}")
        locators = re.findall(r"`([^`]+)`", locator_cell)
        if not locators or locator_cell != "<br>".join(f"`{item}`" for item in locators):
            raise RegistryError(f"C-6b source locators are not canonical: {locator_cell}")
        rows.append(
            {
                "capability_id": capability_match.group(1),
                "host": host,
                "entry_slugs": slugs,
                "relation_evidence_refs": locators,
                "relation_status": status_match.group(1),
                "rationale": rationale,
            }
        )
    if len(rows) != 54:
        raise RegistryError(f"C-6b relation denominator changed: {len(rows)}")
    return rows


def _module_info(path: Path) -> tuple[dict[str, str], dict[str, tuple[str, str]], ast.Module]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=_repo_path(path))
    constants: dict[str, str] = {}
    imports: dict[str, tuple[str, str]] = {}
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            value = node.value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                for target in targets:
                    if isinstance(target, ast.Name):
                        constants[target.id] = value.value
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                imports[alias.asname or alias.name] = (node.module, alias.name)
    return constants, imports, tree


def _resolve_string(path: Path, expression: ast.expr, seen: set[tuple[Path, str]]) -> str:
    if isinstance(expression, ast.Constant) and isinstance(expression.value, str):
        return expression.value
    if not isinstance(expression, ast.Name):
        raise RegistryError(f"unsupported static adapter capability in {_repo_path(path)}")
    name = expression.id
    key = (path, name)
    if key in seen:
        raise RegistryError(f"cyclic adapter constant resolution at {_repo_path(path)}:{name}")
    constants, imports, _ = _module_info(path)
    if name in constants:
        return constants[name]
    if name not in imports:
        raise RegistryError(f"unresolved adapter capability at {_repo_path(path)}:{name}")
    module_name, imported_name = imports[name]
    module_path = REPO / (module_name.replace(".", "/") + ".py")
    if not module_path.is_file() or REPO not in module_path.parents:
        raise RegistryError(f"adapter capability import escapes public repo: {module_name}")
    imported_constants, _, _ = _module_info(module_path)
    if imported_name not in imported_constants:
        dummy = ast.Name(id=imported_name)
        return _resolve_string(module_path, dummy, seen | {key})
    return imported_constants[imported_name]


def _adapter_routes() -> dict[str, str]:
    routes: dict[str, str] = {}
    for path in sorted((REPO / "adapters/candidates").glob("*.py"), key=_repo_path):
        _, _, tree = _module_info(path)
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or not node.name.endswith("Adapter"):
                continue
            assignments = []
            for statement in node.body:
                if isinstance(statement, (ast.Assign, ast.AnnAssign)):
                    targets = (
                        statement.targets
                        if isinstance(statement, ast.Assign)
                        else [statement.target]
                    )
                    if any(isinstance(target, ast.Name) and target.id == "capability" for target in targets):
                        assignments.append(statement.value)
            if not assignments:
                continue
            if len(assignments) != 1:
                raise RegistryError(f"multiple capability assignments in {_repo_path(path)}::{node.name}")
            adapter_ref = f"{_repo_path(path)}::{node.name}"
            routes[adapter_ref] = _resolve_string(path, assignments[0], set())
    if len(routes) != 19:
        raise RegistryError(f"public adapter route denominator changed: {len(routes)}")
    return routes


def _snapshot_index() -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    by_problem: dict[str, list[dict]] = defaultdict(list)
    by_task: dict[str, list[dict]] = defaultdict(list)
    for path in sorted(_snapshot_paths(), key=_repo_path):
        data = _load_object(path)
        problem_id = data.get("problem_id")
        task_id = data.get("task_id")
        identities = [value for value in (problem_id, task_id) if value is not None]
        if len(identities) != 1 or not isinstance(identities[0], str):
            raise RegistryError(f"{_repo_path(path)} must expose exactly one problem_id/task_id")
        ref = {"path": _repo_path(path), "sha256": _sha256(path)}
        if problem_id is not None:
            by_problem[problem_id].append(ref)
        else:
            by_task[task_id].append(ref)
    return dict(by_problem), dict(by_task)


def _state_facts(problem: dict, index: int) -> list[dict]:
    facts = []
    for field in STATE_FIELDS:
        if field not in problem:
            continue
        value = problem[field]
        if not isinstance(value, (str, bool)) and value is not None:
            raise RegistryError(f"problem state field must be scalar: {index}/{field}")
        facts.append(
            {
                "source_ref": "benchmark/problems.json",
                "source_pointer": f"/problems/{index}/{field}",
                "value": value,
            }
        )
    if [fact["source_pointer"].rsplit("/", 1)[-1] for fact in facts[:2]] != [
        "role",
        "graded",
    ]:
        raise RegistryError(f"problem {index} lacks mandatory role/graded state facts")
    return facts


def _problem_projection(
    problems: dict, adapter_routes: dict[str, str], snapshots: dict[str, list[dict]]
) -> tuple[list[dict], dict[str, tuple[int, dict]], dict[str, list[str]]]:
    rows = problems.get("problems")
    if not isinstance(rows, list):
        raise RegistryError("benchmark/problems.json lacks problems array")
    adapters_by_protocol: dict[str, list[str]] = defaultdict(list)
    for adapter_ref, protocol_id in adapter_routes.items():
        adapters_by_protocol[protocol_id].append(adapter_ref)
    for refs in adapters_by_protocol.values():
        refs.sort()

    targets = []
    by_protocol: dict[str, tuple[int, dict]] = {}
    known_problem_ids = set()
    for index, problem in enumerate(rows):
        required = ("problem_id", "host", "capability", "spec", "role", "graded")
        if not isinstance(problem, dict) or any(key not in problem for key in required):
            raise RegistryError(f"problem row {index} lacks public identity fields")
        target_id = problem["problem_id"]
        protocol_id = problem["capability"]
        if protocol_id in by_protocol:
            raise RegistryError(f"duplicate public protocol_id: {protocol_id}")
        adapter_refs = adapters_by_protocol.get(protocol_id, [])
        if not adapter_refs:
            raise RegistryError(f"public target lacks a static adapter class: {target_id}")
        by_protocol[protocol_id] = (index, problem)
        known_problem_ids.add(target_id)
        targets.append(
            {
                "host": problem["host"],
                "target_id": target_id,
                "protocol_id": protocol_id,
                "adapter_refs": adapter_refs,
                "state_facts": _state_facts(problem, index),
                "spec_ref": problem["spec"],
                "task_repo": None,
                "package_repo": None,
                "verified_snapshot_refs": snapshots.get(target_id, []),
                "source_ref": f"benchmark/problems.json#/problems/{index}",
            }
        )
    unknown_snapshot_ids = set(snapshots) - known_problem_ids
    if unknown_snapshot_ids:
        raise RegistryError(f"verified ADBC snapshots have unknown targets: {sorted(unknown_snapshot_ids)}")
    if len(targets) != 18:
        raise RegistryError(f"benchmark target denominator changed: {len(targets)}")
    return targets, by_protocol, dict(adapters_by_protocol)


def _capability_projection(
    matrix: dict,
    relation_rows: list[dict],
    adapter_routes: dict[str, str],
    problems_by_protocol: dict[str, tuple[int, dict]],
) -> list[dict]:
    capabilities = matrix.get("capabilities")
    if not isinstance(capabilities, list) or len(capabilities) != 54:
        raise RegistryError("C-4 capability denominator must remain 54")
    if matrix.get("status") != "candidate_unaccepted":
        raise RegistryError("C-4 root status must remain candidate_unaccepted")
    if len(relation_rows) != len(capabilities):
        raise RegistryError("C-4/C-6b row count mismatch")

    result = []
    for index, (capability, relation) in enumerate(zip(capabilities, relation_rows)):
        capability_id = capability.get("capability_id")
        host = capability.get("host")
        if relation["capability_id"] != capability_id or relation["host"] != host:
            raise RegistryError(f"C-4/C-6b identity mismatch at row {index}")
        expected_locator = f"C4#/capabilities/{index}"
        if capability.get("new_entry") is not None:
            expected_locator += "/new_entry"
        if relation["relation_evidence_refs"][0] != expected_locator:
            raise RegistryError(f"C-6b leading source locator drift: {capability_id}")

        status = relation["relation_status"]
        if status not in RELATION_STATUSES:
            raise RegistryError(f"unknown relation status: {status}")
        is_new = capability.get("new_entry") is not None
        if (status == "proposed_new_entry") != is_new:
            raise RegistryError(f"C-4 new_entry/C-6b proposal mismatch: {capability_id}")

        adapter_refs = [
            locator.removeprefix("AD:")
            for locator in relation["relation_evidence_refs"]
            if locator.startswith("AD:")
        ]
        if bool(adapter_refs) != bool(relation["entry_slugs"]):
            raise RegistryError(f"C-6b slug/adapter evidence mismatch: {capability_id}")
        if status == "component" and not adapter_refs:
            raise RegistryError(f"component relation has no public adapter: {capability_id}")
        if status == "unmatched" and (adapter_refs or relation["entry_slugs"]):
            raise RegistryError(f"unmatched relation carries a public mapping: {capability_id}")

        matches = []
        for adapter_ref in adapter_refs:
            if adapter_ref not in adapter_routes:
                raise RegistryError(f"C-6b references unknown adapter: {adapter_ref}")
            protocol_id = adapter_routes[adapter_ref]
            if protocol_id not in problems_by_protocol:
                raise RegistryError(f"C-6b adapter has no benchmark target: {adapter_ref}")
            problem_index, problem = problems_by_protocol[protocol_id]
            if problem["host"] != host:
                raise RegistryError(f"C-6b adapter host mismatch: {capability_id}/{adapter_ref}")
            matches.append(
                {
                    "target_id": problem["problem_id"],
                    "protocol_id": protocol_id,
                    "adapter_ref": adapter_ref,
                    "source_ref": f"benchmark/problems.json#/problems/{problem_index}",
                }
            )
        benchmark_refs = list(dict.fromkeys(match["target_id"] for match in matches))
        result.append(
            {
                "host": host,
                "capability_id": capability_id,
                "evidence_level": capability["evidence_level"],
                "priority": capability["priority"],
                "relation_status": status,
                "new_entry": is_new,
                "proposed_entry_id": capability.get("new_entry"),
                "entry_slugs": relation["entry_slugs"],
                "public_matches": matches,
                "benchmark_refs": benchmark_refs,
                "state_facts": [
                    {
                        "source_ref": "benchmark/lcm-capability-matrix.json",
                        "source_pointer": "/status",
                        "value": "candidate_unaccepted",
                    }
                ],
                "relation_evidence_refs": relation["relation_evidence_refs"],
                "rationale": relation["rationale"],
                "source_ref": (
                    "evidence/probes/2026-08-19-reviewed-relation-manifest.md"
                    f"#capability_id={capability_id}"
                ),
            }
        )
    counts = Counter(item["relation_status"] for item in result)
    expected_counts = Counter(
        {"exact": 0, "component": 9, "proposed_new_entry": 15, "unmatched": 30}
    )
    if counts != expected_counts:
        raise RegistryError(f"C-6b relation counts drifted: {dict(counts)!r}")
    return result


def _public_tasks(task_snapshots: dict[str, list[dict]]) -> list[dict]:
    tasks = []
    for task_id in sorted(task_snapshots):
        refs = task_snapshots[task_id]
        tasks.append(
            {
                "task_id": task_id,
                "host": None,
                "task_repo": None,
                "package_repo": None,
                "verified_snapshot_refs": refs,
                "source_refs": [ref["path"] for ref in refs],
            }
        )
    return tasks


def _public_protocols(
    adapter_routes: dict[str, str],
    problems_by_protocol: dict[str, tuple[int, dict]],
) -> list[dict]:
    routes = []
    for adapter_ref, protocol_id in sorted(adapter_routes.items()):
        problem = problems_by_protocol.get(protocol_id)
        routes.append(
            {
                "protocol_id": protocol_id,
                "adapter_ref": adapter_ref,
                "target_refs": [] if problem is None else [problem[1]["problem_id"]],
            }
        )
    if len(routes) != 19 or len({item["protocol_id"] for item in routes}) != 19:
        raise RegistryError("public Protocol/adapter route denominator changed")
    return routes


def _input_gaps(public_tasks: list[dict]) -> list[dict]:
    task_ids = [task["task_id"] for task in public_tasks] or ["public_tasks"]
    return [
        {
            "gap_id": "repository_bindings",
            "status": "input_gap",
            "applies_to": ["benchmark_targets", "capability_candidates", "public_tasks"],
            "reason": (
                "The authorized v0 inputs provide no exact public task_repo or package_repo "
                "binding; nullable repository fields remain null rather than inferred from names."
            ),
            "source_refs": ["benchmark/problems.json", "results/verified/"],
        },
        {
            "gap_id": "matrixharness_receipt_projection",
            "status": "deferred_by_scope",
            "applies_to": task_ids,
            "reason": (
                "MatrixHarness custody receipts are outside this non-custody v0 input set; "
                "verified snapshot references do not substitute for receipt records."
            ),
            "source_refs": [
                "evidence/probes/2026-08-19-adshadow-core-v0-design.md#7.1",
                "results/verified/",
            ],
        },
    ]


def build_registry() -> dict:
    _assert_reviewed_inputs()
    matrix = _load_object(MATRIX_PATH)
    problems = _load_object(PROBLEMS_PATH)
    relations = _parse_relation_rows()
    adapter_routes = _adapter_routes()
    problem_snapshots, task_snapshots = _snapshot_index()
    targets, problems_by_protocol, _ = _problem_projection(
        problems, adapter_routes, problem_snapshots
    )
    candidates = _capability_projection(
        matrix, relations, adapter_routes, problems_by_protocol
    )
    protocols = _public_protocols(adapter_routes, problems_by_protocol)
    tasks = _public_tasks(task_snapshots)
    relation_counts = {
        status: sum(item["relation_status"] == status for item in candidates)
        for status in RELATION_STATUSES
    }
    snapshot_ref_count = sum(
        len(item["verified_snapshot_refs"]) for item in targets + tasks
    )
    return {
        "schema_version": "adshadow-registry-view-v0",
        "view_status": "generated_non_authoritative",
        "generated_by": "tools/build_adshadow_registry.py",
        "ordering_policy": (
            "C-4 source order for capability candidates; problem-manifest order for targets; "
            "lexical order for public protocols and tasks"
        ),
        "generated_from": _generated_sources(),
        "summary": {
            "benchmark_target_count": len(targets),
            "capability_count": len(candidates),
            "public_task_count": len(tasks),
            "public_protocol_count": len(protocols),
            "unbound_public_protocol_count": sum(
                not item["target_refs"] for item in protocols
            ),
            "verified_snapshot_ref_count": snapshot_ref_count,
            "first_wave_capability_count": sum(
                item["host"] in FIRST_WAVE_HOSTS for item in candidates
            ),
            "public_match_capability_count": sum(
                bool(item["public_matches"]) for item in candidates
            ),
            "relation_counts": relation_counts,
        },
        "benchmark_targets": targets,
        "capability_candidates": candidates,
        "public_protocols": protocols,
        "public_tasks": tasks,
        "input_gaps": _input_gaps(tasks),
        "non_claims": [
            "this deterministic registry view is not an independent registry authority or hand-written fact source",
            "C-6b relation_status is preserved exactly and component, proposed_new_entry, or unmatched is never promoted to exact",
            "a public adapter match identifies an existing component route, not a complete capability implementation",
            "verified snapshot references expose only path and SHA-256 identity and do not copy or promote measurements, windows, gates, or verdicts",
            "task_repo and package_repo remain null without an explicit authorized binding",
            "candidate_unaccepted capability rows are not benchmark verdicts or scientific acceptance",
            "no online LCM or WTN query, host or candidate import, benchmark, grader, measurement, or timing is performed",
            "the operational lazy registry in adapters/registry.py remains a separate execution seam",
        ],
    }


def _summary_from_registry(registry: dict) -> dict:
    candidates = registry["capability_candidates"]
    all_records = registry["benchmark_targets"] + registry["public_tasks"]
    return {
        "benchmark_target_count": len(registry["benchmark_targets"]),
        "capability_count": len(candidates),
        "public_task_count": len(registry["public_tasks"]),
        "public_protocol_count": len(registry["public_protocols"]),
        "unbound_public_protocol_count": sum(
            not item["target_refs"] for item in registry["public_protocols"]
        ),
        "verified_snapshot_ref_count": sum(
            len(item["verified_snapshot_refs"]) for item in all_records
        ),
        "first_wave_capability_count": sum(
            item["host"] in FIRST_WAVE_HOSTS for item in candidates
        ),
        "public_match_capability_count": sum(
            bool(item["public_matches"]) for item in candidates
        ),
        "relation_counts": {
            status: sum(item["relation_status"] == status for item in candidates)
            for status in RELATION_STATUSES
        },
    }


def _validate_registry(registry: dict) -> None:
    if set(registry) != TOP_LEVEL_KEYS:
        raise RegistryError(f"registry top-level field drift: {sorted(set(registry) ^ TOP_LEVEL_KEYS)}")
    expected = build_registry()
    if registry != expected:
        raise RegistryError("tracked registry differs semantically from its allowed public inputs")
    if registry["summary"] != _summary_from_registry(registry):
        raise RegistryError("registry summary is not derived from its records")
    if registry["summary"]["relation_counts"]["exact"] != 0:
        raise RegistryError("C-6b v0 must not contain an exact relation")


def _validate_schema_shape(schema: dict) -> None:
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise RegistryError("schema meta identifier drift")
    if schema.get("$id") != "ad-shadows-bench/adshadow-registry-view/v0":
        raise RegistryError("schema id drift")
    if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
        raise RegistryError("top-level schema must be a closed object")
    if set(schema.get("required", [])) != TOP_LEVEL_KEYS:
        raise RegistryError("top-level required fields drift")
    if set(schema.get("properties", {})) != TOP_LEVEL_KEYS:
        raise RegistryError("top-level properties drift")
    properties = schema["properties"]
    if properties["schema_version"].get("const") != "adshadow-registry-view-v0":
        raise RegistryError("schema version const drift")
    if properties["view_status"].get("const") != "generated_non_authoritative":
        raise RegistryError("view status const drift")
    if properties["generated_from"].get("minItems") != 6 or properties["generated_from"].get("maxItems") != 6:
        raise RegistryError("generated source cardinality drift")
    defs = schema.get("$defs", {})
    candidate = defs.get("capability_candidate", {})
    if candidate.get("additionalProperties") is not False:
        raise RegistryError("capability candidate schema must be closed")
    if candidate.get("properties", {}).get("relation_status", {}).get("enum") != list(RELATION_STATUSES):
        raise RegistryError("relation status enum drift")
    target = defs.get("benchmark_target", {})
    task = defs.get("public_task", {})
    for label, record in (("benchmark target", target), ("public task", task)):
        if record.get("additionalProperties") is not False:
            raise RegistryError(f"{label} schema must be closed")
        for field in ("task_repo", "package_repo"):
            if record.get("properties", {}).get(field, {}).get("type") != "null":
                raise RegistryError(f"{label} {field} must remain null-only in v0")
    if defs.get("snapshot_ref", {}).get("additionalProperties") is not False:
        raise RegistryError("verified snapshot ref must remain closed")
    if defs.get("public_match", {}).get("additionalProperties") is not False:
        raise RegistryError("public match must remain closed")
    if defs.get("public_protocol", {}).get("additionalProperties") is not False:
        raise RegistryError("public protocol schema must remain closed")
    state_value_type = defs.get("state_fact", {}).get("properties", {}).get("value", {}).get("type")
    if state_value_type != ["string", "boolean", "null"]:
        raise RegistryError("state fact value type drift")


def _validate_json_schema(schema: dict, registry: dict) -> None:
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise RegistryError(f"invalid Draft 2020-12 schema: {exc.message}") from exc
    errors = sorted(
        Draft202012Validator(schema).iter_errors(registry),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    if errors:
        error = errors[0]
        raise RegistryError(f"JSON Schema violation at {error.json_path}: {error.message}")


def _expect_rejected(label: str, value: object, validator) -> str:
    try:
        validator(value)
    except RegistryError:
        return label
    raise RegistryError(f"negative control was accepted: {label}")


def _input_drift_controls() -> list[str]:
    rejected = []
    problem_digest = hashlib.sha256(PROBLEMS_PATH.read_bytes() + b"\n").hexdigest()
    rejected.append(
        _expect_rejected(
            "problem_manifest_byte_drift",
            problem_digest,
            lambda observed: _require_digest(
                "problem manifest", observed, PROBLEMS_SHA256
            ),
        )
    )
    for label, paths, expected in (
        ("adapter_metadata_index_drift", _adapter_input_paths(), ADAPTER_INDEX_SHA256),
        ("verified_snapshot_index_drift", _snapshot_paths(), SNAPSHOT_INDEX_SHA256),
    ):
        records = _file_index(paths)
        first_path = REPO / records[0]["path"]
        records[0]["sha256"] = hashlib.sha256(first_path.read_bytes() + b"\n").hexdigest()
        drifted_digest = _index_records_sha256(records)
        rejected.append(
            _expect_rejected(
                label,
                drifted_digest,
                lambda observed, expected=expected, label=label: _require_digest(
                    label, observed, expected
                ),
            )
        )
    return rejected


def _negative_controls(registry: dict, schema: dict) -> tuple[list[str], list[str], list[str]]:
    semantic = []
    promoted = copy.deepcopy(registry)
    row = next(item for item in promoted["capability_candidates"] if item["relation_status"] == "component")
    row["relation_status"] = "exact"
    semantic.append(_expect_rejected("component_promoted_to_exact", promoted, _validate_registry))

    downgraded = copy.deepcopy(registry)
    row = next(item for item in downgraded["capability_candidates"] if item["relation_status"] == "proposed_new_entry")
    row["relation_status"] = "component"
    semantic.append(_expect_rejected("proposal_status_changed", downgraded, _validate_registry))

    missing_candidate = copy.deepcopy(registry)
    missing_candidate["capability_candidates"].pop()
    semantic.append(_expect_rejected("capability_row_removed", missing_candidate, _validate_registry))

    schema_shape = []
    opened = copy.deepcopy(schema)
    opened["additionalProperties"] = True
    schema_shape.append(_expect_rejected("top_level_opened", opened, _validate_schema_shape))

    relation_enum = copy.deepcopy(schema)
    relation_enum["$defs"]["capability_candidate"]["properties"]["relation_status"]["enum"].remove("unmatched")
    schema_shape.append(_expect_rejected("relation_enum_narrowed", relation_enum, _validate_schema_shape))

    snapshot_opened = copy.deepcopy(schema)
    snapshot_opened["$defs"]["snapshot_ref"]["additionalProperties"] = True
    schema_shape.append(_expect_rejected("snapshot_ref_opened", snapshot_opened, _validate_schema_shape))

    repo_binding = copy.deepcopy(schema)
    repo_binding["$defs"]["public_task"]["properties"]["package_repo"]["type"] = "string"
    schema_shape.append(_expect_rejected("package_repo_opened", repo_binding, _validate_schema_shape))

    source_count = copy.deepcopy(schema)
    del source_count["properties"]["generated_from"]["minItems"]
    schema_shape.append(_expect_rejected("generated_source_count_removed", source_count, _validate_schema_shape))

    json_schema = []
    leaked_snapshot = copy.deepcopy(registry)
    first_refs = next(
        item["verified_snapshot_refs"]
        for item in leaked_snapshot["benchmark_targets"]
        if item["verified_snapshot_refs"]
    )
    first_refs[0]["verdict"] = "pass"
    json_schema.append(
        _expect_rejected(
            "snapshot_payload_field_added",
            leaked_snapshot,
            lambda value: _validate_json_schema(schema, value),
        )
    )

    forbidden_state = copy.deepcopy(registry)
    forbidden_state["benchmark_targets"][0]["state_facts"][0]["source_pointer"] = "/problems/0/all_gates_pass"
    json_schema.append(
        _expect_rejected(
            "forbidden_gate_state_pointer",
            forbidden_state,
            lambda value: _validate_json_schema(schema, value),
        )
    )

    invented_repo = copy.deepcopy(registry)
    invented_repo["public_tasks"][0]["task_repo"] = "https://example.invalid/task"
    json_schema.append(
        _expect_rejected(
            "invented_task_repo_binding",
            invented_repo,
            lambda value: _validate_json_schema(schema, value),
        )
    )

    newline_path = copy.deepcopy(registry)
    first_refs = next(
        item["verified_snapshot_refs"]
        for item in newline_path["benchmark_targets"]
        if item["verified_snapshot_refs"]
    )
    first_refs[0]["path"] += "\n"
    json_schema.append(
        _expect_rejected(
            "snapshot_path_trailing_newline",
            newline_path,
            lambda value: _validate_json_schema(schema, value),
        )
    )
    return semantic, schema_shape, json_schema


def _md(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, list):
        return ", ".join(str(item) for item in value) if value else "—"
    return str(value).replace("|", "\\|").replace("\n", " ")


def _markdown(registry: dict) -> bytes:
    summary = registry["summary"]
    relation_counts = summary["relation_counts"]
    lines = [
        "# AD shadow registry view v0",
        "",
        "Status: `generated_non_authoritative` — deterministic public projection, not registry authority.",
        "",
        "## Source ledger",
        "",
        "| Kind | Locator | Revision | SHA-256 |",
        "|---|---|---|---|",
    ]
    for source in registry["generated_from"]:
        lines.append(
            f"| `{source['kind']}` | `{source['locator']}` | `{_md(source['revision'])}` | `{source['sha256']}` |"
        )
    lines.extend(
        [
            "",
            "## Summary",
            "",
            f"- benchmark targets: {summary['benchmark_target_count']}",
            f"- capability candidates: {summary['capability_count']} (QuSpin/FiPy first wave: {summary['first_wave_capability_count']})",
            f"- public task IDs from verified references: {summary['public_task_count']}",
            f"- public Protocol/adapter routes: {summary['public_protocol_count']} (without a benchmark target: {summary['unbound_public_protocol_count']})",
            f"- verified snapshot path/hash references: {summary['verified_snapshot_ref_count']}",
            f"- capability rows with one or more reviewed public component matches: {summary['public_match_capability_count']}",
            "- relation status: "
            f"exact={relation_counts['exact']}, component={relation_counts['component']}, "
            f"proposed_new_entry={relation_counts['proposed_new_entry']}, unmatched={relation_counts['unmatched']}",
            "",
            "## Benchmark targets",
            "",
            "| Target | Host | Protocol | Public adapter | Source-preserving state | Verified refs |",
            "|---|---|---|---|---|---:|",
        ]
    )
    for target in registry["benchmark_targets"]:
        states = [
            f"{fact['source_pointer'].rsplit('/', 1)[-1]}={str(fact['value']).lower() if isinstance(fact['value'], bool) else fact['value']}"
            for fact in target["state_facts"]
        ]
        lines.append(
            "| `{target}` | {host} | `{protocol}` | {adapters} | {states} | {snapshots} |".format(
                target=target["target_id"],
                host=target["host"],
                protocol=target["protocol_id"],
                adapters=_md([f"`{item}`" for item in target["adapter_refs"]]),
                states=_md(states),
                snapshots=len(target["verified_snapshot_refs"]),
            )
        )
    lines.extend(
        [
            "",
            "## Public Protocol/adapter routes",
            "",
            "| Protocol | Public adapter | Benchmark target |",
            "|---|---|---|",
        ]
    )
    for route in registry["public_protocols"]:
        lines.append(
            f"| `{route['protocol_id']}` | `{route['adapter_ref']}` | {_md(route['target_refs'])} |"
        )
    lines.extend(
        [
            "",
            "## Capability candidates",
            "",
            "Rows preserve C-4 source order, so QuSpin and FiPy remain the first wave. A public match is a reviewed component route only; it is not complete coverage.",
            "",
            "| Capability | Host | Evidence | Relation | Proposed entry | Exact inventory slugs | Public target/protocol matches | Rationale |",
            "|---|---|---|---|---|---|---|---|",
        ]
    )
    for item in registry["capability_candidates"]:
        matches = [
            f"{match['target_id']} / {match['protocol_id']} / {match['adapter_ref']}"
            for match in item["public_matches"]
        ]
        lines.append(
            "| `{capability}` | {host} | {level} | `{status}` | {proposal} | {slugs} | {matches} | {rationale} |".format(
                capability=item["capability_id"],
                host=item["host"],
                level=item["evidence_level"],
                status=item["relation_status"],
                proposal=_md(item["proposed_entry_id"]),
                slugs=_md([f"`{slug}`" for slug in item["entry_slugs"]]),
                matches=_md(matches),
                rationale=_md(item["rationale"]),
            )
        )
    lines.extend(["", "## Public task references", ""])
    for task in registry["public_tasks"]:
        lines.append(
            f"- `{task['task_id']}`: {len(task['verified_snapshot_refs'])} verified path/hash refs; host/task_repo/package_repo remain null."
        )
    lines.extend(["", "## Typed input gaps", ""])
    for gap in registry["input_gaps"]:
        lines.append(f"- `{gap['gap_id']}` / `{gap['status']}`: {gap['reason']}")
    lines.extend(["", "## Nonclaims", ""])
    lines.extend(f"- {claim}" for claim in registry["non_claims"])
    lines.extend(
        [
            "",
            "## Rebuild and read-only CI",
            "",
            "```sh",
            "python3 -m pip install -r tools/requirements-capability-matrix.txt",
            "python3 tools/build_adshadow_registry.py --check-schema",
            "python3 tools/build_adshadow_registry.py --check",
            "```",
            "",
            "The two CI commands perform schema/semantic validation and byte comparison only. They do not run a benchmark, grader, measurement, or timing route.",
            "",
        ]
    )
    return "\n".join(lines).encode()


def _check_schema() -> dict:
    if version("jsonschema") != "4.25.1":
        raise RegistryError(f"jsonschema version must be 4.25.1, got {version('jsonschema')}")
    schema = _load_object(SCHEMA_PATH)
    registry = _load_object(JSON_PATH)
    _validate_schema_shape(schema)
    _validate_json_schema(schema, registry)
    _validate_registry(registry)
    semantic, schema_shape, json_schema = _negative_controls(registry, schema)
    input_drift = _input_drift_controls()
    return {
        "status": "schema_valid",
        "schema": _repo_path(SCHEMA_PATH),
        "registry": _repo_path(JSON_PATH),
        "jsonschema_version": version("jsonschema"),
        "semantic_negative_controls_rejected": semantic,
        "schema_drift_controls_rejected": schema_shape,
        "json_schema_negative_controls_rejected": json_schema,
        "input_drift_controls_rejected": input_drift,
        "measurement_performed": False,
        "grader_run": False,
        "verified_snapshot_written": False,
    }


def _check_bytes() -> dict:
    registry = build_registry()
    expected = {
        JSON_PATH: _canonical_json(registry),
        MARKDOWN_PATH: _markdown(registry),
    }
    stale = []
    for path, expected_bytes in expected.items():
        if not path.is_file() or path.read_bytes() != expected_bytes:
            stale.append(_repo_path(path))
    if stale:
        raise RegistryError(f"derived registry files are stale: {stale!r}")
    return {
        "status": "derived_files_current",
        "files": [_repo_path(path) for path in expected],
        "measurement_performed": False,
        "grader_run": False,
        "verified_snapshot_written": False,
    }


def _write() -> dict:
    registry = build_registry()
    schema = _load_object(SCHEMA_PATH)
    _validate_schema_shape(schema)
    _validate_json_schema(schema, registry)
    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    JSON_PATH.write_bytes(_canonical_json(registry))
    MARKDOWN_PATH.write_bytes(_markdown(registry))
    return {
        "status": "derived_files_written",
        "files": [_repo_path(JSON_PATH), _repo_path(MARKDOWN_PATH)],
        "measurement_performed": False,
        "grader_run": False,
        "verified_snapshot_written": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-schema", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        if args.check_schema:
            result = _check_schema()
        elif args.check:
            result = _check_bytes()
        else:
            result = _write()
    except RegistryError as exc:
        print(f"registry error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
