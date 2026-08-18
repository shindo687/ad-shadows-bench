#!/usr/bin/env python3
"""Build the offline LCM capability candidate matrix.

The only inputs are two byte-frozen Markdown snapshots committed in this
repository.  This tool never queries LCM/WTN, imports a host package, executes a
benchmark, or reads a verified result.  Its CI surface is deliberately two
commands:

    python3 tools/build_capability_matrix.py --check-schema
    python3 tools/build_capability_matrix.py --check

The first validates the tracked canonical JSON against the load-bearing schema
contract and semantic invariants.  The second regenerates canonical JSON and
Markdown in memory and requires byte-for-byte equality with the tracked files.
Running without a flag writes the two derived files.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


REPO = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO / "evidence/inputs/2026-08-19-lcm-capability-report.md"
DRAFT_PATH = REPO / "evidence/inputs/2026-08-19-lcm-capability-matrix-draft.md"
REGISTRY_DRAFT_PATH = REPO / "evidence/inputs/2026-08-19-registry-schema-draft.md"
SCHEMA_PATH = REPO / "benchmark/lcm-capability-matrix.schema.json"
JSON_PATH = REPO / "benchmark/lcm-capability-matrix.json"
MARKDOWN_PATH = REPO / "benchmark/lcm-capability-matrix.md"

REPORT_SHA256 = "bf92554341fde30a644534a3123b7bd45535c7fb7105f97533984d283c478f5f"
DRAFT_SHA256 = "33a3b6373daaf674913f0bac8d62035635a859560a935826aba1cd08fb1fe303"
REGISTRY_DRAFT_SHA256 = "351d1bd2c95fe68b532e77c889a2b7cd56f6a7684d4a342548c2b15743765f5c"
AUTHORITY_COMMIT = "999e70241c48a17fe11e40b9299d47cf1c7c1000"

HOST_POLICY = {
    "QuSpin": {"slug": "quspin", "level": "direct", "count": 10},
    "FiPy": {"slug": "fipy", "level": "direct", "count": 10},
    "BoltzTraP2": {"slug": "boltztrap2", "level": "inferred", "count": 10},
    "MDAnalysis": {"slug": "mdanalysis", "level": "inferred", "count": 12},
    "pymatgen": {"slug": "pymatgen", "level": "inferred", "count": 12},
}
HOST_ORDER = tuple(HOST_POLICY)
EVIDENCE_WEIGHTS = {"direct": 1.0, "inferred": 0.5}

# The mapping is a strict extraction rule for the report's cross-software
# relation sections.  The report hash makes any source change fail closed.
CHAIN_SPECS = (
    ("vasp_to_quspin", ("edge:002300",)),
    ("fipy_to_jax", ("edge:003184",)),
    ("fipy_to_pinn_jax", ("edge:003185",)),
    ("fipy_to_lmfit", ("edge:128178",)),
    ("unet_to_fipy", ("edge:121615",)),
    ("fipy_to_tensorflow", ("edge:063907",)),
    ("pyamg_to_fipy", ("edge:026341",)),
    ("vasp_to_boltztrap2", ("edge:002928", "edge:003369")),
    ("gromacs_to_mdanalysis", ("edge:001564", "edge:001565")),
    ("amber_to_mdanalysis", ("edge:001562",)),
    ("pymatgen_to_vasp", ("edge:001677",)),
    ("pymatgen_to_quantum_espresso", ("edge:001676",)),
)
CHAIN_BY_EDGE = {
    edge_id: chain_id
    for chain_id, edge_ids in CHAIN_SPECS
    for edge_id in edge_ids
}

EXPECTED_LEVEL_COUNTS = {"direct": 20, "inferred": 34}
EXPECTED_KIND_COUNTS = {"workflow": 12, "relation": 10, "analogical": 32}
EXPECTED_PRIORITY_COUNTS = {"high": 19, "medium": 25, "low": 10}
EXPECTED_NEW_ENTRY_COUNTS = {"required": 15, "not_required": 39}

CAPABILITY_KEYS = {
    "host",
    "capability_id",
    "capability_name",
    "description",
    "evidence_level",
    "evidence_kind",
    "evidence_text",
    "evidence_refs",
    "workflow_ids",
    "edge_ids",
    "cross_host_chains",
    "entry_composition",
    "new_entry",
    "source_new_entry_text",
    "priority",
    "source_line",
}
TOP_LEVEL_KEYS = {
    "schema_version",
    "status",
    "generated_by",
    "sources",
    "source_epoch",
    "coverage_model",
    "summary",
    "cross_host_chains",
    "capabilities",
    "non_claims",
}


class MatrixError(ValueError):
    """Raised when frozen input or a derived artifact violates C-4."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_source_hashes() -> None:
    observed = {
        REPORT_PATH: _sha256(REPORT_PATH),
        DRAFT_PATH: _sha256(DRAFT_PATH),
        REGISTRY_DRAFT_PATH: _sha256(REGISTRY_DRAFT_PATH),
    }
    expected = {
        REPORT_PATH: REPORT_SHA256,
        DRAFT_PATH: DRAFT_SHA256,
        REGISTRY_DRAFT_PATH: REGISTRY_DRAFT_SHA256,
    }
    if observed != expected:
        raise MatrixError(f"frozen source hash mismatch: {observed!r}")


def _plain(text: str) -> str:
    return re.sub(r"`([^`]*)`", r"\1", text.replace("**", "")).strip()


def _ordered_refs(pattern: str, text: str) -> list[str]:
    return list(dict.fromkeys(re.findall(pattern, text)))


def _evidence_kind(level: str, evidence: str) -> str:
    if evidence.startswith("Analogical inference"):
        return "analogical"
    if level == "inferred":
        if "edge:" not in evidence:
            raise MatrixError(f"inferred non-analogical row lacks relation edge: {evidence}")
        return "relation"
    if "WF-" in evidence:
        return "workflow"
    if "edge:" in evidence:
        return "relation"
    raise MatrixError(f"unclassified evidence cell: {evidence}")


def _new_entry(text: str) -> str | None:
    if text.startswith("No"):
        return None
    match = re.fullmatch(r"Needs `([^`]+)`(?: helper| builder| wrapper)?", text)
    if not match:
        raise MatrixError(f"unclassified New Entry cell: {text}")
    return match.group(1)


def _parse_source_epoch(report: str) -> dict[str, str]:
    patterns = {
        "snapshot": r"^Snapshot: (\S+)$",
        "base_sha256": r"^Base SHA256: ([0-9a-f]{64})$",
        "candidate_sha256": r"^Candidate SHA256: ([0-9a-f]{64})$",
        "manifest_sha256": r"^Manifest SHA256: ([0-9a-f]{64})$",
        "wtn_commit": r"^WTN Commit: ([0-9a-f]{40})$",
        "wtn_source_epoch": r"^WTN Source Epoch: (\S+)$",
    }
    values = {}
    for key, pattern in patterns.items():
        matches = re.findall(pattern, report, flags=re.MULTILINE)
        if len(matches) != 1:
            raise MatrixError(f"expected one {key} in report, found {len(matches)}")
        values[key] = matches[0]
    return values


def _parse_capabilities(report: str) -> list[dict]:
    lines = report.splitlines()
    current_host = None
    in_table = False
    capabilities = []
    ordinals = {host: 0 for host in HOST_ORDER}
    expected_header = (
        "| # | Name | Description | Evidence | Entry Composition | New Entry? | Priority |"
    )

    for source_line, line in enumerate(lines, start=1):
        heading = re.match(r"^### 2\.\d+ (.+?) —", line)
        if heading:
            current_host = heading.group(1)
            if current_host not in HOST_POLICY:
                raise MatrixError(f"unexpected host heading at line {source_line}: {current_host}")
            in_table = False
            continue
        if line == expected_header:
            if current_host is None:
                raise MatrixError(f"candidate table without host at line {source_line}")
            in_table = True
            continue
        if not in_table:
            continue
        if set(line) <= {"|", "-", ":", " "}:
            continue
        if not line.startswith("|"):
            in_table = False
            continue

        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            raise MatrixError(f"expected seven table cells at line {source_line}: {cells!r}")
        ordinal_text, name_text, description, evidence, composition, new_text, priority_text = cells
        ordinal = int(ordinal_text)
        ordinals[current_host] += 1
        if ordinal != ordinals[current_host]:
            raise MatrixError(
                f"non-contiguous ordinal for {current_host}: {ordinal} != {ordinals[current_host]}"
            )

        policy = HOST_POLICY[current_host]
        name = _plain(name_text)
        if not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", name):
            raise MatrixError(f"invalid capability name at line {source_line}: {name}")
        evidence_refs = _ordered_refs(r"(?:WF-[0-9]+|edge:[0-9]{6})", evidence)
        workflow_ids = [ref for ref in evidence_refs if ref.startswith("WF-")]
        edge_ids = [ref for ref in evidence_refs if ref.startswith("edge:")]
        cross_host_chains = list(
            dict.fromkeys(CHAIN_BY_EDGE[edge] for edge in edge_ids if edge in CHAIN_BY_EDGE)
        )
        priority = _plain(priority_text).lower()
        if priority not in {"high", "medium", "low"}:
            raise MatrixError(f"invalid priority at line {source_line}: {priority}")

        capabilities.append(
            {
                "host": current_host,
                "capability_id": f"{policy['slug']}.{name}",
                "capability_name": name,
                "description": _plain(description),
                "evidence_level": policy["level"],
                "evidence_kind": _evidence_kind(policy["level"], evidence),
                "evidence_text": _plain(evidence),
                "evidence_refs": evidence_refs,
                "workflow_ids": workflow_ids,
                "edge_ids": edge_ids,
                "cross_host_chains": cross_host_chains,
                "entry_composition": _plain(composition),
                "new_entry": _new_entry(new_text),
                "source_new_entry_text": _plain(new_text),
                "priority": priority,
                "source_line": source_line,
            }
        )

    observed_counts = Counter(item["host"] for item in capabilities)
    expected_counts = {host: policy["count"] for host, policy in HOST_POLICY.items()}
    if dict(observed_counts) != expected_counts:
        raise MatrixError(f"host row counts changed: {dict(observed_counts)!r}")
    if len(capabilities) != 54:
        raise MatrixError(f"candidate denominator changed: {len(capabilities)}")
    if len({item["capability_id"] for item in capabilities}) != len(capabilities):
        raise MatrixError("capability_id collision")
    return capabilities


def _counts(items: list[dict], key: str, values: tuple[str, ...]) -> dict[str, int]:
    observed = Counter(item[key] for item in items)
    unknown = set(observed) - set(values)
    if unknown:
        raise MatrixError(f"unknown {key} values: {sorted(unknown)}")
    return {value: observed[value] for value in values}


def _new_entry_counts(items: list[dict]) -> dict[str, int]:
    required = sum(item["new_entry"] is not None for item in items)
    return {"required": required, "not_required": len(items) - required}


def _host_summary(host: str, items: list[dict]) -> dict:
    subset = [item for item in items if item["host"] == host]
    level = HOST_POLICY[host]["level"]
    return {
        "host": host,
        "evidence_level": level,
        "capability_count": len(subset),
        "evidence_kind_counts": _counts(
            subset, "evidence_kind", ("workflow", "relation", "analogical")
        ),
        "priority_counts": _counts(subset, "priority", ("high", "medium", "low")),
        "new_entry_counts": _new_entry_counts(subset),
        "weighted_candidate_mass": len(subset) * EVIDENCE_WEIGHTS[level],
    }


def _cross_host_chains(capabilities: list[dict]) -> list[dict]:
    result = []
    for chain_id, edge_ids in CHAIN_SPECS:
        capability_ids = [
            item["capability_id"]
            for item in capabilities
            if chain_id in item["cross_host_chains"]
        ]
        if not capability_ids:
            raise MatrixError(f"cross-host chain has no candidate: {chain_id}")
        result.append(
            {"chain_id": chain_id, "edge_ids": list(edge_ids), "capability_ids": capability_ids}
        )
    return result


def calculate_coverage(capabilities: list[dict], covered_ids: set[str]) -> dict:
    """Calculate exact-ID raw and evidence-weighted candidate coverage.

    This is a downstream contract helper.  Presence in the source matrix does
    not set ``covered``; callers must supply an external exact-ID set.
    """

    known = {item["capability_id"] for item in capabilities}
    unknown = set(covered_ids) - known
    if unknown:
        raise MatrixError(f"unknown covered capability ids: {sorted(unknown)}")
    raw_numerator = len(covered_ids)
    weighted_numerator = sum(
        EVIDENCE_WEIGHTS[item["evidence_level"]]
        for item in capabilities
        if item["capability_id"] in covered_ids
    )
    weighted_denominator = sum(
        EVIDENCE_WEIGHTS[item["evidence_level"]] for item in capabilities
    )
    return {
        "covered_capability_count": raw_numerator,
        "candidate_denominator": len(capabilities),
        "raw_candidate_coverage": raw_numerator / len(capabilities),
        "weighted_numerator": weighted_numerator,
        "weighted_denominator": weighted_denominator,
        "weighted_candidate_coverage": weighted_numerator / weighted_denominator,
    }


def build_matrix() -> dict:
    _assert_source_hashes()
    report = REPORT_PATH.read_text(encoding="utf-8")
    capabilities = _parse_capabilities(report)
    chains = _cross_host_chains(capabilities)
    level_counts = _counts(capabilities, "evidence_level", ("direct", "inferred"))
    kind_counts = _counts(
        capabilities, "evidence_kind", ("workflow", "relation", "analogical")
    )
    priority_counts = _counts(capabilities, "priority", ("high", "medium", "low"))
    new_entry_counts = _new_entry_counts(capabilities)
    if level_counts != EXPECTED_LEVEL_COUNTS:
        raise MatrixError(f"evidence level denominator changed: {level_counts!r}")
    if kind_counts != EXPECTED_KIND_COUNTS:
        raise MatrixError(f"evidence kind denominator changed: {kind_counts!r}")
    if priority_counts != EXPECTED_PRIORITY_COUNTS:
        raise MatrixError(f"priority denominator changed: {priority_counts!r}")
    if new_entry_counts != EXPECTED_NEW_ENTRY_COUNTS:
        raise MatrixError(f"new-entry denominator changed: {new_entry_counts!r}")

    weighted_mass = sum(
        EVIDENCE_WEIGHTS[item["evidence_level"]] for item in capabilities
    )
    return {
        "schema_version": "lcm-capability-matrix-v0",
        "status": "candidate_unaccepted",
        "generated_by": "tools/build_capability_matrix.py",
        "sources": {
            "authority_commit": AUTHORITY_COMMIT,
            "report": {
                "matrixharness_path": "analysis/lcm-integration-mining-20260819/REPORT.md",
                "snapshot_path": str(REPORT_PATH.relative_to(REPO)),
                "sha256": REPORT_SHA256,
            },
            "draft": {
                "matrixharness_path": "analysis/orchestration-queue/LCM_CAPABILITY_MATRIX_DRAFT.md",
                "snapshot_path": str(DRAFT_PATH.relative_to(REPO)),
                "sha256": DRAFT_SHA256,
            },
            "registry_draft": {
                "matrixharness_path": "analysis/orchestration-queue/REGISTRY_SCHEMA_DRAFT.md",
                "snapshot_path": str(REGISTRY_DRAFT_PATH.relative_to(REPO)),
                "sha256": REGISTRY_DRAFT_SHA256,
            },
        },
        "source_epoch": _parse_source_epoch(report),
        "coverage_model": {
            "unit": "capability_id",
            "weights": EVIDENCE_WEIGHTS,
            "candidate_denominator": len(capabilities),
            "weighted_denominator": weighted_mass,
            "raw_formula": "covered_capability_ids / 54",
            "weighted_formula": "sum(weight[evidence_level] for covered exact ids) / 37",
            "covered_set_contract": (
                "coverage requires an external exact capability_id set; source-matrix "
                "presence alone never means covered"
            ),
        },
        "summary": {
            "host_count": len(HOST_ORDER),
            "capability_count": len(capabilities),
            "cross_host_chain_count": len(chains),
            "cross_host_edge_count": len(CHAIN_BY_EDGE),
            "cross_host_capability_count": sum(
                bool(item["cross_host_chains"]) for item in capabilities
            ),
            "evidence_level_counts": level_counts,
            "evidence_kind_counts": kind_counts,
            "priority_counts": priority_counts,
            "new_entry_counts": new_entry_counts,
            "weighted_candidate_mass": weighted_mass,
            "by_host": [_host_summary(host, capabilities) for host in HOST_ORDER],
        },
        "cross_host_chains": chains,
        "capabilities": capabilities,
        "non_claims": [
            "candidate_unaccepted source rows are not benchmark verdicts or scientific acceptance",
            "entry_composition strings are frozen report content, not revalidated current APIs",
            "no LCM or WTN query, host execution, benchmark run, timing, or scoring is performed",
            "cluster coverage is not computed because the frozen report has no candidate-to-cluster mapping",
        ],
    }


def _canonical_json(matrix: dict) -> str:
    return json.dumps(matrix, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _md(text: object) -> str:
    if text is None:
        return "—"
    if isinstance(text, list):
        text = ", ".join(str(value) for value in text) if text else "—"
    return str(text).replace("|", "\\|").replace("\n", " ")


def _markdown(matrix: dict) -> str:
    summary = matrix["summary"]
    report = matrix["sources"]["report"]
    draft = matrix["sources"]["draft"]
    registry_draft = matrix["sources"]["registry_draft"]
    lines = [
        "# LCM capability candidate matrix",
        "",
        "Status: `candidate_unaccepted` — derived offline; not a benchmark verdict.",
        "",
        "Generated by `tools/build_capability_matrix.py` from byte-frozen inputs:",
        "",
        f"- report `{report['matrixharness_path']}` / `{report['sha256']}`",
        f"- draft `{draft['matrixharness_path']}` / `{draft['sha256']}`",
        f"- registry draft `{registry_draft['matrixharness_path']}` / `{registry_draft['sha256']}`",
        f"- MatrixHarness authority `{matrix['sources']['authority_commit']}`",
        "",
        "## Evidence summary",
        "",
        "| Host | Level | Candidates | Workflow | Relation | Analogical | New entry | High / Medium / Low | Weighted mass |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for host in summary["by_host"]:
        kinds = host["evidence_kind_counts"]
        priorities = host["priority_counts"]
        lines.append(
            "| {host} | {level} | {count} | {workflow} | {relation} | {analogical} | "
            "{new} | {high} / {medium} / {low} | {mass:g} |".format(
                host=_md(host["host"]),
                level=host["evidence_level"],
                count=host["capability_count"],
                workflow=kinds["workflow"],
                relation=kinds["relation"],
                analogical=kinds["analogical"],
                new=host["new_entry_counts"]["required"],
                high=priorities["high"],
                medium=priorities["medium"],
                low=priorities["low"],
                mass=host["weighted_candidate_mass"],
            )
        )
    lines.extend(
        [
            "| **Total** | — | **54** | **12** | **10** | **32** | **15** | **19 / 25 / 10** | **37** |",
            "",
            "Evidence level is the C-4 host tier: QuSpin/FiPy are `direct`; the other three hosts are `inferred`. Evidence kind is row-local and does not upgrade an inferred host.",
            "",
            "Coverage uses exact `capability_id` membership supplied by a downstream registry:",
            "",
            "- raw: `covered ids / 54`",
            "- weighted: `(direct covered + 0.5 × inferred covered) / 37`",
            "- appearing in this source matrix alone never means covered.",
            "- denominator 37 is the C-4 candidate-ID/host-tier policy, not the report's cluster denominator.",
            "",
            "## Cross-host chains",
            "",
            "| Chain ID | Relation edges | Candidate IDs |",
            "|---|---|---|",
        ]
    )
    for chain in matrix["cross_host_chains"]:
        lines.append(
            f"| `{chain['chain_id']}` | {_md(chain['edge_ids'])} | {_md(chain['capability_ids'])} |"
        )
    lines.extend(
        [
            "",
            "## Capabilities",
            "",
            "| Host | Capability ID | Evidence | Workflow IDs | Cross-host chains | Entry composition | New entry | Priority |",
            "|---|---|---|---|---|---|---|---:|",
        ]
    )
    for item in matrix["capabilities"]:
        lines.append(
            "| {host} | `{capability_id}` | {level} / {kind} | {workflows} | {chains} | {composition} | {new_entry} | {priority} |".format(
                host=_md(item["host"]),
                capability_id=item["capability_id"],
                level=item["evidence_level"],
                kind=item["evidence_kind"],
                workflows=_md(item["workflow_ids"]),
                chains=_md(item["cross_host_chains"]),
                composition=_md(item["entry_composition"]),
                new_entry=_md(item["new_entry"]),
                priority=item["priority"],
            )
        )
    lines.extend(
        [
            "",
            "## Frozen-source discrepancies retained",
            "",
            "- Candidate tables contain 32 explicit `Analogical inference` rows; report prose says 31/54.",
            "- FiPy has six workflow-prefixed candidate rows plus one relation row; the draft's '5' aligns with workflow-cluster prose, not the candidate-row table.",
            "- BoltzTraP2 prose calls all candidates analogical, while its table has two relation-backed rows; the strict table extraction wins without upgrading the host from inferred.",
            "- Cluster coverage is intentionally absent: the frozen source has no candidate-to-cluster mapping and uses inconsistent cluster counts.",
            "- Workflow IDs are taken only from each candidate's Evidence cell; cross-section discrepancies are not silently merged.",
            "",
            "## Nonclaims",
            "",
        ]
    )
    lines.extend(f"- {claim}" for claim in matrix["non_claims"])
    lines.extend(
        [
            "",
            "## Rebuild and CI checks",
            "",
            "```sh",
            "python3 -m pip install -r tools/requirements-capability-matrix.txt",
            "python3 tools/build_capability_matrix.py",
            "python3 tools/build_capability_matrix.py --check-schema",
            "python3 tools/build_capability_matrix.py --check",
            "```",
            "",
            "After dependency setup, CI needs only the final two check commands. Both are offline and perform no measurement.",
            "",
        ]
    )
    return "\n".join(lines)


def _validate_schema_shape(schema: dict) -> None:
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise MatrixError("schema meta identifier drift")
    if schema.get("$id") != "ad-shadows-bench/lcm-capability-matrix/v0":
        raise MatrixError("schema id drift")
    if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
        raise MatrixError("top-level schema must be a closed object")
    if set(schema.get("required", [])) != TOP_LEVEL_KEYS:
        raise MatrixError("top-level schema required set drift")
    properties = schema.get("properties", {})
    if set(properties) != TOP_LEVEL_KEYS:
        raise MatrixError("top-level schema property set drift")
    if properties.get("schema_version", {}).get("const") != "lcm-capability-matrix-v0":
        raise MatrixError("schema version const drift")
    capability = schema.get("$defs", {}).get("capability", {})
    if capability.get("type") != "object" or capability.get("additionalProperties") is not False:
        raise MatrixError("capability schema must be a closed object")
    if set(capability.get("required", [])) != CAPABILITY_KEYS:
        raise MatrixError("capability schema required set drift")
    if set(capability.get("properties", {})) != CAPABILITY_KEYS:
        raise MatrixError("capability schema property set drift")
    if capability["properties"]["evidence_level"].get("enum") != ["direct", "inferred"]:
        raise MatrixError("evidence_level enum drift")
    if capability["properties"]["evidence_kind"].get("enum") != [
        "workflow",
        "relation",
        "analogical",
    ]:
        raise MatrixError("evidence_kind enum drift")
    if capability["properties"]["priority"].get("enum") != ["high", "medium", "low"]:
        raise MatrixError("priority enum drift")


def _validate_matrix(matrix: dict) -> None:
    if set(matrix) != TOP_LEVEL_KEYS:
        raise MatrixError(f"matrix top-level fields drift: {sorted(set(matrix) ^ TOP_LEVEL_KEYS)}")
    if matrix["schema_version"] != "lcm-capability-matrix-v0":
        raise MatrixError("matrix schema version drift")
    if matrix["status"] != "candidate_unaccepted":
        raise MatrixError("source status must remain candidate_unaccepted")
    if matrix["generated_by"] != "tools/build_capability_matrix.py":
        raise MatrixError("generated_by drift")
    if matrix["sources"]["authority_commit"] != AUTHORITY_COMMIT:
        raise MatrixError("authority commit drift")
    if matrix["sources"]["report"]["sha256"] != REPORT_SHA256:
        raise MatrixError("report hash drift in matrix")
    if matrix["sources"]["draft"]["sha256"] != DRAFT_SHA256:
        raise MatrixError("draft hash drift in matrix")
    if matrix["sources"]["registry_draft"]["sha256"] != REGISTRY_DRAFT_SHA256:
        raise MatrixError("registry draft hash drift in matrix")

    capabilities = matrix["capabilities"]
    if not isinstance(capabilities, list) or len(capabilities) != 54:
        raise MatrixError("matrix must contain exactly 54 capability rows")
    ids = []
    for item in capabilities:
        if set(item) != CAPABILITY_KEYS:
            raise MatrixError(f"capability field drift: {item.get('capability_id')}")
        host = item["host"]
        if host not in HOST_POLICY or item["evidence_level"] != HOST_POLICY[host]["level"]:
            raise MatrixError(f"host evidence tier mismatch: {item.get('capability_id')}")
        expected_id = f"{HOST_POLICY[host]['slug']}.{item['capability_name']}"
        if item["capability_id"] != expected_id:
            raise MatrixError(f"capability id mismatch: {item['capability_id']}")
        if item["priority"] not in {"high", "medium", "low"}:
            raise MatrixError(f"invalid priority: {item['capability_id']}")
        if item["evidence_kind"] not in {"workflow", "relation", "analogical"}:
            raise MatrixError(f"invalid evidence kind: {item['capability_id']}")
        if item["workflow_ids"] != [ref for ref in item["evidence_refs"] if ref.startswith("WF-")]:
            raise MatrixError(f"workflow reference drift: {item['capability_id']}")
        if item["edge_ids"] != [ref for ref in item["evidence_refs"] if ref.startswith("edge:")]:
            raise MatrixError(f"edge reference drift: {item['capability_id']}")
        expected_chains = list(
            dict.fromkeys(CHAIN_BY_EDGE[edge] for edge in item["edge_ids"] if edge in CHAIN_BY_EDGE)
        )
        if item["cross_host_chains"] != expected_chains:
            raise MatrixError(f"cross-host chain drift: {item['capability_id']}")
        ids.append(item["capability_id"])
    if len(set(ids)) != 54:
        raise MatrixError("capability ids are not unique")

    expected_summary = build_matrix()["summary"]
    if matrix["summary"] != expected_summary:
        raise MatrixError("matrix summary drift")
    expected_chains = _cross_host_chains(capabilities)
    if matrix["cross_host_chains"] != expected_chains:
        raise MatrixError("top-level cross-host chains drift")
    model = matrix["coverage_model"]
    if model["weights"] != EVIDENCE_WEIGHTS or model["weighted_denominator"] != 37.0:
        raise MatrixError("coverage weights or denominator drift")

    none_covered = calculate_coverage(capabilities, set())
    all_covered = calculate_coverage(capabilities, set(ids))
    one_each = calculate_coverage(
        capabilities,
        {
            next(item["capability_id"] for item in capabilities if item["evidence_level"] == "direct"),
            next(item["capability_id"] for item in capabilities if item["evidence_level"] == "inferred"),
        },
    )
    if none_covered["weighted_candidate_coverage"] != 0.0:
        raise MatrixError("zero-coverage control failed")
    if all_covered["raw_candidate_coverage"] != 1.0 or all_covered["weighted_candidate_coverage"] != 1.0:
        raise MatrixError("full-coverage control failed")
    if one_each["weighted_numerator"] != 1.5:
        raise MatrixError("direct/inferred weighting control failed")


def _load_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MatrixError(f"{path}: expected a JSON object")
    return value


def _validate_json_schema(schema: dict, matrix: dict) -> None:
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise MatrixError(f"invalid Draft 2020-12 schema: {exc.message}") from exc
    errors = sorted(
        Draft202012Validator(schema).iter_errors(matrix),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    if errors:
        error = errors[0]
        raise MatrixError(f"JSON Schema violation at {error.json_path}: {error.message}")


def _expect_rejected(label: str, value: dict, validator) -> str:
    try:
        validator(value)
    except MatrixError:
        return label
    raise MatrixError(f"negative control was accepted: {label}")


def _negative_controls(
    matrix: dict, schema: dict
) -> tuple[list[str], list[str], list[str]]:
    record_controls = []

    extra_field = copy.deepcopy(matrix)
    extra_field["capabilities"][0]["unexpected"] = True
    record_controls.append(
        _expect_rejected("capability_extra_field", extra_field, _validate_matrix)
    )

    wrong_tier = copy.deepcopy(matrix)
    inferred = next(
        item for item in wrong_tier["capabilities"] if item["evidence_level"] == "inferred"
    )
    inferred["evidence_level"] = "direct"
    record_controls.append(_expect_rejected("inferred_promoted_to_direct", wrong_tier, _validate_matrix))

    missing_row = copy.deepcopy(matrix)
    missing_row["capabilities"].pop()
    record_controls.append(_expect_rejected("candidate_denominator_reduced", missing_row, _validate_matrix))

    equal_weights = copy.deepcopy(matrix)
    equal_weights["coverage_model"]["weights"]["inferred"] = 1.0
    record_controls.append(_expect_rejected("inferred_weight_equals_direct", equal_weights, _validate_matrix))

    missing_chain = copy.deepcopy(matrix)
    missing_chain["cross_host_chains"].pop()
    record_controls.append(_expect_rejected("cross_host_chain_removed", missing_chain, _validate_matrix))

    schema_controls = []
    open_top = copy.deepcopy(schema)
    open_top["additionalProperties"] = True
    schema_controls.append(_expect_rejected("top_level_opened", open_top, _validate_schema_shape))

    missing_required = copy.deepcopy(schema)
    missing_required["$defs"]["capability"]["required"].remove("evidence_level")
    schema_controls.append(
        _expect_rejected("capability_required_removed", missing_required, _validate_schema_shape)
    )

    tier_enum = copy.deepcopy(schema)
    tier_enum["$defs"]["capability"]["properties"]["evidence_level"]["enum"] = [
        "direct"
    ]
    schema_controls.append(_expect_rejected("evidence_level_enum_changed", tier_enum, _validate_schema_shape))

    priority_enum = copy.deepcopy(schema)
    del priority_enum["$defs"]["capability"]["properties"]["priority"]["enum"]
    schema_controls.append(_expect_rejected("priority_enum_removed", priority_enum, _validate_schema_shape))

    json_schema_controls = []
    empty_nonclaims = copy.deepcopy(matrix)
    empty_nonclaims["non_claims"] = []
    json_schema_controls.append(
        _expect_rejected(
            "non_claims_min_items",
            empty_nonclaims,
            lambda value: _validate_json_schema(schema, value),
        )
    )
    missing_priority = copy.deepcopy(matrix)
    del missing_priority["capabilities"][0]["priority"]
    json_schema_controls.append(
        _expect_rejected(
            "capability_priority_required",
            missing_priority,
            lambda value: _validate_json_schema(schema, value),
        )
    )
    missing_registry_source = copy.deepcopy(matrix)
    del missing_registry_source["sources"]["registry_draft"]
    json_schema_controls.append(
        _expect_rejected(
            "registry_draft_source_required",
            missing_registry_source,
            lambda value: _validate_json_schema(schema, value),
        )
    )
    return record_controls, schema_controls, json_schema_controls


def check_schema() -> None:
    _assert_source_hashes()
    schema = _load_json(SCHEMA_PATH)
    matrix = _load_json(JSON_PATH)
    _validate_schema_shape(schema)
    _validate_matrix(matrix)
    _validate_json_schema(schema, matrix)
    record_controls, schema_controls, json_schema_controls = _negative_controls(matrix, schema)
    print(
        json.dumps(
            {
                "status": "schema_valid",
                "schema": str(SCHEMA_PATH.relative_to(REPO)),
                "matrix": str(JSON_PATH.relative_to(REPO)),
                "capability_count": len(matrix["capabilities"]),
                "direct": matrix["summary"]["evidence_level_counts"]["direct"],
                "inferred": matrix["summary"]["evidence_level_counts"]["inferred"],
                "record_negative_controls_rejected": record_controls,
                "schema_negative_controls_rejected": schema_controls,
                "json_schema_negative_controls_rejected": json_schema_controls,
                "jsonschema_version": version("jsonschema"),
                "measurement_performed": False,
                "online_lcm_read": False,
            },
            indent=2,
            sort_keys=True,
        )
    )


def check_derived() -> None:
    matrix = build_matrix()
    expected = {
        JSON_PATH: _canonical_json(matrix).encode("utf-8"),
        MARKDOWN_PATH: _markdown(matrix).encode("utf-8"),
    }
    stale = []
    for path, content in expected.items():
        if not path.exists() or path.read_bytes() != content:
            stale.append(str(path.relative_to(REPO)))
    if stale:
        raise MatrixError(f"derived artifacts are stale: {stale}")
    print(
        json.dumps(
            {
                "status": "derived_files_current",
                "files": [str(path.relative_to(REPO)) for path in expected],
                "measurement_performed": False,
                "online_lcm_read": False,
            },
            indent=2,
            sort_keys=True,
        )
    )


def write_derived() -> None:
    matrix = build_matrix()
    schema = _load_json(SCHEMA_PATH)
    _validate_schema_shape(schema)
    _validate_matrix(matrix)
    _validate_json_schema(schema, matrix)
    JSON_PATH.write_bytes(_canonical_json(matrix).encode("utf-8"))
    MARKDOWN_PATH.write_bytes(_markdown(matrix).encode("utf-8"))
    print(f"wrote {JSON_PATH.relative_to(REPO)}")
    print(f"wrote {MARKDOWN_PATH.relative_to(REPO)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-schema", action="store_true", help="validate tracked JSON")
    mode.add_argument("--check", action="store_true", help="require derived files to be current")
    args = parser.parse_args(argv)
    try:
        if args.check_schema:
            check_schema()
        elif args.check:
            check_derived()
        else:
            write_derived()
    except (MatrixError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
