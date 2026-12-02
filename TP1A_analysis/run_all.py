"""Run the full TP1A analysis.

Usage:
    python run_all.py "<path to DATA/10-14-2026_TP1A>" "<output folder>"

Writes metrics.json, sensitivity.json and the explorer CSVs into the output folder.
Original recordings are only read, never changed.
Needs: numpy, pandas, scipy, scikit-learn.
"""
import json
import os
import sys

import tp1a_metrics as tm
from tp1a_core import band_edges

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)

# 1. main scoring
tm.main(root, os.path.join(out, "metrics.json"))

# 2. robustness: rerun the scoring with different analysis settings
configs = [("base", 1.0, 0.5, 0.6, 24), ("win0.5", 0.5, 0.25, 0.6, 24), ("win2", 2.0, 1.0, 0.6, 24),
           ("bands16", 1.0, 0.5, 0.6, 16), ("bands32", 1.0, 0.5, 0.6, 32), ("train0.5", 1.0, 0.5, 0.5, 24)]
res = {}
for name, w, h, tf, nb in configs:
    tm.WIN_S, tm.HOP_S, tm.TRAIN_FRAC = w, h, tf
    tm.MIC_EDGES, tm.ACC_EDGES = band_edges(60, 2950, nb), band_edges(10, 990, nb)
    m = tm.main(root, os.path.join(out, f"sens_{name}.json"))
    summ = {}
    for s in ["M1", "M2", "M3", "M4", "V1", "V2", "V3", "V4"]:
        r = m["separation"][s]
        worst = min(min(r[c]["dprime_B"], r[c]["dprime_C"]) for c in ["C1", "C2", "C3"])
        pooled = min(r["pooled"]["dprime_B"], r["pooled"]["dprime_C"])
        summ[s] = (round(worst, 1), round(pooled, 1), round(r["pooled"]["bal_acc_3class"], 2))
    res[name] = summ
    print(name, summ, flush=True)
json.dump(res, open(os.path.join(out, "sensitivity.json"), "w"))

# 3. explorer datasets
os.system(f'"{sys.executable}" make_datasets.py "{root}" "{os.path.join(out, "metrics.json")}" '
          f'"{os.path.join(out, "sensitivity.json")}" "{os.path.join(out, "explorer_csv")}"')
