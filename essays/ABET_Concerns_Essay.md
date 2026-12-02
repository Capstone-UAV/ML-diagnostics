# ABET Concerns Essay

**Project:** Acoustic-Based UAV Health Monitoring & Flight System Integration (AeroSense)\
**Team:** Abhishek Chandra (Computer Science), Taha Momayiz (Computer Engineering), Muslim Khzir (Computer Science)\
**Advisor:** Prissha Chawla (Applied Autonomy Lab, UC Digital Futures)\
**Version:** 2.0, 2026-12-01. Updates the Week 3 constraints essay ([Constraints_Essay_Week3.md](Constraints_Essay_Week3.md)) to the design as it stands at the end of Fall 2026. Constraint IDs refer to the [Requirements Document](../Requirements_Document.md), Part 8.

## Economic

The station is built from what the Applied Autonomy Lab already owns: the quadcopter, its motors and propellers (including the fault parts), the CubePilot flight controller, the netted test cell, and the lab laptop. The software stack is open source (Python, NumPy, SciPy, scikit-learn, pyserial, pymavlink, Arduino-ESP32), so there are no license costs (CON-01). The sensors are inexpensive off-the-shelf modules, a MAX4466 electret microphone and an ADXL335 accelerometer per arm, rather than calibrated sound-level meters or a commercial data acquisition system (CON-02). In Week 3 we wrote "MEMS microphones"; the analog modules we ended up using are just as cheap and easier to wire to the ESP32 ADC, and the constraint wording was corrected in Requirements v1.1.

The economic choice shaped the model. Uncalibrated microphones with hand-tuned gains cannot give absolute sound levels, so every feature the detector uses is a ratio or a shape (band energy shares, spectral flatness, amplitudes relative to the shaft-rate peak). That makes the score insensitive to the gain differences between arms, which mattered when the microphone 4 trimpot broke. The team reported $294.65 of parts spending in November; whether the lab or the team paid is being confirmed, and the zero-cost constraint will be revised if needed (README Section 9).

## Security

The diagnostic path has no wireless link and no cloud endpoint (CON-03, NFR-01). Both ESP32 boards and the flight controller connect to the laptop by USB, and the ESP32 radios are not used. This rules out remote telemetry spoofing and keeps the station usable in a lab with no network. Every sensor packet carries a CRC-16 and corrupt packets are dropped and counted, so a loose cable shows up as a counted loss instead of silently wrong data. The next security step is the planned verdict path to the flight controller: the verdict will be written as PX4 parameters over the same wired MAVLink link, written last and reset at every boot, so a stale or missing verdict can never clear the drone to arm. MAVLink message signing is deferred because the link is a physical cable inside the lab.

## Environmental, Health, and Safety

High-RPM propellers are dangerous and loud. Motors spin only inside the indoor netted test cell, with the physical E-stop in reach and the person running the motors named for each session (CON-05). The plan runner and motor hold scripts are never run without that person present. The purpose of the project is itself a safety one: a damaged propeller or a worn bearing found on the ground is a crash, a LiPo fire, and broken composite parts that do not happen.

There is an open conflict here that we did not hide. The Week 3 essay capped the pre-flight spin at 10 to 30 s and 5 % of the battery (CON-06). The current procedure holds each motor at three throttles for 60, 60, and 90 s, because the detector needs 20 s per condition after a warm-up period, and because the first 20 s of a run produced every missed fault. That is 210 s per arm, far past the constraint and past the 180 s target of REQ-02. In January we will either shorten the holds (for example by measuring how short the warm-up can be) or revise the constraint with the advisor, using the battery data logged on every run.

## Privacy and Ethics

The microphones are in a shared lab and could pick up speech. Raw recordings stay on the encrypted lab laptop and the lab OneDrive and are excluded from git (CON-04, NFR-02). Recording starts and stops with the motor holds, so the microphones are not live while people talk around an idle stand, and motor noise at test throttle masks nearby speech. Whether this is enough, or a speech scrubber is needed, is open item K-6 with the advisor. Our own audit found that six raw recording files were committed to the rig repository in October despite the `.gitignore`; removing them from tracking and deciding what to do about the history is a team task for January.

The ethical risk we take most seriously is a wrong SAFE TO FLY. For that reason the detector is reported honestly, including the misses: it caught 24 of 28 held-out fault clips, all 14 motor-fault clips but only 10 of 14 propeller-fault clips, and it gave a false alarm on its first live run. A pre-flight check that operators trust more than it deserves is worse than no check. The station design never clears a drone after a timeout, abort, or unknown state (NFR-07), and REQ-04's 90 % detection target is reported as not met.

## Professional and Global Context

The station supports the pre-flight condition check that FAA Part 107 requires of a remote pilot (14 CFR 107.15); it does not replace the pilot's judgment, and the operator still owns the decision to fly. We build on published lab work (Papers 1 and 2) and a public dataset (CC BY 4.0), and every source is credited in the [NOTICE](../NOTICE) file and the Ethics Statement.

## Trade-off

The Week 3 essay weighed onboard inference (secure but heavy and power hungry) against a static ground check. We kept the ground check (CON-07), and the Fall work added a second trade-off: test length against accuracy. Longer holds at three throttles made the detector more accurate (all three conditions together scored a pooled AUC of 0.90, any single throttle 0.41 to 0.75), but they cost battery and time. Shortening the test is now the main engineering question for Spring.

## AI Use

The course syllabus allows generative AI for drafting and code assistance but not for the design decisions or written analysis that are assessed. Our team contract adds that the member who uses a tool is responsible for its output and must cite it. Claude (Anthropic, Claude Code) was used by Abhishek Chandra to draft and format documents (D0 to D2 write-ups, requirements, specification, plan, test plan, this report and essay), to write analysis code (TP1A, R2 modeling, the real-time detector), and to draft slides. The design decisions (sensor positions, joint records, the switch to the Mahalanobis detector, the 90th percentile cutoff, keeping S1-L4 reported apart) were made by the team with the advisor. Analysis code was rerun end to end and its numbers checked against the raw signal views. The full table of tools, users, tasks, and who verified each item is in the [Ethics Statement](../Ethics_Statement.md), Section 5. **[TBD: Taha Momayiz and Muslim Khzir add their own AI use rows.]**
