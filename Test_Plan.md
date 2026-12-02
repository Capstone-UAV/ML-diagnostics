# System Test Plan

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra (Computer Science), Taha Momayiz (Computer Engineering), Muslim Khzir (Computer Science)\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Version:** 1.0, 2026-12-01, written for the Final Design Report. Traces to `Requirements_Document.md` v1.1 and `Technical_Specification.md` v1.1.

## 1. Purpose and Conventions

This plan gives every requirement (REQ), non-functional requirement (NFR), and constraint (CON) at least one test case, and it is the outline of the Spring 2027 test suite. The numbering rule from the Requirements Document holds: REQ-nn is verified by TC-0nn, NFR-nn by TC-1nn, and CON-0n by TC-20n. Withdrawn items (NFR-03, NFR-04, NFR-05) have no test case of their own; they are covered by TC-201, TC-205, and TC-206.

**Methods.** T Test (measured on the rig or by an automated test), D Demonstration, I Inspection, A Analysis.

**Levels.** *Unit/replay*: a pipeline stage run alone on stored data, no motors. *Rig*: the drone in the netted test cell with motors spinning. *System*: the integrated station end to end (UC-01 or UC-02).

**Status at the end of Fall 2026.**

| Status | Meaning |
|---|---|
| Passed | Run, and the pass condition was met; evidence linked |
| Partial | The behavior exists and was checked in part, or on a prototype rather than the integrated station |
| Not met | Run, and the pass condition was not met; the gap and its plan are stated |
| Not run | Designed but waiting on a Spring 2027 task (owner and task given) |

Rig safety rule for every Rig and System test: motors spin only in the netted cell, with the physical E-stop in reach, and `plan_runner.py` / `motor_hold.py` are run only by the person named in the run log.

## 2. Test Environment

| Item | Setting |
|---|---|
| Airframe | Lab quadcopter in the netted test stand, CubePilot flight controller with PX4, 3-blade propellers |
| Sensors | One MAX4466 microphone and one ADXL335 accelerometer (x, y, z) per arm, same spot on every arm |
| Acquisition | ESP32 #1 microphones at 5000 Hz, ESP32 #2 accelerometers at 2000 Hz per axis, 12-bit ADC, CRC-16 packets over USB |
| Conditions | C1 25 %, C2 35 %, C3 55 % throttle (C3 about 7900 RPM) |
| Host | Lab laptop (Windows, Python 3.13), rig repository `drone-acoustic-monitoring`, branch `feature/realtime-detection` |
| Model | `aerosense_r2_v1`: healthy-only Mahalanobis detector, cutoff 21.72 (Section 3.5 of the README) |
| Datasets | Setups 1, 2, 3 (release r2, recorded 2026-11-03 and 2026-11-04) and Setup 5 (release r3, recorded 2026-11-18). Raw data stays on the encrypted lab laptop and lab OneDrive |

## 3. Test Cases: Functional Requirements

| TC | Verifies | Level, method | Procedure | Pass condition | Fall 2026 status and evidence |
|---|---|---|---|---|---|
| TC-001 | REQ-01 | System, T | Run 10 pre-flight tests (5 healthy, 5 with a fault part) | 10 of 10 end with exactly one of SAFE TO FLY, FAULT DETECTED, TEST INCOMPLETE | **Partial.** The live detector (`python/realtime/engine.py`) emits exactly one of "SAFE TO FLY" or "FAULT DETECTED" per verdict, using the median of 3 window scores, which equals the 2-of-3 vote. Replay validation 2026-11-18 and 2026-11-25. TEST INCOMPLETE is not built yet (T09, Muslim) |
| TC-002 | REQ-02 | System, T | Time 10 runs from request to verdict | Each at most 180 s | **Not met.** The live procedure of 2026-11-30 holds C1 60 s, C2 60 s, C3 90 s per arm (210 s), longer than the limit. Tied to CON-06 and open item K-5; the team will shorten the holds or revise REQ-02 with the advisor in January |
| TC-003 | REQ-03 | System, T | Install PF2 at L2, run a test | The verdict names L2 | **Partial.** Each test currently runs one arm at a time, so a FAULT DETECTED verdict names the arm under test. Multi-arm reporting waits for the integrated console (T03, T15) |
| TC-004 | REQ-04 | Replay, A | Score the held-out Test split (S2-L4 healthy, Setup 3 faults, Setup 5 healthy) with the frozen model | Detection at least 90 % and false alarms at most 10 % | **Not met.** Faults caught 24 of 28 (86 %): motor 14 of 14, propeller 10 of 14. False alarms S2-L4 0 of 16, Setup 5 1 of 64; S1-L4 (battery sag run) 7 of 16, reported apart. Evidence: `R2_modeling/out_holdout_final/`, `R2_modeling/out_setup5/`. All four misses start in the first 20 s of a run; a 30 s warm-up rule is being tested on Setups 6 and 7 before it is adopted |
| TC-005 | REQ-05 | Rig, T | Unplug microphone 3 while spinning, 5 trials | Motors stop within 2.0 s each time; channel named | **Not run.** Needs C2 watchdog and C3 (T08, T09, Muslim), Spring 2027 |
| TC-006 | REQ-06 | Rig, T | Bench supply or depleted pack below 14.0 V, 5 trials | Motors stop within 2 s; "low battery" shown | **Not run.** T09 (Muslim) |
| TC-007 | REQ-07 | Rig, T | E-stop and console key during a spin, 5 trials each, filmed | Throttle cut within 1 s; no verdict | **Not run.** Physical E-stop is used in every session; the timed trial waits for T09 |
| TC-008 | REQ-08 | Rig, T | Arm after SAFE, after FAULT, after a 16 min old SAFE | Arms only after a fresh SAFE | **Not run.** Waits for the PX4 spike (T06, K-3) and T10 (Muslim) |
| TC-009 | REQ-09 | System, I | Grayscale screenshot of each outcome | Every result starts with the exact verdict words; nothing carried by color or sound alone | **Partial.** Live detector prints the verdict words in plain text. Console screens (T03, Taha) not built |
| TC-010 | REQ-10 | System, I | Inspect 10 verdict records | 6 of 6 fields filled in each | **Partial.** The live detector writes `verdicts.csv` (time, verdict, score, cutoff, three window scores) and `meta.json`; airframe ID and model version per record are not written yet (T15) |
| TC-011 | REQ-11 | System, T | Fail each self-check item once | Motors never spin; the failed check is named | **Not run.** T09 (Muslim) |
| TC-012 | REQ-12 | System, D | Confirm, decline, and time out the clearance prompt | Spin only after confirm; CONFIRM_TIMEOUT after 60 s | **Not run.** T09 (Muslim) |
| TC-013 | REQ-13 | Replay, I | Query the metadata of every recorded run | One mic and one vibration file per location and condition; all metadata fields filled | **Partial.** Every recording folder has `mic.csv`, `accel.csv`, `meta.json` (label, start time, ports, measured rates, channel names, plan row). Releases r2 and r3 passed SHA-256 checks (112 of 112, 148 of 148). The SQLite catalog (T14) is not built |
| TC-014 | REQ-14 | Replay, T | Put MH4 at L4 on a Train plan row | Run refused, part and location named, 0 files added to Train | **Partial.** The split rule is enforced in analysis: arm 4 and every fault run are test only (`R2_modeling/splits.py`, pairing and leakage checks in `build_dataset.py --check`). The station-side guard (Algorithm B, T14) is not built |
| TC-015 | REQ-15 | Rig, T and I | Replay a clipped recording; read the per-run QC log | Clipped or gapped recordings rejected and their plan row reset | **Partial.** Microphone gain tuned so no channel clips at C3 (advisor review 2026-10-21); corrupt packets are dropped by CRC-16 and counted. Gap runs are flagged (`gap_run`) but not yet auto-rejected (T14) |
| TC-016 | REQ-16 | System, D | Start a DATASET run with one wrong part | Refused with HARDWARE_MISMATCH | **Not run.** T03 and T14 |
| TC-017 | REQ-17 | Replay, I | Read the registry entry of each model version | Manifest hash, seed, configuration hash, and threshold recorded | **Partial.** `R2_modeling/export_realtime_model.py` writes `aerosense_r2_v1.json` and `.npz` with the cutoff and feature settings; manifest hash and seed fields are not in the file yet (T12) |

## 4. Test Cases: Non-Functional Requirements

| TC | Verifies | Level, method | Procedure | Pass condition | Fall 2026 status and evidence |
|---|---|---|---|---|---|
| TC-101 | NFR-01 | System, T | `netstat -ano` during a run | 0 listening sockets owned by the station | **Partial.** By inspection, rig and detector code use only USB serial (pyserial, pymavlink). The port scan during a run is not done yet |
| TC-102 | NFR-02 | System, I | BitLocker status, `.gitignore`, log grep | Raw data encrypted, out of git and logs | **Not met.** Rig repository commit `17b7e8a` tracks six raw recording files despite `.gitignore` (Ethics Statement, security section). Fix (untrack and decide on history) is owned by the team, January 2027 |
| TC-106 | NFR-06 | Replay, T | Time the scoring of 20 replayed runs | 95th percentile at most 10 s | **Passed (prototype).** About 80 ms per 10 s window and about 0.25 s per verdict on Abhishek's laptop (synthetic input). To repeat on the lab laptop with the integrated station |
| TC-107 | NFR-07 | Replay, T | Fault-injection suite over the D2 edge-case table | 0 of 80 edge cases end in SAFE TO FLY | **Not run.** Needs C3 (T09) and the pytest replay suite (T05) |
| TC-108 | NFR-08 | System, I | Compare audit log with verdict records | 100 % of verdicts logged with operator ID | **Not run.** G4 (T04, Taha) |
| TC-109 | NFR-09 | Replay, T | Run the pytest replay suite | Passes in at most 5 min | **Partial.** Replay mode exists (`live_detect.py --replay`, `validate_replay.py`, feature copy difference 0); not yet a pytest suite |
| TC-110 | NFR-10 | System, I | Trace 10 verdicts to configuration, model, data, operator | 10 of 10 traceable | **Not run.** Needs T14 and T15 |
| TC-111 | NFR-11 | System, T | 3 first-time users with a task card | 3 of 3 finish in at most 5 min; 0 misread verdicts | **Not run.** Needs the console (T03) |
| TC-112 | NFR-12 | Rig, T | 20 consecutive healthy pre-flight runs | TEST INCOMPLETE at most 10 % | **Not run.** Needs T09. First live run (2026-11-18, healthy L4) gave a false FAULT DETECTED (scores 34 to 40 against 21.72), which this test will track |

## 5. Test Cases: Constraints

| TC | Verifies | Level, method | Procedure | Pass condition | Fall 2026 status and evidence |
|---|---|---|---|---|---|
| TC-201 | CON-01 (and withdrawn NFR-03) | I | Review purchases and the software stack | Only lab fixtures, donated items, and open-source software | **Partial.** Software stack is open source (NOTICE). Hardware spending is reported in README Section 9; the team must confirm whether the reported amount was lab-funded |
| TC-202 | CON-02 | I | Inspect sensors and mounts | Off-the-shelf sensors, no calibrated meters | **Passed.** MAX4466 electret microphone modules and ADXL335 accelerometers on lab mounts. Note: the constraint says MEMS microphones; the as-built analog modules are also off the shelf, and the constraint wording is updated in Requirements v1.1 |
| TC-203 | CON-03 | I | Inspect links | Wired links only, no wireless or cloud in the test path | **Passed.** Two ESP32 boards and the CubePilot connect by USB; Wi-Fi and BLE are unused in the firmware |
| TC-204 | CON-04 | I | (a) storage check as TC-102; (b) confirm recording starts and stops with the motors | (a) encrypted, out of git; (b) no recording while motors are off | **Partial.** (b) Plan runner and live detector record only during motor holds. (a) open, see TC-102. Whether (b) is an acceptable substitute for a speech scrubber is an advisor decision (K-6) |
| TC-205 | CON-05 (and withdrawn NFR-04) | I | Session log review | Every spin inside a netted cell | **Passed (by practice).** All Fall recordings and live tests were in the netted lab cell. The station-side confirm prompt is TC-012 |
| TC-206 | CON-06 (and withdrawn NFR-05) | T | Log battery use per pre-flight test | Spin 10 to 30 s, at most 5 % of the pack | **Not met.** Current holds total 210 s per arm. Same open item as TC-002 (K-5) |
| TC-207 | CON-07 | I | Review the architecture | Ground check only, no in-flight monitoring | **Passed.** The station runs on the ground in the stand; nothing runs in flight |

## 6. Summary

| Status | Count | Test cases |
|---|---|---|
| Passed | 5 | TC-106, TC-202, TC-203, TC-205, TC-207 |
| Partial | 12 | TC-001, TC-003, TC-009, TC-010, TC-013, TC-014, TC-015, TC-017, TC-101, TC-109, TC-201, TC-204 |
| Not met | 4 | TC-002, TC-004, TC-102, TC-206 |
| Not run | 12 | TC-005 to TC-008, TC-011, TC-012, TC-016, TC-107, TC-108, TC-110, TC-111, TC-112 |

Total 33 test cases: one for each of the 17 REQ, 9 active NFR, and 7 CON items. The Fall work built and measured the detector; the Spring work builds the station around it (T03, T04, T08, T09, T10, T14, T15) and runs the Not run cases by milestone M-25 (2027-03-26).

## 7. AI Use

Claude (Anthropic) drafted this plan from the Requirements Document, the Technical Specification, the D2 edge-case table, and the analysis outputs. Every status was checked against a result file or commit named in the table; statuses without evidence are marked Not run.
