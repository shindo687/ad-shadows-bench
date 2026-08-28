"""Shared Candidate-independent fixtures for the pinned pyFAI test suite."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pyFAI
from pyFAI.crystallography.calibrant import Calibrant
from pyFAI.detectors import Detector
from pyFAI.geometry import Geometry


PACKAGE_ROOT = Path(__file__).resolve().parent
TASK_ROOT = PACKAGE_ROOT
HOST_COMMIT = "21e00b81a8240fc1236432794d7f82d5fa005345"
HOST_TREE = "80de95ae77da660f46685035a84cf2856150e866"
TASK_COMMIT = "f1c1cf37cd80f769e0dcd72f5dae9e5e16b5362b"
TASK_TREE = "2929937155b82f06113b2a0ac670d6bc98ea2bb5"


def write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )


def assert_original_identity() -> None:
    if pyFAI.version != "2026.5.0":
        raise RuntimeError(f"expected pyFAI 2026.5.0, got {pyFAI.version}")


def load_task_probe():
    path = TASK_ROOT / "probes" / "host_value_probe.py"
    name = "pinned_pyfai_task_host_probe"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def ring_fixture(shape: tuple[int, int] = (64, 64)):
    detector = Detector(
        pixel1=1e-3,
        pixel2=1e-3,
        max_shape=shape,
        orientation=1,
    )
    geometry = Geometry(
        dist=0.1,
        poni1=shape[0] * 0.5e-3,
        poni2=shape[1] * 0.5e-3,
        detector=detector,
        wavelength=1e-10,
    )
    integrator = geometry.promote("AzimuthalIntegrator")
    calibrant = Calibrant(dspacing=[3.2, 2.3, 1.8], wavelength=1e-10)
    return geometry, integrator, calibrant
