"""Why retraining with Setup 5 lowers motor-fault detection, plus a fair pairings curve. Diagnosis only:
PC-count sweeps look at the fault labels, so nothing here is used to choose a model. Outputs in out_setup5/.

W1  Add Setup 5 groups to the r2 pool one at a time / in pairs.
W2  Number of principal components kept, r2 vs r3 pool; results at fixed PC counts (same for both pools).
W3  Fair pairings curve: each healthy pairing is held out in turn, models use n of the other 8, and the
    held pairing alone is compared with the faults (test mix never changes with n).
W4  S2-L3 vs S5-L3, per throttle, and where the S5-L4 alarm sits in the run.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

import common as cm
import setup5 as s5
from setup5 import FAULT, L4_MAIN, MOTOR, PROP, R2, R3, S5, frac, save


class Maha:
    """Same as detect.Detector('maha') but with a fixed PC count."""
    def __init__(self, k):
        self.k = k

    def fit(self, X):
        self.sc = StandardScaler().fit(X)
        Z = self.sc.transform(X)
        self.pca = PCA(n_components=self.k, svd_solver="full").fit(Z)
        self.m = LedoitWolf().fit(self.pca.transform(Z))
        return self

    def score(self, X):
        return self.m.mahalanobis(self.pca.transform(np.clip(self.sc.transform(X), -50, 50)))


def evaluate(make, tr, w, X, pool):
    f = lambda gs: make().fit(tr[tr.group.isin(gs)][X].to_numpy())
    o = np.concatenate([f([g for g in pool if g != h]).score(tr[tr.group == h][X].to_numpy()) for h in pool])
    t = float(np.percentile(o, 90))
    v = s5.vote(f(pool), w, X, L4_MAIN + FAULT, t)
    fa = v[v.group.isin(FAULT)]
    h = v[v.group.isin(L4_MAIN)]
    return dict(cutoff=t, faults=frac(fa), prop=frac(fa[fa.group.isin(PROP)]), motor=frac(fa[fa.group.isin(MOTOR)]),
                FA_L4=frac(h), med_MF1=v[v.group == "S3-L3"].score.median(), med_MF2=v[v.group == "S3-L4"].score.median(),
                med_L4=h.score.median(),
                auc=cm.auc(np.r_[np.ones(len(fa)), np.zeros(len(h))], np.r_[fa.score, h.score]))


def main():
    b, tr, w = s5.tables()
    X = cm.cols(b)
    std = lambda: s5.dt.Detector("maha")

    rows = []
    for r in range(4):
        for add in itertools.combinations(S5, r):
            pool = R2 + list(add)
            d = std().fit(tr[tr.group.isin(pool)][X].to_numpy())
            rows.append(dict(added="+".join(add) or "none", n_pc=min(20, d.pca.n_components_), **evaluate(std, tr, w, X, pool)))
    save(pd.DataFrame(rows), "w1_add_one.csv")

    rows = []
    for k in (4, 6, 8, 10, 12, 15, 20, 30):
        for nm, pool in [("r2", R2), ("r3", R3)]:
            rows.append(dict(k=k, pool=nm, **evaluate(lambda: Maha(k), tr, w, X, pool)))
    save(pd.DataFrame(rows), "w2_fixed_pcs.csv")

    rows = []
    faults = b[b.group.isin(FAULT)]
    for h in R3:
        hx = b[b.group == h]
        others = [g for g in R3 if g != h]
        for n in range(2, 9):
            for sub in itertools.combinations(others, n):
                d = s5.fit(b, X, sub)
                sh, sf = d.score(hx[X].to_numpy()), d.score(faults[X].to_numpy())
                mot = faults.group.isin(MOTOR).to_numpy()
                a = lambda x: cm.auc(np.r_[np.ones(len(x)), np.zeros(len(sh))], np.r_[x, sh])
                rows.append(dict(hold=h, n=n, auc=a(sf), auc_prop=a(sf[~mot]), auc_motor=a(sf[mot]),
                                 med_healthy=np.median(sh), med_fault=np.median(sf)))
    r = pd.DataFrame(rows)
    by = r.groupby(["n", "hold"]).mean(numeric_only=True).reset_index()   # equal weight per held pairing
    save(by.groupby("n").mean(numeric_only=True).reset_index(), "w3_fair_curve.csv")
    save(by.pivot(index="hold", columns="n", values="auc").reset_index(), "w3_by_held.csv")

    rows = []
    for c in ("C1", "C2", "C3"):
        x = cm.cols(b, conds=(c,))
        for nm, pool, gs in [("r2 OOG", R2, ["S2-L3"]), ("r2 frozen", R2, ["S5-L3"]), ("r3 OOG", R3, ["S2-L3", "S5-L3"])]:
            for g in gs:
                p = [q for q in pool if q != g]
                rows.append(dict(cond=c, model=nm, group=g, median=s5.score(s5.fit(b, x, p), b, x, [g]).score.median()))
    save(pd.DataFrame(rows), "w4_ph3_arm3.csv")
    for g in ("S5-L4", "S2-L4", "S1-L4"):
        o = pd.read_csv(s5.OUT / "objects_r2.csv")
        print(g, o[o.group == g][["start_s", "score"]].round(1).to_numpy().tolist())
    d6 = s5.fit(tr, X, R2)
    z = s5.score(d6, b, X, ["S2-L3"])
    print("S2-L3 in-sample median", z.score.median())


if __name__ == "__main__":
    main()
