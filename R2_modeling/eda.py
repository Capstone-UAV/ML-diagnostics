"""S1 exploratory data analysis for the r2 release.

Outputs (out_eda/):
  run_stats.csv            per-run levels, clipping, dominant tones, implied RPM
  envelope_all_runs.png    loudness over the whole raw run, trimmed parts shaded
  envelope_edges.png       zoom on first and last 4 s of every run (trim check)
  spectrogram_mic.png      10 s spectrograms, healthy vs prop fault vs motor fault
  spectrogram_acc_{x,y,z}.png
  psd_mic_by_arm.png       same mic compared with itself: S1 vs S2 vs S3 per arm
  psd_acc_by_arm.png
Run:  python eda.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import signal, stats

import r2_data as rd

OUT = Path(__file__).resolve().parent / "out_eda"
OUT.mkdir(exist_ok=True)
COL = {"S1": "#1f77b4", "S2": "#2ca02c", "PF": "#d62728", "MF": "#9467bd"}


def env(x, fs, win=0.1):
    n = int(win * fs)
    k = len(x) // n
    x = x[: k * n].reshape(k, n)
    return np.arange(k) * win, np.sqrt(((x - x.mean(1, keepdims=True)) ** 2).mean(1))


def psd(x, fs, nper):
    f, p = signal.welch(x - x.mean(), fs=fs, nperseg=nper, noverlap=nper // 2)
    return f, p


def peak(f, p, lo, hi):
    s = (f >= lo) & (f <= hi)
    i = np.argmax(p[s])
    return f[s][i]


def label(r):
    return f"{r.file_id} {r.group} {r.motor}+{r.prop}"


def main():
    m = rd.manifest()
    rows = []
    raws = {}
    for r in m.itertuples():
        d = rd.load_raw(r)
        raws[r.file_id] = d
        run = rd.load_run(r)
        fm, pm = psd(run.mic, rd.MIC_FS, 16384)
        fa, pa = psd(run.acc[:, 2], rd.ACC_FS, 8192)
        fs_shaft = peak(fm, pm, 180, 450) / 3  # blade-pass / 3 blades
        rows.append(dict(
            file_id=r.file_id, group=r.group, condition=r.condition, fault=r.fault,
            motor=r.motor, prop=r.prop, arm=r.arm, gap_run=r.gap_run,
            raw_mic_s=len(d["mic"]) / rd.MIC_FS, raw_acc_s=len(d["acc"]) / rd.ACC_FS,
            usable_s=round(run.duration, 3),
            mic_mean=run.mic.mean(), mic_rms=run.mic.std(),
            mic_clip_frac=np.mean((run.mic <= 0) | (run.mic >= 4095)),
            mic_kurtosis=stats.kurtosis(run.mic),
            acc_x_rms=run.acc[:, 0].std(), acc_y_rms=run.acc[:, 1].std(), acc_z_rms=run.acc[:, 2].std(),
            acc_clip_frac=np.mean((run.acc <= 0) | (run.acc >= 4095)),
            mic_peak_hz=peak(fm, pm, 50, 2400), acc_z_peak_hz=peak(fa, pa, 20, 990),
            shaft_hz=fs_shaft, bpf_hz=3 * fs_shaft, rpm=fs_shaft * 60,
            batt_start=r.battery_start_volts, batt_end=r.battery_end_volts))
    st = pd.DataFrame(rows)
    st.to_csv(OUT / "run_stats.csv", index=False, float_format="%.4g")
    print(st[["file_id", "group", "condition", "fault", "usable_s", "mic_rms", "mic_clip_frac",
              "acc_z_rms", "mic_peak_hz", "shaft_hz", "rpm"]].to_string())

    # ---- envelopes: full run, trimmed parts shaded
    order = m.sort_values(["setup", "location", "condition"])
    fig, axs = plt.subplots(6, 6, figsize=(24, 16), sharey=False)
    for ax, r in zip(axs.flat, order.itertuples()):
        d = raws[r.file_id]
        t, e = env(d["mic"], rd.MIC_FS)
        ta, ea = env(d["acc"][:, 2], rd.ACC_FS)
        t_off = d["mic_t"][0]
        ax.plot(t, e / np.median(e), lw=0.6, label="mic")
        ax.plot(ta + d["acc_t"][0] - t_off, ea / np.median(ea), lw=0.6, label="acc z")
        u0, u1 = rd.usable_interval(r)
        ax.axvspan(t[0], u0 - t_off, color="k", alpha=0.15)
        ax.axvspan(u1 - t_off, t[-1] + 0.1, color="k", alpha=0.15)
        ax.set_title(label(r) + f" {r.condition}", fontsize=8)
        ax.set_ylim(0, 2.0)
    axs.flat[0].legend(fontsize=7)
    fig.suptitle("RMS envelope (0.1 s) / run median. Grey = trimmed in analysis", fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / "envelope_all_runs.png", dpi=110); plt.close(fig)

    fig, axs = plt.subplots(6, 12, figsize=(30, 14))
    for i, r in enumerate(order.itertuples()):
        d = raws[r.file_id]
        t, e = env(d["mic"], rd.MIC_FS, 0.02)
        ta, ea = env(d["acc"][:, 2], rd.ACC_FS, 0.02)
        ta = ta + d["acc_t"][0] - d["mic_t"][0]
        u0, u1 = (x - d["mic_t"][0] for x in rd.usable_interval(r))
        med, meda = np.median(e), np.median(ea)
        for j, (a, b, edge) in enumerate([(0, 4, u0), (t[-1] - 4, t[-1] + 0.02, u1)]):
            ax = axs.flat[2 * i + j]
            s, sa = (t >= a) & (t <= b), (ta >= a) & (ta <= b)
            ax.plot(t[s], e[s] / med, lw=0.6); ax.plot(ta[sa], ea[sa] / meda, lw=0.6)
            ax.axvline(edge, color="r", lw=0.8); ax.set_ylim(0, 1.6)
            ax.set_title(f"{r.file_id} {'start' if j == 0 else 'end'}", fontsize=7)
            ax.tick_params(labelsize=6)
    fig.suptitle("First and last 4 s of each raw run (0.02 s RMS / median). Red = usable start/end", fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / "envelope_edges.png", dpi=100); plt.close(fig)

    # ---- spectrograms: representative runs per arm/class
    picks = [("S1-L1", "H S1 arm1 MH1+PH1"), ("S2-L1", "H S2 arm1 MH3+PH1"), ("S3-L1", "PF S3 arm1 MH3+PF1"),
             ("S1-L2", "H S1 arm2 MH3+PH3"), ("S3-L2", "PF S3 arm2 MH1+PF2"),
             ("S2-L3", "H S2 arm3 MH2+PH3"), ("S3-L3", "MF S3 arm3 MF1+PH3"),
             ("S1-L4", "H S1 arm4 MH4+PH4 (holdout)"), ("S3-L4", "MF S3 arm4 MF2+PH4")]
    runs = {}
    for g, _ in picks:
        for c in rd.CONDITIONS:
            r = m[(m.group == g) & (m.condition == c)].iloc[0]
            runs[(g, c)] = rd.load_run(r)

    def spec_fig(kind, fname, fs, fmax, nper):
        fig, axs = plt.subplots(len(picks), 3, figsize=(16, 2.2 * len(picks)), sharex=True)
        for i, (g, name) in enumerate(picks):
            for j, c in enumerate(rd.CONDITIONS):
                run = runs[(g, c)]
                x = run.mic if kind == "mic" else run.acc[:, "xyz".index(kind[-1])]
                mid = len(x) // 2; half = int(5 * fs)
                seg = x[mid - half: mid + half]
                f, t, S = signal.spectrogram(seg - seg.mean(), fs=fs, nperseg=nper, noverlap=nper * 3 // 4)
                SdB = 10 * np.log10(S + 1e-9)
                ax = axs[i, j]
                ax.pcolormesh(t, f, SdB, shading="auto", vmin=np.percentile(SdB, 5), vmax=np.percentile(SdB, 99.5), cmap="magma")
                ax.set_ylim(0, fmax)
                if i == 0: ax.set_title(c, fontsize=11)
                if j == 0: ax.set_ylabel(name, fontsize=7)
        fig.suptitle(f"{kind}: 10 s from middle of run, dB colour scale per panel", fontsize=12)
        fig.tight_layout(); fig.savefig(OUT / fname, dpi=100); plt.close(fig)

    spec_fig("mic", "spectrogram_mic.png", rd.MIC_FS, 2500, 1024)
    for ax_ in "xyz":
        spec_fig(f"acc_{ax_}", f"spectrogram_acc_{ax_}.png", rd.ACC_FS, 1000, 512)

    # ---- PSD per arm: same sensor compared with itself across setups
    def psd_fig(kind, fname):
        fig, axs = plt.subplots(4, 3, figsize=(18, 13), sharex="col")
        for ai, arm in enumerate([1, 2, 3, 4]):
            for j, c in enumerate(rd.CONDITIONS):
                ax = axs[ai, j]
                for r in m[(m.arm == arm) & (m.condition == c)].itertuples():
                    run = rd.load_run(r)
                    if kind == "mic":
                        f, p = psd(run.mic, rd.MIC_FS, 8192)
                    else:
                        f, p = psd(run.acc[:, 2], rd.ACC_FS, 4096)
                    key = r.fault if r.fault != "H" else f"S{r.setup}"
                    ax.semilogy(f, p, lw=0.7, color=COL[key], label=f"{key} {r.motor}+{r.prop}")
                    sh = st.loc[st.file_id == r.file_id, "shaft_hz"].item()
                ax.set_xlim(0, 2500 if kind == "mic" else 1000)
                ax.legend(fontsize=7); ax.set_title(f"arm {arm} {c}", fontsize=9)
        fig.suptitle(f"Welch PSD, {kind}, raw ADC^2/Hz (same sensor across setups)", fontsize=12)
        fig.tight_layout(); fig.savefig(OUT / fname, dpi=100); plt.close(fig)

    psd_fig("mic", "psd_mic_by_arm.png")
    psd_fig("acc_z", "psd_acc_z_by_arm.png")
    print("figures in", OUT)


if __name__ == "__main__":
    main()
