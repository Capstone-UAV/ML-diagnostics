"""One 1 s window, from raw samples to the 24-number model input row.
Usage: python record_fig.py <TP1A data folder> <sensor V1..V4|M1..M4> [out.png] [window_start_s]"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tp1a_core as c
from tp1a_metrics import psd, bands, MIC_EDGES, ACC_EDGES

root, sensor = sys.argv[1], sys.argv[2]
out = sys.argv[3] if len(sys.argv) > 3 else f"TP1A_record_{sensor}.png"
t0 = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0
is_mic = sensor.startswith("M")

rec = [r for r in c.find_recordings(root) if r["block"] == "A" and r["cond"] == "C2"][0]
d = c.load_recording(rec)
fs = d["mic_fs"] if is_mic else c.ACC_FS
x = d["mic"][sensor].copy() if is_mic else d["acc"][sensor].copy()
if is_mic:  # stray out-of-range samples: display/compute copy only
    bad = np.where(x > c.ADC_MAX)[0]
    if len(bad):
        good = np.where(x <= c.ADC_MAX)[0]
        x[bad] = np.interp(bad, good, x[good])
a0 = int(t0 * fs)
a1 = a0 + int(fs)
w = x[a0:a1] if is_mic else x[:, a0:a1]
nper = 2048 if is_mic else 512
edges = MIC_EDGES if is_mic else ACC_EDGES
f, P = psd(w, fs, nper)
feat = bands(f, P, edges)
db = 10 * np.log10(P + 1e-12)

NAVY, TEAL, MINT, AMBER, GRAY = "#21295C", "#1C7293", "#02C39A", "#C97B0F", "#8A8F9E"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11.5})
fig, ax = plt.subplots(4, 1, figsize=(13, 15), dpi=150, gridspec_kw={"height_ratios": [1.15, 1.2, 1.2, 1.2]})
for a in ax:
    for sp in ["top", "right"]:
        a.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        a.spines[sp].set_color("#9AA0AE")
    a.tick_params(colors="#555B6E")
    a.grid(axis="y", color="#E3E5EA", lw=0.8)
    a.set_axisbelow(True)


def ttl(a, s):
    a.set_title(s, loc="left", fontsize=12.5, color=NAVY, fontweight="bold", pad=8)


tt = np.arange(len(w.T if not is_mic else w)) / fs
# 1 raw
if is_mic:
    ax[0].plot(tt, w, color=NAVY, lw=0.6)
    ax[0].axhline(0, color=AMBER, lw=0.8, ls=":")
    ax[0].axhline(4095, color=AMBER, lw=0.8, ls=":")
    ax[0].text(0.5, 4130, "ADC ceiling 4095", ha="center", va="bottom", color=AMBER, fontsize=10, bbox=dict(fc="white", ec="none", pad=1.5))
    ax[0].text(0.5, -60, "ADC floor 0", ha="center", va="top", color=AMBER, fontsize=10, bbox=dict(fc="white", ec="none", pad=1.5))
    ax[0].set_ylim(-420, 4500)
    ttl(ax[0], f"1. Raw window: 1 second of {sensor} output = {len(w)} numbers (one per sample)")
    ax[0].set_ylabel("ADC count")
else:
    for i, (ax_name, col) in enumerate(zip("xyz", [NAVY, TEAL, MINT])):
        ax[0].plot(tt, w[i], color=col, lw=0.9, label=f"{sensor} {ax_name} axis")
    ax[0].set_ylim(0, 3300)
    ax[0].legend(loc="upper right", ncol=3, frameon=False, fontsize=10.5)
    ttl(ax[0], f"1. Raw window: 1 second of {sensor} output = {w.shape[1]} samples x 3 axes = {w.size} numbers")
    ax[0].set_ylabel("ADC count")
ax[0].set_xlabel(f"Time inside the window (s), taken from t = {t0:g} s to {t0 + 1:g} s of recording A-C2", color=NAVY)
ax[0].set_xlim(0, 1)

# 2 spectrum
sel = (f >= edges[0]) & (f <= edges[-1])
ax[1].plot(f[sel], db[sel], color=NAVY, lw=1.6)
ax[1].set_xscale("log")
ax[1].set_xlim(edges[0], edges[-1])
ttl(ax[1], "2. Remove the average (DC offset), split into frequencies (power spectrum)"
    + ("" if is_mic else ", add the 3 axes"))
ax[1].set_ylabel("Power (dB)")
ax[1].set_xlabel("Frequency (Hz, log scale)", color=NAVY)
TICKS = [t for t in (10, 20, 50, 100, 200, 500, 1000, 2000) if edges[0] <= t <= edges[-1]] + [int(round(edges[0])), int(round(edges[-1]))]
TICKS = sorted(set(TICKS))
k = np.argmax(P[(f >= (60 if not is_mic else 200)) & (f <= (250 if not is_mic else 600))]) + np.argmin(np.abs(f - (60 if not is_mic else 200)))
ax[1].annotate(f"peak at {f[k]:.0f} Hz\n" + ("(shaft rotation)" if not is_mic else "(blade pass, 3 x rotation)"),
               xy=(f[k], db[k]), xytext=(f[k] * 1.6, db[k] + (-12 if is_mic else 2)), fontsize=10.5, color=NAVY,
               arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))

# 3 bands
ax[2].plot(f[sel], db[sel], color=GRAY, lw=1.0)
for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
    ax[2].axvspan(lo, hi, color=MINT if i % 2 == 0 else TEAL, alpha=0.16, lw=0)
    ax[2].hlines(feat[i], lo, hi, color=NAVY, lw=3)
    ax[2].text(np.sqrt(lo * hi), ax[2].get_ylim()[0], "", fontsize=7)
ax[2].set_xscale("log")
ax[2].set_xlim(edges[0], edges[-1])
ymin, ymax = ax[2].get_ylim()
for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
    ax[2].text(np.sqrt(lo * hi), ymax, str(i + 1), ha="center", va="top", fontsize=8.5, color=NAVY)
ttl(ax[2], "3. Cut the frequency axis into 24 log-spaced bands, average the power inside each band (thick bar)")
ax[2].set_ylabel("Power (dB)")
ax[2].set_xlabel("Frequency (Hz, log scale). Band numbers 1 to 24 along the top", color=NAVY)

# 4 feature row
cols = [MINT if i % 2 == 0 else TEAL for i in range(24)]
ax[3].bar(np.arange(1, 25), feat, color=cols, width=0.8)
ax[3].set_xticks(np.arange(1, 25))
ax[3].set_xticklabels([f"{np.sqrt(lo * hi):.0f}" for lo, hi in zip(edges[:-1], edges[1:])], rotation=60, fontsize=8.5)
ax[3].set_ylim(min(feat.min() - 3, 0), feat.max() + 4)
ttl(ax[3], "4. Model input: one row of 24 features (the thick bars from step 3, one number per band)")
ax[3].set_ylabel("Band power (dB)\n= feature value")
ax[3].set_xlabel("Feature 1 to 24, labelled by band centre frequency (Hz)", color=NAVY)
vals = ", ".join(f"{v:.1f}" for v in feat)
for a in (ax[1], ax[2]):
    a.set_xticks(TICKS); a.set_xticklabels([str(t) for t in TICKS]); a.minorticks_off()
if not is_mic:
    k2 = np.argmax(P[(f >= 330) & (f <= 440)]) + np.argmin(np.abs(f - 330))
    ax[1].annotate(f"peak at {f[k2]:.0f} Hz\n(blade pass, 3 x rotation)", xy=(f[k2], db[k2]), xytext=(f[k2] * 1.25, db[k2] - 4), fontsize=10.5, color=NAVY, arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
fig.text(0.07, 0.012, "Row fed to the model (24 numbers, dB):\n" + "\n".join(
    ", ".join(f"{v:.1f}" for v in feat[i:i + 8]) for i in range(0, 24, 8)), fontsize=10, family="monospace", color=NAVY, va="bottom")
fig.suptitle(f"From raw sensor samples to one model input row: {sensor}, healthy motor + prop, mid throttle (A-C2)",
             x=0.02, y=0.992, ha="left", fontsize=15.5, color=NAVY)
fig.tight_layout(rect=(0, 0.075, 1, 0.975), h_pad=2.2)
fig.savefig(out, facecolor="white")
print(out, "features:", np.round(feat, 1).tolist())
