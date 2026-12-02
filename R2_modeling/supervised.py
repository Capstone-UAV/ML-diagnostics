"""S3 + S4: exploratory supervised models (Prissha's brief).

S3  Logistic regression, healthy vs faulty.
S4  SVM, 3 classes: healthy / prop fault / motor fault.

Folds: 4, fold i holds out S3-Li (its motor+prop pairing never trains).
Train = healthy S1, S2 L1 to L3 (subsampled to the faulty count) + the other 3 fault groups.
Test  = held fault group + S2-L4 healthy (main) ; S1-L4 reported separately (HTest003 drift).
Balance subsampling is repeated over 5 seeds and averaged.

Outputs in out_sup/.
"""
from __future__ import annotations

import itertools
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

import common as cm
import splits as sp

OUT = Path(__file__).resolve().parent / "out_sup"
OUT.mkdir(exist_ok=True)
SEEDS = range(5)
FEATSETS = {
    "both (default)": dict(),
    "mic only": dict(sensors=("mic",)),
    "accel only": dict(sensors=("ax", "ay", "az")),
    "both + gain-dependent": dict(gain_inv=False),
    "both + shaft rate": dict(with_f0=True),
}


def run_lr(df, X, C=0.1):
    rows, coefs = [], []
    for held, tr_g, te_g in sp.lofo_folds():
        sp.check_split(df, tr_g, te_g)
        te = df[df.group.isin(te_g)]
        main = te.group != cm.FLAGGED_GROUP
        for seed in SEEDS:
            tr = sp.balance_healthy(df, tr_g, seed)
            mdl = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=5000))
            mdl.fit(tr[X], cm.y_fault(tr))
            s = mdl.predict_proba(te[X])[:, 1]
            p = (s >= 0.5).astype(int)
            det = cm.detection_table(te, p)
            rows.append(dict(held=held, seed=seed,
                             auc_main=cm.auc(cm.y_fault(te[main]), s[main.to_numpy()]),
                             # control: two healthy holdout groups, should be ~0.5 if the score is fault-specific
                             auc_healthy_control=cm.auc((te.group[te.fault == "H"] == "S1-L4").astype(int),
                                                        s[(te.fault == "H").to_numpy()]),
                             # held fault vs the S2-L4 healthy group, same arm or not
                             same_arm=int(held[-1] == "4"),
                             fault_recall=det[held], false_alarm_S2L4=det["S2-L4"],
                             false_alarm_S1L4=det["S1-L4"]))
            coefs.append(pd.Series(mdl[-1].coef_[0], index=X, name=f"{held}_{seed}"))
    return pd.DataFrame(rows), pd.concat(coefs, axis=1)


def run_svm(df, X, kernel="rbf"):
    lab = {"H": 0, "PF": 1, "MF": 2}
    cms, rows = np.zeros((3, 3), int), []
    for held, tr_g, te_g in sp.lofo_folds():
        te = df[df.group.isin(te_g) & (df.group != cm.FLAGGED_GROUP)]
        for seed in SEEDS:
            tr = df[df.group.isin(tr_g)]
            f = tr[tr.fault != "H"]
            n_h = f.fault.value_counts().max()
            h = tr[tr.fault == "H"].sample(n=n_h, random_state=seed)
            tr = pd.concat([h, f])
            mdl = make_pipeline(StandardScaler(), SVC(kernel=kernel, C=1.0, gamma="scale",
                                                      class_weight="balanced"))
            mdl.fit(tr[X], tr.fault.map(lab))
            p = mdl.predict(te[X])
            yt = te.fault.map(lab).to_numpy()
            if seed == 0:
                cms += confusion_matrix(yt, p, labels=[0, 1, 2])
            heldm = (te.group == held).to_numpy()
            rows.append(dict(held=held, seed=seed, held_true=te[heldm].fault.iloc[0],
                             held_correct_type=np.mean(p[heldm] == yt[heldm]),
                             held_called_fault=np.mean(p[heldm] != 0),
                             healthy_S2L4_correct=np.mean(p[~heldm] == 0)))
    return pd.DataFrame(rows), cms


def main():
    # ---- S3 LR across object lengths and feature sets (no overlap, no inner window)
    allrows = []
    for L, (name, kw) in itertools.product([5, 8, 10, 15, 20, 30], FEATSETS.items()):
        df = cm.load(L, 0.0)
        X = cm.cols(df, **kw)
        r, coefs = run_lr(df, X)
        r["L"], r["featset"] = L, name
        allrows.append(r)
        if L == 10 and name == "both (default)":
            mc = coefs.mean(1).sort_values(key=np.abs, ascending=False)
            mc.to_csv(OUT / "lr_coef_L10.csv", header=["mean_std_coef"])
            per = r.groupby("held")[["auc_main", "auc_healthy_control", "fault_recall", "false_alarm_S2L4", "false_alarm_S1L4"]].mean()
            per.loc["mean"] = per.mean()
            per.to_csv(OUT / "lr_folds_L10.csv", float_format="%.3f")
            print("LR L=10 per fold\n", per.round(3).to_string())
            print("top LR coefficients\n", mc.head(15).round(3).to_string())
    lr = pd.concat(allrows)
    lr.to_csv(OUT / "lr_all.csv", index=False, float_format="%.4f")
    summ = lr.groupby(["featset", "L"])[["auc_main", "auc_healthy_control", "fault_recall", "false_alarm_S2L4", "false_alarm_S1L4"]].mean()
    summ.to_csv(OUT / "lr_summary.csv", float_format="%.3f")
    print(summ.round(3).to_string())

    fig, axs = plt.subplots(1, 3, figsize=(16, 4.5))
    for name in FEATSETS:
        s = summ.loc[name]
        axs[0].plot(s.index, s.auc_main, marker="o", label=name)
        axs[1].plot(s.index, s.fault_recall, marker="o", label=name)
        axs[2].plot(s.index, s.false_alarm_S2L4, marker="o", label=name)
    for ax, t in zip(axs, ["AUC (held fault vs S2-L4)", "Held-out fault recall @0.5", "False alarm S2-L4 @0.5"]):
        ax.set_title(t); ax.set_xlabel("object length L (s)"); ax.set_ylim(-0.02, 1.02); ax.grid(alpha=0.3)
    axs[0].legend(fontsize=8)
    fig.suptitle("S3 logistic regression, mean over 4 leave-one-fault-location-out folds x 5 balance seeds")
    fig.tight_layout(); fig.savefig(OUT / "lr_vs_length.png", dpi=110); plt.close(fig)

    # ---- S4 SVM 3-class at L = 10
    df = cm.load(10, 0.0)
    for kernel in ["rbf", "linear"]:
        for name in ["both (default)", "mic only", "accel only"]:
            r, cmat = run_svm(df, cm.cols(df, **FEATSETS[name]), kernel)
            r.to_csv(OUT / f"svm_{kernel}_{name.split()[0]}.csv", index=False, float_format="%.3f")
            print(f"\nSVM {kernel} {name}\n", r.groupby(["held", "held_true"]).mean(numeric_only=True)
                  .drop(columns="seed").round(2).to_string())
            print("confusion (rows true H/PF/MF, cols pred), seed 0, summed over folds:\n", cmat)
            if kernel == "rbf" and name == "both (default)":
                np.savetxt(OUT / "svm_rbf_confusion.csv", cmat, fmt="%d", delimiter=",")


if __name__ == "__main__":
    main()
