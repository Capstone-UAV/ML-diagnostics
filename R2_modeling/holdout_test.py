"""Final holdout test of the chosen model (Abhishek 2026-11-18).

Model: Mahalanobis (PCA 95% + Ledoit-Wolf), gain-invariant features, all 3 conditions, mic + accel,
10 s objects, no overlap. Fitted ONCE on all healthy training data: S1 and S2, locations L1 to L3.
Test set ONLY: L4 healthy holdouts (S1-L4, S2-L4) and every Setup 3 fault group.
No training object is in the evaluation.

Thresholds come from training data only (no test labels): each training group is scored by a model
fitted without it (out-of-group, OOG), and the threshold is a percentile of those scores
(80th = catch faults, 90th = reference, 95th = avoid false alarms).

Outputs in out_holdout/:
  confusion.csv           TP/FN/FP/TN per threshold, test set with and without S1-L4
  missed_by_fault_type.csv missed fault objects per fault type and per fault group
  false_alarms_by_file.csv false alarms per healthy test group with its C1/C2/C3 run files
  errors_objects.csv       every misclassified test object
  scores.png               score of every test object along the run
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as cm
import detect as dt
import splits as sp

OUT = Path(__file__).resolve().parent / "out_holdout"
OUT.mkdir(exist_ok=True)
HW = {"S1-L4": "MH4+PH4", "S2-L4": "MH4+PH4",
      "S3-L1": "MH3+PF1", "S3-L2": "MH1+PF2", "S3-L3": "MF1+PH3", "S3-L4": "MF2+PH4"}
FTYPE = {"S3-L1": "prop", "S3-L2": "prop", "S3-L3": "motor (bearing)", "S3-L4": "motor (bearing)"}
PCTS = {"catch faults (OOG 80th)": 80, "reference (OOG 90th)": 90, "avoid false alarms (OOG 95th)": 95}


def counts(d, t):
    y, p = d.y.to_numpy() == 1, d.score.to_numpy() > t
    tp, fn, fp, tn = int((y & p).sum()), int((y & ~p).sum()), int((~y & p).sum()), int((~y & ~p).sum())
    return dict(TP=tp, FN=fn, FP=fp, TN=tn, recall=tp / (tp + fn), false_alarm=fp / (fp + tn) if fp + tn else np.nan,
                precision=tp / (tp + fp) if tp + fp else np.nan)


def main():
    df = cm.load(10, 0.0)
    X = cm.cols(df)
    tr, te = dt.scores_oog_and_test(df, X, "maha")   # te scored by the model fitted on ALL training groups
    assert set(tr.group) == set(sp.HEALTHY_TRAIN)
    assert set(te.group) == set(sp.HEALTHY_TEST + sp.FAULT)
    te = te.copy()
    te["y"] = (te.fault != "H").astype(int)
    te["hardware"] = te.group.map(HW)
    te["fault_type"] = te.group.map(FTYPE).fillna("healthy")
    te["n_in_run"] = te.groupby("group").k.transform("max") + 1
    thr = {name: float(np.percentile(tr.score, q)) for name, q in PCTS.items()}

    rows, miss, fa, err = [], [], [], []
    for name, t in thr.items():
        for label, d in [("S2-L4 + S3 (main)", te[te.group != "S1-L4"]), ("S1-L4 + S2-L4 + S3", te)]:
            rows.append(dict(threshold_name=name, threshold=t, test_set=label, **counts(d, t)))
        f = te[te.y == 1]
        for (ft, g), d in f.groupby(["fault_type", "group"]):
            miss.append(dict(threshold_name=name, fault_type=ft, group=g, hardware=HW[g], n=len(d),
                             missed=int((d.score <= t).sum())))
        h = te[te.y == 0]
        for g, d in h.groupby("group"):
            fa.append(dict(threshold_name=name, group=g, hardware=HW[g], file_C1=d.file_C1.iloc[0],
                           file_C2=d.file_C2.iloc[0], file_C3=d.file_C3.iloc[0], n=len(d),
                           false_alarms=int((d.score > t).sum()),
                           false_alarm_starts_s=" ".join(f"{s:.0f}" for s in d[d.score > t].start_s)))
        w = te[((te.y == 1) & (te.score <= t)) | ((te.y == 0) & (te.score > t))].copy()
        w["threshold_name"], w["threshold"] = name, t
        w["error"] = np.where(w.y == 1, "missed fault", "false alarm")
        err.append(w)

    pd.DataFrame(rows).to_csv(OUT / "confusion.csv", index=False, float_format="%.3f")
    m = pd.DataFrame(miss)
    m.to_csv(OUT / "missed_by_fault_type.csv", index=False)
    pd.DataFrame(fa).to_csv(OUT / "false_alarms_by_file.csv", index=False)
    cols = ["threshold_name", "threshold", "error", "object_id", "group", "hardware", "fault_type", "k", "start_s",
            "score", "file_C1", "file_C2", "file_C3"]
    pd.concat(err)[cols].sort_values(["threshold_name", "error", "group", "k"]) \
        .to_csv(OUT / "errors_objects.csv", index=False, float_format="%.2f")
    te[["object_id", "group", "hardware", "fault_type", "k", "start_s", "score", "file_C1", "file_C2", "file_C3"]] \
        .to_csv(OUT / "test_scores.csv", index=False, float_format="%.3f")
    pd.Series(thr).to_csv(OUT / "thresholds.csv", header=["threshold"], float_format="%.3f")

    order = sp.HEALTHY_TEST + sp.FAULT
    fig, axs = plt.subplots(2, 3, figsize=(16, 7.5), sharey=True)
    for ax, g in zip(axs.ravel(), order):
        d = te[te.group == g].sort_values("k")
        ax.plot(d.start_s, d.score, "o-", color="#c0392b" if d.y.iloc[0] else "#2e7d32")
        for (name, t), ls in zip(thr.items(), [":", "--", "-."]):
            ax.axhline(t, color="k", ls=ls, lw=1, label=name)
        ax.set_title(f"{g} {HW[g]} ({FTYPE.get(g, 'healthy')})", fontsize=10)
        ax.set_xlabel("object start, s")
    axs[0, 0].set_ylabel("Mahalanobis score"); axs[1, 0].set_ylabel("Mahalanobis score")
    axs[0, 0].legend(fontsize=8)
    fig.suptitle("Holdout test: model fitted on all S1+S2 L1-L3 healthy; green healthy, red fault", y=1.0)
    fig.tight_layout(); fig.savefig(OUT / "scores.png", dpi=110); plt.close(fig)

    print(pd.Series(thr).round(2).to_string(), "\n")
    print(pd.DataFrame(rows).round(3).to_string(index=False), "\n")
    print(m.pivot_table(index=["fault_type", "group", "hardware", "n"], columns="threshold_name",
                        values="missed").to_string(), "\n")
    print(pd.DataFrame(fa).drop(columns="false_alarm_starts_s").to_string(index=False), "\n")
    print(pd.DataFrame(fa)[["threshold_name", "group", "false_alarm_starts_s"]].to_string(index=False))


if __name__ == "__main__":
    main()
