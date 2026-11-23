# Run Sheet: Fall Design Presentation

**Team:** AeroSense: Abhishek Chandra (CS), Taha Momayiz (CpE), Muslim Khzir (CS)\
**Deck:** `Presentation/AeroSense_Presentation_Final.pptx` (slides 1 to 10 presented, 11 to 16 backup)\
**Limit:** 10 minutes presenting plus 5 minutes of questions **[TBD: confirm with instructor]**\
**Slot:** **[TBD: our slot and the team before us, from the posted order]**

Red **[TBD]** marks a fact the team has not confirmed yet. Speaker assignments and seconds are a draft for the team to confirm (course rule: Claude drafts, team confirms).

## 1. Slide Plan

| Slide | Title | Speaker | Start | Seconds | Hand-off line (last words before the next speaker) |
|---|--------------|-----|---|----|------------------|
| 1 | AeroSense: A Pre-Flight Health Check for Drones | Abhishek | 0:00 | 40 | (continues) |
| 2 | Team and Advisors | Abhishek | 0:40 | 20 | "Taha will give you the whole project in one paragraph." |
| 3 | Project Abstract | Taha | 1:00 | 55 | "So who is this for?" (continues) |
| 4 | Who It Serves | Taha | 1:55 | 45 | "Here is how the pieces fit together." (continues) |
| 5 | How It Works | Taha | 2:40 | 60 | "Muslim will walk you through the limits we designed within." |
| 6 | Four Constraints Shape the Design | Muslim | 3:40 | 65 | "Inside those limits, here is what we have built so far. Abhishek." |
| 7 | Progress: The Detector Works on Recorded Data | Abhishek | 4:45 | 135 | "Muslim will take you through what we deliver by December." |
| 8 | By the End of This Term (Dec 4) | Muslim | 7:00 | 70 | "Taha, who does what?" |
| 9 | Division of Work | Taha | 8:10 | 40 | "Muslim will show you what you will see at the Expo." |
| 10 | What You Will See at the Expo | Muslim | 8:50 | 70 | "Thank you. We are happy to take questions." |
| | **End** | | **10:00** | **600** | |

Per member: Abhishek 195 s, Taha 200 s, Muslim 205 s (within 10 s of each other).

## 2. Speaking Roles

| Role | Who |
|----|----------------|
| Opens the talk | Abhishek |
| Closes and opens Q&A | Muslim |
| Timekeeper | **[TBD: proposed Taha]**. Checkpoints: slide 7 starts by 4:45, slide 9 by 8:10. Hand signal at 9:00. |
| Clicker | Each speaker advances their own slides |
| Q&A router | Muslim repeats the question and names the owner from the table below |
| Brings the USB backup | **[TBD]** |

## 3. Anticipated Questions

| # | Question | Owner | Short answer |
|--|------------|----|------------------------|
| Q1 | Why use both a microphone and a vibration sensor? | Abhishek | In our tests vibration alone scored 0.75 AUC and the microphone alone 0.33, but together 0.90. Vibration catches imbalance; the microphone adds blade and bearing detail. |
| Q2 | Why train on healthy data only? | Abhishek | Faults are rare and varied, and we cannot break every part. A healthy-only model flags anything unusual. A supervised model trained on some faults missed the fault types it had not seen. |
| Q3 | A different healthy motor or prop looks "unusual" too. How do you avoid false alarms? | Abhishek | Partly open. Each motor and prop pair has its own fingerprint. Adding pairs to training raised AUC from about 0.5 to 0.90, so Setups 5 to 7 add three more. Next step: a cutoff rule that survives new hardware. |
| Q4 | Why did the live run flag a healthy motor? | Abhishek | We have not resolved that yet. Suspects: low battery, the broken gain knob on mic 4, and arm 4 never being in training. Next step: rerun with full logs and replay the recording through the same code. |
| Q5 | How long does a check take, and how much battery? | Muslim | About 75 s of spinning now, longer than our 10 to 30 s target (CON-06). Each throttle catches different faults, so cutting one costs detection. We log battery on every run and will decide with data. |
| Q6 | What happens if the laptop crashes while motors spin? | Muslim | By design, the motor test command expires after 1.5 s and the laptop resends it every 0.5 s, so the motors stop on their own. Status of the bench test: **[TBD: Muslim, T06 result]**. |
| Q7 | How does the verdict reach the autopilot? | Muslim | Planned for spring, over the USB MAVLink link: the laptop writes the verdict as a PX4 parameter and the arming check reads it. If that path fails on the bench, the fallback is a laptop-only verdict. |
| Q8 | Why no Wi-Fi? | Muslim | A station wired to an autopilot should not be reachable over the air (CON-03). Every link is USB and nothing goes to the cloud. |
| Q9 | How did you pick sensor positions? | Taha | Test Plan 1A put eight candidate spots on one test arm and ran healthy, prop-fault and motor-fault blocks. Spots V3 and M4 separated healthy from faulty best; gains were tuned so nothing clips. |
| Q10 | How do you know which arm failed? | Taha | One microphone and one vibration sensor per arm, and motors spin one at a time, so each score belongs to one arm. |
| Q11 | What about room noise? | Taha | Microphones sit just above the props, so motor sound dominates. A motors-off ambient recording is in the test plan. |
| Q12 | How does this compare with last year's 95 %? | Abhishek | Different data and a stricter test: the test arm was never seen in training. We catch 24 of 28 faults with 0 false alarms on that arm; propeller faults are the weak spot. |
| Q13 | Does it work on a different drone? | Abhishek | Not tested. The model is per airframe; a new drone needs its own healthy baseline recording first. |

## 4. Rehearsal Log

Rule: log at least one full-group timed rehearsal before the deck is frozen. Most first runs are 15 to 25 % long; cut content, do not speak faster.

| # | Date | Present | Total | Abhishek (1, 2, 7) | Taha (3, 4, 5, 9) | Muslim (6, 8, 10) | Cuts or changes made |
|--|----|-----|----|------|------|------|----------|
| R1 | **[TBD]** | **[TBD]** | **[TBD]** | **[TBD]** / 3:15 | **[TBD]** / 3:20 | **[TBD]** / 3:25 | **[TBD]** |
| R2 | | | | | | | |

## 5. Backup Copy

- [ ] Final deck (PPTX and PDF) on a USB drive. Holder: **[TBD]**
- [ ] Same files in OneDrive, available offline
- [ ] Opened and clicked through on a machine none of us owns (lab or library PC). Date: **[TBD]**
- [ ] Demo fallback video on the same USB drive

## 6. Recording (Week 13 video)

All three present, PowerPoint Record Slide Show, target 9:00 to 9:45. Link location, who posts the deck and video links in the Team Table row, and the test clip date are open item O5 in `Advisor_Feedback.md`.
