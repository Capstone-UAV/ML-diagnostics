"""Blade-pass frequency and level per 10 s block, every run (RPM stability check)."""
import numpy as np, pandas as pd
from scipy import signal
import r2_data as rd
from pathlib import Path
OUT = Path(__file__).resolve().parent / "out_eda"
rows = []
for r in rd.manifest().itertuples():
    run = rd.load_run(r); n = int(10 * rd.MIC_FS)
    for k in range(len(run.mic) // n):
        x = run.mic[k*n:(k+1)*n]
        f, p = signal.welch(x - x.mean(), rd.MIC_FS, nperseg=16384)
        s = (f >= 180) & (f <= 450); bpf = f[s][np.argmax(p[s])]
        rows.append(dict(file_id=r.file_id, group=r.group, condition=r.condition, fault=r.fault,
                         block=k, bpf_hz=bpf, rpm=bpf / 3 * 60, mic_rms=x.std()))
d = pd.DataFrame(rows); d.to_csv(OUT / "bpf_per_10s.csv", index=False)
g = d.groupby(["file_id", "group", "condition", "fault"]).agg(
    rpm_first=("rpm", "first"), rpm_last=("rpm", "last"), rpm_med=("rpm", "median"), rpm_sd=("rpm", "std"),
    rms_first=("mic_rms", "first"), rms_last=("mic_rms", "last")).reset_index()
g["rms_ratio"] = g.rms_last / g.rms_first
print(g.sort_values(["condition", "group"]).round(2).to_string())
