"""Input objects and inner windows.

Input object (Prissha, 2026-11-10): one location (group = setup + location),
one time slice [s, s + L) taken at the same offset s in each of the C1, C2, C3
runs, with the mic and accel of each run cut over the same session-time slice.

Offsets are measured from each run's usable start (after the 1 s spin-up trim).
C1, C2, C3 were recorded one after another, so "same offset" means the k-th
slice of each run, not simultaneous time.

Within one run, the mic slice and the accel slice cover the same session time
([t0 + s, t0 + s + L)), indexed on each board's own nominal-rate grid. Boards
share no clock, so alignment is approximate (README r2: ms-level, no bound).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import r2_data as rd


def build_objects(m: pd.DataFrame, runs: dict, L: float, overlap: float = 0.0) -> pd.DataFrame:
    """One row per input object. overlap in [0, 1): 0 = back-to-back, 0.5 = half overlap."""
    step = L * (1.0 - overlap)
    rows = []
    for g, gm in m.groupby("group"):
        by_c = {r.condition: r for r in gm.itertuples()}
        assert sorted(by_c) == rd.CONDITIONS, (g, sorted(by_c))
        dur = min(runs[r.file_id].duration for r in by_c.values())
        n = int(np.floor((dur - L) / step + 1e-9)) + 1 if dur >= L else 0
        r0 = next(iter(by_c.values()))
        for k in range(n):
            rows.append(dict(
                object_id=f"{g}_L{L:g}_o{overlap:g}_{k:03d}", group=g, setup=r0.setup,
                location=r0.location, arm=r0.arm, fault=r0.fault, k=k, start_s=k * step, L=L,
                motor=r0.motor, prop=r0.prop,
                gap_run=any(r.gap_run for r in by_c.values()),
                **{f"file_{c}": by_c[c].file_id for c in rd.CONDITIONS}))
    return pd.DataFrame(rows)


def slice_run(run: rd.Run, start_s: float, L: float) -> tuple[np.ndarray, np.ndarray]:
    """Mic (n,) and accel (n, 3) for [start_s, start_s + L) after the run's usable start."""
    mi0 = int(round(start_s * rd.MIC_FS)); mi1 = mi0 + int(round(L * rd.MIC_FS))
    ai0 = int(round(start_s * rd.ACC_FS)); ai1 = ai0 + int(round(L * rd.ACC_FS))
    mic, acc = run.mic[mi0:mi1], run.acc[ai0:ai1]
    assert len(mic) == mi1 - mi0 and len(acc) == ai1 - ai0, (run.file_id, start_s, L)
    return mic, acc


def object_data(obj, runs: dict) -> dict:
    """{condition: (mic, acc)} for one object row."""
    return {c: slice_run(runs[getattr(obj, f"file_{c}")], obj.start_s, obj.L) for c in rd.CONDITIONS}


def windows(L: float, W: float, step: float) -> list[tuple[float, float]]:
    """Inner sliding windows (start, length) inside an object of length L, offsets relative to the object."""
    if W >= L:
        return [(0.0, L)]
    n = int(np.floor((L - W) / step + 1e-9)) + 1
    return [(i * step, W) for i in range(n)]
