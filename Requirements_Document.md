# Requirements Document

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra (Computer Science), Taha Momayiz (Computer Engineering), Muslim Khzir (Computer Science)\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Assignment:** Requirements Document and Technical Specification Document (Assignment 9), Fall 2026\
**Repository:** https://github.com/Capstone-UAV/ML-diagnostics, file `Requirements_Document.md` (repository root, beside `User_Stories.md` and `Design_Diagrams/`)\
**Companion documents:** `Technical_Specification.md` v1.1 and `Test_Plan.md` v1.0, which trace to this document v1.1. The maintained traceability matrix is in `README.md` Section 3

## 1. Version and Change Log

| Version | Date | Change | Author |
|---|---|---|---|
| 0.1 | 2026-10-29 | Consolidated requirements from `User_Stories.md` (Week 4), the Constraints essay (Week 3), D0 timing budgets, and the D2 traceability table (Part 4) into one document | Abhishek Chandra |
| 0.2 | 2026-10-29 | Applied the changes from the advisor review of 2026-10-21: final sensor positions V3 and M4 on all four locations; TP1A recording issue (ADC saturation) fixed by a microphone gain change and raised microphone mounts; TP1B dropped and recording one location at a time (closes D-09 and K-2); per-run clipping check kept at 1 % | Abhishek Chandra |
| 1.0 | 2026-10-30 | Renumbered D2 FR-01 to FR-17 as REQ-01 to REQ-17 (same numbers). Withdrew NFR-03, NFR-04, and NFR-05 because they are constraints, not system qualities; they continue as CON-01, CON-05, and CON-06. Added NFR-11 (usability) and NFR-12 (reliability). Re-prioritized MoSCoW: D2 had 23 of 27 items as Must; now 12 of 26 active items. AC-01.1's 60 s verdict limit is superseded by REQ-02 (at most 180 s), following D0 decision D-08 | Abhishek Chandra |
| 1.1 | 2026-12-01 | Final Design Report reconciliation with the as-built Fall 2026 prototype. Requirement IDs, wording, and priorities unchanged. Updated the system description and glossary: three conditions C1 25 %, C2 35 %, C3 55 % replace C1 to C5; MAX4466 microphones and ADXL335 accelerometers on two ESP32 boards; the healthy-only model is a Mahalanobis distance detector (the 1D CNN autoencoder was dropped after the R2 model comparison); the threshold is the 90th percentile of out-of-group healthy scores (21.72) instead of E95. The median of three window scores is the same rule as the 2-of-3 vote of REQ-01. CON-02 wording no longer says MEMS. K-6 and CON-04: recording only while motors spin is the proposed design element, pending advisor acceptance. Test cases written in `Test_Plan.md` | Abhishek Chandra |

**ID rules.** REQ-## (functional), NFR-## (non-functional), and CON-## (constraint) IDs are stable and never reused. A dropped item stays in its table marked Withdrawn and is logged here. Test case IDs follow the same numbers: REQ-nn is verified by TC-0nn, NFR-nn by TC-1nn, and CON-0n by TC-20n, written in the Week 10 system test plan.

## 2. Purpose and Scope

**Purpose.** This document states what the AeroSense pre-flight diagnostic station must do and for whom, in a form a teammate can test as pass or fail. It is the requirement baseline for the Technical Specification, the Week 10 test plan, and the Final Design Report (Assignment #10).

**System.** A quadcopter is clamped in a netted test rig. A lab laptop commands the flight controller to spin the motors through three throttle conditions (C1 25 %, C2 35 %, C3 55 %). Two ESP32 boards record one microphone (position M4, 5000 Hz) and one three-axis accelerometer (position V3, 2000 Hz per axis) at each motor location L1 to L4. A healthy-only Mahalanobis distance detector scores each location, and the station reports SAFE TO FLY, FAULT DETECTED at a named location, or TEST INCOMPLETE with a reason. The same station records labeled runs for retraining the model.

**In scope (this release, Fall 2026 to Spring 2027):** the ground pre-flight test (UC-01), labeled dataset recording (UC-02), model training and promotion, verdict delivery to the flight controller, and the operator console.

**Out of scope:** see the Won't list in Part 7. In particular, in-flight monitoring and onboard inference are not built.

## 3. Stakeholders and User Goals

| Category | Stakeholder | User goal | Stories |
|---|---|---|---|
| Primary | Lab drone operator | A trustworthy go or no-go decision before takeoff, without judging motor sound by ear | US-01 |
| Primary | Stand test technician | A repeatable, safe run procedure for every recording | UC-02 |
| Secondary | ML researcher and model maintainer | Correctly labeled recordings with zero leakage of test hardware into training | US-03 |
| Secondary | Maintenance technician | Which motor location to inspect after a fault | US-02 |
| Hidden (system) | Flight controller arming check | A machine-readable verdict and its age, to refuse arming | US-04 |
| Hidden (accessibility) | Operator with hearing protection or color vision deficiency | A verdict in words, not sound or color alone | US-05 |
| Hidden (compliance) | Remote pilot in command, FAA Part 107 | Evidence that a pre-flight condition check was done (14 CFR 107.15) | UC-01 postcondition |
| Hidden (safety) | Lab bystanders | Motors that stop immediately when anything goes wrong | UC-01 E1 to E3 |

## 4. Glossary

| Term | Definition |
|---|---|
| Airframe | One registered quadcopter, identified by an airframe ID such as AS-QX-01 |
| Location (L1 to L4) | One of the four motor positions on the airframe; each has one motor, one propeller, one microphone, and one vibration sensor |
| Sensor position (M1 to M4, V1 to V4) | Candidate microphone and vibration mounting points studied in TP1A; M4 and V3 were selected and are replicated at every location |
| Condition (C1 to C3) | One held throttle step of the test sequence: C1 25 %, C2 35 %, C3 55 % (about 7,900 RPM). v1.0 listed five conditions; C4 (ramp) and C5 (all motors) were dropped after TP1A |
| Run | One execution of the test sequence, in PREFLIGHT mode (a pre-flight test) or DATASET mode (a labeled recording) |
| Recording | The microphone and vibration files of one location in one condition of one run |
| Joint entry | One record covering one location in one round across all three conditions, carrying one healthy or faulty label (team decision of 2026-09-30) |
| Window | One of three 10 s slices (0 to 10, 5 to 15, 10 to 20 s) of the 20 s clip scored per condition; the location is flagged when the median window score is over the cutoff, which is the same as 2 of 3 windows over |
| Anomaly score | Squared Mahalanobis distance of a window's 270 features (after standardizing and 20 PCA components) from the healthy training data; higher means less like healthy hardware |
| Cutoff | The 90th percentile of out-of-group healthy scores (each healthy group left out in turn), 21.72 for model `aerosense_r2_v1`. v1.0 called this E95 and used S = E / E95; S > 1 is the same as score > cutoff |
| Split | The dataset role of a recording: Train, Val, or Test |
| HTrain, HTest, MTest, PTest | Healthy training, healthy test, motor-fault test, and propeller-fault test file sets |
| Train hardware, test-only hardware | Motors MH1 to MH3 and propellers PH1 to PH3 may train the model; MH4, PH4, MF1, MF2, PF1, and PF2 never may |
| Leakage | Any test-only or faulty part appearing in a Train recording |
| Clipping | A sample at the sensor's full-scale limit; a recording with more than 1.0 % clipped samples is rejected |
| Verdict | SAFE TO FLY, FAULT DETECTED, or TEST INCOMPLETE, always shown as these exact words |
| TEST INCOMPLETE | The verdict when the test could not finish or could not be scored; never clears the airframe |
| Verdict record | The stored result of one scored run: airframe, time, verdict, four location scores, model version, raw data path |
| Operator, researcher, maintainer | Station roles (G1): operator runs tests; researcher also records data and trains; maintainer also promotes models and edits configuration |
| Flight controller (FC) | The CubePilot board running PX4 1.13.3 that spins the motors and holds the verdict for its arming check |
| PX4 | Open-source autopilot firmware on the flight controller |
| MAVLink | The binary message protocol between the laptop and the flight controller |
| ESP32 | The microcontroller of the Sensor Acquisition Node (C1) that samples all eight sensor channels |
| FcLink (G5) | The laptop component that owns the single MAVLink connection |
| Model registry | Data store D2: versioned model files with their thresholds; one version is ACTIVE |
| Self-check | The checks the station runs before spinning motors (battery, channels, model, flight controller state) |

## 5. Functional Requirements

Verification methods: **T** Test (measured on the rig or by automated test), **D** Demonstration, **I** Inspection, **A** Analysis.

| ID | Requirement | MoSCoW | Source | Verification |
|---|---|---|---|---|
| REQ-01 | The system shall return exactly one of the verdicts SAFE TO FLY, FAULT DETECTED, or TEST INCOMPLETE for every requested pre-flight test, using a 2-of-3 window vote per location (a location is flagged when S > 1 in at least 2 of its 3 windows). | Must | US-01, AC-01.1 | T: 10 runs, 10 of 10 produce exactly one verdict string |
| REQ-02 | The system shall report the verdict within 180 s of the operator's test request (self-check at most 5 s, 5 conditions of 30 s, settling at most 15 s, scoring at most 10 s). | Should | US-01, AC-01.1 as revised by D-08 | T: 10 runs, each at most 180 s from request to verdict |
| REQ-03 | The system shall name every flagged location (L1 to L4) in a FAULT DETECTED verdict. | Must | US-02, AC-01.2 | T: PF2 installed at L2; flagged list includes L2 |
| REQ-04 | The system shall detect at least 90 % of the 40 fault test runs and flag no more than 10 % of the 90 healthy test runs as FAULT DETECTED. | Must | AC-01.3 | T: full Test split evaluation |
| REQ-05 | The system shall stop the motors within 2 s when any sensor channel delivers no samples, or a flat signal below the noise floor, for 500 ms, and shall name the channel in the TEST INCOMPLETE message. | Must | UC-01 E1, AC-01.4 | T: disconnect M3 while spinning, 5 trials, stop time at most 2.0 s each |
| REQ-06 | The system shall stop the motors within 2 s when the pack voltage reads below 14.0 V on two consecutive 10 Hz readings while spinning, and shall report "low battery". | Must | UC-01 E2, AC-01.5 | T: bench supply or depleted pack, 5 trials |
| REQ-07 | The system shall cut motor throttle within 1 s of an emergency stop, by the physical E-stop or by any key on the console while motors spin, and issue no verdict. | Must | UC-01 E3 | T: 5 trials each path, measured on video |
| REQ-08 | The system shall deliver each verdict to the flight controller within 2 s of display, and the flight controller shall refuse to arm when the latest verdict is FAULT DETECTED, missing, or older than 15 min. | Should | US-04, AC-01.1, AC-01.2 | T: arm attempts after SAFE, FAULT, and a 16 min old SAFE |
| REQ-09 | The system shall present every result and abort reason in words, beginning with one of the three exact verdict strings, with no meaning carried by color or sound alone. | Must | US-05, AC-01.6 | I: grayscale screenshot of each outcome type |
| REQ-10 | The system shall write a verdict record with airframe ID, timestamp, verdict, four location scores, model version, and raw data path for every scored run, before delivery to the flight controller. | Should | UC-01 postcondition | I: 10 records, 6 of 6 fields populated in each |
| REQ-11 | The system shall refuse to spin the motors unless the self-check passes: battery at least 15.2 V at rest, all eight channels live, an ACTIVE model loaded, flight controller connected and disarmed, and no training job running. | Must | UC-01 preconditions 2 to 4 | T: fail each check once; motors never spin, failed check named |
| REQ-12 | The system shall spin the motors only after the operator explicitly confirms the clearance zone is empty and the net is closed, and shall abort with CONFIRM_TIMEOUT if no confirmation arrives within 60 s. | Should | UC-01 precondition 5 | D: confirm, decline, and timeout paths |
| REQ-13 | The system shall store exactly one microphone file and one vibration file per location per condition of a DATASET run, each with 100 % of metadata fields populated (motor ID, propeller ID, location, condition, round, split, channel, timestamp, sampling rate). | Should | US-03, AC-02.1 | I: catalog query over all recorded runs |
| REQ-14 | The system shall refuse to start a DATASET run in which a test-only or faulty part is installed at a Train location, name the part and location, and add 0 files to Train. | Must | US-03, AC-02.2 | T: MH4 at L4 on a Train row |
| REQ-15 | The system shall reject any recording with more than 1.0 % clipped samples or frame gaps on any channel, exclude it from all split counts, and reset its plan row to Not Recorded. | Should | UC-02 A1, AC-02.3 | T: replay a clipped recording; I: per-run QC log |
| REQ-16 | The system shall show the planned motor and propeller for each location before a DATASET run and require the researcher to confirm each location. | Should | UC-02 steps 2 and 3 | D: one mismatch refused with HARDWARE_MISMATCH |
| REQ-17 | The system shall train a versioned healthy-only model from the Train manifest only, recording the manifest hash, seed, configuration hash, and E95 for every model version. | Should | US-03 | I: registry entry of each model version |


## 6. Non-Functional Requirements

| ID | Quality | Requirement | MoSCoW | Source | Verification |
|---|---|---|---|---|---|
| NFR-01 | Security | The system shall open no listening network socket, wireless link, or cloud connection; the only external links shall be wired USB to the ESP32 and to the flight controller. | Must | CON-03 | T: port scan (`netstat -ano`) during a run shows 0 listeners owned by the station |
| NFR-02 | Privacy | The system shall store raw recordings only on the laptop's encrypted disk, keep them out of git, and never write audio samples into logs. | Should | CON-04 | I: BitLocker status, `.gitignore`, log grep |
| NFR-03 | Withdrawn | Withdrawn in v1.0: zero capital cost is a constraint; see CON-01. | n/a | Constraints essay | n/a |
| NFR-04 | Withdrawn | Withdrawn in v1.0: indoor netted cell only is a constraint; see CON-05. | n/a | Constraints essay | n/a |
| NFR-05 | Withdrawn | Withdrawn in v1.0: battery and test-length limit is a constraint; see CON-06. | n/a | Constraints essay | n/a |
| NFR-06 | Performance | The system shall score a complete run in at most 10 s on the lab laptop CPU (95th percentile over 20 runs), while the stop paths keep the 2 s and 1 s budgets of REQ-05 to REQ-07. | Must | D0 timing table | T: 20 replayed runs, `scoring_ms` logged |
| NFR-07 | Reliability (fail safe) | The system shall leave the airframe not cleared after any timeout, missing input, abort, or unknown state; 0 of the 80 D2 edge cases shall end in a SAFE TO FLY verdict. | Must | UC-01 failure postcondition | T: fault-injection suite over the edge-case table |
| NFR-08 | Compliance | The system shall append every verdict, with operator ID, to an fsync'd audit log kept for the whole project. | Could | 14 CFR 107.15 | I: audit log covers 100 % of verdict records |
| NFR-09 | Testability | Each pipeline stage (C2, C4, C5, C6) shall be testable alone by replaying stored frames or runs, with automated tests passing in at most 5 min. | Could | D0 architecture | T: `pytest` replay suite |
| NFR-10 | Reproducibility | Every verdict shall trace to its configuration hash, model version, training manifest hash, and operator. | Could | D2 RAT-1, RAT-7 | I: 10 sampled verdicts traced end to end |
| NFR-11 | Usability | A first-time operator shall complete a pre-flight test from the console without help in at most 5 min, with 3 of 3 trial users succeeding and 0 misread verdicts. | Should | US-01, US-05 | T: 3-user trial with a written task card |
| NFR-12 | Reliability | The TEST INCOMPLETE rate shall be at most 10 % over 20 consecutive healthy pre-flight runs on the rig. | Should | D2 RAT-8 | T: 20-run soak test |


## 7. MoSCoW Summary

Active items: 17 REQ and 9 NFR = 26 (NFR-03, NFR-04, NFR-05 withdrawn).

| Priority | Items | Count |
|---|---|---|
| **Must** (minimum viable station) | REQ-01, REQ-03, REQ-04, REQ-05, REQ-06, REQ-07, REQ-09, REQ-11, REQ-14, NFR-01, NFR-06, NFR-07 | 12 (46 %) |
| **Should** | REQ-02, REQ-08, REQ-10, REQ-12, REQ-13, REQ-15, REQ-16, REQ-17, NFR-02, NFR-11, NFR-12 | 11 |
| **Could** | NFR-08, NFR-09, NFR-10 | 3 |

The Must set is a station that gives a correct, worded verdict per location and stops safely; everything about delivery to the flight controller, data tooling, and audit is Should or Could. REQ-08 is Should because the PX4 mechanism is unproven (K-3); REQ-12 is Should because the netted cell and the E-stop protect bystanders if the confirm step slips.

**Won't (this release).** Written down so it cannot creep back in:

1. RPM-conditioned thresholds from ESC telemetry (RPM is logged only).
2. Propeller versus motor fault-type hint (the `hint` field stays null).
3. In-flight monitoring of any kind.
4. Onboard inference on a companion computer.
5. A remote or web dashboard.
6. E-mail, SMS, or push notifications.
7. Voting across several joint entries per location.
8. MAVLink message signing on the wired link.

## 8. Inherited Constraints (Week 3 Constraints Essay)

| ID | Constraint | Category | Source sentence (summary) |
|---|---|---|---|
| CON-01 | Zero capital cost: only preexisting lab fixtures and an open-source software stack (Python, NumPy, SciPy, PyTorch) | Economic | "keep capital expenditure at zero" |
| CON-02 | Off-the-shelf microphones (as built: MAX4466 electret modules; v1.0 said MEMS) and existing 3D-printed vibration-damping brackets; no calibrated sound-level meters or acoustic chambers | Economic, manufacturability | Test stand built from existing parts |
| CON-03 | No wireless socket or cloud endpoint; the diagnostic pipeline runs on an isolated wired serial link (MAVLink over a wired connection) | Security | Avoid telemetry spoofing and malware injection |
| CON-04 | Raw acoustic logs stored on encrypted local media, with ambient speech scrubbed | Security, privacy | Protect indoor laboratory privacy |
| CON-05 | Motor testing only inside the indoor netted test cells at Rhodes Hall and UC Digital Futures | Environmental | Contain noise and hazards |
| CON-06 | A pre-flight spin of 10 to 30 s drawing at most 5 % of the LiPo battery | Environmental, energy | Preserve battery for the flight |
| CON-07 | A static pre-flight ground check, not continuous in-flight monitoring | Scope trade-off | Balance security against weight and energy |

CON-06 currently conflicts with REQ-02 and with the live procedure of 2026-11-30 (holds of 60, 60, and 90 s, 210 s per arm; D0 D-08). Battery draw is logged on every run of the main recording, and the requirement or the constraint will be revised with the advisor (K-5).

## 9. Assumptions and Open Questions

| ID | Assumption or open question | Owner | Resolve by |
|---|---|---|---|
| A-1 | Assumed: the station runs on the existing lab laptop (Windows, encrypted disk) and the CubePilot with PX4 1.13.3 | Muslim Khzir | Holds unless hardware changes |
| A-2 | Assumed: the Week 5 test plan is complete: 70 physical runs, 280 files (150 HTrain, 90 HTest, 20 MTest, 20 PTest), recorded one location at a time from the week of 2026-11-02 | Abhishek Chandra | 2026-11-25 |
| A-3 | Assumed: the revised microphone gain and raised M4 mounts keep clipping at or below 1 % at C3 (75 %) | Taha Momayiz | 2026-11-10 |
| K-3 | Can a custom PX4 module read the `ASN_*` verdict parameters for the arming check? If not, REQ-08 is partially met by a laptop-side tag-out | Muslim Khzir | 2026-11-13 |
| K-4 | Does PX4 1.13 accept `MAV_CMD_DO_MOTOR_TEST` with a 1.5 s timeout resent every 0.5 s? | Muslim Khzir | 2026-11-13 |
| K-5 | Does the 150 s sequence exceed 5 % of the battery (CON-06)? Shorten the sequence (for example drop the C4 ramp, which TP1A found out of distribution) or revise the constraint | Abhishek Chandra | 2026-11-25 |
| K-6 | Is a speech scrubber required, or is recording only while motors spin an acceptable mitigation (CON-04)? v1.1 proposes the second as the design element (capture gating in C3 and C4, TC-204) | Abhishek Chandra (advisor decision) | 2027-01-20 (moved from 2026-11-25, not yet decided) |
| K-7 | Is ESC RPM telemetry available on our airframe? | Muslim Khzir | 2026-11-13 |
| K-8 | Is E95 stable when it rests on about 90 out-of-fold healthy windows? | Abhishek Chandra | 2026-12-04 |
| K-10 | Can one ESP32 carry all eight channels with frame loss at most 1 % over native USB? | Taha Momayiz | 2027-01-22 |
| K-11 | Final microphone interface (analog ADC as used in TP1A, or I2S) and final sample rate (TP1A measured about 6,060 Hz true rate against a nominal 8,000 Hz; D1 assumed 20 kHz) | Taha Momayiz | 2026-11-10 |
| K-12 | Dates of the remaining course deliverables (Week 10 test plan, Final Design Report, Week 14 report) are estimated, not taken from the course calendar | Abhishek Chandra | 2026-11-06 |

## 10. AI Use Statement

Per the team contract (Section 5): Claude (Anthropic) was used to consolidate and format this document from the team's user stories, Constraints essay, and D0 to D2 design documents. The requirements, their priorities, and their verification methods were reviewed and decided by the team, and every member can explain them.
