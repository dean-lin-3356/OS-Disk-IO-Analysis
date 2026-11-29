"""Access-pattern / locality metrics for RQ3 (Task 4).

All distances are in LOGICAL bytes on the volume. They describe how the
request stream moves through the address space; they are not physical seek
distances (see the limitations section of the report).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

KIB = 1024
MIB = 1024**2

# A request is "sequential" if it starts exactly where the previous one ended,
# "near-sequential" if it starts within NEAR_BYTES of that point, otherwise "random".
NEAR_BYTES = 128 * KIB


def jump_distance(df: pd.DataFrame) -> np.ndarray:
    """Signed gap between request i's start and request i-1's end (len = n-1)."""
    return df["Offset"].to_numpy()[1:] - df["end"].to_numpy()[:-1]


def classify(gaps: np.ndarray, near: int = NEAR_BYTES) -> np.ndarray:
    a = np.abs(gaps)
    return np.where(a == 0, "sequential", np.where(a <= near, "near-sequential", "random"))


def sequential_runs(gaps: np.ndarray) -> np.ndarray:
    """Lengths (in requests) of maximal runs of exactly-sequential requests."""
    runs, cur = [], 1
    for g in gaps:
        if g == 0:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    runs.append(cur)
    return np.asarray(runs)


def pattern_summary(df: pd.DataFrame, near: int = NEAR_BYTES) -> dict:
    """Share of sequential / near / random transitions, overall and per type.

    "same_type" looks only at consecutive requests of the same type (reads
    followed by reads), because interleaved reads and writes hide streams.
    """
    gaps = jump_distance(df)
    cls = classify(gaps, near)
    out = {"all": _shares(cls)}
    for t in ["Read", "Write"]:
        sub = df[df["Type"] == t]
        if len(sub) > 1:
            out[f"{t}_same_type"] = _shares(classify(jump_distance(sub), near))
    out["median_abs_jump_mib"] = float(np.median(np.abs(gaps)) / MIB)
    runs = sequential_runs(gaps)
    out["mean_seq_run"] = float(runs.mean())
    out["max_seq_run"] = int(runs.max())
    return out


def _shares(cls: np.ndarray) -> dict:
    n = len(cls)
    return {k: float((cls == k).sum() / n) for k in ["sequential", "near-sequential", "random"]}


def region_concentration(df: pd.DataFrame, region_bytes: int = MIB) -> pd.DataFrame:
    """Rank address regions by access count -> cumulative share curve.

    Returns columns: region_frac (top x of touched regions), access_frac.
    """
    counts = (df["Offset"] // region_bytes).value_counts().sort_values(ascending=False)
    cum = counts.cumsum() / counts.sum()
    return pd.DataFrame({
        "region_frac": np.arange(1, len(counts) + 1) / len(counts),
        "access_frac": cum.to_numpy(),
    })


def top_share(curve: pd.DataFrame, top: float = 0.1) -> float:
    """Fraction of accesses that land in the hottest `top` share of regions."""
    idx = max(int(np.ceil(top * len(curve))) - 1, 0)
    return float(curve["access_frac"].iloc[idx])


def block_reuse(df: pd.DataFrame, block: int = 4 * KIB) -> dict:
    """Temporal locality: share of requests that touch a 4 KiB block seen earlier,
    plus reuse distances (number of requests since that block was last touched)."""
    last_seen: dict[int, int] = {}
    reused, distances = 0, []
    for i, (off, end) in enumerate(zip(df["Offset"].to_numpy(), df["end"].to_numpy())):
        first, last = off // block, (end - 1) // block
        hit_d = None
        for b in range(first, last + 1):
            if b in last_seen:
                d = i - last_seen[b]
                hit_d = d if hit_d is None else min(hit_d, d)
            last_seen[b] = i
        if hit_d is not None:
            reused += 1
            distances.append(hit_d)
    return {
        "reuse_frac": reused / len(df),
        "reuse_distances": np.asarray(distances),
        "unique_blocks": len(last_seen),
        "footprint_mib": len(last_seen) * block / MIB,
    }
