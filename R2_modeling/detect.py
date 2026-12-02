"""S6: healthy-only anomaly detectors over the object/window/voting grid.

Training: healthy S1, S2 L1 to L3 only (splits.final_split). Nothing from S3 or L4.
Threshold: leave-one-group-out inside training. For each of the 6 training groups,
fit on the other 5 and score the held group ("out-of-group" healthy scores).
Thresholds are the 95th percentile of those, i.e. a 5% false-alarm target on
unseen healthy hardware. Then the model is refit on all 6 groups and scores the test set.

Object decision from window scores (W < L):
  single    W = L, one score per object (no inner window)
  mean      sliding window, no voting: mean of window scores vs object threshold
  max       sliding window, no voting: max window score vs object threshold
  majority  vote: window faulty if score > window threshold; object faulty if > 1/2 windows
  any       vote, conservative: object faulty if any window faulty
  weighted  vote, fault weight 2: faulty if 2 * n_faulty > n_healthy  (> 1/3 of windows)
  hybrid    mean-score rule OR majority vote
Continuous schemes (single, mean, max) get their own object threshold from out-of-group
objects. Vote schemes reuse the window threshold, so their healthy false-alarm rate
is whatever the voting rule produces (reported as oog_fa).

Outputs: out_det/grid.csv (one row per L, overlap, W, model, scheme).
"""
from __future__ import annotations

import argparse
import itertools
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import NearestNeighbors
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

import build_dataset as bd
import common as cm
import splits as sp

OUT = Path(__file__).resolve().parent / "out_det"
OUT.mkdir(exist_ok=True)
Q = 95
warnings.filterwarnings("ignore")


class Detector:
    def __init__(self, kind, seed=0):
        self.kind, self.seed = kind, seed

    def fit(self, X):
        self.sc = StandardScaler().fit(X)
        Z = self.sc.transform(X)
        k = self.kind
        if k in ("maha", "gmm"):
            self.pca = PCA(n_components=0.95, svd_solver="full", random_state=self.seed).fit(Z)
            P = self.pca.transform(Z)[:, :20]
            self.m = LedoitWolf().fit(P) if k == "maha" else \
                GaussianMixture(3, covariance_type="diag", random_state=self.seed).fit(P)
        elif k == "iforest":
            self.m = IsolationForest(n_estimators=300, random_state=self.seed).fit(Z)
        elif k == "ocsvm":
            self.m = OneClassSVM(nu=0.05, gamma="scale").fit(Z)
        elif k == "knn":
            self.m = NearestNeighbors(n_neighbors=5).fit(Z)
        elif k == "ae":
            n = Z.shape[1]
            self.m = MLPRegressor(hidden_layer_sizes=(64, 8, 64), alpha=1e-3, max_iter=400,
                                  early_stopping=True, random_state=self.seed).fit(Z, Z)
        return self

    def score(self, X):
        """Higher = more anomalous."""
        Z = np.clip(self.sc.transform(X), -50, 50)
        k = self.kind
        if k == "maha":
            return self.m.mahalanobis(self.pca.transform(Z)[:, :20])
        if k == "gmm":
            return -self.m.score_samples(self.pca.transform(Z)[:, :20])
        if k == "iforest":
            return -self.m.score_samples(Z)
        if k == "ocsvm":
            return -self.m.score_samples(Z)
        if k == "knn":
            return self.m.kneighbors(Z)[0].mean(1)
        if k == "ae":
            return ((self.m.predict(Z) - Z) ** 2).mean(1)


MODELS = ["maha", "gmm", "iforest", "ocsvm", "knn", "ae"]


def scores_oog_and_test(df, X, kind):
    train_g, test_g = sp.final_split()
    sp.check_split(df, train_g, test_g)
    tr = df[df.group.isin(train_g)]
    oog = pd.Series(np.nan, index=tr.index)
    for g in train_g:
        fit_on = tr[tr.group != g]
        oog[tr.group == g] = Detector(kind).fit(fit_on[X].to_numpy()).score(tr.loc[tr.group == g, X].to_numpy())
    te = df[df.group.isin(test_g)]
    st = pd.Series(Detector(kind).fit(tr[X].to_numpy()).score(te[X].to_numpy()), index=te.index)
    return tr.assign(score=oog), te.assign(score=st)


def object_decisions(tr, te, single):
    """Per scheme: (object scores for AUC, object predictions) for test, and oog false alarm."""
    t_win = np.percentile(tr.score, Q)
    out = {}

    def agg(d):
        g = d.groupby("object_id")
        frac = g.score.apply(lambda s: np.mean(s > t_win))
        return g.score.mean(), g.score.max(), frac

    mtr, xtr, ftr = agg(tr)
    mte, xte, fte = agg(te)
    if single:
        t = np.percentile(mtr, Q)
        out["single"] = (mte, mte > t, np.mean(mtr > t), mtr)
        return out
    for name, s_tr, s_te in [("mean", mtr, mte), ("max", xtr, xte)]:
        t = np.percentile(s_tr, Q)
        out[name] = (s_te, s_te > t, np.mean(s_tr > t), s_tr)
    out["majority"] = (fte, fte > 0.5, np.mean(ftr > 0.5), ftr)
    out["any"] = (fte, fte > 0, np.mean(ftr > 0), ftr)
    out["weighted"] = (fte, fte > 1 / 3, np.mean(ftr > 1 / 3), ftr)
    tm = np.percentile(mtr, Q)
    hy_te, hy_tr = (mte > tm) | (fte > 0.5), (mtr > tm) | (ftr > 0.5)
    out["hybrid"] = (fte + (mte > tm), hy_te, np.mean(hy_tr), ftr + (mtr > tm))
    return out


def evaluate(df, X, kind, L, ov, W, extra=None):
    tr, te = scores_oog_and_test(df, X, kind)
    objs = te.drop_duplicates("object_id").set_index("object_id")
    rows = []
    for scheme, (s, pred, oog_fa, s_tr) in object_decisions(tr, te, W == L).items():
        o = objs.loc[s.index]
        main = o.group.isin(cm.MAIN_TEST).to_numpy()
        y = (o.fault != "H").to_numpy().astype(int)
        # pooled: faults vs every unseen healthy object (S2-L4 + out-of-group training objects)
        sf = s.to_numpy()[y == 1]
        sh = np.concatenate([s.to_numpy()[main & (y == 0)], s_tr.to_numpy()])
        auc_pooled = cm.auc(np.r_[np.ones(len(sf)), np.zeros(len(sh))], np.r_[sf, sh])
        t10 = np.percentile(sh, 90)
        og = o.group.to_numpy()
        rec10 = np.mean([np.mean(s.to_numpy()[og == g] > t10) for g in sp.FAULT])
        det = pd.Series(pred.to_numpy(), index=o.index).groupby(o.group).mean()
        rec = det[sp.FAULT].mean()
        rows.append(dict(L=L, overlap=ov, W=W, model=kind, scheme=scheme, **(extra or {}),
                         auc=cm.auc(y[main], s.to_numpy()[main]), auc_pooled=auc_pooled,
                         recall_at_fa10_pooled=rec10,
                         recall_mean=rec, **{f"det_{g}": det[g] for g in sp.FAULT},
                         fa_S2L4=det["S2-L4"], fa_S1L4=det["S1-L4"], oog_fa=oog_fa,
                         bal_acc=(rec + 1 - det["S2-L4"]) / 2,
                         n_obj_test=len(o), n_win_train=len(tr)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(MODELS))
    a = ap.parse_args()
    rows = []
    for L, ov in itertools.product(bd.OBJ_L, bd.OVERLAP):
        for W in bd.WIN[L]:
            df = cm.load(L, ov, W)
            X = cm.cols(df)
            for kind in a.models.split(","):
                rows += evaluate(df, X, kind, L, ov, W)
            print(f"L{L} o{ov} W{W} done", flush=True)
            pd.DataFrame(rows).to_csv(OUT / "grid.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
