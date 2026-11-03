# TP1A sensor placement analysis

Scores the 4 candidate microphone positions (M1 to M4) and 4 vibration positions (V1 to V4)
from the TP1A session of 2026-10-14.

Run from this folder:

    pip install numpy pandas scipy scikit-learn
    python run_all.py "..\..\DATA\10-14-2026_TP1A" out

## Files

- `tp1a_core.py`: loading, true mic sample rate, steady-state detection
- `tp1a_metrics.py`: saturation, SNR, healthy-only anomaly scoring, 3-class test, C4 check
- `make_datasets.py`: CSVs behind the TP1A Sensor Placement dashboard
- `run_all.py`: runs everything, including the robustness reruns

## Corrections applied in analysis only (raw files untouched)

- Mic data is read at `meta.json -> boards.mic.measured_rate_hz` (about 6060 Hz),
  not the 8000 Hz the timestamps assume.
- Each run is trimmed to its steady part (motor on, 1 s cut from each end,
  level within 25% of the run median). C4 keeps its whole motor-on part.
- Noise floor uses only motor-off stretches at least 3 s after spin-down.

## Sensor naming

mic1..mic4 in the CSV = M1..M4; accel1..accel4 = V1..V4.
