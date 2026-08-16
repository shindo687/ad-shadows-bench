"""Build `benchmark/problems.json`, the machine-authoritative problem list.

    python tools/build_problems_manifest.py

DERIVED, NOT TRANSCRIBED. Every number in the manifest is read out of a frozen
snapshot in `results/verified/`, because a hand-maintained manifest is a second
copy of the measurements that can drift from the first one silently, and charter
section 2 makes this file the machine-authoritative list. If a problem has no
snapshot it appears with `graded: false` and no numbers -- an unrun problem is a
fact about the benchmark, not something to leave out.

The manifest carries what a machine needs to answer "which problems exist, what do
they grade, and did the graded candidate pass": identity, capability, host, arms,
gate verdicts, and the pointer back to both the spec and the snapshot. It does NOT
carry the scans, the timings or the descriptive reads. Those live in the snapshot,
which is the record; duplicating them here would make two places to update and one
of them would be wrong.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Static identity per problem. Everything else is read from the snapshot.
PROBLEMS = [
    {
        "problem_id": "ADBC-BLT2-01",
        "title": "Band group velocity and curvature, three routes",
        "spec": "docs/problems/adbc-blt2-01.md",
        "host": "BoltzTraP2",
        "capability": "band_derivative",
        "companion_classification": "helpful",
        "use_case_category": "sensitivity_analysis",
        "role": "calibration",
        "gate_policy_tier": "1+2: exact invariants AND a host-shipped analytic derivative",
        "environment": "MatrixHarness:envs/blt2",
        "runner": "tools/run_adbc_blt2_01.py",
        "snapshot_glob": "results/verified/*-adbc-blt2-01.json",
    },
    {
        "problem_id": "ADBC-QUSPIN-01",
        "title": "Hellmann-Feynman as an exact gate on a differentiated eigensolver",
        "spec": "docs/problems/adbc-quspin-01.md",
        "host": "QuSpin",
        "capability": "scalar_coupling_spectrum",
        "companion_classification": "helpful",
        "use_case_category": "sensitivity_analysis",
        "role": "calibration",
        "gate_policy_tier": "1: exact identities needing no external reference",
        "environment": "quspin-ad-env",
        "runner": "tools/run_adbc_quspin_01.py",
        "snapshot_glob": "results/verified/*-adbc-quspin-01.json",
    },
]

ROLE_NOTE = ("both pilot problems are `calibration`, not utility evidence: their gates are "
             "against truth (a host analytic derivative, an exact identity), which is what "
             "makes them able to validate the measurement pipeline itself. Neither is "
             "evidence that AD is useful -- their own specs say so in section 8, and the "
             "measured speed ratios in their snapshots go the other way.")


def _sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _from_snapshot(path):
    with open(path, encoding="utf-8") as handle:
        snap = json.load(handle)
    gates = snap.get("gates") or {}
    verdicts = {name: block["pass"] for name, block in gates.items()
                if isinstance(block, dict) and "pass" in block}
    # Fan-out snapshots use per-agent schemas (verdicts dict, verdict.gate_results,
    # timing_by_k, ...). Extract defensively: summary fields are conveniences; the
    # snapshot is the authority (see module docstring).
    if not verdicts:
        vd = snap.get("verdicts") or {}
        if isinstance(vd, dict):
            verdicts = {k: (v.get("pass") if isinstance(v, dict) else bool(v))
                        for k, v in vd.items() if not isinstance(v, dict) or "pass" in v}
    if not verdicts and isinstance(snap.get("verdict"), dict):
        verdicts = dict(snap["verdict"].get("gate_results") or {})
    all_pass = gates.get("all_gates_pass")
    if all_pass is None:
        all_pass = snap.get("all_gates_pass")
    if all_pass is None and isinstance(snap.get("verdict"), dict):
        all_pass = snap["verdict"].get("all_gates_pass")
    try:
        timing = snap["timing"]
        if isinstance(timing, list):                # per-sweep-point timing (QuSpin)
            ratios = {name: [round(t["ratios"]["median_ratio_to_baseline"][name], 4)
                             for t in timing]
                      for name in timing[0]["arms"]}
            baseline = timing[0]["ratios"]["baseline_arm"]
        else:
            ratios = {k: round(v, 4) for k, v
                      in timing["ratios"]["median_ratio_to_baseline"].items()}
            baseline = timing["ratios"]["baseline_arm"]
    except (KeyError, TypeError, IndexError):
        ratios = "see snapshot (schema differs per agent; speed is descriptive only)"
        baseline = None
    return {
        "graded": snap.get("grading_mode", "graded") == "graded",
        "snapshot": os.path.relpath(path, REPO),
        "snapshot_sha256": _sha256(path),
        "spec_frozen_body_sha256_at_grading": (snap.get("spec") or {}).get("frozen_body_sha256"),
        "spec_whole_file_sha256_at_grading": (snap.get("spec") or {}).get("sha256_whole_file_at_grading"),
        "candidate_graded": (snap.get("candidate") or {}).get("name"),
        "candidate_version": (snap.get("candidate") or {}).get("version"),
        "candidate_route": (snap.get("candidate") or {}).get("route"),
        "gate_verdicts": verdicts,
        "all_gates_pass": all_pass,
        "speed_median_ratio_to_baseline": ratios,
        "speed_baseline_arm": baseline,
        "speed_is_scored": False,
        "machine_cpu": ((snap.get("fingerprint") or {}).get("machine") or {}).get("cpu_model"),
        "env_digest_sha256": ((snap.get("fingerprint") or {}).get("env_digest") or {}).get("sha256"),
    }


def build():
    entries = []
    extra = os.path.join(REPO, "benchmark", "problems_extra.json")
    if os.path.exists(extra):
        with open(extra) as fh:
            PROBLEMS.extend(json.load(fh)["problems"])
    for problem in PROBLEMS:
        entry = dict(problem)
        entry["spec_sha256_now"] = _sha256(os.path.join(REPO, problem["spec"]))
        entry["spec_hash_note"] = (
            "the whole-file hash moves whenever a dated append block lands, so join on "
            "spec_frozen_body_sha256_at_grading -- the spec above its first append, which "
            "is the judgement the run was graded against")
        matches = sorted(glob.glob(os.path.join(REPO, problem.pop("snapshot_glob"))))
        if matches:
            entry.update(_from_snapshot(matches[-1]))
            entry["all_snapshots"] = [os.path.relpath(m, REPO) for m in matches]
        else:
            entry["graded"] = False
            entry["note"] = "no frozen snapshot yet"
        entries.append(entry)

    return {
        "schema": "ad-shadows-bench/problems/v0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generated_by": "tools/build_problems_manifest.py",
        "authority": ("charter section 2: this file is the machine-authoritative problem list. "
                      "Every measured number here is read from a frozen snapshot, never "
                      "transcribed"),
        "governing_contract": "MatrixLab:docs/contracts/AD_BENCH_CHARTER_V0.md",
        "target_size": "about 10 problems per package; this is the first thin slice",
        "first_batch_acceptance": "A-0016 (2026-08-16): all 14 problems accepted by the project owner; dual role confirmed (package utility evidence + construction-task L2 grading suite)",
        "role_note": ROLE_NOTE,
        "policy": {
            "correctness_is_the_gate": True,
            "speed_is_described_not_scored": True,
            "fd_baseline_step_is_tuned_per_problem": True,
            "arms": ["A: shadow-AD via adapters", "B: tuned-FD on the host value function",
                     "C: host analytic derivative or exact identity"],
            "interface_neutrality": ("problems reach a candidate only through "
                                     "`adapters/registry.py` by capability name; no problem "
                                     "file imports or names a candidate package"),
        },
        "problems": entries,
        "non_claims": [
            "no claim that this list is complete or that its problems cover any package's "
            "scientific value",
            "no claim that any speed ratio extrapolates beyond the machine and size measured",
            "no claim that either pilot problem is evidence of AD utility; both are calibration",
        ],
    }


if __name__ == "__main__":
    out = os.path.join(REPO, "benchmark", "problems.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(build(), indent=2) + "\n")
    print("wrote %s" % out)
