"""S5: how separable is the data without labels?

All 12 groups, objects of L = 10 s, no overlap, no inner window.
Feature views: handcrafted (default gain-invariant), accel only, mic only, order spectra.
Clusterers: k-means, GMM, Ward agglomerative, k = 2 and 3.
Each clustering is scored (ARI, NMI) against several labelings:
  fault2 (H vs F), fault3 (H / PF / MF), group (setup-location), arm, setup.
If clusters follow arm or setup more than fault, the dominant structure is
not the fault.
Outputs in out_clu/.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

import common as cm

OUT = Path(__file__).resolve().parent / "out_clu"
OUT.mkdir(exist_ok=True)


def embed(X, n=10):
    Z = StandardScaler().fit_transform(X)
    return PCA(n_components=min(n, Z.shape[1]), random_state=0).fit_transform(Z)


def main():
    df = cm.load(10, 0.0)
    labels = {"fault2": (df.fault != "H").astype(int), "fault3": df.fault, "group": df.group,
              "arm": df.arm, "setup": df.setup}
    views = {"handcrafted (default)": cm.cols(df), "accel only": cm.cols(df, sensors=("ax", "ay", "az")),
             "mic only": cm.cols(df, sensors=("mic",)), "order spectra": cm.cols(df, spectra=True)}
    rows = []
    embs = {}
    for vname, X in views.items():
        Z = embed(df[X].to_numpy())
        embs[vname] = Z
        sil = {k: silhouette_score(Z, v) for k, v in labels.items()}
        for k in (2, 3):
            algs = {"kmeans": KMeans(k, n_init=20, random_state=0).fit_predict(Z),
                    "gmm": GaussianMixture(k, n_init=5, random_state=0).fit_predict(Z),
                    "ward": AgglomerativeClustering(k).fit_predict(Z)}
            for a, c in algs.items():
                r = dict(view=vname, k=k, algo=a)
                for ln, lv in labels.items():
                    r[f"ARI_{ln}"] = adjusted_rand_score(lv, c)
                    r[f"NMI_{ln}"] = normalized_mutual_info_score(lv, c)
                rows.append(r)
        rows.append(dict(view=vname, k="silhouette of true labels", algo="-",
                         **{f"ARI_{k}": v for k, v in sil.items()}))
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "cluster_scores.csv", index=False, float_format="%.3f")
    show = ["view", "k", "algo", "ARI_fault2", "ARI_fault3", "ARI_group", "ARI_arm", "ARI_setup"]
    print(res[show].round(2).to_string())

    # pictures: PCA and t-SNE coloured by class and by arm
    mk = {"H": "o", "PF": "^", "MF": "s"}
    for vname, Z in embs.items():
        T = TSNE(2, perplexity=20, random_state=0, init="pca").fit_transform(Z)
        fig, axs = plt.subplots(1, 4, figsize=(22, 5))
        for col, (P, title) in enumerate([(Z[:, :2], "PCA"), (T, "t-SNE")]):
            ax = axs[col]
            for f in ["H", "PF", "MF"]:
                s = (df.fault == f).to_numpy()
                ax.scatter(P[s, 0], P[s, 1], marker=mk[f], s=18, alpha=0.7, label=f)
            s4 = (df.group == cm.FLAGGED_GROUP).to_numpy()
            ax.scatter(P[s4, 0], P[s4, 1], facecolors="none", edgecolors="k", s=40, lw=0.6, label="S1-L4 (flagged)")
            ax.set_title(f"{title}, by class"); ax.legend(fontsize=7)
            ax = axs[col + 2]
            for arm in [1, 2, 3, 4]:
                for f in ["H", "PF", "MF"]:
                    s = ((df.arm == arm) & (df.fault == f)).to_numpy()
                    if s.any():
                        ax.scatter(P[s, 0], P[s, 1], marker=mk[f], s=18, alpha=0.7, color=f"C{arm - 1}",
                                   label=f"arm {arm} {f}")
            ax.set_title(f"{title}, by arm (marker = class)"); ax.legend(fontsize=6, ncol=2)
        fig.suptitle(f"S5 clustering view: {vname}, L = 10 s objects")
        fig.tight_layout(); fig.savefig(OUT / f"embed_{vname.split()[0]}.png", dpi=100); plt.close(fig)


if __name__ == "__main__":
    main()
