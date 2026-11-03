"""TP1A one-page verdict figure. Usage: python summary_fig.py <scoreboard.csv> [out.png]"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sb = pd.read_csv(sys.argv[1]).set_index("sensor")
out = sys.argv[2] if len(sys.argv) > 2 else "TP1A_verdict_summary.png"
NAVY, TEAL, MINT, AMBER, GRAY, LIGHT = "#21295C", "#1C7293", "#02C39A", "#C97B0F", "#8A8F9E", "#C9CDD6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11.5})
fig, ax = plt.subplots(2, 2, figsize=(16, 9), dpi=150)


def style(a):
    for sp in ["top", "right"]:
        a.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        a.spines[sp].set_color("#9AA0AE")
    a.tick_params(colors="#555B6E")
    a.grid(axis="y", color="#E3E5EA", lw=0.8)
    a.set_axisbelow(True)


def ttl(a, s, sub):
    a.set_title(s, loc="left", fontsize=13, color=NAVY, fontweight="bold", pad=22)
    a.text(0, 1.02, sub, transform=a.transAxes, fontsize=10.5, color="#555B6E", va="bottom")


V = ["V1", "V2", "V3", "V4"]
M = ["M1", "M2", "M3", "M4"]

# A: vibration accuracy
a = ax[0, 0]; style(a)
for i, v in enumerate(V):
    r = sb.loc[v]; col = MINT if v == "V3" else LIGHT
    a.scatter([i], [r.acc3_mean], s=260, color=MINT if v == "V3" else GRAY, zorder=3, edgecolor="white", lw=2)
    a.vlines(i, r.acc3_min, r.acc3_max, color=NAVY, lw=2)
    a.hlines([r.acc3_min, r.acc3_max], i - 0.08, i + 0.08, color=NAVY, lw=2)
    a.text(i, r.acc3_max + 0.015, f"{r.acc3_mean:.2f}", ha="center", va="bottom", color=NAVY,
           fontweight="bold" if v == "V3" else "normal")
a.set_xticks(range(4)); a.set_xticklabels(V)
a.set_ylim(0.5, 1.08); a.set_ylabel("Correct healthy / prop / motor call")
ttl(a, "Vibration: V3 tells the 3 states apart best",
    "Dot = average over 6 analysis settings, line = worst to best setting")

# B: vibration rest noise
a = ax[0, 1]; style(a)
for i, v in enumerate(V):
    n = sb.loc[v].quiet_noise_counts
    a.bar(i, n, color=MINT if v == "V3" else LIGHT, width=0.6)
    a.text(i, n + 0.08, f"{n:.1f}", ha="center", va="bottom", color=NAVY, fontweight="bold" if v == "V3" else "normal")
a.set_xticks(range(4)); a.set_xticklabels(V)
a.set_ylim(0, 4.4); a.set_ylabel("Noise with motor off (ADC counts)")
ttl(a, "Vibration: V3 is also the quietest at rest", "Lower = cleaner baseline. No accelerometer ever clipped")

# C: mic clipping
a = ax[1, 0]; style(a)
w = 0.26
for j, (c, col) in enumerate(zip(["C1", "C2", "C3"], [MINT, TEAL, NAVY])):
    vals = [sb.loc[m][f"sat_{c}_pct"] for m in M]
    a.bar([i + (j - 1) * w for i in range(4)], vals, width=w - 0.03, color=col, label=f"{c} ({['35', '55', '75'][j]}% throttle)")
for i, m in enumerate(M):
    a.text(i - w, sb.loc[m].sat_C1_pct + 2, f"{sb.loc[m].sat_C1_pct:.0f}", ha="center", va="bottom", fontsize=9.5, color=NAVY)
a.set_xticks(range(4)); a.set_xticklabels([f"{m}\n{sb.loc[m].position}" for m in M], fontsize=10)
a.set_ylim(0, 112); a.set_ylabel("Samples clipped (%)")
a.legend(loc="upper right", ncol=3, frameon=False, fontsize=9.5, bbox_to_anchor=(1, 1.0))
ttl(a, "Mic: M4 (above prop) is the only one clean at low throttle",
    "Clipped samples during steady running. Under-prop mics sit in the prop's downwash")

# D: mic rest noise
a = ax[1, 1]; style(a)
for i, m in enumerate(M):
    n = sb.loc[m].quiet_noise_counts
    a.bar(i, n, color=GRAY, width=0.6)
    a.text(i, n + 0.4, f"{n:.1f}", ha="center", va="bottom", color=NAVY)
a.set_xticks(range(4)); a.set_xticklabels(M)
a.set_ylim(0, 22); a.set_ylabel("Noise with motor off (ADC counts)")
ttl(a, "Mic: all four behave the same in silence",
    "So the clipping comes from where each mic sits, not from bad hardware")

fig.suptitle("TP1A verdict: vibration at V3, microphone at M4 (above prop, facing down), drop C4",
             x=0.015, y=0.995, ha="left", fontsize=17, color=NAVY, fontweight="bold")
fig.text(0.015, 0.935, "Session 10-14-2026, arm L1, blocks A healthy / B prop fault / C motor fault, steady C1 to C3. "
         "M4 is provisional until mic gain is lowered; V3 location to be named from the mounting photo.",
         fontsize=10.5, color="#555B6E")
fig.tight_layout(rect=(0, 0, 1, 0.93), h_pad=3, w_pad=4)
fig.savefig(out, facecolor="white")
print(out)
