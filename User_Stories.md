# User Stories and Use Cases

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration
**Team:** AeroSense
**Team members:** Abhishek Chandra, Taha Momayiz, Muslim Khzir
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)
**Assignment:** #4 Part 1, User Stories and Use Cases (Week 4)
**Repository:** https://github.com/Capstone-UAV/ML-diagnostics (file `User_Stories.md` at the repository root, commit tagged `week04`)

The system under discussion is the **AeroSense pre-flight diagnostic station**: a quadcopter clamped to a test stand, microphone and vibration sensors read by an ESP32, and an inference host running a healthy-only 1D CNN autoencoder that returns "Safe to Fly" or "Fault Detected" after a short stand test.

---

## 1. Stakeholder Map

| Category | Stakeholder | What they need from the station | How we found them |
|---|---|---|---|
| Primary | Lab drone operator (remote pilot preparing a flight) | A trustworthy go/no-go decision before takeoff, in about a minute | Project proposal objective; prior papers' pre-flight use case |
| Primary | Stand test technician (runs the stand during data collection) | A repeatable, safe run procedure for every recording | Week 5 test plan workflow |
| Secondary | ML researcher / model maintainer (advisor and the team's DL lead) | Clean, correctly labeled recordings to retrain the healthy-only model | Paper 1 and 2 pipeline; advisor working sessions |
| Secondary | Maintenance technician (repairs flagged drones) | To know which motor position to inspect instead of stripping all four arms | Asked "who acts on a Fault Detected result?" |
| Hidden (downstream system) | Flight controller arming check | A machine-readable verdict it can use to refuse arming | Scope item 5 (integrate with flight control) |
| Hidden (accessibility) | Operator wearing hearing protection or with color vision deficiency | A verdict that does not depend on hearing a tone or telling red from green | Motor noise at test RPM masks any audible cue near the stand |
| Hidden (compliance) | Remote pilot in command under FAA Part 107 | Evidence that a pre-flight condition check was done (14 CFR 107.15) | Asked "whose needs appear only after shipping?" |
| Hidden (safety) | Lab bystanders near the stand | Motors that stop immediately when anything goes wrong | Spinning props at test RPM on an open bench |

### Elicitation techniques used

1. **Document and competitive analysis** of prior work: Paper 1 (ATRDS 2025 feasibility study), Paper 2 (lab dataset, RPM conditioning, temporal voting), and the Senior Design proposal. These gave the primary goal, the existing 95% precision/recall baseline, and the known failure modes (false positives in aggressive maneuvers, crude RPM conditioning).
2. **Advisor and team working sessions** on the stand, covering current workflow and pain points: how runs are recorded and labeled today, how hardware is kept out of the training set, and what happens after a fault is flagged.
3. **Artifact review** of our own Week 5 test plan (hardware IDs MH1 to MH4, MF1 to MF2, PH1 to PH4, PF1 to PF2; locations L1 to L4; sensor channels M1 to M4 and V1 to V4), which exposed the data leakage and fault localization needs.
---

## 2. User Stories

**US-01 (Primary: lab drone operator)**
As a lab drone operator preparing a quadcopter for flight,
I want to run a short stand test that returns a single Safe to Fly or Fault Detected verdict,
so that I can make the go/no-go decision in under 60 seconds without judging motor sound by ear.

**US-02 (Secondary: maintenance technician)**
As a maintenance technician repairing a drone that failed its pre-flight test,
I want to know which of the four motor positions (L1 to L4) triggered the fault,
so that I inspect and replace the motor and propeller at one position instead of all four.

**US-03 (Secondary: ML researcher / model maintainer)**
As the ML researcher who retrains the healthy-only anomaly model,
I want every stand recording stored with its motor ID, propeller ID, location, test condition, sensor channel, and dataset split,
so that I can assemble a training set that contains only healthy training hardware, with zero leakage of holdout or faulty components.

**US-04 (Hidden: downstream flight controller)**
As the flight controller's pre-arm safety check,
I want to receive the latest pre-flight verdict for this airframe together with its timestamp,
so that it refuses to arm a drone whose last verdict is Fault Detected or is older than 15 minutes.

**US-05 (Hidden: accessibility)**
As a stand operator wearing hearing protection, or with red/green color vision deficiency,
I want the verdict and any abort reason conveyed in words, not by sound or color alone,
so that I read the result correctly on the first attempt regardless of noise or color perception.

### Stories written and cut

| Draft story | Decision | Reason |
|---|---|---|
| "As an operator, I want a big green and red button to start the test" | Rewritten as US-01 and US-05 | Named a UI element; the underlying goals are a fast verdict and an accessible result |
| "As a remote pilot under Part 107, I want a record of each pre-flight check" | Folded into UC-01 postcondition and AC-01.1 | Overlapped US-04's verdict record; kept as a logged field rather than a sixth story |
| "As a researcher, I want RPM-conditioned thresholds from ESC telemetry" | Deferred | Not Estimable yet: ESC telemetry availability on our airframe is still an open question for the advisor |
| "As a bystander, I want the motors to stop if someone reaches toward the stand" | Moved to UC-01 exception E3 | Not Small as a story (needs new sensing hardware); the core need, an immediate stop, is covered as a safety exception |

### INVEST self-check

| Story | Independent | Negotiable | Valuable | Estimable | Small | Testable |
|---|---|---|---|---|---|---|
| US-01 | Yes. Delivers value alone with a single-verdict output. | Yes. Test length (10 to 30 s) and setpoint are open. | Yes. Core project objective. | Yes. Reuses existing AE pipeline plus stand control. | Yes. One test, one verdict; localization split out to US-02. | Yes. 60 s limit, verdict present (AC-01.1). |
| US-02 | Mostly. Needs per-position scores, which US-01 can compute without US-02. | Yes. Per-position vs. one-by-one re-test is open (TP1B). | Yes. Cuts repair effort by up to 4x. | Yes. Scores already computed per channel. | Yes. | Yes. Flagged position matches seeded fault (AC-01.2). |
| US-03 | Yes. Recording and labeling work without a trained model. | Yes. Storage format and naming open. | Yes. Leakage would invalidate every reported metric. | Yes. Follows Week 5 test plan schema. | Yes. | Yes. 0 test-only IDs in the training split (AC-02.2). |
| US-04 | Yes. Consumes a verdict record; mockable for testing. | Yes. Transport (MAVLink, serial) and 15 min window open. | Yes. Physically prevents a faulty takeoff. | Partly. Depends on flight stack choice; spike planned. | Yes. | Yes. Arm refused on Fault or stale verdict. |
| US-05 | Yes. | Yes. Any text-plus-shape presentation satisfies it. | Yes. Prevents misread verdicts in a loud lab. | Yes. | Yes. | Yes. Verdict string present in output; no meaning carried by color alone. |

No story names a UI element; each states a need and a measurable benefit.

---

## 3. Use Cases

### UC-01: Run Pre-flight Diagnostic Test

**Expands:** US-01 (primary), with US-02, US-04, and US-05 behavior in the flows
**Primary actor:** Lab drone operator
**Secondary actors:** Flight controller (spins motors on command, receives verdict); maintenance technician (receives fault report)

**Preconditions** (each verifiable by a tester before starting):

1. The drone is mounted on the stand and all stand clamps are in the locked position.
2. The 4S LiPo battery reads at least 15.2 V at rest (3.8 V per cell).
3. All configured sensor channels (currently microphones M1 to M4 and vibration sensors V1 to V4) stream samples to the inference host.
4. A trained model with a recorded version ID and a 95th percentile healthy threshold (E95) is loaded.
5. No person is inside the marked propeller clearance zone around the stand.

**Main success flow**

1. **Operator:** Enters the airframe ID and requests a pre-flight test.
2. **System:** Runs a self-check of preconditions 2 to 4, and reports "Ready" with the airframe ID and model version.
3. **Operator:** Confirms the clearance zone is empty.
4. **System:** Commands the flight controller to spin all four motors to the configured test setpoint, records 20 seconds from every sensor channel, stops the motors, and reports "Recording complete."
5. **Operator:** Waits for the analysis without further input.
6. **System:** Splits each position's recording into windows, computes the anomaly score S = E / E95 per window, and applies the 2-of-3 window vote. All four positions pass, so it reports "SAFE TO FLY" in words with each position's score, sends the verdict and timestamp to the flight controller, and writes the verdict record.
7. **Operator:** Removes the drone from the stand for flight.

**Alternate flow A1: Fault detected at one or more positions** (branches from step 6)

- 6a. **System:** At least one position has S > 1 in 2 or more of 3 windows. It reports "FAULT DETECTED" in words, names every flagged position (for example "L2"), sends the Fault verdict to the flight controller so arming is refused, and writes the verdict record.
- 7a. **Operator:** Tags the drone out of service and hands the fault report to the maintenance technician. Use case ends.

**Exception flow E1: Sensor channel lost during recording** (branches from step 4)

- 4a. **System:** Detects that a channel has delivered no samples for more than 500 ms, or has a flat signal below the noise floor. It stops the motors within 2 seconds, reports "TEST INCOMPLETE: channel M3 no signal" naming the channel, issues no verdict, leaves the flight controller's previous clearance revoked, and logs the run as aborted.
- 5a. **Operator:** Reseats or replaces the sensor and restarts from step 1.

**Exception flow E2: Battery sags under load** (branches from step 4)

- 4b. **System:** Pack voltage falls below 14.0 V (3.5 V per cell) during the spin. It stops the motors within 2 seconds, reports "TEST INCOMPLETE: low battery," issues no verdict, and logs the run as aborted.

**Exception flow E3: Operator emergency stop** (any step while motors spin)

- 4c. **Operator:** Triggers the emergency stop.
- 4d. **System:** Cuts motor throttle within 1 second, issues no verdict, and logs the run as aborted by operator.

**Postconditions**

- **Success:** Motors are stopped. A verdict record exists containing airframe ID, timestamp, verdict, the four per-position scores, model version, and a path to the raw recordings. The flight controller holds the same verdict and timestamp.
- **Failure (E1 to E3):** Motors are stopped. No Safe to Fly verdict exists for this run, and the flight controller does not consider the airframe cleared.

### UC-02: Record a Labeled Stand Run

**Expands:** US-03
**Primary actor:** ML researcher / model maintainer
**Secondary actors:** Stand test technician (installs hardware); flight controller (spins motors)

**Preconditions**

1. The run exists as a row in the team test plan with a File ID (for example HTrain001), physical run ID, condition, round, and the motor and propeller ID for each location L1 to L4.
2. Every motor and propeller on the drone carries a physical label matching its ID.
3. All sensor channels stream samples, as in UC-01 precondition 3.

**Main success flow**

1. **Researcher:** Selects the planned run by its physical run ID.
2. **System:** Loads the planned metadata (setup, condition, round, dataset split, and motor/propeller ID per location) and displays it for confirmation.
3. **Researcher:** Confirms that the installed hardware matches the plan at each location.
4. **System:** Runs the condition, then saves one audio file and one vibration file per location, named from the File ID, each with a metadata record holding all planned fields plus timestamp and sampling rate. It marks the plan row as Recorded.
5. **Researcher:** Reviews the per-channel quality summary (RMS level and percentage of clipped samples).
6. **System:** Accepts the run into the dataset and updates the per-split file counts.

**Alternate flow A1: Poor signal quality** (branches from step 5)

- 5a. **Researcher:** Sees more than 1% clipped samples on a channel and rejects the run.
- 6a. **System:** Moves the files to a rejected folder, excludes them from all counts, and resets the plan row to Not Recorded so the round can be repeated.

**Exception flow E1: Test-only hardware assigned to training** (branches from step 3)

- 3a. **System:** Detects that a location marked for the Train split holds a component reserved for testing (MH4, PH4, MF1, MF2, PF1, or PF2). It refuses to start the run, names the component and location, and saves nothing.
- 3b. **Researcher:** Corrects the hardware or the plan and restarts from step 1.

**Postconditions**

- **Success:** Files and metadata for all locations are stored, the plan row is Recorded, and the training split still contains only training hardware (MH1 to MH3, PH1 to PH3).
- **Failure:** No files are added to any split and the plan row is unchanged.

---

## 4. Acceptance Criteria (Given / When / Then)

### UC-01: Run Pre-flight Diagnostic Test

**AC-01.1 (Main success flow)**
Given a drone fitted only with healthy holdout hardware and all UC-01 preconditions met,
When the operator requests a pre-flight test,
Then the system reports "SAFE TO FLY" within 60 seconds of the request, all four position scores are at or below 1.0, the flight controller receives the verdict within 2 seconds of it being reported, and a verdict record containing all six postcondition fields is written.

**AC-01.2 (Alternate flow A1)**
Given a drone with a damaged propeller (PF2) installed at location L2 and healthy hardware elsewhere,
When the operator requests a pre-flight test,
Then the system reports "FAULT DETECTED," the flagged position list includes L2, and a subsequent arm command sent to the flight controller is refused.

**AC-01.3 (Main flow, model performance over the Week 10 test set)**
Given the 40 fault test runs (motor and propeller faults) and 90 healthy test runs defined in the Week 5 test plan,
When each run is evaluated through UC-01,
Then at least 90% of fault runs return "FAULT DETECTED" and no more than 10% of healthy runs return "FAULT DETECTED."

**AC-01.4 (Exception flow E1)**
Given a test in progress with motors at the test setpoint,
When microphone channel M3 is disconnected,
Then the motors stop within 2 seconds, the message names "M3," no Safe to Fly or Fault verdict is issued, and the run is logged with status "aborted."

**AC-01.5 (Exception flow E2)**
Given a test in progress with a battery that drops below 14.0 V under load,
When the system samples the pack voltage,
Then the motors stop within 2 seconds, the message states "low battery," and no verdict is issued.

**AC-01.6 (Accessibility, US-05)**
Given any completed or aborted test,
When the result is presented,
Then the result contains one of the exact strings "SAFE TO FLY," "FAULT DETECTED," or "TEST INCOMPLETE," and a grayscale version of the output carries the same meaning as the color version.

### UC-02: Record a Labeled Stand Run

**AC-02.1 (Main success flow)**
Given a plan row for physical run S1-C1-R1 with hardware installed as planned,
When the researcher records the run,
Then exactly one audio and one vibration file per location are saved, each file name contains its File ID, 100% of metadata fields (motor ID, propeller ID, location, condition, round, split, channel, timestamp, sampling rate) are populated, and the plan row reads Recorded.

**AC-02.2 (Exception flow E1)**
Given a Train split plan row where location L4 holds holdout motor MH4,
When the researcher confirms the hardware and requests the run,
Then the run does not start, the message names "MH4" and "L4," and the Train split gains 0 files.

**AC-02.3 (Alternate flow A1)**
Given a recorded run where channel M1 shows more than 1% clipped samples,
When the researcher rejects the run,
Then the run's files appear in no split's file count and the plan row reads Not Recorded.

---

## 5. Traceability

| Story | Stakeholder category | Use case / flow | Acceptance criteria |
|---|---|---|---|
| US-01 | Primary | UC-01 main flow | AC-01.1, AC-01.3 |
| US-02 | Secondary | UC-01 A1 | AC-01.2 |
| US-03 | Secondary | UC-02 | AC-02.1, AC-02.2, AC-02.3 |
| US-04 | Hidden (downstream system) | UC-01 step 6, A1, postcondition | AC-01.1, AC-01.2 |
| US-05 | Hidden (accessibility) | UC-01 steps 6, 6a, E1 to E3 | AC-01.6 |

Numeric thresholds (20 s recording, 60 s total, 15.2 V and 14.0 V battery limits, 90% / 10% detection targets, 15 minute verdict validity) are draft targets to be confirmed with the advisor and revised in Week 9.
