"""TP1A sensor scoring. Run: python tp1a_metrics.py <TP1A data folder> <out.json>"""
import json
import sys

import numpy as np
from scipy.signal import welch
from sklearn.covariance import LedoitWolf
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from tp1a_core import (ACC_FS, ACC_IDS, ADC_MAX, ADC_MIN, MIC_IDS, N_BLADES, band_edges,
                       find_recordings, load_recording, rot_freq_track, steady_segments)

WIN_S, HOP_S, TRAIN_FRAC = 1.0, 0.5, 0.6
MIC_EDGES = band_edges(60, 2950, 24)
ACC_EDGES = band_edges(10, 990, 24)


def windows(seg, fs):
    s, e = seg
    n, h = int(WIN_S * fs), int(HOP_S * fs)
    return [(i, i + n) for i in range(s, e - n + 1, h)]


def psd(x, fs, nperseg):
    x = x - x.mean(axis=-1, keepdims=True)
    f, P = welch(x, fs=fs, nperseg=nperseg)
    if P.ndim == 2:
        P = P.sum(axis=0)  # 3 axis vector sum: orientation independent
    return f, P


def bands(f, P, edges):
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (f >= lo) & (f < hi)
        v = P[s].mean() if s.any() else P[np.argmin(np.abs(f - np.sqrt(lo * hi)))]  # narrow band: nearest bin
        out.append(10 * np.log10(v + 1e-12))
    return np.array(out)


def tone_prominence(f, P, freqs, half_bw=3.0, floor_bw=40.0):
    """Mean dB of harmonic peaks above the local median floor."""
    vals = []
    for fc in freqs:
        if fc + floor_bw > f[-1]:
            continue
        pk = P[(f >= fc - half_bw) & (f <= fc + half_bw)].max()
        ring = (np.abs(f - fc) > 2 * half_bw) & (np.abs(f - fc) <= floor_bw)
        vals.append(10 * np.log10(pk / np.median(P[ring])))
    return float(np.mean(vals)) if vals else float("nan")


def main(root, out_path):
    recs = find_recordings(root)
    feats = {}   # (sensor, kind) -> list of rows: dict(block, cond, t_frac, vec)
    quality = {}  # (sensor, block, cond) -> dict
    rpm = {}
    quiet = {}
    mic_fs_all = []
    for rec in recs:
        d = load_recording(rec)
        seg = steady_segments(d, rec["cond"])
        b, c = rec["block"], rec["cond"]
        acc_all = np.concatenate([d["acc"][v] for v in ACC_IDS], axis=0)
        idx, fr, _ = rot_freq_track(acc_all)
        sa = seg["acc"]["steady"]
        st = (idx >= sa[0]) & (idx + int(ACC_FS) <= sa[1])
        f_rot = float(np.median(fr[st]))
        rpm[f"{b}_{c}"] = {"rot_hz": f_rot, "rot_std": float(np.std(fr[st])), "rpm": f_rot * 60,
                           "track_t": (idx / ACC_FS + 0.5).round(2).tolist(), "track_f": fr.round(2).tolist(),
                           "steady_acc_s": [sa[0] / ACC_FS, sa[1] / ACC_FS],
                           "steady_mic_s": [seg["mic"]["steady"][0] / d["mic_fs"], seg["mic"]["steady"][1] / d["mic_fs"]],
                           "mic_fs": d["mic_fs"]}
        # ---------------- microphones
        fs = d["mic_fs"]
        mic_fs_all.append(fs)
        ms = seg["mic"]["steady"]
        off = seg["mic"]["off_windows"]
        for mid in MIC_IDS:
            x = d["mic"][mid]
            xs = x[ms[0]:ms[1]]
            clip = float(np.mean((xs <= ADC_MIN) | (xs >= ADC_MAX)))
            f, Ps = psd(xs, fs, 4096)
            sig_p = Ps[(f >= 60) & (f <= 2950)].mean()
            for a, bb in off:
                quiet.setdefault(mid, []).append(x[a:bb] - np.median(x[a:bb]))
            snr = float("nan")  # filled after the loop from the session noise floor
            bpf = N_BLADES * f_rot
            prom = tone_prominence(f, Ps, [bpf * k for k in (1, 2, 3)])
            quality[(mid, b, c)] = {"clip_pct": 100 * clip, "snr_db": snr, "tone_db": prom,
                                    "level_db": float(10 * np.log10(sig_p))}
            wins = windows(ms, fs)
            for k, (a0, a1) in enumerate(wins):
                fw, Pw = psd(x[a0:a1], fs, 2048)
                feats.setdefault((mid, "band"), []).append(
                    {"block": b, "cond": c, "t": k / max(1, len(wins) - 1), "vec": bands(fw, Pw, MIC_EDGES)})
        # ---------------- accelerometers
        off = seg["acc"]["off_windows"]
        for vid in ACC_IDS:
            X = d["acc"][vid]
            Xs = X[:, sa[0]:sa[1]]
            sat = float(np.mean(np.any((Xs <= ADC_MIN) | (Xs >= ADC_MAX), axis=0)))
            f, Ps = psd(Xs, ACC_FS, 2048)
            sig_p = Ps[(f >= 10) & (f <= 990)].mean()
            for a, bb in off:
                quiet.setdefault(vid, []).append(X[:, a:bb] - np.median(X[:, a:bb], axis=1, keepdims=True))
            snr = float("nan")
            prom = tone_prominence(f, Ps, [f_rot * k for k in (1, 2, 3)])
            axis_rms = [float(np.std(Xs[i])) for i in range(3)]
            axis_mean = [float(np.mean(X[i])) for i in range(3)]
            quality[(vid, b, c)] = {"clip_pct": 100 * sat, "snr_db": snr, "tone_db": prom,
                                    "level_db": float(10 * np.log10(sig_p)), "axis_rms": axis_rms,
                                    "axis_mean": axis_mean}
            wins = windows(sa, ACC_FS)
            for k, (a0, a1) in enumerate(wins):
                fw, Pw = psd(X[:, a0:a1], ACC_FS, 512)
                feats.setdefault((vid, "band"), []).append(
                    {"block": b, "cond": c, "t": k / max(1, len(wins) - 1), "vec": bands(fw, Pw, ACC_EDGES)})
                for ai, ax in enumerate("xyz"):
                    fa, Pa = psd(X[ai, a0:a1], ACC_FS, 512)
                    feats.setdefault((f"{vid}{ax}", "band"), []).append(
                        {"block": b, "cond": c, "t": k / max(1, len(wins) - 1), "vec": bands(fa, Pa, ACC_EDGES)})

    # ---------------- session noise floor (motor fully stopped) and SNR
    floor = {}
    for s_id, segs in quiet.items():
        if s_id in MIC_IDS:
            f, P = psd(np.concatenate(segs), float(np.mean(mic_fs_all)), 4096)
            floor[s_id] = P[(f >= 60) & (f <= 2950)].mean()
        else:
            f, P = psd(np.concatenate(segs, axis=1), ACC_FS, 2048)
            floor[s_id] = P[(f >= 10) & (f <= 990)].mean()
    for (s_id, b, c), qd in quality.items():
        qd["snr_db"] = float(qd["level_db"] - 10 * np.log10(floor[s_id]))
    quiet_s = {k: float(sum(v.shape[-1] for v in segs) / (np.mean(mic_fs_all) if k in MIC_IDS else ACC_FS))
               for k, segs in quiet.items()}
    noise_counts = {k: float(np.std(np.concatenate(segs, axis=-1))) for k, segs in quiet.items()}

    # ---------------- separation metrics
    sep = {}
    sensors = MIC_IDS + ACC_IDS + [f"{v}{ax}" for v in ACC_IDS for ax in "xyz"]
    for s in sensors:
        rows = feats[(s, "band")]
        res = {}
        for scope in ["C1", "C2", "C3", "pooled"]:
            conds = ["C1", "C2", "C3"] if scope == "pooled" else [scope]
            R = [r for r in rows if r["cond"] in conds]
            tr = [r for r in R if r["block"] == "A" and r["t"] < TRAIN_FRAC - 0.05]
            te_h = [r for r in R if r["block"] == "A" and r["t"] > TRAIN_FRAC + 0.05]
            Xtr = np.array([r["vec"] for r in tr])
            sc = StandardScaler().fit(Xtr)
            lw = LedoitWolf().fit(sc.transform(Xtr))

            def score(rr):
                return np.log(lw.mahalanobis(sc.transform(np.array([r["vec"] for r in rr]))))
            sh = score(te_h)
            out = {"n_train": len(tr), "n_test_healthy": len(te_h)}
            for fb in ["B", "C"]:
                fr_ = [r for r in R if r["block"] == fb]
                sf = score(fr_)
                y = np.r_[np.zeros(len(sh)), np.ones(len(sf))]
                out[f"auc_{fb}"] = float(roc_auc_score(y, np.r_[sh, sf]))
                out[f"dprime_{fb}"] = float((np.median(sf) - np.median(sh)) / (np.std(sh) + 1e-9))
            # supervised 3 class, blocked split inside every recording
            trn = [r for r in R if r["t"] < TRAIN_FRAC - 0.05]
            tst = [r for r in R if r["t"] > TRAIN_FRAC + 0.05]
            sc2 = StandardScaler().fit([r["vec"] for r in trn])
            clf = LogisticRegression(max_iter=2000, C=0.1).fit(sc2.transform([r["vec"] for r in trn]),
                                                                [r["block"] for r in trn])
            pred = clf.predict(sc2.transform([r["vec"] for r in tst]))
            out["bal_acc_3class"] = float(balanced_accuracy_score([r["block"] for r in tst], pred))
            res[scope] = out
        sep[s] = res

    # C4 check: does a pooled healthy model trained on steady C1..C3 see healthy C4 as normal?
    c4 = {}
    for s in MIC_IDS + ACC_IDS:
        rows = feats[(s, "band")]
        tr = [r for r in rows if r["block"] == "A" and r["cond"] in ("C1", "C2", "C3") and r["t"] < TRAIN_FRAC - 0.05]
        te = [r for r in rows if r["block"] == "A" and r["cond"] in ("C1", "C2", "C3") and r["t"] > TRAIN_FRAC + 0.05]
        sc = StandardScaler().fit([r["vec"] for r in tr])
        lw = LedoitWolf().fit(sc.transform([r["vec"] for r in tr]))
        thr = np.percentile(np.log(lw.mahalanobis(sc.transform([r["vec"] for r in te]))), 95)
        c4[s] = {}
        for blk in "ABC":
            rr = [r for r in rows if r["block"] == blk and r["cond"] == "C4"]
            sc4 = np.log(lw.mahalanobis(sc.transform([r["vec"] for r in rr])))
            c4[s][blk] = float(np.mean(sc4 > thr) * 100)

    out = {
        "rpm": rpm,
        "quality": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in quality.items()},
        "separation": sep,
        "c4_flag_rate_pct": c4,
        "noise_floor": {"quiet_seconds": quiet_s, "noise_std_counts": noise_counts},
        "params": {"win_s": WIN_S, "hop_s": HOP_S, "train_frac": TRAIN_FRAC,
                   "mic_edges": MIC_EDGES.round(1).tolist(), "acc_edges": ACC_EDGES.round(1).tolist()},
    }
    json.dump(out, open(out_path, "w"), indent=1)
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
