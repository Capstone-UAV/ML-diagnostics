"""Confusion matrix + precision/recall table for the chosen model (Mahalanobis, L = 10 s, no window).

Healthy = S2-L4 holdout + every healthy training group scored by a model fitted without it (pooled).
Faulty  = all Setup 3 objects. S1-L4 (HTest003 drift) is reported separately, not in the matrix.
Thresholds are set on the pooled healthy scores (5% and 10% false alarm).
Writes out_why/confusion.csv, out_why/confusion_per_group.csv, out_why/confusion.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as cm
import detect as dt

OUT = Path(__file__).resolve().parent / "out_why"
MODEL, L = "maha", 10

df = cm.load(L, 0.0)
tr, te = dt.scores_oog_and_test(df, cm.cols(df), MODEL)
mtr = tr.groupby("object_id").agg(score=("score", "mean"), group=("group", "first"))
mte = te.groupby("object_id").agg(score=("score", "mean"), group=("group", "first"), fault=("fault", "first"))
h = pd.concat([mtr, mte[mte.group == "S2-L4"][["score", "group"]]]).assign(y=0)
f = mte[mte.fault != "H"][["score", "group"]].assign(y=1)
s1l4 = mte[mte.group == "S1-L4"]
print("AUC pooled check:", round(cm.auc(pd.concat([h, f]).y, pd.concat([h, f]).score), 3))

rows, grp_rows, mats = [], [], {}
for fa in [0.05, 0.10]:
    thr = np.quantile(h.score, 1 - fa)
    tp = int((f.score > thr).sum()); fn = len(f) - tp
    fp = int((h.score > thr).sum()); tn = len(h) - fp
    rec = tp / len(f); prec = tp / (tp + fp) if tp + fp else np.nan
    spec = tn / len(h)
    rows.append(dict(target_false_alarm=fa, threshold=thr, TP=tp, FN=fn, FP=fp, TN=tn,
                     recall=rec, precision=prec, specificity=spec,
                     f1=2 * prec * rec / (prec + rec), accuracy=(tp + tn) / (len(h) + len(f)),
                     S1L4_false_alarm=float((s1l4.score > thr).mean())))
    mats[fa] = np.array([[tn, fp], [fn, tp]])
    for grp, d in pd.concat([h, f, s1l4.assign(y=0)]).groupby("group"):
        grp_rows.append(dict(target_false_alarm=fa, group=grp, truth="fault" if d.y.iloc[0] else "healthy",
                             n=len(d), called_fault=int((d.score > thr).sum()),
                             pct_called_fault=float((d.score > thr).mean())))

t = pd.DataFrame(rows); t.to_csv(OUT / "confusion.csv", index=False, float_format="%.3f")
g = pd.DataFrame(grp_rows); g.to_csv(OUT / "confusion_per_group.csv", index=False, float_format="%.3f")
print(t.round(3).to_string()); print(g.round(2).to_string())

fig = plt.figure(figsize=(12, 14))
gs_ = fig.add_gridspec(4, 2, height_ratios=[3.0, 1.1, 3.6, 2.0], hspace=0.5, wspace=0.35)
for k, ((fa, m), r) in enumerate(zip(mats.items(), rows)):
    ax = fig.add_subplot(gs_[0, k])
    ax.imshow(m, cmap="Blues", vmin=0, vmax=m.max() * 1.3)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{['TN','FP','FN','TP'][2*i+j]}\n{m[i, j]}", ha="center", va="center", fontsize=16)
    ax.set_xticks([0, 1], ["predicted\nhealthy", "predicted\nfault"])
    ax.set_yticks([0, 1], ["true\nhealthy", "true\nfault"])
    ax.set_title(f"Threshold at {fa:.0%} false alarm\nrecall {r['recall']:.2f}, precision {r['precision']:.2f}",
                 fontsize=12)

# precision / recall table
ax = fig.add_subplot(gs_[1, :]); ax.axis("off")
cols = ["Threshold", "TP", "FN", "FP", "TN", "Recall", "Precision", "F1", "Specificity"]
cell = [[f"{r['target_false_alarm']:.0%} false alarm", r["TP"], r["FN"], r["FP"], r["TN"],
         f"{r['recall']:.2f}", f"{r['precision']:.2f}", f"{r['f1']:.2f}", f"{r['specificity']:.2f}"] for r in rows]
tb = ax.table(cellText=cell, colLabels=cols, loc="center", cellLoc="center",
              colWidths=[0.2] + [0.1] * 8)
tb.auto_set_font_size(False); tb.set_fontsize(11); tb.scale(1, 1.8)
for j in range(len(cols)):
    tb[0, j].set_facecolor("#dbe6f3"); tb[0, j].set_text_props(weight="bold")
ax.set_title("Precision and recall", fontsize=12, loc="left")

# per-group share called fault
ax = fig.add_subplot(gs_[2, :])
order = ["S1-L1", "S1-L2", "S1-L3", "S2-L1", "S2-L2", "S2-L3", "S2-L4", "S1-L4", "S3-L1", "S3-L2", "S3-L3", "S3-L4"]
names = {"S3-L1": "S3-L1 (PF1)", "S3-L2": "S3-L2 (PF2)", "S3-L3": "S3-L3 (MF1)", "S3-L4": "S3-L4 (MF2)",
         "S2-L4": "S2-L4 (holdout)", "S1-L4": "S1-L4 (holdout*)"}
x = np.arange(len(order)); w = 0.38
for k, (fa, c) in enumerate([(0.05, "#9ecae1"), (0.10, "#3182bd")]):
    d = g[g.target_false_alarm == fa].set_index("group").loc[order]
    b = ax.bar(x + (k - 0.5) * w, d.pct_called_fault * 100, w, color=c, label=f"threshold {fa:.0%} false alarm")
    for xi, v in zip(x, d.pct_called_fault * 100):
        ax.text(xi + (k - 0.5) * w, v + 1.5, f"{v:.0f}", ha="center", fontsize=8)
ax.axvspan(-0.6, 7.5, color="green", alpha=0.05); ax.axvspan(7.5, 11.6, color="red", alpha=0.05)
ax.text(3.5, 108, "healthy (should be 0%)", ha="center", fontsize=10, color="darkgreen")
ax.text(9.5, 108, "faults (should be 100%)", ha="center", fontsize=10, color="darkred")
ax.set_xticks(x, [names.get(o, o) for o in order], rotation=30, ha="right", fontsize=9)
ax.set_ylim(0, 118); ax.set_xlim(-0.6, 11.6); ax.set_ylabel("% of objects called Fault")
ax.legend(loc="upper left", bbox_to_anchor=(0, 0.93), fontsize=9)
ax.set_title("Share of objects called Fault, per group", fontsize=12, loc="left")

# notes
ax = fig.add_subplot(gs_[3, :]); ax.axis("off")
notes = (
    "How to read this\n"
    "  \u2022 Each object is 10 s of one location, all three conditions (C1, C2, C3), mic + accel.\n"
    "  \u2022 Healthy = S2-L4 holdout (17) + every healthy training group scored by a model that never saw it (102). Fault = all of Setup 3 (32).\n"
    "  \u2022 At 10% false alarm the model catches 25 of 32 fault objects; both motor faults are caught 100%.\n"
    "  \u2022 At 5% false alarm it misses most faults: one healthy pairing (S2-L3, MH2+PH3) scores as high as the faults and sets the threshold.\n"
    "  \u2022 10 of the 12 false alarms at 10% come from S2-L3, which supports recording more healthy motor + prop pairings.\n"
    "  \u2022 *S1-L4 is shown but kept out of the matrix: its C3 run (HTest003) drifts from 7074 to 5457 RPM, likely battery sag.\n"
    "  \u2022 Precision depends on the healthy to fault mix (here about 4 to 1); recall and false alarm rate do not."
)
ax.text(0, 1, notes, va="top", ha="left", fontsize=10, linespacing=1.6)

fig.suptitle("Mahalanobis detector, 10 s objects: confusion matrix and per-group detection", fontsize=14, y=0.93)
fig.savefig(OUT / "confusion.png", dpi=130, bbox_inches="tight"); plt.close(fig)
