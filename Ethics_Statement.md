# Ethics and Responsible-Use Statement

**Project:** AeroSense: Acoustic-Based UAV Health Monitoring and Flight System Integration

**Team:** Abhishek Chandra (CS), Taha Momayiz (CpE), Muslim Khzir (CS). **Advisors:** Prissha Chawla (primary), Dr. Manish Kumar (lab director)

**Version:** 1.0 draft, 2026-11-12. Documentation lead: Abhishek Chandra. Section checks: Privacy and Security by Taha Momayiz (G1, C1, C8) and Muslim Khzir (C2, C3, G5); Licensing and Attribution by all three; AI use by each member for their own rows.

Cross-references: interface IDs (I1 to I16), catalog tables, and the stack refer to the Week 9 Technical Specification v1.0 (Part 3, "Interfaces and Data Formats", and Part 4, "Technology Stack"). Constraint IDs (CON-01 to CON-07) and NFR IDs refer to the Week 9 Requirements Document v1.0. Positions are checked against the Week 3 Constraints Essay in the last part of this document.

Items marked **[TBD]** are proposals drafted for this statement that the team has not yet confirmed.

## 1. Privacy summary

AeroSense records machines, not people. The station has no network surface (NFR-01, CON-03). Only two kinds of personal data can enter it: the operator's Windows account name, and speech from people standing near the netted cell while the microphones are live. The table covers every item that crosses an arrow on the D0 to D2 diagrams, plus the current rig's files (`mic.csv`, `accel.csv`, `meta.json`), which come before the Week 9 design.

| Data item (interface) | Source | Purpose | Consent | Storage | Access | Retention and deletion |
|---|---|---|---|---|---|---|
| Microphone samples, 4 channels (I5, I6, I8; `mic.csv`, later `*_mic.wav`) | MAX4466 mic above each prop, ESP32 #1 | Model input; the core measurement | Team: Participation Agreement and team contract. Bystanders: see note A | Laptop disk under `recordings/` or `runs/`, outside git (`.gitignore`); archive in lab OneDrive (UC Microsoft 365 tenant) | Team and advisors through the OneDrive folder share; laptop account owner | Kept until project end (May 2027), then see note B |
| Accelerometer samples x, y, z (I5, I6, I8; `accel.csv`, later `*_vib.csv`) | ADXL335 per arm, ESP32 #2 | Model input | Not personal | Same as above | Same | Same |
| Run metadata (`meta.json`; later `run.json`, RUN, SEGMENT, RECORDING, SIGNAL_FILE) | Recorder and plan runner | Label, start time, COM ports, sample rates, channel names, gap counts, checksums | Not personal | With the samples | Same | Same as samples |
| Plan rows (I10) | Test plan workbook (E3) | Labels: setup, condition, motor and prop IDs, split, class | Not personal | Workbook in `DATA/`; copy per session | Team | Kept with the dataset |
| `operator_id` on RUN and StartTest (I2); `promoted_by` on MODEL_VERSION | Logged-in Windows account (G1, `getpass.getuser()`) | Part 107 evidence of who ran each pre-flight check (NFR-08, NFR-10) | Team members told in this statement and in the console `help` text **[TBD]** | SQLite catalog, `verdicts.jsonl` | Team | Kept for the project as flight evidence; at handover replaced by a role label **[TBD]** |
| `roles.toml` (G1) | Written by maintainer | Maps account name to role | Team members only | Laptop config folder, not in git **[TBD]** | Maintainer edits | Deleted at handover |
| Battery voltage, heartbeat, ESC status (I3); verdict parameters `ASN_*` (I14) | CubePilot FC over USB | Safety watchdog; verdict delivery | Not personal | Catalog; FC parameter memory | Team | `ASN_VERDICT` is zeroed at every FC boot; catalog rows kept with runs |
| Feature tensors, scores, verdict (I12, I13, I16) | C5, C6, C7 | Verdict and training | Not personal | In memory; VERDICT, LOCATION_SCORE; `models/` | Team | Kept with the model registry |
| Console log lines, `logs/*.jsonl` (G4) | Station | Debugging and audit | Not personal; G4 never logs audio | Laptop | Team | 90-day rotation for debug logs **[TBD]**; `verdicts.jsonl` kept |
| Public dataset audio (Data_Proposal_1) | Mendeley Data, CC BY 4.0 | Baseline replication | Licensed for reuse | `DATA/` on laptops | Team | Deleted from laptops at project end; public copy stays public |
| Lab rounds audio (Data_Proposal_2) | Applied Autonomy Lab (Paper 2) | Earlier training data | Lab permission through the primary advisor **[TBD confirm]** | `DATA/` on laptops | Team | Returned to lab archive at project end |

**Note A: bystander speech.** The Week 3 essay and CON-04 say raw acoustic logs must be scrubbed of ambient speech. No scrubber exists yet (D2 gap K-6; CON-04 is ORPHANED in the Week 9 trace matrix). The mitigation in force today: the microphones record only while motors spin, when motor noise at about 7,900 RPM masks speech; raw audio never goes into logs; and the confirm step before every spin (REQ-12, "net closed?") is where we propose to add "room clear or told we are recording?" **[TBD]**. Bystanders are told by a sign on the test cell door saying that microphones record during motor tests and that audio is used only for motor diagnosis **[TBD]**. Consent is not implied by being in the room: anyone who objects is asked to step out, or the run waits. Whether this mitigation meets CON-04 or a scrubber must be built is an advisor decision owned by Abhishek, due 2026-11-25.

**Note B: end of project.** At handover the team (owner Abhishek, by 2027-05-15 **[TBD]**) (1) moves the final dataset and model registry into the lab OneDrive folder owned by Dr. Kumar, (2) deletes every copy of raw recordings and the two external datasets from personal laptops, (3) records each deletion with date and device in a handover log in the repository, and (4) leaves the private GitHub repositories with the lab organization. Nothing is deleted from `DATA/` before that, under the team rule that raw data is never altered.

**Fields removed or not collected.** No video or camera feed, no GPS or flight log download from the FC, no names in file names, and no free-text operator notes in logs. For review decisions (I2 `ReviewDecision.note`, console `reject <reason>`) we propose to replace free text with reason codes, because a note field is the one place a name or a remark about a person could enter the dataset and we could not justify it **[TBD]**.

**Finding we have to fix.** Rig repository commit `17b7e8a` (2026-10-21) put six raw files from session `recordings/20261021_162012/` (two mic recordings, 31 MB in total) into git, pushed to `origin/main`. The `.gitignore` rule for `recordings/` was added in the same commit but does not untrack files already added. The repository is private, so the files did not become public, but this breaks "raw audio never in git" (NFR-02). Fix: `git rm --cached` the files and decide with the advisor whether to rewrite history **[TBD, owner Muslim Khzir]**.

## 2. Security summary

The security model is isolation. Every link is wired USB, the laptop process opens no socket (NFR-01, CON-03), and the drone cannot spin unless a person at the rig types `confirm`.

**The three common capstone gaps.**

1. **Default credentials.** The ESP32 boards run no Wi-Fi or Bluetooth stack and have no login, so there are no default credentials to change; the firmware includes only `Arduino.h`. The station has no password of its own. Authentication is the laptop's UC account sign-in on an encrypted disk, and authorization is the role file (G1, RAT-9). Missing or malformed roles fail closed to read-only (EC-G1-1, EC-G1-3). Shared lab accounts get the operator role only and cannot add training data or promote a model (EC-G1-4). Disk encryption on each member's laptop has not yet been checked by an administrator; this is an open action **[TBD, each member, 2026-11-19]**.
2. **Unauthenticated endpoints.** There are none on a network: no web dashboard, MQTT, or cloud API (stack table, "User interface" and "Hosting" rows). The endpoints that remain are the two USB serial links. They need physical access to the rig. Frames carry CRC-16 and bad frames are dropped and counted, which protects integrity, not authenticity. MAVLink signing is off on the wired link (D2 G1 note); we accept this because an attacker who can plug into the CubePilot can already reach the E-stop and props. A start-up check verifies that no listener is bound (NFR-01 test TC-203).
3. **Secrets in source control.** The project uses no API keys, tokens, Wi-Fi passwords, or cloud credentials. Where secrets would live if added: outside the repository in the Windows user profile, never in TOML config.

**Mechanisms.** Authentication: Windows account (UC sign-in). Token lifetime: no session tokens; the closest equivalent is the verdict itself, which the FC accepts for arming only within 900 s of the write (`ASN_V_UPMS`, I14) and which is zeroed at every FC boot. HTTPS: used only for `git push` and pull to GitHub; nothing is served. Rate limiting: no network endpoint to limit; motor commands are resent every 0.5 s with a 1.5 s expiry, so the motors stop on their own if the laptop fails.

**Git history search (2026-11-12).** We searched every commit on every ref of both repositories (17 commits in `drone-acoustic-monitoring`, 25 in `ML-diagnostics`) with `git grep` over each revision for `password`, `passwd`, `secret`, `api key`, `token`, `private key`, `BEGIN RSA`/`OPENSSH`, `ssid`, `wifi`, `WiFi.begin`, `bearer`, and the GitHub (`ghp_`), AWS (`AKIA`), and OpenAI-style (`sk-`) key patterns, and listed every file name ever committed for `.env`, `.pem`, `.key`, `id_rsa`, `credential`, and `secret`. Result: no secrets. The only matches were the word "password" in design rationale RAT-9 and a helper named `_clean_token`. Both repositories are private (the public GitHub API returns 404 for each). Fixed as a result of the audit: the tracked recordings above (pending).

| Self-audit question | Answer |
|---|---|
| Does any component open a network port or radio? | No. ESP32 radios unused; laptop process binds no socket; checked at start-up (TC-203). |
| Can anyone spin the motors without being at the rig? | No. Spins need `confirm` at the console, the net check, and FC command expiry of 1.5 s; physical E-stop on E2. |
| Are there default or shared passwords? | No passwords exist. Shared accounts are limited to the operator role (EC-G1-4). |
| Are secrets in the repo or its history? | No, per the full-history search above. |
| Is raw audio kept out of git and logs? | Logs yes. Git no, one session leaked into the private rig repo; fix assigned. |
| Who can promote a model that clears drones to fly? | Maintainer role only; the action is logged with `promoted_by` (FR-17, EC-G1-5). |
| What happens if the laptop is stolen? | Data protected by disk encryption, once confirmed on every laptop **[TBD]**; nothing is cached in the cloud except the OneDrive archive under UC sign-in. |

## 3. Licensing summary

Built from `requirements.txt`, `python/software_integration/requirements.txt`, the imports in both repositories, and the Week 9 stack table. Licenses were checked against package metadata on the development laptop and against SPDX identifiers. Versions are those pinned or installed; "unpinned" means the requirements file gives no version.

| Name | Version | SPDX license | Type | Obligation on us |
|---|---|---|---|---|
| Python | 3.13.5 | PSF-2.0 | Permissive | Keep notice if redistributed |
| NumPy | 2.5.4 (rig pin), 2.3.4 (ML) | BSD-3-Clause | Permissive | Keep copyright notice; no endorsement |
| SciPy | 1.17.1 | BSD-3-Clause | Permissive | Same |
| pandas | 3.0.3 | BSD-3-Clause | Permissive | Same |
| scikit-learn | 1.9.1 | BSD-3-Clause | Permissive | Same |
| joblib | 1.6.0 | BSD-3-Clause | Permissive | Same |
| PyTorch | 2.11.0 | BSD-3-Clause | Permissive | Same |
| matplotlib | 3.11.2 | Matplotlib License (PSF-based, no SPDX ID) | Permissive | Keep notice |
| contourpy, cycler, kiwisolver | 1.4.0, 0.12.1, 1.5.1 | BSD-3-Clause | Permissive | Keep notice |
| fonttools, pyparsing, six | 4.67.0, 3.3.3, 1.17.0 | MIT | Permissive | Keep notice |
| pillow | 13.0.0 | MIT-CMU | Permissive | Keep notice |
| packaging | 26.3 | Apache-2.0 OR BSD-2-Clause | Permissive | Keep notice |
| python-dateutil | 2.9.0.post0 | Apache-2.0 AND BSD-3-Clause | Permissive | Keep notice |
| pyserial | 3.5 | BSD-3-Clause | Permissive | Keep notice |
| openpyxl | 3.1.5 | MIT | Permissive | Keep notice |
| pydantic | 2.12.5 | MIT | Permissive | Keep notice |
| **pymavlink** | unpinned | **LGPL-3.0-or-later** (generated MAVLink code: MIT) | **Weak copyleft** | Used unmodified as an imported library; if we modify or ship it, provide its source and allow replacement |
| **Arduino-ESP32 core** | per board manager | **LGPL-2.1-or-later** | **Weak copyleft** | Linked into firmware; if we ever distribute flashed boards or binaries, provide the core's source and our object files for relinking |
| PX4 Autopilot (on CubePilot) | 1.13.3 | BSD-3-Clause | Permissive | None; used unmodified, not redistributed |
| librosa | unpinned (planned C5; legacy scripts) | ISC | Permissive | Keep notice |
| soundfile | unpinned | BSD-3-Clause | Permissive | Keep notice (bundled libsndfile is LGPL-2.1, used unmodified) |
| TensorFlow | unpinned (legacy scripts only) | Apache-2.0 | Permissive | Keep notice and NOTICE file if redistributed |
| seaborn | unpinned (legacy only) | BSD-3-Clause | Permissive | Keep notice |
| pytest | unpinned (planned tests) | MIT | Permissive | None for test use |
| SQLite (`sqlite3`) | bundled with Python | blessing (public domain) | Public domain | None |
| draw.io (diagrams tool) | web | Apache-2.0 | Permissive | None on our diagrams |
| Dataset: Brushless DC Motor Sound Dataset for PdM | v1 | CC-BY-4.0 | Permissive, attribution | Cite authors and DOI in every use; state changes made |
| Dataset: Applied Autonomy Lab rounds (Paper 2) | n/a | Unpublished, lab-owned | Restricted | No redistribution; advisor permission **[TBD confirm]** |
| Dataset: AeroSense TP1A and main recordings | 2026 | Team and lab data, not released | n/a | Our choice; see below |

**Project license.** We propose MIT for all code in both repositories and CC-BY-4.0 for the documentation, with recorded data not released without the lab's approval **[TBD, team and Dr. Kumar to confirm]**. MIT is compatible with every row: the permissive rows only require keeping notices, which the NOTICE file does. The two copyleft rows are weak copyleft at library level. Our MIT code imports pymavlink without changing it, which LGPL allows, and the Arduino-ESP32 obligation arises only if we distribute firmware binaries, which we do not. Decision recorded: use both unmodified, distribute source only, and revisit if a flashed board ever leaves the lab. No strong copyleft (GPL or AGPL) dependency is in the project. Neither repository has a LICENSE file today; adding one waits for the confirmation above.

## 4. Attribution list

The same list is committed as `NOTICE` at the repository root.

**Libraries** (source URLs): NumPy https://github.com/numpy/numpy; SciPy https://github.com/scipy/scipy; pandas https://github.com/pandas-dev/pandas; scikit-learn https://github.com/scikit-learn/scikit-learn; joblib https://github.com/joblib/joblib; PyTorch https://github.com/pytorch/pytorch; matplotlib https://github.com/matplotlib/matplotlib (with contourpy, cycler, kiwisolver, fonttools, pyparsing, pillow, packaging, python-dateutil, six); pyserial https://github.com/pyserial/pyserial; pymavlink https://github.com/ArduPilot/pymavlink; openpyxl https://foss.heptapod.net/openpyxl/openpyxl; pydantic https://github.com/pydantic/pydantic; librosa https://github.com/librosa/librosa; python-soundfile https://github.com/bastibe/python-soundfile; TensorFlow https://github.com/tensorflow/tensorflow; seaborn https://github.com/mwaskom/seaborn; pytest https://github.com/pytest-dev/pytest; Arduino-ESP32 https://github.com/espressif/arduino-esp32; PX4 Autopilot https://github.com/PX4/PX4-Autopilot.

**Adapted code and methods.**
- `Autoencoder_Paper_Replication.py`, `LR_Paper_Replication.py`, and the planned C6 and C7 model: architecture, 95th percentile threshold, and round-based split follow P. Chawla, C. S. Kulkarni, M. Arias Chao, "Ensuring UAS Airworthiness: Deep Learning-Based Acoustic Health Monitoring of Motor Health," ATRDS 2025 (Paper 1), and P. Chawla, S. Urankar, M. Kumar, L. Busse, M. Arias Chao, C. Kulkarni, "Acoustic UAS Powertrain Monitoring: An Empirical Semi-Supervised Anomaly Detection for UAS Powertrains" (Paper 2).
- `Final_Autoencoder_Arizona.py` and `Final_LR_Arizona.py`: earlier lab scripts reused as the starting point for C7 (Week 9 stack table). Original author **[TBD, Prissha to name]**.
- `python/software_integration/plan_runner.py`, recording save: adapted from `drone_viewer.Viewer.write_recording` in the same repository (team code).
- No code was copied from tutorials, Stack Overflow, or other repositories, per a search of both histories for "adapted", "copied", "tutorial", and URLs in code comments. Each member confirms this for their own code **[TBD]**.

**Datasets.**
- R. S. Prieto Estacio, D. A. Bravo Montenegro, C. F. Rengifo Rodas, "Brushless DC Motor sound dataset for PdM," Mendeley Data, v1, DOI 10.17632/j4yr5fmhv4.1, CC BY 4.0; described in Data in Brief (2023), DOI 10.1016/j.dib.2023.109569. Collection: 43 recordings of four A2212 motors (healthy, propeller fault, bearing fault) at 16 kHz with a capacitor microphone, speed set by ESP32 through a 30 A ESC. Restriction: attribution required.
- Applied Autonomy Lab propeller and motor rounds (Paper 2). Collection: lab test rig, rounds of healthy and faulty props and motors. Restriction: lab internal, no redistribution.
- AeroSense recordings (TP1A, 2026-10-14; main recording from 2026-11-02). Collection: this rig, MAX4466 mics at 5 kHz and ADXL335 accelerometers at 2 kHz, conditions C1 to C3. Restriction: not released.

**Non-code assets.** Diagrams D0 to D2 and figures: drawn by the team in draw.io and matplotlib. Top-view drone schematic used in slides: author and license **[TBD]**. No icons or fonts are bundled in either repository.

## 5. AI-use disclosure

Syllabus policy: "Generative AI tools may be used for drafting and code assistance but not for the design decisions or written analysis that are assessed in this course." Our team contract (Section 5) adds that the member who uses a tool is fully responsible for its output and must cite the tool, its role, and who verified it.

Columns follow the two-column framework from class: **Generally OK** (drafting, formatting, code assistance) and **Not a substitute for** (design decisions, priorities, written analysis). For each use in the second column we say what we did about it.

| Tool | Used by | Task | Column | How verified |
|---|---|---|---|---|
| Claude (Claude Code) | Abhishek Chandra | Consolidated and formatted D0 to D2 into the Week 9 Requirements Document and Technical Specification | Generally OK | Every ID, interface, and trace row checked against D0 to D2; the specification carries its own AI citation |
| Claude (Claude Code) | Abhishek Chandra | Generated draw.io XML and PNG renders for D0 to D2 diagrams | Generally OK | Each diagram compared with the team's design decisions and the D-numbered decision tables |
| Claude (Claude Code) | Abhishek Chandra | First drafts of task estimates, owners, and risks for the Week 8 plan | Not a substitute for (priorities) | Drafts were marked for team confirmation (team rule 6); estimates and owners listed as open items until the team confirms them |
| Claude (Claude Code) | Abhishek Chandra | Code for TP1A sensor placement analysis (`run_all.py`, `tp1a_models.py`) | Generally OK | Scripts read and rerun; outputs checked against raw signal views. The choice of positions V3 and M4 was made by the team with Prissha |
| Claude (Claude Code) | Abhishek Chandra | Code and draft report for R2 modeling (`R2_modeling/`) | Code: Generally OK. Report text: Not a substitute for | Code rerun end to end. Report: **[TBD, Abhishek: state what you rewrote and which conclusions are yours]** |
| Claude (Claude Code) | Abhishek Chandra | Slide text and speaker notes for progress reports and the MECC deck | Generally OK (drafting) | Read and edited before presenting; numbers checked against analysis outputs |
| Claude (Claude Code) | Abhishek Chandra | This statement: repository audit (secret search, dependency and license lookup) and first draft of all five sections | Audit: Generally OK. Draft text: Not a substitute for | Audit commands and results recorded above and rerun by **[TBD]**. Every position marked [TBD] is decided by the team; the text is reviewed and rewritten by each section owner before submission |
| **[TBD]** | Taha Momayiz | **[TBD: firmware, wiring, console, G1 and G2 work]** | **[TBD]** | **[TBD]** |
| **[TBD]** | Muslim Khzir | **[TBD: plan runner, PX4 control, transport]** | **[TBD]** | **[TBD]** |

Signed confirmation. Each member confirms that the architecture, data model, priorities, and design rationale of AeroSense were the team's own, and that AI output listed above was checked by the member named.

- Abhishek Chandra: ______________________ Date: __________
- Taha Momayiz: ______________________ Date: __________
- Muslim Khzir: ______________________ Date: __________

## Consistency with the Week 3 Constraints Essay

| Essay position | Status in this statement | Essay revision |
|---|---|---|
| Open-source, zero-cost stack (Economic) | Unchanged; every dependency is free and open source | None. Essay lists PyTorch, NumPy, SciPy; still accurate |
| Edge processing over an isolated serial bus, no wireless socket or cloud endpoint (Security) | Unchanged; Section 2 | None |
| Raw acoustic logs scrubbed of ambient speech | Kept as the goal; today only a mitigation exists (Note A); decision due 2026-11-25 | Revise to the decided position after 2026-11-25 **[TBD]** |
| Logs stored on encrypted local media | Kept; encryption on every member laptop still to be confirmed; one session leaked into a private git repo and is being removed | None, once the fixes land |
| "Off-the-shelf MEMS omnidirectional microphones" | Rig uses MAX4466 electret microphone modules | Correct the wording **[TBD]** |
| Team members line lists only Abhishek | Team is three members | Add Taha Momayiz and Muslim Khzir |
