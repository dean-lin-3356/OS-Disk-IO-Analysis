"""Simplified disk-scheduling simulators: FCFS, SSTF, LOOK.

Model (deliberately simple, stated in the report):
- The "head" is a position on the volume's LOGICAL address space (bytes).
- Cost of serving a request = |head - request.offset|. After service the
  head rests at request.offset + request.size (so a perfectly sequential
  request costs 0).
- Queue model ("overlap" mode, used for the report): a request joins the
  current queue only if it ARRIVED BEFORE some request already in that queue
  had COMPLETED (arrival + ResponseTime from the trace), i.e. the requests were
  really outstanding at the same time. The queue is capped at `queue_depth`.
  Requests that arrive when nothing is outstanding form a queue of one, which
  no scheduler can reorder.
- "fixed" mode just cuts the stream into consecutive groups of `queue_depth`
  (used by the unit tests and as a sensitivity check).
- Queues are served in arrival order and the head position carries over.
This measures how much REORDERING could shorten logical movement for a given
access pattern. It is not a physical seek-time model.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Result:
    order: list[int]          # indices into the batch, in service order
    distance: int             # total logical movement for this batch
    head_end: int             # head position after the batch


def fcfs(offsets, sizes, head) -> Result:
    order = list(range(len(offsets)))
    return _run(order, offsets, sizes, head)


def sstf(offsets, sizes, head) -> Result:
    pending = list(range(len(offsets)))
    order, pos = [], head
    while pending:
        # tie -> earlier arrival (stable, deterministic)
        j = min(pending, key=lambda k: (abs(offsets[k] - pos), k))
        order.append(j)
        pending.remove(j)
        pos = offsets[j] + sizes[j]
    return _run(order, offsets, sizes, head)


def look(offsets, sizes, head, direction: str = "up") -> Result:
    """Elevator without running to the disk edge: sweep in `direction`
    serving everything on the way, then reverse to the farthest request."""
    idx = list(range(len(offsets)))
    up = sorted([k for k in idx if offsets[k] >= head], key=lambda k: (offsets[k], k))
    down = sorted([k for k in idx if offsets[k] < head], key=lambda k: (-offsets[k], k))
    order = up + down if direction == "up" else down + up
    return _run(order, offsets, sizes, head)


def _run(order, offsets, sizes, head) -> Result:
    pos, dist = head, 0
    for k in order:
        dist += abs(int(offsets[k]) - int(pos))
        pos = offsets[k] + sizes[k]
    return Result(order=order, distance=int(dist), head_end=int(pos))


ALGORITHMS = {"FCFS": fcfs, "SSTF": sstf, "LOOK": look}


def overlap_batches(t_sec, latency_ms, cap: int) -> list[tuple[int, int]]:
    """Group consecutive requests that were outstanding at the same time.

    Returns (start, stop) index pairs. Request j joins the open batch if it
    arrived before the latest completion time seen in that batch, and the
    batch has fewer than `cap` requests.
    """
    t = np.asarray(t_sec, dtype=float)
    done = t + np.asarray(latency_ms, dtype=float) / 1000.0
    batches, start, busy_until = [], 0, done[0]
    for j in range(1, len(t)):
        if t[j] < busy_until and j - start < cap:
            busy_until = max(busy_until, done[j])
        else:
            batches.append((start, j))
            start, busy_until = j, done[j]
    batches.append((start, len(t)))
    return batches


def fixed_batches(n: int, cap: int) -> list[tuple[int, int]]:
    return [(s, min(s + cap, n)) for s in range(0, n, cap)]


def simulate(offsets: np.ndarray, sizes: np.ndarray, queue_depth: int,
             batches: list[tuple[int, int]] | None = None) -> dict:
    """Run all algorithms over the whole stream.

    `batches` gives the queues as (start, stop) index pairs; by default the
    stream is cut into fixed groups of `queue_depth`.
    Returns per-algorithm: total distance, mean distance per request, and a
    fairness measure - how many positions each request was pushed back
    relative to arrival order (max and 95th percentile).
    """
    offsets = np.asarray(offsets, dtype=np.int64)
    sizes = np.asarray(sizes, dtype=np.int64)
    n = len(offsets)
    if batches is None:
        batches = fixed_batches(n, queue_depth)
    out = {}
    for name, fn in ALGORITHMS.items():
        head = int(offsets[0])
        total, delays = 0, []
        last_dir = "up"
        for s, e in batches:
            o, z = offsets[s:e].tolist(), sizes[s:e].tolist()
            if name == "LOOK":
                r = fn(o, z, head, last_dir)
                # keep sweeping in the direction we ended in
                if len(r.order) > 1:
                    last_dir = "up" if o[r.order[-1]] >= o[r.order[-2]] else "down"
            else:
                r = fn(o, z, head)
            total += r.distance
            head = r.head_end
            if e - s > 1:
                delays.extend(pos - k for pos, k in enumerate(r.order))
        d = np.asarray(delays) if delays else np.zeros(1)
        out[name] = {
            "total_distance": int(total),
            "mean_distance_per_req": total / n,
            "max_pushback": int(d.max()),
            "p95_pushback": float(np.percentile(d, 95)),
        }
    return out
