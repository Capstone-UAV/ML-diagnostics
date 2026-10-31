# Tasklist

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra, Taha Momayiz, Muslim Khzir\
**Assignment:** #5 Task List (submitted with Assignment 8). Dates, effort, and dependencies: `Planning/AeroSense_Plan.md`

T01. Obtain and mount the final M4 microphones and V3 accelerometers at all four locations L1 to L4 with the revised microphone gain, and verify clipping at or below 1 % on each channel (C1 Sensor Acquisition Node). Owner: Taha.

T02. Develop the C1 firmware frame v2 (I6) and I6c control messages (HELLO, START, STOP, PING) over native USB, and measure frame loss with all 8 channels streaming (C1 Sensor Acquisition Node). Owner: Taha.

T03. Develop the C8 Operator Console: I1 command grammar, screens, abort on any key, and the worded result banner (C8 Operator Console). Owner: Taha.

T04. Develop G1 Authentication and authorization, G2 Notifications, and G4 Logging: roles.toml, Auth.require, Notifier with ALERT acknowledgement, JSON-lines logger, and verdicts.jsonl (glue components G1, G2, G4). Owner: Taha.

T05. Test the integrated station on the rig against the system test plan: UC-01 and UC-02 flows, the 2 s and 1 s stop budgets, and accessibility, recording pass or fail for every test case (verification across C1 to C8). Owner: Taha.

T06. Investigate PX4 1.13.3 motor test (MAV_CMD_DO_MOTOR_TEST with a 1.5 s expiry resent every 0.5 s), custom ASN_* verdict parameters, and ESC RPM telemetry in a bench spike, and record a go or fallback decision (G5 MAVLink link manager and E1 flight controller; closes K-3, K-4, K-7). Owner: Muslim.

T07. Develop G5 FcLink, the MAVLink link manager: single owner thread, P0 to P3 priority queue, motor_test, stop_all, telemetry, set_params and get_params (G5 MAVLink link manager). Owner: Muslim.

T08. Develop C2 Stream Ingest: frame v2 decoder, 2 s ring buffers, 10 Hz channel watchdog, I7 channel events, and I8 sample blocks, first against a frame simulator and then the real node (C2 Stream Ingest). Owner: Muslim.

T09. Develop the C3 Test Run Controller state machine: SELF_CHECK, AWAIT_CONFIRM, condition plan, 100 ms watchdog, and abort reasons (C3 Test Run Controller). Owner: Muslim.

T10. Develop the PX4 arming-check module and I14 verdict delivery (write ASN_VERDICT last, read back, 3 retries), or the laptop-only fallback if T06 failed (E1 flight controller and C6 Anomaly Scorer & Verdict delivery). Owner: Muslim.

T11. Obtain the labeled main dataset by recording Setups 1 to 6 (70 runs, 280 files) one location at a time per test plan sheet 04_Data_Recording, with per-run QC and battery logging (C4 Run Recorder, data store D1). Owner: Abhishek.

T12. Develop the C5 Feature Extractor and C7 Model Trainer (Algorithm C, leave-one-round-out E95) and train the first calibrated healthy-only 1D CNN autoencoder (C5 Feature Extractor, C7 Model Trainer). Owner: Abhishek.

T13. Validate the candidate model on the Test split against AC-01.3 (at least 90 % detection, at most 10 % false alarms), compare baselines, and promote it to ACTIVE (C7 Model Trainer evaluate and promote). Owner: Abhishek.

T14. Develop the C4 Run Recorder catalog (SQLite schema with trg_no_leak, I10 workbook import, Algorithm B, I15 manifest export) and G3 Configuration, and import the recorded dataset (C4 Run Recorder, G3 Configuration). Owner: Abhishek.

T15. Develop the C6 Anomaly Scorer & Verdict: Algorithm A, 2-of-3 window vote, VerdictRecord, latest_verdict, and the 10 s scoring budget (C6 Anomaly Scorer & Verdict). Owner: Abhishek.

T16. Document the system test plan with one test case TC-xx per REQ, NFR, and CON, giving procedure, pass condition, and rig setup (verification across C1 to C8). Owner: Taha.
