"""TP1A model grid: supervised, semi-supervised and unsupervised model per sensor per condition.

Run from this folder:
    python tp1a_models.py "..\\..\\DATA\\10-14-2026_TP1A" out_models

Second way to rank sensor positions (M1-M4, V1-V4). Uses the same in-memory corrections as
tp1a_metrics.py (true mic rate from meta.json, steady-state trim). Raw CSVs are never modified.

Design
- Conditions C1, C2, C3 (C4 sweep excluded). One recording per block per condition.
- Features: 0.5 s windows, 0.25 s hop, 24 log-spaced band powers (dB). Accel = 3 axis summed PSD.
- Split inside every recording by time: train t < 0.55, test t > 0.65 (gap so windows never overlap).
- Labels: binary (A healthy = 0, B prop + C motor = 1) and 3-class (A, B, C).
- Supervised: logistic regression, random forest.
- Semi-supervised (a): label spreading, 10% of train windows labeled, 20 random draws.
- Semi-supervised (b): one-class SVM trained on healthy train windows only (novelty detection).
- Unsupervised: k-means and GMM on all windows of that sensor+condition, no labels.
  Always k=3 (healthy, prop fault, motor fault are 3 states; k=2 splits arbitrarily, tried and dropped).
  3-class: one-to-one cluster matching. Binary: each cluster takes its majority label. Also ARI.
- One-class SVM boundary is reported (false alarm %), but AUC is the headline: healthy windows drift
  within a recording (early vs late healthy windows separable, AUC 0.6-0.98), so a fixed boundary
  trained on the first half flags most later healthy windows.
- Sanity baseline: logistic regression with shuffled training labels (should be ~0.5 / ~0.33).

Caveat: one recording per health state per condition, so a model can learn "which recording" rather
than "which fault". Equal for every sensor, so fine for ranking positions, not proof of fault detection.
"""
import os
import warnings
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (adjusted_rand_score, balanced_accuracy_score, f1_score, roc_auc_score,
                             silhouette_score)
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.semi_supervised import LabelSpreading
from sklearn.svm import OneClassSVM

warnings.filterwarnings("ignore", category=RuntimeWarning)

from tp1a_core import ACC_FS, ACC_IDS, MIC_IDS, find_recordings, load_recording, steady_segments
from tp1a_metrics import ACC_EDGES, MIC_EDGES, bands, psd

WIN_S, HOP_S = 0.5, 0.25
TRAIN_END, TEST_START = 0.55, 0.65
CONDS = ["C1", "C2", "C3"]
SENSORS = MIC_IDS + ACC_IDS
N_DRAWS, LABEL_FRAC = 20, 0.10
BLOCK_TO_3 = {"A": 0, "B": 1, "C": 2}


def extract(root):
    rows = []
    for rec in find_recordings(root):
        if rec["cond"] not in CONDS:
            continue
        d = load_recording(rec)
        seg = steady_segments(d, rec["cond"])
        for stream, ids, fs, nper, edges in [("mic", MIC_IDS, d["mic_fs"], 1024, MIC_EDGES),
                                             ("acc", ACC_IDS, ACC_FS, 512, ACC_EDGES)]:
            s, e = seg[stream]["steady"]
            n, h = int(WIN_S * fs), int(HOP_S * fs)
            starts = list(range(s, e - n + 1, h))
            for sid in ids:
                x = d[stream][sid]
                for k, a in enumerate(starts):
                    f, P = psd(x[..., a:a + n], fs, nper)
                    rows.append({"sensor": sid, "block": rec["block"], "cond": rec["cond"],
                                 "t": k / max(1, len(starts) - 1), "t0_s": a / fs,
                                 **{f"b{i:02d}": v for i, v in enumerate(bands(f, P, edges))}})
    return pd.DataFrame(rows)


def matched_acc(y, c):
    """Best one-to-one cluster -> class mapping, then balanced accuracy."""
    cl, ys = np.unique(c), np.unique(y)
    M = np.array([[np.sum((c == a) & (y == b)) for b in ys] for a in cl])
    r, k = linear_sum_assignment(-M)
    mp = {cl[i]: ys[j] for i, j in zip(r, k)}
    pred = np.array([mp.get(v, -1) for v in c])
    return balanced_accuracy_score(y, pred)


def majority_map(y, c):
    """Many-to-one: each cluster takes the majority true label (used to read k=3 clusters as healthy/faulty)."""
    out = np.empty_like(y)
    for v in np.unique(c):
        out[c == v] = np.bincount(y[c == v]).argmax()
    return out


def auc(y, P, n_cls):
    if n_cls == 2:
        return roc_auc_score(y, P[:, 1])
    return roc_auc_score(y, P, multi_class="ovr", average="macro")


def run_grid(df):
    feat = [c for c in df.columns if c[0] == "b" and c[1:].isdigit()]
    out = []
    for sid in SENSORS:
        for cond in CONDS:
            D = df[(df.sensor == sid) & (df.cond == cond)].reset_index(drop=True)
            X = D[feat].to_numpy()
            y3 = D.block.map(BLOCK_TO_3).to_numpy()
            yb = (y3 > 0).astype(int)
            tr, te = (D.t < TRAIN_END).to_numpy(), (D.t > TEST_START).to_numpy()
            sc = StandardScaler().fit(X[tr])
            Xtr, Xte, Xall = sc.transform(X[tr]), sc.transform(X[te]), StandardScaler().fit_transform(X)
            base = {"sensor": sid, "cond": cond, "n_train": int(tr.sum()), "n_test": int(te.sum()),
                    "n_all": len(D)}

            def rec(family, model, task, **m):
                out.append({**base, "family": family, "model": model, "task": task, **m})

            for task, y, k in [("binary", yb, 2), ("3class", y3, 3)]:
                ytr, yte = y[tr], y[te]
                # ---------- supervised
                models = {"logreg": LogisticRegression(max_iter=3000, C=0.1, class_weight="balanced"),
                          "random_forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                                                  class_weight="balanced", random_state=0,
                                                                  n_jobs=-1)}
                for name, m in models.items():
                    m.fit(Xtr, ytr)
                    P = m.predict_proba(Xte)
                    pred = m.classes_[P.argmax(1)]
                    rec("supervised", name, task, bal_acc=balanced_accuracy_score(yte, pred),
                        auc=auc(yte, P, k), macro_f1=f1_score(yte, pred, average="macro"))
                # shuffled-label sanity baseline
                rng = np.random.default_rng(0)
                m = LogisticRegression(max_iter=3000, C=0.1, class_weight="balanced").fit(Xtr, rng.permutation(ytr))
                P = m.predict_proba(Xte)
                rec("baseline", "logreg_shuffled_labels", task,
                    bal_acc=balanced_accuracy_score(yte, m.classes_[P.argmax(1)]), auc=auc(yte, P, k))
                # ---------- semi-supervised (a): label spreading with few labels
                accs, aucs, f1s, unreached = [], [], [], []
                for seed in range(N_DRAWS):
                    rng = np.random.default_rng(seed)
                    yl = np.full(len(ytr), -1)
                    for c in np.unique(ytr):
                        idx = np.where(ytr == c)[0]
                        nk = max(2, int(round(LABEL_FRAC * len(idx))))
                        yl[rng.choice(idx, nk, replace=False)] = c
                    ls = LabelSpreading(kernel="knn", n_neighbors=7, alpha=0.2, max_iter=200).fit(Xtr, yl)
                    P = ls.predict_proba(Xte)
                    # test windows whose neighbours sit in a graph component with no label get 0/0:
                    # treat them as "no idea" (uniform), and count them
                    bad = ~np.isfinite(P).all(1)
                    P[bad] = 1.0 / k
                    unreached.append(bad.mean())
                    pred = ls.classes_[P.argmax(1)]
                    accs.append(balanced_accuracy_score(yte, pred))
                    aucs.append(auc(yte, P, k))
                    f1s.append(f1_score(yte, pred, average="macro"))
                rec("semi_supervised", "label_spreading_10pct", task, bal_acc=np.mean(accs),
                    bal_acc_std=np.std(accs), auc=np.mean(aucs), macro_f1=np.mean(f1s),
                    n_labeled=int((yl >= 0).sum()), unreached_pct=100 * np.mean(unreached))
            # ---------- unsupervised: k=3 clustering on all windows, no labels (3 true machine states)
            for name, cl in [("kmeans", KMeans(n_clusters=3, n_init=20, random_state=0)),
                             ("gmm", GaussianMixture(n_components=3, covariance_type="diag",
                                                     n_init=10, reg_covar=1e-3, random_state=0))]:
                c = cl.fit_predict(Xall)
                sil = silhouette_score(Xall, c) if len(np.unique(c)) > 1 else np.nan
                rec("unsupervised", name, "3class", ari=adjusted_rand_score(y3, c), bal_acc=matched_acc(y3, c),
                    silhouette=sil)
                cb = majority_map(yb, c)
                rec("unsupervised", name, "binary", ari=adjusted_rand_score(yb, cb),
                    bal_acc=balanced_accuracy_score(yb, cb), silhouette=sil)
            # ---------- semi-supervised (b): healthy-only one-class SVM (binary task only)
            h_tr = tr & (yb == 0)
            sc_h = StandardScaler().fit(X[h_tr])
            oc = OneClassSVM(nu=0.05, gamma="scale").fit(sc_h.transform(X[h_tr]))
            s_te = -oc.decision_function(sc_h.transform(X[te]))  # higher = more abnormal
            yte_b, yte_3 = yb[te], y3[te]
            flag = s_te > 0
            rec("semi_supervised", "one_class_svm_healthy_only", "binary",
                auc=roc_auc_score(yte_b, s_te), bal_acc=balanced_accuracy_score(yte_b, flag.astype(int)),
                auc_prop=roc_auc_score(yte_3[yte_3 != 2] > 0, s_te[yte_3 != 2]),
                auc_motor=roc_auc_score(yte_3[yte_3 != 1] > 0, s_te[yte_3 != 1]),
                false_alarm_pct=100 * flag[yte_3 == 0].mean(),
                detect_prop_pct=100 * flag[yte_3 == 1].mean(), detect_motor_pct=100 * flag[yte_3 == 2].mean())
    return pd.DataFrame(out)


PRIMARY = {  # one headline number per family for ranking (binary task)
    "supervised": ("bal_acc", ["logreg", "random_forest"]),
    "semi_supervised_ls": ("bal_acc", ["label_spreading_10pct"]),
    "semi_supervised_ocsvm": ("auc", ["one_class_svm_healthy_only"]),
    "unsupervised": ("bal_acc", ["kmeans", "gmm"]),
}


def rank(res, task):
    rows = []
    for fam, (metric, models) in PRIMARY.items():
        r = res[(res.task == task) & res.model.isin(models)]
        if r.empty:
            continue
        g = r.groupby(["sensor", "cond"])[metric].mean().unstack("cond")
        g["mean"] = g[CONDS].mean(1)
        g["worst"] = g[CONDS].min(1)
        for sid, v in g.iterrows():
            rows.append({"task": task, "family": fam, "metric": metric, "sensor": sid,
                         "type": "mic" if sid.startswith("M") else "vib",
                         **{c: v[c] for c in CONDS}, "mean": v["mean"], "worst": v["worst"]})
    R = pd.DataFrame(rows)
    R["rank_in_type"] = R.groupby(["family", "type"])["mean"].rank(ascending=False, method="min").astype(int)
    return R


def drift(df):
    """Can a classifier tell early from late windows of the SAME healthy recording? (0.5 = no drift)"""
    from sklearn.model_selection import cross_val_score
    feat = [c for c in df.columns if c[0] == "b" and c[1:].isdigit()]
    rows = []
    for sid in SENSORS:
        r = {"sensor": sid}
        for cond in CONDS:
            D = df[(df.sensor == sid) & (df.cond == cond) & (df.block == "A")]
            m = ((D.t < TRAIN_END) | (D.t > TEST_START)).to_numpy()
            X = StandardScaler().fit_transform(D[feat].to_numpy()[m])
            y = (D.t > TEST_START).to_numpy()[m]
            r[cond] = cross_val_score(LogisticRegression(C=0.1, max_iter=3000), X, y, cv=5, scoring="roc_auc").mean()
        rows.append(r)
    return pd.DataFrame(rows)


def main(root, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    fpath = os.path.join(out_dir, "model_features.csv")
    df = extract(root)
    df.to_csv(fpath, index=False)
    res = run_grid(df)
    res.to_csv(os.path.join(out_dir, "model_results.csv"), index=False, float_format="%.4f")
    R = pd.concat([rank(res, "binary"), rank(res, "3class")])
    R.to_csv(os.path.join(out_dir, "model_ranking.csv"), index=False, float_format="%.4f")
    overall = (R.groupby(["task", "type", "sensor"])["rank_in_type"].mean().rename("mean_rank").reset_index()
               .sort_values(["task", "type", "mean_rank"]))
    overall.to_csv(os.path.join(out_dir, "model_overall_rank.csv"), index=False, float_format="%.2f")
    oc = res[res.model == "one_class_svm_healthy_only"][["sensor", "cond", "auc", "auc_prop", "auc_motor",
                                                          "false_alarm_pct", "detect_prop_pct", "detect_motor_pct"]]
    oc.to_csv(os.path.join(out_dir, "model_ocsvm.csv"), index=False, float_format="%.3f")
    drift(df).to_csv(os.path.join(out_dir, "model_drift.csv"), index=False, float_format="%.3f")
    print(df.groupby(["sensor", "cond", "block"]).size().unstack("block").head(24).to_string())
    print(overall.to_string(index=False))
    return res, R


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
