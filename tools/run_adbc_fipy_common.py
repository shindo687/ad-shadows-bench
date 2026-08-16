"""Shared scaffolding for the three fipy-ad problem drivers.

Everything here is machinery the two pilot drivers already carry a copy of each:
the two spec hashes, the atol+rtol window form, and the candidate resolution that
makes charter section 3's neutrality clause operational. It is factored out here
rather than pasted three more times.

CANDIDATE RESOLUTION GOES THROUGH THE SHARED REGISTRY

An earlier revision of this file carried a fallback table, because the three fipy
capabilities had no rows in `adapters/registry.py` and that file was read-only
for this wave. The integrator added a public `register(capability, candidate,
factory)` on 2026-08-16 (commit d9bf461), so the fallback is gone: each driver
registers its own capability at startup from its package-scoped adapter module,
then resolves through the registry exactly as the pilot drivers do. There is one
resolution path now, not two, and the snapshot records which it was.

`register` is idempotent for an identical factory and refuses to overwrite a
different one, so the factories handed to it are module-level `build()` functions
rather than lambdas -- a fresh lambda per call would look like a different
factory and would turn a second registration into an error.
"""

from __future__ import annotations

import hashlib
import os
import re

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha256_file(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def spec_identity(relative_path):
    """Both hashes a snapshot needs to point back at its spec, and why there are two.

    A spec grows a dated append block carrying the windows this very run measured,
    so hashing the whole file makes the snapshot's pointer chase its own tail.
    `frozen_body` is the part ABOVE the first append -- the judgement frozen before
    any window existed, which is what the run actually graded against, and which is
    stable across every later append. The whole-file hash is kept beside it so a
    reader can still tell which revision was on disk.
    """
    path = os.path.join(REPO, relative_path)
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    body = re.split(r"^## Append ", text, maxsplit=1, flags=re.MULTILINE)[0]
    return {
        "path": relative_path,
        "sha256_whole_file_at_grading": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "frozen_body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "frozen_body_note": ("hash of the spec above its first dated append block; the "
                             "append blocks carry windows measured by runs like this one, "
                             "so only the frozen body is a stable join key"),
        "status": "frozen_v0",
    }


def window(measured, atol, rtol, scale):
    """atol + rtol*|scale|. Absolute-only windows are a category error on a
    quantity whose magnitude spans orders across a sweep -- this project's fifth
    cross-package checklist item, and why every spec declares the FORM here and
    leaves the numbers to a measured append."""
    allowed = atol + rtol * abs(scale)
    return {"measured_abs_deviation": float(measured), "allowed": float(allowed),
            "atol": atol, "rtol": rtol, "scale": float(abs(scale)),
            "pass": bool(measured <= allowed)}


def absolute_window(measured, allowed, cancellation_scale, why):
    """A bare absolute window, for a gate whose true value is EXACTLY zero.

    Used where there is no magnitude to take a relative window against. The
    honest scale is the CANCELLATION scale -- the size of the terms that had to
    cancel -- and it is reported beside the gate rather than folded into an rtol
    pretending to be a relative window. Same handling ADBC-QUSPIN-01's trace
    identity settled on.
    """
    return {"measured_abs_deviation": float(measured), "allowed": float(allowed),
            "cancellation_scale": float(cancellation_scale),
            "residual_over_cancellation_scale": (
                float(measured) / float(cancellation_scale)
                if cancellation_scale else None),
            "why_absolute": why,
            "pass": bool(measured <= allowed)}


def register_candidate(capability, candidate, factory):
    """Contribute one capability row to the shared registry, at driver startup.

    The seam the integrator opened so parallel problem agents can add
    capabilities without editing `adapters/registry.py`. Kept as a thin named
    wrapper rather than an inline call so that all three drivers register the
    same way and the snapshot can say so.
    """
    from adapters import registry
    registry.register(capability, candidate, factory)


def resolve_candidate(capability, explicit=None):
    """Which candidate to grade. Never guesses when more than one is available.

    The problem is defined on host quantities and reaches a package only by
    CAPABILITY name, so which package answers is a runtime choice the problem
    does not know. With one candidate registered this resolves to it and says so;
    with two it REFUSES to pick, because silently grading one of them would put a
    name nobody chose onto a frozen snapshot.
    """
    from adapters import registry
    registered = list(registry.available(capability))
    if not registered:
        raise SystemExit(
            "capability %r has no registered candidates; the driver must call "
            "register_candidate() before resolve_candidate()" % (capability,))

    if explicit and explicit not in registered:
        raise SystemExit("candidate %r is not registered for capability %r; registered: %r"
                         % (explicit, capability, registered))
    if explicit:
        name, how = explicit, "named on the command line"
    elif len(registered) == 1:
        name, how = registered[0], "sole candidate registered for this capability"
    else:
        raise SystemExit("capability %r has %d candidates registered (%r); pass --candidate"
                         % (capability, len(registered), registered))

    return registry.get(capability, name), {
        "candidate": name,
        "selected_because": how,
        "resolved_through": "adapters/registry.py (registry.register at driver startup)",
        "candidates_registered_for_capability": registered,
    }


def max_abs(a, b=None):
    a = np.asarray(a, dtype=np.float64)
    if b is None:
        return float(np.max(np.abs(a)))
    return float(np.max(np.abs(a - np.asarray(b, dtype=np.float64))))


def two_arm_policy():
    """The clause candidates.json's arm_policy requires when no analytic arm exists.

    Recorded in every fipy snapshot rather than left to be inferred from a missing
    key: the absence of a host analytic derivative is a measured fact about FiPy,
    and it is part of what these problems report.
    """
    return {
        "arms_run": 2,
        "third_arm": "absent",
        "why": ("FiPy ships no analytic derivative or adjoint of any quantity. The "
                "candidate package verified this across five search terms in FiPy's "
                "own tree and records it as a fact about the host (its C4 row). Per "
                "candidates.json arm_policy, a problem with no analytic arm runs two "
                "arms and says so explicitly rather than quietly comparing two "
                "numerical approximations and calling one of them the reference."),
        "consequence_for_gates": ("the cross-implementation gate is therefore graded "
                                  "against a tuned finite difference, whose window is "
                                  "set by the measured FD floor and is accordingly "
                                  "orders looser than the exact-identity gates; each "
                                  "spec labels it as the weaker gate"),
    }
