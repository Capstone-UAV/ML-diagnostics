# R2 modeling report: Setups 1 to 3 (draft for team review)

Data: release r2, 36 runs. Brief: Prissha, 2026-11-10. Code and figures: this folder.
Status: draft for Abhishek to check before anything goes to Prissha.

## 1. Setup

- **Input object** = one location, the same time slice from each of C1, C2 and C3, with mic + accel x, y, z.
- **Features:** 270 per object, from the handcrafted set (shape, spectral, shaft-order and noise-floor features).
  They are gain-invariant by default, and shaft rate is left out.
- **Trims** (analysis only): crop to the common interval, cap at the nominal length, drop the 1 s spin-up.
- **Final models** train on healthy S1 and S2, L1 to L3 only.
  The main test set is S2-L4 healthy plus all of S3.
  S1-L4 is reported separately because its C3 run (HTest003) drifts from 7074 to 5457 RPM. A sagging battery is likely.

**Metric choice.** A fault test against S2-L4 alone looks perfect for several models, and that is misleading.
Healthy hardware the model has not seen scores as anomalous as faults (section 4).
So the main metric is the **pooled AUC**: fault objects vs all unseen healthy objects.
The unseen healthy objects are S2-L4 plus each training group scored by a model fitted without it.
This is conservative, since those held-out groups are scored by models trained on 5 groups instead of 6.

## 2. Exploratory data analysis (`out_eda/`)

- Spin-up ends by about 1 s, so the 1 s trim is enough. No clipping.
- RPM at a fixed throttle varies from run to run. At C3 it ranges from 6885 to 8020, with a mean of about 7500.
- **Mic:** the spectrum is the blade-pass harmonics, and faults add no clear new tone.
  The motor fault on arm 3 raises the broadband floor at C3, which fits a bearing fault.
- **Accel z:** prop fault PF1 shows a strong 1x shaft peak, the classic imbalance sign.
  PF2 shows no clear sign.

## 3. Supervised, exploratory (`out_sup/`)

Logistic regression, healthy vs faulty, 4 folds each holding out one S3 location. Healthy data was balanced to the faulty count, over 5 seeds.

| Feature set | AUC, held fault vs S2-L4 | Recall at 0.5 |
|---|---|---|
| Both sensors | 0.90 | 0.41 |
| Accel only | 0.99 | 0.54 |
| Mic only | 0.30 | 0.01 |

- The model ranks the held fault well but sets the decision boundary in the wrong place.
  Each fault location differs from healthy in its own way, so a boundary learned on the other three faults misses the fourth.
- The mic alone scores below chance. Mic features carry arm identity, even after gain normalization.
- **Control:** the same scores also separate two healthy groups (S1-L4 vs S2-L4) to a degree (AUC about 0.25, reversed).
  So part of any group difference is session or hardware, not fault.

**SVM, 3 classes** (healthy / prop fault / motor fault):
- The RBF kernel calls everything healthy.
- Linear on accel gets the fault type right for PF1 (65%) and MF1 (90%), but 0% for PF2 and MF2.
- Telling prop faults from motor faults does not yet generalize across hardware.

## 4. Clustering (`out_clu/`)

- Clusters follow the setup-location group (silhouette 0.8) and the arm (ARI 0.4 to 0.66). They do not follow fault (ARI about 0).
- Each motor + prop pairing forms its own tight island.
  A fault run is one more island, usually next to the healthy islands of the same arm.
- **The difference between healthy hardware pairings is about as large as the fault effect.**
  This is the main limit on every model below.

## 5. Healthy-only models (`out_det/grid.csv`, `out_why/`)

Six detectors were tested across:
- object length 5 to 30 s
- object overlap 0 or 50%
- inner window
- 7 decision schemes

Pooled AUC with no inner window, no overlap, and a 95% CI from a bootstrap within groups:

| Model | L = 5 | L = 10 | L = 15 | L = 20 |
|---|---|---|---|---|
| **Mahalanobis** (PCA + shrinkage covariance) | 0.71 | **0.90** (0.86 to 0.94) | 0.86 | 0.86 |
| Autoencoder (MLP) | 0.50 | 0.46 | 0.55 | 0.42 |
| kNN distance | 0.49 | 0.51 | 0.52 | 0.46 |
| One-class SVM | 0.46 | 0.46 | 0.47 | 0.40 |
| Isolation forest | 0.38 | 0.45 | 0.46 | 0.45 |
| GMM | 0.36 | 0.29 | 0.18 | 0.24 |

**Best configuration:** Mahalanobis, L = 10 s, no inner window.
- Pooled AUC 0.90, or 0.92 with 50% overlap.
- Dropping any one group gives 0.89 to 0.96.
- Recall at a 10% pooled false-alarm rate: 0.78.
- S2-L4 false alarms: 0. S1-L4 false alarms: 12%.

## 6. Why (the advisor's questions)

**Why Mahalanobis wins.** It fits one broad ellipsoid over all six healthy pairings, so a new healthy pairing tends to fall inside it.
The other detectors model the local density around each training island:
- kNN, isolation forest, one-class SVM, the autoencoder and GMM all do this.
- So any unseen pairing looks anomalous, healthy or not.
- GMM goes below chance because it locks onto the islands most tightly.

Per-group scores (`group_scores.csv`) show this directly:

| Group | Median Mahalanobis score |
|---|---|
| Unseen healthy pairings | 6 to 20 |
| Prop faults | 18 to 19 |
| Motor faults | 26 to 28 |
| S2-L4 | 4 |

**Why 10 s objects.**
- At 5 s the features are noisier: pooled AUC 0.71, and 0.79 at 8 s.
- Above 10 s there is no gain (0.86 at 15 and 20 s), and there are fewer objects to train on and to test.
  At 30 s there are only 2 objects per fault location, which is too few to judge.

**Why no inner sliding window.**
- Shorter windows make each window's features noisier.
  Averaging window scores (window without voting) does not recover the loss. At L = 10: W = 3 gives 0.50, W = 5 gives 0.59, W = 8 gives 0.74, no window gives 0.90.
- Voting (majority, any-faulty, fault-weighted, hybrid) stays near 0.46.
  At a threshold set for 5% false alarms on unseen healthy pairings, almost no window ever crosses it. So the votes carry no information.
- The one exception is L = 30 with W = 20 (0.93). That rests on 2 objects per fault location and is not reliable.
- Voting may become useful once the threshold can be set more tightly, which needs more healthy pairings.

**Why 0 vs 50% object overlap matters little.** 50% overlap gives slightly more training objects (0.92 vs 0.90 at L = 10). The objects are highly correlated, so this is not new information.

**Why all three conditions** (ablation, Mahalanobis, L = 10):

| Conditions used | Pooled AUC |
|---|---|
| C1 only | 0.75 |
| C2 only | 0.56 |
| C3 only | 0.41 |
| C1 + C2 | 0.83 |
| All three | 0.90 |

Each condition catches different faults. For example, C1 alone flags MF1 and C3 alone flags PF1. This supports the joint input object.

**Why both sensors:**

| Sensors used | Pooled AUC |
|---|---|
| Mic only | 0.33 |
| Accel only | 0.75 |
| Both | 0.90 |

The mic is poor alone because it encodes arm identity, but it adds information when combined with the accel.

**Why gain-invariant features and no shaft rate.** Adding level or shaft rate leaves AUC the same (0.90 to 0.91) but doubles S1-L4 false alarms, from 12% to 24%. Those features track battery and throttle, not fault.

**Why handcrafted features over order spectra.** Order spectra give 0.73. With 855 inputs and only 6 healthy pairings, they overfit the pairings.

## 7. Caveats the numbers depend on

1. **The real sample size is groups, not clips.**
   We have 6 healthy training pairings, 2 healthy test groups and 4 fault groups. Clips from one run are strongly correlated.
   Every number here is exploratory.
2. **Setup 3 mixes up fault type and arm.**
   Prop faults were only on arms 1 and 2, and motor faults only on arms 3 and 4.
   Since every pairing has its own fingerprint and the mic encodes arm identity, a fault-type classifier could be learning the arm.
   This is why the SVM's fault-type results cannot be trusted yet.
3. **Setup 3 was its own session.**
   All faults were recorded in one Setup 3 session on 2026-11-04. That is the same day as Setup 2 (Setup 1 was on 2026-11-03), but a separate rig setup and battery history, and with no healthy run inside it.
   Some of what separates faults from healthy could be session (mounting, battery, temperature).
   The healthy control in section 3 (S1-L4 vs S2-L4 separate at AUC about 0.25) shows that sessions differ measurably.
4. **S1-L4 / HTest003 RPM drift.**
   Every S1-L4 object contains this C3 run, and the best model raises false alarms on 12% of S1-L4 objects.
   Setup 1 has no battery log, so the cause cannot be confirmed.
5. **Timing-gap runs** (HTrain017, PTest005, MTest001, MTest005) were kept.
   One lost packet shifts later samples by 13 to 32 ms. Spectral features over 10 s do not depend on that.
   Mic-to-accel alignment would, but no feature uses it.
   Removing these runs would remove whole groups (one healthy training group, three fault groups), so no "without" result was computed.
6. **Threshold.** The 5% false-alarm threshold is set by the most unusual healthy pairing (S2-L3).
   So the ranking (pooled AUC 0.90) is better than detection at a fixed threshold.
   Recall is 0.78 at 10% pooled false alarms, but most faults fall below the 5% line.

## 8. Follow-up experiments (`extra.py`, `out_extra/`)

**E1. Does more healthy hardware help?** I trained the Mahalanobis model on every subset of n of the 6 healthy training pairings.
Each subset was scored against the faults and all healthy hardware it had not seen.

| Pairings in training | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| Mean pooled AUC | 0.52 | 0.48 | 0.63 | 0.90 | 0.90 |
| Range over subsets | 0.31 to 0.99 | 0.24 to 0.75 | 0.29 to 0.89 | 0.67 to 1.00 | (one) |

- With 4 or fewer pairings the model is near chance, and the result depends heavily on which pairings were used. It becomes reliable at 5 to 6.
- So we are at the edge of having enough healthy hardware. More pairings is the change most likely to help, and also to make the threshold stable.
- The test set grows as n shrinks (more unseen healthy groups), so the columns are not perfectly comparable. The trend is still clear.

**E2. Does a per-arm healthy baseline help?** I subtracted from each object the average features of a healthy baseline recorded on the same arm with other hardware.
S1-La uses S2-La, S2-La uses S1-La, and S3-La uses both. This covers arms 1 to 3 only, because arm 4's only healthy data is the holdout.

| | Plain | Per-arm baseline |
|---|---|---|
| Pooled AUC (arms 1 to 3) | 0.87 | 0.82 |
| Median score, healthy groups | 6 to 20 | 9.6 to 11.0 |
| PF1 (S3-L1) detected at 10% false alarm | 50% | 100% (median score 19 -> 45) |
| PF2 (S3-L2) detected | 50% | 25% (median 18 -> 10) |
| MF1 (S3-L3) detected | 100% | 100% |

- The baseline does what it should for healthy hardware: every healthy group lands at the expected score of about 10, so the hardware fingerprint is gone.
- PF1, whose baseline includes the same motor and arm (MH3 on arm 1 in S2), stands out much more.
- PF2 disappears. Its baseline motors (MH3 in S1, MH1 in S2) only half match its own motor (MH1).
  So PF2's plain-model anomaly may have been partly hardware difference rather than the damaged prop.
- **Takeaway:** a baseline helps most when it uses the same motor and prop, recorded healthy. A preflight station could record exactly that when a drone is commissioned.
  This dataset cannot test that cleanly. The recording suggestions below would let it.

## 9. Suggested next steps: data recording

In priority order. Each one says which result it addresses.

1. **Record a third clean healthy setup with the 3 pairings never recorded:** MH1+PH3, MH2+PH1, MH3+PH2 (addresses E1).
   - That completes all 9 combinations of MH1 to MH3 with PH1 to PH3, and raises training from 6 to 9 pairings.
   - Put each pairing on an arm where that motor or prop has not been yet. One option: MH2+PH1 on arm 2 (both new to that arm), MH1+PH3 on arm 3, MH3+PH2 on arm 1.
   - Cost: 12 runs at 3 min, the same as one setup.
2. **Keep Setup 4 (Demo Mixed) as planned.** It moves MF1 to arm 2 and PF1 to arm 3, which separates fault type from arm (caveat 2). It also records healthy runs in the same session as faults (caveat 3).
   - One change in how its results are read: L1 MH3+PH1 is a training pairing (S2-L1, same arm).
   - Report it as a repeatability check (same hardware, new day), not as a test on unseen healthy hardware. Otherwise it will flatter the results.
   - If one slot can change, an unseen healthy pairing there would be a stronger test.
3. **Add before/after pairs for every fault.** Record the same motor on the same arm with a healthy prop, then with the faulty prop, in the same session.
   For motor faults, keep the prop and arm and swap in a healthy motor.
   This gives the same-hardware baseline that E2 says matters, and it removes the session confound.
4. **Repeat one pairing after unmounting and remounting** (e.g. MH4+PH4 twice in one session).
   This measures how much a pairing changes just from being remounted. The model needs to tolerate that, and we have no estimate of it today.
5. **Log battery voltage on every run, and swap the battery at a fixed voltage.** Setup 1 has no battery log, HTest003 drifted, and MTest003 ran faster on a fresh battery.
   If PX4 reports ESC RPM, log it too: same throttle gave 6885 to 8020 RPM at C3.
   Consider re-recording S1-L4 C3.
6. **Record 30 s with motors off at the start of each session.** This gives an ambient noise reference and catches rig or sensor problems before data is collected.
7. **Fault runs:** 180 s if the faulty hardware allows, or a second round on another day.
   Each fault location now gives only 8 objects of 10 s. That is the bottleneck for any supervised or fault-type work.
8. **Mic 4** has a fixed gain (broken trimpot) and sits on the holdout arm.
   Gain-invariant features soften this, but if the rig is ever reworked, a matched mic on arm 4 removes one difference between the holdout and the training arms.

## 10. Suggested next steps: modeling

1. **Keep "unseen hardware" as the standard test.** Report pooled AUC (and recall at a fixed pooled false-alarm rate) with every training pairing scored out of group.
   Testing against one healthy holdout group alone gave misleadingly perfect numbers here.
2. **Re-run the grid after the next recordings.** Object length, inner windows and voting should be re-tested once the threshold is not dominated by one unusual pairing.
   With more pairings, voting may start to help.
3. **Build baseline-relative features from same-hardware healthy runs** (once item 3 above exists), and compare them with the plain model on the same groups.
4. **Hold off on deep models** (CNN autoencoder on spectrograms) until there are clearly more than 6 healthy pairings. Every high-capacity model tried here learned the pairings instead of health.
5. **Fault type (prop vs motor):** revisit after Setup 4, when each fault type appears on more than one arm.
6. **Majority vote across rounds/entries.** This was the earlier plan for joint entry records. Use it as the final decision layer once repeated rounds of the same location exist.
7. **Threshold policy.** For a pre-flight check, missing a fault is worse than a false alarm. Agree with Prissha on a target false-alarm rate (for example 10%) and pick the threshold from pooled unseen healthy data.

## Figures (`out_viz/`, made by `viz.py`)

Visual walkthrough page (private, share from its menu): https://claude.ai/artifact/9MXF3bTtXgEL6cPL3gVWqo

| Figure | Shows |
|---|---|
| `1_raw_to_objects.png` | A raw 3 min run, the trimmed edges, the 10 s slices, and 50 ms zooms showing blade pass and shaft turn |
| `2_input_object.png` | One input object: 3 conditions x 4 channels, as spectra |
| `3_features_from_psd.png` | How one spectrum becomes features (shaft orders, bands, centroid, noise floor) |
| `4_object_compare.png` | Feature matrices (z-scores vs healthy training) of a healthy, holdout, prop-fault and motor-fault object |
| `5_rpm.png` | RPM per run and the HTest003 drift |
| `6_mahalanobis.png` | Mahalanobis idea on a toy example, the real data on 2 PCA directions, nearest-neighbour map for contrast |
| `6b_mahalanobis_directions.png` | Score contribution per PCA direction: faults stand out on low-variance directions |
| `7_scores.png` | Real scores per group with the 5% threshold |
| `8_windows_voting.png` | Inner windows and why voting does not fire |

## Reproduce

    python eda.py; python bpf_track.py
    python build_dataset.py --spectra
    python supervised.py
    python clustering.py
    python detect.py
    python why.py --model maha --L 10
    python viz.py
    python extra.py
