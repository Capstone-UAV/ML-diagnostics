"""S2: build window-level feature tables for a grid of (object length, object overlap, window).

Each row = one inner window of one input object. Columns:
  object metadata (object_id, group, fault, k, ...), win (window index),
  handcrafted features  C{1,2,3}_{mic,ax,ay,az}_<feature>
  order spectra         os_C{1,2,3}_{mic,ax,ay,az}_<i>  (only with --spectra)
A window equal to the object length (W = L) means "no inner window".

Run:  python build_dataset.py              (default grid)
      python build_dataset.py --check      (pairing / leakage checks only)
"""
from __future__ import annotations

import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

import features as ft
import objects as ob
import r2_data as rd
import splits as sp

OUT = Path(__file__).resolve().parent / "out_data"
OBJ_L = [5, 8, 10, 15, 20, 30]
OVERLAP = [0.0, 0.5]
WIN = {5: [5, 2, 3], 8: [8, 3, 5], 10: [10, 3, 5, 8], 15: [15, 5, 10], 20: [20, 5, 10], 30: [30, 5, 10, 20]}
WIN_STEP = 1.0


def featurize(objs: pd.DataFrame, runs: dict, W: float, spectra: bool) -> pd.DataFrame:
    rows = []
    for obj in objs.itertuples():
        data = ob.object_data(obj, runs)
        for wi, (ws, wl) in enumerate(ob.windows(obj.L, W, WIN_STEP)):
            row = {"object_id": obj.object_id, "win": wi, "win_start": ws, "W": wl}
            for c, (mic, acc) in data.items():
                m0, m1 = int(round(ws * rd.MIC_FS)), int(round((ws + wl) * rd.MIC_FS))
                a0, a1 = int(round(ws * rd.ACC_FS)), int(round((ws + wl) * rd.ACC_FS))
                mseg, aseg = mic[m0:m1], acc[a0:a1]
                row.update(ft.segment_features(mseg, aseg, c))
                if spectra:
                    f0 = row[f"{c}_mic_f0_hz"]
                    for name, x, fs in [("mic", mseg, rd.MIC_FS), ("ax", aseg[:, 0], rd.ACC_FS),
                                        ("ay", aseg[:, 1], rd.ACC_FS), ("az", aseg[:, 2], rd.ACC_FS)]:
                        for i, v in enumerate(ft.order_spectrum(x, fs, f0)):
                            row[f"os_{c}_{name}_{i:03d}"] = v
            rows.append(row)
    feats = pd.DataFrame(rows)
    return objs.merge(feats, on="object_id")


def checks(m, runs) -> pd.DataFrame:
    """Pairing and leakage checks. Returns a per-run alignment table."""
    al = []
    for r in m.itertuples():
        run = runs[r.file_id]
        al.append(dict(file_id=r.file_id, group=r.group, condition=r.condition,
                       usable_s=run.duration, mic_acc_start_diff_ms=1e3 * (run.mic_t0 - run.acc_t0),
                       mic_n=len(run.mic), acc_n=len(run.acc),
                       len_ratio=(len(run.mic) / rd.MIC_FS) / (len(run.acc) / rd.ACC_FS)))
    al = pd.DataFrame(al)
    assert (al.mic_acc_start_diff_ms.abs() < 1.0).all(), "mic/accel slice start differs by >= 1 ms"
    assert (al.len_ratio.sub(1).abs() < 1e-3).all()
    objs = ob.build_objects(m, runs, 10, 0.0)
    tr, te = sp.final_split(); sp.check_split(objs, tr, te)
    for held, tr, te in sp.lofo_folds():
        sp.check_split(objs, tr, te)
        b = sp.balance_healthy(objs, tr)
        assert (b.fault == "H").sum() == (b.fault != "H").sum(), held
    # object k of each condition starts at the same offset and the slices have equal length
    o = objs.iloc[3]
    d = ob.object_data(o, runs)
    assert len({len(v[0]) for v in d.values()}) == 1 and len({len(v[1]) for v in d.values()}) == 1
    print("checks passed: alignment < 1 ms per run, no group / motor+prop leakage, balanced LOFO folds")
    return al


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--spectra", action="store_true", help="also store order spectra (large)")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    m = rd.manifest()
    runs = rd.load_all(m)
    al = checks(m, runs)
    al.to_csv(OUT / "alignment_check.csv", index=False, float_format="%.4f")

    counts = []
    for L, ov in itertools.product(OBJ_L, OVERLAP):
        objs = ob.build_objects(m, runs, L, ov)
        c = objs.groupby("group").size().rename(f"L{L}_o{ov:g}")
        counts.append(c)
    counts = pd.concat(counts, axis=1).fillna(0).astype(int)
    counts.loc["TOTAL healthy train"] = counts.loc[sp.HEALTHY_TRAIN].sum()
    counts.loc["TOTAL healthy test"] = counts.loc[sp.HEALTHY_TEST].sum()
    counts.loc["TOTAL fault"] = counts.loc[sp.FAULT].sum()
    counts.to_csv(OUT / "object_counts.csv")
    print(counts.to_string())
    if a.check:
        return

    for L, ov in itertools.product(OBJ_L, OVERLAP):
        objs = ob.build_objects(m, runs, L, ov)
        for W in WIN[L]:
            f = OUT / f"feat_L{L}_o{ov:g}_W{W}.pkl"
            if f.exists():
                continue
            df = featurize(objs, runs, W, a.spectra and W == L)
            df.to_pickle(f)
            print(f.name, df.shape, flush=True)


if __name__ == "__main__":
    main()
