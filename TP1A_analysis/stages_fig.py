import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

l = pd.read_csv("out/explorer_csv/level_over_time.csv")
x = l[(l.run == "A-C2") & (l.sensor == "V3")]
t, y = x.t_s.values, x.rms_counts.values

NAVY, TEAL, MINT, AMBER, GRAY = "#21295C", "#1C7293", "#02C39A", "#C97B0F", "#8A8F9E"
stages = [  # (start, end, label, color, alpha)
    (0.0, 1.4, "Motor off", GRAY, 0.12),
    (1.4, 2.5, "Spin-up", TEAL, 0.18),
    (2.5, 15.75, "Steady\n(only part used for scoring)", MINT, 0.20),
    (15.75, 19.1, "Spin-down", TEAL, 0.18),
    (19.1, 19.9, "Off", GRAY, 0.12),
]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
fig, ax = plt.subplots(figsize=(13, 6.2), dpi=150)
for s, e, lab, c, a in stages:
    ax.axvspan(s, e, color=c, alpha=a, lw=0)
    ypos = 214 if lab == "Spin-up" else 228
    ax.text((s + e) / 2, ypos, lab, ha="center", va="top", fontsize=12.5,
            color=NAVY, fontweight="bold" if "Steady" in lab else "normal")
for b in [1.4, 2.5, 15.75, 19.1]:
    ax.axvline(b, color=NAVY, lw=0.8, ls=(0, (4, 3)), alpha=0.6)

ax.plot(t, y, color=NAVY, lw=2.2, solid_capstyle="round", solid_joinstyle="round")

# annotations
ax.annotate("Motor switched on", xy=(1.5, 30), xytext=(3.2, 40), fontsize=11, color=NAVY,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
ax.annotate("Throttle cut", xy=(16.62, 62), xytext=(17.0, 140), fontsize=11, color=NAVY,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
ax.annotate("Prop coasting\nto a stop", xy=(17.8, 11), xytext=(17.15, 62), fontsize=11, color=NAVY,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
ax.annotate("", xy=(15.75, 200), xytext=(16.75, 200), arrowprops=dict(arrowstyle="<->", color=AMBER, lw=1.4))
ax.text(16.9, 200, "1 s safety trim", ha="left", va="center", fontsize=10.5, color=AMBER)
ax.annotate("", xy=(1.5, 200), xytext=(2.5, 200), arrowprops=dict(arrowstyle="<->", color=AMBER, lw=1.4))
ax.text(2.65, 200, "1 s safety trim", ha="left", va="center", fontsize=10.5, color=AMBER)

ax.set_xlim(0, 19.9)
ax.set_ylim(0, 235)
ax.set_xlabel("Time since recording started (seconds)", fontsize=13, color=NAVY)
ax.set_ylabel("Vibration level at V3\n(RMS, raw ADC counts)", fontsize=13, color=NAVY)
ax.set_title("Example: Block A (healthy MH1 + PH1), C2 mid throttle. Level computed every 0.25 s.",
             loc="left", fontsize=11, color="#555B6E", pad=10)
fig.suptitle("The four stages of every TP1A recording", x=0.02, ha="left", fontsize=17, color=NAVY)
for sp in ["top", "right"]:
    ax.spines[sp].set_visible(False)
for sp in ["left", "bottom"]:
    ax.spines[sp].set_color("#9AA0AE")
ax.tick_params(colors="#555B6E")
ax.grid(axis="y", color="#E3E5EA", lw=0.8)
ax.set_axisbelow(True)
fig.tight_layout()
out = "TP1A_recording_stages.png"
fig.savefig(out, facecolor="white")
print(out)
