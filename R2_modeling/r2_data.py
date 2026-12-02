"""Loading and analysis-only trimming for the r2 release (Setups 1 to 3).

Raw files are never modified. Each run's own sensors are chosen from the
manifest (mic_column, accel_columns), never from folder names.

Trimming (confirmed by Abhishek 2026-11-10, analysis only):
  1. crop mic and accel to the manifest common interval
  2. cap the run at its nominal duration (180 s healthy, 90 s fault),
     which removes the Setup 2 motor-off tail
  3. drop the first SPINUP_S seconds (motor spin-up)
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = (HERE / ".." / ".." / "DATA" / "2026-11-18_r3" /
                "drone-acoustic-recordings_2026-11-18_r3_setups1-3-5").resolve()
ROOT = Path(os.environ.get("R2_ROOT", DEFAULT_ROOT))
CACHE = HERE / "cache"

MIC_FS = 5000.0
ACC_FS = 2000.0
SPINUP_S = 1.0
N_BLADES = 3
CONDITIONS = ["C1", "C2", "C3"]
GAP_RUNS = {"HTrain017", "PTest005", "MTest001", "MTest005", "HTest013", "HTrain027"}


def manifest(setups=(1, 2, 3)) -> pd.DataFrame:
    m = pd.read_csv(ROOT / "manifest.csv")
    m = m[m["setup"].isin(setups)].reset_index(drop=True)  # S1 to S3 identical to r2
    m["group"] = "S" + m["setup"].astype(str) + "-" + m["location"]
    m["fault"] = m["class"].map({"Healthy": "H", "Prop fault": "PF", "Motor fault": "MF"})
    m["gap_run"] = m["file_id"].isin(GAP_RUNS)
    return m


def _read(folder: Path, kind: str, cols: list[str]) -> tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(folder / f"{kind}.csv", usecols=["time_s", *cols],
                     dtype={c: np.float32 for c in cols} | {"time_s": np.float64})
    return df["time_s"].to_numpy(), df[cols].to_numpy(np.float32)


def load_raw(row) -> dict:
    """Own-arm mic and accel x/y/z, full length, cached as npz."""
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f"{row.file_id}.npz"
    if f.exists():
        d = np.load(f)
        return {k: d[k] for k in d.files}
    folder = ROOT / row.folder
    mt, mic = _read(folder, "mic", [row.mic_column])
    acols = row.accel_columns.split(";")
    at, acc = _read(folder, "accel", acols)
    d = {"mic_t": mt, "mic": mic[:, 0], "acc_t": at, "acc": acc}
    np.savez(f, **d)
    return d


@dataclass
class Run:
    file_id: str
    group: str
    condition: str
    fault: str
    t0: float      # usable start, session time
    t1: float      # usable end, session time
    mic: np.ndarray   # (n,) raw ADC counts, own mic, usable interval
    acc: np.ndarray   # (n, 3) raw ADC counts x,y,z, usable interval
    mic_t0: float = 0.0  # session time of first mic sample kept
    acc_t0: float = 0.0  # session time of first accel sample kept

    @property
    def duration(self) -> float:
        return self.t1 - self.t0


def usable_interval(row) -> tuple[float, float]:
    t0 = row.common_start_time_s
    t1 = min(row.common_end_time_s, t0 + float(row.duration_s))
    return t0 + SPINUP_S, t1


def load_run(row) -> Run:
    d = load_raw(row)
    t0, t1 = usable_interval(row)
    # sample index from each board's own time stamps (nominal-rate grid)
    mi0 = int(np.searchsorted(d["mic_t"], t0)); mi1 = int(np.searchsorted(d["mic_t"], t1))
    ai0 = int(np.searchsorted(d["acc_t"], t0)); ai1 = int(np.searchsorted(d["acc_t"], t1))
    return Run(row.file_id, row.group, row.condition, row.fault, t0, t1,
               d["mic"][mi0:mi1], d["acc"][ai0:ai1],
               float(d["mic_t"][mi0]), float(d["acc_t"][ai0]))


def load_all(m: pd.DataFrame | None = None) -> dict[str, Run]:
    m = manifest() if m is None else m
    return {r.file_id: load_run(r) for r in m.itertuples()}
