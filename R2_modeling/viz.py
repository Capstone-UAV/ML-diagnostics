"""Explainer figures for REPORT.md (out_viz/).

  1_raw_to_objects.png     one raw 3 min run -> trims -> 10 s slices -> zoom to blade-pass cycles
  2_input_object.png       one input object: 3 conditions x 4 channels, and the feature matrix the model sees
  3_features_from_psd.png  how a spectrum becomes features (orders, bands, noise floor)
  4_object_compare.png     feature matrices of a healthy, a prop-fault and a motor-fault object side by side
  5_rpm.png                RPM per run and RPM drift of HTest003
  6_mahalanobis.png        what the Mahalanobis model does, on the first 2 PCA axes of the real data
  7_scores.png             real anomaly scores per group (why unseen healthy hardware is the problem)
  8_windows_voting.png     inner windows and voting on one object
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Ellipse, Rectangle
from scipy import signal
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

import common as cm
import detect as dt
import features as ft
import objects as ob
import r2_data as rd
import splits as sp

OUT = Path(__file__).resolve().parent / "out_viz"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
CCOL = {"H": "#2b7bba", "PF": "#e6550d", "MF": "#756bb1"}
CH = ["mic", "ax", "ay", "az"]
CH_NAME = {"mic": "microphone", "ax": "accel x", "ay": "accel y", "az": "accel z"}


def minmax(x, fs, step=0.05):
    n = int(step * fs); k = len(x) // n
    r = x[: k * n].reshape(k, n)
    return np.arange(k) * step, r.min(1), r.max(1)


def fig1(m):
    r = m[m.file_id == "HTrain010"].iloc[0]  # S2-L1 C1, a 182 s Setup 2 file with motor-off tail
    d = rd.load_raw(r)
    u0, u1 = rd.usable_interval(r)
    t0 = d["mic_t"][0]
    fig = plt.figure(figsize=(13, 9))
    gs = fig.add_gridspec(4, 2, height_ratios=[1.1, 1.1, 1, 1])
    for row, (x, tt, fs, name) in enumerate([(d["mic"], d["mic_t"], rd.MIC_FS, "microphone (raw ADC)"),
                                              (d["acc"][:, 2], d["acc_t"], rd.ACC_FS, "accel z (raw ADC)")]):
        ax = fig.add_subplot(gs[row, :])
        t, lo, hi = minmax(x, fs)
        t = t + tt[0] - t0
        ax.fill_between(t, lo, hi, color="0.35", lw=0)
        ax.axvspan(t[0], u0 - t0, color="red", alpha=0.18)
        ax.axvspan(u1 - t0, t[-1], color="red", alpha=0.18)
        for k in range(17):
            a = u0 - t0 + 10 * k
            ax.add_patch(Rectangle((a, lo.min()), 10, hi.max() - lo.min(), fill=True,
                                   color=f"C{k % 2}", alpha=0.10, lw=0))
            if row == 0:
                ax.text(a + 5, hi.max(), f"k={k}", ha="center", va="bottom", fontsize=7)
        ax.set_ylabel(name); ax.set_xlim(t[0], t[-1])
        if row == 0:
            ax.set_title("A. One raw recording: HTrain010 (Setup 2, arm 1, C1 = 25% throttle), whole file. "
                         "Red = trimmed (spin-up, motor-off tail). Coloured blocks = 10 s slices k = 0..16", loc="left")
    ax.set_xlabel("seconds from start of file")
    run = rd.load_run(r)
    mic, acc = ob.slice_run(run, 30.0, 10.0)
    ax = fig.add_subplot(gs[2, 0])
    ax.plot(np.arange(len(mic)) / rd.MIC_FS, mic, lw=0.3, color="0.2")
    ax.set_title("B. Slice k=3 (10 s), microphone", loc="left"); ax.set_xlabel("s")
    ax = fig.add_subplot(gs[2, 1])
    for i, c in enumerate("xyz"):
        ax.plot(np.arange(len(acc)) / rd.ACC_FS, acc[:, i], lw=0.3, label=f"accel {c}")
    ax.legend(fontsize=7, ncol=3); ax.set_title("B. Same 10 s, accelerometer x, y, z", loc="left"); ax.set_xlabel("s")
    f0 = ft.shaft_hz(mic)
    ax = fig.add_subplot(gs[3, 0])
    n = int(0.05 * rd.MIC_FS)
    tt = np.arange(n) / rd.MIC_FS * 1000
    ax.plot(tt, mic[:n], color="0.2", lw=0.8)
    for p in np.arange(0, 50, 1000 / (3 * f0)):
        ax.axvline(p, color=CCOL["PF"], lw=0.6, alpha=0.6)
    ax.set_title(f"C. Zoom 50 ms, mic. Orange = blade pass ({3*f0:.0f} Hz = 3 blades x {f0:.0f} rev/s)", loc="left"); ax.set_xlabel("ms")
    ax = fig.add_subplot(gs[3, 1])
    n = int(0.05 * rd.ACC_FS)
    ax.plot(np.arange(n) / rd.ACC_FS * 1000, acc[:n, 2], color="0.2", lw=0.8, marker=".", ms=3)
    for p in np.arange(0, 50, 1000 / f0):
        ax.axvline(p, color=CCOL["MF"], lw=0.8, alpha=0.6)
    ax.set_title(f"C. Zoom 50 ms, accel z (dots = samples). Purple = one shaft turn ({1000/f0:.1f} ms)", loc="left")
    ax.set_xlabel("ms")
    fig.tight_layout(); fig.savefig(OUT / "1_raw_to_objects.png", dpi=120); plt.close(fig)


def feature_matrix(row, cols_):
    """Reshape one object's features into (condition x channel) rows and feature-name columns."""
    names = sorted({c.split("_", 2)[2] for c in cols_})
    M = np.full((12, len(names)), np.nan)
    for i, (c, ch) in enumerate([(c, ch) for c in rd.CONDITIONS for ch in CH]):
        for j, n in enumerate(names):
            k = f"{c}_{ch}_{n}"
            if k in row.index:
                M[i, j] = row[k]
    return M, names


def fig2_4(m, runs):
    df = cm.load(10, 0.0)
    X = cm.cols(df)
    tr = df[df.group.isin(sp.HEALTHY_TRAIN)]
    mu, sd = tr[X].mean(), tr[X].std() + 1e-9
    o = df[(df.group == "S2-L1") & (df.k == 3)].iloc[0]
    data = ob.object_data(o, runs)
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(3, 5, width_ratios=[1, 1, 1, 1, 0.05])
    for i, c in enumerate(rd.CONDITIONS):
        mic, acc = data[c]
        f0 = ft.shaft_hz(mic)
        for j, ch in enumerate(CH):
            ax = fig.add_subplot(gs[i, j])
            x, fs = (mic, rd.MIC_FS) if ch == "mic" else (acc[:, "xyz".index(ch[1])], rd.ACC_FS)
            f, p = signal.welch(x - x.mean(), fs=fs, nperseg=4096 if fs > 3000 else 2048)
            ax.semilogy(f, p, lw=0.6, color="0.25")
            for k in [1, 3, 6]:
                if k * f0 < fs / 2:
                    ax.axvline(k * f0, color=CCOL["PF"] if k == 3 else CCOL["MF"], lw=0.6, alpha=0.7)
            ax.set_xlim(0, fs / 2); ax.tick_params(labelsize=7)
            if i == 0: ax.set_title(CH_NAME[ch])
            if j == 0: ax.set_ylabel(f"{c}\n({ {'C1':25,'C2':35,'C3':55}[c]}% throttle, {f0*60:.0f} RPM)\nPSD")
            if i == 2: ax.set_xlabel("Hz")
    fig.suptitle("One input object = location S2-L1, slice k=3 (seconds 30 to 40 of each run), "
                 "12 signals: 3 throttle conditions x 4 channels.\nShown as spectra. Purple lines = 1x and 6x shaft rate, "
                 "orange = 3x (blade pass)", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(OUT / "2_input_object.png", dpi=120); plt.close(fig)

    # 3. features from one spectrum
    mic, acc = data["C2"]
    f0 = ft.shaft_hz(mic)
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.6))
    for ax, (x, fs, kind, bands, orders) in zip(axs, [(mic, rd.MIC_FS, "mic", ft.BANDS_MIC, ft.ORDERS_MIC),
                                                       (acc[:, 2], rd.ACC_FS, "accel z", ft.BANDS_ACC, ft.ORDERS_ACC)]):
        f, p = signal.welch(x - x.mean(), fs=fs, nperseg=4096 if fs > 3000 else 2048)
        pn = p / p.sum()
        for b, (lo, hi) in enumerate(bands):
            ax.axvspan(lo, hi, color=f"C{b}", alpha=0.08)
            ax.text((lo + hi) / 2, pn.max() * 3, f"band\n{lo}-{hi}", ha="center", fontsize=7, color=f"C{b}")
        ax.semilogy(f, pn, color="0.2", lw=0.7)
        for o_ in orders:
            fo = o_ * f0
            if fo < fs / 2:
                ax.axvline(fo, color=CCOL["PF"], lw=0.7, ls="--")
                ax.text(fo, pn.min() * 3, f"{o_:g}x", rotation=90, fontsize=7, color=CCOL["PF"], va="bottom")
        hf = ft.handcrafted(x, fs, f0, "mic" if kind == "mic" else "acc")
        cen = hf["centroid"]
        ax.axvline(cen, color="green", lw=1.2); ax.text(cen, pn.max(), " centroid", color="green", fontsize=8)
        floor = pn.max() * 10 ** (hf["floor_rel"] / 10)
        ax.axhline(floor, color="purple", lw=1, ls=":"); ax.text(fs / 2 * 0.98, floor, "noise floor between harmonics",
                                                                  color="purple", ha="right", va="bottom", fontsize=8)
        ax.set_xlim(0, fs / 2); ax.set_ylim(pn.min() * 0.5, pn.max() * 20)
        ax.set_title(f"{kind}, C2, one 10 s slice: spectrum (share of total power)", loc="left")
        ax.set_xlabel("Hz")
        ax.text(0.01, 0.02, f"kurtosis {hf['kurt']:.2f}   crest {hf['crest']:.1f}   flatness {hf['flatness']:.3f}   "
                f"1x order {hf['ord_1']:.1f} dB   3x order {hf['ord_3']:.1f} dB",
                transform=ax.transAxes, fontsize=8, bbox=dict(fc="white", ec="0.8"))
    fig.suptitle("How 22 to 24 numbers are measured from each spectrum: power at shaft orders (dashed), "
                 "band shares (shaded), centroid, noise floor, plus waveform shape (kurtosis, crest)", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(OUT / "3_features_from_psd.png", dpi=120); plt.close(fig)

    # 4. object comparison: healthy (unseen L4), prop fault, motor fault, as z-scores vs healthy training
    picks = [("S2-L1", "healthy, training (S2-L1)"), ("S2-L4", "healthy, unseen holdout (S2-L4)"),
             ("S3-L1", "prop fault PF1 (S3-L1)"), ("S3-L3", "motor fault MF1 (S3-L3)")]
    fig, axs = plt.subplots(1, 4, figsize=(18, 6), sharey=True)
    for ax, (g, title) in zip(axs, picks):
        row = df[(df.group == g) & (df.k == 3)].iloc[0]
        z = (row[X] - mu) / sd
        M, names = feature_matrix(z, X)
        im = ax.imshow(np.clip(M, -6, 6), cmap="RdBu_r", vmin=-6, vmax=6, aspect="auto")
        ax.set_title(title, fontsize=10)
        ax.set_xticks(range(len(names))); ax.set_xticklabels(names, rotation=90, fontsize=6)
        ax.set_yticks(range(12)); ax.set_yticklabels([f"{c} {ch}" for c in rd.CONDITIONS for ch in CH], fontsize=7)
        for yy in [3.5, 7.5]:
            ax.axhline(yy, color="k", lw=0.8)
        ax.text(0.5, -0.32, f"mean |z| = {np.nanmean(np.abs(M)):.2f}", transform=ax.transAxes, ha="center")
    fig.colorbar(im, ax=axs, shrink=0.6, label="z-score vs healthy training objects (red = higher, blue = lower)")
    fig.suptitle("What the model receives: one object = 270 numbers (12 signal rows x feature columns), "
                 "shown as z-scores against the healthy training data", x=0.01, ha="left")
    fig.savefig(OUT / "4_object_compare.png", dpi=120, bbox_inches="tight"); plt.close(fig)


def fig5():
    st = pd.read_csv(Path(__file__).resolve().parent / "out_eda" / "run_stats.csv")
    bp = pd.read_csv(Path(__file__).resolve().parent / "out_eda" / "bpf_per_10s.csv")
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
    ax = axs[0]
    st = st.sort_values(["condition", "group"])
    x = np.arange(len(st))
    ax.bar(x, st.rpm, color=[CCOL[f] for f in st.fault])
    ax.set_xticks(x); ax.set_xticklabels(st.group + " " + st.condition, rotation=90, fontsize=6)
    ax.set_ylabel("RPM (blade-pass / 3 x 60)")
    ax.set_title("RPM of every run. Blue healthy, orange prop fault, purple motor fault. Same throttle, different RPM",
                 loc="left")
    ax = axs[1]
    for fid, d in bp[bp.condition == "C3"].groupby("file_id"):
        hl = fid == "HTest003"
        ax.plot(d.block * 10 + 5, d.rpm, color="red" if hl else CCOL[d.fault.iloc[0]], lw=2.2 if hl else 0.8,
                alpha=1 if hl else 0.6, label="HTest003 (S1-L4, healthy holdout)" if hl else None)
    ax.set_xlabel("seconds into run"); ax.set_ylabel("RPM"); ax.legend()
    ax.set_title("C3 runs, RPM every 10 s. HTest003 slows from about 7070 to 5460 RPM", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "5_rpm.png", dpi=120); plt.close(fig)


def fig6_7():
    df = cm.load(10, 0.0)
    X = cm.cols(df)
    tr = df[df.group.isin(sp.HEALTHY_TRAIN)]
    sc = StandardScaler().fit(tr[X])
    pca = PCA(2, random_state=0).fit(sc.transform(tr[X]))
    P = pca.transform(sc.transform(df[X]))
    Ptr = P[df.group.isin(sp.HEALTHY_TRAIN).to_numpy()]
    pfull = PCA(n_components=0.95, svd_solver="full", random_state=0).fit(sc.transform(tr[X]))
    ndir = min(pfull.n_components_, 20)
    lw = LedoitWolf().fit(Ptr)
    gx, gy = np.meshgrid(np.linspace(P[:, 0].min() - 2, P[:, 0].max() + 2, 300),
                         np.linspace(P[:, 1].min() - 2, P[:, 1].max() + 2, 300))
    G = np.c_[gx.ravel(), gy.ravel()]
    dmaha = lw.mahalanobis(G).reshape(gx.shape) ** 0.5
    deuc = np.linalg.norm((G - Ptr.mean(0)) / Ptr.std(0).mean(), axis=1).reshape(gx.shape)
    nn = NearestNeighbors(n_neighbors=5).fit(Ptr)
    dknn = nn.kneighbors(G)[0].mean(1).reshape(gx.shape)

    def scatter(ax, legend=True):
        for g, d in df.groupby("group"):
            s = (df.group == g).to_numpy()
            tag = "train" if g in sp.HEALTHY_TRAIN else ("test" if g != cm.FLAGGED_GROUP else "flag")
            f = d.fault.iloc[0]
            ax.scatter(P[s, 0], P[s, 1], s=14 if tag == "train" else 22,
                       marker="o" if f == "H" else ("^" if f == "PF" else "s"),
                       facecolors=CCOL[f] if tag != "flag" else "none",
                       edgecolors="k" if tag == "test" else (CCOL[f] if tag == "train" else "red"),
                       lw=0.4 if tag != "flag" else 1, alpha=0.45 if tag == "train" else 0.9,
                       label=g if legend else None)
        ax.set_xlabel("PCA axis 1"); ax.set_ylabel("PCA axis 2")

    fig, axs = plt.subplots(1, 3, figsize=(18, 6))
    ax = axs[0]
    rng = np.random.default_rng(1)
    C = np.array([[1.0, 0.9], [0.9, 1.0]])
    T = rng.multivariate_normal([0, 0], C, 300)
    ax.scatter(T[:, 0], T[:, 1], s=8, color=CCOL["H"], alpha=0.4, label="healthy training objects")
    w, v = np.linalg.eigh(C)
    ang = np.degrees(np.arctan2(v[1, 1], v[0, 1]))
    for r in [1, 2, 3]:
        ax.add_patch(Ellipse((0, 0), 2 * r * np.sqrt(w[1]), 2 * r * np.sqrt(w[0]), angle=ang, fill=False, color="k", lw=1))
        ax.add_patch(plt.Circle((0, 0), r * 0.85, fill=False, color="0.5", ls="--", lw=0.8))
    pa, pb = np.array([1.9, 1.9]), np.array([1.9, -1.9])
    Ci = np.linalg.inv(C)
    for p, name, col in [(pa, "A", "green"), (pb, "B", "red")]:
        dm = float(np.sqrt(p @ Ci @ p)); de = float(np.linalg.norm(p))
        ax.scatter(*p, s=90, color=col, zorder=5, edgecolor="k")
        ax.annotate(f"{name}: plain distance {de:.1f}\nMahalanobis {dm:.1f}", p, xytext=(8, 8 if name == "A" else -28),
                    textcoords="offset points", fontsize=8, color=col)
    ax.set_xlim(-4.5, 4.5); ax.set_ylim(-4.5, 4.5); ax.set_aspect("equal")
    ax.set_xlabel("feature 1 (e.g. vibration level at C1, z-score)")
    ax.set_ylabel("feature 2 (e.g. vibration level at C3, z-score)")
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title("A. The idea. A and B are equally far by plain distance (grey circles).\n"
                 "But healthy data says the two features move together, so A is\n"
                 "a normal pattern and B is not. Mahalanobis rings (black) follow that", loc="left")
    ax = axs[1]
    cs = ax.contourf(gx, gy, dmaha, levels=np.arange(0, 13, 1), cmap="Greys", alpha=0.5)
    scatter(ax)
    ax.legend(fontsize=6, ncol=2, loc="lower right")
    ax.set_title("B. Real data on the 2 biggest directions: faults do NOT stand out here." "\n"
                 "They stand out on the quiet directions (figure 6b). Circles healthy," "\n"
                 "triangles prop fault, squares motor fault, red ring = S1-L4", loc="left")
    ax = axs[2]
    ax.contourf(gx, gy, dknn, levels=12, cmap="Greys", alpha=0.5)
    scatter(ax, legend=False)
    ax.set_title("C. For contrast, nearest-neighbour distance map.\nLow distance only on the training islands,\n"
                 "so ANY new hardware (healthy or faulty) looks far", loc="left")
    fig.text(0.01, 0.005, f"Panels B, C: the first 2 of the model's {ndir} PCA directions (these 2 explain "
             f"{100*pca.explained_variance_ratio_.sum():.0f}% of the variance). The real model measures the same kind of distance in all {ndir}.",
             fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "6_mahalanobis.png", dpi=120); plt.close(fig)

    # 6b: per-direction contribution to the score
    Z = sc.transform(df[X])
    Q = pfull.transform(Z)[:, :ndir]
    trm = df.group.isin(sp.HEALTHY_TRAIN).to_numpy()
    lw20 = LedoitWolf().fit(Q[trm])
    z2 = (Q - lw20.location_) ** 2 / np.diag(lw20.covariance_)
    fig, axs = plt.subplots(1, 2, figsize=(15, 4.8), gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axs[0]
    sets = [("healthy training (in-sample)", trm, CCOL["H"], "-"),
            ("S2-L4 healthy holdout", (df.group == "S2-L4").to_numpy(), "k", "-"),
            ("S1-L4 healthy, flagged", (df.group == "S1-L4").to_numpy(), "red", ":"),
            ("prop faults", (df.fault == "PF").to_numpy(), CCOL["PF"], "-"),
            ("motor faults", (df.fault == "MF").to_numpy(), CCOL["MF"], "-")]
    comp = np.arange(1, ndir + 1)
    for name, msk, col, ls in sets:
        ax.semilogy(comp, z2[msk].mean(0), color=col, ls=ls, marker="o", ms=3, label=name)
    ax.set_xticks(comp); ax.set_xlabel("PCA direction (1 = where healthy hardware varies most, last = least)")
    ax.set_ylabel("mean squared z on that direction (log)")
    ax.legend(fontsize=7)
    ax.set_title("A. The score is the sum of these numbers, one per direction. Faults stand out on the quiet directions\n"
                 "(right side), where healthy objects hardly vary; there even a small change counts a lot", loc="left")
    ax = axs[1]
    ax.bar(comp, 100 * pfull.explained_variance_ratio_[:ndir], color="0.6")
    ax.set_xticks(comp); ax.set_xlabel("PCA direction"); ax.set_ylabel("% of healthy variance")
    ax.set_title("B. How much of the healthy training spread each direction holds", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "6b_mahalanobis_directions.png", dpi=120); plt.close(fig)

    tr_s, te_s = dt.scores_oog_and_test(df, X, "maha")
    al = pd.concat([tr_s.assign(role="healthy hardware the model\nhas NOT seen (leave-one-out)"),
                    te_s.assign(role="test")])
    order = sp.HEALTHY_TRAIN + ["S2-L4", "S1-L4"] + sp.FAULT
    fig, ax = plt.subplots(figsize=(13, 4.8))
    for i, g in enumerate(order):
        d = al[al.group == g]
        jit = np.random.default_rng(i).uniform(-0.25, 0.25, len(d))
        f = d.fault.iloc[0]
        ax.scatter(i + jit, d.score, s=14, color=CCOL[f] if g != "S1-L4" else "red", alpha=0.7)
        ax.text(i, -2.5, f"{d.motor.iloc[0]}+{d.prop.iloc[0]}", ha="center", fontsize=7)
    t95 = np.percentile(tr_s.score, 95)
    ax.axhline(t95, color="k", ls="--", lw=0.8)
    ax.text(len(order) - 0.5, t95, " 5% false-alarm threshold", va="bottom", ha="right", fontsize=8)
    ax.axvline(5.5, color="0.6", lw=0.8); ax.axvline(7.5, color="0.6", lw=0.8)
    ax.set_xticks(range(len(order))); ax.set_xticklabels(order)
    ax.text(2.5, ax.get_ylim()[1] * 0.95, "healthy training groups,\neach scored by a model that never saw it",
            ha="center", fontsize=8)
    ax.text(6.5, ax.get_ylim()[1] * 0.95, "healthy holdout", ha="center", fontsize=8)
    ax.text(9.5, ax.get_ylim()[1] * 0.95, "faults (Setup 3)", ha="center", fontsize=8)
    ax.set_ylabel("anomaly score\n(squared Mahalanobis distance)"); ax.set_ylim(-4, None)
    ax.set_title("Real scores, L = 10 s objects. Faults score high, but so does some unseen healthy hardware "
                 "(S2-L3, S1-L4): the overlap is the main limit", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "7_scores.png", dpi=120); plt.close(fig)


def fig8():
    df = cm.load(10, 0.0, 5)
    X = cm.cols(df)
    tr, te = dt.scores_oog_and_test(df, X, "maha")
    t_win = np.percentile(tr.score, 95)
    fig = plt.figure(figsize=(14, 6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.3])
    ax = fig.add_subplot(gs[0, :])
    ax.add_patch(Rectangle((0, 6.6), 10, 0.8, color="0.85")); ax.text(5, 7, "input object, 10 s (all 3 conditions, both sensors)", ha="center")
    for w in range(6):
        ax.add_patch(Rectangle((w, 5.5 - w * 0.9), 5, 0.7, color=f"C{w}", alpha=0.5))
        ax.text(w + 2.5, 5.85 - w * 0.9, f"window {w + 1}: {w}-{w + 5} s", ha="center", fontsize=8)
    ax.set_xlim(-0.5, 10.5); ax.set_ylim(0.6, 7.6); ax.set_yticks([]); ax.set_xlabel("seconds inside the object")
    ax.set_title("A. Inner sliding window: 5 s windows, 1 s step -> 6 windows per object, each scored on its own.\n"
                 "B: the window threshold (5% false alarms on unseen healthy windows) sits far above both panels, "
                 "set by a few extreme S2-L3 windows, so votes never fire", loc="left", fontsize=8.5)
    for col, g in enumerate(["S2-L4", "S3-L3"]):
        ax = fig.add_subplot(gs[1, col])
        oid = te[te.group == g].object_id.unique()[3]
        d = te[te.object_id == oid].sort_values("win")
        ax.bar(d.win + 1, d.score, color=[CCOL[d.fault.iloc[0]]] * len(d))
        ax.axhline(t_win, color="k", ls="--"); ax.text(6.4, t_win, "window threshold", ha="right", va="bottom", fontsize=8)
        nf = int((d.score > t_win).sum())
        ax.set_title(f"B. {g} ({'healthy holdout' if g == 'S2-L4' else 'motor fault MF1'}), one object: "
                     f"{nf}/6 windows over threshold\nmajority vote -> {'FAULT' if nf > 3 else 'healthy'};  "
                     f"any-window vote -> {'FAULT' if nf > 0 else 'healthy'};  mean score {d.score.mean():.1f}",
                     loc="left", fontsize=9)
        ax.set_yscale("log"); ax.set_ylim(1, 2000)
        ax.set_xlabel("window"); ax.set_ylabel("anomaly score (log scale)")
    fig.tight_layout(); fig.savefig(OUT / "8_windows_voting.png", dpi=120); plt.close(fig)


def main():
    m = rd.manifest()
    runs = rd.load_all(m)
    fig1(m); print("1")
    fig2_4(m, runs); print("2-4")
    fig5(); print("5")
    fig6_7(); print("6-7")
    fig8(); print("8")


if __name__ == "__main__":
    main()
