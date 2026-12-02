"""Two follow-up experiments that back the recommendations in REPORT.md (out_extra/).

E1  More healthy pairings: train the Mahalanobis model on every subset of n of the 6 healthy
    training groups (n = 2..6). Score the faults, S2-L4 and every healthy training group left
    out of the subset (hardware the model has not seen). Pooled AUC vs n tells whether
    recording more healthy pairings is likely to help.
    For n = 6 the out-of-group protocol of detect.py is used (each group scored by a model
    fitted on the other 5), so every n is evaluated on unseen healthy hardware.

E2  Per-arm baseline: subtract, from every object's features, the mean of a healthy baseline
    recorded on the same arm with different hardware (the other healthy setup on that arm).
    S1-La uses S2-La, S2-La uses S1-La, S3-La uses both. Arm 4 has no baseline allowed by the
    split rules (its only healthy data is the L4 holdout), so E2 covers arms 1 to 3 and is
    compared with the plain model on exactly the same groups.
"""
from __future__ import annotations

import itertools
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as cm
import detect as dt
import splits as sp

OUT = Path(__file__).resolve().parent / "out_extra"
OUT.mkdir(exist_ok=True)


def obj_scores(df, X, fit_groups, score_groups):
    tr = df[df.group.isin(fit_groups)]
    te = df[df.group.isin(score_groups)]
    det = dt.Detector("maha").fit(tr[X].to_numpy())
    return te.assign(score=det.score(te[X].to_numpy()))


def pooled_auc(scored):
    y = (scored.fault != "H").astype(int)
    return cm.auc(y, scored.score)


def e1(df, X):
    rows = []
    for n in range(2, 6):
        for sub in itertools.combinations(sp.HEALTHY_TRAIN, n):
            unseen = [g for g in sp.HEALTHY_TRAIN if g not in sub] + ["S2-L4"] + sp.FAULT
            s = obj_scores(df, X, list(sub), unseen)
            rows.append(dict(n=n, subset="+".join(sub), auc_pooled=pooled_auc(s)))
    # n = 6: out-of-group healthy + full-model test
    tr, te = dt.scores_oog_and_test(df, X, "maha")
    s = pd.concat([tr, te[te.group.isin(cm.MAIN_TEST)]])
    rows.append(dict(n=6, subset="all six (out-of-group)", auc_pooled=pooled_auc(s)))
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "e1_pairings.csv", index=False, float_format="%.3f")
    summ = r.groupby("n").auc_pooled.agg(["mean", "min", "max", "count"])
    print("E1 pooled AUC vs number of healthy pairings in training\n", summ.round(3).to_string())
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.scatter(r.n + np.random.default_rng(0).uniform(-0.08, 0.08, len(r)), r.auc_pooled, s=14, alpha=0.5, color="#2b7bba")
    ax.plot(summ.index, summ["mean"], marker="o", color="k", label="mean over subsets")
    ax.axhline(0.5, color="grey", ls="--", lw=0.8)
    ax.set_xticks(range(2, 7)); ax.set_xlabel("healthy motor+prop pairings used for training"); ax.set_ylabel("pooled AUC")
    ax.set_title("More healthy pairings -> better separation from faults", loc="left")
    ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "e1_pairings.png", dpi=120); plt.close(fig)
    return summ


def e2(df, X):
    arms = [1, 2, 3]
    base_of = {}
    for a in arms:
        base_of[f"S1-L{a}"] = [f"S2-L{a}"]
        base_of[f"S2-L{a}"] = [f"S1-L{a}"]
        base_of[f"S3-L{a}"] = [f"S1-L{a}", f"S2-L{a}"]
    groups = list(base_of)
    d = df[df.group.isin(groups)].copy()
    dn = d.copy()
    for g, b in base_of.items():
        mu = df[df.group.isin(b)][X].mean()
        dn.loc[dn.group == g, X] = d.loc[d.group == g, X] - mu
    train_g = [g for g in groups if not g.startswith("S3")]
    out = []
    for name, data in [("plain", d), ("per-arm baseline", dn)]:
        parts = []
        for g in train_g:  # each healthy group scored by a model that never saw it
            parts.append(obj_scores(data, X, [x for x in train_g if x != g], [g]))
        parts.append(obj_scores(data, X, train_g, [g for g in groups if g.startswith("S3")]))
        s = pd.concat(parts)
        thr = np.percentile(s[s.fault == "H"].score, 90)
        det = s[s.fault != "H"].groupby("group").score.apply(lambda v: np.mean(v > thr))
        out.append(dict(variant=name, auc_pooled=pooled_auc(s),
                        **{f"det_{g}@10%FA": det[g] for g in det.index},
                        **{f"median_{g}": s[s.group == g].score.median() for g in groups}))
    r = pd.DataFrame(out)
    r.to_csv(OUT / "e2_arm_baseline.csv", index=False, float_format="%.3f")
    print("\nE2 arms 1 to 3 only\n", r.T.round(2).to_string())
    return r


def main():
    df = cm.load(10, 0.0)
    X = cm.cols(df)
    e1(df, X)
    e2(df, X)


if __name__ == "__main__":
    main()
