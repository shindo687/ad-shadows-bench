#!/usr/bin/env python3
"""Quiet-DSW3 admission and correctness dispatch for Vina v1 public evidence.

The dispatch deliberately stops before timing unless the public correctness
receipt passes. Even after value correctness is closed, formal utility remains
blocked until an original-Host central-FD program for the same public Candidate
product is supplied; the incompatible predecessor timing program is never run
under a new label.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from typing import Any


ROOT = Path(__file__).parents[1].resolve()
MANIFEST = ROOT / "benchmark" / "vina-v1-public-value-adapter.json"
RUNNER = ROOT / "tools" / "run_vina_v1_public_benchmark.py"


def _strict_load(path: Path) -> Any:
    def reject(token: str) -> None:
        raise ValueError(f"non-finite JSON constant {token!r} in {path}")

    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject)


def _strict_write(path: Path, payload: Any) -> None:
    text = json.dumps(payload, allow_nan=False, indent=2, sort_keys=True) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def _ancestor_pids() -> set[int]:
    related: set[int] = set()
    pid = os.getpid()
    while pid > 1 and pid not in related:
        related.add(pid)
        try:
            fields = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split()
            pid = int(fields[3])
        except (FileNotFoundError, IndexError, ValueError):
            break
    return related


def _swap_pages_out() -> int:
    for line in Path("/proc/vmstat").read_text(encoding="utf-8").splitlines():
        key, value = line.split()
        if key == "pswpout":
            return int(value)
    raise RuntimeError("/proc/vmstat has no pswpout counter")


def _large_unrelated_processes(threshold_bytes: int) -> list[dict[str, Any]]:
    related = _ancestor_pids()
    completed = subprocess.run(
        ["ps", "-eo", "pid=,rss=,comm=,args="],
        check=True,
        capture_output=True,
        text=True,
    )
    found: list[dict[str, Any]] = []
    for line in completed.stdout.splitlines():
        pieces = line.strip().split(maxsplit=3)
        if len(pieces) < 3:
            continue
        pid = int(pieces[0])
        rss_bytes = int(pieces[1]) * 1024
        if pid not in related and rss_bytes >= threshold_bytes:
            found.append({
                "args": pieces[3] if len(pieces) == 4 else pieces[2],
                "command": pieces[2],
                "pid": pid,
                "rss_bytes": rss_bytes,
            })
    return found


def _observe(threshold_bytes: int) -> dict[str, Any]:
    return {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "pswpout_pages": _swap_pages_out(),
        "unrelated_processes_at_or_above_threshold": _large_unrelated_processes(
            threshold_bytes
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-hostname", required=True)
    parser.add_argument("--candidate-artifact", required=True, type=Path)
    parser.add_argument("--candidate-repo", required=True, type=Path)
    parser.add_argument("--collaborator-repo", required=True, type=Path)
    parser.add_argument("--paper-repo", required=True, type=Path)
    parser.add_argument("--typed-fixture-dir", type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    args = parser.parse_args()

    manifest = _strict_load(MANIFEST)
    policy = manifest["formal_dispatch"]
    hostname = platform.node()
    if hostname != args.expected_hostname:
        raise SystemExit(
            f"refusing formal dispatch on {hostname!r}; expected {args.expected_hostname!r}"
        )

    threshold = int(policy["reject_unrelated_process_rss_bytes_at_or_above"])
    interval = int(policy["quiet_observation_interval_seconds"])
    first = _observe(threshold)
    time.sleep(interval)
    second = _observe(threshold)
    swap_writes = second["pswpout_pages"] != first["pswpout_pages"]
    quiet = (
        not first["unrelated_processes_at_or_above_threshold"]
        and not second["unrelated_processes_at_or_above_threshold"]
        and not swap_writes
    )

    output_root = args.output_root.resolve()
    correctness_path = output_root / "correctness.json"
    dispatch_path = output_root / "dispatch-receipt.json"
    command = [
        sys.executable,
        str(RUNNER),
        "--manifest", str(MANIFEST),
        "--candidate-artifact", str(args.candidate_artifact.resolve()),
        "--candidate-repo", str(args.candidate_repo.resolve()),
        "--collaborator-repo", str(args.collaborator_repo.resolve()),
        "--paper-repo", str(args.paper_repo.resolve()),
        "--utility-smoke",
        "--output", str(correctness_path),
    ]
    if args.typed_fixture_dir is not None:
        command.extend(["--typed-fixture-dir", str(args.typed_fixture_dir.resolve())])

    receipt: dict[str, Any] = {
        "correctness_command": command,
        "formal_timing": {
            "accuracy_recording_required": policy["accuracy_required"],
            "memory_metric": policy["memory_metric"],
            "minimum_paired_repetitions": policy["minimum_paired_repetitions"],
            "no_ad_arm": policy["no_ad_arm"],
            "raw_samples_required": policy["retain_raw_samples"],
            "status": "not_run",
            "warmup_separate": policy["warmup_separate"],
        },
        "hostname": hostname,
        "observations": [first, second],
        "quiet_admission_pass": quiet,
        "schema_version": "adbc-vina-v1-public-dsw3-dispatch-v1",
        "swap_writes_observed_between_checks": swap_writes,
        "thread_environment": policy["thread_environment"],
    }
    if not quiet:
        receipt["status"] = "not_admitted_resource_window"
        _strict_write(dispatch_path, receipt)
        raise SystemExit(75)

    environment = os.environ.copy()
    environment.update(policy["thread_environment"])
    completed = subprocess.run(command, env=environment, check=False)
    receipt["correctness_exit_code"] = completed.returncode
    if completed.returncode != 0 or not correctness_path.is_file():
        receipt["status"] = "correctness_runner_failed"
        _strict_write(dispatch_path, receipt)
        raise SystemExit(completed.returncode or 2)

    correctness = _strict_load(correctness_path)["correctness"]
    receipt["correctness"] = correctness
    if not correctness["public_correctness_pass"]:
        receipt["status"] = "blocked_correctness_prerequisite"
        receipt["formal_timing"]["status"] = "not_run_correctness_prerequisite_failed"
        _strict_write(dispatch_path, receipt)
        raise SystemExit(3)

    receipt["status"] = "blocked_same_product_host_fd_runner_missing"
    receipt["formal_timing"]["status"] = (
        "not_run_predecessor_fd_program_is_not_same_candidate_product"
    )
    _strict_write(dispatch_path, receipt)
    raise SystemExit(4)


if __name__ == "__main__":
    main()
