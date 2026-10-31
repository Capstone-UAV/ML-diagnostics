#!/usr/bin/env python3
"""AeroSense Assignment 8: compute PERT effort, effort matrix, buffer, critical path, and draw the Gantt chart.
Run from this folder: python3 plan_tables.py  -> writes plan_tables.json, AeroSense_Gantt.png, prints Markdown tables."""
import json, datetime as dt
import numpy as np
D = lambda s: dt.date.fromisoformat(s)
MEMBERS = ["Taha", "Muslim", "Abhishek"]
# id, short name, owner, start, end, deps (FS unless marked SS), O, M, P, split T/M/A
TASKS = [
 ("T01","Mount M4 + V3 at L1 to L4, verify clipping (C1)","Taha","2026-11-02","2026-11-10",["M-10"],6,10,18,(70,15,15)),
 ("T16","Document system test plan TC-xx (C1 to C8)","Taha","2026-11-02","2026-11-13",["M-12"],8,12,20,(70,15,15)),
 ("T06","PX4 motor test + ASN_* verdict spike (G5, E1)","Muslim","2026-11-02","2026-11-13",[],8,14,28,(10,80,10)),
 ("T11","Record Setups 1 to 6, 280 files (C4, D1)","Abhishek","2026-11-04","2026-11-20",["T01"],15,20,30,(20,20,60)),
 ("T07","Develop G5 FcLink","Muslim","2026-11-16","2026-12-04",["T06"],12,18,30,(5,85,10)),
 ("T12","Develop C5 + C7, train first calibrated model","Abhishek","2026-11-23","2026-12-02",["T11 (Setups 1 and 2)"],14,22,36,(5,5,90)),
 ("T02","Develop C1 firmware frame v2 + I6c","Taha","2027-01-11","2027-01-22",["T01"],12,18,30,(80,15,5)),
 ("T08","Develop C2 Stream Ingest","Muslim","2027-01-11","2027-01-22",["T02 (SS)"],10,16,26,(10,80,10)),
 ("T13","Validate model vs AC-01.3, promote (C7)","Abhishek","2027-01-11","2027-01-22",["T12"],8,12,20,(5,5,90)),
 ("T03","Develop C8 Operator Console","Taha","2027-01-25","2027-02-05",["T09 (SS)"],10,16,26,(80,5,15)),
 ("T09","Develop C3 Test Run Controller","Muslim","2027-01-25","2027-02-05",["T07","T08"],14,22,36,(5,80,15)),
 ("T14","Develop C4 catalog + G3 Configuration","Abhishek","2027-01-25","2027-02-05",["T11"],12,18,28,(5,10,85)),
 ("T04","Develop G1, G2, G4","Taha","2027-02-08","2027-02-19",["T03"],12,18,28,(85,5,10)),
 ("T10","Develop PX4 arming module + I14 delivery (E1, C6)","Muslim","2027-02-08","2027-02-19",["T06","T07","T15 (SS)"],10,18,36,(5,80,15)),
 ("T15","Develop C6 Anomaly Scorer & Verdict","Abhishek","2027-02-08","2027-02-19",["T13","T14"],10,16,24,(5,10,85)),
 ("T05","System test on rig, record TC pass/fail (C1 to C8)","Taha","2027-03-08","2027-03-26",["T16","T03","T04","T09","T10","T15","PB3"],10,16,28,(60,20,20)),
]
ORDER = ["T01","T02","T03","T04","T05","T16","T06","T07","T08","T09","T10","T11","T12","T13","T14","T15"]
PB = [("PB1","Re-record rejected runs, before M-16","2026-11-23","2026-11-24"),
      ("PB2","Buffer before M-18 / M-19","2026-12-03","2026-12-04"),
      ("PB3","Integration block, before M-24","2027-02-22","2027-03-05"),
      ("PB4","Freeze and rehearse, before M-26","2027-03-29","2027-04-02")]
SHADE = [("Thanksgiving","2026-11-26","2026-11-27"),("Finals","2026-12-07","2026-12-12"),
         ("Winter break","2026-12-13","2027-01-10"),("Spring break","2027-03-15","2027-03-19")]
MILES = [("M-13","Rig ready","2026-11-10"),("M-14","PX4 spike decision","2026-11-13"),("M-15","Test plan (course)","2026-11-13"),
 ("M-16","Dataset complete","2026-11-25"),("M-17","Final Design Report","2026-12-02"),("M-18","First model","2026-12-04"),
 ("M-19","Week 14 report","2026-12-04"),("M-20","Spring kickoff","2027-01-13"),("M-21","Model ACTIVE, link layer","2027-01-22"),
 ("M-22","Dry run","2027-02-05"),("M-23","Verdict path","2027-02-19"),("M-24","Integrated v1","2027-03-05"),
 ("M-25","System test done","2027-03-26"),("M-26","Expo-ready","2027-04-02"),("M-27","CEAS Expo","2027-04-09")]
HOL = set()
for _, a, b in SHADE:
    d = D(a)
    while d <= D(b): HOL.add(d); d += dt.timedelta(1)
def wdays(a, b):
    d, n = D(a), 0
    while d <= D(b):
        if d.weekday() < 5 and d not in HOL: n += 1
        d += dt.timedelta(1)
    return n
r05 = lambda x: round(x * 2) / 2
rows = {}
for t in TASKS:
    tid, name, own, s, e, deps, O, M, P, sp = t
    E = (O + 4 * M + P) / 6
    hrs = [r05(E * p / 100) for p in sp]
    bpct = 20 if P / M >= 1.8 else 15
    rows[tid] = dict(id=tid, name=name, owner=own, start=s, end=e, deps=deps, O=O, M=M, P=P, E=round(E, 1),
                     hours=dict(zip(MEMBERS, hrs)), row_total=sum(hrs), buffer_pct=bpct,
                     buffer_h=r05(E * bpct / 100), planned_h=r05(E * (1 + bpct / 100)), wdays=wdays(s, e))
# critical path: longest chain (in working days) ending at T05 through finish-to-start task deps
fs = {tid: [d.split()[0] for d in r["deps"] if d.split()[0] in rows and "(SS)" not in d] for tid, r in rows.items()}
memo = {}
def longest(tid):
    if tid in memo: return memo[tid]
    best = (0, [])
    for p in fs[tid]:
        L = longest(p)
        if L[0] > best[0]: best = L
    memo[tid] = (best[0] + rows[tid]["wdays"], best[1] + [tid]); return memo[tid]
crit = longest("T05")[1]
for tid in rows: rows[tid]["critical"] = tid in crit
col = {m: sum(rows[t]["hours"][m] for t in rows) for m in MEMBERS}
grand = sum(col.values()); mean = grand / 3
out = dict(rows=[rows[t] for t in ORDER], col=col, grand=grand, mean=mean,
           spread_pct={m: round(100 * (col[m] - mean) / mean, 1) for m in MEMBERS},
           crit=crit, crit_wdays=longest("T05")[0])
json.dump(out, open("plan_tables.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ["col", "grand", "mean", "spread_pct", "crit", "crit_wdays"]}, indent=1))
for t in ORDER:
    r = rows[t]; print(t, r["E"], r["hours"], r["row_total"], r["buffer_pct"], r["buffer_h"], r["planned_h"], r["wdays"], r["critical"])

# ---- Gantt ----
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.patches import Patch
COL = {"Taha": "#1C7293", "Muslim": "#C97B0F", "Abhishek": "#21295C"}
HAT = {"Taha": "", "Muslim": "///", "Abhishek": ".."}
fig, ax = plt.subplots(figsize=(15, 8.2), dpi=150)
ylabels = []
order = sorted(ORDER, key=lambda t: (rows[t]["start"], t))
for i, t in enumerate(order):
    r = rows[t]; s, e = D(r["start"]), D(r["end"]) + dt.timedelta(1)
    ax.barh(i, (e - s).days, left=mdates.date2num(s), height=0.6, color=COL[r["owner"]], hatch=HAT[r["owner"]],
            edgecolor="red" if r["critical"] else "white", linewidth=2.4 if r["critical"] else 0.5)
    ylabels.append(f'{t} {r["owner"]}: {r["name"]}' + ("  [CP]" if r["critical"] else ""))
n = len(order)
for j, (pid, nm, a, b) in enumerate(PB):
    ax.barh(n + 0.2, (D(b) - D(a)).days + 1, left=mdates.date2num(D(a)), height=0.6, color="#02C39A", edgecolor="black")
    ax.text(mdates.date2num(D(a)), n + 0.75, pid, fontsize=7, va="top")
ylabels.append("Protected buffer blocks PB1 to PB4")
for nm, a, b in SHADE:
    ax.axvspan(mdates.date2num(D(a)), mdates.date2num(D(b) + dt.timedelta(1)), color="#cccccc", alpha=0.5, zorder=0)
    ax.text(mdates.date2num(D(a)) + 0.5, -1.5, nm, fontsize=7.5, rotation=0, va="top", color="#333")
ym = n + 1.4
for k, (mid, nm, d) in enumerate(MILES):
    x = mdates.date2num(D(d)); y = ym + (k % 3) * 0.55
    ax.plot(x, ym, marker="D", color="black", markersize=6)
    ax.axvline(x, color="#999", lw=0.4, ls=":", zorder=0)
    ax.text(x, y + 0.35, mid, fontsize=6.5, ha="center", rotation=0)
ylabels.append("Milestones (diamonds)")
ax.set_yticks(list(range(n)) + [n + 0.2, ym]); ax.set_yticklabels(ylabels, fontsize=7.5)
ax.set_ylim(ym + 2.2, -2.2)
ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=0))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y")); ax.grid(axis="x", which="minor", color="#eee")
ax.set_xlim(mdates.date2num(D("2026-10-26")), mdates.date2num(D("2027-04-12")))
ax.legend(handles=[Patch(facecolor=COL[m], hatch=HAT[m], label=f"Owner: {m}") for m in MEMBERS] +
          [Patch(facecolor="white", edgecolor="red", linewidth=2, label="Critical path [CP]"),
           Patch(facecolor="#02C39A", edgecolor="black", label="Protected buffer"),
           Patch(facecolor="#cccccc", label="No work (holiday, finals, break)")], loc="upper left", bbox_to_anchor=(0.47, 0.88), fontsize=7.5, framealpha=1)
ax.set_title("AeroSense plan, Nov 2026 to Apr 2027 (Table 1 is authoritative)", fontsize=11)
plt.tight_layout(); plt.savefig("AeroSense_Gantt.png"); print("gantt ok")
