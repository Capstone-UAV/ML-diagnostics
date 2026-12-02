"""Holdout confirmation with all agreed settings in one run (Abhishek 2026-11-18).

Train: healthy S1 + S2, L1 to L3 (10 s objects, 50% overlap), Mahalanobis, mic + accel, all 3 throttles.
Test:  S2-L4 healthy + all S3 faults (main); S1-L4 kept and reported as its own row.
Voting: 20 s test objects (50% overlap), each scored on 3 windows (0-10, 5-15, 10-20 s), majority = median.
Cutoff: 90th percentile of out-of-group training window scores (no test labels).
Baseline row: single 10 s objects, no overlap, no voting, same cutoff rule.

Note: with 50% overlap, neighbouring objects share data, so counts are not independent.
Outputs in out_holdout_final/.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import common as cm
import detect as dt
import splits as sp

OUT = Path(__file__).resolve().parent / "out_holdout_final"
OUT.mkdir(exist_ok=True)
FTYPE = {"S3-L1": "prop", "S3-L2": "prop", "S3-L3": "motor", "S3-L4": "motor"}
Q = 90


def fit_and_threshold(train_df, X):
    tr = train_df[train_df.group.isin(sp.HEALTHY_TRAIN)]
    oog = np.concatenate([dt.Detector("maha").fit(tr[tr.group != g][X].to_numpy())
                          .score(tr[tr.group == g][X].to_numpy()) for g in sp.HEALTHY_TRAIN])
    return dt.Detector("maha").fit(tr[X].to_numpy()), float(np.percentile(oog, Q))


def summarize(o, name, t):
    rows = []
    for label, groups in [("main: S2-L4 + S3", ["S2-L4"] + sp.FAULT), ("S1-L4 alone", ["S1-L4"])]:
        d = o[o.group.isin(groups)]
        y = d.group.isin(sp.FAULT); p = d.pred
        r = dict(version=name, cutoff=round(t, 2), test=label,
                 faults_caught=f"{int((y & p).sum())}/{int(y.sum())}" if y.any() else "",
                 prop_missed=f"{int((~p & d.group.map(FTYPE).eq('prop')).sum())}/{int(d.group.map(FTYPE).eq('prop').sum())}" if y.any() else "",
                 motor_missed=f"{int((~p & d.group.map(FTYPE).eq('motor')).sum())}/{int(d.group.map(FTYPE).eq('motor').sum())}" if y.any() else "",
                 false_alarms=f"{int((~y & p).sum())}/{int((~y).sum())}")
        rows.append(r)
    return rows


def main():
    test_groups = sp.HEALTHY_TEST + sp.FAULT
    rows = []

    # baseline: single 10 s, no overlap
    b = cm.load(10, 0.0); X = cm.cols(b)
    m, t = fit_and_threshold(b, X)
    o = b[b.group.isin(test_groups)].copy()
    o["score"] = m.score(o[X].to_numpy()); o["pred"] = o.score > t
    rows += summarize(o, "baseline: 10 s, no overlap, no vote", t)

    # agreed: train 10 s 50% overlap, test 20 s 50% overlap, 3-window majority vote
    tr10 = cm.load(10, 0.5); X = cm.cols(tr10)
    m, t = fit_and_threshold(tr10, X)
    w = cm.load(20, 0.5, 10)
    w = w[w.group.isin(test_groups) & w.win_start.isin([0, 5, 10])].copy()
    w["score"] = m.score(w[X].to_numpy())
    o = w.groupby("object_id").agg(group=("group", "first"), start_s=("start_s", "first"),
                                   score=("score", "median"), n=("score", "size")).reset_index()
    assert (o.n == 3).all()
    o["pred"] = o.score > t
    o.to_csv(OUT / "objects_vote.csv", index=False, float_format="%.3f")
    rows += summarize(o, "agreed: 20 s, 50% overlap, majority vote", t)

    r = pd.DataFrame(rows)
    r.to_csv(OUT / "summary.csv", index=False)
    print(r.to_string(index=False))
    print("\nS1-L4 false alarm starts (s):", o[(o.group == "S1-L4") & o.pred].start_s.round(0).tolist())


if __name__ == "__main__":
    main()
