"""Leave-one-healthy-pairing-out cross-validation with 20 s voting (Abhishek, 2026-11-17).

Model: Mahalanobis (PCA 95% + Ledoit-Wolf) on gain-invariant features, all 3 conditions, mic + accel,
fitted on healthy 10 s objects only. Same detector as REPORT.md / followup.py.

Healthy pool: one recording per unique motor+prop pairing (7 groups). MH4+PH4 was recorded twice
(S1-L4, S2-L4); S1-L4 (HTest003, RPM drift) is set aside and never used, S2-L4 is kept.
Fold i: hold out healthy group i, train on the other 6. Test = held-out healthy group + all 4 fault
groups. Every healthy group is tested exactly once, every fault object 7 times.

Voting: 20 s objects (no overlap), each scored by the 10 s model at 0-10, 5-15, 10-20 s.
Window threshold per fold = percentile of out-of-group (OOG) healthy 10 s scores inside the fold's
training set (leave one training group out, fit on the other 5). No test labels used.
Two versions of the model:
  A  catch faults (prefers false alarms over misses): any-faulty vote,  threshold OOG 90th pct
  B  avoid false alarms (prefers misses over false alarms): majority vote, threshold OOG 95th pct

Part 2 (bearing check): train on all 6 healthy groups with no MH4+PH4 (S1/S2 L1 to L3), test on
S2-L4 and S1-L4 (MH4+PH4) + bearing faults S3-L3, S3-L4 only. Same model, voting and thresholds.

Outputs in out_foldcv/.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import common as cm
import detect as dt

OUT = Path(__file__).resolve().parent / "out_foldcv"
OUT.mkdir(exist_ok=True)
KIND = "maha"
HEALTHY = ["S1-L1", "S1-L2", "S1-L3", "S2-L1", "S2-L2", "S2-L3", "S2-L4"]  # one per pairing
SET_ASIDE = "S1-L4"
FAULT = ["S3-L1", "S3-L2", "S3-L3", "S3-L4"]
HW = {"S1-L1": "MH1+PH1", "S1-L2": "MH3+PH3", "S1-L3": "MH2+PH2", "S1-L4": "MH4+PH4",
      "S2-L1": "MH3+PH1", "S2-L2": "MH1+PH2", "S2-L3": "MH2+PH3", "S2-L4": "MH4+PH4",
      "S3-L1": "MH3+PF1", "S3-L2": "MH1+PF2", "S3-L3": "MF1+PH3", "S3-L4": "MF2+PH4"}
FTYPE = {"S3-L1": "prop", "S3-L2": "prop", "S3-L3": "bearing (motor)", "S3-L4": "bearing (motor)"}
VERSIONS = {"A_catch_faults": ("any", 90), "B_avoid_false_alarms": ("majority", 95)}
STARTS = [0, 5, 10]

BASE = cm.load(10, 0.0)
X = cm.cols(BASE)
WIN = cm.load(20, 0.0, 10)
WIN = WIN[WIN.win_start.isin(STARTS)]


def check(train, test):
    pairs = lambda gs: {HW[g] for g in gs}
    assert not set(train) & set(test), "group in train and test"
    assert not pairs(train) & pairs(test), f"pairing in train and test: {pairs(train) & pairs(test)}"
    assert not set(train) & set(FAULT), "fault in training"
    assert SET_ASIDE not in train


def run_split(train, test, tag):
    check(train, test)
    tr = BASE[BASE.group.isin(train)]
    oog = []
    for g in train:
        m = dt.Detector(KIND).fit(tr[tr.group != g][X].to_numpy())
        oog.append(m.score(tr[tr.group == g][X].to_numpy()))
    oog = np.concatenate(oog)
    m = dt.Detector(KIND).fit(tr[X].to_numpy())
    w = WIN[WIN.group.isin(test)]
    w = w.assign(score=m.score(w[X].to_numpy()))
    o = w.groupby("object_id").agg(group=("group", "first"), k=("k", "first"), start_s=("start_s", "first"),
                                   max_score=("score", "max"), median_score=("score", "median"),
                                   n_win=("score", "size")).reset_index()
    assert (o.n_win == 3).all()
    o["y"] = o.group.isin(FAULT).astype(int)
    o["fold"] = tag
    for v, (rule, q) in VERSIONS.items():
        t = np.percentile(oog, q)
        s = o.max_score if rule == "any" else o.median_score
        o[f"thr_{v}"] = t
        o[f"pred_{v}"] = s > t
        o[f"margin_{v}"] = s - t
    return o


def counts(d, v):
    y, p = d.y.astype(bool), d[f"pred_{v}"]
    tp, fn, fp, tn = int((y & p).sum()), int((y & ~p).sum()), int((~y & p).sum()), int((~y & ~p).sum())
    return dict(TP=tp, FN=fn, FP=fp, TN=tn,
                recall=tp / (tp + fn) if tp + fn else np.nan,
                precision=tp / (tp + fp) if tp + fp else np.nan,
                false_alarm=fp / (fp + tn) if fp + tn else np.nan)


def main():
    folds = [run_split([g for g in HEALTHY if g != h], [h] + FAULT, h) for h in HEALTHY]
    a = pd.concat(folds, ignore_index=True)
    a["hardware"] = a.group.map(HW)
    a.to_csv(OUT / "all_objects.csv", index=False, float_format="%.3f")

    # per fold: held-out healthy false alarms + per fault group detection
    rows = []
    for f, d in a.groupby("fold", sort=False):
        for v in VERSIONS:
            r = dict(fold=f"hold {f} ({HW[f]})", version=v, threshold=d[f"thr_{v}"].iloc[0], **counts(d, v))
            r["healthy_FA"] = f"{int(d[d.y == 0][f'pred_{v}'].sum())}/{int((d.y == 0).sum())}"
            for g in FAULT:
                dg = d[d.group == g]
                r[f"{g} {HW[g]}"] = f"{int(dg[f'pred_{v}'].sum())}/{len(dg)}"
            rows.append(r)
    pf = pd.DataFrame(rows)
    pf.to_csv(OUT / "per_fold.csv", index=False, float_format="%.3f")

    # pooled across folds: every healthy object once, every fault object 7 times
    pooled = pd.DataFrame([dict(version=v, **counts(a, v)) for v in VERSIONS])
    pooled.to_csv(OUT / "pooled.csv", index=False, float_format="%.3f")

    # missed faults: for each fault object, in how many of 7 folds was it missed
    fa = a[a.y == 1]
    miss = []
    for (g, oid), d in fa.groupby(["group", "object_id"]):
        r = dict(group=g, hardware=HW[g], fault_type=FTYPE[g], object=oid, start_s=d.start_s.iloc[0])
        for v in VERSIONS:
            r[f"missed_folds_{v}"] = int((~d[f"pred_{v}"]).sum())
            r[f"median_margin_{v}"] = float(d[f"margin_{v}"].median())
        miss.append(r)
    miss = pd.DataFrame(miss)
    miss.to_csv(OUT / "missed_faults_by_object.csv", index=False, float_format="%.2f")

    # part 2: bearing faults only, test on MH4+PH4
    train2 = ["S1-L1", "S1-L2", "S1-L3", "S2-L1", "S2-L2", "S2-L3"]
    check(train2, ["S2-L4", "S3-L3", "S3-L4"])
    b = run_split(train2, ["S2-L4", "S1-L4", "S3-L3", "S3-L4"], "bearing_check")
    # S1-L4 shares the pairing with S2-L4 but neither trains; check() guards train vs S2-L4/faults
    b["hardware"] = b.group.map(HW)
    b.to_csv(OUT / "bearing_check_objects.csv", index=False, float_format="%.3f")
    rows2 = []
    for v in VERSIONS:
        for name, gs in [("S2-L4 + bearing", ["S2-L4", "S3-L3", "S3-L4"]),
                         ("S2-L4 + S1-L4 + bearing", ["S2-L4", "S1-L4", "S3-L3", "S3-L4"])]:
            d = b[b.group.isin(gs)]
            rows2.append(dict(version=v, test=name, threshold=d[f"thr_{v}"].iloc[0], **counts(d, v),
                              auc=cm.auc(d.y, d.max_score if VERSIONS[v][0] == "any" else d.median_score),
                              **{g: f"{int(b[b.group == g][f'pred_{v}'].sum())}/{int((b.group == g).sum())}"
                                 for g in ["S2-L4", "S1-L4", "S3-L3", "S3-L4"]}))
    p2 = pd.DataFrame(rows2)
    p2.to_csv(OUT / "bearing_check.csv", index=False, float_format="%.3f")

    pd.set_option("display.width", 250)
    print("PER FOLD\n", pf.round(3).to_string(index=False))
    print("\nPOOLED\n", pooled.round(3).to_string(index=False))
    print("\nFAULT OBJECTS (missed in how many of 7 folds)\n", miss.round(2).to_string(index=False))
    print("\nHEALTHY OBJECTS flagged\n", a[a.y == 0][["fold", "object_id", "start_s"] +
          [f"margin_{v}" for v in VERSIONS] + [f"pred_{v}" for v in VERSIONS]].round(2).to_string(index=False))
    print("\nBEARING CHECK\n", p2.round(3).to_string(index=False))
    print(b[["group", "object_id", "max_score", "median_score"] + [f"thr_{v}" for v in VERSIONS]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
