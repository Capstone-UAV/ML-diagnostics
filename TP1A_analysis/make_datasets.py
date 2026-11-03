"""Build the explorer's datasets (CSV) from the TP1A recordings and metrics.json."""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.signal import welch

from tp1a_core import (ACC_FS, ACC_IDS, ADC_MAX, ADC_MIN, BLOCKS, CONDS, MIC_DESC, MIC_IDS,
                       find_recordings, load_recording, steady_segments)

root, metrics_path, sens_path, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
M = json.load(open(metrics_path))
S = json.load(open(sens_path))
recs = find_recordings(root)

# ---------------------------------------------------------------- scoreboard
rows = []
for s in MIC_IDS + ACC_IDS:
    q = [M["quality"][f"{s}|{b}|{c}"] for b in "ABC" for c in ("C1", "C2", "C3")]
    sep = M["separation"][s]
    w = [S[k][s][0] for k in S]
    p = [S[k][s][1] for k in S]
    a = [S[k][s][2] for k in S]
    r = {
        "sensor": s,
        "kind": "Microphone" if s.startswith("M") else "Vibration",
        "position": MIC_DESC.get(s, "Pending photo"),
        "sat_C1_pct": round(np.mean([M["quality"][f"{s}|{b}|C1"]["clip_pct"] for b in "ABC"]), 1),
        "sat_C2_pct": round(np.mean([M["quality"][f"{s}|{b}|C2"]["clip_pct"] for b in "ABC"]), 1),
        "sat_C3_pct": round(np.mean([M["quality"][f"{s}|{b}|C3"]["clip_pct"] for b in "ABC"]), 1),
        "snr_db": round(np.mean([x["snr_db"] for x in q]), 1),
        "tone_db": round(np.mean([x["tone_db"] for x in q]), 1),
        "quiet_noise_counts": round(M["noise_floor"]["noise_std_counts"][s], 1),
        "auc_prop_min": round(min(sep[c]["auc_B"] for c in ("C1", "C2", "C3")), 2),
        "auc_motor_min": round(min(sep[c]["auc_C"] for c in ("C1", "C2", "C3")), 2),
        "sep_pooled_mean": round(float(np.mean(p)), 1),
        "sep_worst_cond_mean": round(float(np.mean(w)), 1),
        "acc3_mean": round(float(np.mean(a)), 2),
        "acc3_min": round(float(np.min(a)), 2),
        "acc3_max": round(float(np.max(a)), 2),
    }
    rows.append(r)
sb = pd.DataFrame(rows)
rank = {"M4": 1, "M3": 2, "M2": 3, "M1": 4, "V3": 1, "V4": 2, "V1": 3, "V2": 4}
verdict = {
    "M4": "Pick (provisional). Least airflow; clean at C1, still saturates at C2/C3 until gain is lowered",
    "M3": "Backup. Saturates over a third of the time even at C1",
    "M2": "Saturated almost always. Retest after gain fix: its prop-fault separation may be real",
    "M1": "Saturated almost always, even at lowest throttle. Not usable as mounted",
    "V3": "Pick. Best fault separation in every analysis setting; quietest and cleanest tones",
    "V4": "Close second. Weakest at C3",
    "V1": "Close behind. Noisiest at rest",
    "V2": "Close behind. Lowest 3-class accuracy of the four in most settings",
}
sb["rank"] = sb.sensor.map(rank)
sb["verdict"] = sb.sensor.map(verdict)
sb.to_csv(f"{out}/scoreboard.csv", index=False)

# ---------------------------------------------------------------- separation per condition
rows = []
for s, res in M["separation"].items():
    for scope, r in res.items():
        rows.append({"sensor": s, "base": s[:2], "axis": s[2:] or "all", "scope": scope,
                     "auc_prop": round(r["auc_B"], 3), "auc_motor": round(r["auc_C"], 3),
                     "sep_prop": round(r["dprime_B"], 2), "sep_motor": round(r["dprime_C"], 2),
                     "acc3": round(r["bal_acc_3class"], 3)})
pd.DataFrame(rows).to_csv(f"{out}/separation.csv", index=False)

# ---------------------------------------------------------------- sensitivity
rows = []
names = {"base": "1 s windows, 24 bands", "win0.5": "0.5 s windows", "win2": "2 s windows",
         "bands16": "16 bands", "bands32": "32 bands", "train0.5": "Train on first 50%"}
for k, v in S.items():
    for s, (w, p, a) in v.items():
        rows.append({"setting": names[k], "sensor": s, "sep_worst_cond": w, "sep_pooled": p, "acc3": a})
pd.DataFrame(rows).to_csv(f"{out}/sensitivity.csv", index=False)

# ---------------------------------------------------------------- C4 flags
rows = [{"sensor": s, "block": b, "flagged_pct": round(v, 1)} for s, d in M["c4_flag_rate_pct"].items() for b, v in d.items()]
pd.DataFrame(rows).to_csv(f"{out}/c4_flags.csv", index=False)

# ---------------------------------------------------------------- per-recording datasets
runs, spec, sgram, level, wave, track = [], [], [], [], [], []
FBINS_MIC = np.geomspace(30, 3000, 180)
FBINS_ACC = np.geomspace(5, 1000, 160)


def resample_psd(f, P, grid):
    out_ = []
    edges = np.sqrt(grid[:-1] * grid[1:])
    edges = np.r_[grid[0] / 1.03, edges, grid[-1] * 1.03]
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (f >= lo) & (f < hi)
        v = P[s].mean() if s.any() else np.interp(np.sqrt(lo * hi), f, P)
        out_.append(10 * np.log10(v + 1e-12))
    return np.array(out_)


for rec in recs:
    d = load_recording(rec)
    seg = steady_segments(d, rec["cond"])
    b, c = rec["block"], rec["cond"]
    run = f"{b}-{c}"
    rp = M["rpm"][f"{b}_{c}"]
    fs = d["mic_fs"]
    sa, sm = seg["acc"]["steady"], seg["mic"]["steady"]
    runs.append({"run": run, "block": b, "block_name": BLOCKS[b], "cond": c, "cond_name": CONDS[c],
                 "rot_hz": round(rp["rot_hz"], 2), "rpm": round(rp["rpm"]), "bpf_hz": round(3 * rp["rot_hz"], 1),
                 "rot_spread_hz": round(rp["rot_std"], 2),
                 "mic_rate_hz": round(fs, 1), "mic_rate_label_hz": 8000,
                 "length_s": round(d["acc"]["V1"].shape[1] / ACC_FS, 1),
                 "steady_start_s": round(sa[0] / ACC_FS, 2), "steady_end_s": round(sa[1] / ACC_FS, 2),
                 "mic_steady_start_s": round(sm[0] / fs, 2), "mic_steady_end_s": round(sm[1] / fs, 2),
                 "on_start_s": round(seg["acc"]["on"][0] / ACC_FS, 2), "on_end_s": round(seg["acc"]["on"][1] / ACC_FS, 2)})
    for t, fr in zip(rp["track_t"], rp["track_f"]):
        track.append({"run": run, "t_s": t, "rot_hz": fr})
    # spectra (steady part)
    for mid in MIC_IDS:
        x = d["mic"][mid][sm[0]:sm[1]]
        f, P = welch(x - x.mean(), fs=fs, nperseg=4096)
        for fb, v in zip(FBINS_MIC, resample_psd(f, P, FBINS_MIC)):
            spec.append({"run": run, "sensor": mid, "axis": "all", "f_hz": round(fb, 1), "db": round(v, 2)})
    for vid in ACC_IDS:
        X = d["acc"][vid][:, sa[0]:sa[1]]
        X = X - X.mean(axis=1, keepdims=True)
        f, P = welch(X, fs=ACC_FS, nperseg=2048)
        for ai, ax in enumerate(["all", "x", "y", "z"]):
            Pi = P.sum(axis=0) if ax == "all" else P[ai - 1]
            for fb, v in zip(FBINS_ACC, resample_psd(f, Pi, FBINS_ACC)):
                spec.append({"run": run, "sensor": vid, "axis": ax, "f_hz": round(fb, 1), "db": round(v, 2)})
    # spectrogram (whole recording, 0.5 s steps, 36 log bands)
    for sid in MIC_IDS + ACC_IDS:
        if sid.startswith("M"):
            x, sr, grid = d["mic"][sid], fs, np.geomspace(40, 2950, 37)
        else:
            x, sr, grid = d["acc"][sid], ACC_FS, np.geomspace(10, 990, 37)
        n = int(0.5 * sr)
        L = x.shape[-1]
        for i in range(0, L - n + 1, n):
            seg_x = x[..., i:i + n]
            seg_x = seg_x - seg_x.mean(axis=-1, keepdims=True)
            f, P = welch(seg_x, fs=sr, nperseg=min(1024, n))
            if P.ndim == 2:
                P = P.sum(axis=0)
            for lo, hi in zip(grid[:-1], grid[1:]):
                s_ = (f >= lo) & (f < hi)
                v = P[s_].mean() if s_.any() else np.interp(np.sqrt(lo * hi), f, P)
                sgram.append({"run": run, "sensor": sid, "t_s": round(i / sr + 0.25, 2),
                              "f_lo": round(lo, 1), "f_hi": round(hi, 1), "db": round(10 * np.log10(v + 1e-12), 1)})
    # level and saturation over time (0.25 s)
    for sid in MIC_IDS + ACC_IDS:
        if sid.startswith("M"):
            x, sr = d["mic"][sid], fs
        else:
            x, sr = d["acc"][sid], ACC_FS
        n = int(0.25 * sr)
        for i in range(0, x.shape[-1] - n + 1, n):
            w_ = x[..., i:i + n]
            ac = w_ - np.median(w_, axis=-1, keepdims=True)
            rms = float(np.sqrt((ac ** 2).mean(axis=-1).sum()))
            sat = float(np.mean((w_ <= ADC_MIN) | (w_ >= ADC_MAX)) * 100)
            level.append({"run": run, "sensor": sid, "t_s": round(i / sr + 0.125, 3), "rms_counts": round(rms, 1),
                          "saturated_pct": round(sat, 1)})
    # raw waveforms from the middle of the steady part
    mid_m = (sm[0] + sm[1]) // 2
    nm = int(0.030 * fs)
    for mid in MIC_IDS:
        for k in range(nm):
            wave.append({"run": run, "sensor": mid, "axis": "mic", "t_ms": round(k / fs * 1000, 3),
                         "counts": int(d["mic"][mid][mid_m + k])})
    mid_a = (sa[0] + sa[1]) // 2
    na = int(0.060 * ACC_FS)
    for vid in ACC_IDS:
        for ai, ax in enumerate("xyz"):
            for k in range(na):
                wave.append({"run": run, "sensor": vid, "axis": ax, "t_ms": round(k / ACC_FS * 1000, 3),
                             "counts": int(d["acc"][vid][ai, mid_a + k])})

pd.DataFrame(runs).to_csv(f"{out}/runs.csv", index=False)
pd.DataFrame(track).to_csv(f"{out}/rotation_track.csv", index=False)
pd.DataFrame(spec).to_csv(f"{out}/spectra.csv", index=False)
pd.DataFrame(sgram).to_csv(f"{out}/spectrogram.csv", index=False)
pd.DataFrame(level).to_csv(f"{out}/level_over_time.csv", index=False)
pd.DataFrame(wave).to_csv(f"{out}/waveforms.csv", index=False)

# quiet-noise evidence for "same hardware": per-mic noise in the long silent tail of B-C1
qrows = []
rec = [r for r in recs if r["label"] == "BB_C1_L1"][0]
d = load_recording(rec)
seg = steady_segments(d, "C1")
s0 = seg["mic"]["on"][1] + int(6 * d["mic_fs"])
for mid in MIC_IDS:
    x = d["mic"][mid][s0:]
    qrows.append({"sensor": mid, "quiet_noise_counts": round(float(np.std(x)), 1),
                  "steady_saturated_C1_pct": float(sb.set_index("sensor").loc[mid, "sat_C1_pct"])})
pd.DataFrame(qrows).to_csv(f"{out}/mic_quiet_noise.csv", index=False)
for fn in sorted(os.listdir(out)):
    print(fn, os.path.getsize(f"{out}/{fn}") // 1024, "KB", len(pd.read_csv(f"{out}/{fn}")), "rows")
