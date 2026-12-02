# Technical Specification Document

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra (Computer Science), Taha Momayiz (Computer Engineering), Muslim Khzir (Computer Science)\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Assignment:** Requirements Document and Technical Specification Document (Assignment 9), Fall 2026\
**Repository:** https://github.com/Capstone-UAV/ML-diagnostics, file `Technical_Specification.md` (repository root)\
**Version:** 1.1 (2026-12-01). **Traces to:** `Requirements_Document.md` **v1.1** and `Test_Plan.md` v1.0. Design sources: `Design_Diagrams/D0_High_Level_Design.md`, `D1_Detailed_Design.md`, `D2_Detailed_Design.md`

## 1. Version and Change Log

| Version | Date | Change | Author |
|---|---|---|---|
| 0.1 | 2026-10-29 | Consolidated architecture, interfaces, stack, and traceability from D0, D1, and D2 (interfaces as revised in D2 Part 2.9) | Abhishek Chandra |
| 0.2 | 2026-10-29 | Applied the 2026-10-21 advisor review: C1 fixed to positions M4 and V3 at every location with the revised microphone gain; C3 records one location at a time (`motor_mask` of one motor per condition, D-09 closed) | Abhishek Chandra |
| 1.0 | 2026-10-30 | Aligned with Requirements Document v1.0: requirement IDs REQ, NFR, CON; traceability matrix with planned Week 10 test case IDs | Abhishek Chandra |
| 1.1 | 2026-12-01 | Final Design Report reconciliation. Component names C1 to C8 and G1 to G5 unchanged and identical to D2. Added Part 2.1 (as-built Fall 2026 prototype per component), updated the stack rows for sensors, sensor node, link, and ML model to the as-built choices, and moved the maintained traceability matrix to `README.md` Section 3.7 with test cases from `Test_Plan.md`. CON-04 speech half now traces to capture gating | Abhishek Chandra |

Up to v1.0 no design decision changed since the Week 7 D2 review except the two in v0.2 (Part 8). v1.1 records how the Fall 2026 prototype differs from the design (Part 2.1); the design itself stays the Spring 2027 target unless Part 2.1 says otherwise.

## 2. Architecture Summary

AeroSense is a pre-flight diagnostic station built as eight components (C1 to C8) and five glue components (G1 to G5) around three external systems (E1 to E3). See the D0 block diagram ([Design_Diagrams/D0_Block_Diagram.png](Design_Diagrams/D0_Block_Diagram.png)) and data-flow diagram ([Design_Diagrams/D0_Data_Flow.png](Design_Diagrams/D0_Data_Flow.png)); the D2 figures ([run state machine](Design_Diagrams/D2_Run_State_Machine.png), [error paths](Design_Diagrams/D2_Error_Paths.png), [lifecycles](Design_Diagrams/D2_Lifecycles.png), [data model](Design_Diagrams/D2_Data_Model.png)) detail behavior.

**Components.** C1 Sensor Acquisition Node (ESP32 firmware; microphone M4 and accelerometer V3 at each of L1 to L4; Taha). C2 Stream Ingest (frame decoding, channel watchdog; Muslim). C3 Test Run Controller (run state machine and safety watchdog; Muslim). C4 Run Recorder (SQLite catalog plus WAV and CSV files, leakage guard; Abhishek). C5 Feature Extractor (mel spectrogram windows; Abhishek). C6 Anomaly Scorer & Verdict (2-of-3 vote, verdict record, delivery to the flight controller; Abhishek). C7 Model Trainer (offline training, calibration, registry; Abhishek). C8 Operator Console (text console; Taha). Glue: G1 Authentication and authorization and G2 Notifications (Taha), G3 Configuration and G4 Logging (Abhishek in D2; G4 moves to Taha in the Week 8 plan), G5 FcLink MAVLink link manager (Muslim). Externals: E1 flight controller (CubePilot, PX4 1.13.3), E2 quadcopter powertrain in the rig with the physical E-stop, E3 test plan workbook (.xlsx).

**Deployment.** Two machines and no network. C1 runs on one ESP32 mounted on the rig. C2 to C8 and G1 to G5 run as one Python 3.13 process on the existing lab laptop (Windows, encrypted disk). The laptop has exactly two links, both wired USB: to the ESP32 (I6, I6c) and to the CubePilot (MAVLink v2, I3 and I14 through G5). No component opens a socket (NFR-01, CON-03). The architecture combines a pipeline (C2 to C4 to C5 to C6, and C4 to C7 to D2 to C6), an embedded sensor-actuator loop (C1, C3, E1, E2 with interlocks on I7 and I3), and layers inside the laptop process (C8 over C3 over C4 to C6).

**Data flow A, pre-flight test (UC-01).** The operator types `test <airframe>` (I1). C8 sends StartTest to C3 (I2). C3 runs self-check, waits for confirm, then commands each condition C1 to C5 through G5 (I3, I4). The ESP32 samples the powertrain (I5) and streams CRC-checked frames (I6) to C2, which hands sample blocks to C4 (I8) and raises channel events to C3 (I7). C4 stores the run (I11) and C5 turns it into feature windows (I12). C6 scores them against the ACTIVE model (I16), shows the worded verdict (I13), and writes it to the flight controller (I14).

**Data flow B, dataset and retraining (UC-02).** A plan row from the workbook (I10) labels a DATASET run, which follows the same sensor path. C4 admits each recording through the leakage guard and quality check into data store D1, then exports a Train manifest (I15). C7 trains and calibrates a model and writes it to the registry D2 (I16), from which C6 loads it.

### 2.1 As-built Fall 2026 prototype

The Fall work built and measured the sensing and detection path first. The table maps each designed component to what exists now. Names are the same as in D2.

| Component | Designed (D0 to D2) | As built, end of Fall 2026 | Where |
|---|---|---|---|
| C1 Sensor Acquisition Node | One ESP32, 8 channels, frame v2 with COBS and CRC-16 | Two ESP32 boards: microphones (MAX4466) at 5000 Hz, accelerometers (ADXL335) at 2000 Hz per axis, 12-bit ADC, packets with CRC-16. The microphone rate was lowered to 5000 Hz so the board keeps up | rig repo `arduino/mic_logger`, `arduino/accel_logger` |
| C2 Stream Ingest | Frame decoder, ring buffers, watchdog, I7 events | Packet parser with CRC check and dropped-packet count; no watchdog events yet | rig repo `python/packets.py`, `python/drone_viewer.py` |
| C3 Test Run Controller | State machine with self-check, confirm, watchdog | Scripted motor holds through the CubePilot (MAVLink motor test), one motor at a time; no state machine yet | rig repo `python/software_integration/plan_runner.py`, `motor_hold.py` |
| C4 Run Recorder | SQLite catalog, WAV and CSV, leakage guard | Per-run folders with `mic.csv`, `accel.csv`, `meta.json`; releases checked by SHA-256; split rules applied in analysis | rig repo recordings (not in git); `R2_modeling/r2_data.py`, `splits.py` |
| C5 Feature Extractor | Mel spectrogram windows | 270 hand-made features per 10 s window (spectral shape, band shares, shaft-order amplitudes) over 3 conditions and 4 channels | `R2_modeling/features.py`; live copy `python/realtime/aerosense_features.py` |
| C6 Anomaly Scorer & Verdict | Autoencoder error, 2-of-3 vote, VerdictRecord, FC delivery | Mahalanobis score, median of 3 windows against cutoff 21.72, worded verdict, `verdicts.csv`; no FC delivery yet | rig repo `python/realtime/engine.py`, `aerosense_model.py`, `live_detect.py` |
| C7 Model Trainer | Autoencoder training, E95, registry | Healthy-only fit (standardize, PCA 20, Ledoit-Wolf covariance), cutoff from leave-one-group-out healthy scores, exported model file | `R2_modeling/detect.py`, `holdout_final.py`, `export_realtime_model.py` |
| C8 Operator Console | Text console with screens and banner | Command-line detector output and the plan runner GUI | rig repo `python/realtime/live_detect.py`, `python/software_integration/plan_runner_gui.py` |
| G1 to G5 | Auth, notifications, config, logging, FcLink | G5 in part: MAVLink connection and motor test in `plan_runner.py`. G1 to G4 not built | Spring 2027 (T04, T07) |

Why the model changed. The R2 comparison (`R2_modeling/REPORT.md`) tested supervised models, clustering, and healthy-only detectors on the same held-out split. Density models, including the autoencoder, did no better than chance on 10 s windows, while the Mahalanobis detector on both sensors and all three conditions reached a pooled AUC of 0.90. A healthy-only detector still fits the scarce fault data, which was the reason for the autoencoder in D1.

## 3. Interfaces and Data Formats

### 3.1 Component boundaries

| ID | Boundary | Inputs and outputs | Format | Protocol | Error behavior |
|---|---|---|---|---|---|
| I1 | Operator and C8 | Commands `test <airframe_id>`, `confirm`, `abort` (or any key while spinning), `record <physical_run_id>`, `accept`, `reject <reason>`, `status`, `ack`, `resend`, `help`, `quit`. Out: lines `HH:MM:SS <STATE> <message>`, result banner | UTF-8 text | Terminal stdin and stdout | Unknown or invalid command: `ERROR <code>: <words>` and re-prompt; nothing sent on I2 |
| I2 | C8 and C3 | C8 to C3: `StartTest{airframe_id, mode, physical_run_id, operator_id}`, `Confirm`, `Abort{source, reason}`, `ReviewDecision{run_id, accept, note}`. C3 to C8: `Status{state, condition, elapsed_s, battery_v, message}` at 2 Hz, one `Outcome{run_id, kind, verdict, reason, summary}` per run | pydantic dataclass messages | In-process queue | `BUSY` unless IDLE; `PERMISSION_DENIED` by role; self-check failure ends in `Outcome(INCOMPLETE, SELF_CHECK_FAILED.<check>)` with motors never spun |
| I3 | C3 and E1, through G5 | `motor_test(mask, throttle_pct, timeout_s = 1.5)` resent every 0.5 s; `stop_all()`; in: HEARTBEAT, BATTERY_STATUS and SYS_STATUS at 10 Hz, ESC_STATUS if present, COMMAND_ACK | MAVLink v2 | USB serial (pymavlink) | ACK not ACCEPTED: `FC_COMMAND_REJECTED`; no heartbeat 1.5 s: `FC_LINK_LOST`; motors stop by command expiry if the laptop fails |
| I4 | E1 to E2 | Throttle per motor | PWM or DShot per PX4 | PX4 outputs (external) | ESC fault surfaces on I3; C3 aborts |
| I5 | E2 to C1 | Sound pressure at M4 and three-axis acceleration at V3, at each of L1 to L4 | Mic: analog into ESP32 ADC with revised gain (interface final per K-11). Vibration: accelerometer registers | ADC sampling, I2C | Full-scale sample sets `status.clip`; more than 1.0 % clipped rejects the recording (REQ-15) |
| I6 | C1 to C2 | `FRAME v2{magic 0xA5, ver, node_id, kind, channel, axes, seq u32, t_us u64, n u16, status bits (clip, overrun, sensor_fault), samples i16[n], crc16}` | Binary little-endian, COBS-delimited | Native USB CDC or at least 3 Mbaud | CRC or magic error: frame dropped and counted; sequence gap: gap marker; more than 1 % lost: run DEGRADED |
| I6c | C2 to C1 | `HELLO?`, `START{mic_fs_hz, vib_odr_hz, channels}`, `STOP`, `PING{host_t_us}` every 0.5 s; replies `HELLO{node_id, fw_version, boot_count, channel_status[8]}`, `ACK{cmd, ok, err}`, `PONG{node_t_us}` | Binary, COBS, magic 0xC3 | Same USB link | `ERR_BANDWIDTH` (more than 80 % of link), `ERR_BUSY`, `ERR_BAD_CMD`; no PING for 2 s: node stops streaming |
| I7 | C2 to C3 | `ChannelEvent{type: CHANNEL_LOST, FLAT_SIGNAL, LINK_LOST; channel; t_ms}` | Dataclass event | In-process priority queue | Raised after 500 ms silent or flat; 8 channels at once give one LINK_LOST; C3 stops motors within 2 s |
| I8 | C2 to C4 | `SampleBlock{channel, kind, fs_hz, t0_us, samples float32[n], gaps, clipped}` every 100 ms (no location: C4 maps channel to location from G3) | NumPy in dataclass | In-process 2 s ring buffer | Overrun: run DEGRADED; C6 refuses to score it |
| I9 | C3 and C4 | `begin_run`, `segment_mark`, `finalize_run` (Part 3.2) | pydantic models | In-process call | Typed `AeroSenseError` codes; no finalize within 200 s: C4 finalizes as ABORTED |
| I10 | E3 to C4 | Plan rows: file ID, physical run ID, setup, condition, round, split, class, motor and propeller per location | .xlsx (pandas, openpyxl), copied at session start | Local file read | Missing row `PLAN_ROW_MISSING`; file locked `PLAN_IMPORT_FAILED`; test-only part at Train location `LEAKAGE_TEST_ONLY_PART` |
| I11 | C4 to C5 | Run directory `runs/<run_id>/` with `run.json` and per location and condition WAV and CSV | Files | Local filesystem plus call | Missing file, condition shorter than 27.0 s, or status not OK: TEST INCOMPLETE with reason code |
| I12 | C5 to C6 | `FeatureSet{run_id, mel float32[4][5][3][128][247], vib float32[4][5][3][384], feature_config_hash}` | Tensors | In-process call | NaN, wrong shape, or hash mismatch: `FEATURE_INVALID` or `MODEL_MISMATCH` |
| I13 | C6 to C8 | `VerdictRecord` (Part 3.3), also appended to `verdicts.jsonl` | JSON | In-process call plus fsync'd file append | No verdict within 10 s: `SCORING_TIMEOUT` |
| I14 | C6 to E1, through G5 | Five INT32 PX4 parameters (Part 3.3), `ASN_VERDICT` written last, read back | MAVLink PARAM_SET and PARAM_VALUE | Shared USB link | No echo in 2 s: 3 retries 2 s apart, then ALERT VERDICT_NOT_DELIVERED; `PARAM_UNKNOWN`: laptop-only fallback |
| I15 | C4 to C7 | Train manifest rows `file_id, path, location, condition, motor_id, prop_id, split, class, sha256` | CSV | Local file | C7 re-checks every row: `LEAKAGE_DETECTED`, `CHECKSUM_MISMATCH`; nothing trained |
| I16 | C7 to C6 | `models/<ver>/model.pt` and `threshold.json` | PyTorch state dict, JSON | Local file, loaded at start-up or reload | Missing, corrupt, or hash mismatch: `MODEL_NOT_READY`; console blocks `test` |


### 3.2 In-process API endpoint table

The station has no network API (NFR-01). Its API is a set of in-process Python methods. Every request and response is a pydantic model carrying `schema_version` (now 1.0); every failure raises `AeroSenseError{schema_version, code, message, retryable, details}`.

| Endpoint (owner) | Parameters | Returns | Errors |
|---|---|---|---|
| `RunRecorder.begin_run(req)` (C4) | `run_id`, `mode`, `airframe_id`, `conditions` (1 to 5 of C1 to C5), `setup_id`, `round`, `installed{L#: {motor_id, prop_id}}`, `redo` | `RunAck{run_id, run_status OPEN, run_dir, physical_run_ids, file_ids, free_disk_gb}` | `INVALID_ARGUMENT`, `SCHEMA_VERSION_UNSUPPORTED`, `UNKNOWN_AIRFRAME`, `PLAN_ROW_MISSING`, `HARDWARE_MISMATCH`, `UNKNOWN_PART`, `LEAKAGE_TEST_ONLY_PART`, `LABEL_INCONSISTENT`, `DUPLICATE_RUN`, `STORAGE_LOW` |
| `RunRecorder.segment_mark(run_id, cond_id, edge, t_s)` (C4) | Condition start or end time | None | `RUN_NOT_FOUND`, `INVALID_ARGUMENT` |
| `RunRecorder.finalize_run(run_id, outcome, abort_reason)` (C4) | `outcome` STOP or ABORT | `RunSummary{status, segments, recordings[qc, clip_pct_max, gap_pct], reasons, counts_by_split}` | `RUN_NOT_FOUND`, `RUN_ALREADY_FINAL`, `STORAGE_WRITE_FAILED` |
| `RunRecorder.export_train_manifest(out_path)` (C4) | New CSV path under `exports/` | `ManifestResult{path, rows, sha256, counts_by_condition, counts_by_location, excluded}` | `EMPTY_MANIFEST`, `CHECKSUM_MISMATCH`, `LEAKAGE_DETECTED` |
| `Scorer.score_run(run_id, deliver_to_fc = True, timeout_s = 10.0)` (C5, C6) | Existing run | `VerdictRecord` (TEST_INCOMPLETE carries reason codes) | `INVALID_ARGUMENT`, `RUN_NOT_FOUND`, `MODEL_NOT_READY` |
| `Scorer.latest_verdict(airframe_id, max_age_s = 900)` (C6) | Registered airframe | `LatestVerdict{cleared, why_not_cleared: NO_VERDICT, STALE, FAULT, INCOMPLETE; age_s; verdict}` | `UNKNOWN_AIRFRAME` |
| `Ingest.open(cfg)` / `start_stream(channels)` / `stop_stream()` / `health()` (C2) | Station config; channel set | `LinkInfo`; None; `LinkStats`; `LinkHealth{per_channel, frame_loss_pct}` | `PORT_NOT_FOUND`, `NODE_NOT_RESPONDING`, `FW_VERSION_UNSUPPORTED`, `BANDWIDTH_EXCEEDED`, `NODE_BUSY` |
| `Trainer.train(manifest_path, seed = 0, max_epochs = 100)` (C7) | Manifest from I15 | `TrainResult{job_id, model_version, e95, cond_median[5], oof_false_alarm_pct, needs_review, status}` | `REGISTRY_LOCKED`, `MANIFEST_INVALID`, `LEAKAGE_DETECTED`, `CHECKSUM_MISMATCH`, `INSUFFICIENT_DATA`, `NOT_CONVERGED`, `STORAGE_WRITE_FAILED`, `PERMISSION_DENIED` |
| `Trainer.evaluate(model_version)` (C7) | Candidate version | `EvalReport{fa_pct, recall_pct{motor_fault, prop_fault}, n_runs, status}` | `MODEL_NOT_FOUND`, `NO_TEST_RUNS` |
| `Registry.promote(model_version, override_review = False)` / `active()` (C7) | Validated version | `RegistryEntry`; `ModelRef{model_version, registry_index, path}` | `PERMISSION_DENIED`, `PROMOTION_GATE_FAILED`, `CALIBRATION_UNSTABLE`, `REGISTRY_LOCKED`, `NO_ACTIVE_MODEL` |
| `FcLink.motor_test(mask, throttle_pct, timeout_s = 1.5)` (G5) | Motors 1 to 4, 0 to `throttle_max_pct` (90 %) | `Ack` | `INVALID_ARGUMENT`, `FC_ARMED`, `FC_NOT_CONNECTED`, `FC_COMMAND_REJECTED{result}`, `FC_TIMEOUT` |
| `FcLink.stop_all()` / `telemetry()` (G5) | none | None (P0, never raises); `FcTelemetry` snapshot | none |
| `FcLink.set_params(values)` / `get_params(names)` (G5) | `ASN_*` names and INT32 values | None; `dict[str, int]` | `FC_NOT_CONNECTED`, `FC_TIMEOUT`, `PARAM_UNKNOWN` |
| `Auth.current()` / `Auth.require(perm)` (G1) | Permission name | `Principal{user_id, roles}`; None | `PERMISSION_DENIED{perm, user_id}` |
| `Config.load(dir)` / `current()` / `reload()` (G3) | Config folder | `StationConfig` (frozen) | `CONFIG_MISSING{file}`, `CONFIG_INVALID{field, value, rule}`, `BUSY`, `PERMISSION_DENIED` |
| `Notifier.publish(n)` / `subscribe(fn, min_severity)` / `ack(code, run_id)` (G2) | `Notice{code, severity, text, run_id, requires_ack}` | None | publish never raises; `NOTHING_TO_ACK` |
| `log.event(component, event, level, run_id, code, **data)` (G4) | Event fields | None | Never raises; falls back to stderr and ALERT `LOG_WRITE_FAILED` |


### 3.3 Key payload schemas

**VerdictRecord (I13), JSON Schema (abridged to the constraints that matter):**

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "VerdictRecord", "type": "object",
  "required": ["schema_version","run_id","airframe_id","timestamp","verdict","verdict_text",
               "per_location","conditions","model_version","raw_path","reason","fc_delivery","scoring_ms"],
  "properties": {
    "schema_version": {"type": "string", "pattern": "^1\\.[0-9]+$"},
    "run_id": {"type": "string", "pattern": "^[A-Z0-9][A-Z0-9-]{5,39}$"},
    "airframe_id": {"type": "string"},
    "timestamp": {"type": "string", "format": "date-time"},
    "verdict": {"enum": ["SAFE_TO_FLY", "FAULT_DETECTED", "TEST_INCOMPLETE"]},
    "verdict_text": {"type": "string", "pattern": "^(SAFE TO FLY|FAULT DETECTED|TEST INCOMPLETE)"},
    "per_location": {"type": "array", "maxItems": 4, "items": {"type": "object",
      "required": ["location","window_scores","windows_over","flag","hint"],
      "properties": {"location": {"enum": ["L1","L2","L3","L4"]},
        "window_scores": {"type": "array", "items": {"type": "number", "minimum": 0}, "minItems": 3, "maxItems": 3},
        "windows_over": {"type": "integer", "minimum": 0, "maximum": 3},
        "flag": {"type": "boolean"}, "hint": {"type": "null"}}}},
    "conditions": {"type": "array", "items": {"enum": ["C1","C2","C3","C4","C5"]}},
    "model_version": {"type": "string"}, "raw_path": {"type": "string"},
    "reason": {"oneOf": [{"type": "null"}, {"type": "object", "required": ["code","message"]}]},
    "fc_delivery": {"type": "object", "required": ["status","acked_at"],
      "properties": {"status": {"enum": ["DELIVERED","PENDING","FAILED","NOT_REQUESTED"]}}},
    "scoring_ms": {"type": "integer", "minimum": 0}
  }
}
```

**threshold.json (I16):** `{model_version: str, e95: float, cond_median: float[5], feature_config_hash: str, train_manifest_sha256: str, created: ISO 8601, calib: {method: "LORO", folds: int, n_windows: int, percentile: 95, fold_e95: float[]}}`.

**ASN_* parameters (I14), all INT32:** `ASN_VERDICT` (0 none or revoked, 1 SAFE, 2 FAULT; zeroed at self-check and at every FC boot; written last), `ASN_V_UPMS` (FC `time_boot_ms` at write; arming allowed only if uptime minus this is at most 900,000 ms), `ASN_V_UNIX` (laptop Unix time, record only), `ASN_MODEL_IDX` (registry index), `ASN_RUN_HASH` (31 bits of SHA-256 of `run_id`).

**SQLite catalog `catalog/aerosense.db` (D1 plus D2 additions).**

| Table | Primary key | Key foreign keys and constraints |
|---|---|---|
| AIRFRAME | airframe_id | active flag |
| HARDWARE_ITEM | hw_id (MH1 to MH4, MF1 to MF2, PH1 to PH4, PF1 to PF2) | `train_eligible`; IDs immutable |
| SETUP | setup_id (S1 to S6) | rounds_planned |
| INSTALLATION | (setup_id, location) | FK SETUP, HARDWARE_ITEM; split and class per location |
| CONDITION | cond_id (C1 to C5) | throttle profile, duration |
| PLAN_ROW | file_id | FK SETUP, CONDITION; physical_run_id |
| RUN | run_id | FK AIRFRAME; mode, status, operator_id, config_hash, abort_reasons, battery_v_min; index (airframe_id, ended_at) |
| SEGMENT | segment_id | FK RUN, CONDITION; unique (run_id, cond_id); start_s, end_s, rpm_mean (null) |
| RECORDING | recording_id | FK SEGMENT; unique (segment_id, location); split and class copied; index (split, class); trigger `trg_no_leak` |
| SIGNAL_FILE | file_path | FK RECORDING (1 to 2 per recording); fs_hz, clip_pct, gap_pct, sha256 |
| MODEL_VERSION | model_version | status CANDIDATE, VALIDATED, ACTIVE, REJECTED, RETIRED; registry_index; promoted_by |
| VERDICT | verdict_id | FK RUN, MODEL_VERSION; unique (run_id, model_version); fc_status, fc_attempts, run_hash |
| LOCATION_SCORE | (verdict_id, location) | three window score columns, windows_over, flag |
| TRAINING_JOB, CALIBRATION_FOLD | job_id; (job_id, fold) | FK MODEL_VERSION; seed, manifest hash, fold E95 |

**Run directory layout:** `runs/<run_id>/run.json`, `runs/<run_id>/<file_id>_L#_mic.wav` (PCM 16-bit mono), `runs/<run_id>/<file_id>_L#_vib.csv` (`t_s, ax, ay, az`), `rejected/<run_id>/` for rejected recordings, `models/<model_version>/model.pt` and `threshold.json`, `models/registry.json`, `logs/YYYY-MM-DD.jsonl`, `verdicts.jsonl`, `exports/*.csv`.

## 4. Technology Stack

| Layer | Choice | Justification (requirement or constraint) |
|---|---|---|
| Sensor node | ESP32 with Arduino-ESP32 in C++; as built two nodes (microphones, accelerometers) | Deterministic sampling for REQ-05 detection; already ordered parts (CON-01, CON-02). The single-node design of K-10 became two boards; the offset between their clocks is open |
| Sensors | MAX4466 electret microphones at M4, ADXL335 three-axis accelerometers at V3, existing 3D-printed mounts | CON-02; positions chosen in TP1A to keep clipping at or below 1 % (REQ-15) |
| Node to host link | Wired native USB CDC, COBS frames with CRC-16 | NFR-01 and CON-03 (no wireless); about 1.6 Mbit/s for 8 channels; loss detection for REQ-05 |
| Flight controller | CubePilot with PX4 1.13.3, MAVLink v2 through pymavlink | Lab's own hardware (CON-01); command expiry stops motors on host failure (REQ-05 to REQ-07, NFR-07); parameters for REQ-08 |
| Host language | Python 3.13, one process | One codebase for all three members; replay testing (NFR-09) |
| Signal processing | NumPy, SciPy (`resample_poly`), librosa (mel) | Open source (CON-01); features comparable with Papers 1 and 2 (REQ-04) |
| ML model | NumPy, SciPy, scikit-learn on CPU: Mahalanobis distance detector (v1.0 planned a PyTorch 1D CNN autoencoder) | About 0.25 s per verdict, inside NFR-06's 10 s; no GPU or cloud (CON-01, CON-03); healthy-only model fits scarce fault data (REQ-04); beat the autoencoder in the R2 comparison |
| Metadata store | SQLite (`sqlite3`), WAL mode | Enforces REQ-13 uniqueness and REQ-14 leakage at write time; no server port (NFR-01) |
| Sample store | WAV (soundfile) and CSV files on the encrypted laptop disk, out of git | NFR-02, CON-04 |
| Validation | pydantic v2 | Typed API errors for I9 to I13; config limits that cannot relax safety (G3, NFR-07) |
| Configuration | TOML files, hashed into RUN.config_hash | NFR-10 reproducibility |
| Logging | Python logging with QueueHandler, JSON lines; fsync'd `verdicts.jsonl` | Never blocks the watchdog (REQ-05, NFR-06); Part 107 evidence (NFR-08) |
| User interface | Plain-text terminal console | Worded results (REQ-09, NFR-11); no listening socket, unlike a web dashboard (NFR-01) |
| Workbook import | pandas and openpyxl | E3 stays the label source of truth (REQ-13, REQ-16) |
| Tests | pytest with replayed runs and frame files | NFR-09; fault injection for NFR-07 |
| Hosting | Existing lab laptop; code on GitHub; raw data archive on lab OneDrive | CON-01 zero cost; CON-03 no cloud endpoint in the test path; CON-04 |


## 5. Known Constraints and Their Consequences

| ID | Constraint | What it rules out | What it forces |
|---|---|---|---|
| CON-01 | Zero capital cost, open-source stack | Paid acoustic chambers, commercial DAQ, cloud GPUs, licensed software | Reuse of the lab laptop, CubePilot, and ordered ESP32 parts; CPU-only training |
| CON-02 | Off-the-shelf MEMS microphones, existing brackets | Calibrated sound-level meters; absolute dB measurements | Relative, healthy-referenced scoring (S = E / E95); per-run clipping QC; gain set in firmware and hardware |
| CON-03 | No wireless socket or cloud endpoint | ESP32 Wi-Fi or BLE, MQTT, web dashboards, remote notifications, cloud storage or training | Wired USB links only; text console; G2 console-only notices; MAVLink signing deferred |
| CON-04 | Encrypted local storage, ambient speech scrubbed | Storing raw audio in git, cloud, or logs | Encrypted disk, `.gitignore` for raw data, recording only while motors spin. The speech scrubber itself is not designed (ORPHANED, see Part 6) |
| CON-05 | Indoor netted test cells only | Outdoor or open-bench testing | Confirm step asks "net closed?" before every spin (REQ-12); all data recorded in the rig |
| CON-06 | Pre-flight spin 10 to 30 s, at most 5 % of battery | A long multi-condition sequence (as currently designed) | Battery logged on every run (RUN.battery_v_min); the 150 s sequence of REQ-02 must be shortened or the limit revised (K-5) |
| CON-07 | Static ground check, not in-flight monitoring | In-flight inference, onboard companion computer | Laptop-hosted inference; verdict handed to the FC arming check |

## 6. Traceability Matrix

**v1.1: the maintained matrix is now [README.md Section 3.7](README.md#37-traceability-matrix), with test cases from [Test_Plan.md](Test_Plan.md) and no orphans.** The v1.0 table below is kept as the Week 9 record.

Status: **Designed** (fully specified in D0 to D2), **In progress** (being built or measured now), **Planned** (designed, waiting on data or a later task). Test cases are the planned Week 10 test plan IDs.

| Req ID | Description | Design Component (D0/D1/D2) | Status | Test Case |
|------|-------------|---------------------------|--------|---------|
| REQ-01 | One verdict per test with 2-of-3 vote | C3 run state machine (D2-1); C6 `score_run`, Algorithm A (D1) | Designed | TC-001 |
| REQ-02 | Verdict within 180 s of request | C3 timers (D2 2.4); C5 warm-up (EC-C5-4); `score_run` timeout (D1 5.4) | Designed | TC-002 |
| REQ-03 | Name flagged locations | LOCATION_SCORE (D1); VerdictRecord `per_location`; C8 banner (D2 2.6) | Designed | TC-003 |
| REQ-04 | At least 90 % detection, at most 10 % false alarms | C7 Algorithm C and promotion gate (D2 2.5); C6 Algorithm A (D1) | Planned | TC-004 |
| REQ-05 | Channel loss stops motors within 2 s | C2 channel watchdog, I7 (D2 2.3); C3 watchdog; G5 `stop_all` (D2 2.8.5) | Designed | TC-005 |
| REQ-06 | Battery below 14.0 V stops motors within 2 s | G5 10 Hz BATTERY_STATUS; C3 watchdog rule (D2 2.4, EC-C3-1) | Designed | TC-006 |
| REQ-07 | E-stop cuts throttle within 1 s | E2 physical E-stop (D0); C8 abort on any key; G5 P0 queue (D2) | Designed | TC-007 |
| REQ-08 | FC gets verdict in 2 s, refuses stale or FAULT | I14 `ASN_*` parameters, PX4 arming module (D2 2.7); G5 | Designed | TC-008 |
| REQ-09 | Results in words, not color | C8 banner and `*FLAGGED*` markers (D2 2.6); G2 notice text | Designed | TC-009 |
| REQ-10 | Verdict record with six fields | VerdictRecord and VERDICT row (D1 5.4); G4 `verdicts.jsonl` | Designed | TC-010 |
| REQ-11 | Self-check before spinning | C3 SELF_CHECK state (D2-1); `Ingest.health`; `Registry.active` | Designed | TC-011 |
| REQ-12 | Explicit clearance confirm, 60 s timeout | C3 AWAIT_CONFIRM (D2-1, EC-C3-7); C8 `confirm` | Designed | TC-012 |
| REQ-13 | One file per channel per location, full metadata | C4 RECORDING unique key, SIGNAL_FILE (D1); G3 channel map | In progress | TC-013 |
| REQ-14 | Refuse test-only parts in Train | C4 Algorithm B, `trg_no_leak` (D1); C7 manifest re-check (D2 2.5) | Designed | TC-014 |
| REQ-15 | Reject recordings over 1.0 % clipped | C1 `status.clip` (D2 2.2); C4 QC (D1 Algorithm B step 2); C3 QC_REVIEW | In progress | TC-015 |
| REQ-16 | Confirm planned hardware per location | C8 PLAN screen (D2 2.6); `begin_run` HARDWARE_MISMATCH (D1 5.1) | Designed | TC-016 |
| REQ-17 | Versioned healthy-only model with hashes | C7 TRAINING_JOB, MODEL_VERSION, registry D2 (D2 2.5, D2-4) | Designed | TC-017 |
| NFR-01 | No sockets, wireless, or cloud | D0 deployment boundary; C1 and G5 wired USB; G2 console-only (D2 2.8.2) | Designed | TC-101 |
| NFR-02 | Encrypted local raw data, not in git or logs | C4 storage on encrypted disk (D1 D-10); `.gitignore`; G4 no audio | Designed | TC-102 |
| NFR-03 | Withdrawn: moved to CON-01 | Withdrawn, see CON-01 row | Withdrawn | see TC-201 |
| NFR-04 | Withdrawn: moved to CON-05 | Withdrawn, see CON-05 row | Withdrawn | see TC-205 |
| NFR-05 | Withdrawn: moved to CON-06 | Withdrawn, see CON-06 row | Withdrawn | see TC-206 |
| NFR-06 | Scoring at most 10 s; stop budgets kept | C6 `score_run` timeout (D1); C5 warm-up; G5 1.5 s expiry; G4 async queue | Designed | TC-106 |
| NFR-07 | Fail safe: never cleared after failure | C3 revocation at SELF_CHECK; `ASN_VERDICT` last and boot reset (D2 2.7); RAT-8 | Designed | TC-107 |
| NFR-08 | Audit log of every verdict | G4 `verdicts.jsonl` fsync (D2 2.8.4); RUN.operator_id | Designed | TC-108 |
| NFR-09 | Stages testable by replay | D0 pipeline pattern; typed in-process APIs (D1 5); G3 frozen config | Designed | TC-109 |
| NFR-10 | Verdicts traceable to config, model, data, operator | RUN.config_hash, MODEL_VERSION hashes, TRAINING_JOB.seed (D2-4) | Designed | TC-110 |
| NFR-11 | First-time operator succeeds in at most 5 min | C8 command grammar, help, screens (D2 2.6) | Designed | TC-111 |
| NFR-12 | TEST INCOMPLETE at most 10 % over 20 runs | C3 state machine; RAT-8 incomplete-rate measurement (D2 Part 5) | Planned | TC-112 |
| CON-01 | Zero capital cost, open source | D1 build-versus-reuse table (D1 Part 4); D0 D-01 | Designed | TC-201 |
| CON-02 | Off-the-shelf MEMS mics, existing brackets | C1 hardware layout (D2 2.2); TP1A positions M4 and V3 | Designed | TC-202 |
| CON-03 | No wireless or cloud; wired links | D0 D-02, deployment boundary; G5 (D2 2.8.5) | Designed | TC-203 |
| CON-04 | Encrypted storage; speech scrubbed | Encrypted storage: C4 (D1 D-10), G4. Speech scrubbing: **ORPHANED** (K-6) | In progress | TC-204 |
| CON-05 | Indoor netted cell only | C3 AWAIT_CONFIRM "net closed?" prompt (D2-1) | Designed | TC-205 |
| CON-06 | 10 to 30 s, at most 5 % battery | RUN.battery_v_min logging (D2 1.3 D-19); C3 condition plan | In progress | TC-206 |
| CON-07 | Ground check only | D0 D-01 laptop inference; D0 goal statement | Designed | TC-207 |


**ORPHANED: CON-04, speech-scrubbing half.** No design element removes ambient speech from recordings (D2 K-6). The current mitigation records only while motors spin (motor noise masks speech), keeps audio on the encrypted disk, out of git and out of logs. Whether that mitigation satisfies the constraint, or a scrubber must be built, is an advisor decision owned by Abhishek Chandra and due 2026-11-25 (Requirements Document Part 9). Until then the row stays ORPHANED and TC-204 checks only the storage half.

**Coverage.** 36 rows: 17 REQ, 12 NFR (3 withdrawn), 7 CON. Every active row names a design element and a planned test case; one partial orphan, explained above.

## 7. AI Use Statement

Per the team contract (Section 5): Claude (Anthropic) was used to consolidate and format this specification from the team's D0, D1, and D2 documents. The architecture, interfaces, stack justifications, and traceability were decided by the team in D0 to D2 and reviewed for this document, and every member can explain them.

## 8. Record of Advisor Review

| Item | Record |
|---|---|
| Date | 2026-10-21 (weekly lab session) |
| Advisor | Prissha Chawla (primary advisor) |
| Team attendees | __________ (confirm who attended) |
| What was discussed | During TP1A follow-up recording, the microphone signal kept reaching the ESP32 ADC limit, which saturated and blacked out the sensors for a period. The team changed the microphone gain and raised the microphones slightly from their original mount positions, which fixed it. The final sensor positions were confirmed as V3 (vibration) and M4 (microphone), replicated on all four locations. Test Plan 1B (interference between locations) was dropped, and the main recording will run one location at a time |
| Changes produced | (1) C1 and I5 fixed to M4 and V3 with the revised gain; the sensor-position part of D2 K-1 is closed (the microphone interface and rate stay open as K-11). (2) D0 D-09 and D2 K-2 closed: one location at a time, about 10 min of motor time per drone per round; C3 runs a single-motor `motor_mask` per condition. (3) REQ-15 keeps the 1.0 % clipping limit and adds a per-run check during the main recording (Assumption A-3). (4) The main recording moves to the week of 2026-11-02, reflected in the Week 8 plan |
| Review of these drafts | The 2026-10-21 review covered the recording issue and the design changes above, not a read-through of these two documents. Both drafts and the traceability matrix are being sent to Prissha Chawla for review on __________ (date to fill), and any changes will be logged as version 1.1 |
