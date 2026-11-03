"""Four stages of a TP1A recording, seen by two microphones (A-C2). Usage: python mic_stages_fig.py <TP1A data folder> [out.png]"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tp1a_core as c

root = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else "TP1A_mic_recording_stages.png"
rec = [r for r in c.find_recordings(root) if r["block"] == "A" and r["cond"] == "C2"][0]
d = c.load_recording(rec)
fs = d["mic_fs"]


def levels(x):
    x = x.copy()
    bad = np.where(x > c.ADC_MAX)[0]  # a few stray out-of-range samples (display only; source file untouched)
    if len(bad):
        good = np.where(x <= c.ADC_MAX)[0]
        x[bad] = np.interp(bad, good, x[good])
    n = int(0.25 * fs)
    t, rms, sat = [], [], []
    for i in range(0, len(x) - n + 1, n):
        w = x[i:i + n]
        t.append((i + n / 2) / fs)
        rms.append(np.sqrt(np.mean((w - np.median(w)) ** 2)))
        sat.append(100 * np.mean((w <= c.ADC_MIN) | (w >= c.ADC_MAX)))
    return np.array(t), np.array(rms), np.array(sat)


NAVY, TEAL, MINT, AMBER, GRAY = "#21295C", "#1C7293", "#02C39A", "#C97B0F", "#8A8F9E"
stages = [(0.0, 1.4, "Motor\noff", GRAY, 0.12), (1.4, 2.5, "Spin-\nup", TEAL, 0.18),
          (2.5, 15.75, "Steady\n(only part used for scoring)", MINT, 0.20),
          (15.75, 17.6, "Spin-down", TEAL, 0.18), (17.6, 19.9, "Off", GRAY, 0.12)]
t, r4, s4 = levels(d["mic"]["M4"])
_, r1, s1 = levels(d["mic"]["M1"])

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12.5})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(13, 8.4), dpi=150, sharex=True, gridspec_kw={"height_ratios": [3, 2]})
for ax in (a1, a2):
    for s, e, lab, col, al in stages:
        ax.axvspan(s, e, color=col, alpha=al, lw=0)
    for b in [1.4, 2.5, 15.75, 17.6]:
        ax.axvline(b, color=NAVY, lw=0.8, ls=(0, (4, 3)), alpha=0.6)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color("#9AA0AE")
    ax.tick_params(colors="#555B6E")
    ax.grid(axis="y", color="#E3E5EA", lw=0.8)
    ax.set_axisbelow(True)

a1.plot(t, r1, color=AMBER, lw=1.8, label="M1 (under prop, angled)")
a1.plot(t, r4, color=NAVY, lw=2.2, label="M4 (above prop, facing down)")
a1.set_ylim(0, 4300)
a1.set_ylabel("Sound level\n(RMS, raw ADC counts)", color=NAVY)
for s, e, lab, col, al in stages:
    a1.text((s + e) / 2, 4230, lab, ha="center", va="top", fontsize=11.5, color=NAVY,
            fontweight="bold" if "Steady" in lab else "normal")
a1.annotate("Motor switched on", xy=(1.55, 1100), xytext=(3.6, 500), fontsize=10.5, color=NAVY,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
a1.annotate("Throttle cut", xy=(16.35, 1450), xytext=(16.9, 2300), fontsize=10.5, color=NAVY,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
a1.legend(loc="upper center", bbox_to_anchor=(0.5, 0.80), ncol=2, frameon=False, fontsize=11)

a2.plot(t, s1, color=AMBER, lw=1.8)
a2.plot(t, s4, color=NAVY, lw=2.2)
a2.set_ylim(0, 108)
a2.set_ylabel("Clipped samples\n(% of each 0.25 s slice)", color=NAVY)
a2.set_xlabel("Time since recording started (seconds)", color=NAVY)
a2.text(9, 88, "M1 clips almost all the time", color=AMBER, ha="center", va="top", fontsize=10.5)
a2.text(9, 22, "M4 clips only part of the time", color=NAVY, ha="center", va="top", fontsize=10.5)
a2.set_xlim(0, 19.9)

fig.suptitle("The four stages of a recording, as heard by two microphones", x=0.02, y=0.99, ha="left", fontsize=16.5, color=NAVY)
fig.text(0.02, 0.945, "Block A (healthy MH1 + PH1), C2 mid throttle. Level and clipping computed every 0.25 s.",
         fontsize=10.5, color="#555B6E")
fig.tight_layout(rect=(0, 0, 1, 0.935))
fig.savefig(out, facecolor="white")
print(out)
