"""Leave-one-healthy-group-out folds with S1-L4 removed from the dataset (Abhishek 2026-11-18).

S1-L4 (HTest001 to HTest003, RPM drift in HTest003) is dropped everywhere: never trained, never tested.
Healthy training groups (6): S1-L1..L3, S2-L1..L3. S2-L4 is test only (never trained), in every fold.
Fold i: train on 5, test on held healthy group + S2-L4 + all 4 fault groups.
Thresholds per fold from out-of-group (OOG) scores inside that fold's training set; no test labels used.

Two scoring modes:
  single  10 s objects, one score each, thresholds OOG 80th / 90th / 95th pct (same as holdout_test.py)
  vote    20 s objects scored at 0-10, 5-15, 10-20 s (same as foldcv.py):
          A any-faulty @ OOG 90th, B majority @ OOG 95th

Outputs in out_foldcv_noS1L4/.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import common as cm
import detect as dt

OUT = Path(__file__).resolve().parent / "out_foldcv_noS1L4"
OUT.mkdir(exist_ok=True)
DROP = "S1-L4"
HEALTHY = ["S1-L1", "S1-L2", "S1-L3", "S2-L1", "S2-L2", "S2-L3"]
TEST_ONLY = "S2-L4"
FAULT = ["S3-L1", "S3-L2", "S3-L3", "S3-L4"]
HW = {"S1-L1": "MH1+PH1", "S1-L2": "MH3+PH3", "S1-L3": "MH2+PH2",
      "S2-L1": "MH3+PH1", "S2-L2": "MH1+PH2", "S2-L3": "MH2+PH3", "S2-L4": "MH4+PH4",
      "S3-L1": "MH3+PF1", "S3-L2": "MH1+PF2", "S3-L3": "MF1+PH3", "S3-L4": "MF2+PH4"}
FTYPE = {"S3-L1": "prop", "S3-L2": "prop", "S3-L3": "motor (bearing)", "S3-L4": "motor (bearing)"}
SINGLE = {"single_80th": 80, "single_90th": 90, "single_95th": 95}
VOTE = {"vote_A_any_90th": ("any", 90), "vote_B_majority_95th": ("majority", 95)}

BASE = cm.load(10, 0.0)
BASE = BASE[BASE.group != DROP]
X = cm.cols(BASE)
WIN = cm.load(20, 0.0, 10)
WIN = WIN[(WIN.group != DROP) & WIN.win_start.isin([0, 5, 10])]
FILES = BASE.groupby("group")[["file_C1", "file_C2", "file_C3"]].first()


def check(train, test):
    hw = lambda gs: {HW[g] for g in gs}
    assert DROP not in train + test
    assert not set(train) & set(test)
    assert not hw(train) & hw(test), "pairing in train and test"
    assert not set(train) & set(FAULT)
    assert TEST_ONLY not in train


def run_fold(held):
    train = [g for g in HEALTHY if g != held]
    test = [held, TEST_ONLY] + FAULT
    check(train, test)
    tr = BASE[BASE.group.isin(train)]
    oog = np.concatenate([dt.Detector("maha").fit(tr[tr.group != g][X].to_numpy())
                          .score(tr[tr.group == g][X].to_numpy()) for g in train])
    m = dt.Detector("maha").fit(tr[X].to_numpy())
    # single 10 s objects
    s = BASE[BASE.group.isin(test)].copy()
    s["score"] = m.score(s[X].to_numpy())
    s = s[["object_id", "group", "k", "start_s", "score"]].assign(fold=held, mode="single")
    for v, q in SINGLE.items():
        t = np.percentile(oog, q)
        s[f"thr_{v}"], s[f"pred_{v}"] = t, s.score > t
    # 20 s voting
    w = WIN[WIN.group.isin(test)]
    w = w.assign(score=m.score(w[X].to_numpy()))
    o = w.groupby("object_id").agg(group=("group", "first"), k=("k", "first"), start_s=("start_s", "first"),
                                   mx=("score", "max"), md=("score", "median"), n=("score", "size")).reset_index()
    assert (o.n == 3).all()
    o = o.assign(fold=held, mode="vote")
    for v, (rule, q) in VOTE.items():
        t = np.percentile(oog, q)
        o[f"thr_{v}"], o[f"pred_{v}"] = t, (o.mx if rule == "any" else o.md) > t
    return s, o


def counts(d, v):
    y, p = (d.group.isin(FAULT)).to_numpy(), d[f"pred_{v}"].to_numpy().astype(bool)
    tp, fn, fp, tn = int((y & p).sum()), int((y & ~p).sum()), int((~y & p).sum()), int((~y & ~p).sum())
    return dict(TP=tp, FN=fn, FP=fp, TN=tn, recall=tp / (tp + fn), false_alarm=fp / (fp + tn),
                precision=tp / (tp + fp) if tp + fp else np.nan)


def main():
    res = [run_fold(h) for h in HEALTHY]
    S = pd.concat([r[0] for r in res], ignore_index=True)
    V = pd.concat([r[1] for r in res], ignore_index=True)
    S.to_csv(OUT / "objects_single.csv", index=False, float_format="%.3f")
    V.to_csv(OUT / "objects_vote.csv", index=False, float_format="%.3f")

    pooled, per_fold, miss, fa = [], [], [], []
    for d, vs in [(S, SINGLE), (V, VOTE)]:
        for v in vs:
            pooled.append(dict(version=v, **counts(d, v)))
            for f, df in d.groupby("fold", sort=False):
                h = df[df.group == f]
                h4 = df[df.group == TEST_ONLY]
                r = dict(version=v, held=f, hardware=HW[f], threshold=df[f"thr_{v}"].iloc[0], **counts(df, v),
                         FA_held=f"{int(h[f'pred_{v}'].sum())}/{len(h)}",
                         FA_S2L4=f"{int(h4[f'pred_{v}'].sum())}/{len(h4)}")
                for g in FAULT:
                    dg = df[df.group == g]
                    r[f"missed {g} {HW[g]}"] = f"{int((~dg[f'pred_{v}']).sum())}/{len(dg)}"
                per_fold.append(r)
                for g, hg in [(f, h), (TEST_ONLY, h4)]:
                    fa.append(dict(version=v, fold=f, group=g, hardware=HW[g], **FILES.loc[g].to_dict(), n=len(hg),
                                   false_alarms=int(hg[f"pred_{v}"].sum()),
                                   starts_s=" ".join(f"{x:.0f}" for x in hg[hg[f"pred_{v}"]].start_s)))
            f_ = d[d.group.isin(FAULT)]
            for (ft, g), dg in f_.groupby([f_.group.map(FTYPE), "group"]):
                miss.append(dict(version=v, fault_type=ft, group=g, hardware=HW[g],
                                 tested=len(dg), missed=int((~dg[f"pred_{v}"]).sum())))
    pooled = pd.DataFrame(pooled); per_fold = pd.DataFrame(per_fold)
    miss = pd.DataFrame(miss); fa = pd.DataFrame(fa)
    miss["missed_pct"] = miss.missed / miss.tested
    pooled.to_csv(OUT / "pooled.csv", index=False, float_format="%.3f")
    per_fold.to_csv(OUT / "per_fold.csv", index=False, float_format="%.3f")
    miss.to_csv(OUT / "missed_by_fault_type.csv", index=False, float_format="%.3f")
    fa.to_csv(OUT / "false_alarms_by_file.csv", index=False)

    pd.set_option("display.width", 250)
    print(pooled.round(3).to_string(index=False), "\n")
    print(miss.pivot_table(index=["fault_type", "group", "hardware"], columns="version",
                           values="missed_pct").round(2).to_string(), "\n")
    t = fa.pivot_table(index=["group", "hardware", "file_C1", "file_C2", "file_C3"], columns="version",
                       values=["false_alarms", "n"], aggfunc="sum")
    print(t.to_string(), "\n")
    for v in list(SINGLE) + list(VOTE):
        print(v); print(per_fold[per_fold.version == v].drop(columns=["version", "precision"]).round(2).to_string(index=False)); print()


if __name__ == "__main__":
    main()
