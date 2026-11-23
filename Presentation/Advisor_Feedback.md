# Advisor Feedback Log: Fall Design Presentation Draft

**Team:** AeroSense: Abhishek Chandra (CS), Taha Momayiz (CpE), Muslim Khzir (CS)\
**Advisor:** Prissha Chawla (primary). Lab director: Dr. Manish Kumar.\
**Deck:** `Presentation/AeroSense_Presentation_Draft.pptx` (draft v0.2) and its PDF, in this folder.\
**Assignment:** Week 12, Presentation Draft and Documented Advisor Feedback (official Assignment #8, draft stage).

Red **[TBD]** marks a fact the team has not confirmed yet.

## 1. Meeting Record

| Field | Record |
|----|--------------------|
| Date | Written feedback received 2026-11-15 (Teams message). Follow-up meeting Monday 2026-11-16. Earlier modeling brief: voice notes, 2026-11-10. |
| Duration | **[TBD: minutes, Monday meeting]** |
| Attendees | Prissha Chawla, Abhishek Chandra, **[TBD: Taha Momayiz, Muslim Khzir present?]** |
| Format | **[TBD: in person in the lab, or Teams call]** |
| Version reviewed | No slide deck was reviewed. Prissha reviewed the detector results that slide 7 (Progress) reports: `ADVISOR_ANSWERS.md` and the figures on branch `feature/r2-modeling` (commits `dca3628`, `df5fde2`). Her comments were applied to draft v0.2. A review of the deck itself is open item O2. |

## 2. Feedback Log

| # | Slides | What the advisor said | Response | Change made | Owner | Status |
|--|---|--------------|--------------|--------------|-----|-----|
| F1 | 7 | Build two versions of the best model: one that prefers false alarms and one that prefers missed faults, with a confusion matrix for each. | Modified. Both were built. The miss-preferring version (95th percentile cutoff) catches almost no faults, so the slide shows one agreed operating point (90th percentile of healthy scores) and the notes explain why. | Slide 7 chart uses the agreed cutoff; speaker notes state the other version and its result. | Abhishek | Done |
| F2 | 7 | Recall is low. Show whether misses depend on fault type (propeller vs motor) or are even. | Accepted. | Slide 7 chart splits faults caught by type: motor 14 of 14, propeller 10 of 14. | Abhishek | Done |
| F3 | 7 | Say exactly how the 3 minute runs are cut, and how many test pieces each location has. | Accepted. | Slide 7 caption states 20 s pieces with a majority of 3 votes; each bar label gives the count (14, 14, 16). | Abhishek | Done |
| F4 | 7 | Check that errors, especially false alarms, are not bunched in the first or last 10 s of a file (spin-up, cool-down). | Accepted. Checked on test and training data: no edge effect. Too detailed for the slide. | One line in the slide 7 speaker notes. | Abhishek | Done |
| F5 | 7, 10 | Try voting across overlapping windows, both "any window faulty" and majority. | Accepted. Majority voting raised faults caught without adding false alarms on the unseen healthy arm. | Agreed detector (20 s pieces, 50 % overlap, majority) is the one on slide 7 and the one the Expo demo (slide 10) will run. | Abhishek | Done |
| F6 | 7, 8 | Are the missed faults concentrated in one motor, propeller, location, or fault type? | Accepted. All misses are propeller faults, and each fault sits on one arm, so fault and arm cannot yet be separated. | Slide 7 shows the propeller gap; slide 8 goal 1 (record Setups 5 to 7 with new motor and propeller pairs) is the fix. | Abhishek, Taha | Done (slide); recording open, see O6 |
| F7 | 7 | (Nov 10 brief) Train only on healthy data from arms 1 to 3 of Setups 1 and 2. Arm 4 and all of Setup 3 are test only, so models can be compared fairly. | Accepted. | Slide 7 caption: "Arm 4 and all fault runs never used in training." | Abhishek | Done |
| F8 | 7 | (Nov 10 brief) Do not just report the best model; explain why it wins and why these parameters. | Modified. A ten-minute talk has no room for the comparison, so the reasons go into the Q&A answers instead of a slide. | Run sheet questions Q1, Q2 and Q12 carry the short "why" answers; full comparison stays in `REPORT.md`. | Abhishek | Done |
| F9 | 7, 8 | Model improvements, discussed at the Monday 2026-11-16 meeting. | **[TBD: what Prissha said]** | **[TBD]** | Abhishek | Open (O1) |

## 3. Summary of Changes

Prissha's feedback was about the evidence behind our progress claim, so almost every change landed on slide 7. The progress chart now reports one agreed operating point and splits faults caught by type, which makes the propeller gap visible instead of hiding it in an average. The caption says how runs are cut into test pieces and that the test arm and all fault runs were never used in training. Slide 8 now ties that gap to its fix, three new recording setups with new motor and propeller pairs. Detail she asked us to check but that does not change the story (edge effects, the miss-preferring model) moved to the speaker notes and the Q&A answers.

## 4. Open Items

| # | Item | Owner | Expected close |
|--|--------------------|-----|-------|
| O1 | Fill in F9 and the meeting record fields (duration, attendees, format) from the Monday 2026-11-16 meeting. | Abhishek | **[TBD: proposed 2026-11-24]** |
| O2 | 15 minute review of draft v0.2 with Prissha before the deck is frozen; log any new rows here. | Abhishek | **[TBD: date of review]**, at least 48 h before our slot |
| O3 | Taha and Muslim confirm their slides, speaker notes, and seconds (slides 3 to 6, 8 to 10). | Taha, Muslim | **[TBD: proposed 2026-11-25]** |
| O4 | Add Taha's and Muslim's emails to slide 2; fill their AI-use line on the last backup slide. | Taha, Muslim | **[TBD: proposed 2026-11-25]** |
| O5 | Recording plan blanks: where the video link lives, who posts the links, test clip date. | Team | **[TBD: proposed 2026-11-25]** |
| O6 | Record Setups 5 to 7 and rerun the live detector on arm 4 with full logs (slide 7 open risk). | Abhishek, Taha, Muslim | 2026-12-04 (draft, team to confirm) |

## AI Use

Claude (Anthropic) drafted this log from the advisor's written asks and our result files, and drafted the deck. Abhishek checked every row against the advisor's messages and the repository. Rows marked [TBD] are left for the people who were in the meeting.
