"""Unit tests against the textbook example (Silberschatz, Operating System Concepts):
queue = 98, 183, 37, 122, 14, 124, 65, 67 ; head = 53.
Sizes are 0 so the head lands exactly on each cylinder, as in the textbook.
Run:  python -m pytest -q   (from the project root)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from schedulers import fcfs, look, simulate, sstf  # noqa: E402
from locality import classify, jump_distance, sequential_runs  # noqa: E402
import pandas as pd  # noqa: E402

Q = [98, 183, 37, 122, 14, 124, 65, 67]
Z = [0] * len(Q)
HEAD = 53


def test_fcfs_textbook():
    assert fcfs(Q, Z, HEAD).distance == 640


def test_sstf_textbook():
    r = sstf(Q, Z, HEAD)
    assert r.distance == 236
    assert [Q[k] for k in r.order] == [65, 67, 37, 14, 98, 122, 124, 183]


def test_look_down_then_up():
    # 53 -> 37 -> 14, reverse -> 65 ... 183 : 39 + 169 = 208
    assert look(Q, Z, HEAD, "down").distance == 208


def test_look_up_then_down():
    # 53 -> 65 ... 183, then reverse -> 37 -> 14 : 130 + 169 = 299
    r = look(Q, Z, HEAD, "up")
    assert r.distance == 299
    assert [Q[k] for k in r.order] == [65, 67, 98, 122, 124, 183, 37, 14]


def test_sequential_stream_costs_zero():
    offs = np.array([0, 4096, 8192, 12288])
    sizes = np.full(4, 4096)
    res = simulate(offs, sizes, queue_depth=4)
    for alg in res.values():
        assert alg["total_distance"] == 0


def test_every_request_served_once():
    rng = np.random.default_rng(0)
    offs = rng.integers(0, 10**9, 37)
    sizes = np.full(37, 4096)
    for fn in (fcfs, sstf, look):
        r = fn(offs.tolist(), sizes.tolist(), 0)
        assert sorted(r.order) == list(range(37))


def test_reordering_never_worse_than_fcfs_on_textbook():
    assert sstf(Q, Z, HEAD).distance <= fcfs(Q, Z, HEAD).distance
    assert look(Q, Z, HEAD).distance <= fcfs(Q, Z, HEAD).distance


def test_locality_classification():
    df = pd.DataFrame({"Offset": [0, 4096, 8192 + 1000, 10**9],
                       "end": [4096, 8192, 8192 + 1000 + 4096, 10**9 + 4096]})
    gaps = jump_distance(df)
    assert list(gaps) == [0, 1000, 10**9 - (8192 + 1000 + 4096)]
    assert list(classify(gaps)) == ["sequential", "near-sequential", "random"]
    assert list(sequential_runs(gaps)) == [2, 1, 1]


def test_overlap_batches():
    from schedulers import overlap_batches
    # t (s) and latency (ms): req0 busy until 0.010; req1 arrives at 0.005 -> joins;
    # req2 arrives at 0.050 (idle) -> new batch; cap respected.
    t = [0.0, 0.005, 0.050, 0.051, 0.052]
    lat = [10, 10, 10, 10, 10]
    assert overlap_batches(t, lat, cap=16) == [(0, 2), (2, 5)]
    assert overlap_batches(t, lat, cap=2) == [(0, 2), (2, 4), (4, 5)]
