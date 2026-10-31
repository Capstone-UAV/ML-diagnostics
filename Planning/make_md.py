#!/usr/bin/env python3
"""Builds AeroSense_Plan.md and ../Tasklist.md from plan_tables.json (run plan_tables.py first)."""
import json
J = json.load(open("plan_tables.json")); R = {r["id"]: r for r in J["rows"]}
M3 = ["Taha", "Muslim", "Abhishek"]
STMT = {
"T01":"Obtain and mount the final M4 microphones and V3 accelerometers at all four locations L1 to L4 with the revised microphone gain, and verify clipping at or below 1 % on each channel (C1 Sensor Acquisition Node)",
"T02":"Develop the C1 firmware frame v2 (I6) and I6c control messages (HELLO, START, STOP, PING) over native USB, and measure frame loss with all 8 channels streaming (C1 Sensor Acquisition Node)",
"T03":"Develop the C8 Operator Console: I1 command grammar, screens, abort on any key, and the worded result banner (C8 Operator Console)",
"T04":"Develop G1 Authentication and authorization, G2 Notifications, and G4 Logging: roles.toml, Auth.require, Notifier with ALERT acknowledgement, JSON-lines logger, and verdicts.jsonl (glue components G1, G2, G4)",
"T05":"Test the integrated station on the rig against the system test plan: UC-01 and UC-02 flows, the 2 s and 1 s stop budgets, and accessibility, recording pass or fail for every test case (verification across C1 to C8)",
"T06":"Investigate PX4 1.13.3 motor test (MAV_CMD_DO_MOTOR_TEST with a 1.5 s expiry resent every 0.5 s), custom ASN_* verdict parameters, and ESC RPM telemetry in a bench spike, and record a go or fallback decision (G5 MAVLink link manager and E1 flight controller; closes K-3, K-4, K-7)",
"T07":"Develop G5 FcLink, the MAVLink link manager: single owner thread, P0 to P3 priority queue, motor_test, stop_all, telemetry, set_params and get_params (G5 MAVLink link manager)",
"T08":"Develop C2 Stream Ingest: frame v2 decoder, 2 s ring buffers, 10 Hz channel watchdog, I7 channel events, and I8 sample blocks, first against a frame simulator and then the real node (C2 Stream Ingest)",
"T09":"Develop the C3 Test Run Controller state machine: SELF_CHECK, AWAIT_CONFIRM, condition plan, 100 ms watchdog, and abort reasons (C3 Test Run Controller)",
"T10":"Develop the PX4 arming-check module and I14 verdict delivery (write ASN_VERDICT last, read back, 3 retries), or the laptop-only fallback if T06 failed (E1 flight controller and C6 Anomaly Scorer & Verdict delivery)",
"T11":"Obtain the labeled main dataset by recording Setups 1 to 6 (70 runs, 280 files) one location at a time per test plan sheet 04_Data_Recording, with per-run QC and battery logging (C4 Run Recorder, data store D1)",
"T12":"Develop the C5 Feature Extractor and C7 Model Trainer (Algorithm C, leave-one-round-out E95) and train the first calibrated healthy-only 1D CNN autoencoder (C5 Feature Extractor, C7 Model Trainer)",
"T13":"Validate the candidate model on the Test split against AC-01.3 (at least 90 % detection, at most 10 % false alarms), compare baselines, and promote it to ACTIVE (C7 Model Trainer evaluate and promote)",
"T14":"Develop the C4 Run Recorder catalog (SQLite schema with trg_no_leak, I10 workbook import, Algorithm B, I15 manifest export) and G3 Configuration, and import the recorded dataset (C4 Run Recorder, G3 Configuration)",
"T15":"Develop the C6 Anomaly Scorer & Verdict: Algorithm A, 2-of-3 window vote, VerdictRecord, latest_verdict, and the 10 s scoring budget (C6 Anomaly Scorer & Verdict)",
"T16":"Document the system test plan with one test case TC-xx per REQ, NFR, and CON, giving procedure, pass condition, and rig setup (verification across C1 to C8)",
}
ORD = [f"T{i:02d}" for i in range(1, 17)]
def d(s):
    import datetime as dt; x = dt.date.fromisoformat(s); return x.strftime("%b %d, %Y").replace(" 0", " ")
L = []
A = L.append
A("<style>td:first-child{white-space:nowrap}</style>\n")
A("# AeroSense Project Plan: Task List, Milestones, Timeline, and Effort Matrix\n")
A("**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\\")
A("**Team:** AeroSense: Abhishek Chandra (Computer Science), Taha Momayiz (Computer Engineering), Muslim Khzir (Computer Science)\\")
A("**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures); secondary advisor Dr. Manish Kumar\\")
A("**Assignment:** Assignment 8: Assignment #5 Task List and Assignment #6 Milestones, Timeline, and Effort Matrix, Fall 2026\\")
A("**Repository:** https://github.com/Capstone-UAV/ML-diagnostics: `Tasklist.md` at the root, plan sources in `Planning/` (`AeroSense_Plan.md`, `plan_tables.py`, `AeroSense_Gantt.png`)\n")
A("This plan turns the finished design (D0, D1, D2) into owned, dated work from November 2, 2026 to the CEAS Expo in April 2027. Component names and IDs are the ones in `Project-Description.md` and Designs D0 to D2. Every number in Tables 1 and 2 is computed by `plan_tables.py` from the three-point estimates, so the tables, the Gantt figure, and the totals always agree.\n")
A("**Status at the start of the plan (October 29, 2026).** Test Plan 1A is done and the sensor positions are final: vibration V3 and microphone M4, replicated on all four locations. Test Plan 1B was dropped, and the main recording will run one location at a time (closes D-09 and K-2). During recording the microphones saturated the ADC and blacked out; the gain was changed and the microphones were raised slightly, which the advisor reviewed on October 21. The main recording starts the week of November 2.\n")
A("## 1. Task List (Assignment #5)\n")
A("Sixteen tasks, five or six per member, each one to two weeks. The same list is `Tasklist.md` in the repository root.\n")
for t in ORD:
    A(f"{t}. {STMT[t]}. Owner: {R[t]['owner']}.\n")
A("Owners follow the D0 and D2 component ownership: Taha owns C1, C8, G1, G2; Muslim owns C2, C3, G5 and the flight controller link; Abhishek owns C4 to C7 and G3. One change from D2: G4 Logging moves from Abhishek to Taha (T04) to balance effort (Part 4).\n")
MIL = [
("M-01","A1 Professional biography","Each member's background and role is documented","2026-08-31","Submitted on Canvas","Instructor","Complete"),
("M-02","A2 Team formed, advisor confirmed","Team of three registered; advisor agreement in the first advisor meeting (Sep 9)","2026-09-07","Team table and signed participation agreement","Instructor, Prissha Chawla","Complete"),
("M-03","A3 Project description, constraints essay, team contract","Scope, the seven constraints, and working rules are agreed","2026-09-14","Documents submitted (PDFs Sep 21); contract signed by the advisor","Instructor, Prissha Chawla","Complete"),
("M-04","Week 4 user stories and use cases","Stakeholders, US-01 to US-05, UC-01, UC-02, and acceptance criteria exist","2026-09-29","`User_Stories.md` committed","Instructor","Complete"),
("M-05","Progress Report 3 presented","Test conditions C1 to C5, TP1A, TP1B, and the recording plan were reviewed by external experts","2026-09-30","Presentation given","Dr. Arias Chao, Dr. Kulkarni, Dr. Kumar","Complete"),
("M-06","A5 Design D0","Components C1 to C8 and interfaces I1 to I16 fixed","2026-10-02","D0 PDF submitted, committed Oct 3","Instructor","Complete"),
("M-07","A6 Design D1","Data model, Algorithms A and B, and the API contract fixed","2026-10-07","D1 PDF submitted and committed","Instructor","Complete"),
("M-08","TP1A sensor placement session recorded","Candidate positions M1 to M4 and V1 to V4 recorded on the test arm","2026-10-14","Data in `DATA/10-14-2026_TP1A`, analysis in `TP1A_analysis/`","Prissha Chawla","Complete"),
("M-09","A7 Design D2 and Assignment #4 design PDF","Every component, 80 edge cases, and the traceability table are designed","2026-10-17","PDF submitted, committed","Instructor","Complete"),
("M-10","Sensor positions final, gain fix reviewed","V3 + M4 chosen; ADC saturation fixed by a gain change and raised mounts","2026-10-21","Advisor review in the lab session","Prissha Chawla","Complete"),
("M-11","A8 plan package (#5 and #6)","Every task has an owner, dates, effort, and a risk response","2026-10-28 (submitted Oct 30, late)","This PDF and `Tasklist.md` committed","Instructor","In progress"),
("M-12","A9 Requirements Document and Technical Specification","REQ, NFR, and CON IDs fixed; every ID traced to a design element","2026-10-30","Both PDFs submitted, sources committed","Instructor, Prissha Chawla","In progress"),
("M-13","Rig ready","M4 and V3 mounted at L1 to L4; a healthy check run clips at most 1 % on every channel","2026-11-10","QC script output (clip % per channel) on the check run","Abhishek Chandra (QC), Prissha Chawla","Planned"),
("M-14","PX4 spike decision","Motor test command and the ASN_* verdict path either work on the bench or the fallback is chosen","2026-11-13","Spike notes with logged MAVLink acknowledgements","Prissha Chawla, team","Planned"),
("M-15","Week 10 system test plan (course)","A test case exists for every REQ, NFR, and CON","2026-11-13 (estimated)","Submitted; IDs match the traceability matrix","Instructor","Planned"),
("M-16","Dataset complete","280 files recorded, QC passed, 0 test-only parts in the Train split","2026-11-25","Leakage report and per-split file counts","Prissha Chawla","Planned"),
("M-17","Final Design Report (#10, course)","D0 to D2, requirements, and the plan consolidated","2026-12-02 (estimated)","Report submitted","Instructor, Prissha Chawla","Planned"),
("M-18","First calibrated model","A candidate model with its E95 threshold and out-of-fold false-alarm rate","2026-12-04","Training report from C7","Prissha Chawla","Planned"),
("M-19","Week 14 report (course)","Progress against Tables 1 and 2, reproduced with actuals","2026-12-04 (estimated)","Report submitted","Instructor","Planned"),
("M-20","Spring kickoff and re-baseline","Plan updated with Fall actuals at the start of CS 5002","2027-01-13","Updated Table 1 committed","Prissha Chawla, instructor","Planned"),
("M-21","Model ACTIVE and link layer working","Model meets AC-01.3; C1 frame v2, C2, and G5 pass replay tests","2027-01-22","Evaluation report; pytest replay results","Prissha Chawla","Planned"),
("M-22","Motors-off dry run","C8 to C3 to C4 runs a full test sequence end to end with motors disabled","2027-02-05","Demonstration and run log","Prissha Chawla, Dr. Kumar","Planned"),
("M-23","Verdict path","C6 scores a stored run, the verdict reaches the flight controller, and arming is refused on FAULT (or the fallback is shown)","2027-02-19","Demonstration with MAVLink echo","Prissha Chawla","Planned"),
("M-24","Integrated station v1","A live UC-01 pre-flight test on the rig returns a worded verdict","2027-03-05","Live demonstration","Prissha Chawla, Dr. Kumar","Planned"),
("M-25","System test complete","Every test case has a recorded pass or fail","2027-03-26","System test report","Prissha Chawla, instructor","Planned"),
("M-26","Expo-ready release","Frozen, tagged release and a rehearsed demo script","2027-04-02","Git tag and rehearsal","Prissha Chawla","Planned"),
("M-27","CEAS Expo demonstration","The station runs a pre-flight test in public","2027-04-09 (assumed)","Expo judging","Expo judges, advisors","Planned"),
]
A('<div class="landscape">\n')
A("## 2. Milestones List (Assignment #6)\n")
A("Completed course deliverables come first, then the remaining course deliverables through Week 14, then internal milestones every one to three weeks through the implementation semester. The seven-week gap between M-19 and M-20 is finals and winter break, when no project work is planned. Dates marked estimated or assumed must be checked against the course calendar.\n")
A("| ID | Milestone | What it demonstrates | Date | How verified | Verified by | Status |")
A("|---|---|---|---|---|---|---|")
for m in MIL: A("| " + " | ".join(m) + " |")
A("\n</div>\n")
# Table 1
A('<div class="landscape">\n')
A("## 3. Table 1: Timeline (Assignment #6)\n")
A("Effort E = (O + 4M + P) / 6 hours from the owner's optimistic, most likely, and pessimistic estimates. Each task carries an explicit buffer: 20 % when P is at least 1.8 times M (high uncertainty), otherwise 15 %. Working days exclude Thanksgiving, finals, winter break, and spring break. CP marks the critical path. SS means start to start (the tasks run in parallel against an agreed interface); every other dependency is finish to start.\n")
A("| ID | Task (short) | Owner | Start | Completion | Dependencies | O / M / P (h) | E (h) | Buffer | E + buffer (h) | Working days | CP |")
A("|---|---|---|---|---|---|---|---|---|---|---|---|")
for t in ORD:
    r = R[t]
    A(f"| {t} | {r['name']} | {r['owner']} | {d(r['start'])} | {d(r['end'])} | {', '.join(r['deps']) or 'none'} | {r['O']} / {r['M']} / {r['P']} | {r['E']} | {r['buffer_pct']} % ({r['buffer_h']} h) | {r['planned_h']} | {r['wdays']} | {'**CP**' if r['critical'] else ''} |")
A("\n**Protected buffer blocks** (no new work is scheduled; they absorb slips before a major milestone):\n")
A("| Block | Purpose | Dates | Protects | Risk it absorbs |")
A("|---|---|---|---|---|")
A("| PB1 | Re-record runs rejected by QC | Nov 23 to Nov 24, 2026 | M-16 Dataset complete | R1, R7 |")
A("| PB2 | Finish training before finals | Dec 3 to Dec 4, 2026 | M-18, M-19 | R3, R6 |")
A("| PB3 | Integration of all components on the rig | Feb 22 to Mar 5, 2027 | M-24 Integrated station v1 | R2, R5 |")
A("| PB4 | Freeze, fix, and rehearse | Mar 29 to Apr 2, 2027 | M-26 Expo-ready release | R8, R9 |")
A("\n**Milestone completion dates** (planned):\n")
A("| Milestone | Planned completion | Fed by |")
A("|---|---|---|")
FED = {"M-11":"this plan","M-12":"A9 documents","M-13":"T01","M-14":"T06","M-15":"T16","M-16":"T11, PB1","M-17":"course","M-18":"T12, PB2","M-19":"course","M-20":"re-baseline","M-21":"T02, T07, T08, T13","M-22":"T03, T09, T14","M-23":"T04, T10, T15","M-24":"PB3","M-25":"T05","M-26":"PB4","M-27":"M-26"}
for m in MIL[10:]: A(f"| {m[0]} {m[1]} | {m[3]} | {FED.get(m[0],'')} |")
A("\n</div>\n")
cp = " → ".join(J["crit"])
A('<div class="landscape">\n')
A("![Figure 1: Gantt chart of the plan. Owner is named in each row label and shown by fill pattern; critical-path tasks have a red outline](AeroSense_Gantt.png)\n")
A(f"**Critical path.** {cp.replace('→','to')} ({J['crit_wdays']} working days of task duration), ending at M-25 and M-26. It runs through the data and model chain: no rig, no data; no data, no model; no model, no scorer; no scorer, no system test. Any slip in T01, T11, T12, T13, or T15 moves the Expo date unless a protected block absorbs it. The flight controller chain (T06, T07, T10) and the link chain (T02, T08, T09) have about one week of float each before PB3.\n")
A("**High-impact schedule risks in Table 1.** R2 (PX4 cannot read the verdict) is handled by putting the T06 spike first, in November, so the T10 go or fallback decision is known at M-14, three months before T10 starts. R3 (model misses AC-01.3) is visible as PB2 and as T13 sitting at the start of Spring, so retraining fits before the scorer (T15) needs a final model. R6 (finals and winter break) is the shaded gap from December 7 to January 10 with no task scheduled and every Fall task ending by December 4. R7 (one rig session a week) is visible as T11 spanning three Wednesday sessions (Nov 4, 11, 18) plus PB1.\n")
A("</div>\n")
# Table 2
A("## 4. Table 2: Effort Matrix (Assignment #6)\n")
A("Hours per member per task (E split by each task's agreed division of labor, rounded to 0.5 h). The primary owner is marked with an asterisk and bold and carries the largest share of every row.\n")
A("| Task | Taha (h) | Muslim (h) | Abhishek (h) | Row total (h) |")
A("|---|---|---|---|---|")
for t in ORD:
    r = R[t]; cells = []
    for m in M3:
        h = r["hours"][m]; cells.append(f"**{h}\\***" if m == r["owner"] else f"{h}")
    A(f"| {t} | " + " | ".join(cells) + f" | {r['row_total']} |")
col = J["col"]; g = J["grand"]
A(f"| **Column total** | **{col['Taha']}** | **{col['Muslim']}** | **{col['Abhishek']}** | **{g}** |")
A(f"| Share of total | {100*col['Taha']/g:.1f} % | {100*col['Muslim']/g:.1f} % | {100*col['Abhishek']/g:.1f} % | 100 % |")
A(f"| Difference from the mean ({J['mean']:.1f} h) | {J['spread_pct']['Taha']:+.1f} % | {J['spread_pct']['Muslim']:+.1f} % | {J['spread_pct']['Abhishek']:+.1f} % | |")
A("\nOwned tasks: Taha 6 (T01, T02, T03, T04, T05, T16), Muslim 5 (T06 to T10), Abhishek 5 (T11 to T15).\n")
A(f"**Imbalance and rebalancing plan.** In the first draft, built directly on the D2 ownership, Abhishek owned the whole data and model path plus G3 and G4 and carried the largest share by a wide margin, while Taha carried the smallest. We made two changes. First, G4 Logging moved from Abhishek to Taha and is now part of T04, next to G1 and G2, which Taha already owns; D2's G4 interface is unchanged, only the owner changes. Second, Taha took ownership of the system test plan (T16) and the rig system test (T05), which also gives the verification work an owner who did not write the scorer. After these changes Taha is still {abs(J['spread_pct']['Taha']):.1f} % below the mean, inside our 15 % tolerance. To close the rest, Taha leads the Expo poster and demo script during PB4, and we compare logged hours against Table 2 at every bi-weekly advisor sync; a member more than 15 % off the plan for two syncs in a row hands the support share of the next task to the lightest-loaded member. Fall is uneven by design (Abhishek's recording and training season); Spring evens out because each member owns one component per two-week block.\n")
# WBS
A("## 5. Work Breakdown Structure\n")
A("```")
A("AeroSense pre-flight diagnostic station")
A("├── 0 Course deliverables (milestones M-01 to M-19)")
A("│   ├── 0.1 Completed: A1 to A7, Week 4 stories, Progress Report 3")
A("│   └── 0.2 Remaining: A8 plan, A9 requirements and spec, Week 10 test plan, Final Design Report, Week 14 report")
A("├── 1 Fall 2026: data and model")
A("│   ├── 1.1 Rig preparation ............ T01 (Taha)")
A("│   ├── 1.2 Main dataset ............... T11 (Abhishek)")
A("│   ├── 1.3 Flight controller spike .... T06 (Muslim)")
A("│   ├── 1.4 Flight controller link ..... T07 (Muslim)")
A("│   ├── 1.5 First model ................ T12 (Abhishek)")
A("│   └── 1.6 Test planning .............. T16 (Taha)")
A("├── 2 Spring 2027: build the station")
A("│   ├── 2.1 Sensor and link layer ...... T02 (Taha), T08 (Muslim)")
A("│   ├── 2.2 Control and data layer ..... T09 (Muslim), T14 (Abhishek), T03 (Taha)")
A("│   ├── 2.3 Decision layer ............. T13 (Abhishek), T15 (Abhishek)")
A("│   └── 2.4 Delivery and glue .......... T10 (Muslim), T04 (Taha)")
A("└── 3 Integration and verification")
A("    ├── 3.1 Integration on the rig ..... PB3, milestone M-24")
A("    ├── 3.2 System test ................ T05 (Taha), milestone M-25")
A("    └── 3.3 Release and Expo ........... PB4, milestones M-26, M-27")
A("```\n")
# Risk
A('<div class="landscape">\n')
A("## 6. Risk Register\n")
A("| ID | Category | Risk | Likelihood | Impact | Strategy | Mitigation | Owner | Trigger | Visible in Table 1 |")
A("|---|---|---|---|---|---|---|---|---|---|")
RISK = [
("R1","Technical","Microphone clipping or ADC saturation returns after the gain change, as in October, and spoils recordings","Medium","High","Reduce","T01 verifies clipping at most 1 % per channel before recording; per-run QC rejects any run above 1 % (UC-02 A1) so it is re-recorded the same session","Taha","Any channel above 1 % clipped, or a flat signal, on a check run","T01, M-13, PB1"),
("R2","Technical","PX4 1.13.3 cannot read the custom ASN_* verdict parameters or rejects the motor test command (K-3, K-4)","Medium","High","Reduce","Spike first (T06, November); if it fails, T10 builds the documented laptop-only fallback with a procedural tag-out (US-04 partly met)","Muslim","Spike not proven by M-14 (Nov 13)","T06 first, M-14, T10"),
("R3","Technical","The healthy-only model misses AC-01.3 (E95 rests on about 90 windows, K-8)","Medium","High","Reduce","Leave-one-round-out calibration; compare with the TP1A baselines, where vibration V3 separated faults strongly; add vibration features if needed","Abhishek","Out-of-fold false alarms above 10 % at M-18","T12, PB2, T13"),
("R4","Technical","The 150 s test breaks the Constraints essay limit of 10 to 30 s and 5 % battery (K-5)","High","Medium","Reduce","Log battery voltage on every recorded run; if the draw exceeds 5 %, drop the C4 sweep (out of distribution in TP1A) or shorten conditions, and log the constraint change","Abhishek","Battery drop above 5 % per run in T11 logs","T11 battery logging, T13"),
("R5","Technical","The ESP32 USB link cannot carry 8 channels (about 1.6 Mbit/s, EC-C1-1)","Medium","Medium","Reduce","Native USB CDC, measured early in T02; fallback is a second node, which only changes the G3 channel map","Taha","Frame loss above 1 % in the T02 test","T02, PB3"),
("R6","Team","Finals (Dec 7 to 12) and winter break (Dec 13 to Jan 10) stop work; unfinished Fall work spills into Spring","High","Medium","Avoid","No task scheduled after Dec 4; PB2 before the break; re-baseline at M-20","Abhishek","Any Fall task not done by Dec 4","Shaded gap, PB2, M-20"),
("R7","Team","Only one 5 h rig session a week, and one-location-at-a-time recording needs about four times the motor time; a missed session costs a week","Medium","High","Reduce","Book an extra rig session if behind; mentees run repetitive runs under supervision (team contract); PB1 for re-records","Muslim","Fewer than one third of the 70 runs done after the Nov 11 session","T11 over three sessions, PB1"),
("R8","External","A motor, ESC, LiPo, or ESP32 fails, or a replacement part takes weeks to arrive","Low","High","Transfer","Use lab spares and the lab's procurement through the advisor; keep a spare ESP32 and sensor of each type","Taha","Any component failure or a reorder estimate above one week","PB3, PB4"),
("R9","External","Course deliverable dates or advisor availability differ from our estimates","Medium","Low","Accept","Check the course calendar weekly; move internal milestones, not course ones; re-baseline at M-20","Abhishek","A course date that moves an internal milestone","M-15, M-17, M-19 marked estimated"),
]
for r in RISK: A("| " + " | ".join(r) + " |")
A("\n</div>\n")
A("## 7. Assumptions and AI Use\n")
A("- **Calendar (assumed, to confirm against the course and UC calendars):** Thanksgiving Nov 26 to 27, 2026; finals Dec 7 to 12, 2026; winter break Dec 13, 2026 to Jan 10, 2027; Spring classes start Jan 11, 2027; spring break Mar 15 to 19, 2027; CEAS Expo Apr 9, 2027 (Progress Report 3 says early April). The dates of the Week 10 test plan, the Final Design Report, and the Week 14 report are estimated.")
A("- **Capacity:** all three members are on campus in Spring 2027 with no co-op rotation. Rig work happens only in the weekly 5 h Wednesday lab session.")
A("- **Estimates:** three-point estimates (O, M, P) per task by its owner, combined as (O + 4M + P) / 6. The first draft was prepared by Abhishek Chandra and is to be confirmed by Taha Momayiz and Muslim Khzir for their own tasks; any change is re-run through `plan_tables.py` so the tables stay consistent.")
A("- **Consistency check:** every task T01 to T16 appears with the same ID, name, and owner in Part 1, Table 1, Table 2, the WBS, the Gantt figure, and `Tasklist.md`.\n")
A("**AI use statement (per the team contract, Section 5):** Claude (Anthropic) was used to format the tables, write the script that computes the effort totals, buffers, and critical path, and draw the Gantt figure from the team's design documents and test plan. The task breakdown, estimates, ownership decisions, and risk analysis are the team's own and were reviewed by every member, who can explain them.")
open("AeroSense_Plan.md", "w").write("\n".join(L) + "\n")
T = ["# Tasklist\n", "**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\\",
     "**Team:** AeroSense: Abhishek Chandra, Taha Momayiz, Muslim Khzir\\",
     "**Assignment:** #5 Task List (submitted with Assignment 8). Dates, effort, and dependencies: `Planning/AeroSense_Plan.md`\n"]
for t in ORD: T.append(f"{t}. {STMT[t]}. Owner: {R[t]['owner']}.\n")
open("../Tasklist.md", "w").write("\n".join(T))
print("md ok")
