# R2 modeling: release r2 (Setups 1 to 3)

Analysis of the 2026-11-07 r2 recordings, following Prissha's modeling brief of 2026-11-10.
Raw data is read from `DATA/2026-11-07_r2/` (set `R2_ROOT` to override) and never modified.

## Stages

| Stage | Script | Status |
|---|---|---|
| S0 extract + checksum | (manual) | done, SHA256 112/112 OK |
| S1 EDA | `eda.py`, `bpf_track.py` | done, figures in `out_eda/` |
| S2 objects + features | `objects.py`, `features.py`, `splits.py`, `build_dataset.py` | done, tables in `out_data/` |
| S3 LR + S4 SVM | `supervised.py` | done, `out_sup/` |
| S5 clustering | `clustering.py` | done, `out_clu/` |
| S6 healthy-only grid | `detect.py` | done, `out_det/grid.csv` |
| S7 why / ablations | `why.py` | done, `out_why/` |

Findings: `REPORT.md`.

Run order:

    python eda.py
    python bpf_track.py
    python build_dataset.py --check     # pairing and leakage checks, object counts
    python build_dataset.py --spectra   # feature tables for the full grid

## Analysis-only trimming (confirmed by Abhishek 2026-11-10)

1. Crop mic and accel to the manifest common interval.
2. Cap each run at its nominal length (180 s healthy, 90 s fault). This removes the Setup 2 motor-off tail.
3. Drop the first 1 s (spin-up). `envelope_edges.png` shows spin-up finishes by 0.6 to 1.0 s.

Runs with a timing gap (HTrain017, PTest005, MTest001, MTest005) are kept and flagged (`gap_run`).

## Input objects

An input object is one location (setup + location) and one time slice of length L.
It takes the slice at the same offset in each of the C1, C2 and C3 runs, using the mic and accel of each one.
Inside one run, the mic slice and the accel slice cover the same host time.
Their first samples agree within 0.5 ms (`out_data/alignment_check.csv`), but the true board offset is unknown (see the release README).
C1, C2 and C3 were recorded one after another, so offset k pairs the k-th slice of each run. These slices are not simultaneous.

Grid:
- object length L: 5, 8, 10, 15, 20 or 30 s
- object overlap: 0 or 50%
- inner window W: one or more per L, step 1 s; W = L means no inner window

`out_data/object_counts.csv` gives the number of objects per group.

## Splits (`splits.py`)

- **Final, healthy only.** Train on S1 and S2, L1 to L3. Test on S1-L4 and S2-L4 (MH4+PH4) plus all of S3.
- **Exploratory LR/SVM.** Four folds, each holding out one S3 location. Healthy training data is subsampled to match the faulty count.
- **Guards.** A whole group is always on one side of a split. No test motor+prop pairing appears in training. L4 healthy never trains.

## Features (`features.py`)

- **Handcrafted, per condition and channel** (mic, accel x, y, z):
  - level, crest factor, kurtosis, skew
  - spectral shape: centroid, bandwidth, flatness, entropy, roll-off
  - band energy fractions
  - power at shaft orders 0.5x to 12x
  - noise floor between harmonics
- **Gain dependence.** Only `*_abs` columns depend on sensor gain. `gain_invariant()` drops them.
- **Order spectra.** Log PSD on a shaft-order axis, which lines up harmonics across RPM. Used for autoencoders and clustering.
- **Shaft rate.** Mic blade-pass peak (180 to 450 Hz) divided by 3.
