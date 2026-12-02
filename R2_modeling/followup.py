"""Answers to Prissha's follow-up questions (2026-11-15) on the chosen model.

Model throughout: Mahalanobis (PCA 95% + Ledoit-Wolf), gain-invariant features, all 3 conditions,
mic + accel, fitted on healthy S1/S2 L1 to L3. Same model as REPORT.md and confusion.py.

Healthy pool used for evaluation = S2-L4 holdout + each training group scored by a model fitted
without it (out-of-group, "OOG"). S1-L4 (HTest003 RPM drift) is reported separately.

Q1  Two operating points chosen from OOG training healthy scores only (no test labels):
      fault-catching (prefer false positives)  = 80th percentile  (20% false-alarm target)
      reference                                 = 90th percentile
      alarm-averse   (prefer false negatives)  = 98th percentile  (2% false-alarm target)
    plus cost-optimal thresholds (missed fault cost 5x a false alarm, and the reverse),
    which are tuned on the evaluation labels and so are optimistic.
Q2/Q6  Every misclassified object listed with hardware, position in run and score margin.
    Per-condition sub-models (C1 only, C2 only, C3 only) show which throttle flags each group.
Q3  Object counts per group, and score / detection by position in the run (first, middle, last)
    for test and training objects, with shaft rate and mic level per position.
Q4  Voting: 20 s objects scored by the same 10 s model at 0-10, 5-15, 10-20 s (3 passes), and
    30 s objects at 0-10 ... 20-30 s (5 passes). any-faulty = max window score > t,
    majority = median window score > t, mean = mean window score > t. Window threshold t from
    OOG healthy 10 s scores. Precision-recall curves sweep t.

Outputs in out_followup/.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, average_precision_score

import common as cm
import detect as dt
import splits as sp

OUT = Path(__file__).resolve().parent / "out_followup"
OUT.mkdir(exist_ok=True)
KIND = "maha"
HW = {"S1-L1": "MH1+PH1", "S1-L2": "MH3+PH3", "S1-L3": "MH2+PH2", "S1-L4": "MH4+PH4",
      "S2-L1": "MH3+PH1", "S2-L2": "MH1+PH2", "S2-L3": "MH2+PH3", "S2-L4": "MH4+PH4",
      "S3-L1": "MH3+PF1", "S3-L2": "MH1+PF2", "S3-L3": "MF1+PH3", "S3-L4": "MF2+PH4"}
FTYPE = {"S3-L1": "prop", "S3-L2": "prop", "S3-L3": "motor (bearing)", "S3-L4": "motor (bearing)"}


def base_scores(L=10, ov=0.0, X=None):
    """Object scores: OOG for training groups, full model for test groups. One row per object."""
    df = cm.load(L, ov)
    X = X or cm.cols(df)
    tr, te = dt.scores_oog_and_test(df, X, KIND)
    s = pd.concat([tr, te])
    keep = ["object_id", "group", "fault", "k", "start_s", "motor", "prop", "arm", "score",
            "file_C1", "file_C2", "file_C3"] + [f"{c}_mic_f0_hz" for c in ("C1", "C2", "C3")] + \
           [f"{c}_mic_rms_abs" for c in ("C1", "C2", "C3")] + [f"{c}_az_rms_abs" for c in ("C1", "C2", "C3")]
    s = s[keep].copy()
    s["split"] = np.where(s.group.isin(sp.HEALTHY_TRAIN), "train (OOG)", "test")
    s["y"] = (s.fault != "H").astype(int)
    s["in_eval"] = s.group.isin(sp.HEALTHY_TRAIN + ["S2-L4"] + sp.FAULT)  # S1-L4 apart
    return df, s


def cm_counts(y, pred):
    tp = int(((y == 1) & pred).sum()); fn = int(((y == 1) & ~pred).sum())
    fp = int(((y == 0) & pred).sum()); tn = int(((y == 0) & ~pred).sum())
    rec = tp / (tp + fn) if tp + fn else np.nan
    prec = tp / (tp + fp) if tp + fp else np.nan
    return dict(TP=tp, FN=fn, FP=fp, TN=tn, recall=rec, precision=prec,
                false_alarm=fp / (fp + tn) if fp + tn else np.nan,
                f1=2 * prec * rec / (prec + rec) if prec and rec else np.nan)


def draw_cm(ax, r, title):
    m = np.array([[r["TN"], r["FP"]], [r["FN"], r["TP"]]])
    ax.imshow(m, cmap="Blues", vmin=0, vmax=max(m.max() * 1.3, 1))
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{['TN', 'FP', 'FN', 'TP'][2 * i + j]}\n{m[i, j]}", ha="center", va="center", fontsize=13)
    ax.set_xticks([0, 1], ["pred\nhealthy", "pred\nfault"]); ax.set_yticks([0, 1], ["true\nhealthy", "true\nfault"])
    ax.set_title(f"{title}\nrecall {r['recall']:.2f}  precision {r['precision']:.2f}  FA {r['false_alarm']:.2f}",
                 fontsize=10)


# ---------------------------------------------------------------- Q1 operating points
def q1(s):
    ev = s[s.in_eval]
    oog = s[s.split == "train (OOG)"].score
    y = ev.y.to_numpy(); sc = ev.score.to_numpy()
    pts = [("A: catch faults (prefer FP)\nthreshold = OOG 80th pct", np.percentile(oog, 80)),
           ("Reference\nthreshold = OOG 90th pct", np.percentile(oog, 90)),
           ("B: avoid false alarms (prefer FN)\nthreshold = OOG 95th pct", np.percentile(oog, 95)),
           ("B2: stricter\nthreshold = OOG 98th pct", np.percentile(oog, 98))]
    cand = np.unique(sc)
    for name, cfn, cfp in [("A*: cost-optimal, missed fault = 3 x false alarm\n(tuned on eval labels, optimistic)", 3, 1),
                           ("B*: cost-optimal, false alarm = 3 x missed fault\n(tuned on eval labels, optimistic)", 1, 3)]:
        cost = [cfn * ((y == 1) & (sc <= t)).sum() + cfp * ((y == 0) & (sc > t)).sum() for t in cand]
        pts.append((name, cand[int(np.argmin(cost))]))
    rows, per = [], []
    for name, t in pts:
        r = cm_counts(y, sc > t)
        r.update(version=name.replace("\n", " | "), threshold=t,
                 S1L4_false_alarm=float((s[s.group == "S1-L4"].score > t).mean()))
        rows.append(r)
        for g, d in s.groupby("group"):
            per.append(dict(version=name.split("\n")[0], group=g, hardware=HW[g], truth="fault" if d.y.iloc[0] else "healthy",
                            n=len(d), called_fault=int((d.score > t).sum())))
    t = pd.DataFrame(rows); t.to_csv(OUT / "q1_operating_points.csv", index=False, float_format="%.3f")
    p = pd.DataFrame(per).pivot_table(index=["group", "hardware", "truth", "n"], columns="version",
                                      values="called_fault").reset_index()
    p.to_csv(OUT / "q1_per_group.csv", index=False)
    fig, axs = plt.subplots(2, 3, figsize=(18, 10))
    for ax, (name, _), r in zip(axs.ravel(), pts, rows):
        draw_cm(ax, r, name)
    fig.suptitle("Q1: same model, six thresholds (eval set: 119 healthy objects, 32 fault objects, 10 s each)", y=1.0)
    fig.tight_layout(); fig.savefig(OUT / "q1_confusion.png", dpi=120, bbox_inches="tight"); plt.close(fig)
    return pts, t, p


# ---------------------------------------------------------------- Q2/Q6 error deep dive
def q2(s, df, t_ref):
    ev = s.copy()
    ev["threshold"] = t_ref
    ev["called_fault"] = ev.score > t_ref
    ev["margin"] = ev.score - t_ref
    ev["n_in_run"] = ev.groupby("group").k.transform("max") + 1
    ev["position"] = np.select([ev.k == 0, ev.k == ev.n_in_run - 1], ["first", "last"], "middle")
    wrong = ev[(ev.y == 1) & ~ev.called_fault | (ev.y == 0) & ev.called_fault].copy()
    wrong["error"] = np.where(wrong.y == 1, "missed fault (FN)", "false alarm (FP)")
    wrong["hardware"] = wrong.group.map(HW)
    wrong["fault_type"] = wrong.group.map(FTYPE).fillna("healthy")
    cols = ["error", "object_id", "group", "hardware", "fault_type", "arm", "k", "position", "start_s",
            "score", "threshold", "margin", "file_C1", "file_C2", "file_C3"]
    wrong[cols].sort_values(["error", "group", "k"]).to_csv(OUT / "q2_misclassified_objects.csv", index=False,
                                                            float_format="%.2f")
    # per-condition sub-models: which throttle flags each group
    sub = []
    for conds in [("C1",), ("C2",), ("C3",), ("C1", "C2", "C3")]:
        X = cm.cols(df, conds=conds)
        tr, te = dt.scores_oog_and_test(df, X, KIND)
        a = pd.concat([tr, te])
        t = np.percentile(tr.score, 90)
        for g, d in a.groupby("group"):
            sub.append(dict(conditions="+".join(conds), group=g, hardware=HW[g], median_score=d.score.median(),
                            pct_called_fault=float((d.score > t).mean())))
    sub = pd.DataFrame(sub)
    sub.pivot_table(index=["group", "hardware"], columns="conditions", values="pct_called_fault").round(2) \
        .to_csv(OUT / "q2_by_condition.csv")
    return ev, wrong


# ---------------------------------------------------------------- Q3 position in run
def q3(ev):
    agg = ev[ev.group != "S1-L4"].groupby(["split", "y", "position"]).agg(
        n=("score", "size"), median_score=("score", "median"), pct_called_fault=("called_fault", "mean")).reset_index()
    agg["truth"] = agg.y.map({0: "healthy", 1: "fault"})
    agg.drop(columns="y").to_csv(OUT / "q3_by_position.csv", index=False, float_format="%.3f")
    # shaft rate and level per position (spin-up / decay / silence check)
    rpm = ev.assign(**{f"rpm_{c}": ev[f"{c}_mic_f0_hz"] * 60 for c in ("C1", "C2", "C3")})
    lvl = rpm.groupby(["group", "position"])[[f"rpm_{c}" for c in ("C1", "C2", "C3")] +
                                             [f"{c}_mic_rms_abs" for c in ("C1", "C2", "C3")]].median()
    lvl.round(2).to_csv(OUT / "q3_rpm_level_by_position.csv")

    order = sp.HEALTHY_TRAIN + ["S2-L4", "S1-L4"] + sp.FAULT
    fig, axs = plt.subplots(3, 4, figsize=(20, 11), sharey=True)
    thr = ev.threshold.iloc[0]
    for ax, g in zip(axs.ravel(), order):
        d = ev[ev.group == g].sort_values("k")
        c = "#c0392b" if d.y.iloc[0] else "#2e7d32"
        ax.plot(d.start_s + 1, d.score, "o-", color=c)
        ax.axhline(thr, color="k", ls="--", lw=1)
        ax.set_title(f"{g} {HW[g]} ({d.split.iloc[0]})", fontsize=10)
        ax.set_xlabel("object start, s from recording start")
    axs[0, 0].set_ylabel("Mahalanobis score"); axs[1, 0].set_ylabel("Mahalanobis score"); axs[2, 0].set_ylabel("Mahalanobis score")
    fig.suptitle("Q3: score of every 10 s object along the run (dashed = reference threshold, OOG 90th pct). "
                 "Green healthy, red fault.", y=1.0)
    fig.tight_layout(); fig.savefig(OUT / "q3_score_vs_time.png", dpi=110); plt.close(fig)

    fig, axs = plt.subplots(1, 3, figsize=(18, 4.5), sharey=True)
    for ax, c in zip(axs, ("C1", "C2", "C3")):
        for g in order:
            d = ev[ev.group == g].sort_values("k")
            ax.plot(d.start_s + 1, d[f"{c}_mic_f0_hz"] * 60, "-", lw=1.2,
                    color="#c0392b" if d.y.iloc[0] else ("#888" if g == "S1-L4" else "#2e7d32"), alpha=0.8)
        ax.set_title(f"{c}: shaft RPM per 10 s object (red fault, green healthy, grey S1-L4)")
        ax.set_xlabel("object start, s")
    axs[0].set_ylabel("RPM")
    fig.tight_layout(); fig.savefig(OUT / "q3_rpm_vs_time.png", dpi=110); plt.close(fig)
    return agg


# ---------------------------------------------------------------- Q4 voting
def window_scores(L, ov, starts):
    """Score the 10 s windows starting at `starts` inside each L s object with the baseline 10 s model.
    Training groups: model fitted without the group (OOG). Test: model fitted on all training."""
    base = cm.load(10, 0.0)
    X = cm.cols(base)
    w = cm.load(L, ov, 10)
    w = w[w.win_start.isin(starts)]
    out = []
    for g in sp.HEALTHY_TRAIN:
        m = dt.Detector(KIND).fit(base[base.group.isin(sp.HEALTHY_TRAIN) & (base.group != g)][X].to_numpy())
        d = w[w.group == g]
        out.append(d.assign(score=m.score(d[X].to_numpy())))
    m = dt.Detector(KIND).fit(base[base.group.isin(sp.HEALTHY_TRAIN)][X].to_numpy())
    d = w[~w.group.isin(sp.HEALTHY_TRAIN)]
    out.append(d.assign(score=m.score(d[X].to_numpy())))
    w = pd.concat(out)
    o = w.groupby("object_id").agg(group=("group", "first"), fault=("fault", "first"), k=("k", "first"),
                                   any=("score", "max"), majority=("score", "median"), mean=("score", "mean"),
                                   n_win=("score", "size"))
    o["y"] = (o.fault != "H").astype(int)
    return o


def q4(s, t_win):
    base = s.set_index("object_id")
    setups = {
        "single 10 s (baseline)": base.assign(any=base.score, majority=base.score, mean=base.score),
        "20 s, 3 passes (0-10, 5-15, 10-20)": window_scores(20, 0.0, [0, 5, 10]),
        "20 s 50% overlap, 3 passes": window_scores(20, 0.5, [0, 5, 10]),
        "30 s, 5 passes (step 5 s)": window_scores(30, 0.0, [0, 5, 10, 15, 20]),
    }
    rules = ["any", "majority", "mean"]
    rows = []
    fig, axs = plt.subplots(len(setups) - 1, 3, figsize=(15, 4.3 * (len(setups) - 1)))
    for i, (name, o) in enumerate(list(setups.items())[1:]):
        ev = o[o.group != "S1-L4"]
        for j, r in enumerate(rules):
            c = cm_counts(ev.y.to_numpy(), ev[r].to_numpy() > t_win)
            c.update(setup=name, rule=r, n_healthy=int((ev.y == 0).sum()), n_fault=int(ev.y.sum()),
                     S1L4_false_alarm=float((o[o.group == "S1-L4"][r] > t_win).mean()),
                     avg_precision=average_precision_score(ev.y, ev[r]), auc=cm.auc(ev.y, ev[r]),
                     missed_by_group=";".join(f"{g}:{int(((d[r] <= t_win)).sum())}/{len(d)}"
                                              for g, d in ev[ev.y == 1].groupby("group")),
                     false_alarm_by_group=";".join(f"{g}:{int((d[r] > t_win).sum())}/{len(d)}"
                                                   for g, d in ev[ev.y == 0].groupby("group") if (d[r] > t_win).any()))
            rows.append(c)
            draw_cm(axs[i, j], c, f"{name}\nrule: {r}")
    ev = base[base.group != "S1-L4"]
    c = cm_counts(ev.y.to_numpy(), ev.score.to_numpy() > t_win)
    c.update(setup="single 10 s (baseline)", rule="single", n_healthy=int((ev.y == 0).sum()), n_fault=int(ev.y.sum()),
             S1L4_false_alarm=float((base[base.group == "S1-L4"].score > t_win).mean()),
             avg_precision=average_precision_score(ev.y, ev.score), auc=cm.auc(ev.y, ev.score),
             missed_by_group=";".join(f"{g}:{int((d.score <= t_win).sum())}/{len(d)}" for g, d in ev[ev.y == 1].groupby("group")),
             false_alarm_by_group=";".join(f"{g}:{int((d.score > t_win).sum())}/{len(d)}"
                                           for g, d in ev[ev.y == 0].groupby("group") if (d.score > t_win).any()))
    rows.insert(0, c)
    fig.suptitle("Q4: voting confusion matrices, window threshold = OOG 90th pct of 10 s healthy scores", y=1.0)
    fig.tight_layout(); fig.savefig(OUT / "q4_voting_confusion.png", dpi=110); plt.close(fig)
    t = pd.DataFrame(rows); t.to_csv(OUT / "q4_voting.csv", index=False, float_format="%.3f")

    fig, axs = plt.subplots(1, 3, figsize=(18, 5.2), sharey=True)
    styles = {"single 10 s (baseline)": ("k", "-"), "20 s, 3 passes (0-10, 5-15, 10-20)": ("#1f77b4", "-"),
              "20 s 50% overlap, 3 passes": ("#1f77b4", ":"), "30 s, 5 passes (step 5 s)": ("#d62728", "-")}
    for ax, r in zip(axs, rules):
        for name, o in setups.items():
            ev = o[o.group != "S1-L4"]
            p, rc, _ = precision_recall_curve(ev.y, ev[r])
            col, ls = styles[name]
            ax.plot(rc, p, color=col, ls=ls, label=f"{name} (AP {average_precision_score(ev.y, ev[r]):.2f})")
        ax.set_title(f"rule: {r} ({'max' if r == 'any' else 'median' if r == 'majority' else 'mean'} of window scores)")
        ax.set_xlabel("recall (faults caught)"); ax.set_ylim(0, 1.02); ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="lower left")
    axs[0].set_ylabel("precision")
    fig.suptitle("Q4: precision-recall curves (sweep window threshold). Healthy = S2-L4 + out-of-group training; "
                 "precision depends on healthy:fault mix (~4:1)", y=1.02)
    fig.tight_layout(); fig.savefig(OUT / "q4_pr_curves.png", dpi=110, bbox_inches="tight"); plt.close(fig)
    return t


def main():
    df, s = base_scores()
    pts, t1, p1 = q1(s)
    print("Q1\n", t1[["version", "threshold", "TP", "FN", "FP", "TN", "recall", "precision", "false_alarm",
                      "S1L4_false_alarm"]].round(3).to_string())
    print(p1.to_string())
    t_ref = pts[1][1]
    ev, wrong = q2(s, df, t_ref)
    print("\nQ2 misclassified @ reference\n", wrong.groupby(["error", "group"]).size().to_string())
    print(pd.read_csv(OUT / "q2_by_condition.csv").to_string())
    agg = q3(ev)
    print("\nQ3\n", agg.to_string())
    print(pd.read_csv(OUT / "q3_rpm_level_by_position.csv").to_string())
    t4 = q4(s, t_ref)
    print("\nQ4\n", t4[["setup", "rule", "n_healthy", "n_fault", "TP", "FN", "FP", "TN", "recall", "precision",
                        "false_alarm", "avg_precision", "auc", "S1L4_false_alarm", "missed_by_group",
                        "false_alarm_by_group"]].round(3).to_string())


if __name__ == "__main__":
    main()
