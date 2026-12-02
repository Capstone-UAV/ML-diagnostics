"""Setup 5 analysis (release r3): new healthy pairings MH2+PH1, MH3+PH2, MH1+PH3 and a third MH4+PH4 round.

Detector and settings are the agreed ones (holdout_final.py): Mahalanobis on gain-invariant features,
mic + accel, C1 + C2 + C3, 10 s training objects with 50% overlap, 20 s test objects with a 3-window
majority vote, cutoff = 90th percentile of out-of-group (OOG) healthy training scores. No test labels.

T1  Frozen r2 model on Setup 5 (fresh data, nothing refitted).
T2  Retrained on S1 + S2 + S5, L1 to L3 (9 pairings). Test: S2-L4, S5-L4, all S3; S1-L4 its own row.
T3  Pooled AUC vs number of healthy pairings (2 to 9), all subsets, always scored on unseen hardware.
T3b Six vs nine pairings on the same test objects.
T4  Leave one pairing out (hold one of 9): AUC and cutoff per fold.
T5  OOG score per healthy group, r2 pool vs r3 pool. S2-L3 vs S5-L3 (PH3 on arm 3).
T6  Six-pairing pools of different composition. T7 inputs ablation.
Outputs in out_setup5/.
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd

import build_dataset as bd
import common as cm
import detect as dt
import objects as ob
import r2_data as rd
import splits as sp

OUT = Path(__file__).resolve().parent / "out_setup5"
OUT.mkdir(exist_ok=True)
Q = 90
R2 = sp.HEALTHY_TRAIN
S5 = ["S5-L1", "S5-L2", "S5-L3"]
R3 = R2 + S5
L4 = ["S1-L4", "S2-L4", "S5-L4"]
L4_MAIN = ["S2-L4", "S5-L4"]
FAULT = sp.FAULT
PROP, MOTOR = FAULT[:2], FAULT[2:]
HW = {"S1-L1": "MH1+PH1", "S1-L2": "MH3+PH3", "S1-L3": "MH2+PH2", "S1-L4": "MH4+PH4",
      "S2-L1": "MH3+PH1", "S2-L2": "MH1+PH2", "S2-L3": "MH2+PH3", "S2-L4": "MH4+PH4",
      "S5-L1": "MH2+PH1", "S5-L2": "MH3+PH2", "S5-L3": "MH1+PH3", "S5-L4": "MH4+PH4",
      "S3-L1": "MH3+PF1", "S3-L2": "MH1+PF2", "S3-L3": "MF1+PH3", "S3-L4": "MF2+PH4"}


def tables():
    """(10 s no overlap, 10 s half overlap, 20 s half overlap with 10 s windows), S5 rows appended."""
    m = rd.manifest(setups=(5,))
    runs = None
    out = []
    for L, ov, W in [(10, 0.0, 10), (10, 0.5, 10), (20, 0.5, 10)]:
        f = bd.OUT / f"s5_feat_L{L}_o{ov:g}_W{W}.pkl"
        if not f.exists():
            runs = runs or rd.load_all(m)
            bd.featurize(ob.build_objects(m, runs, L, ov), runs, W, False).to_pickle(f)
        a, b = cm.load(L, ov, W), pd.read_pickle(f)
        assert set(cm.cols(a)) == set(cm.cols(b)) and not b[cm.cols(b)].isna().any().any()
        out.append(pd.concat([a[[c for c in a if c in b]], b], ignore_index=True))
    return out


def fit(df, X, groups):
    return dt.Detector("maha").fit(df[df.group.isin(groups)][X].to_numpy())


def score(det, df, X, groups):
    d = df[df.group.isin(groups)]
    return d.assign(score=det.score(d[X].to_numpy()))


def oog(df, X, groups):
    return pd.concat([score(fit(df, X, [g for g in groups if g != h]), df, X, [h]) for h in groups])


def vote(det, win, X, groups, t):
    w = score(det, win[win.win_start.isin([0, 5, 10])], X, groups)
    o = w.groupby("object_id").agg(group=("group", "first"), start_s=("start_s", "first"),
                                   score=("score", "median"), n=("score", "size")).reset_index()
    assert (o.n == 3).all()
    return o.assign(pred=o.score > t)


def auc_fh(s):
    return cm.auc((s.fault != "H").astype(int), s.score)


def frac(d):
    return f"{int(d.pred.sum())}/{len(d)}"


def save(df, name):
    df.to_csv(OUT / name, index=False, float_format="%.3f")
    print(f"\n== {name}\n" + df.round(3).to_string(index=False), flush=True)


def main():
    b, tr, w = tables()
    X = cm.cols(b)

    perf, grp = [], []
    for name, pool, groups in [("r2 frozen", R2, S5 + L4 + FAULT), ("r3 retrained", R3, L4 + FAULT)]:
        o, det = oog(tr, X, pool), fit(tr, X, pool)
        for q in (80, 90, 95):
            t = float(np.percentile(o.score, q))
            v = vote(det, w, X, groups, t)
            f, h = v[v.group.isin(FAULT)], v[v.group.isin(L4_MAIN)]
            perf.append(dict(model=name, pct=q, cutoff=t, faults=frac(f), prop=frac(f[f.group.isin(PROP)]),
                             motor=frac(f[f.group.isin(MOTOR)]), **{f"FA_{g}": frac(v[v.group == g]) for g in L4},
                             auc=cm.auc(np.r_[np.ones(len(f)), np.zeros(len(h))], np.r_[f.score, h.score])))
            if q == Q:
                v.assign(model=name).to_csv(OUT / f"objects_{name[:2]}.csv", index=False, float_format="%.3f")
                g = v.groupby("group").agg(n=("pred", "size"), flagged=("pred", "sum"), min=("score", "min"),
                                           median=("score", "median"), max=("score", "max")).reset_index()
                g.insert(0, "model", name); g.insert(2, "hardware", g.group.map(HW)); g["cutoff"] = t
                grp.append(g)
    save(pd.concat(grp), "t1_t2_per_group.csv")
    save(pd.DataFrame(perf), "t1_t2_summary.csv")

    rows = []
    for n in range(2, 9):
        for sub in itertools.combinations(R3, n):
            s = score(fit(b, X, sub), b, X, [g for g in R3 if g not in sub] + L4_MAIN + FAULT)
            h, f = s[s.fault == "H"], s[s.fault != "H"]
            t = np.percentile(h.score, 90)
            rows.append(dict(n=n, subset="+".join(sub), auc=auc_fh(s), recall_at_fa10=float((f.score > t).mean())))
    t3 = pd.DataFrame(rows)
    t3.to_csv(OUT / "t3_pairings.csv", index=False, float_format="%.4f")
    save(t3.groupby("n").agg(auc_mean=("auc", "mean"), auc_min=("auc", "min"), auc_max=("auc", "max"),
                             recall10=("recall_at_fa10", "mean"), k=("auc", "size")).reset_index(), "t3_summary.csv")

    test = L4_MAIN + FAULT
    o6, o9 = oog(b, X, R2), oog(b, X, R3)
    d6, d9 = fit(b, X, R2), fit(b, X, R3)
    cases = [("6 pairings, matched healthy", pd.concat([o6, score(d6, b, X, test)])),
             ("9 pairings, matched healthy", pd.concat([o9[o9.group.isin(R2)], score(d9, b, X, test)])),
             ("6 pairings + unseen S5 L1-L3", pd.concat([o6, score(d6, b, X, test + S5)])),
             ("9 pairings, all OOG", pd.concat([o9, score(d9, b, X, test)]))]
    rows = []
    for nm, s in cases:
        h, f = s[s.fault == "H"], s[s.fault != "H"]
        t = np.percentile(h.score, 90)
        lo, hi = cm.bootstrap_auc((s.fault != "H").astype(int).to_numpy(), s.score.to_numpy(), s.group.to_numpy())
        rows.append(dict(case=nm, auc=auc_fh(s), lo=lo, hi=hi, recall10=(f.score > t).mean(),
                         prop=(f[f.group.isin(PROP)].score > t).mean(), motor=(f[f.group.isin(MOTOR)].score > t).mean(),
                         n_h=len(h), n_f=len(f)))
    save(pd.DataFrame(rows), "t3b_matched.csv")

    rows = []
    for h in R3:
        pool = [g for g in R3 if g != h]
        t = float(np.percentile(oog(tr, X, pool).score, Q))
        v = vote(fit(tr, X, pool), w, X, [h] + L4_MAIN + FAULT, t)
        f, hv = v[v.group.isin(FAULT)], v[v.group == h]
        rows.append(dict(hold=h, hw=HW[h], cutoff=t, held_FA=frac(hv), held_median=hv.score.median(), faults=frac(f),
                         prop=frac(f[f.group.isin(PROP)]), motor=frac(f[f.group.isin(MOTOR)]),
                         **{f"FA_{g}": frac(v[v.group == g]) for g in L4_MAIN},
                         auc_held=cm.auc(np.r_[np.ones(len(f)), np.zeros(len(hv))], np.r_[f.score, hv.score])))
    save(pd.DataFrame(rows), "t4_leave_one_out.csv")

    t5 = o9.groupby("group").score.agg(["median", "max"]).add_prefix("oog_r3_")
    t5.insert(0, "oog_r2_median", o6.groupby("group").score.median())
    t5.insert(0, "hardware", t5.index.map(HW))
    save(t5.reset_index(), "t5_oog.csv")

    rows = []
    for nm, pool in [("S1+S2", R2), ("S1+S5", R2[:3] + S5), ("S2+S5", R2[3:] + S5), ("all 9", R3)]:
        s = score(fit(b, X, pool), b, X, test)
        rows.append(dict(pool=nm, auc=auc_fh(s), **s.groupby("group").score.median().to_dict()))
    save(pd.DataFrame(rows), "t6_pools.csv")

    rows = []
    for nm, kw in [("mic + accel", {}), ("accel only", dict(sensors=("ax", "ay", "az"))), ("mic only", dict(sensors=("mic",))),
                   *[(c + " only", dict(conds=(c,))) for c in rd.CONDITIONS]]:
        x = cm.cols(b, **kw)
        rows.append(dict(inputs=nm, **{k: auc_fh(pd.concat([oog(b, x, p), score(fit(b, x, p), b, x, test)]))
                                       for k, p in [("auc_6", R2), ("auc_9", R3)]}))
    save(pd.DataFrame(rows), "t7_inputs.csv")
    save((b.groupby("group")[[f"{c}_mic_f0_hz" for c in rd.CONDITIONS]].median() * 60).round(0).reset_index(), "rpm.csv")


if __name__ == "__main__":
    main()
