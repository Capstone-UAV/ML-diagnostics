# Design D0: High-Level System Design

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra, Taha Momayiz, Muslim Khzir\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Assignment:** #5, High-Level System Design (Design D0), Fall 2026\
**Repository:** https://github.com/Capstone-UAV/ML-diagnostics, folder `Design_Diagrams/`

Diagram sources: `D0_Block_Diagram.drawio` and `D0_Data_Flow.drawio` (open and edit in draw.io desktop or at app.diagrams.net). Exported images: `D0_Block_Diagram.png` and `D0_Data_Flow.png`.

## 1. Title, Goal Statement, and Conventions

**Title:** AeroSense: Acoustic-Based UAV Health Monitoring & Flight System Integration

**Goal statement:** Before every flight, spin the quadcopter on a test stand, record acoustic and vibration signatures at each motor location (L1 to L4), and return a GO / NO-GO per location from a model trained only on healthy hardware.

**Basic input:** the sound and vibration of the drone's powertrain while the station runs operating conditions C1 to C5, plus the operator's airframe ID and test request.\
**Basic output:** a worded verdict (SAFE TO FLY, FAULT DETECTED at a named location, or TEST INCOMPLETE) shown to the operator and sent to the flight controller, plus a labeled recording kept for retraining.

**Conventions** (both diagrams carry the title, goal statement, and their own legend):

| Symbol | Meaning |
|-------------|---------------------------|
| Solid blue rounded box, ID **C#** | A component the team builds; the block diagram also names its primary owner |
| Dashed gray box, ID **E#** | An external system we depend on but do not build (flight controller, drone powertrain, test plan workbook) |
| Stick figure | Human actor (operator or researcher) |
| Solid arrow labeled **I#** | An interface; the arrowhead shows the direction data moves. I# matches a row of the interface table in Part 4 |
| Double-headed arrow | Two-way interface (command and response) |
| Dashed gray arrow | Interface that touches an external system |
| Dotted blue container | Deployment boundary: everything inside runs on the same machine (lab laptop) |
| Open-ended yellow box, ID **D#** (data-flow diagram only) | Data store. D1 is the storage owned by C4; D2 is the model registry written by C7 |
| Dashed red arrow (data-flow diagram only) | Abort or safety event |
| Yellow note (data-flow diagram only) | Timing budget set by a requirement |

<div class="landscape">

## 2. Block Diagram (D0)

![D0 block diagram](D0_Block_Diagram.png)

The station has eight components we build and three external systems. C1 lives on the ESP32 mounted on the test rig; C2 to C8 run as one Python application on the lab laptop. The only links that leave the laptop are a wired USB serial link to the ESP32 (I6) and a wired MAVLink link to the flight controller (I3, I14); there is no wireless or cloud connection.

## 3. Component Responsibility Table

| ID | Component | Responsibility (one sentence) | Interfaces in | Interfaces out | Primary owner | Traces to |
|---|------------|------------------------------|-------|-------|------|---------|
| C1 | Sensor Acquisition Node (ESP32, mics M1 to M4, vibration V1 to V4) | Turns the eight sensor signals at the motor locations into one stream of timestamped, checksummed sample frames. | I5 | I6 | Taha | US-01, US-02, US-03 |
| C2 | Stream Ingest | Converts the serial frame stream into validated per-channel sample blocks, flagging any channel that goes silent. | I6 | I7, I8 | Muslim | US-01, UC-01 E1 |
| C3 | Test Run Controller | Owns the motor run lifecycle: steps the drone through C1 to C5 via the flight controller and stops the motors on any abort condition. | I2, I3, I7, I9 | I2, I3, I9 | Muslim | US-01, UC-01 E1 to E3, UC-02 |
| C4 | Run Recorder (labeled dataset store) | Persists every run as files labeled from the test plan, refusing any run that would put test-only hardware into training. | I8, I9, I10 | I9, I11, I15 | Abhishek | US-03, UC-02 |
| C5 | Feature Extractor | Converts a stored run into fixed-size 8 s feature windows per location and condition. | I11 | I12 | Abhishek | US-01, US-02 |
| C6 | Anomaly Scorer & Verdict | Turns feature windows into a per-location verdict using the loaded healthy-only model and its E95 threshold. | I12, I16 | I13, I14 | Abhishek | US-01, US-02, US-04 |
| C7 | Model Trainer (offline) | Produces a versioned healthy-only model and threshold from the Train split manifest. | I15 | I16 | Abhishek | US-03 (feeds US-01) |
| C8 | Operator Console | Is the operator's single point of interaction, presenting every state and verdict in words. | I1, I2, I13 | I1, I2 | Taha | US-01, US-05 |

**External systems**

| ID | External system | What we rely on it for | Interfaces |
|---|----------------------|----------------------------------|------|
| E1 | Flight controller (CubePilot, PX4 1.13.3, Quad X) | Spins each motor at a commanded throttle, reports battery voltage and heartbeat, and holds the latest verdict for its arming check | I3, I4, I14 |
| E2 | Quadcopter powertrain in the test rig (4 ESCs, 4 motors, Gemfan 9045 props, 4S LiPo, aluminum extrusion rig, physical emergency stop) | The physical source of the signal under test | I4, I5 |
| E3 | Team test plan workbook (.xlsx) | The source of truth for each planned run: File ID, split, and motor and propeller ID per location | I10 |

**Story coverage check.** Every component traces to at least one story, and every story to at least one component: US-01 (C1, C2, C3, C5, C6, C8), US-02 (C5, C6, C8), US-03 (C4, C7), US-04 (C6, E1), US-05 (C8).


## 4. Interface Specification Table

| ID | From → To | Inputs and outputs (named, typed) | Data format | Protocol | On error (handled by) |
|--|-----|------------------------------|-----------|---------|--------------------------|
| I1 | Operator ⇄ C8 | In: `airframe_id: str` (from registered list), `command: enum {TEST, CONFIRM_CLEAR, ABORT}`, `mode: enum {PREFLIGHT, DATASET}`, `run_id: str` (DATASET only). Out: `status_line: str`, `verdict_text: enum {"SAFE TO FLY", "FAULT DETECTED", "TEST INCOMPLETE"}` | Plain-text lines, UTF-8 | Terminal stdin / stdout on the laptop | Unknown airframe ID or malformed command: C8 re-prompts with the reason and sends nothing on I2 (C8) |
| I2 | C8 ⇄ C3 | C8 → C3: `StartTest{airframe_id: str, mode: enum, run_id: str or null}`, `ConfirmClear{}`, `Abort{reason: str}`. C3 → C8: `Status{state: enum {READY, SPINNING, RECORDING, STOPPED, ABORTED}, condition: C1..C5 or null, battery_v: float, message: str}` | Python dataclass messages | In-process thread-safe queue | Self-check fails (battery below 15.2 V at rest, a channel missing, model not ready): C3 returns `Status(ABORTED)` naming the failed check and never spins the motors; C8 shows TEST INCOMPLETE with that reason (C3) |
| I3 | C3 ⇄ E1 | Out: `COMMAND_LONG` motor test `{motor_instance: int 1..4, throttle_type: PERCENT, throttle: float %, timeout_s: float ≤ 3, motor_count: int}` re-sent every 1 s during a condition. In: `HEARTBEAT` (1 Hz), `BATTERY_STATUS.voltage: mV uint16`, `COMMAND_ACK.result: enum`, `ESC_STATUS.rpm: int32[4]` if available | MAVLink v2 binary messages | USB serial to CubePilot (pymavlink) | ACK not ACCEPTED, no HEARTBEAT for 1.5 s, or battery below 14.0 V under load: C3 sends throttle 0, ends the run as ABORTED, and reports on I2 and I9 (C3). Because each command expires after `timeout_s`, the motors also stop on their own if the laptop crashes (E1) |
| I4 | E1 → E2 | Out: throttle per motor, 4 channels | PWM 1000 to 2000 µs or DShot, as configured in PX4 | PX4 motor outputs (external, not built by us) | ESC or motor fault is detected by PX4 and surfaces on I3 as a failed ACK or status change; C3 aborts (C3) |
| I5 | E2 → C1 | Physical signals: acoustic pressure at each location (M1 to M4), structural acceleration at each location (V1 to V4, 3 axes) | Mic: analog voltage 0 to 3.3 V into the ESP32 ADC [TBD: analog vs I2S per TP1A]. Vibration: digital accelerometer registers | ADC sampling (mic), I2C (vibration) | Signal at the ADC rail sets a clip flag in the frame; a run with more than 1 % clipped samples on any channel is rejected (C4, UC-02 A1). A disconnected sensor shows as a flat signal (C2, via I7) |
| I6 | C1 → C2 | `Frame{magic: u8 = 0xA5, seq: u32, t_us: u64 (ESP32 clock), channel: u8 (0..3 = M1..M4, 4..7 = V1..V4), n: u16, clip: u8, samples: i16[n], crc16: u16}` | Binary, little-endian, COBS-delimited frames | USB serial (CDC), at least 2 Mbaud; payload about 1.3 Mbit/s for 4 mics at 20 kHz, 16-bit, plus vibration | CRC failure: frame dropped and counted. Sequence gap: gap marker inserted in the sample block. More than 1 % of frames lost in a run: run marked DEGRADED (C2) |
| I7 | C2 → C3 | `ChannelEvent{type: enum {CHANNEL_LOST, FLAT_SIGNAL, LINK_LOST}, channel: str M1..V4 or null, t_ms: int}` | Python dataclass event | In-process priority queue | Raised when a channel delivers no samples for more than 500 ms, stays below the noise floor for 500 ms, or all frames stop. While motors spin, C3 stops them within 2 s and reports "TEST INCOMPLETE: channel M3 no signal" (C3, UC-01 E1) |
| I8 | C2 → C4 | `SampleBlock{channel: str, location: L1..L4, kind: enum {mic, vib}, fs_hz: int, t0_us: int64, samples: float32[n] (mic normalized to ±1, vibration in g), gaps: list[(start, len)], clipped: int}` | NumPy arrays in a dataclass | In-process ring buffer | Buffer overrun: C4 marks the run DEGRADED and reports it in the I9 response; C6 refuses to score a DEGRADED run (C4) |
| I9 | C3 ⇄ C4 | C3 → C4: `RunEvent{run_id: str, mode: enum, airframe_id: str, event: enum {START, COND_START, COND_END, STOP, ABORT}, condition: C1..C5 or null, throttle_pct: float, battery_v: float, rpm: int[4] or null, abort_reason: str or null, t_ms: int}`. C4 → C3: `RunAck{accepted: bool, run_status: enum {OK, DEGRADED, REJECTED}, reason: str}` | Python dataclass messages | In-process queue, request and response | START rejected (plan row invalid, test-only hardware in Train split): C3 does not spin the motors and forwards the reason on I2. ABORT: C4 closes files as ABORTED and hands nothing to C5. No STOP within 200 s of START: C4 treats the run as aborted (C4) |
| I10 | E3 → C4 | `PlanRow{file_id: str (e.g. HTrain001), physical_run_id: str (e.g. S1-C1-R1), setup: int, condition: C1..C5, round: int, split: enum {Train, Val, Test}, class: enum {healthy, motor_fault, prop_fault}, per location L1..L4: {motor_id: MH1..MH4 or MF1..MF2, prop_id: PH1..PH4 or PF1..PF2}}` | .xlsx worksheet (read with pandas / openpyxl) | Local file read when a run is selected | Row missing or field invalid: run refused. Train row holding a test-only part (MH4, PH4, MF1, MF2, PF1, PF2): run refused with the part and location named, e.g. "MH4 at L4", and the Train split gains 0 files (C4, AC-02.2) |
| I11 | C4 → C5 | `RunBundle`: `run.json{run_id, airframe_id, mode, status, conditions[{id, start_s, end_s, throttle_pct}], files[{location, mic_wav, vib_csv}], fs_mic_hz, fs_vib_hz}`; per location `L#_mic.wav` (PCM 16-bit mono, 20 kHz [TBD]) and `L#_vib.csv` (`t_s, ax, ay, az`) | Files in `runs/<run_id>/` on the laptop's encrypted disk; handoff is the run directory path | Local filesystem plus in-process call | File missing, a condition shorter than 30 s, or status not OK: C5 raises `FeatureError`; C6 issues TEST INCOMPLETE with the reason (C5) |
| I12 | C5 → C6 | `FeatureSet{run_id: str, mel: float32[4 locations][5 conditions][3 windows][128 mel bins][T frames], vib: float32[4][5][3][F], feature_config_hash: str}`; T and F fixed in D1 | NumPy / PyTorch tensors | In-process call | NaN values, wrong shape, or `feature_config_hash` different from the loaded model's: C6 rejects the set and issues TEST INCOMPLETE (C6) |
| I13 | C6 → C8 | `VerdictRecord` (example below) and `ModelStatus{ready: bool, model_version: str}` | JSON; each record is also appended to `verdicts.jsonl` as the pre-flight check log | In-process call plus local file append | No verdict within 10 s of the end of recording: C8 shows "TEST INCOMPLETE: scoring timeout". Model not ready: C8 blocks the TEST command (C8) |
| I14 | C6 → E1 | Out: `verdict_code: u8 {0 none, 1 SAFE, 2 FAULT}`, `verdict_time: u32 (Unix s)`, `model_version: u16`. In: echo of the stored values | MAVLink v2 (parameter set of custom PX4 parameters; mechanism confirmed by a D1 spike) | Shared MAVLink connection over the I3 USB link | No echo within 2 s: C6 retries 3 times, then C8 shows "VERDICT NOT DELIVERED TO FLIGHT CONTROLLER: do not arm" (C6). A missing verdict or one older than 15 min is treated as not cleared (E1 arming check) |
| I15 | C4 → C7 | `TrainManifest` rows: `file_id, path, location, condition, motor_id, prop_id, split, class, sha256` | CSV file | Local filesystem | C7 re-checks every row: any test-only ID, class other than healthy, or checksum mismatch makes C7 refuse to train and name the row (second leakage guard) (C7) |
| I16 | C7 → C6 | `model.pt` (PyTorch state dict) and `threshold.json{model_version: str, e95: float, feature_config_hash: str, train_manifest_sha256: str, created: ISO 8601}` | Files in `models/<model_version>/` (data store D2) | Local filesystem, loaded by C6 at start-up | File missing, unreadable, or `feature_config_hash` not matching C5: C6 refuses to load and reports `ModelStatus(ready = false)` so no test can start (C6, UC-01 precondition 4) |

**Example payload: I13 `VerdictRecord`** for the AC-01.2 case (damaged propeller PF2 at L2). Scores are S = E / E95 per 8 s window; a location is flagged when S > 1 in at least 2 of its 3 windows.

```json
{
  "run_id": "PF-2026-10-14-0931",
  "airframe_id": "AS-QX-01",
  "timestamp": "2026-10-14T13:34:12Z",
  "verdict": "FAULT_DETECTED",
  "verdict_text": "FAULT DETECTED: L2",
  "per_location": [
    {"location": "L1", "window_scores": [0.71, 0.66, 0.74], "windows_over": 0, "flag": false, "hint": null},
    {"location": "L2", "window_scores": [1.42, 1.37, 0.96], "windows_over": 2, "flag": true,  "hint": "prop"},
    {"location": "L3", "window_scores": [0.82, 0.79, 0.85], "windows_over": 0, "flag": false, "hint": null},
    {"location": "L4", "window_scores": [0.69, 0.92, 0.70], "windows_over": 0, "flag": false, "hint": null}
  ],
  "conditions": ["C1", "C2", "C3", "C4", "C5"],
  "model_version": "ae-1d-cnn-0.3.0",
  "raw_path": "runs/PF-2026-10-14-0931/",
  "reason": null
}
```

## 5. Data-Flow Diagram

![D0 data-flow diagram](D0_Data_Flow.png)

**Flow A: Pre-flight diagnostic test (UC-01).** Data changes form at every stage:

| Stage | Data crossing the arrow | Form at that point |
|-----------|-------------|---------------|
| Operator → C8 → C3 (I1, I2) | Airframe ID and test request | Keystrokes, then a `StartTest` message |
| C3 → E1 → E2 (I3, I4) | Throttle per condition C1 to C5 | MAVLink motor test command, then ESC throttle |
| E2 → C1 (I5) | Powertrain sound and vibration | Physical signal |
| C1 → C2 (I6) | Sensor samples | Raw ADC readings in CRC-checked binary frames |
| C2 → C4 (I8) | Sensor samples | Validated, timestamped float32 sample blocks |
| C4 → C5 (I11) | One complete run | Stored files: WAV, CSV, and `run.json` |
| C5 → C6 (I12) | Per location, per condition, per window features | Mel-spectrogram and vibration feature tensors |
| C6 → C8, C6 → E1 (I13, I14) | Verdict | JSON verdict record; MAVLink verdict code and time |
| C8 → Operator | Verdict | Worded screen text, never color alone |

Side paths: C2 raises a channel-lost event to C3 (I7), and C3 exchanges run events and accept / reject answers with C4 (I9).

**Flow B: Labeled run to dataset to retrained model (UC-02).** The test plan row (I10) labels the run; the same sensor path as Flow A (I6, I8) supplies the samples; C4 writes labeled files into D1; C4 exports a Train manifest of healthy training hardware only (I15); C7 trains offline and writes a versioned model and E95 threshold into D2 (I16), which C6 loads at the start of the next test.

**Timing budgets set by requirements**

| Budget | Value | Source |
|---------|--------------------|------------|
| Request to verdict (Flow A) | ≤ 3 min: self-check ≤ 5 s, recording 5 conditions × 30 s = 150 s, settling between conditions ≤ 15 s, scoring ≤ 10 s | Progress Report 3 conditions C1 to C5; replaces the 60 s draft in US-01 / AC-01.1, which will be updated in Week 9 |
| Channel loss to motors stopped | Detect after 500 ms of silence, motors stopped within 2 s | UC-01 E1, AC-01.4 |
| Battery sag to motors stopped | Below 14.0 V under load, motors stopped within 2 s | UC-01 E2, AC-01.5 |
| Emergency stop | Throttle cut within 1 s | UC-01 E3 |
| Verdict at flight controller | Within 2 s of the console showing it; valid for 15 min | AC-01.1, US-04 |
| One labeled run (Flow B) | About 2.5 min of motor time if all locations record at once, about 10 min if one at a time | Progress Report 3, Test Plan 1B |

</div>

## 6. Architecture Pattern and Justification

We use a combination of three patterns, each governing a different part of the system.

| Pattern | Governs | Why it fits |
|------|----------|--------------------|
| **Pipeline** | The host data path C2 → C4 → C5 → C6, and the offline path C4 → C7 → D2 → C6 | Each stage takes one data form and produces the next (frames, sample blocks, stored run, features, verdict). Stages can be built and tested alone by replaying stored runs through them, which lets the three of us work in parallel |
| **Embedded sensor-actuator** | C1 (sense), C3 (decide), E1 and E2 (act), with the safety interlocks on I7 and I3 | The station is a control loop around spinning motors: sensor and battery readings must be able to stop the actuators within 2 s regardless of what the analysis stages are doing |
| **Layered** | The structure of the laptop application | Presentation (C8) calls control (C3), which calls processing (C5, C6) and data (C4, D1, D2). Lower layers never call upward; they only post events into queues. The console can change without touching the model code, and the model can be retrained without touching the console |

**Justification against the five criteria**

| Criterion | How the chosen combination meets it |
|----|--------------------|
| Fit to the problem | The problem is a timed physical test followed by a fixed analysis chain. Sensor-actuator covers the timed test and its safety stops; pipeline covers the analysis chain from raw signal to verdict |
| Team skills | Abhishek's data and deep learning work (C4 to C7) is a classic Python pipeline built on the replication code already in the repository; Taha's hardware and ESP32 work (C1) and Muslim's firmware, transport, and flight controller work (C2, C3) sit in the sensor-actuator part. One language (Python) on the host, C++ on the ESP32 |
| Performance and timing | Abort paths (I7 → C3 → I3) run on a priority queue in the controller layer, independent of the slower pipeline stages, so the 2 s stop budget holds even while features are computed. Scoring a single run (4 locations × 5 conditions × 3 windows) is a small batch for a laptop CPU, well inside the 10 s scoring budget |
| Scalability | The pipeline grows by adding stages or models (for example a vibration autoencoder beside the audio one) without changing the other stages. More drones means more runs through the same pipeline, not more services. Moving C6 onboard later (Spring) only changes where one stage runs |
| Hardware constraints and Week 3 constraints | Zero budget: runs on the existing lab laptop and the ordered ESP32 parts. Security: all links are wired (USB serial, MAVLink over USB); no wireless socket or cloud endpoint is opened. Privacy: recordings stay on the laptop's encrypted disk and raw data is kept out of git. Environmental: tests run only in the netted indoor rig. Open issue: the 150 s test sequence is longer than the 10 to 30 s and 5 % battery limits written in the Constraints essay; battery draw will be measured in Test Plan 1A and the constraint or the sequence revised |

**Patterns we rejected**

- **Client-server** (ESP32 streaming over Wi-Fi to a server or cloud dashboard). Rejected because it opens exactly the wireless and cloud endpoints our security constraint forbids, adds network jitter to the safety stop path, and needs hosting we have no budget for.
- **Microservices** (separate services for ingest, recording, scoring, and console). Rejected because the whole system runs on one laptop for a three-person team: independent deployment and scaling buy nothing here, while inter-process messaging adds latency, failure modes, and operational work we would have to own.

## 7. Decision Log

| # | Decision | Alternatives considered | Why the chosen option won |
|---|----------|-----------|--------------------|
| D-01 | Run ingest, recording, and inference on the lab laptop | Inference on the ESP32; an onboard companion computer (Raspberry Pi or Jetson); a cloud service | The test is on the ground, so onboard weight and battery are not a factor. The laptop already exists (zero budget), runs PyTorch and the existing replication code, and keeps data local. The ESP32 lacks memory for a CNN autoencoder; cloud breaks the security constraint. Onboard execution is revisited in Spring for flight integration |
| D-02 | Wired USB serial between ESP32 and laptop | ESP32 Wi-Fi; Bluetooth LE | Security constraint (no wireless socket); deterministic latency needed to detect a lost channel within 500 ms; the cable also powers the board. Cost: cable routing on the rig, and the link must carry about 1.3 Mbit/s |
| D-03 | One microphone and one vibration sensor per motor location (8 channels) | One ambient USB microphone for the whole airframe, as in Papers 1 and 2 | Needed for US-02 (name the faulty location) and enables acoustic plus vibration fusion. Cost: higher data rate and multi-channel time sync; the number of ESP32s is decided after Test Plan 1B |
| D-04 | The Test Run Controller drives motors with scripted MAVLink motor test commands through PX4 | Manual throttle in QGroundControl; the ESP32 driving the ESCs directly | Scripted commands give the same throttle and duration on every run, which the test plan needs. Going through PX4 keeps its failsafes and the airframe wiring untouched; each command expires on its own if the laptop fails. The exact PX4 1.13 command is confirmed in D1 |
| D-05 | Healthy-only autoencoder anomaly detection with a 95th percentile healthy threshold (E95) | Supervised fault classifier; Isolation Forest or One-Class SVM as the main model | Fault data is scarce (40 fault recordings against 240 healthy) and future faults may be types we never recorded. The healthy-only approach reached about 95 % precision and recall in last year's work. The supervised model and the simpler models remain as comparison baselines |
| D-06 | Joint entry records: one record per location per round covering all five conditions, with a 2 of 3 vote across time windows | Scoring each condition independently; a single score per run with no vote | Team decision of 09/30/2026: one label per location matches how a fault exists physically, and the vote stops one noisy window from grounding a healthy drone |
| D-07 | Store runs as WAV and CSV files with a JSON metadata sidecar on the laptop's encrypted disk; the test plan workbook stays the source of truth for labels | SQLite database; cloud storage bucket | The existing loaders (librosa, pandas) read these files directly, the format matches Progress Report 3, and local storage meets the privacy constraint. Raw data stays out of git as the repository already does |
| D-08 | Adopt the Progress Report timing: C1 to C5 at 30 s each, verdict within 3 min | Keep the 20 s recording and 60 s verdict from US-01 / AC-01.1 | Five conditions are needed to build joint entries, and they reflect the planned data collection. US-01 and AC-01.1 will be updated in Week 9, and the battery budget is checked in Test Plan 1A |
| D-09 | Record all four locations at once, or one at a time: **pending** Test Plan 1B (Week 7) | Simultaneous recording (about 2.5 min per drone); one location at a time (about 10 min per drone) | Not decided yet. D0 supports both: C3 sets `motor_count` and `motor_instance` on I3, and C4 always stores data per location |

**Open items carried into D1:** microphone type (analog vs I2S) and achievable sample rate; vibration sample rate (the current logger at about 50 Hz is too low for rotor frequencies); number of ESP32s and time sync across eight channels; the exact PX4 motor test command; how PX4's arming check reads the verdict (I14); whether ESC RPM telemetry is available.
