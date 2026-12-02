"""Export the agreed detector for real-time use (Abhishek 2026-11-18).

Same model as holdout_final.py: Mahalanobis (StandardScaler -> PCA 95% -> first 20 PCs -> Ledoit-Wolf),
gain-invariant features, mic + accel, C1 + C2 + C3, fitted on healthy S1 + S2 L1 to L3,
10 s objects with 50% overlap. Cutoff = 90th pct of out-of-group training scores.
Real-time verdict: 20 s per condition, 3 windows (0-10, 5-15, 10-20 s), median score > cutoff.

Saved as plain numpy arrays (no pickle, no sklearn needed at run time):
  out_export/aerosense_r2_v1.npz   scaler, PCA, Ledoit-Wolf arrays
  out_export/aerosense_r2_v1.json  feature order, cutoff, settings, provenance
The script checks that the numpy-only scorer reproduces sklearn's scores.
"""
from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

import numpy as np

import common as cm
import detect as dt
import splits as sp

OUT = Path(__file__).resolve().parent / "out_export"
OUT.mkdir(exist_ok=True)
NAME = "aerosense_r2_v1"
Q = 90
N_PC = 20


def numpy_score(Xraw, a):
    Z = np.clip((Xraw - a["scaler_mean"]) / a["scaler_scale"], -50, 50)
    P = ((Z - a["pca_mean"]) @ a["pca_components"].T)[:, :N_PC]
    d = P - a["lw_location"]
    return np.einsum("ij,jk,ik->i", d, a["lw_precision"], d)


def main():
    df = cm.load(10, 0.5)
    X = cm.cols(df)
    tr = df[df.group.isin(sp.HEALTHY_TRAIN)]
    oog = np.concatenate([dt.Detector("maha").fit(tr[tr.group != g][X].to_numpy())
                          .score(tr[tr.group == g][X].to_numpy()) for g in sp.HEALTHY_TRAIN])
    cutoff = float(np.percentile(oog, Q))
    m = dt.Detector("maha").fit(tr[X].to_numpy())
    arrays = dict(scaler_mean=m.sc.mean_, scaler_scale=m.sc.scale_, pca_mean=m.pca.mean_,
                  pca_components=m.pca.components_, lw_location=m.m.location_, lw_precision=m.m.precision_)
    np.savez(OUT / f"{NAME}.npz", **arrays)

    te = df[df.group.isin(sp.HEALTHY_TEST + sp.FAULT)][X].to_numpy()
    ref, mine = m.score(te), numpy_score(te, arrays)
    err = float(np.max(np.abs(ref - mine) / (np.abs(ref) + 1e-9)))
    assert err < 1e-6, err

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    meta = dict(
        name=NAME, created=str(date.today()), source_repo="Capstone-UAV/ML-diagnostics",
        source_branch="feature/r2-modeling", source_commit=commit,
        training="healthy S1 + S2, locations L1 to L3 (r2 release 2026-11-07); 10 s objects, 50% overlap",
        model="StandardScaler -> clip +-50 -> PCA 95% var -> first 20 PCs -> Ledoit-Wolf squared Mahalanobis",
        features=X, n_pc=N_PC, cutoff=cutoff, cutoff_rule=f"OOG {Q}th percentile of healthy training scores",
        conditions=["C1", "C2", "C3"], mic_fs=5000.0, acc_fs=2000.0, n_blades=3,
        object_s=20.0, window_s=10.0, window_starts_s=[0.0, 5.0, 10.0], vote="median of window scores > cutoff",
        spinup_trim_s=1.0, check_max_rel_err=err,
        holdout_result="main test (S2-L4 + S3): 24/28 faults caught, 0/16 false alarms; S1-L4 7/16 false alarms",
    )
    (OUT / f"{NAME}.json").write_text(json.dumps(meta, indent=1))
    print(f"cutoff {cutoff:.3f}, {len(X)} features, numpy vs sklearn max rel err {err:.1e}")


if __name__ == "__main__":
    main()
