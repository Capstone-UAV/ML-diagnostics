"""TP1A sensor position analysis: core loading and signal helpers.

Original CSV files are never modified. All corrections (true mic sample rate,
steady-state trimming) are applied in memory only.
"""
import glob
import json
import os

import numpy as np
import pandas as pd
from scipy.signal import welch, spectrogram

ADC_MIN, ADC_MAX = 0, 4095
ACC_FS = 2000.0
N_BLADES = 3

MIC_COLS = ["mic1_under_angled", "mic2_under_up", "mic3_side_inward", "mic4_above_down"]
MIC_IDS = ["M1", "M2", "M3", "M4"]
MIC_DESC = {"M1": "Under prop, angled", "M2": "Under prop, facing up",
            "M3": "Side, facing inward", "M4": "Above prop, facing down"}
ACC_IDS = ["V1", "V2", "V3", "V4"]
BLOCKS = {"A": "Healthy (MH1 + PH1)", "B": "Prop fault (MH1 + PF1)", "C": "Motor fault (MF1 + PH1)"}
CONDS = {"C1": "Low steady ~35%", "C2": "Mid steady ~55%", "C3": "High steady ~75%", "C4": "Sweep / ramp"}


def find_recordings(root):
    out = []
    for d in sorted(glob.glob(os.path.join(root, "*", "rec_*"))):
        label = os.path.basename(d).split("_", 2)[2]  # e.g. BA_C1_L1
        b, c, loc = label.split("_")
        out.append({"block": b[1], "cond": c, "loc": loc, "dir": d, "label": label})
    return out


def load_recording(rec):
    meta = json.load(open(os.path.join(rec["dir"], "meta.json")))
    mic = pd.read_csv(os.path.join(rec["dir"], "mic.csv"))
    acc = pd.read_csv(os.path.join(rec["dir"], "accel.csv"))
    mic_fs = float(meta["boards"]["mic"]["measured_rate_hz"])  # true rate (~6060), not the 8000 label
    m = {mid: mic[col].to_numpy(float) for mid, col in zip(MIC_IDS, MIC_COLS)}
    a = {}
    for i, vid in enumerate(ACC_IDS, start=1):
        a[vid] = np.stack([acc[f"accel{i}_{ax}"].to_numpy(float) for ax in "xyz"], axis=0)
    a_vib = {vid: acc[f"accel{i}_vib"].to_numpy(float) for i, vid in enumerate(ACC_IDS, start=1)}
    return {"meta": meta, "mic": m, "mic_fs": mic_fs, "acc": a, "acc_vib": a_vib}


def frame_rms(x, fs, win_s=0.5, hop_s=0.25):
    n, h = int(win_s * fs), int(hop_s * fs)
    idx = np.arange(0, len(x) - n + 1, h)
    return idx, np.array([np.std(x[i:i + n]) for i in idx]), n


def rot_freq_track(acc3, fs=ACC_FS, win_s=1.0, hop_s=0.25, fmin=60, fmax=250):
    """Rotation frequency per window from summed 3 axis accel PSD (1x order line)."""
    n, h = int(win_s * fs), int(hop_s * fs)
    idx = np.arange(0, acc3.shape[1] - n + 1, h)
    f_out, p_out = [], []
    for i in idx:
        seg = acc3[:, i:i + n]
        seg = seg - seg.mean(axis=1, keepdims=True)
        f, P = welch(seg, fs=fs, nperseg=n, noverlap=0, nfft=8 * n)
        P = P.sum(axis=0)
        s = (f >= fmin) & (f <= fmax)
        k = np.argmax(P[s])
        f_out.append(f[s][k])
        p_out.append(P[s][k])
    return idx, np.array(f_out), np.array(p_out)


def steady_segments(rec_data, cond, edge_s=1.0):
    """Find motor-on, steady part using the accel board (correct clock).

    Returns dict with on/steady/off sample ranges for the accel stream, plus the
    matching ranges for the mic stream found from the mic's own RMS envelope
    (the two boards have separate clocks, so each stream is segmented on its own).
    """
    out = {}
    # ---- accel stream: envelope = summed AC rms over all 12 axes
    acc_all = np.concatenate([rec_data["acc"][v] for v in ACC_IDS], axis=0)
    acc_all = acc_all - np.median(acc_all, axis=1, keepdims=True)
    env = np.sqrt((acc_all ** 2).mean(axis=0))
    out["acc"] = _segment_from_envelope(env, ACC_FS, cond, edge_s)
    # ---- mic stream: envelope from M4 (least clipped) AC rms
    x = rec_data["mic"]["M4"]
    out["mic"] = _segment_from_envelope(np.abs(x - np.median(x)), rec_data["mic_fs"], cond, edge_s)
    return out


def _segment_from_envelope(env, fs, cond, edge_s):
    w = int(0.25 * fs)
    nwin = len(env) // w
    e = np.array([np.sqrt(np.mean(env[i * w:(i + 1) * w] ** 2)) for i in range(nwin)])
    lo, hi = np.percentile(e, 5), np.percentile(e, 95)
    on = e > lo + 0.3 * (hi - lo)
    # longest run of on windows
    best, start, cur = (0, 0), None, 0
    for i, v in enumerate(np.append(on, False)):
        if v and start is None:
            start = i
        if not v and start is not None:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    on_s, on_e = best
    off_mask = e < lo + 0.1 * (hi - lo)
    edge = int(edge_s / 0.25)
    if cond == "C4":
        st_s, st_e = on_s + edge, on_e - edge
    else:
        # steady = inside on run, trimmed, and level within 25% of the run median
        st_s, st_e = on_s + edge, on_e - edge
        med = np.median(e[st_s:st_e])
        good = np.where(np.abs(e[st_s:st_e] - med) <= 0.25 * med)[0]
        if len(good):
            st_s, st_e = st_s + good[0], st_s + good[-1] + 1
    # quiet = low level AND at least 3 s away from the motor-on run (spin-down air still moving)
    gap = int(3.0 / 0.25)
    far = np.ones_like(off_mask)
    far[max(0, on_s - gap):on_e + gap] = False
    off_idx = np.where(off_mask & far)[0]
    return {
        "win": w,
        "on": (on_s * w, on_e * w),
        "steady": (st_s * w, st_e * w),
        "off_windows": [(int(i * w), int((i + 1) * w)) for i in off_idx],
        "env": e,
    }


def band_edges(fmin, fmax, n):
    return np.geomspace(fmin, fmax, n + 1)


def log_band_features(x, fs, edges, nperseg):
    f, P = welch(x - x.mean(), fs=fs, nperseg=nperseg)
    feats = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (f >= lo) & (f < hi)
        feats.append(10 * np.log10(P[s].mean() + 1e-12))
    return np.array(feats)
