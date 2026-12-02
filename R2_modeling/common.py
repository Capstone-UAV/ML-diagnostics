"""Shared helpers for S3 to S7: feature tables, column sets, metrics.

Default feature set (Abhishek 2026-11-10): gain-invariant handcrafted features
(no *_abs columns). Shaft rate (f0_hz) is also left out by default: it is set
by throttle and battery voltage, not by fault, and the fault runs were recorded
on a different battery state (MTest003 after a swap).

HTest003 (S1-L4 C3) has a large RPM drift, so every S1-L4 object is reported
separately. MAIN_TEST = S2-L4 healthy + all S3.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
DATA = HERE / "out_data"
FLAGGED_GROUP = "S1-L4"
MAIN_TEST = ["S2-L4", "S3-L1", "S3-L2", "S3-L3", "S3-L4"]


def load(L, ov, W=None) -> pd.DataFrame:
    W = L if W is None else W
    return pd.read_pickle(DATA / f"feat_L{L}_o{ov:g}_W{W}.pkl")


def cols(df: pd.DataFrame, sensors=("mic", "ax", "ay", "az"), conds=("C1", "C2", "C3"),
         gain_inv=True, with_f0=False, spectra=False) -> list[str]:
    if spectra:
        return [c for c in df.columns if c.startswith("os_") and c.split("_")[1] in conds
                and c.split("_")[2] in sensors]
    out = []
    for c in df.columns:
        p = c.split("_")
        if p[0] not in conds or p[1] not in sensors:
            continue
        if gain_inv and c.endswith("_abs"):
            continue
        if not with_f0 and c.endswith("f0_hz"):
            continue
        out.append(c)
    return out


def y_fault(df) -> np.ndarray:
    return (df.fault != "H").to_numpy().astype(int)


def auc(y, s) -> float:
    return roc_auc_score(y, s) if len(set(y)) == 2 else np.nan


def bootstrap_auc(y, s, groups, n=1000, seed=0) -> tuple[float, float]:
    """95% CI of AUC, resampling objects within each group (stratified by group)."""
    rng = np.random.default_rng(seed)
    y, s, groups = np.asarray(y), np.asarray(s), np.asarray(groups)
    idx_by_g = [np.where(groups == g)[0] for g in np.unique(groups)]
    vals = []
    for _ in range(n):
        idx = np.concatenate([rng.choice(ix, len(ix)) for ix in idx_by_g])
        vals.append(auc(y[idx], s[idx]))
    return tuple(np.nanpercentile(vals, [2.5, 97.5]))


def detection_table(df: pd.DataFrame, pred: np.ndarray) -> pd.Series:
    """Fraction flagged faulty per test group (healthy groups: false alarm rate)."""
    return pd.Series(pred, index=df.index).groupby(df.group).mean()
