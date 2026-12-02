"""S7: why does the best configuration win, and why these parameters?

Reads out_det/grid.csv (S6) and adds ablations for the chosen model.
  fig_length.png      pooled AUC vs object length, per model (no inner window), overlap 0 vs 0.5
  fig_windows.png     window size and decision scheme, per object length, chosen model
  ablation.csv/.png   which sensors, which conditions, gain-dependent level, shaft rate, order spectra
  group_scores.csv    per-group anomaly score medians (shows hardware vs fault spread)
  ci.csv              bootstrap 95% CI of pooled AUC for the main configurations
Primary metric: pooled AUC (faults vs S2-L4 + out-of-group healthy). Secondary: recall at
10% pooled false alarm. The S1-L4 false-alarm rate is reported separately (HTest003 drift).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as cm
import detect as dt
import splits as sp

OUT = Path(__file__).resolve().parent / "out_why"
OUT.mkdir(exist_ok=True)


def pooled_scores(df, X, kind):
    """Object-level (W = L) pooled healthy and fault scores for bootstrap."""
    tr, te = dt.scores_oog_and_test(df, X, kind)
    mtr = tr.groupby("object_id").agg(score=("score", "mean"), group=("group", "first"))
    mte = te.groupby("object_id").agg(score=("score", "mean"), group=("group", "first"),
                                      fault=("fault", "first"))
    h = pd.concat([mtr, mte[mte.group == "S2-L4"][["score", "group"]]])
    f = mte[mte.fault != "H"][["score", "group"]]
    return pd.concat([h.assign(y=0), f.assign(y=1)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None, help="model for ablations (default: best pooled AUC at W = L)")
    ap.add_argument("--L", type=float, default=None)
    a = ap.parse_args()
    g = pd.read_csv(Path(__file__).resolve().parent / "out_det" / "grid.csv")
    single = g[g.scheme == "single"]

    # ---- 1. object length, per model, overlap 0 vs 0.5
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.8), sharey=True)
    for ax, ov in zip(axs, [0.0, 0.5]):
        for mdl, d in single[single.overlap == ov].groupby("model"):
            d = d.sort_values("L")
            ax.plot(d.L, d.auc_pooled, marker="o", label=mdl)
        ax.axhline(0.5, color="grey", lw=0.8, ls="--")
        ax.set_title(f"object overlap {ov:g}: pooled AUC, no inner window")
        ax.set_xlabel("object length L (s)"); ax.grid(alpha=0.3)
    axs[0].set_ylabel("pooled AUC"); axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / "fig_length.png", dpi=110); plt.close(fig)

    best = single.sort_values(["auc_pooled", "recall_at_fa10_pooled"], ascending=False).iloc[0]
    model = a.model or best.model
    L = a.L or best.L
    print("best no-window config:\n", best[["L", "overlap", "model", "auc_pooled", "recall_at_fa10_pooled",
                                           "fa_S2L4", "fa_S1L4"]].to_string())

    # ---- 2. windows and voting for the chosen model
    gm = g[(g.model == model) & (g.overlap == 0.0)]
    Ls = sorted(gm.L.unique())
    fig, axs = plt.subplots(1, len(Ls), figsize=(4 * len(Ls), 4.5), sharey=True)
    for ax, l in zip(axs, Ls):
        d = gm[gm.L == l]
        lab = [f"W{w:g} {s}" if s != "single" else "no window" for w, s in zip(d.W, d.scheme)]
        ax.barh(lab, d.auc_pooled, color=["k" if s == "single" else "C0" for s in d.scheme])
        ax.axvline(0.5, color="grey", lw=0.8, ls="--"); ax.set_title(f"L = {l:g} s"); ax.tick_params(labelsize=7)
    fig.suptitle(f"{model}: pooled AUC by inner window and decision scheme (overlap 0)")
    fig.tight_layout(); fig.savefig(OUT / "fig_windows.png", dpi=110); plt.close(fig)
    tab = gm.pivot_table(index=["L", "W"], columns="scheme", values="auc_pooled")
    tab.to_csv(OUT / "windows_table.csv", float_format="%.3f")
    print(tab.round(2).to_string())

    # ---- 3. ablations at chosen model and L (no window, overlap 0)
    df = cm.load(int(L), 0.0)
    abl = {
        "all (default)": cm.cols(df),
        "mic only": cm.cols(df, sensors=("mic",)),
        "accel only": cm.cols(df, sensors=("ax", "ay", "az")),
        "accel z only": cm.cols(df, sensors=("az",)),
        "C1 only": cm.cols(df, conds=("C1",)),
        "C2 only": cm.cols(df, conds=("C2",)),
        "C3 only": cm.cols(df, conds=("C3",)),
        "C1+C2": cm.cols(df, conds=("C1", "C2")),
        "+ gain-dependent level": cm.cols(df, gain_inv=False),
        "+ shaft rate": cm.cols(df, with_f0=True),
        "order spectra instead": cm.cols(df, spectra=True),
    }
    rows = []
    for name, X in abl.items():
        r = dt.evaluate(df, X, model, L, 0.0, L, extra={"ablation": name, "n_feat": len(X)})[0]
        rows.append(r)
    ab = pd.DataFrame(rows)
    keep = ["ablation", "n_feat", "auc_pooled", "recall_at_fa10_pooled", "auc",
            "det_S3-L1", "det_S3-L2", "det_S3-L3", "det_S3-L4", "fa_S2L4", "fa_S1L4"]
    ab[keep].to_csv(OUT / "ablation.csv", index=False, float_format="%.3f")
    print(ab[keep].round(2).to_string())
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(ab.ablation, ab.auc_pooled); ax.axvline(0.5, color="grey", ls="--")
    ax.set_xlabel("pooled AUC"); ax.set_title(f"Ablations: {model}, L = {L:g} s, no window")
    ax.invert_yaxis(); fig.tight_layout(); fig.savefig(OUT / "ablation.png", dpi=110); plt.close(fig)

    # ---- 4. per-group score spread (hardware vs fault)
    tr, te = dt.scores_oog_and_test(df, cm.cols(df), model)
    gs = pd.concat([tr.assign(role="healthy, unseen in that fit"), te.assign(role="test")])
    gs = gs.groupby(["role", "group"]).agg(motor=("motor", "first"), prop=("prop", "first"),
                                          fault=("fault", "first"), median_score=("score", "median"))
    gs.to_csv(OUT / "group_scores.csv", float_format="%.3f")
    print(gs.round(2).to_string())

    # ---- 5. bootstrap CI of pooled AUC, top configs
    ci = []
    for mdl in single.model.unique():
        for l in [5, 10, 15, 20]:
            d = cm.load(l, 0.0)
            ps = pooled_scores(d, cm.cols(d), mdl)
            lo, hi = cm.bootstrap_auc(ps.y, ps.score, ps.group, n=500)
            # group jackknife: drop one whole group at a time (between-hardware uncertainty)
            jk = [cm.auc(ps.y[ps.group != gg], ps.score[ps.group != gg]) for gg in ps.group.unique()]
            ci.append(dict(model=mdl, L=l, auc_pooled=cm.auc(ps.y, ps.score), boot_lo=lo, boot_hi=hi,
                           jackknife_min=np.nanmin(jk), jackknife_max=np.nanmax(jk)))
    ci = pd.DataFrame(ci)
    ci.to_csv(OUT / "ci.csv", index=False, float_format="%.3f")
    print(ci.round(2).to_string())


if __name__ == "__main__":
    main()
