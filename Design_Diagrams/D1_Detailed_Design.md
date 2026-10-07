# Design D1: Detailed System Design, Part 1

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration\
**Team:** AeroSense: Abhishek Chandra, Taha Momayiz, Muslim Khzir\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Assignment:** #6, Detailed System Design, Part 1 (Design D1), Fall 2026\
**Repository:** https://github.com/Capstone-UAV/ML-diagnostics, folder `Design_Diagrams/` (beside D0, which is unchanged)

Figure source: `D1_Data_Model.drawio` (open and edit in draw.io desktop or at app.diagrams.net). Exported image: `D1_Data_Model.png`. Document source: `D1_Detailed_Design.md`.

## 1. Header, Scope, and Conventions

**Title:** AeroSense: Acoustic-Based UAV Health Monitoring & Flight System Integration

**Goal statement:** Before every flight, spin the quadcopter on a test stand, record acoustic and vibration signatures at each motor location (L1 to L4), and return a GO / NO-GO per location from a model trained only on healthy hardware.

**Scope:** This document details D0 components **C4 Run Recorder** (which holds the data model and data store D1), **C5 Feature Extractor**, and **C6 Anomaly Scorer & Verdict** (whose scoring algorithm, if slow or wrong, breaks the product); C1 Sensor Acquisition Node, C2 Stream Ingest, C3 Test Run Controller, C7 Model Trainer, and C8 Operator Console are deferred to D2.

**Conventions** (used by the data model figure and repeated in its legend):

| Element | Meaning |
|-------------|---------------------------|
| Box with a header bar | One entity, stored as one table in the catalog. The header names the entity and which component writes it |
| Header color and tag | Blue **C4**: written by the Run Recorder. Green **C6**: written by the Anomaly Scorer. Yellow **E3**: reference rows imported from the test plan workbook over I10, read-only after import. Gray dashed **C7**: model registry D2, written by the Model Trainer and read-only here. The tag text repeats the meaning, so the figure reads the same in grayscale |
| Lines inside a box | Only the attributes that drive behavior, not every column. Type after the name; `{a, b}` is an enum; units are in the name (`_s` seconds, `_v` volts, `_pct` percent, `_hz` hertz); TIMESTAMP is ISO 8601 UTC; *(null)* marks an optional value |
| **PK**, **FK**, **PK FK** | Primary key; foreign key with an arrow to the parent entity; a column that is both |
| *[UQ1]*, **[IX]**, **[IX1]** | Columns marked *[UQ1]* are unique together; **[IX]** marks a secondary index (columns sharing a number form one composite index). Every index is justified in Part 2 |
| Line between boxes | A relationship, drawn from the parent (the "one" side) to the child (the side holding the FK). The italic verb reads parent to child |
| Cardinality | Drawn at **both ends, twice**: a crow's-foot marker (bar = exactly one, circle = zero, crow's foot = many) and the exact range as text (`1`, `0..1`, `0..*`, `0..4`, `1..2`, `4`). The text is authoritative where the marker can only say "many" |

Requirement IDs cited below come from the Week 4 user stories (US-01 to US-05), use cases (UC-01, UC-02), and acceptance criteria (AC-01.1 to AC-02.3), and from the D0 interface table (I1 to I16) and decision log (D-01 to D-09).

**What changed since D0** (D0 is not edited; these refinements take effect from D1):

| # | Change | Why | Compatibility |
|---|----------|-----------|----------|
| D-10 | Metadata about hardware, runs, recordings, and verdicts moves into an SQLite catalog file; signal samples stay as WAV and CSV files | The leakage rule, the "exactly one file per location" rule, and per-split counts need constraints and joins that JSON sidecar files cannot enforce (Part 2) | D-07 stands for the samples; `run.json` is still written, so I11 is unchanged |
| D-11 | I12 shapes fixed: `mel` is `float32[4][5][3][128][247]`, `vib` is `float32[4][5][3][384]` | D0 left T and F to D1 (Part 3, Algorithm A) | Fills a placeholder |
| D-12 | The window score is defined as the maximum, over the five conditions, of the condition-normalized reconstruction error; `threshold.json` (I16) gains `cond_median[5]` | Keeps a fault that shows in only one condition from being averaged away (Part 3) | New field added; old fields keep their meaning |
| D-13 | C4 and C6 refuse requests with a typed error code instead of a free-text `reason` or a null | Callers branch on a code (Part 5) | `RunAck` (I9) loses `accepted` and `reason`; `VerdictRecord` (I13) gains `schema_version`, `reason.code`, `fc_delivery`, `scoring_ms` |

<div class="landscape">

## 2. Data Model (D1 Diagram)

![D1 data model: entities, key attributes, and relationships of the C4 catalog and C6 results](D1_Data_Model.png)

**Store choice: relational, in two parts.** All rows in the figure live in one **SQLite** database file (`catalog/aerosense.db`) on the lab laptop's encrypted disk, and the samples live beside it as `runs/<run_id>/L#_mic.wav` and `L#_vib.csv`, found through `SIGNAL_FILE.path`. We chose a relational model because the data is relational: 12 entities linked by 13 foreign keys, and the rules that protect the dataset are relational constraints (a recording's split must agree with the hardware installed at its location; one file per location per condition; one verdict per run per model). A relational database enforces them on every write, including writes from a buggy script, and answers "how many Train files per condition" with a query rather than a directory crawl. We did not need a server database: C4 is the only writer of recording rows and C6 the only writer of verdict rows, everything runs on one machine, and the catalog stays under 10,000 rows (about 5 MB) at our realistic size. A simpler store (JSON sidecars plus the workbook, our D0 plan in D-07) was rejected for metadata only. It cannot reject a duplicate File ID or a test-only motor in a Train file at write time, and the workbook cannot be updated safely while a run is recording. Bulk samples stay out of the database because the existing loaders (librosa, pandas) read WAV and CSV directly, and BLOBs would double the catalog's size for no query benefit.

</div>

**Structural decisions**

| # | Decision | Why | Requirements |
|---|----------|---------------------------|------|
| S1 | **INSTALLATION is an entity**, not motor and prop columns on RECORDING | Hardware to setup is many-to-many (MH1 is used in Setups 1 to 6; each setup holds 8 parts), and the link has its own facts: location, class, and split. An associative entity states each placement once. Copying it onto all 25 recordings of Setup 1 would let one mistyped row drift from the rest | US-03, UC-02 step 2, I10 |
| S2 | **Split lives on INSTALLATION (per location), not on RUN or SETUP** | In Setups 1 and 2, the same physical run records Train files at L1 to L3 and Test files at L4 (MH4 + PH4 holdout). A per-run split cannot express that | US-03, AC-02.2 |
| S3 | **`split` and `class` are copied onto RECORDING at admission** (deliberate denormalization) | They freeze the label at the moment of recording, so a later edit to the workbook cannot silently move a recorded file between splits. They also label pre-flight recordings, which have no installation. The trigger `trg_no_leak` checks the copied values against HARDWARE_ITEM on insert | AC-02.1, AC-02.3, I15 |
| S4 | **CONDITION is an entity**, not a text column | Each condition has its own attributes (throttle profile, duration, motors spinning) that are still being finalized (the workbook marks C1 to C5 "Final? No"). One row per condition means a change lands in one place, and the foreign key rejects a typo such as "C6" | UC-01 step 4, D-08 |
| S5 | **SEGMENT sits between RUN and RECORDING**; RUN to SEGMENT is one-to-many (0..5) | A pre-flight run spins through all five conditions in one sequence, while the dataset plan names each condition and round separately (`S1-C1-R1`). SEGMENT lets both modes share one schema, and stores `start_s` and `end_s` explicitly because the scoring algorithm cuts its windows from them. Zero segments means the run aborted during self-check | UC-01 E1 to E3, UC-02, I11 |
| S6 | **SIGNAL_FILE is an entity** (1..2 per RECORDING), not two path columns | Each channel has its own sample rate, clipping percentage, gap count, and checksum. QC rejects per channel ("M1 clipped", AC-02.3). One microphone and one vibration sensor per location (D-03) gives 1..2: one if a sensor was not fitted, as in TP1A | AC-02.1, AC-02.3, D-03 |
| S7 | **RUN to VERDICT is one-to-many**, unique on (run_id, model_version), not one-to-one | Re-scoring archived runs with a new model is how we compare models for AC-01.3, without overwriting the verdict the operator saw. Repeating a scoring call returns the stored row instead of creating a second one | US-04, AC-01.3 |
| S8 | **LOCATION_SCORE is a child entity (0..4 rows), but the three window scores are columns** | Locations are queried ("how often was L2 flagged?") and their count varies (four for a SAFE or FAULT verdict, none for INCOMPLETE). The window count is fixed at exactly 3 by the 2-of-3 vote (D-06), and windows are never queried one at a time | US-02, AC-01.2, D-06 |
| S9 | **Hardware IDs are immutable**: a part that gets damaged is re-registered under a new ID (for example PH2 becomes PF3) | `train_eligible` never flips under recordings that were already admitted as Train, so a past admission can never become a leak after the fact | US-03, AC-02.2 |
| S10 | **MODEL_VERSION is a read-only copy of D2's `threshold.json`** | Each verdict points at the exact model and threshold that produced it, and C6 can refuse features whose `feature_config_hash` differs from the loaded model's | I16, UC-01 precondition 4 |

**Indexes, uniqueness, and what is deliberately not indexed**

| Index or constraint | Query or rule it serves | Why |
|----------|----------|------------------|
| **[IX]** RECORDING (split, class) | Train manifest export (Algorithm B, I15) and per-split file counts (UC-02 step 6) | Called every time a run is accepted or a model is trained; it reads only the matching rows instead of the whole table |
| **[IX1]** RUN (airframe_id, ended_at) | `latest_verdict(airframe_id)`: has this airframe passed within 15 minutes? | Newest-first range scan on one airframe, on the path the flight controller check depends on (US-04, AC-01.1) |
| **[IX]** SEGMENT (physical_run_id) | UC-02 step 1 selects a planned run by its physical run ID; Algorithm B rule R5 detects a repeat of the same ID | Lookup by a human-typed key |
| *[UQ1]* RECORDING (segment_id, location) | "Exactly one audio and one vibration file per location" | AC-02.1, enforced by the database instead of by convention |
| *[UQ1]* SEGMENT (run_id, cond_id) | A condition appears at most once per run | Keeps the window algorithm's input well-defined (Part 3) |
| *[UQ1]* VERDICT (run_id, model_version) | Repeating a scoring call is idempotent | S7 |
| Trigger `trg_no_leak` on RECORDING insert | Rejects split = Train unless class = healthy and both installed parts are `train_eligible` | Third leakage guard after C4's admission check and C7's manifest re-check (AC-02.2, I15) |
| **Not indexed:** `SIGNAL_FILE.path`, `sha256`, every score column | Never used as a search key | At fewer than 10,000 rows a full scan takes under a millisecond, and fewer indexes keep inserts cheap while a run is recording |

**Size, realistic and at 100 times.** The plan holds 280 files (150 HTrain, 90 HTest, 20 MTest, 20 PTest) in 70 physical runs; at about 100 pre-flight tests a semester (20 recordings each), the catalog holds about 2,300 recordings and 4,600 signal files: about 5 MB of SQLite and about 5 GB of samples (about 2.1 MB per location per condition). At 100 times that, the catalog is still small for SQLite (about 460,000 signal file rows, all indexed lookups well under a millisecond), but samples reach about 500 GB, so the disk is the limit, not the database. The plan for that case is to move pre-flight samples older than 30 days to the lab's OneDrive archive and keep their catalog rows. No schema change is needed.

## 3. Core Algorithms

Two computations break the product if they are slow or wrong. **Algorithm A** decides whether a drone flies. **Algorithm B** decides whether a recording may teach the model what "healthy" means; if it is wrong, every metric we report is inflated by leakage and the model in Algorithm A is untrustworthy.

### 3.1 Algorithm A: Per-location anomaly scoring with a 2-of-3 window vote (C5 then C6)

**1. What it is and the problem it solves.** It turns one pre-flight run (four locations, five conditions C1 to C5, 30 s each) into one verdict: SAFE TO FLY, FAULT DETECTED with the flagged locations named, or TEST INCOMPLETE with a reason. It must catch a damaged propeller or motor at the right location (US-01, US-02, AC-01.2, AC-01.3) without grounding healthy drones (AC-01.3 allows at most 10 % false alarms), and must finish within the 10 s scoring budget (I13).

**Procedure** (written so a teammate can implement it; all constants are in `feature_config`, whose SHA-256 is `feature_config_hash`):

1. *Validate the bundle (C5).* Read `run.json`. Require `status = OK`, all five conditions present once, every condition at least 27.0 s long, and a microphone WAV for every location. Any failure ends the algorithm with TEST INCOMPLETE and the reason code from the edge-case table.
2. *Cut windows (C5).* For each location L and condition c, take microphone samples from `start_s + 3` to `start_s + 27` (skipping 3 s of spin-up), resample 20 kHz to 16 kHz (polyphase, up 4, down 5), and split into three consecutive 8 s windows w = 1, 2, 3.
3. *Features (C5).* For each window, compute a mel power spectrogram (`n_fft` 2048, hop 512, no centering, 128 mel bands up to 8 kHz). That gives exactly **T = 247** frames: 1 + (128,000 − 2,048) / 512. Convert to dB (10·log10(P + 1e−10)), clip to the fixed range `[db_lo, db_hi]` taken from the Train set (1st and 99th percentiles), and scale to [0, 1]. Vibration (C5 only, not used in the verdict until the vibration model is validated): Welch PSD of each axis, 128 bins after dropping DC, giving **F = 384**.
4. *Reconstruction error (C6).* Cut each 128 × 247 window into K = 8 sub-windows of 44 frames with stride 29 (7 × 29 + 44 = 247, so the sub-windows tile the window exactly). Run the healthy-only 1D CNN autoencoder on all 480 sub-windows of the run in one batch, take the mean squared error of each, and average the 8 per window: E(L, c, w).
5. *Normalize per condition.* r(L, c, w) = E(L, c, w) / m_c, where m_c (`cond_median`) is the median healthy error for condition c from model calibration. This removes the fact that a loud 75 % throttle condition reconstructs worse than a quiet 35 % one.
6. *Combine conditions.* J(L, w) = max over c of r(L, c, w). Window score S(L, w) = J(L, w) / E95, where E95 is the 95th percentile of J over healthy calibration windows computed the same way (C7, D2). S is unitless; S > 1 means "less healthy than 95 % of healthy windows".
7. *Vote.* `windows_over(L)` = number of windows with S(L, w) > 1.0 (strict). A location is flagged when `windows_over(L)` ≥ 2.
8. *Verdict.* If any location is flagged, the verdict is FAULT DETECTED and `verdict_text` lists the flagged locations in L1 to L4 order ("FAULT DETECTED: L2"). Otherwise it is SAFE TO FLY. Comparisons use unrounded values; scores are rounded to 2 decimals for display only.
9. *Persist, then deliver.* Write the VERDICT and four LOCATION_SCORE rows in one transaction, append the record to `verdicts.jsonl`, then send it to the flight controller (I14).

**2. Inputs and outputs (exact types).**

| | Name | Type |
|---|------|------|
| In | `run_id` | `str`, an existing RUN with `status = OK` |
| In | `RunBundle` (I11) | `run.json` plus `L#_mic.wav` (PCM 16-bit mono, 20 kHz) per location |
| In | Model (I16) | `model.pt` (PyTorch state dict, about 163,000 parameters) and `threshold.json {model_version: str, e95: float, cond_median: float[5], feature_config_hash: str(64 hex), train_manifest_sha256: str(64 hex), created: ISO 8601}` |
| Internal | `FeatureSet` (I12) | `mel: float32[4][5][3][128][247]` in [0, 1]; `vib: float32[4][5][3][384]` (log10 PSD); `feature_config_hash: str` |
| Out | `VerdictRecord` (I13) | `verdict: enum {SAFE_TO_FLY, FAULT_DETECTED, TEST_INCOMPLETE}`; per location `window_scores: float[3]` (unitless), `windows_over: int 0..3`, `flag: bool`; full shape in Part 5 |

**3. Expected complexity at realistic size and at 100 times.** The work is linear in the number of windows: O(L × C × W × K × (44 × Σ k·c_in·c_out)), with L = 4 locations, C = 5 conditions, W = 3 windows, and K = 8 sub-windows.

| Step | Realistic size (one run) | Estimated time on the lab laptop CPU |
|------|----------------|-----------------|
| Read and resample audio | 20 WAV files, 24 MB, 12 million samples | under 0.5 s |
| Mel spectrograms | 60 windows × 247 frames: about 1.7 GFLOP of FFT plus 3.9 GFLOP of mel projection | 0.2 to 0.5 s |
| Autoencoder | 480 sub-windows × 7.2 million multiply-adds = 3.4 G multiply-adds (about 6.9 GFLOP) | 0.1 to 0.4 s |
| Vote and verdict | 12 comparisons | negligible |
| **Total** | Feature tensor 7.6 MB in memory | **about 1 to 2 s, against a 10 s budget** (model loaded once at start-up, about 1 s) |

These are estimates from operation counts, not measurements. We will measure them in Week 8 by replaying recorded runs through C5 and C6, and we will not tune anything before then. **At 100 times the data** (for example re-scoring an archive of 100 runs after retraining, or 100 times the windows), the cost grows linearly to about 2 to 3 minutes and 760 MB if every run were held at once. That does not matter for the verdict path: a single pre-flight test cannot grow 100 times, because battery capacity bounds recording length, and batch re-scoring runs offline, one run at a time, so memory stays at about 8 MB.

**4. Why this one rather than the alternatives.**

| Alternative | What goes wrong for us | Decision |
|---------|----------------------|------|
| Average the raw errors over the five conditions | The loudest condition dominates, and a propeller imbalance that is clearest at low speed (C1) or in the sweep (C4) is diluted to one fifth | Rejected |
| A separate E95 per condition, flag if any condition exceeds it | Five independent 5 % chances give up to 1 − 0.95⁵ = 23 % false alarms per window | Rejected |
| **Chosen: maximum of condition-normalized errors, with E95 calibrated on that same maximum** | Single-condition faults stay visible, and S > 1 still means exactly a 5 % per-window healthy exceedance because the threshold is fitted to the statistic actually used | Chosen |
| One score per run, no windows and no vote | One transient (a door slam, a cable knock) grounds a healthy drone (D-06) | Rejected |
| Supervised fault classifier; Isolation Forest or One-Class SVM | Only 40 fault files, and future faults may be types we never recorded (D-05) | Kept as comparison baselines in C7 |
| Per-spectrogram min-max scaling (as in the current `audio_features.py`) | Erases absolute loudness, so a damaged propeller that is simply louder looks normal | Replaced by the fixed Train-set dB range (requires fixed microphone gain) |

False-alarm check for the vote: with p = 0.05 per window and independent windows, a healthy location is flagged with probability 3p²(1 − p) + p³ = 0.73 %, so a four-location drone with probability about 2.9 %. If the windows of one location were fully correlated, that would rise to 18.5 % per drone. The real value lies between these and is measured on the 90 HTest files. If it exceeds AC-01.3's 10 %, the percentile is a C7 calibration parameter; changing it is a new model version, not a code change.

**5. Edge cases.**

| Case | Behavior | Tied to |
|------|----------|---------|
| Empty input: no segments, a missing condition, or a missing location file | TEST INCOMPLETE with `FEATURE_MISSING_CONDITION` or `FEATURE_MISSING_FILE`. The algorithm never scores four of five conditions, because E95 was calibrated on five | I11, UC-01 E1 to E3 |
| A condition shorter than 27 s (motors stopped early) | TEST INCOMPLETE, `CONDITION_TOO_SHORT`; no partial vote | I11, AC-01.4, AC-01.5 |
| Silent or flat window (microphone unplugged after C2's check) | Window RMS below the noise floor gives TEST INCOMPLETE, `CHANNEL_SILENT`, naming the channel ("M3") | AC-01.4, I7 |
| Run marked DEGRADED or REJECTED by C4 | Refused before any computation: `RUN_NOT_OK` | I8, AC-02.3 |
| NaN or infinity in a feature, or wrong tensor shape | TEST INCOMPLETE, `FEATURE_INVALID` | I12 |
| Model's `feature_config_hash` differs from C5's | TEST INCOMPLETE, `MODEL_MISMATCH`; no scoring with the wrong features | I16 |
| Ties: S exactly 1.0 | Not over (strict >), matching AC-01.1's "at or below 1.0" for a pass. Ties inside the maximum over conditions do not change the value | AC-01.1 |
| Exactly one window over at a location | Not flagged; `windows_over = 1` is stored and shown, and the drone can still be SAFE | D-06 |
| All four locations flagged | Still FAULT DETECTED (fail safe), with the added reason `ALL_LOCATIONS_FLAGGED: check microphone gain and room noise`, because a systemic cause is more likely than four simultaneous faults | US-02, AC-01.6 |
| Duplicate call for the same run and model | Returns the stored verdict (unique on run_id, model_version); the flight controller is not sent a second message | S7 |
| Scoring exceeds `timeout_s` | TEST INCOMPLETE, `SCORING_TIMEOUT`; nothing is sent to the flight controller | I13 |
| Too little data to calibrate E95 | 150 HTrain files give only 30 joint entries (90 windows), so the 95th percentile rests on the top 4 or 5 values. C7 uses leave-one-round-out calibration (D2), and the measured false-alarm rate on HTest is the acceptance check | AC-01.3 |

### 3.2 Algorithm B: Split admission and leakage guard (C4)

**1. What it is and the problem it solves.** It decides, before the motors spin and again before files are counted, whether a planned run's recordings may enter the dataset, and in which split. The healthy-only model is meaningful only if no test-only part (MH4, PH4, MF1, MF2, PF1, PF2) and no faulty part ever reaches the Train split. One leaked file makes the reported 90 % detection and 10 % false-alarm figures meaningless (US-03, AC-02.2, AC-01.3). The same algorithm rejects poor-quality recordings (AC-02.3) and exports the Train manifest that C7 trains on (I15).

**Procedure.**

1. *Before spinning (`begin_run`).* For each location in the request, in L1 to L4 order, evaluate every rule and **collect all failures** before answering, so the researcher fixes everything in one pass:
   - **R1, plan present:** a plan row exists for (setup, round, condition, location), and its fields are valid enum values.
   - **R2, hardware matches:** the installed motor and propeller confirmed by the researcher equal the plan's (UC-02 step 3).
   - **R3, known parts:** both IDs exist in HARDWARE_ITEM.
   - **R4, no leakage:** if split = Train, then class = healthy and both parts have `train_eligible = true`.
   - **R5, labels consistent:** class `healthy` needs two healthy parts; `prop_fault` needs a faulty propeller on a healthy motor; `motor_fault` the reverse.
   - **R6, not a duplicate:** no ACCEPTED recording already exists for this physical run ID and location, unless `redo = true`, in which case the earlier attempt is marked SUPERSEDED.

   Any failure refuses the whole run: nothing is written and C3 does not spin the motors.
2. *After stopping (`finalize_run`).* For every signal file: clipping at most 1.0 % of samples, frame gaps at most 1.0 %, sample count within 1 % of `duration_s × fs_hz`, and SHA-256 recorded. Files that fail are moved to `rejected/` and their plan row returns to Not Recorded (AC-02.3). Passing recordings are inserted with `split` and `class` frozen from INSTALLATION, and the database trigger `trg_no_leak` re-checks R4 on the insert.
3. *Manifest export (`export_train_manifest`).* Select ACCEPTED recordings with split = Train and class = healthy through the (split, class) index, re-hash each file and compare with the stored SHA-256, sort by `file_id`, write the CSV, and return the SHA-256 of the CSV bytes. C7 refuses any manifest whose rows break R4 (I15, second guard).

**2. Inputs and outputs.** Input: `BeginRunRequest` (Part 5) with `installed: dict[Location, {motor_id: str, prop_id: str}]`, plus the imported tables HARDWARE_ITEM, SETUP, INSTALLATION, and CONDITION. Output: either an accepted `RunAck` with the planned `file_ids`, or an `AeroSenseError` whose `details.offending` is a `list[{location: str, hw_id: str, rule: str}]`, for example `[{"location": "L4", "hw_id": "MH4", "rule": "R4"}]`. The manifest is a CSV with columns `file_id, path, location, condition, motor_id, prop_id, split, class, sha256`.

**3. Complexity.** Admission is O(L) dictionary or primary-key lookups with L ≤ 4: microseconds. QC is O(n) in samples: 2.4 million microphone and 360,000 vibration samples per segment, about 10 ms with NumPy. Export is O(log N + k) for the indexed query plus O(bytes) for re-hashing: 150 Train recordings is about 330 MB, under 1 s. **At 100 times** (15,000 Train recordings, about 33 GB), admission and the query are unchanged, but re-hashing takes about a minute. That is acceptable for a step that runs once per training job. If it ever matters, we would re-hash only files whose size or modification time changed. We are not building that now.

**4. Why this one rather than the alternatives.** *Checking leakage only at training time (C7)* catches the error after the motors have spun, battery and session time are spent, and the hardware may already be reconfigured, so the run cannot be fixed. *Trusting the File ID prefix ("HTrain")* treats a label as proof: an MH4 mistakenly installed at an HTrain location produces a correctly named, leaked file, which is exactly AC-02.2. *Random file-level splitting* puts the same motor and propeller pair in both Train and Test, which inflates accuracy. We split by hardware identity, as the test plan does. The chosen design checks at three points: C4 code before the run, the database trigger on insert, and C7 on the manifest. The extra cost is a few lines per check.

**5. Edge cases.**

| Case | Behavior | Tied to |
|------|----------|---------|
| Empty request (no locations) or no plan row | Refused, `PLAN_ROW_MISSING`; nothing written | UC-02 E1 |
| Test-only part at a Train location (MH4 at L4) | Refused, `LEAKAGE_TEST_ONLY_PART`, naming "MH4" and "L4"; Train gains 0 files | AC-02.2 |
| Several problems at once | All are reported in one error, in L1 to L4 order | UC-02 step 3b |
| Unknown part ID (typo "PH5") | Refused, `UNKNOWN_PART` | R3 |
| Duplicate physical run ID | Refused, `DUPLICATE_RUN`, unless `redo = true`; superseded files are kept for audit but excluded from every count | AC-02.1 |
| Mixed splits inside one physical run (Setups 1 and 2) | Allowed: the split is per location (S2) | US-03 |
| Clipping over 1 % on one channel | That recording is REJECTED and moved; the plan row returns to Not Recorded; other locations are kept | AC-02.3 |
| A file changed on disk after admission | Export fails with `CHECKSUM_MISMATCH`, naming the file | I15 |
| Known limitation, acoustic crosstalk | In Setups 1 and 2, L1 to L3 microphones can hear the holdout MH4 + PH4 spinning at L4. The guard is per location by design; TP1B (Week 7) measures how much a neighbor leaks into each microphone, and if it is significant the team will revise Setups 1 and 2 (D-09) | D-09, TP1B |

## 4. Build-versus-Reuse Decisions

Each candidate was checked for maturity, license, performance, and fit before being chosen. Licenses were checked for internal academic use; we do not redistribute the station's software.

| Piece (component) | Build or reuse | Library or service | License | Maturity, performance, and fit check | One-line reason |
|-----------|------|-----------|---------|------------------------------|--------------------|
| Metadata catalog, constraints, trigger (C4) | Reuse | SQLite through Python's built-in `sqlite3` | Public domain | Over 20 years in production; ACID; single-writer fits C4; no server | Gives constraints, indexes, and transactions for free |
| Schema (tables, keys, trigger) (C4) | Build | none | ours | About 150 lines of SQL | Specific to our hardware and split rules |
| Workbook import (C4, I10) | Reuse | pandas + openpyxl | BSD-3-Clause; MIT | Both already used in the repository (`round_data_loader.py`, `build_round3_plan.py`) | Do not hand-parse .xlsx |
| WAV read and write (C4, C5) | Reuse | soundfile (bundles libsndfile) | BSD-3-Clause (libsndfile LGPL-2.1, used unmodified as a shared library) | Reads 16-bit PCM directly into NumPy, faster than decoding in Python | Do not hand-roll file formats |
| Admission rules and leakage guard (C4) | Build | none | ours | O(L) lookups (Part 3) | The core of our data integrity; no library knows our rules |
| QC checks: clipping, gaps, SHA-256 (C4) | Build, on reused parts | NumPy; `hashlib` (standard library) | BSD-3-Clause; PSF | Vectorized, about 10 ms per segment | Thin glue around mature primitives |
| Timestamps and durations (all) | Reuse | `datetime` with UTC, ISO 8601 (standard library) | PSF | Correct time-zone handling | Never hand-roll date parsing |
| Sorting and ordering (all) | Reuse | Python `sorted`, SQL `ORDER BY` | PSF; public domain | Stable O(n log n) | Never hand-roll sorting |
| Resampling 20 to 16 kHz (C5) | Reuse | SciPy `signal.resample_poly` | BSD-3-Clause | Polyphase anti-aliasing filter, tens of ms per run | Correct filtering is easy to get wrong |
| Mel spectrogram (C5) | Reuse | librosa | ISC | The standard audio-analysis library since 2015; already used by our replication code; matches Papers 1 and 2 | Keeps features comparable with prior work |
| Window cutting, normalization, feature hash (C5) | Build | none | ours | About 80 lines | Defines our I12 contract |
| Autoencoder runtime (C6) | Reuse | PyTorch (CPU) | BSD-3-Clause | Governed by the PyTorch Foundation (Linux Foundation); 0.1 to 0.4 s per run (Part 3) | Mature, and the team has used it (Part 6) |
| Autoencoder architecture (C6, C7) | Build (port) | none | ours | Port of the 7-layer Conv1D model in `Final_Autoencoder_Arizona.py` from Keras to PyTorch | Architecture already validated at about 95 % precision and recall |
| Scoring, normalization, 2-of-3 vote (C6) | Build | none | ours | Linear, negligible cost | It is the product's decision rule |
| Request and response validation (C4, C6) | Reuse | pydantic v2 | MIT | Typed models that serialize to the JSON in Part 5; Rust core, microseconds per message | Enforces the API contract at run time |
| Verdict to flight controller (C6, I14) | Reuse | pymavlink | LGPL-3.0, used unmodified | Reference Python MAVLink implementation from the MAVLink project; shared with C3 | Do not hand-roll a protocol |
| Tests (all) | Reuse | pytest | MIT | Ubiquitous; replayed-run fixtures | Lets each stage be tested alone (D0 pipeline) |

## 5. API Contract

C4, C5, and C6 run in one Python process on the lab laptop, so their API is a set of **in-process Python methods**. There is deliberately **no network endpoint** (security constraint, D0 Part 6). Every request and response is a pydantic model that serializes to exactly the JSON shown. **Units:** times are ISO 8601 UTC strings, durations in seconds (`float`), voltages in volts, percentages 0 to 100, scores unitless. **Errors:** every failure raises `AeroSenseError {schema_version: str, code: str, message: str, retryable: bool, details: object}`. No method returns `None` to signal failure. Problems with the *recorded data* during scoring are not errors: they are a valid TEST_INCOMPLETE verdict, which the operator must see and which must be logged.

### 5.1 `RunRecorder.begin_run(req: BeginRunRequest) -> RunAck` (C4, I9 START)

| Input | Type | Required | Valid range |
|------|------|----------|-------------|
| `schema_version` | `str` | yes | Major version `1` (for example "1.0") |
| `run_id` | `str` | yes | `^[A-Z0-9][A-Z0-9-]{5,39}$`; not already used |
| `mode` | `enum` | yes | `PREFLIGHT` or `DATASET` |
| `airframe_id` | `str` | yes | An AIRFRAME with `active = true` |
| `conditions` | `list[str]` | yes | 1 to 5 unique items from C1 to C5, in run order; PREFLIGHT requires exactly C1 to C5 |
| `setup_id` | `str` | if DATASET, else must be null | S1 to S6 |
| `round` | `int` | if DATASET, else must be null | 1 to SETUP.rounds_planned |
| `installed` | `dict[str, {motor_id: str, prop_id: str}]` | if DATASET | Keys L1 to L4, 1 or 4 entries (D-09) |
| `redo` | `bool` | optional, default `false` | `true` supersedes an earlier attempt with the same physical run IDs |

**Output `RunAck`:** `{schema_version: str, run_id: str, run_status: "OPEN", run_dir: str (relative path), physical_run_ids: list[str] (empty in PREFLIGHT), file_ids: dict[cond_id, dict[location, str]], free_disk_gb: float (GB)}`.
**Errors:** `INVALID_ARGUMENT`, `SCHEMA_VERSION_UNSUPPORTED`, `UNKNOWN_AIRFRAME`, `PLAN_ROW_MISSING`, `HARDWARE_MISMATCH`, `UNKNOWN_PART`, `LEAKAGE_TEST_ONLY_PART`, `LABEL_INCONSISTENT`, `DUPLICATE_RUN`, `STORAGE_LOW`.

### 5.2 `RunRecorder.finalize_run(run_id: str, outcome: str, abort_reason: str | None = None) -> RunSummary` (C4, I9 STOP or ABORT)

| Input | Type | Required | Valid range |
|------|------|----------|-------------|
| `run_id` | `str` | yes | An OPEN run |
| `outcome` | `enum` | yes | `STOP` or `ABORT` |
| `abort_reason` | `str` | yes if ABORT, else must be null | 1 to 200 characters, for example "low battery 13.8 V" |

**Output `RunSummary`:** `{schema_version: str, run_id: str, status: enum {OK, DEGRADED, REJECTED, ABORTED}, segments: list[{cond_id: str, start_s: float, end_s: float}], recordings: list[{file_id: str, location: str, cond_id: str, qc: enum {ACCEPTED, REJECTED}, clip_pct_max: float (%), gap_pct: float (%)}], reasons: list[str], counts_by_split: {Train: int, Val: int, Test: int}}`. Calling it again with the same outcome returns the same summary. If no call arrives within 200 s of START, C4 finalizes the run itself as ABORTED.
**Errors:** `INVALID_ARGUMENT`, `RUN_NOT_FOUND`, `RUN_ALREADY_FINAL` (a different outcome was already recorded), `STORAGE_WRITE_FAILED`.

### 5.3 `RunRecorder.export_train_manifest(out_path: str) -> ManifestResult` (C4, I15)

| Input | Type | Required | Valid range |
|------|------|----------|-------------|
| `out_path` | `str` | yes | A new `.csv` path under `exports/`; never overwrites |

**Output `ManifestResult`:** `{schema_version: str, path: str, rows: int (≥ 1), sha256: str (64 hex), counts_by_condition: dict[cond_id, int], counts_by_location: dict[location, int], excluded: {rejected: int, superseded: int}}`.
**Errors:** `INVALID_ARGUMENT`, `EMPTY_MANIFEST`, `CHECKSUM_MISMATCH`, `LEAKAGE_DETECTED` (defensive; it means the trigger was bypassed).

### 5.4 `Scorer.score_run(run_id: str, deliver_to_fc: bool = True, timeout_s: float = 10.0) -> VerdictRecord` (C5 and C6, I11 to I13)

| Input | Type | Required | Valid range |
|------|------|----------|-------------|
| `run_id` | `str` | yes | An existing RUN; PREFLIGHT, or DATASET for offline evaluation |
| `deliver_to_fc` | `bool` | optional, default `true` | Must be `false` for DATASET runs |
| `timeout_s` | `float` | optional, default `10.0` | 1.0 to 60.0 seconds |

**Output `VerdictRecord`:**

| Field | Type and unit |
|-------|---------------|
| `schema_version`, `run_id`, `airframe_id` | `str` |
| `timestamp` | `str`, ISO 8601 UTC |
| `verdict` | `enum {SAFE_TO_FLY, FAULT_DETECTED, TEST_INCOMPLETE}` |
| `verdict_text` | `str`, begins with exactly "SAFE TO FLY", "FAULT DETECTED", or "TEST INCOMPLETE" (AC-01.6) |
| `per_location` | `list` of 4 objects `{location: str, window_scores: float[3] (unitless S), windows_over: int 0..3, flag: bool, hint: enum {prop, motor} or null}`; empty when TEST_INCOMPLETE |
| `conditions` | `list[str]`, C1 to C5 |
| `model_version`, `raw_path` | `str` |
| `reason` | `{code: str, message: str}` or null (null unless TEST_INCOMPLETE or ALL_LOCATIONS_FLAGGED) |
| `fc_delivery` | `{status: enum {DELIVERED, PENDING, FAILED, NOT_REQUESTED}, acked_at: str (ISO 8601) or null}` |
| `scoring_ms` | `int`, milliseconds |

`hint` stays null until a fault-type classifier passes validation; it never affects the verdict.
**Reason codes inside a TEST_INCOMPLETE verdict:** `FEATURE_MISSING_CONDITION`, `FEATURE_MISSING_FILE`, `CONDITION_TOO_SHORT`, `CHANNEL_SILENT`, `RUN_NOT_OK`, `FEATURE_INVALID`, `MODEL_MISMATCH`, `SCORING_TIMEOUT`.
**Errors (raised):** `INVALID_ARGUMENT`, `RUN_NOT_FOUND`, `MODEL_NOT_READY`.

### 5.5 `Scorer.latest_verdict(airframe_id: str, max_age_s: int = 900) -> LatestVerdict` (C6, US-04)

| Input | Type | Required | Valid range |
|------|------|----------|-------------|
| `airframe_id` | `str` | yes | A registered AIRFRAME |
| `max_age_s` | `int` | optional, default `900` (15 min) | 60 to 3,600 seconds |

**Output `LatestVerdict`:** `{schema_version: str, airframe_id: str, cleared: bool, why_not_cleared: enum {NO_VERDICT, STALE, FAULT, INCOMPLETE} or null, age_s: int or null (s), verdict: VerdictRecord or null}`. "No verdict yet" is `cleared = false, why_not_cleared = NO_VERDICT`, never a bare null.
**Errors:** `INVALID_ARGUMENT`, `UNKNOWN_AIRFRAME`.

### 5.6 Error codes

| Code | Raised by | When it happens | Retryable | What the caller does |
|------|-----------|-----------------|-----------|----------------------|
| `INVALID_ARGUMENT` | all | A field is missing, has the wrong type, or is out of range (`details.field` names it) | no | Fix the call; this is a caller bug |
| `SCHEMA_VERSION_UNSUPPORTED` | all | The request's major version differs from the component's | no | Upgrade the caller |
| `UNKNOWN_AIRFRAME` | begin_run, latest_verdict | The ID is not registered or not active | no | C8 re-prompts the operator (I1) |
| `PLAN_ROW_MISSING` | begin_run | No plan row for (setup, round, condition, location) | no | Fix the workbook and re-import |
| `HARDWARE_MISMATCH` | begin_run | The confirmed hardware differs from the plan | no | Swap the part or fix the plan (UC-02 E1) |
| `UNKNOWN_PART` | begin_run | A part ID is not in HARDWARE_ITEM | no | Register the part or fix the typo |
| `LEAKAGE_TEST_ONLY_PART` | begin_run | A test-only or faulty part is at a Train location | no | Correct the hardware or plan; motors do not spin (AC-02.2) |
| `LABEL_INCONSISTENT` | begin_run | The class disagrees with the parts' health | no | Fix the plan row |
| `DUPLICATE_RUN` | begin_run | The physical run ID was already accepted | no | Resend with `redo = true` if intended |
| `STORAGE_LOW` | begin_run | Less than 2 GB free on the data disk | yes, after cleanup | Archive old runs, then retry |
| `RUN_NOT_FOUND` | finalize_run, score_run | Unknown run ID | no | Caller bug |
| `RUN_ALREADY_FINAL` | finalize_run | A different outcome was already recorded | no | Read the existing summary |
| `STORAGE_WRITE_FAILED` | finalize_run | A disk write failed mid-run | yes | The run is ABORTED; C3 reports TEST INCOMPLETE |
| `EMPTY_MANIFEST` | export_train_manifest | 0 eligible Train recordings | no | Record Train runs first |
| `CHECKSUM_MISMATCH` | export_train_manifest | A file's SHA-256 changed since admission | no | Investigate; that file is excluded until re-admitted |
| `LEAKAGE_DETECTED` | export_train_manifest | A Train row breaks R4 (should be impossible) | no | Stop training; report a bug |
| `MODEL_NOT_READY` | score_run | No model is loaded, or loading failed (I16) | yes, after reload | C8 blocks TEST (UC-01 precondition 4) |

**Example request and response:** `score_run` for the AC-01.2 case, damaged propeller PF2 at L2.

Request:

```json
{"schema_version": "1.0", "run_id": "PF-2026-10-14-0931", "deliver_to_fc": true, "timeout_s": 10.0}
```

Response (`VerdictRecord`):

```json
{
  "schema_version": "1.0",
  "run_id": "PF-2026-10-14-0931",
  "airframe_id": "AS-QX-01",
  "timestamp": "2026-10-14T13:34:12Z",
  "verdict": "FAULT_DETECTED",
  "verdict_text": "FAULT DETECTED: L2",
  "per_location": [
    {"location": "L1", "window_scores": [0.71, 0.66, 0.74], "windows_over": 0, "flag": false, "hint": null},
    {"location": "L2", "window_scores": [1.42, 1.37, 0.96], "windows_over": 2, "flag": true,  "hint": null},
    {"location": "L3", "window_scores": [0.82, 0.79, 0.85], "windows_over": 0, "flag": false, "hint": null},
    {"location": "L4", "window_scores": [0.69, 0.92, 0.70], "windows_over": 0, "flag": false, "hint": null}
  ],
  "conditions": ["C1", "C2", "C3", "C4", "C5"],
  "model_version": "ae-1d-cnn-0.3.0",
  "raw_path": "runs/PF-2026-10-14-0931/",
  "reason": null,
  "fc_delivery": {"status": "DELIVERED", "acked_at": "2026-10-14T13:34:13Z"},
  "scoring_ms": 1480
}
```

**Example error response** (`begin_run` for the AC-02.2 case):

```json
{"schema_version": "1.0", "code": "LEAKAGE_TEST_ONLY_PART",
 "message": "Run refused: MH4 at L4 is test-only hardware, but the plan marks L4 as Train.",
 "retryable": false,
 "details": {"physical_run_ids": ["S1-C1-R1"], "offending": [{"location": "L4", "hw_id": "MH4", "rule": "R4"}]}}
```

**Versioning:** Every request, response, and error carries `schema_version` (semantic versioning, now 1.0), and C4 and C6 reject a request whose major version differs from their own with `SCHEMA_VERSION_UNSUPPORTED`. Adding an optional field or a new error or reason code is a minor change. Removing or renaming a field, changing a type or unit, narrowing a valid range, or changing what S > 1 means is a **breaking change** and bumps the major version. The model is versioned separately (`model_version`): retraining never changes the schema.

## 6. Technology Choices with Justification

Each paragraph covers the five criteria from class, labeled in brackets: **[Skill]** team skill fit, **[License]** licensing, **[Community]** community support, **[Perf]** performance, and **[Cost]** cost and hosting.

**Database: SQLite catalog plus WAV and CSV files (alternatives passed over: PostgreSQL, and JSON sidecars only).** [Skill] Abhishek designed and queried MySQL schemas as a full-stack engineer at UC's Office of Research, so plain SQL, keys, and indexes are familiar. SQLite needs no administration from Taha or Muslim, and Python's built-in `sqlite3` module means no new dependency. [License] SQLite is public domain, with no attribution or copyleft obligations. [Community] It is among the most widely deployed databases, is documented in depth, and its developers commit to supporting the file format through 2050, longer than our project or the lab's reuse of the dataset. [Perf] At our size (under 10,000 rows) every indexed lookup is under a millisecond. C4 is the only writer of run data, so SQLite's single-writer locking is no limitation, and transactions mean an abort mid-run never leaves half-registered recordings. [Cost] It is free, has no server, and lives in one file on the lab laptop's encrypted disk next to the samples, so it can be backed up with them. We passed over **PostgreSQL** because a database server adds an installation, a service account, and a listening port to a machine whose security constraint is to open none, for concurrency we do not need. We passed over **JSON sidecars only** (D0's D-07) because they cannot enforce uniqueness or the leakage rule at write time.

**Backend language and ML framework: Python 3.13 with NumPy, SciPy, librosa, and PyTorch (alternatives passed over: TensorFlow/Keras, and C++ with ONNX Runtime).** [Skill] All of the existing replication code is Python, and Abhishek writes Python daily (test automation as a research assistant, computer vision and graph neural network models at Zippedi, where YOLO and the PICK GNN are PyTorch code bases). One host language also lets Taha (C8) and Muslim (C2, C3) work in the same codebase and test suite. [License] Python (PSF), NumPy, SciPy, and PyTorch (BSD-3-Clause), and librosa (ISC) are all permissive. [Community] PyTorch is governed by the PyTorch Foundation under the Linux Foundation, and is the most common framework in current research code, including anomaly-detection examples we can compare against. librosa is the standard audio-feature library used by Papers 1 and 2. [Perf] Scoring a run takes an estimated 1 to 2 s on a laptop CPU (Part 3), against a 10 s budget; training the roughly 163,000-parameter autoencoder is a CPU-scale job (minutes per epoch at worst), so no GPU is required. [Cost] Free and already installed on the lab laptop; no hosted runtime. We passed over **TensorFlow/Keras**, even though `Final_Autoencoder_Arizona.py` uses it: we would have kept two deep-learning stacks for one 7-layer model, the team's recent experience is PyTorch, and the port is about 40 lines. We passed over **C++ with ONNX Runtime** because it would cut milliseconds we do not need, at the cost of the team's fastest language.

**Front end: a plain-text terminal console in Python (alternatives passed over: a Flask or Streamlit web dashboard, and a PyQt desktop GUI).** [Skill] C8 belongs to Taha, and a console is the smallest surface to build and test with `pytest` (input lines in, output lines out). Abhishek has built Flask and React front ends and could support a web UI, so this is a deliberate trade, not a skills gap. [License] The console uses only Python's standard library (PSF). PyQt was ruled out partly because its free edition is GPL-3.0. [Community] Nothing to depend on beyond Python itself. [Perf] Text output is instant and works over the same laptop the station runs on. Text verdicts also satisfy US-05 and AC-01.6 directly, because meaning never depends on color or sound. [Cost] Free; no hosting. A **web dashboard** was the strongest alternative, but it opens a listening socket (forbidden by our security constraint) and adds a browser to the safety-critical path.

**Hardware and messaging platform: ESP32 acquisition node over wired USB serial, and MAVLink v2 to a CubePilot running PX4 1.13.3 (alternatives passed over: Raspberry Pi with a USB audio interface, and Wi-Fi or MQTT messaging).** [Skill] Taha owns the ESP32 hardware (C1) and Muslim owns the transport and flight-controller link (C2, C3). Both build on Arduino-ESP32 or ESP-IDF in C++ and on pymavlink on the host, the same tools the lab uses with PX4. [License] ESP-IDF is Apache-2.0, Arduino-ESP32 LGPL-2.1, PX4 BSD-3-Clause, and pymavlink LGPL-3.0; all are used unmodified for internal work. [Community] ESP32 has a large maker and industrial community and vendor-maintained frameworks. PX4 and MAVLink are maintained under the Dronecode Foundation and are what the lab already flies. [Perf] The ESP32 samples eight channels with deterministic timing and no operating system jitter. The wired link carries the estimated 1.3 Mbit/s (I6), lets C2 detect a lost channel within 500 ms, and lets C3 stop the motors within the 2 s budget; MAVLink motor-test commands expire on their own if the laptop fails. [Cost] ESP32 boards cost about $10 each and are already ordered, and the flight controller is the lab's own. A **Raspberry Pi with a USB audio interface** would simplify microphone input but costs more, adds a Linux system to maintain, and has no analog inputs for the vibration channels. **Wi-Fi or MQTT** was rejected by the security constraint (D-02).

**Hosting and deployment: everything runs on the existing lab laptop; code on GitHub, raw data on the lab's OneDrive (alternative passed over: a cloud VM or Google Colab for storage and training).** [Skill] Abhishek has deployed Dockerized services on Google Cloud Run, so cloud hosting was considered with real experience behind it, not avoided for lack of it. Everyone already uses the laptop, Git, and GitHub. [License] No hosting license is involved. GitHub is free for the team's organization, and the lab's OneDrive comes with the university account. [Community] GitHub is the default home for course and open-source projects, so its pull-request, issue, and Actions workflows are documented everywhere, and UC IT supports the OneDrive accounts. [Perf] Local execution keeps the pre-flight path free of network latency and outages: request to verdict needs no connection at all. Training runs on the laptop CPU in minutes per epoch, which fits a weekly retraining rhythm. [Cost] $0, which meets our zero-budget constraint, whereas a cloud GPU or storage bucket would be a recurring cost. More decisively, the **cloud** alternative was rejected because recordings from inside the lab must stay on encrypted local media (privacy constraint), and a cloud endpoint is exactly the remote attack surface our security constraint forbids.

## 7. Open Items Carried to D2

- **Deferred components:** C1 Sensor Acquisition Node, C2 Stream Ingest, C3 Test Run Controller, C7 Model Trainer (including leave-one-round-out calibration of E95 and `cond_median`), and C8 Operator Console.
- **Still open from D0:** microphone type (analog or I2S) and achievable sample rate (D1 assumes 20 kHz); vibration sample rate (D1 assumes at least 1 kHz, pending TP1A); number of ESP32s and time synchronization across eight channels; the PX4 1.13 motor-test command and the mechanism by which the arming check reads the verdict (I14 spike, not yet run); ESC RPM telemetry (`rpm_mean` stays nullable until confirmed).
- **To measure, not assume:** Algorithm A's run time (Week 8 replay benchmark), healthy false-alarm rate on HTest, and microphone crosstalk between locations (TP1B, Week 7).

**AI use statement (per the team contract, Section 5):** Claude (Anthropic) was used to help draft text, format tables, and lay out the data model figure from the team's D0, user stories, and test plan. The data model, the algorithm analysis, and the technology justifications were reviewed by the team, and every member can explain them.
