# Design D2: Detailed System Design, Part 2

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra, Taha Momayiz, Muslim Khzir\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Assignment:** #7, Detailed System Design, Part 2 (Design D2) and Peer Review Notes, Fall 2026\
**Repository:** https://github.com/Capstone-UAV/ML-diagnostics, folder `Design_Diagrams/` (beside D0 and D1, which are unchanged)

Figure sources (open and edit in draw.io desktop or at app.diagrams.net): `D2_Run_State_Machine.drawio`, `D2_Error_Paths.drawio`, `D2_Lifecycles.drawio`, `D2_Data_Model.drawio`. Exported images have the same names with `.png`. Document source: `D2_Detailed_Design.md`. Peer review notes: `Peer_Review_Notes.md`.

> **Final Design Report note (2026-12-01).** This is the Week 7 design and it remains the Spring 2027 target. Component names C1 to C8 and G1 to G5 are the same in this document, the Technical Specification v1.1, and the README. Where the Fall 2026 prototype differs (two ESP32 boards, three conditions C1 25 %, C2 35 %, C3 55 %, and a Mahalanobis detector with cutoff 21.72 in place of the autoencoder and E95), see Technical Specification Part 2.1. The FR-01 to FR-17 IDs below are REQ-01 to REQ-17, and the maintained traceability matrix is README Section 3.7.

## 1. Header, Conventions, and D2 Overview

**Title:** AeroSense: Acoustic-Based UAV Health Monitoring & Flight System Integration

**Goal statement:** Before every flight, spin the quadcopter on a test stand, record acoustic and vibration signatures at each motor location (L1 to L4), and return a GO / NO-GO per location from a model trained only on healthy hardware.

Every D2 figure repeats the title and goal statement and carries its own legend. Its conventions are summarized here so a reviewer can read any figure cold.

| Figure | What a box means | What a line means | Other marks |
|------------|----------------------------------|------------------------------|------------------------|
| **D2-1** Run lifecycle (C3 state machine) | Rounded blue box: a state of C3, with its *entry*, *do*, and *timer* actions. Green box with a thick solid border: terminal success. Red box with a dashed border and the tag [error]: error state or error terminal. Black dot: initial state | Navy solid arrow: normal transition, labeled *event [guard] / action*. Red dashed arrow: error transition, labeled with the reason code the operator sees | Yellow note: invariants the machine guarantees. *ack → IDLE*: the operator acknowledges and C3 returns to IDLE |
| **D2-2** Riskiest flows (decisions and failure outcomes) | Blue rectangle: processing step. Yellow diamond: decision. Green box: success outcome. Red dashed box: failure outcome. Gray dashed box: external system (E1) | Navy solid arrow: normal flow. Red dashed arrow: error path, labeled with its reason code | Dotted blue frame: one panel (one flow). EC-xx: row of the edge-case table (Part 3) |
| **D2-3** Lifecycles (C1, C2, C7) | Same as D2-1 | Same as D2-1 | Each dotted panel is one independent state machine; the yellow note below it states what data the component keeps |
| **D2-4** Data model | Box with a header bar: one record type. Header color and tag say who writes it: gray dashed C7, blue C4, green C6, orange configuration file (G1, G3), purple log or notice (G2, G4), white dotted = in memory or on the wire only | Solid line with crow's-foot ends: enforced relationship, with cardinality also written as text. Gray dashed arrow: logical link that is not a foreign key (a hash, an ID in a file, a mirror) | PK, FK, *[UQ]*, **[IX]**, *(null)*, and type notation are the same as the D1 data model figure |

### 1.1 Two-minute overview for a reviewer with no context

**What the system is.** AeroSense is a pre-flight diagnostic station. A quadcopter is clamped in a rig; a laptop commands the flight controller (CubePilot, PX4) to spin the motors through five operating conditions (C1 to C5, 30 s each); an ESP32 records a microphone and a vibration sensor at each motor location; and a 1D CNN autoencoder trained only on healthy hardware scores each location. The operator gets SAFE TO FLY, FAULT DETECTED at a named location, or TEST INCOMPLETE with a reason, in words. The flight controller receives the same verdict and refuses to arm on a fault or a verdict older than 15 minutes. The same station records labeled runs that retrain the model.

**What D0 and D1 covered.** D0 fixed eight components (C1 to C8), three external systems (E1 to E3), and sixteen interfaces (I1 to I16). D1 detailed the three components on the data and decision path: **C4 Run Recorder** (SQLite catalog, leakage guard, Algorithm B), **C5 Feature Extractor**, and **C6 Anomaly Scorer & Verdict** (scoring and 2-of-3 vote, Algorithm A), with their in-process API and error codes.

**What D2 adds.** Every remaining component gets a data model, defined behavior, and an interface with errors: **C1** sensor node firmware, **C2** stream ingest, **C3** run controller (Figure D2-1), **C7** model trainer (Algorithm C), **C8** operator console, and the delivery half of **C6** (verdict to the flight controller, I14). Five glue components get the same treatment: **G1** authentication and authorization, **G2** notifications, **G3** configuration, **G4** logging, and **G5** MAVLink link manager. D2 then revises the D0 interfaces that leaked internals (Part 2.9), lists 80 edge cases across all 13 components in four categories (Part 3, Figure D2-2), traces every requirement to a design element and back (Part 4), and records ten design decisions with their trade-offs (Part 5). Part 6 explains why there are no peer review action items.

### 1.2 Known gaps and open questions

We list these here so reviewers do not have to find them. Each has an owner and a date.

| ID | Gap or open question | What the design does meanwhile | Closes when |
|-----|--------------------------------|-------------------------------------------|--------------------|
| K-1 | Microphone type (analog or I2S) and final sample rate are not fixed. TP1A results are not yet folded into the design | C1 hides the microphone behind a `MicSource` driver with two implementations; frames carry `fs` and C5 resamples, so nothing above C1 changes. 20 kHz is assumed (D1) | TP1A analysis, Week 8 (Taha) |
| K-2 | Record all four locations at once, or one at a time (D-09, TP1B) | C3 runs any `motor_mask` per condition, and C4 stores per location, so both modes work unchanged | TP1B analysis, Week 8 (Muslim) |
| K-3 | How PX4 1.13 reads the verdict for its arming check is unproven. Custom parameters need a small custom PX4 module and a firmware build | I14 is designed around five `ASN_*` parameters (Part 2.7). Fallback if the spike fails: verdict stored only on the laptop, with a procedural tag-out; US-04 is then **partially met** | I14 spike, Week 9 (Muslim) |
| K-4 | Whether PX4 1.13 accepts `MAV_CMD_DO_MOTOR_TEST` with a 1.5 s timeout resent every 0.5 s (and needs `COM_MOT_TEST_EN`) | G5 hides the command behind `motor_test()`. `MAV_CMD_ACTUATOR_TEST` is the alternative | Same spike, Week 9 (Muslim) |
| K-5 | The 150 s test (D-08) conflicts with the Constraints essay limit of 10 to 30 s and 5 % of the battery | Battery draw is logged per run (RUN.battery_v_min) | TP1A battery measurement; requirement revised in Week 9 (Abhishek) |
| K-6 | The privacy constraint asks for ambient speech to be scrubbed. No speech scrubber is designed | Microphones record only while motors spin (motor noise masks speech), raw audio stays on the encrypted disk and out of git, and logs never contain audio | Advisor decision, Week 9 (Abhishek) |
| K-7 | ESC RPM telemetry may not be available on our airframe | `rpm` is nullable everywhere. C3 falls back to the command expiry to confirm a stop (Figure D2-2 A) | Spike, Week 9 (Muslim) |
| K-8 | E95 rests on about 90 out-of-fold healthy windows, so its 95th percentile is uncertain | Leave-one-round-out calibration and a `needs_review` flag (Algorithm C); AC-01.3 measured on HTest | Week 12 training (Abhishek) |
| K-9 | Each candidate model is evaluated on the Test split, so repeated evaluation could tune to it | Selection uses out-of-fold data only; every Test evaluation is logged in `train_report.json` | Accepted risk, revisited in Week 12 |
| K-10 | The single-ESP32, 8-channel layout (2 I2S buses, 2 I2C buses) must be confirmed on the bench | The frame format carries `node_id`, so a two-node layout needs only a G3 channel-map change | TP1A wiring, Week 8 (Taha) |

### 1.3 What changed since D1

D0 and D1 are not edited. These refinements take effect from D2 and continue the D0 and D1 decision numbering.

| # | Change | Why | Compatibility |
|-----|--------------------------------------|----------------------------------|-----------------------|
| D-14 | C3 and C6 reach the flight controller only through **G5 FcLink**; motor commands use a 1.5 s expiry resent every 0.5 s (D0 said ≤ 3 s, resent every 1 s) | With a 3 s expiry, a laptop crash could leave the motors spinning past the 2 s stop budget (AC-01.4, AC-01.5) | I3 is unchanged on the wire; only the values and the owner change |
| D-15 | I6 frame version 2 adds `ver`, `node_id`, `kind`, `axes`, and a `status` bit field; the link must be native USB or at least 3 Mbaud | Eight channels need about 1.6 Mbit/s, which saturates a 2 Mbaud UART (EC-C1-1) | Breaking at the wire; both sides ship together |
| D-16 | I8 `SampleBlock` drops `location`; C4 maps channel to location from G3. I9's 11-field `RunEvent` is replaced by D1's `begin_run` / `finalize_run` plus `segment_mark` | Ingest should not know the test plan, and one message carrying both commands and telemetry had too many parameters | In-process; no stored data changes |
| D-17 | I14 encoding: five PX4 parameters, `ASN_VERDICT` written last, age by flight controller uptime, clearance revoked at SELF_CHECK | D0's `model_version: u16` cannot hold "ae-1d-cnn-0.3.0", and a bench flight controller has no reliable wall clock | Replaces D0's placeholder encoding |
| D-18 | I2 gains `operator_id` and a separate `Outcome` message; I1 gains abort-by-any-key while motors spin | `Status(ABORTED)` was carrying results; an abort must take one keystroke | In-process |
| D-19 | Catalog additions: RUN gains `operator_id`, `config_hash`, `abort_reasons`; VERDICT gains `fc_status`, `fc_attempts`, `run_hash`; MODEL_VERSION gains status and registry columns; new tables TRAINING_JOB and CALIBRATION_FOLD | Attribution (G1), reproducibility (G3), delivery state (I14), and the model lifecycle (C7) | Additive columns and tables; D1 queries unchanged |

<div class="landscape">

## 2. Finished Components (D2 Diagrams)

**Completion matrix.** Every D0 component and every glue component now has all three parts. "D1" means the part was finished in D1 and is not repeated.

| ID | Component (owner) | Data model | Behavior | Interface and errors |
|----|------------------|----------------------------|--------------------------|------------------------|
| C1 | Sensor Acquisition Node (Taha) | No persistent run data; node config in NVS; FRAME v2 (Figure D2-4) | State machine, Figure D2-3 panel 1; frame loop (2.2) | I6 v2 frames and I6c control messages (2.2) |
| C2 | Stream Ingest (Muslim) | No persistent data; ring buffers and LinkStats (Figure D2-4) | Decode steps (2.3); channel watchdog, Figure D2-3 panel 2 | `Ingest` methods, I7, I8 (2.3) |
| C3 | Test Run Controller (Muslim) | No persistent data of its own; RunContext in memory; writes RUN and SEGMENT through C4 | State machine, Figure D2-1; watchdog, Figure D2-2 A | I2 messages (2.4) |
| C4 | Run Recorder (Abhishek) | D1 data model; D2 adds RUN columns (Figure D2-4) | D1 Algorithm B | D1 Part 5.1 to 5.3 |
| C5 | Feature Extractor (Abhishek) | No persistent data (D1) | D1 Algorithm A steps 1 to 3 | D1 Part 5.4 |
| C6 | Anomaly Scorer & Verdict (Abhishek) | D1 data model; D2 adds VERDICT columns | D1 Algorithm A steps 4 to 9; I14 delivery, Figure D2-2 B | D1 Part 5.4, 5.5; I14 (2.7) |
| C7 | Model Trainer (Abhishek) | TRAINING_JOB, CALIBRATION_FOLD, MODEL_VERSION, registry files (Figure D2-4) | Algorithm C (2.5); lifecycle, Figure D2-3 panel 3 | `Trainer`, `Registry` (2.5) |
| C8 | Operator Console (Taha) | No persistent data | Screen flow (2.6), mirrors Figure D2-1 | I1 command grammar and output format (2.6) |
| G1 | Authentication and authorization (Taha) | ROLES file; RUN.operator_id, MODEL_VERSION.promoted_by | Steps (2.8.1) | `Auth.current`, `Auth.require` |
| G2 | Notifications (Taha) | NOTICE, in memory and logged | Steps (2.8.2) | `Notifier.publish`, `subscribe`, `ack` |
| G3 | Configuration (Abhishek) | STATION_CONFIG file; RUN.config_hash | Steps (2.8.3) | `Config.load`, `current`, `reload` |
| G4 | Logging (Abhishek) | LOG_EVENT files; `verdicts.jsonl` (D0) | Steps (2.8.4) | `log.event` |
| G5 | MAVLink link manager (Muslim) | No persistent data; FcTelemetry in memory | Steps (2.8.5) | `FcLink` methods (2.8.5) |

### 2.1 Data model of the D2 components

![Figure D2-4: data model of the D2 components](D2_Data_Model.png)

**Store choices.** Records that must be joined to runs and verdicts (TRAINING_JOB, CALIBRATION_FOLD, the new MODEL_VERSION, RUN, and VERDICT columns) go in the D1 SQLite catalog, for the same reasons as D-10. Model weights stay as files in data store D2, because PyTorch loads them directly and they are large binary blobs. Configuration is TOML that a person edits and reviews in git. Logs are JSON lines, so a crash loses at most the last line and logging never contends with C4's single database writer (RAT-10). Frames, sample blocks, run context, notices, and telemetry are **deliberately not persisted**: they are rebuilt on restart, and everything worth keeping is copied into a catalog row or a log line.

**Constraints added in D2.** TRAINING_JOB.model_version is unique (one job produces at most one model). A partial unique index on MODEL_VERSION(status) WHERE status = 'ACTIVE' allows at most one active model. MODEL_VERSION.registry_index is unique because it identifies the model to the flight controller. **Indexes:** TRAINING_JOB(status), to find a RUNNING job before starting another (EC-C7-4), and MODEL_VERSION(status), read at every start-up. Nothing else is indexed: both tables stay under 100 rows.

### 2.2 C1 Sensor Acquisition Node (ESP32 firmware, owner Taha)

![Figure D2-3: lifecycles of the C1 node, a C2 channel, and a C7 model version](D2_Lifecycles.png)

**Data model: no persistent run data.** NVS (on-chip flash) holds only node configuration: `node_id u8`, `channel_map u8[8]`, `mic_fs_hz u32`, `vib_odr_hz u16`, and per-channel gains. Samples exist only in two DMA buffers per channel until they are framed and sent. A reset loses at most one frame per channel, which C2 sees as a sequence restart.

**Hardware layout (baseline, K-10).** Four MEMS microphones on the two I2S peripherals (stereo left and right select, two microphones per bus), or four analog microphones on ADC1 in continuous DMA mode if TP1A selects analog (K-1). Four three-axis accelerometers, two per I2C bus with address select, in FIFO mode at an output rate of at least 1 kHz (D1 assumption). One node for all eight channels avoids cross-node time sync.

**Behavior** (state machine in Figure D2-3, panel 1). The frame loop, every 10 ms per channel:

1. Read n samples from the channel's DMA buffer (200 samples for a 20 kHz microphone; for vibration, the FIFO contents at the output rate, `axes = 3`).
2. Set `status.clip` if any sample is at ±32767. Set `status.sensor_fault` and send n = 0 if the channel did not deliver. Set `status.overrun` if a buffer was dropped.
3. Stamp `seq` (per channel, +1 per frame, wrapping at 2³²) and `t_us` (node clock at the first sample), compute CRC-16/CCITT, COBS-encode, and write to USB.
4. If no host `PING` has arrived for 2 s, stop streaming and return to IDLE (EC-C1-4).

**Interface.** I6 frames (node to host), Figure D2-4 FRAME v2. Payload: about 160 kB/s of microphone samples plus 24 kB/s of vibration samples plus about 18 kB/s of headers, so about 1.6 Mbit/s. I6c control (host to node), same COBS framing with `magic = 0xC3`:

| Message | Fields | Reply | Errors (in `ACK.err`) |
|------------|----------------------------|----------------------------------|--------------------------|
| `HELLO?` | none | `HELLO{node_id, fw_version, boot_count, channel_status[8], config_defaulted: bool}` | none |
| `START` | `mic_fs_hz u32, vib_odr_hz u16, channels u8 bitmask` | `ACK{cmd, ok, err}` | `ERR_BANDWIDTH` (more than 80 % of link capacity), `ERR_BUSY` (already streaming), `ERR_BAD_CMD` |
| `STOP` | none | `ACK` | `ERR_BAD_CMD` |
| `PING` | `host_t_us u64` (sent every 0.5 s) | `PONG{node_t_us u64}`, used by C2 for clock offset | none |

### 2.3 C2 Stream Ingest (owner Muslim)

**Data model: no persistent data.** In memory: one 2 s ring buffer per channel (mic: 40,000 float32), and `LinkStats{frames_ok, crc_drops, seq_gaps, overruns, bytes}` per run, which C4 copies into SIGNAL_FILE (D1). The clock offset between node and host is estimated from PING / PONG pairs (half the round trip) and applied to `t0_us`.

**Behavior.** A reader thread decodes the stream:

1. Read bytes from the port found by USB VID:PID (G3), split on 0x00, and COBS-decode.
2. Drop and count any frame with a bad magic, an unsupported `ver`, a bad length, or a CRC mismatch (EC-C2-5).
3. Per (node, channel), compare `seq` with the expected value using modular arithmetic. A gap of g frames inserts a gap marker of g × n samples. A jump of more than 1,000 frames, or a new HELLO with a higher `boot_count`, is a node reset, raised as `LINK_LOST` (EC-C1-7, EC-C2-1).
4. Convert to float32 (microphone ÷ 32768; vibration × `scale` g per LSB from G3) and append to the channel's ring buffer.
5. Every 100 ms, hand C4 one `SampleBlock` per channel (I8).

A channel watchdog runs at 10 Hz per channel (Figure D2-3, panel 2). It raises I7 `CHANNEL_LOST` after 500 ms without samples and `FLAT_SIGNAL` after 500 ms below `noise_floor`. When all eight channels drop within 100 ms, it raises one `LINK_LOST` instead of eight events (EC-C2-3).

**Interface.**

| Method | Returns | Errors |
|--------------------------------------------------|------------------|--------------------------------|
| `Ingest.open(cfg: StationConfig) -> LinkInfo{node_id, fw_version, channel_status[8]}` | after a valid HELLO | `PORT_NOT_FOUND`, `NODE_NOT_RESPONDING` (no HELLO in 3 s), `FW_VERSION_UNSUPPORTED` |
| `Ingest.start_stream(channels: set[str]) -> None` | after `ACK ok` | `BANDWIDTH_EXCEEDED`, `NODE_BUSY`, `NODE_NOT_RESPONDING` |
| `Ingest.stop_stream() -> LinkStats` | always (idempotent) | none; a dead node is reported in `LinkStats` |
| `Ingest.health() -> LinkHealth{per_channel: {state: enum {WAITING, LIVE, LOST, FLAT}, ms_since_sample: int, rms: float}, frame_loss_pct: float}` | snapshot, never blocks | none |
| Events out: I7 `ChannelEvent{type, channel, t_ms}`; I8 `SampleBlock` (Figure D2-4) | | |

### 2.4 C3 Test Run Controller (owner Muslim)

![Figure D2-1: C3 run lifecycle state machine with error paths](D2_Run_State_Machine.png)

**Data model: no persistent data of its own.** RUN and SEGMENT rows are written by C4 when C3 calls `begin_run`, `segment_mark`, and `finalize_run` (D1). C3 keeps one `RunContext` in memory (Figure D2-4). If the process dies, the motors stop by command expiry and C4 finalizes the run as ABORTED after 200 s (D1 Part 5.2).

**Behavior.** Figure D2-1 is the authoritative behavior. Condition plan: for each condition k, throttle comes from the CONDITION row imported from E3 (C1 35 %, C2 55 %, C3 75 % held; C4 a linear ramp from 25 % to 85 %, updated every 0.5 s; C5 55 % on all four motors), clamped to `throttle_max_pct` (90 %). `motor_mask` comes from the plan: all four motors, or one at a time (K-2). The watchdog (Figure D2-2, Panel A) runs every 100 ms on the same event loop with abort events first in the priority queue. G5 requests `SYS_STATUS` and `BATTERY_STATUS` at 10 Hz, so "two readings in a row below 14.0 V" takes 200 ms.

**Interface I2 (revised, D-18).**

| Direction | Message | Fields | Notes |
|--------|------------|---------------------------------------------|-----------------------------------|
| C8 → C3 | `StartTest` | `airframe_id: str, mode: enum {PREFLIGHT, DATASET}, physical_run_id: str or null, operator_id: str` | Refused with `BUSY` unless IDLE; `PERMISSION_DENIED` if the role is missing (G1) |
| C8 → C3 | `Confirm` | none | Only in AWAIT_CONFIRM |
| C8 → C3 | `Abort` | `source: enum {KEY, OPERATOR_CMD}, reason: str` | Highest priority; ignored with a message once the run is complete (EC-C3-3) |
| C8 → C3 | `ReviewDecision` | `run_id: str, accept: bool, note: str` | DATASET QC review (UC-02 steps 5 and 6) |
| C3 → C8 | `Status` | `state: enum (Figure D2-1), condition: C1..C5 or null, elapsed_s: float, battery_v: float, message: str` | 2 Hz while a run is active |
| C3 → C8 | `Outcome` | `run_id: str, kind: enum {VERDICT, INCOMPLETE, NOT_DELIVERED, DATASET_SUMMARY}, verdict: VerdictRecord or null, reason: {code: str, message: str} or null, summary: RunSummary or null` | Exactly one per run |

**Reason codes carried in `Outcome.reason`:** `SELF_CHECK_FAILED.<check>` (MODEL_NOT_READY, LOW_BATTERY_REST, CHANNEL_MISSING, FC_NOT_CONNECTED, FC_ARMED, TRAINING_IN_PROGRESS, RUN_REFUSED), `CONFIRM_TIMEOUT`, `ABORTED_BY_OPERATOR`, `ESTOP_OR_POWER_LOSS`, `CHANNEL_LOST`, `FLAT_SIGNAL`, `LINK_LOST`, `FC_LINK_LOST`, `LOW_BATTERY`, `MOTOR_CMD_REJECTED`, `STORAGE_WRITE_FAILED`, `RUN_DEADLINE`, `RUN_NOT_OK`, plus C6's TEST_INCOMPLETE codes (D1 Part 5.4).

### 2.5 C7 Model Trainer (owner Abhishek)

**Data model.** Figure D2-4: TRAINING_JOB, CALIBRATION_FOLD, the MODEL_VERSION additions, and the registry files in data store D2. `threshold.json` (I16) gains `calib: {method: "LORO", folds: int, n_windows: int, percentile: 95, fold_e95: float[]}`. Model lifecycle: Figure D2-3, panel 3.

**Algorithm C: train and calibrate the healthy-only model.**

1. *Lock and verify.* Take `models/.train.lock` (else `REGISTRY_LOCKED`). Read the manifest from C4 (I15). Recompute its SHA-256 and compare with C4's. Re-check every row: split Train, class healthy, motor in MH1 to MH3, propeller in PH1 to PH3 (else `LEAKAGE_DETECTED`, naming the row). Re-hash every file (else `CHECKSUM_MISMATCH`).
2. *Sufficiency.* Group recordings into joint entries (one location, one round, all five conditions; D-06). Require at least 3 rounds and 20 complete joint entries (else `INSUFFICIENT_DATA`). The plan gives 5 rounds and 30 entries.
3. *Features.* Run C5's window cutting and features (D1 Algorithm A steps 2 and 3) with the same `feature_config`, giving 8 sub-windows × 3 windows × 5 conditions per joint entry (3,600 sub-windows for 30 entries).
4. *Leave-one-round-out folds.* For each held-out round r: train the autoencoder on the other rounds (Adam, learning rate 1e-3, batch 64, early stopping with patience 10 on 10 % of training entries held out by entry, up to 100 epochs, fixed seed), then compute E(L, c, w) for every window of round r. Store a CALIBRATION_FOLD row.
5. *Calibrate.* `cond_median[c]` = median of the out-of-fold E for condition c. Compute J and S exactly as Algorithm A steps 5 and 6. `e95` = 95th percentile (linear interpolation) of the out-of-fold J. If the largest per-fold 95th percentile is more than twice the smallest, set `needs_review` (EC-C7-2).
6. *Final model.* Train on all rounds with the same settings for the median best epoch of the folds. A NaN loss, or no decrease in 10 epochs, retries once with learning rate ÷ 10 and a new seed, then fails `NOT_CONVERGED`.
7. *Write atomically.* Write all files to `models/<ver>.tmp/`, fsync, rename to `models/<ver>/`, and insert MODEL_VERSION with status CANDIDATE. Release the lock.
8. *Evaluate* (separate call). Score every DATASET run in the Test split with C6 (`deliver_to_fc = false`) and compute the healthy false-alarm rate and detection rate by fault type. The gate is AC-01.3 (false alarms ≤ 10 %, detection ≥ 90 %): pass is VALIDATED, fail is REJECTED.
9. *Promote* (separate call, maintainer role). VALIDATED, or RETIRED for a rollback, becomes ACTIVE. The previous ACTIVE becomes RETIRED, and `registry.json` is swapped by atomic rename. C6 loads the new model at its next start-up or on `reload` while IDLE.

*Complexity.* 6 trainings × up to 100 epochs × 3,600 sub-windows × about 21.6 million multiply-adds (forward and backward) is at most about 47 TFLOP. That is an estimate of under 15 minutes on the laptop CPU, to be measured in Week 12. At 100 times the data it grows linearly to hours, and the job then moves to the lab workstation with no design change.

**Interface.**

| Method | Returns | Errors |
|----------------------------------------------------|--------------|----------------------------------|
| `Trainer.train(manifest_path: str, seed: int = 0, max_epochs: int = 100) -> TrainResult{job_id, model_version, e95, cond_median[5], oof_false_alarm_pct, needs_review, status}` | after step 7 | `REGISTRY_LOCKED`, `MANIFEST_INVALID`, `LEAKAGE_DETECTED`, `CHECKSUM_MISMATCH`, `INSUFFICIENT_DATA`, `NOT_CONVERGED`, `STORAGE_WRITE_FAILED`, `PERMISSION_DENIED` (needs researcher) |
| `Trainer.evaluate(model_version: str) -> EvalReport{fa_pct, recall_pct: {motor_fault, prop_fault}, n_runs, status}` | after step 8 | `MODEL_NOT_FOUND`, `NO_TEST_RUNS` |
| `Registry.promote(model_version: str, override_review: bool = False) -> RegistryEntry` | after step 9 | `PERMISSION_DENIED` (needs maintainer), `PROMOTION_GATE_FAILED`, `CALIBRATION_UNSTABLE` (needs_review and no override), `REGISTRY_LOCKED` |
| `Registry.active() -> ModelRef{model_version, registry_index, path}` | read-only | `NO_ACTIVE_MODEL` (C6 reports MODEL_NOT_READY) |

### 2.6 C8 Operator Console (owner Taha)

**Data model: no persistent data.** C8 reads verdict history through C6 `latest_verdict` and writes only through G4.

**Behavior.** The screen follows C3's states (Figure D2-1): HOME, CHECKING, READY (confirm prompt), RUNNING (one progress line per condition), SCORING, then RESULT or INCOMPLETE. DATASET mode adds PLAN (shows the planned hardware per location; the researcher answers `y` or `n` per location) and QC_REVIEW (accept or reject). While motors spin, **any keypress sends `Abort`** (read without Enter through `msvcrt` on Windows). Closing the window sends `Abort` from the console-close handler, and the motors stop by command expiry regardless (EC-C8-2). The result banner never relies on color (US-05, AC-01.6):

```
==================================================================
  FAULT DETECTED: L2
  Do not fly. Inspect the motor and propeller at L2.
  Scores (S, pass if <= 1.00):  L1 0.74   L2 1.42 *FLAGGED*   L3 0.85   L4 0.92
  Flight controller: verdict DELIVERED at 13:34:13
==================================================================
```

**Interface I1 (command grammar).** Each output line is `HH:MM:SS  <STATE, padded to 12>  <message>`.

| Command | Role (G1) | Effect | Errors shown as `ERROR <code>: <words>` |
|------------------|----------|--------------------------------|----------------------------------------|
| `test <airframe_id>` | operator | StartTest PREFLIGHT | `UNKNOWN_AIRFRAME`, `MODEL_NOT_READY`, `BUSY`, `PERMISSION_DENIED` |
| `confirm` | operator | Confirm | `NOT_EXPECTED` |
| `abort`, or any key while spinning | anyone | Abort | none |
| `record <physical_run_id>` | researcher | StartTest DATASET | `PLAN_ROW_MISSING`, `PERMISSION_DENIED` |
| `accept`, or `reject <reason>` | researcher | ReviewDecision | `NOT_EXPECTED` |
| `status [airframe_id]` | anyone | Shows latest_verdict: cleared or not, and why | `UNKNOWN_AIRFRAME` |
| `ack`, `resend` | operator | Acknowledge an ALERT; retry I14 delivery (Figure D2-1) | `NOTHING_TO_ACK`, `VERDICT_EXPIRED` |
| `help`, `quit` | anyone | Help text; exit (refused while a run is active) | `BUSY` |

### 2.7 C6 completion: delivering the verdict to the flight controller (I14)

D1 defined how C6 computes and stores a verdict. D2 defines how it reaches E1 (Figure D2-2, Panel B). C6 writes five PX4 parameters through G5:

| Parameter (INT32) | Meaning |
|----------------------|------------------------------------------------------------------------------|
| `ASN_VERDICT` | 0 none or revoked, 1 SAFE, 2 FAULT. Set to 0 by C3 on entry to SELF_CHECK, and by the PX4 module at every boot |
| `ASN_V_UPMS` | Flight controller `time_boot_ms` when the verdict was written (from `SYSTEM_TIME`) |
| `ASN_V_UNIX` | Laptop Unix time, for the record only (the bench flight controller has no reliable clock) |
| `ASN_MODEL_IDX` | MODEL_VERSION.registry_index (replaces D0's `model_version: u16`) |
| `ASN_RUN_HASH` | 31 bits of SHA-256(run_id), so the echo proves which run is stored |

**Sequence.** C6 writes the four data parameters, then `ASN_VERDICT` last. It reads all five back within 2 s and retries up to 3 times, 2 s apart, before reporting NOT DELIVERED. VERDICT.fc_status and fc_attempts record the outcome. **Arming check (E1, K-3):** a small PX4 module refuses to arm unless `ASN_VERDICT = 1` and `time_boot_ms − ASN_V_UPMS ≤ 900,000`. **Fallback if the spike fails:** C6 still writes nothing it cannot verify, VERDICT.fc_status = NOT_REQUESTED, and the console prints "Flight controller does not enforce this verdict: tag the drone out if FAULT". US-04 is then partially met, and Part 4 says so.

### 2.8 Glue components

#### 2.8.1 G1 Authentication and authorization (owner Taha)

*Data model:* the ROLES file (Figure D2-4); RUN.operator_id and MODEL_VERSION.promoted_by record who acted. *Behavior:* (1) At start-up, the user ID is the logged-in Windows account (`getpass.getuser()`); the laptop's university sign-in and disk encryption are the authentication factor, and the station opens no network port, so there is no remote user to authenticate. (2) Look up roles in `roles.toml`. A user who is not listed gets read-only access (`status`, `help`), and accounts in `shared_accounts` get operator only. (3) Every command calls `Auth.require(permission)` before acting. Permissions: operator can test, confirm, ack, and resend; researcher adds record, accept or reject, and train; maintainer adds promote, reload, and airframe registration. (4) The principal is frozen for the session and copied onto RUN at StartTest. *Interface:* `Auth.current() -> Principal{user_id: str, roles: set[str]}`; `Auth.require(perm: str) -> None`, which raises `PERMISSION_DENIED{perm, user_id}`. MAVLink 2 message signing is not enabled on the wired USB link; we revisit this when the link becomes radio in Spring.

#### 2.8.2 G2 Notifications (owner Taha)

*Data model:* NOTICE, held in memory; every notice is also written as a LOG_EVENT. *Behavior:* (1) `publish` stamps the notice and fans it out to subscribers in order: G4 (log) first, then C8 (screen). (2) The same code and run within 5 s are merged into one notice, with `repeat_count` increased. (3) An ALERT with `requires_ack` (VERDICT_NOT_DELIVERED, MOTOR_STOP_UNCONFIRMED, LOG_WRITE_FAILED, CHECKSUM_MISMATCH) is re-shown every 10 s until someone types `ack`, and C8 refuses a new `test` until then. (4) There is no e-mail, SMS, or push channel by design, because the station opens no network connection (security constraint). *Interface:* `Notifier.publish(n: Notice) -> None` (never raises; a failing subscriber is isolated and the notice goes to stderr); `Notifier.subscribe(fn, min_severity)`; `Notifier.ack(code, run_id) -> None`, which raises `NOTHING_TO_ACK`.

#### 2.8.3 G3 Configuration (owner Abhishek)

*Data model:* STATION_CONFIG and ROLES files (Figure D2-4), plus `feature_config.json` (D1, hashed as `feature_config_hash`). Throttle profiles are deliberately **not** here: the CONDITION rows imported from E3 are their single source. *Behavior:* (1) At start-up, load the TOML files and validate them with a pydantic `StationConfig`: types, each limit inside its hard range (so configuration can never relax a safety requirement below its acceptance criterion), and cross-field rules (load minimum below rest minimum; command expiry ≤ the 2 s stop budget; exactly one microphone per location). (2) Compute `config_hash` = SHA-256 of the canonical JSON of both files. (3) Freeze the configuration as an immutable object; `reload` is accepted only in IDLE by a maintainer. (4) An invalid configuration starts the console in read-only mode, with an ALERT naming the field. *Interface:* `Config.load(dir: str) -> StationConfig`, which raises `CONFIG_MISSING{file}` or `CONFIG_INVALID{field, value, rule}`; `Config.current() -> StationConfig`; `Config.reload() -> StationConfig`, which raises `BUSY` or `PERMISSION_DENIED`.

#### 2.8.4 G4 Logging (owner Abhishek)

*Data model:* LOG_EVENT in daily files, plus `verdicts.jsonl` (D0), the append-only verdict audit log kept for the whole project (Part 107 evidence, 14 CFR 107.15). *Behavior:* (1) Components call `log.event`; a Python `QueueHandler` hands the record to a writer thread, so logging never blocks the C3 watchdog. (2) The queue is bounded at 10,000 records; when it is full, DEBUG and INFO are dropped first and counted. ALERT records and verdict lines are written synchronously with fsync. (3) Identical events repeating faster than once a second are collapsed into one record with `count`. (4) Files rotate daily or at 100 MB and are kept 180 days. Logs never contain audio samples (privacy). *Interface:* `log.event(component: str, event: str, level: str = "INFO", run_id: str = None, code: str = None, **data) -> None`. It never raises; on a write failure it falls back to stderr and publishes `LOG_WRITE_FAILED`.

#### 2.8.5 G5 MAVLink link manager, FcLink (owner Muslim)

*Data model: no persistent data;* an FcTelemetry snapshot in memory (Figure D2-4). *Behavior:* (1) One thread owns the pymavlink connection on the flight controller's USB port, found by VID:PID. (2) Outbound messages wait in a priority queue: P0 `stop_all`, P1 `motor_test`, P2 parameter set and get (I14), P3 everything else. A P0 item is sent before anything queued. (3) Every incoming message updates the snapshot. On connect it requests `SYS_STATUS`, `BATTERY_STATUS`, and `ESC_STATUS` at 10 Hz and `SYSTEM_TIME` at 1 Hz. (4) After a serial error it reopens the port every 1 s; while it is disconnected, `heartbeat_age_ms` keeps growing, and C3 aborts. *Interface:*

| Method | Returns | Errors |
|---------------------------------------------|---------------|----------------------------------------|
| `FcLink.motor_test(mask: set[int], throttle_pct: float, timeout_s: float = 1.5) -> Ack` | `COMMAND_ACK` result | `INVALID_ARGUMENT` (motor outside 1..4, throttle outside 0..throttle_max), `FC_ARMED`, `FC_NOT_CONNECTED`, `FC_COMMAND_REJECTED{result}`, `FC_TIMEOUT` |
| `FcLink.stop_all() -> None` | immediately | never raises; failures are logged and visible in telemetry |
| `FcLink.telemetry() -> FcTelemetry` | snapshot | none |
| `FcLink.set_params(values: dict[str, int]) -> None`; `FcLink.get_params(names: list[str]) -> dict[str, int]` | after `PARAM_VALUE` replies | `FC_NOT_CONNECTED`, `FC_TIMEOUT`, `PARAM_UNKNOWN` (custom PX4 module missing, K-3) |

### 2.9 D0 interfaces revisited

| Interface | Problem found in the audit | Revision (decision) |
|---------------|---------------------------------------------|----------------------------------------|
| I2 C8 ⇄ C3 | `Status(ABORTED)` carried outcomes; no operator identity | Separate `Outcome`; `operator_id` added (D-18) |
| I3 C3 ⇄ E1 | MAVLink fields (`throttle_type`, `motor_count`, `COMMAND_LONG`) leaked into C3; a 3 s expiry missed the 2 s budget on a host crash; C3 and C6 would both write the port | Hidden behind G5 `motor_test(mask, throttle_pct)`; 1.5 s expiry; one owner (D-14) |
| I6 C1 → C2 | No version or node ID; `channel` tied to wiring; 2 Mbaud too slow for 8 channels | Frame v2 and a G3 channel map (D-15) |
| I8 C2 → C4 | `location` leaked test-plan knowledge into ingest | Removed; C4 maps it (D-16) |
| I9 C3 ⇄ C4 | `RunEvent` had 11 fields mixing commands and telemetry | `begin_run`, `segment_mark`, and `finalize_run` (D1 D-13 and D-16) |
| I14 C6 → E1 | `model_version: u16` cannot hold the version string; wall-clock age is unreliable on a bench | `ASN_*` parameters with a registry index and uptime age (D-17) |
| I1, I4, I5, I7, I10 to I13, I15, I16 | Audited: no change needed | I12 shapes fixed in D1 (D-11); I16 gains the `calib` block (Algorithm C) |

## 3. Edge Cases and Error Handling

![Figure D2-2: riskiest flows with decisions and failure outcomes](D2_Error_Paths.png)

**Categories:** **B** boundary values; **T** timing and concurrency; **I** bad or missing input; **X** external dependencies. **Decision types:** Retry, Degrade, Fall back, Surface error. "Recoverable" means the station returns to a usable state without a code change (a re-test may still be needed). Rows marked "D1" restate a D1 decision with a stable ID so later parts can cite it.

| ID | Comp. | Cat. | Edge case | Design decision | Handler | Recoverable? |
|-------|----|---|-------------------------|----------------------------------|---------------|----------|
| EC-C1-1 | C1 | B | Configured rates need more than the link carries (8 channels ≈ 1.6 Mbit/s against about 1.6 Mbit/s usable on a 2 Mbaud UART) | **Surface error:** START refused with `ERR_BANDWIDTH` above 80 % of link capacity; G3 requires native USB or ≥ 3 Mbaud | C1 `cmd_start`; C2 `start_stream` | Yes, after a configuration change |
| EC-C1-2 | C1 | B | A sample reaches full scale (±32767) | **Degrade:** sample kept, `status.clip` set; C4 rejects the recording if more than 1.0 % is clipped (AC-02.3) | C1 frame builder → C4 QC | Yes (re-record after a gain fix) |
| EC-C1-3 | C1 | T | DMA buffer overrun because USB is not drained (host busy) | **Degrade:** oldest frame dropped, `status.overrun` set, `seq` still advances so C2 records the gap; more than 1 % lost marks the run DEGRADED | C1 DMA callback → C2 | Yes |
| EC-C1-4 | C1 | T | Host stops sending PING for 2 s (laptop crash, cable pulled) | **Fall back:** stop streaming and return to IDLE; HELLO beacons continue. Motors are covered separately by command expiry (EC-G5-3) | C1 host watchdog | Yes, automatic on reconnect |
| EC-C1-5 | C1 | I | Malformed or unknown host command, or START while streaming | **Surface error:** `ACK{ok = false, ERR_BAD_CMD or ERR_BUSY}`; state unchanged | C1 command parser | Yes |
| EC-C1-6 | C1 | X | An accelerometer or microphone stops answering, at boot or mid-run | **Degrade:** that channel sends `status.sensor_fault` with n = 0; others continue; C2 raises CHANNEL_LOST and C3 aborts a spinning run; SELF_CHECK refuses the next test | C1 driver → C2 watchdog → C3 | Yes, after reseating the sensor |
| EC-C1-7 | C1 | X | ESP32 brown-out or watchdog reset mid-run (USB power dip from motor noise) | **Surface error:** HELLO with a higher `boot_count`, `seq` restarts; C2 raises LINK_LOST; C3 aborts; never stitched into the old run | C2 `on_hello` → C3 | Yes (re-test) |
| EC-C2-1 | C2 | B | `seq` wraps at 2³², or jumps by more than 1,000 frames | **Degrade:** modular difference for normal gaps; a jump over 1,000 is treated as a reset (EC-C1-7) | C2 decoder step 3 | Yes |
| EC-C2-2 | C2 | B | Frame loss exactly 1.0 % | **Degrade:** passes at ≤ 1.0 %; above 1.0 % the run is marked DEGRADED and C6 refuses to score it | C2 LinkStats → C4 | Yes (re-test) |
| EC-C2-3 | C2 | T | All 8 channels go silent together (USB stall), which would raise 8 events | **Surface error:** one LINK_LOST instead of 8 CHANNEL_LOST events; timers use the host monotonic clock | C2 watchdog → C3 | Yes (re-test) |
| EC-C2-4 | C2 | T | C4 consumes too slowly and the 2 s ring buffer fills | **Degrade:** oldest samples overwritten and counted as an overrun; the run is marked DEGRADED (I8 rule); C6 refuses it | C2 ring → C4 | Yes (re-test) |
| EC-C2-5 | C2 | I | CRC mismatch, bad magic, COBS error, or unsupported `ver` | **Degrade:** frame dropped and counted; an unsupported version in HELLO is **Surface error** `FW_VERSION_UNSUPPORTED` at `open()` | C2 decoder step 2 | Yes |
| EC-C2-6 | C2 | I | Flat signal: microphone unplugged but the node still sends DC or zeros | **Surface error:** FLAT_SIGNAL after 500 ms below `noise_floor`, naming the channel (AC-01.4) | C2 watchdog → C3 | Yes, after reseating |
| EC-C2-7 | C2 | X | Serial port disappears, or Windows renumbers the COM port | **Retry:** reopen by USB VID:PID every 1 s for 10 s, then `PORT_NOT_FOUND`; a run in progress has already been aborted by LINK_LOST | C2 `open` | Yes |
| EC-C3-1 | C3 | B | Battery exactly at a limit: 15.2 V at rest, 14.0 V under load | **Surface error:** 15.2 V passes (≥); 15.19 V fails `LOW_BATTERY_REST`. Under load, abort only on **two readings in a row** below 14.0 V (200 ms at 10 Hz); exactly 14.0 V passes | C3 SELF_CHECK, watchdog | Yes (charge the pack) |
| EC-C3-2 | C3 | B | A CONDITION row asks for throttle above `throttle_max_pct`, or a ramp leaves 0 to 100 % | **Surface error:** run refused at `begin_run` with `INVALID_CONDITION_PROFILE`; G5 also clamps as a second guard | C3 plan load; G5 | Yes (fix the workbook) |
| EC-C3-3 | C3 | T | ABORT arrives at the same moment the last condition ends | **Surface error:** one event loop; ABORT wins if it arrives before `finalize_run(STOP)` commits; after the commit it is ignored with "run already complete" | C3 event loop | Yes |
| EC-C3-4 | C3 | T | Two abort causes at once (channel lost and low battery) | **Surface error:** the first trigger enters ABORTING; later causes are appended to `abort_reasons` and all are shown; `stop_all` is idempotent | C3 ABORTING | Yes |
| EC-C3-5 | C3 | T | Run hangs (a stalled call) past 200 s | **Surface error:** `RUN_DEADLINE` abort; C4 also finalizes the run itself at 200 s | C3 watchdog; C4 timer | Yes |
| EC-C3-6 | C3 | I | StartTest while a run is active | **Surface error:** `BUSY`; the active run is unaffected | C3 IDLE guard | Yes |
| EC-C3-7 | C3 | I | CONFIRM never arrives | **Surface error:** after 60 s, `CONFIRM_TIMEOUT`; run finalized as ABORTED; motors never spun | C3 AWAIT_CONFIRM timer | Yes |
| EC-C3-8 | C3 | X | Flight controller rejects the motor test (armed, motor test disabled, safety switch) | **Surface error:** `MOTOR_CMD_REJECTED` naming the MAVLink result; SELF_CHECK checks the armed state first (`FC_ARMED`) | C3 via G5 | Yes, after fixing the FC setting |
| EC-C3-9 | C3 | X | No HEARTBEAT for 1.5 s while spinning | **Fall back:** `stop_all` attempted; the motors stop by command expiry within 1.5 s anyway; `FC_LINK_LOST` | C3 watchdog; E1 expiry | Yes (re-test) |
| EC-C3-10 | C3 | X | Physical E-stop pressed (ESC power cut) | **Surface error:** commanded throttle above 0 while rpm is 0 or pack voltage collapses → `ESTOP_OR_POWER_LOSS`; never retried automatically | C3 watchdog | Yes, by the operator |
| EC-C4-1 | C4 | B | Clipping or gaps exactly 1.0 % (D1) | **Surface error:** passes at exactly 1.0 %; above 1.0 % the recording is REJECTED and the plan row returns to Not Recorded (AC-02.3) | C4 Algorithm B step 2 | Yes |
| EC-C4-2 | C4 | T | Manifest export (C7) while a run is being recorded | **Degrade:** SQLite in WAL mode; the export reads one committed snapshot and never sees half-written recordings | C4 `export_train_manifest` | Yes |
| EC-C4-3 | C4 | I | Test-only part at a Train location, unknown part, or missing plan row (D1) | **Surface error:** `LEAKAGE_TEST_ONLY_PART`, `UNKNOWN_PART`, `PLAN_ROW_MISSING`; nothing written, motors do not spin (AC-02.2) | C4 Algorithm B step 1; trigger `trg_no_leak` | Yes |
| EC-C4-4 | C4 | I | A file changes on disk after admission (D1) | **Surface error:** `CHECKSUM_MISMATCH` on export, naming the file | C4 export | Yes, after re-admission |
| EC-C4-5 | C4 | X | Disk full or a write fails mid-run | **Surface error:** `STORAGE_WRITE_FAILED`, run ABORTED, partial files moved to `rejected/`; `begin_run` refuses below 2 GB (`STORAGE_LOW`) | C4 `finalize_run`, `begin_run` | Yes, after archiving |
| EC-C4-6 | C4 | X | The workbook (E3) is open in Excel (file locked) or edited mid-session | **Retry:** import reads a copy at session start; a lock fails `PLAN_IMPORT_FAILED` and is retried by the researcher; edits take effect only on an explicit re-import in IDLE | C4 import (I10) | Yes |
| EC-C5-1 | C5 | B | A condition exactly 27.0 s long (D1) | **Surface error:** accepted at exactly 27.0 s; 26.99 s is `CONDITION_TOO_SHORT`. Windows are cut by sample index, never by float seconds | C5 Algorithm A steps 1 and 2 | Yes (re-test) |
| EC-C5-2 | C5 | I | Missing condition or location file (D1) | **Surface error:** TEST INCOMPLETE `FEATURE_MISSING_CONDITION` or `FEATURE_MISSING_FILE`; never scores 4 of 5 conditions | C5 step 1 | Yes (re-test) |
| EC-C5-3 | C5 | I | Silent window (RMS below the noise floor) (D1) | **Surface error:** TEST INCOMPLETE `CHANNEL_SILENT`, naming the channel | C5 step 1 | Yes |
| EC-C5-4 | C5 | T | First call to librosa or numba compiles code for several seconds and eats into the 10 s scoring budget | **Fall back:** warm-up on a bundled 1 s fixture at start-up; the station reports READY only after warm-up | C5 `warm_up()` at start-up | Yes |
| EC-C5-5 | C5 | X | A library upgrade changes the mel computation | **Surface error:** `feature_config_hash` includes the librosa and SciPy versions, so C6 reports `MODEL_MISMATCH`; versions are pinned in `requirements.lock` | C5 hash; C6 load | Yes (retrain or pin) |
| EC-C6-1 | C6 | B | S exactly 1.0; exactly one window over; all four locations flagged (D1) | **Surface error:** 1.0 is not over (strict >); one window is not flagged; four flags give FAULT with `ALL_LOCATIONS_FLAGGED` | C6 Algorithm A steps 7 and 8 | Yes |
| EC-C6-2 | C6 | B | Verdict age exactly 900 s; FC uptime above 2³¹ − 1 ms (24.8 days) | **Surface error:** cleared at age ≤ 900 s ("older than 15 min" refuses, US-04). **Surface error** `FC_UPTIME_OVERFLOW` before delivery: reboot the FC | C6 `latest_verdict`; I14 delivery | Yes |
| EC-C6-3 | C6 | T | Scoring exceeds `timeout_s` (D1) | **Surface error:** `SCORING_TIMEOUT`; nothing is sent to the FC, which stays revoked | C6 `score_run` | Yes (re-test) |
| EC-C6-4 | C6 | T | `score_run` repeated for the same run and model (C3 retry after a timeout) | **Fall back:** returns the stored verdict (unique on run and model); no second FC write | C6; VERDICT [UQ1] | Yes |
| EC-C6-5 | C6 | I | NaN, infinity, or wrong tensor shape (D1) | **Surface error:** TEST INCOMPLETE `FEATURE_INVALID` | C6 step 4 | Yes |
| EC-C6-6 | C6 | X | FC echo missing or wrong within 2 s | **Retry** 3 times, 2 s apart; then NOT DELIVERED ALERT, `ASN_VERDICT = 0` best-effort; `resend` allowed while the verdict is under 15 min old (Figure D2-2 B) | C6 delivery via G5 | Yes |
| EC-C6-7 | C6 | X | FC reboots between delivery and arming | **Fall back:** the PX4 module zeroes `ASN_VERDICT` at boot, so the airframe is not cleared and the operator re-tests | E1 module (K-3) | Yes (re-test) |
| EC-C6-8 | C6 | X | Model files missing or corrupt at start-up (D1) | **Surface error:** `MODEL_NOT_READY`; C8 blocks `test` | C6 load; C8 | Yes, after promote or rollback |
| EC-C7-1 | C7 | B | Fewer than 3 rounds or 20 joint entries; exactly 3 rounds | **Surface error:** `INSUFFICIENT_DATA` below the minimum; 3 rounds runs 3 folds and records `calib_folds = 3` | C7 Algorithm C step 2 | Yes, after recording more rounds |
| EC-C7-2 | C7 | B | E95 rests on the top 4 or 5 of about 90 values; fold spread above 2× | **Degrade:** candidate saved with `needs_review`; promotion requires `override_review` by a maintainer, logged | C7 step 5; `Registry.promote` | Yes |
| EC-C7-3 | C7 | T | Training is started while a pre-flight test runs (CPU contention could break the 10 s budget) | **Surface error:** the lock file makes SELF_CHECK fail with `TRAINING_IN_PROGRESS`; training is run between test sessions | C3 SELF_CHECK; C7 lock | Yes |
| EC-C7-4 | C7 | T | Two training jobs, or promote during training | **Surface error:** `REGISTRY_LOCKED` for the second caller | C7 lock | Yes |
| EC-C7-5 | C7 | I | Manifest row breaks the leakage rule, or a file hash differs | **Surface error:** `LEAKAGE_DETECTED` or `CHECKSUM_MISMATCH` naming the row; nothing trained (second guard, I15) | C7 step 1 | Yes, after fixing data |
| EC-C7-6 | C7 | I | Loss becomes NaN, or does not decrease | **Retry** once with learning rate ÷ 10 and a new seed; then **Surface error** `NOT_CONVERGED`, job FAILED | C7 step 6 | Yes |
| EC-C7-7 | C7 | X | Disk full or crash while writing model files | **Fall back:** write to `.tmp` then rename; partial folders are deleted at the next start; ACTIVE never points at a partial model | C7 step 7; `Registry` | Yes |
| EC-C7-8 | C7 | X | Candidate fails the AC-01.3 gate on the Test split | **Surface error:** `PROMOTION_GATE_FAILED`, status REJECTED; ACTIVE unchanged | C7 `evaluate` | Yes |
| EC-C8-1 | C8 | B | Airframe ID empty, longer than 40 characters, or lowercase | **Surface error:** normalized to upper case and checked against the regex and the registered list; otherwise re-prompt with the reason | C8 parser | Yes |
| EC-C8-2 | C8 | T | Console window closed, or the process killed, while motors spin | **Fall back:** the close handler sends `Abort`; even with no handler, motors stop by 1.5 s command expiry and C4 finalizes the run as ABORTED | C8 close handler; G5; C4 | Yes |
| EC-C8-3 | C8 | T | Keypress during SCORING (not spinning) | **Degrade:** ignored with the hint "scoring, abort not needed"; abort-by-key is active only while motors may spin | C8 RUNNING screen | Yes |
| EC-C8-4 | C8 | I | Unknown command, or a command not valid in the current screen | **Surface error:** `ERROR UNKNOWN_COMMAND` or `NOT_EXPECTED` plus a one-line help | C8 parser | Yes |
| EC-C8-5 | C8 | X | Terminal without color, screen reader, or grayscale print | **Fall back:** meaning is in words and `*FLAGGED*` markers; color is only added on top (AC-01.6) | C8 renderer | Yes |
| EC-C8-6 | C8 | X | C3 does not answer StartTest (thread crashed) | **Surface error:** after 5 s without a Status, "TEST INCOMPLETE: controller not responding"; logged; restart prompted; nothing commanded | C8 | Yes, after restart |
| EC-G1-1 | G1 | B | User has no entry in `roles.toml` | **Degrade:** read-only access (status, help) | G1 `current` | Yes |
| EC-G1-2 | G1 | T | `roles.toml` edited while the station runs | **Fall back:** roles loaded at start-up stay in force until `reload` in IDLE; RUN keeps the principal from its start | G1 / G3 | Yes |
| EC-G1-3 | G1 | I | `roles.toml` malformed, a duplicate user, or an unknown role name | **Surface error:** `CONFIG_INVALID`; console starts read-only (fail closed) with an ALERT | G3 load | Yes |
| EC-G1-4 | G1 | X | Shared lab account, or the account name cannot be read | **Degrade:** operator role only; DATASET, train, and promote need a named account | G1 `current` | Yes |
| EC-G1-5 | G1 | I | Researcher tries `promote` | **Surface error:** `PERMISSION_DENIED{perm: promote}`; logged | G1 `require` | Yes |
| EC-G2-1 | G2 | B | Burst of identical notices (a flapping channel) | **Degrade:** merged within 5 s, shown once with a count | G2 `publish` | Yes |
| EC-G2-2 | G2 | T | ALERT left unacknowledged | **Surface error:** re-shown every 10 s; C8 refuses a new `test` until `ack` | G2; C8 | Yes |
| EC-G2-3 | G2 | I | Notice with an unknown code or empty text | **Degrade:** text generated from the code, logged as WARN; never dropped | G2 `publish` | Yes |
| EC-G2-4 | G2 | X | A subscriber (C8 screen) raises | **Fall back:** subscriber isolated; notice goes to stderr and the log; other subscribers still run | G2 `publish` | Yes |
| EC-G3-1 | G3 | B | A safety limit outside its hard range (14.0 V set to 12.0 V; expiry 3 s) | **Surface error:** `CONFIG_INVALID{field, rule}`; station never reaches READY | G3 `load` | Yes, after fixing the file |
| EC-G3-2 | G3 | T | Configuration file edited during a run | **Fall back:** the configuration frozen at start-up stays in force; RUN.config_hash records what was used | G3 | Yes |
| EC-G3-3 | G3 | I | Missing file or key, wrong type, or two microphones mapped to L2 | **Surface error:** `CONFIG_MISSING` or `CONFIG_INVALID`; safety keys never get silent defaults | G3 `load` | Yes |
| EC-G3-4 | G3 | X | The configured USB device is not present | **Fall back:** search by VID:PID; if still absent, SELF_CHECK fails `FC_NOT_CONNECTED` or `CHANNEL_MISSING` | G3; C2 / G5 open | Yes |
| EC-G4-1 | G4 | B | A run crosses midnight UTC, or a file reaches 100 MB | **Degrade:** files rotate by event date or size; a run's events are joined across files by `run_id` | G4 writer | Yes |
| EC-G4-2 | G4 | T | Log flood (CRC errors at 800 per second) | **Degrade:** repeats collapsed to 1 per second with a count; bounded queue drops DEBUG and INFO first; the watchdog never blocks | G4 queue | Yes |
| EC-G4-3 | G4 | I | A value that cannot be serialized (NumPy types, exceptions) | **Degrade:** converted by the encoder; a failing field is replaced by its text form; `log.event` never raises | G4 encoder | Yes |
| EC-G4-4 | G4 | X | Disk full or log folder not writable | **Fall back:** stderr plus ALERT `LOG_WRITE_FAILED`; if `verdicts.jsonl` fails, the verdict is still in the catalog and marked "audit log not written"; SELF_CHECK's disk check blocks the next test | G4; G2; C3 | Yes |
| EC-G5-1 | G5 | B | Throttle below 0 or above `throttle_max_pct`; motor index outside 1..4 | **Surface error:** `INVALID_ARGUMENT`; nothing sent | G5 `motor_test` | Yes |
| EC-G5-2 | G5 | T | C3's `stop_all` and C6's parameter writes contend for one serial port | **Degrade:** one owner thread; P0 `stop_all` goes ahead of everything queued; the parameter write waits and resumes after | G5 priority queue | Yes |
| EC-G5-3 | G5 | T | Laptop hangs or crashes while motors spin | **Fall back:** every motor command expires 1.5 s after it is sent and is resent every 0.5 s, so the motors stop within 1.5 s with no host (K-4) | E1 command expiry | Yes |
| EC-G5-4 | G5 | I | `COMMAND_ACK` is TEMPORARILY_REJECTED, DENIED, UNSUPPORTED, or FAILED | **Retry** once after 200 ms for TEMPORARILY_REJECTED; otherwise **Surface error** `FC_COMMAND_REJECTED{result}` | G5 | Yes |
| EC-G5-5 | G5 | X | Flight controller is armed when a motor test is requested | **Surface error:** `FC_ARMED`; never sends a motor test to an armed vehicle | G5 `motor_test` | Yes |
| EC-G5-6 | G5 | X | Serial disconnect, or custom `ASN_*` parameters missing (stock firmware) | **Retry:** reopen every 1 s; missing parameters are **Surface error** `PARAM_UNKNOWN` and the I14 fallback applies (Part 2.7) | G5 | Yes |

**Coverage check.** All 13 components have rows in all four categories (C1: B2 T2 I1 X2; C2: B2 T2 I2 X1; C3: B2 T3 I2 X3; C4: B1 T1 I2 X2; C5: B1 T1 I2 X1; C6: B2 T2 I1 X3; C7: B2 T2 I2 X2; C8: B1 T2 I1 X2; G1: B1 T1 I2 X1; G2 to G5: at least one each). Every row has a decided behavior and a named handler, and no row is left unrecoverable. The only behavior that does not recover by itself is a motor that keeps turning after a stop: that ends in the ALERT MOTOR_STOP_UNCONFIRMED and the physical E-stop (Figure D2-2 A).

## 4. Requirements Traceability

Requirement sources: Week 4 user stories and acceptance criteria (US, AC, UC), the Constraints essay (Week 3), and the D0 timing budgets. FR = functional, NFR = non-functional. Priority: **Must** (the station is not acceptable without it), **Should**, **Could**.

| ID | Requirement (short) | Pri. | Design elements that satisfy it | How | Edge cases, figures | Gap |
|-----|-----------------|----|----------------------|----------------------|--------------|----------------|
| FR-01 | One stand test returns SAFE TO FLY or FAULT DETECTED (US-01, AC-01.1) | Must | C3 state machine; `Scorer.score_run`; VerdictRecord; D1 Algorithm A | C3 runs C1 to C5 and calls `score_run`, which applies the 2-of-3 vote per location and returns one of three exact verdicts | Fig. D2-1; EC-C6-1 | None |
| FR-02 | Verdict within the time budget (AC-01.1 says 60 s; D0 D-08 set 3 min) | Must | C3 timers (5 × 30 s + 4 × 3 s settle); `score_run(timeout_s = 10)`; EC-C5-4 warm-up | Total ≤ 5 s self-check + 150 s + 12 s + ≤ 10 s ≈ 2.9 min | Fig. D2-1; EC-C6-3, EC-C5-4 | **Gap:** 60 s is not met by design (D-08); AC-01.1 to be revised in Week 9 (K-5) |
| FR-03 | Name the faulty location (US-02, AC-01.2) | Must | LOCATION_SCORE (D1); `per_location[].flag`; C8 result banner | Score and vote are per location; the banner lists flagged locations in words | Fig. D2-2 B; EC-C6-1 | None |
| FR-04 | ≥ 90 % detection, ≤ 10 % false alarms (AC-01.3) | Must | Algorithm C steps 5 and 8; MODEL_VERSION.fa_test_pct, recall_test_pct; promotion gate | A model cannot become ACTIVE unless its Test-split metrics meet AC-01.3 | Fig. D2-3 panel 3; EC-C7-2, EC-C7-8 | Not yet measured (Week 12); K-8, K-9 |
| FR-05 | Channel loss stops motors within 2 s and names the channel (UC-01 E1, AC-01.4) | Must | C2 channel watchdog; I7 ChannelEvent; C3 watchdog; `FcLink.stop_all` | 500 ms detection + 100 ms tick + P0 send + spin-down ≤ 2 s; reason `CHANNEL_LOST M3` | Fig. D2-2 A, D2-3 panel 2; EC-C2-3, EC-C2-6, EC-C1-6 | Timing to be measured on the rig (Week 10) |
| FR-06 | Battery below 14.0 V stops motors within 2 s (UC-01 E2, AC-01.5) | Must | G5 10 Hz BATTERY_STATUS; C3 watchdog rule; STATION_CONFIG.limits | Two readings below 14.0 V (200 ms) → ABORTING → `LOW_BATTERY` | Fig. D2-2 A; EC-C3-1, EC-G3-1 | None |
| FR-07 | Emergency stop cuts throttle within 1 s (UC-01 E3) | Must | Physical E-stop on the rig (E2); C8 abort-by-any-key; G5 P0 queue | Hardware cut is independent of software; the software path is one keypress to a P0 `stop_all` | Fig. D2-2 A; EC-C3-10, EC-C8-2 | Hardware cut time is a property of E2, to be verified on the rig |
| FR-08 | FC receives the verdict within 2 s and refuses to arm on FAULT or a verdict older than 15 min (US-04, AC-01.1, AC-01.2) | Must | I14 `ASN_*` parameters; VERDICT.fc_status; C3 SELF_CHECK revocation; PX4 arming module | Revoke at test start, write VERDICT last, verify the echo; FC checks the value and uptime age | Fig. D2-2 B; EC-C6-2, EC-C6-6, EC-C6-7, EC-G5-6 | **Partial gap K-3:** the PX4 mechanism is unproven; the fallback is laptop-side only |
| FR-09 | Verdict and abort reason in words, not color or sound (US-05, AC-01.6) | Must | C8 banner format; NOTICE.text; `*FLAGGED*` marker | Every outcome is one of three exact strings plus a reason in words | EC-C8-5, EC-G2-3 | None |
| FR-10 | Verdict record with the six postcondition fields (UC-01) | Must | VerdictRecord (D1); VERDICT row; `verdicts.jsonl` (G4, fsync) | Written in one transaction before delivery; audit line synced | EC-G4-4 | None |
| FR-11 | Self-check of preconditions 2 to 4 before spinning (UC-01) | Must | C3 SELF_CHECK (six checks); `Ingest.health`; `FcLink.telemetry`; `Registry.active` | Each failure is a named reason; motors never spin | Fig. D2-1; EC-C3-1, EC-C7-3 | None |
| FR-12 | Clearance zone empty before spin (UC-01 precondition 5, bystanders) | Must | C3 AWAIT_CONFIRM; C8 `confirm` | Motors spin only after an explicit CONFIRM within 60 s | Fig. D2-1; EC-C3-7 | The system cannot sense the zone; relies on the operator (stated in the prompt) |
| FR-13 | One audio and one vibration file per location, 100 % metadata (US-03, AC-02.1) | Must | RECORDING [UQ1], SIGNAL_FILE (D1); SampleBlock; channel map (G3) | Uniqueness enforced by the database; channel to location from configuration | EC-C4-1, EC-G3-3 | None |
| FR-14 | Test-only hardware never enters Train (AC-02.2) | Must | D1 Algorithm B; trigger `trg_no_leak`; C7 Algorithm C step 1 | Three independent checks; run refused before spinning | EC-C4-3, EC-C7-5 | None |
| FR-15 | Clipped runs rejected, plan row reset (AC-02.3) | Must | C1 `status.clip`; C4 QC; C3 QC_REVIEW; `ReviewDecision` | Automatic rejection above 1 %, plus researcher review | Fig. D2-1; EC-C1-2, EC-C4-1 | None |
| FR-16 | Show planned hardware and confirm it per location (UC-02 steps 2 and 3) | Should | C8 PLAN screen; `begin_run` R2 check | Researcher answers y or n per location; mismatch is `HARDWARE_MISMATCH` | EC-C4-3 | None |
| FR-17 | Retrain a versioned healthy-only model from the Train split (US-03, feeds US-01) | Must | Algorithm C; TRAINING_JOB; MODEL_VERSION lifecycle; registry D2 | Every model traces to a manifest hash, a seed, and a configuration hash | Fig. D2-3 panel 3, D2-4; EC-C7-1 to EC-C7-8 | None |
| NFR-01 | Security: no wireless socket or cloud endpoint; isolated wired links (Constraints) | Must | G5 USB serial; C1 USB; G2 has no network channel; G1 uses the OS account | No component opens a socket; verified by a start-up check that no listener is bound | EC-G1-4 | MAVLink signing off on the wired link (G1 note) |
| NFR-02 | Privacy: recordings on encrypted local media, ambient speech scrubbed (Constraints) | Must | Encrypted laptop disk; `.gitignore` for raw data; G4 never logs audio; recording only during runs | Raw audio never leaves the laptop and is not in git | none | **Gap K-6:** no speech scrubber; mitigation only, advisor decision in Week 9 |
| NFR-03 | Zero capital cost; open-source software (Constraints) | Must | Existing laptop, ESP32, and FC; Python, PyTorch, SQLite (D1 Part 4) | No paid component in the design | none | None |
| NFR-04 | Tests only in the indoor netted cell (Constraints) | Must | AWAIT_CONFIRM prompt "net closed?" | Procedural; the software asks before every spin | Fig. D2-1 | Cannot be sensed; enforced by lab procedure |
| NFR-05 | Pre-flight run ≤ 5 % battery, 10 to 30 s (Constraints) | Should | RUN.battery_v_min; C3 condition plan | Battery logged per run for the TP1A measurement | none | **Gap K-5:** 150 s design conflicts; resolved in Week 9 |
| NFR-06 | Scoring ≤ 10 s; stop budgets 2 s and 1 s (D0 timing table) | Must | `score_run` timeout; C5 warm-up; 1.5 s command expiry; G4 never blocking | Estimated 1 to 2 s scoring (D1); stop path on a priority queue | Fig. D2-2 A; EC-C5-4, EC-G4-2, EC-G5-3 | Measurements due Week 8 (scoring) and Week 10 (stops) |
| NFR-07 | Fail safe: any failure leaves the airframe not cleared (UC-01 failure postcondition) | Must | Revocation in SELF_CHECK; ASN_VERDICT written last; boot reset; RAT-8 | Every red path in Figures D2-1 and D2-2 ends not cleared | Fig. D2-1 invariants; EC-C6-6, EC-C6-7 | None |
| NFR-08 | Evidence of each pre-flight check is kept (14 CFR 107.15, Part 107 pilot) | Should | `verdicts.jsonl` (append-only, fsync, kept for the project); VERDICT rows; RUN.operator_id | Who tested which airframe, when, and the result | EC-G4-4 | None |
| NFR-09 | Each pipeline stage can be tested alone by replaying stored runs (D0 architecture) | Should | In-process APIs with typed errors; G3 frozen configuration; replay fixtures | pytest replays a RunBundle through C5 and C6, and a frame file through C2 | none | None |
| NFR-10 | Every result is reproducible and attributable | Should | RUN.config_hash, operator_id; MODEL_VERSION hashes; TRAINING_JOB.seed | Any verdict can be traced to its configuration, model, data, and operator | Fig. D2-4 | None |

**Reverse check (design element → requirement).** Each element was checked for a requirement behind it. Four have none and are flagged as possible scope creep:

| Design element | Requirement | Verdict |
|--------------------------|--------------------------------|------------------------------------------|
| `hint` (prop or motor) in VerdictRecord | None: appears only in the Progress Report deliverable, not in a user story | **Scope creep.** The field stays (always null) so the schema stays stable; no classifier is built this semester |
| Vibration features (`vib` tensor in C5) and vibration channels in the verdict path | No story requires vibration; it serves the advisor's modeling plan (multimodal autoencoder) | **Research scope, not a product requirement.** Recording vibration supports US-03; vibration stays out of the verdict until validated (D1) |
| SEGMENT.rpm_mean and ESC RPM use | Comes from the cut story "RPM-conditioned thresholds" | **Scope creep.** Kept only as a logged nullable column and as an optional stop confirmation (K-7); no RPM conditioning is built |
| G2 notification channels beyond the console | None | **Not built**, by design (NFR-01) |
| G1 roles | NFR-01, FR-14 (only researchers add training data), FR-17 (only maintainers promote) | Justified |
| C7 rollback (RETIRED → ACTIVE) | FR-04, NFR-07 (recover from a bad model) | Justified |
| D1 re-scoring of archived runs (S7) | FR-04 evaluation | Justified |
| G5 priority queue | FR-05 to FR-07, NFR-06 | Justified |
| All other elements in Parts 2 and 3 | Cited in the forward table above | Justified |

</div>

## 5. Design Rationale

D0 decisions D-01 to D-09 are in the D0 decision log and are not repeated. D1's D-10 to D-13 and D2's D-14 to D-19 (Part 1.3) are summarized where they matter. **Review-driven** would mark a decision the peer review changed. No peer review feedback was received (Part 6), so none are marked.

| # | Decision (stage) | Rationale | Review-driven? |
|------|-------------|----------------------------------------------------------------------|---------|
| RAT-1 | Metadata catalog (D1, D-10) | We chose **an SQLite catalog for metadata, with samples kept as WAV and CSV files**, over **JSON sidecars only (D0 D-07)** because the leakage rule, one-file-per-location uniqueness, and per-location splits must be rejected at write time, which sidecars cannot do. We accepted the trade-off of **a schema to maintain and a second store to back up** because about 150 lines of SQL enforce three invariants that protect every metric we report. | No |
| RAT-2 | Scoring statistic (D1, D-12) | We chose **the maximum over conditions of condition-normalized error, with E95 fitted to that same statistic**, over **averaging conditions or a separate threshold per condition** because averaging dilutes a fault that shows in one condition and five thresholds give up to 23 % false alarms per window. We accepted the trade-off of **an extra calibration vector and an E95 that rests on few windows (K-8)** because both alternatives fail AC-01.2 or AC-01.3 by construction. | No |
| RAT-3 | Leakage guard (D1 Algorithm B, D2 Algorithm C) | We chose **three independent leakage checks (C4 admission, a database trigger, C7 manifest re-check)** over **one check at training time** because a leak found after the motors spun cannot be fixed, and one leaked file voids AC-01.3. We accepted the trade-off of **the same rule written in Python and SQL** because a shared test fixture keeps them in step at little cost. | No |
| RAT-4 | Run control (D2, C3) | We chose **an explicit state machine with a 100 ms priority watchdog and motor commands that expire 1.5 s after sending**, over **a sequential script with try/except** because a script cannot guarantee abort precedence when two events coincide, and cannot stop motors if it hangs. We accepted the trade-off of **more code and a resend every 0.5 s on the MAVLink link** because the 2 s stop budget is a safety requirement for bystanders. | No |
| RAT-5 | Flight controller access (D2, G5) | We chose **a single MAVLink owner thread with a priority queue**, over **C3 and C6 each holding a pymavlink connection** because two writers on one serial port interleave bytes, and a parameter write could delay a stop. We accepted the trade-off of **one more component and one queue hop (under 10 ms)** because stop-first ordering is then structural, not a convention. | No |
| RAT-6 | Verdict encoding (D2, I14) | We chose **five PX4 parameters written VERDICT-last, verified by read-back, aged by FC uptime, and revoked at test start**, over **a one-shot custom MAVLink message aged by wall-clock time** because parameters persist, can be read back to prove delivery, and a bench FC has no reliable clock. We accepted the trade-off of **a custom PX4 module and firmware build (K-3)** because without it the aircraft cannot enforce US-04; a laptop-only fallback is documented. | No |
| RAT-7 | Threshold calibration (D2, C7) | We chose **leave-one-round-out calibration of E95 and the condition medians** over **a held-out validation split** because the plan has no Val files and only 30 healthy joint entries, so a split would remove a whole round from training. We accepted the trade-off of **six training runs per model and an E95 from slightly weaker fold models** because out-of-fold errors are the only unbiased estimate that spends no Train data, and they err toward fewer false alarms. | No |
| RAT-8 | Failure policy (D2, all) | We chose **fail closed: any missing input, timeout, or unknown state gives TEST INCOMPLETE and leaves the airframe not cleared**, over **partial verdicts (score 3 of 4 locations, or 4 of 5 conditions)** because a false SAFE TO FLY risks a crash and a LiPo fire, while a re-test costs about 3 minutes. We accepted the trade-off of **more re-tests and operator friction** because we will measure the incomplete rate in Week 10 and fix causes rather than loosen the policy. | No |
| RAT-9 | Authentication (D2, G1) | We chose **the logged-in Windows account plus a role file** over **a console login with passwords** because the laptop already authenticates users with the university account on an encrypted disk, and the station has no network surface to defend. We accepted the trade-off of **attribution, not proof: anyone at an unlocked laptop acts as its user** because lab policy locks unattended laptops, and stronger identity would add a password store with nothing remote to protect. | No |
| RAT-10 | Logging (D2, G4) | We chose **JSON-lines logs behind an asynchronous queue, with a separate fsync'd verdict log**, over **logging into the SQLite catalog** because logging must never block the safety watchdog or contend with C4's single database writer. We accepted the trade-off of **two places to search** because both carry `run_id` and join in one line of pandas. | No |

## 6. Peer Design Review Notes

No peer design review notes are included. I (Abhishek Chandra) could not find any teams that reviewed our project, so there was no feedback to convert into action items. No D2 decision was changed by a peer review, and D0 and D1 were not modified. The same note is in `Peer_Review_Notes.md`, the final section of the submitted PDF.

**AI use statement (per the team contract, Section 5):** Claude (Anthropic) was used to help draft text, format tables, and lay out the four D2 figures from the team's D0, D1, user stories, test plan, and constraints essay. The edge-case analysis, the traceability, and the rationale were reviewed and decided by the team, and every member can explain them.
