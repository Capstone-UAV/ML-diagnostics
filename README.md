# AeroSense: Acoustic-Based UAV Health Monitoring & Flight System Integration

**Final Design Report, CS 5001 Senior Design, Fall 2026.** University of Cincinnati, Applied Autonomy Lab @ UC Digital Futures. Tag `cs5001-final`.

This README is the report. Each section summarizes one part of the design and links the full document, so every document is one click away from the table of contents.

## Table of Contents

1. [Team Names and Project Abstract](#1-team-names-and-project-abstract)
2. [Project Description](#2-project-description)
3. [User Stories and Design Diagrams](#3-user-stories-and-design-diagrams)
4. [Project Tasks and Timeline](#4-project-tasks-and-timeline)
5. [ABET Concerns Essay](#5-abet-concerns-essay)
6. [PPT Slideshow](#6-ppt-slideshow)
7. [Self-Assessment Essays](#7-self-assessment-essays)
8. [Professional Biographies](#8-professional-biographies)
9. [Budget](#9-budget)
10. [Appendix](#10-appendix)

---

## 1. Team Names and Project Abstract

| Role | Name | Major or title | Contact | Main areas |
|---|---|---|---|---|
| Team member | Abhishek Chandra | Computer Science | chandra6@mail.uc.edu | Test plan and data collection design, features, detector, model training, real-time detector |
| Team member | Taha Momayiz | Computer Engineering | momayita@mail.uc.edu | Sensors, mounting, wiring, ESP32 firmware, data logging, operator console |
| Team member | Muslim Khzir | Computer Science | khzirmm@mail.uc.edu | Software integration, flight controller link, motor control, test runs |
| Primary advisor | Prissha Chawla | PhD candidate, Computer Science | chawlaps@mail.uc.edu | Project advisor, Applied Autonomy Lab |
| Lab director, secondary advisor | Dr. Manish Kumar | Mechanical Engineering | kumarmu@ucmail.uc.edu | Director, Applied Autonomy Lab @ UC Digital Futures |
| Secondary advisors | Luke Busse (UC ME), Dr. Manuel Arias Chao (ZHAW and TU Delft), Dr. Chetan Kulkarni (NASA Ames / KBR) | | | Domain review at progress reports |

**Abstract.**

AeroSense is a pre-flight check for quadcopters. The drone sits in a netted stand, each motor spins at three throttle levels, and a microphone and accelerometer on each arm feed a detector trained only on healthy parts. It answers SAFE TO FLY or FAULT DETECTED. On held-out data it caught 24 of 28 fault clips (86%); the 90% target is not met yet.

---

## 2. Project Description

Small drones fail in the air because of motor bearing wear and propeller damage (cracks, chips, imbalance) that nobody notices on the ground. AeroSense is a ground station that listens to the powertrain before takeoff. The drone is clamped in a netted test stand. A laptop commands the CubePilot flight controller (PX4) to hold each motor at C1 25 %, C2 35 %, and C3 55 % throttle. One MAX4466 microphone and one ADXL335 three-axis accelerometer per arm record through two ESP32 boards. A detector fitted on healthy recordings only gives each arm an anomaly score and a worded verdict.

**Fall 2026 (CS 5001):** design (D0 to D2), sensor placement study (TP1A), recording of Setups 1, 2, 3, 5, 6, and 7, model selection, and a first real-time detector. **Spring 2027 (CS 5002):** the integrated station around the detector (run controller, safety stops, console, verdict delivery to the flight controller over MAVLink), the system test, and the CEAS Expo demonstration.

Full document: [Project-Description.md](Project-Description.md) (team, advisors, problem statement, original scope, written in Week 3). Its approach line names a 1D CNN autoencoder; the model was replaced by a Mahalanobis detector in November (Section 3.5).

---

## 3. User Stories and Design Diagrams

### 3.1 Documents

| Document | Version | What it holds |
|---|---|---|
| [User_Stories.md](User_Stories.md) | Week 4 | Stakeholder map, US-01 to US-05, UC-01 and UC-02, acceptance criteria |
| [Design_Diagrams/D0_High_Level_Design.md](Design_Diagrams/D0_High_Level_Design.md) | D0, Week 5 | Components, interfaces I1 to I16, data flow, architecture pattern, decision log |
| [Design_Diagrams/D1_Detailed_Design.md](Design_Diagrams/D1_Detailed_Design.md) | D1, Week 6 | Data model, Algorithms A and B, build versus reuse, API contract |
| [Design_Diagrams/D2_Detailed_Design.md](Design_Diagrams/D2_Detailed_Design.md) | D2, Week 7, note added 2026-12-01 | Remaining components, 80 edge cases, design rationale |
| [Requirements_Document.md](Requirements_Document.md) | v1.1, 2026-12-01 | REQ-01 to REQ-17, NFR-01 to NFR-12, CON-01 to CON-07, MoSCoW, open questions |
| [Technical_Specification.md](Technical_Specification.md) | v1.1, 2026-12-01 | Architecture, interfaces, data formats, stack, as-built table (Part 2.1) |
| [Test_Plan.md](Test_Plan.md) | v1.0, 2026-12-01 | TC-001 to TC-017, TC-101 to TC-112, TC-201 to TC-207 with Fall status |
| [Design_Diagrams/Peer_Review_Notes.md](Design_Diagrams/Peer_Review_Notes.md) | Week 7 | Peer review record (no reviewing team was found) |

### 3.2 User stories

| ID | Who | Story, in short | Acceptance |
|---|---|---|---|
| US-01 | Lab drone operator | A go or no-go verdict before takeoff without judging motor sound by ear | One verdict per test (REQ-01, REQ-02) |
| US-02 | Maintenance technician | Know which motor location to inspect after a fault | Flagged location matches the seeded fault (REQ-03) |
| US-03 | ML researcher | Correctly labeled recordings, no test hardware in training | 0 test-only parts in Train (REQ-13, REQ-14, REQ-17) |
| US-04 | Flight controller arming check | A machine-readable verdict and its age | Arming refused on FAULT or stale verdict (REQ-08) |
| US-05 | Operator with hearing protection or color vision deficiency | The verdict in words | Verdict text, never color or sound alone (REQ-09) |
| UC-01 | Operator | Run a pre-flight diagnostic test, with stop paths E1 to E3 | REQ-01 to REQ-12 |
| UC-02 | Researcher | Record a labeled stand run | REQ-13 to REQ-16 |

### 3.3 Design diagrams

**D0 block diagram** (components and interfaces):

![D0 block diagram](Design_Diagrams/D0_Block_Diagram.png)

**D0 data flow** (pre-flight test and dataset flows, timing budgets):

![D0 data flow](Design_Diagrams/D0_Data_Flow.png)

**D1 data model:** [D1_Data_Model.png](Design_Diagrams/D1_Data_Model.png). **D2 figures:** [data model](Design_Diagrams/D2_Data_Model.png), [run state machine](Design_Diagrams/D2_Run_State_Machine.png), [error paths](Design_Diagrams/D2_Error_Paths.png), [lifecycles](Design_Diagrams/D2_Lifecycles.png). Editable sources are the `.drawio` files beside each PNG.

### 3.4 Conventions

- **IDs.** C# component the team builds, G# glue component, E# external system, I# interface, D# data store (D1 catalog, D2 model registry), L1 to L4 motor locations, C1 to C3 throttle conditions. REQ, NFR, and CON IDs are never reused; REQ-nn is tested by TC-0nn, NFR-nn by TC-1nn, CON-0n by TC-20n.
- **Diagrams.** Solid blue box: component we build, labeled with its owner. Dashed gray box: external system. Solid arrow I#: interface in the direction data moves. Dotted blue container: runs on the lab laptop. Dashed red arrow: abort or safety event. The full legend is in D0 Part 1.
- **Verdict words.** SAFE TO FLY, FAULT DETECTED, TEST INCOMPLETE, always written exactly so.
- **Design versus as built.** D0 to D2 are the Spring 2027 target. Where the Fall prototype differs, Technical Specification Part 2.1 says how; the component names below are identical in D2, the specification, and this report.

### 3.5 Components and their purpose

| Component | Purpose | Owner | As built, Fall 2026 |
|---|---|---|---|
| C1 Sensor Acquisition Node | Sample the microphone and accelerometer at every arm and stream checked packets | Taha | Two ESP32 boards, microphones 5000 Hz, accelerometers 2000 Hz per axis, CRC-16 |
| C2 Stream Ingest | Decode packets, buffer samples, raise an event when a channel goes silent | Muslim | Packet parser with CRC check; watchdog not built |
| C3 Test Run Controller | Run the test sequence safely: self-check, confirm, conditions, stops | Muslim | Scripted holds through MAVLink motor test (`plan_runner.py`, `motor_hold.py`) |
| C4 Run Recorder | Store each run with labels and keep test-only parts out of training | Abhishek | Run folders with `meta.json`, checksummed releases, split rules in analysis |
| C5 Feature Extractor | Turn each recording into model inputs | Abhishek | 270 features per 10 s window over 3 conditions and 4 channels |
| C6 Anomaly Scorer & Verdict | Score each arm and produce the worded verdict and its record | Abhishek | Mahalanobis score, median of 3 windows against cutoff 21.72, `verdicts.csv` |
| C7 Model Trainer | Fit and calibrate the healthy-only model, version it | Abhishek | `R2_modeling/` scripts, exported model `aerosense_r2_v1` |
| C8 Operator Console | Let the operator start tests and read results in words | Taha | Command-line detector output, plan runner GUI |
| G1 Authentication and authorization | Roles: operator, researcher, maintainer | Taha | Spring 2027 |
| G2 Notifications | Console alerts that need acknowledgement | Taha | Spring 2027 |
| G3 Configuration | One frozen, hashed configuration per run | Abhishek | Settings in the model file and scripts; Spring 2027 |
| G4 Logging | Event log and verdict audit log | Taha | Spring 2027 |
| G5 FcLink (MAVLink link manager) | Own the single MAVLink link: motor commands, stop, telemetry, verdict parameters | Muslim | Connection and motor test in `plan_runner.py` |

**The detector (C5 to C7).** Each arm gets one sample per verdict: a 20 s clip from each of C1, C2, C3, microphone plus three accelerometer axes. 270 features (spectral shape, band energy shares, amplitudes at multiples of the shaft rate; shaft rate = blade-pass peak / 3 for 3-blade props) are standardized, reduced to 20 PCA components, and scored as the squared Mahalanobis distance from healthy training data (Ledoit-Wolf covariance). Three overlapping 10 s windows are scored and the median is compared with the cutoff 21.72, the 90th percentile of healthy scores from groups left out of training. Why this model: in the R2 comparison it ranked faults above healthy clips best (pooled AUC 0.90 with both sensors and all three conditions; microphone alone 0.33, accelerometer alone 0.75), while density models, the planned autoencoder among them, did no better than chance. Full analysis: [R2_modeling/REPORT.md](R2_modeling/REPORT.md); sensor positions: [TP1A_analysis/](TP1A_analysis/).

### 3.6 Results that the design rests on

| Held-out test (20 s clips, cutoff 21.72) | Result |
|---|---|
| Motor faults caught (Setup 3, L3 and L4) | 14 of 14 |
| Propeller faults caught (Setup 3, L1 and L2) | 10 of 14 |
| False alarms, healthy arm never trained on (S2-L4) | 0 of 16 |
| False alarms, new healthy pairings (Setup 5, 2026-11-18) | 1 of 64 |
| False alarms, S1-L4 (RPM dropped during the run, likely battery sag), reported apart | 7 of 16 |
| First live run, healthy L4, 2026-11-18 | FAULT DETECTED (scores 34 to 40): false alarm, cause open (Section 10.5) |

### 3.7 Traceability matrix

Every active requirement and constraint maps to at least one D2 component and one test case, and every component C1 to C8 and G1 to G5 and every test case maps back to at least one requirement. Checked by [scripts/check_report.py](scripts/check_report.py). Status is from [Test_Plan.md](Test_Plan.md).

| Req ID | Requirement | Design component (D2 name, section) | Test case | Fall status |
|---|---|---|---|---|
| REQ-01 | One verdict per test, 2-of-3 window vote | C3 Test Run Controller (D2 2.4); C6 Anomaly Scorer & Verdict, Algorithm A (D1 3.1) | TC-001 | Partial |
| REQ-02 | Verdict within 180 s of request | C3 Test Run Controller timers (D2 2.4); C5 Feature Extractor; C6 Anomaly Scorer & Verdict timeout (D1 5.4) | TC-002 | Not met |
| REQ-03 | Name flagged locations | C6 Anomaly Scorer & Verdict `per_location` (D1 5.4); C8 Operator Console banner (D2 2.6) | TC-003 | Partial |
| REQ-04 | At least 90 % detection, at most 10 % false alarms | C7 Model Trainer, Algorithm C and promotion gate (D2 2.5); C6 Anomaly Scorer & Verdict (D1 3.1) | TC-004 | Not met |
| REQ-05 | Channel loss stops motors within 2 s | C2 Stream Ingest watchdog (D2 2.3); C3 Test Run Controller; G5 FcLink `stop_all` (D2 2.8.5) | TC-005 | Not run |
| REQ-06 | Battery below 14.0 V stops motors within 2 s | G5 FcLink telemetry (D2 2.8.5); C3 Test Run Controller watchdog (D2 2.4) | TC-006 | Not run |
| REQ-07 | E-stop cuts throttle within 1 s | C8 Operator Console abort key (D2 2.6); G5 FcLink P0 queue (D2 2.8.5); E2 physical E-stop | TC-007 | Not run |
| REQ-08 | Flight controller gets the verdict and refuses stale or FAULT | C6 Anomaly Scorer & Verdict delivery, I14 (D2 2.7); G5 FcLink `set_params` | TC-008 | Not run |
| REQ-09 | Results in words, not color | C8 Operator Console (D2 2.6); G2 Notifications (D2 2.8.2) | TC-009 | Partial |
| REQ-10 | Verdict record with six fields | C6 Anomaly Scorer & Verdict VerdictRecord (D1 5.4); G4 Logging `verdicts.jsonl` (D2 2.8.4) | TC-010 | Partial |
| REQ-11 | Self-check before spinning | C3 Test Run Controller SELF_CHECK (D2 2.4); C2 Stream Ingest `health`; C7 Model Trainer registry `active` | TC-011 | Not run |
| REQ-12 | Explicit clearance confirm, 60 s timeout | C3 Test Run Controller AWAIT_CONFIRM (D2 2.4); C8 Operator Console `confirm` | TC-012 | Not run |
| REQ-13 | One file per channel per location, full metadata | C4 Run Recorder catalog (D1 2); G3 Configuration channel map (D2 2.8.3) | TC-013 | Partial |
| REQ-14 | Refuse test-only parts in Train | C4 Run Recorder Algorithm B (D1 3.2); C7 Model Trainer manifest re-check (D2 2.5) | TC-014 | Partial |
| REQ-15 | Reject recordings over 1.0 % clipped | C1 Sensor Acquisition Node `status.clip` (D2 2.2); C4 Run Recorder QC (D1 3.2) | TC-015 | Partial |
| REQ-16 | Confirm planned hardware per location | C8 Operator Console PLAN screen (D2 2.6); C4 Run Recorder `begin_run` (D1 5.1) | TC-016 | Not run |
| REQ-17 | Versioned healthy-only model with hashes | C7 Model Trainer and registry D2 (D2 2.5) | TC-017 | Partial |
| NFR-01 | No sockets, wireless, or cloud | C1 Sensor Acquisition Node wired USB (D2 2.2); G5 FcLink (D2 2.8.5); G2 Notifications console only (D2 2.8.2) | TC-101 | Partial |
| NFR-02 | Raw data encrypted, out of git and logs | C4 Run Recorder storage (D1 D-10); G4 Logging no audio (D2 2.8.4) | TC-102 | Not met |
| NFR-03 | Withdrawn, now CON-01 | see CON-01 | TC-201 | see CON-01 |
| NFR-04 | Withdrawn, now CON-05 | see CON-05 | TC-205 | see CON-05 |
| NFR-05 | Withdrawn, now CON-06 | see CON-06 | TC-206 | see CON-06 |
| NFR-06 | Scoring at most 10 s; stop budgets kept | C6 Anomaly Scorer & Verdict (D1 5.4); C5 Feature Extractor; G5 FcLink command expiry; G4 Logging async queue | TC-106 | Passed (prototype) |
| NFR-07 | Fail safe: never cleared after a failure | C3 Test Run Controller (D2 2.4, Part 3 edge cases); C6 Anomaly Scorer & Verdict `ASN_VERDICT` reset (D2 2.7) | TC-107 | Not run |
| NFR-08 | Audit log of every verdict | G4 Logging (D2 2.8.4); G1 Authentication and authorization operator ID (D2 2.8.1) | TC-108 | Not run |
| NFR-09 | Stages testable by replay | C2 Stream Ingest, C4 Run Recorder, C5 Feature Extractor, C6 Anomaly Scorer & Verdict typed APIs (D1 5); G3 Configuration frozen config | TC-109 | Partial |
| NFR-10 | Verdict traceable to config, model, data, operator | G3 Configuration hash (D2 2.8.3); C7 Model Trainer hashes (D2 2.5); G1 Authentication and authorization | TC-110 | Not run |
| NFR-11 | First-time operator succeeds in 5 min | C8 Operator Console (D2 2.6) | TC-111 | Not run |
| NFR-12 | TEST INCOMPLETE at most 10 % over 20 runs | C3 Test Run Controller (D2 2.4, Part 5 RAT-8) | TC-112 | Not run |
| CON-01 | Zero capital cost, open source | C1 Sensor Acquisition Node parts reuse (D1 Part 4); G5 FcLink on the lab CubePilot | TC-201 | Partial |
| CON-02 | Off-the-shelf sensors, existing brackets | C1 Sensor Acquisition Node hardware (D2 2.2) | TC-202 | Passed |
| CON-03 | No wireless or cloud; wired links | C1 Sensor Acquisition Node USB link (D2 2.2); G5 FcLink (D2 2.8.5) | TC-203 | Passed |
| CON-04 | Encrypted storage; speech kept out of recordings | Storage: C4 Run Recorder (D1 D-10). Speech: C3 Test Run Controller capture gating, record only while motors spin (proposed, K-6) | TC-204 | Partial |
| CON-05 | Indoor netted cell only | C3 Test Run Controller "net closed?" confirm (D2 2.4) | TC-205 | Passed (by practice) |
| CON-06 | 10 to 30 s spin, at most 5 % battery | C3 Test Run Controller condition plan; C4 Run Recorder `battery_v_min` | TC-206 | Not met |
| CON-07 | Ground check only | C6 Anomaly Scorer & Verdict on the lab laptop (D0 D-01) | TC-207 | Passed |

**Reverse check.** Every component appears above: C1 (REQ-15, NFR-01, CON-01 to CON-03), C2 (REQ-05, REQ-11, NFR-09), C3 (REQ-01, REQ-02, REQ-05, REQ-06, REQ-11, REQ-12, NFR-07, NFR-12, CON-04 to CON-06), C4 (REQ-13 to REQ-16, NFR-02, NFR-09, CON-04, CON-06), C5 (REQ-02, NFR-06, NFR-09), C6 (REQ-01 to REQ-04, REQ-08, REQ-10, NFR-06, NFR-07, NFR-09, CON-07), C7 (REQ-04, REQ-11, REQ-14, REQ-17, NFR-10), C8 (REQ-03, REQ-07, REQ-09, REQ-12, REQ-16, NFR-11), G1 (NFR-08, NFR-10), G2 (REQ-09, NFR-01), G3 (REQ-13, NFR-09, NFR-10), G4 (REQ-10, NFR-02, NFR-06, NFR-08), G5 (REQ-05 to REQ-08, NFR-01, NFR-06, CON-01, CON-03). Every test case in the test plan verifies exactly one ID above. The Week 9 orphan (CON-04 speech scrubbing) now traces to capture gating; whether that satisfies the constraint is open item K-6 with the advisor.

---

## 4. Project Tasks and Timeline

- [Tasklist.md](Tasklist.md): tasks T01 to T16, each with an owner and the component it builds.
- [Planning/AeroSense_Plan.md](Planning/AeroSense_Plan.md): milestones M-01 to M-27, timeline (Table 1), effort matrix (Table 2), work breakdown, risk register. PDF: [Planning/AeroSense_Assignment8_Plan.pdf](Planning/AeroSense_Assignment8_Plan.pdf).

![Gantt chart](Planning/AeroSense_Gantt.png)

**Fall 2026 milestones, planned against actual.**

| Milestone | Planned | Actual |
|---|---|---|
| M-01 to M-07: bios, team, description, user stories, D0, D1 | Aug 31 to Oct 7 | Done (D0 committed Oct 3, D1 Oct 7) |
| M-08 TP1A sensor placement session | Oct 14 | Done Oct 14; positions V3 and M4 chosen Oct 21 |
| M-09 D2 | Oct 17 | Done Oct 17 |
| M-11, M-12 plan, requirements, specification | Oct 28, Oct 30 | Done Oct 30 and Oct 31 (late) |
| M-13 Rig ready | Nov 10 | Done early: recording started Nov 3 |
| M-14 PX4 spike | Nov 13 | Partly: motor test over MAVLink works; `ASN_*` verdict parameters and ESC RPM untested |
| M-15 System test plan | Nov 13 | Done Dec 1 (late): [Test_Plan.md](Test_Plan.md) |
| M-16 Dataset | Nov 25 | Setups 1, 2, 3 (Nov 3 and 4), 5 (Nov 18), 6 and 7 (Nov 30) recorded; Setups 6 and 7 not analyzed yet |
| M-17 Final Design Report | Dec 2 | This report |
| M-18 First calibrated model | Dec 4 | Done early: `aerosense_r2_v1` exported Nov 18 |
| M-24 Integrated station v1 | Mar 5, 2027 | A listen-only live detector ran on the rig Nov 18 and Nov 30, ahead of plan; the rest of the station is Spring work |

**Spring 2027 plan** (re-baselined at M-20 on 2027-01-13): run controller and safety stops (T09), stream ingest watchdog (T08), FcLink and verdict delivery (T07, T10), console and logging (T03, T04), recorder catalog (T14), system test (T05, M-25 on 2027-03-26), Expo (M-27, April).

---

## 5. ABET Concerns Essay

Full essay: [essays/ABET_Concerns_Essay.md](essays/ABET_Concerns_Essay.md) (updated 2026-12-01 from the Week 3 constraints essay, which is kept as [essays/Constraints_Essay_Week3.md](essays/Constraints_Essay_Week3.md)). Ethics and responsible use: [Ethics_Statement.md](Ethics_Statement.md) and [NOTICE](NOTICE).

**Summary.** *Economic:* the station reuses lab hardware and an open-source stack; the reported spending and the zero-cost constraint are reconciled in Section 9. *Security:* no wireless or cloud link in the test path; both sensor boards and the flight controller are on USB. *Environmental and safety:* motors spin only in the netted cell with an E-stop; the current test holds (210 s per arm) break the 30 s battery limit, an open conflict. *Privacy:* raw audio stays on the encrypted laptop and out of git, except six files committed by mistake in the rig repository, which the team will untrack. *AI use:* Claude (Anthropic) drafted documents and analysis code; the per-task table with who verified each item is in the Ethics Statement Section 5 and in the essay.

---

## 6. PPT Slideshow

- Final Fall Design Presentation: [Presentation/AeroSense_Presentation_Final.pptx](Presentation/AeroSense_Presentation_Final.pptx) ([PDF](Presentation/AeroSense_Presentation_Final.pdf))
- Draft deck: [Presentation/AeroSense_Presentation_Draft.pptx](Presentation/AeroSense_Presentation_Draft.pptx) ([PDF](Presentation/AeroSense_Presentation_Draft.pdf))
- Advisor feedback on the draft: [Presentation/Advisor_Feedback.md](Presentation/Advisor_Feedback.md)
- Run sheet with speakers, timings, and anticipated questions: [Presentation/Run_Sheet.md](Presentation/Run_Sheet.md)

---

## 7. Self-Assessment Essays

| Member | Essay |
|---|---|
| Abhishek Chandra | [essays/Chandra_Self_Assessment.md](essays/Chandra_Self_Assessment.md) |
| Taha Momayiz | [essays/Momayiz_Self_Assessment.md](essays/Momayiz_Self_Assessment.md) |
| Muslim Khzir | [essays/Khzir_Self_Assessment.md](essays/Khzir_Self_Assessment.md) |

Each essay covers what the member contributed, what they learned, and the part of the design they are least sure of. Peer ratings are not in the repository; each member submits them privately.

---

## 8. Professional Biographies

| Member | Biography |
|---|---|
| Abhishek Chandra | [bios/Abhishek_Professional_Biography.md](bios/Abhishek_Professional_Biography.md) |
| Taha Momayiz | [bios/Taha_Professional_Biography.md](bios/Taha_Professional_Biography.md) |
| Muslim Khzir | [bios/Muslim_Professional_Biography.md](bios/Muslim_Professional_Biography.md) |

---

## 9. Budget

| Item | Amount | Source |
|---|---|---|
| Expenses to date (sensors and parts) | **$294.65**, as reported by Taha Momayiz in the CE senior design presentation draft (2026-11-30) | **[TBD: itemized list and who paid, team or lab]** |
| Software | $0 | Open source only (see [NOTICE](NOTICE)) |

**Donated or loaned items** (Applied Autonomy Lab, UC Digital Futures, on loan for the project):

| Item | Value | Source |
|---|---|---|
| Quadcopter airframe with motors and propellers, including the fault parts MF1, MF2, PF1, PF2 | **[TBD]** | Applied Autonomy Lab |
| CubePilot flight controller | **[TBD]** | Applied Autonomy Lab |
| Test stand, netted test cell, E-stop | **[TBD]** | Applied Autonomy Lab |
| Lab laptop | **[TBD]** | Applied Autonomy Lab |

Requirements constraint CON-01 says zero capital cost. If the $294.65 was paid by the lab, CON-01 holds for the team; if the team paid, CON-01 is revised in Requirements v1.2. Values of loaned items will be filled in from the lab inventory with the advisor.

---

## 10. Appendix

### 10.1 References

1. P. Chawla, C. S. Kulkarni, M. Arias Chao, "Ensuring UAS Airworthiness: Deep Learning-Based Acoustic Health Monitoring of Motor Health," ATRDS 2025 (Paper 1).
2. P. Chawla, S. Urankar, M. Kumar, L. Busse, M. Arias Chao, C. Kulkarni, "Acoustic UAS Powertrain Monitoring: An Empirical Semi-Supervised Anomaly Detection for UAS Powertrains" (Paper 2).
3. Estacio and Prieto, "Brushless DC Motor Sound Dataset for Predictive Maintenance," Data in Brief, 2023, doi:10.1016/j.dib.2023.109569; data on Mendeley Data, doi:10.17632/j4yr5fmhv4.1 (CC BY 4.0).
4. PX4 Autopilot user guide and the MAVLink common message set (MAV_CMD_DO_MOTOR_TEST, PARAM_SET).
5. O. Ledoit and M. Wolf, "A well-conditioned estimator for large-dimensional covariance matrices," Journal of Multivariate Analysis, 2004 (the covariance estimate used by the detector).
6. 14 CFR 107.15, Condition for safe operation (FAA Part 107).

Full attribution list with licenses: [NOTICE](NOTICE).

### 10.2 Repositories

| Repository | What | Branch |
|---|---|---|
| [Capstone-UAV/ML-diagnostics](https://github.com/Capstone-UAV/ML-diagnostics) | This report, design documents, analysis (`TP1A_analysis/`, `R2_modeling/`) | `docs/final-report`, tag `cs5001-final` |
| [Capstone-UAV/drone-acoustic-monitoring](https://github.com/Capstone-UAV/drone-acoustic-monitoring) | Rig code: ESP32 firmware, viewer and packet parser, plan runner, real-time detector | `main`; detector on `feature/realtime-detection` |

Both repositories are private to the team and advisors. Raw recordings are kept on the encrypted lab laptop and the lab OneDrive, not in git.

### 10.3 Meeting notes

| Date | Meeting | Record |
|---|---|---|
| 2026-09-09 | First advisor meeting, Prissha Chawla | [meetings/2026-09-09_first_advisor_meeting.md](meetings/2026-09-09_first_advisor_meeting.md) |
| 2026-09-30 | Progress Report 3 with Dr. Arias Chao, Dr. Kulkarni, Dr. Kumar | Milestone M-05 in [Planning/AeroSense_Plan.md](Planning/AeroSense_Plan.md) |
| 2026-10-21 | Lab session review: microphone gain fix, positions V3 and M4, TP1B dropped | [Technical_Specification.md](Technical_Specification.md) Part 8 |
| 2026-11-10 | Advisor modeling brief (voice notes) | [R2_modeling/README.md](R2_modeling/README.md), brief applied as stages S0 to S7 |
| 2026-11-15, 2026-11-16 | Advisor follow-up on detector results | [Presentation/Advisor_Feedback.md](Presentation/Advisor_Feedback.md) |
| Weekly | Four-hour lab working session (team contract) | [Team_Contract.md](Team_Contract.md) Section 2 |

### 10.4 Evidence of effort (45 hours per member)

| Member | Hours, Fall 2026 | Notebook | Commits (both repositories) |
|---|---|---|---|
| Abhishek Chandra | 156 (notebook total; entries reconstructed from commits and records, see notebook) | [notebooks/chandra_notebook.md](notebooks/chandra_notebook.md) | 28 in ML-diagnostics, 8 in drone-acoustic-monitoring |
| Taha Momayiz | **[TBD from notebook]** | [notebooks/momayiz_notebook.md](notebooks/momayiz_notebook.md) | 9 in drone-acoustic-monitoring (as YumTaha and Taha Momayiz) |
| Muslim Khzir | **[TBD from notebook]** | [notebooks/khzir_notebook.md](notebooks/khzir_notebook.md) | 3 in drone-acoustic-monitoring (as Mus Khzir) |

Other commit authors: `Bahand` and `BahandAb` (5 commits, rig repository, Oct 21 and Nov 3) and `Vrushti Patel` (11 commits, ML repository, Oct 7, file deletions). **[TBD: the team confirms who these accounts belong to.]** Lab hardware work (mounting, wiring, recording sessions) does not show in commits; the notebooks and the recording dates in Section 4 cover it.

### 10.5 Readiness: least certain design element

**The detector's behavior on live data.** Replayed recordings score as expected (Setup 5 L4 replay: 0 of 16 false alarms, median score 5.1), but the first live run on a healthy L4 (2026-11-18) scored 34 to 40 against a cutoff of 21.72. Session drift does not explain it: Setup 5 L4, recorded the same day, scored about 6. Candidates are the live serial path, battery level, the broken trimpot on microphone 4, and warm-up. Plan to resolve: (1) every live run now saves its raw data, so a live verdict can be replayed offline and compared value by value (added 2026-11-27); (2) analyze the Setup 6 and Setup 7 live runs of 2026-11-30, counting only verdicts after warm-up; (3) set pass numbers with the advisor before looking at the new results; (4) decide in January whether to keep one global cutoff or add a per-arm reference. Owner: Abhishek Chandra, with Taha Momayiz for the rig checks. Target: before M-20 (2027-01-13).

**Other open items carried to Spring:** REQ-02 and CON-06 timing conflict (K-5); CON-04 speech decision (K-6); tracked raw recordings in the rig repository (TC-102); PX4 verdict parameters (K-3); budget confirmation (Section 9).

### 10.6 AI use in this report

Claude (Anthropic, Claude Code) assembled this README from the team's documents, drafted the test plan and the v1.1 reconciliation edits, and wrote `scripts/check_report.py`. Every number in Sections 3.6 and 10.5 comes from a result file in `R2_modeling/` or from the rig logs. Items marked [TBD] are facts the team has not confirmed. The team reviewed the report before tagging it.
