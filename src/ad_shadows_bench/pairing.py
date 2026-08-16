"""Paired timing driver. Charter section 4's "same machine, paired measurement".

WHAT PAIRED MEANS HERE, MECHANICALLY

The arms are timed by INTERLEAVING them inside one process and one loop: arm A,
arm B, arm C, then arm A again. Not arm A five times followed by arm B five times.
A machine under a varying load drifts, and a blocked layout attributes that drift
entirely to whichever arm ran during it; an interleaved layout spreads it across
all of them. This is the whole operational content of "paired", and it is cheap.

WARM-UP IS NOT OPTIONAL AND IS RECORDED AS A POLICY FLAG

A JAX arm's first call includes tracing. Measured on this project's own fixture:
193 ms for the first value call against 1.4 ms for the second, a factor of 138. An
unwarmed comparison would not be a measurement of anything. Every arm is called
once before the loop starts, and the snapshot carries the flag so a reader does not
have to take it on faith.

MEDIAN, NOT MEAN, AND THE SAMPLES ARE KEPT

Charter section 5 asks for at least five repetitions and the median. The individual
samples go into the snapshot too, because a median over samples that span two orders
of magnitude means something different from a median over samples that agree, and
only the samples can tell those apart.
"""

from __future__ import annotations

import statistics
import time


def paired_timing(arms: dict, repetitions: int = 7):
    """Time each named arm's zero-argument callable, interleaved.

    `arms` maps arm name -> callable that executes that arm's ENTIRE frozen
    workload once. Returns per-arm timing statistics plus the policy flags that
    describe how the measurement was taken.
    """
    if repetitions < 5:
        raise ValueError("charter section 5 requires at least 5 repetitions; got %d"
                         % repetitions)

    names = list(arms)
    for name in names:                             # warm-up, outside the loop
        arms[name]()

    samples = {name: [] for name in names}
    for _ in range(repetitions):
        for name in names:
            start = time.perf_counter()
            arms[name]()
            samples[name].append(time.perf_counter() - start)

    stats = {}
    for name in names:
        values = samples[name]
        stats[name] = {
            "median_seconds": statistics.median(values),
            "minimum_seconds": min(values),
            "maximum_seconds": max(values),
            "samples_seconds": values,
            "repetitions": repetitions,
        }

    return {
        "arms": stats,
        "policy": {
            "arms_interleaved_in_one_loop": True,
            "all_arms_warmed_before_timing": True,
            "paired_arms_execute_in_one_process": True,
            "repetitions": repetitions,
            "statistic": "median",
            "timing_is_descriptive_not_scored": True,
            "speed_ratio_is_not_a_gate": True,
        },
    }


def ratios(timing: dict, baseline: str):
    """Median-to-median ratios against one arm. Descriptive output only."""
    base = timing["arms"][baseline]["median_seconds"]
    return {
        "baseline_arm": baseline,
        "baseline_median_seconds": base,
        "median_ratio_to_baseline": {
            name: (stats["median_seconds"] / base if base > 0 else None)
            for name, stats in timing["arms"].items()
        },
        "reading": ("ratio > 1 means the arm is SLOWER than the baseline. Per "
                    "charter section 4 these numbers are reported and not scored, "
                    "and per section 7 they are not claimed to extrapolate to other "
                    "hardware or problem sizes"),
    }
