# Design Notebook: Abhishek Chandra

**Team:** AeroSense (Abhishek Chandra, Taha Momayiz, Muslim Khzir). **Advisor:** Prissha Chawla. **Term:** Fall 2026, CS 5001.\
**Role:** data and model owner: test plan and Design of Experiments, run recorder, feature extractor, anomaly scorer and verdict, model trainer; documentation lead.

**How to read this notebook.** A week is the seven days ending on that week's Wednesday deadline (Week 1 ends 2026-09-02, Week 14 ends 2026-12-02). I did not keep a weekly log during the semester, so **every entry below is reconstructed** (written 2026-12-01) from git commits in both repositories, file dates, meeting notes, and my project notes. Commit hashes are given as evidence. Hours are my estimates per week and include the weekly four-hour lab session from Week 2 on. **[Abhishek: correct any hours that are off before submitting.]**

---

### Week 1 (Aug 27 to Sep 2). Reconstructed

- **Worked on:** professional biography (Assignment 1); read the lab's two prior papers on acoustic motor health monitoring; created the ML repository (`2656a4b`, Sep 2).
- **Decisions:** chose the Applied Autonomy Lab drone diagnostics project.
- **Hours:** 5
- **Blocking:** team and advisor not confirmed yet.

### Week 2 (Sep 3 to Sep 9). Reconstructed

- **Worked on:** project description, merged by pull request (`502c960`, `31010bb`, Sep 7); team table and participation agreement (Assignment 2); first advisor meeting with Prissha Chawla, Sep 9 ([meeting notes](../meetings/2026-09-09_first_advisor_meeting.md)).
- **Decisions:** build the pre-flight ground check first, in-flight monitoring later; weekly four-hour lab session; bi-weekly milestone syncs with the advisor.
- **Hours:** 7
- **Blocking:** none.

### Week 3 (Sep 10 to Sep 16). Reconstructed

- **Worked on:** constraints essay, team contract, final project description (Assignment 3).
- **Decisions:** zero capital cost, no wireless or cloud link, indoor netted cell only, short static ground check (the seven constraints CON-01 to CON-07); AI use rules in the team contract, Section 5.
- **Hours:** 8
- **Blocking:** advisor signature on the contract (received).

### Week 4 (Sep 17 to Sep 23). Reconstructed

- **Worked on:** submitted the Week 3 PDFs (Sep 21); reviewed the prior-phase pipeline (autoencoder and logistic regression replication scripts); started the test plan workbook (test conditions, setups, healthy and fault parts).
- **Decisions:** which hardware may train the model (MH1 to MH3, PH1 to PH3) and which is test only.
- **Hours:** 8
- **Blocking:** final sensor hardware not mounted yet.

### Week 5 (Sep 24 to Sep 30). Reconstructed

- **Worked on:** user stories and use cases, US-01 to US-05, UC-01, UC-02 (`85f0940`, `5d7af5c`, Sep 29); Progress Report 3 to Dr. Arias Chao, Dr. Kulkarni, and Dr. Kumar (Sep 30).
- **Decisions:** joint entry records: all conditions of one location in one round form one record with one label (team decision, Sep 30).
- **Hours:** 10
- **Blocking:** none.

### Week 6 (Oct 1 to Oct 7). Reconstructed

- **Worked on:** Design D0 (`604b737`, Oct 3): components C1 to C8, interfaces I1 to I16, data flow, decision log. Design D1 (`9252588`, Oct 7): data model, scoring and leakage algorithms, API contract.
- **Decisions:** pipeline architecture on the lab laptop (D-01); healthy-only model with a 2-of-3 window vote; SQLite catalog with a leakage trigger.
- **Hours:** 12
- **Blocking:** on Oct 7 eleven commits by another account deleted root files on `main` of the ML repository (`cfee352` to `bfac316`); I kept working on branches from the earlier history.

### Week 7 (Oct 8 to Oct 14). Reconstructed

- **Worked on:** Design D2 (remaining components, edge cases); TP1A sensor placement recording session, Oct 14 (four microphone and four vibration candidate positions on one test arm).
- **Decisions:** TP1A protocol: healthy, propeller fault, and motor fault blocks on the same arm.
- **Hours:** 10
- **Blocking:** microphones clipped badly during TP1A.

### Week 8 (Oct 15 to Oct 21). Reconstructed

- **Worked on:** D2 finished (`4112a9b`, Oct 17), 80 edge cases and the traceability table; TP1A analysis; lab review with the advisor, Oct 21.
- **Decisions:** positions V3 (vibration) and M4 (microphone) on every arm; microphone gain lowered and mounts raised to stop ADC clipping; TP1B dropped; record one location at a time.
- **Hours:** 12
- **Blocking:** found that microphone timestamps said 8000 Hz while the true rate was about 6060 Hz; analysis reads the measured rate from `meta.json`.

### Week 9 (Oct 22 to Oct 28). Reconstructed

- **Worked on:** Week 8 plan: tasks T01 to T16, milestones, Gantt chart, effort matrix, risk register; TP1A model grid (supervised, semi-supervised, one-class, clustering).
- **Decisions:** V3 ranked first in every model family; the C4 throttle sweep dropped because a model trained on steady holds flagged 84 to 100 % of healthy sweep windows.
- **Hours:** 10
- **Blocking:** estimates and owners needed team confirmation (team rule).

### Week 10 (Oct 29 to Nov 4). Reconstructed

- **Worked on:** plan submitted (Oct 30, late); Requirements Document and Technical Specification (`daa949c`, Oct 31); TP1A analysis committed (`8ac4567`, Nov 3); main recording of Setups 1, 2, and 3 (Nov 3 and 4).
- **Decisions:** REQ, NFR, CON ID scheme; MoSCoW with 12 Must items; three throttle conditions for recording.
- **Hours:** 12
- **Blocking:** CON-04 speech scrubbing left orphaned (advisor decision needed).

### Week 11 (Nov 5 to Nov 11). Reconstructed

- **Worked on:** release r2 data checks (112 of 112 SHA-256 OK); R2 modeling stages S0 to S7: loader, EDA, input objects, features, supervised models, clustering, healthy-only grid, ablations (`36a6389`, `2b1b44d`, Nov 10); report figures and caveats (`fe6d110`, `2e859b4`, Nov 11). Advisor modeling brief by voice notes, Nov 10.
- **Decisions:** arm 4 and all fault runs test only; analysis-only trimming (drop first 1 s, crop to common interval, cap run length); Mahalanobis detector on both sensors and all three throttles (pooled AUC 0.90) instead of the autoencoder.
- **Hours:** 14
- **Blocking:** ethics statement deadline (Nov 11) passed before drafting.

### Week 12 (Nov 12 to Nov 18). Reconstructed

- **Worked on:** Ethics Statement and NOTICE (`565bce6`, Nov 12); advisor follow-up analysis: operating points, error deep dive, voting (`dca3628` to `594b350`, Nov 16); leave-one-pairing-out cross-validation (`84489f3`, Nov 17); final holdout and model export (`43dfd84`, `3abafb1`, Nov 18); real-time detector with replay validation in the rig repository (`1e5798d`, Nov 18); first live run on the rig, Nov 18.
- **Decisions:** 20 s clips with a majority of 3 windows; cutoff at the 90th percentile of out-of-group healthy scores (21.72); S1-L4 (RPM drop) reported apart, not deleted; each live verdict uses all three throttles, with the condition detected from RPM.
- **Hours:** 18
- **Blocking:** the first live run on healthy L4 gave FAULT DETECTED (scores 34 to 40); no raw data was saved, so the cause could not be checked.

### Week 13 (Nov 19 to Nov 25). Reconstructed

- **Worked on:** Fall design presentation draft and final deck, advisor feedback log, run sheet (`9ac915d`, Nov 23); Setup 5 analysis (`0bc2dbc`, Nov 25); replay of Setup 5 through the live engine (0 of 16 false alarms on L4); advisor rubric prefilled for signature.
- **Decisions:** do not drop the Setup 5 L1 pairing after seeing fault results (that would use fault labels); keep the frozen r2 model as the benchmark and park retraining.
- **Hours:** 14
- **Blocking:** retraining on more pairings lowered motor-fault detection from 14 of 14 to 7 of 14; cause not settled.

### Week 14 (Nov 26 to Dec 2). Reconstructed

- **Worked on:** warm-up analysis (all four held-out misses start in the first 20 s; Nov 27); raw data saving in the live detector (`b51dfb8`, Nov 27); motor hold script, seven-setup test plan, and live test checklist (`4251ac8`, Nov 30); tagging of counted and warm-up verdicts (`c960fb1`, `f129481`, Nov 30); live test day for Setups 6 and 7 (Nov 30); ML summary for Taha's technical report; CE class presentation slides; this Final Design Report, test plan, and v1.1 documents (Dec 1).
- **Decisions:** live verdicts are counted only after warm-up and tagged, never changed; keep training on the full run (dropping warm-up from training made results worse).
- **Hours:** 16
- **Blocking:** Setup 6 and 7 live results not analyzed yet; budget figure and loaned item values unconfirmed.

---

**Total hours, Weeks 1 to 14: 156** (all weeks reconstructed estimates).

**Summary.** My semester went from a design on paper to a detector that runs on the rig. The first half was design: user stories, D0 to D2, the requirements and specification, and the plan. The second half was data: the sensor placement study that chose positions V3 and M4, three recording releases, and a model comparison that replaced the planned autoencoder with a Mahalanobis detector that catches every held-out motor fault but only 10 of 14 propeller-fault clips. The work I would change is process: I should have kept this notebook weekly instead of reconstructing it, and saved raw data from the first live run. The open question I carry into Spring is why the detector false-alarms live when the same arm scores normally on recordings.
