"""Train/test splits from Prissha's brief (2026-11-10), with leakage guards.

Groups are setup-location pairs, e.g. "S2-L3". A whole group is always on one
side of a split, so overlapping objects can never leak across it.

FINAL (healthy-only models):
  train = S1, S2 locations L1 to L3 (healthy)
  test  = S1-L4, S2-L4 (healthy holdout MH4+PH4) + all S3 (faults)

LR / SVM exploratory folds: 4 folds, fold i holds out S3-Li.
  train = healthy S1, S2 L1 to L3 + the other three S3 locations
  test  = S1-L4, S2-L4 + S3-Li
  Healthy training data is subsampled to match faulty training data (balance).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HEALTHY_TRAIN = ["S1-L1", "S1-L2", "S1-L3", "S2-L1", "S2-L2", "S2-L3"]
HEALTHY_TEST = ["S1-L4", "S2-L4"]
FAULT = ["S3-L1", "S3-L2", "S3-L3", "S3-L4"]


def final_split() -> tuple[list[str], list[str]]:
    return HEALTHY_TRAIN, HEALTHY_TEST + FAULT


def lofo_folds() -> list[tuple[str, list[str], list[str]]]:
    folds = []
    for held in FAULT:
        folds.append((held, HEALTHY_TRAIN + [g for g in FAULT if g != held], HEALTHY_TEST + [held]))
    return folds


def check_split(objs: pd.DataFrame, train_groups, test_groups) -> None:
    """Raise if any group, or any test motor+prop pairing, appears in training."""
    assert not set(train_groups) & set(test_groups), "group in both train and test"
    tr = objs[objs.group.isin(train_groups)]
    te = objs[objs.group.isin(test_groups)]
    pairs_tr = set(zip(tr.motor, tr.prop))
    pairs_te = set(zip(te.motor, te.prop))
    bad = pairs_tr & pairs_te
    assert not bad, f"test motor+prop combo seen in training: {bad}"
    assert not set(tr.object_id) & set(te.object_id)
    for g in ["S1-L4", "S2-L4"]:
        assert g not in train_groups, "L4 healthy holdout must never train"


def balance_healthy(objs: pd.DataFrame, train_groups, seed: int = 0) -> pd.DataFrame:
    """Training objects with healthy subsampled to the faulty count, evenly per healthy group."""
    tr = objs[objs.group.isin(train_groups)]
    h, f = tr[tr.fault == "H"], tr[tr.fault != "H"]
    if len(f) == 0 or len(h) <= len(f):
        return tr
    rng = np.random.default_rng(seed)
    per = np.full(h.group.nunique(), len(f) // h.group.nunique())
    per[: len(f) - per.sum()] += 1
    keep = []
    for n, (g, hg) in zip(per, h.groupby("group")):
        keep.append(hg.iloc[np.sort(rng.choice(len(hg), size=min(n, len(hg)), replace=False))])
    return pd.concat(keep + [f])
