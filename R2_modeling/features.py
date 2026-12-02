"""Features for one segment (one condition, one sensor channel).

Two families:
  handcrafted(): about 30 scalars per channel. Names ending in _abs depend on
      sensor gain (absolute loudness); everything else is a ratio and does not.
      Use gain_invariant() to drop the _abs columns (arm gains differ, and arm 4
      is never in training).
  order_spectrum(): log PSD resampled on a shaft-order axis (frequency / shaft
      rate), so harmonics line up across runs that spin at different RPM.
      Input for autoencoders and clustering.

Shaft rate per segment = mic blade-pass peak (180 to 450 Hz) / 3. The accel
channels of the same condition reuse the mic estimate.
"""
from __future__ import annotations

import numpy as np
from scipy import signal, stats

import r2_data as rd

ORDERS_MIC = [0.5, 1, 2, 3, 4, 5, 6, 9, 12]
ORDERS_ACC = [0.5, 1, 2, 3, 4, 5, 6]   # 6x stays below accel Nyquist (1000 Hz) up to 166 Hz shaft
BANDS_MIC = [(20, 200), (200, 500), (500, 1000), (1000, 1500), (1500, 2500)]
BANDS_ACC = [(5, 100), (100, 250), (250, 500), (500, 750), (750, 1000)]
ORDER_GRID_MIC = np.linspace(0.25, 15.0, 120)
ORDER_GRID_ACC = np.linspace(0.25, 7.0, 55)  # 7x < 1000 Hz up to 142 Hz shaft (max seen ~135)


def _psd(x, fs, nper):
    nper = min(nper, len(x))
    return signal.welch(x - x.mean(), fs=fs, nperseg=nper, noverlap=nper // 2)


def shaft_hz(mic: np.ndarray) -> float:
    f, p = _psd(mic, rd.MIC_FS, 8192)
    s = np.where((f >= 180) & (f <= 450))[0]
    i = s[np.argmax(p[s])]
    if 0 < i < len(p) - 1:  # parabolic peak interpolation on log power
        a, b, c = np.log(p[i - 1: i + 2])
        d = 0.5 * (a - c) / (a - 2 * b + c)
    else:
        d = 0.0
    return (f[i] + d * (f[1] - f[0])) / rd.N_BLADES


def handcrafted(x: np.ndarray, fs: float, f0: float, kind: str) -> dict:
    x = x.astype(np.float64)
    xc = x - x.mean()
    rms = xc.std() + 1e-9
    f, p = _psd(x, fs, 4096 if kind == "mic" else 2048)
    p = p + 1e-12
    tot = p.sum()
    pn = p / tot
    out = {
        "rms_abs": np.log10(rms),
        "crest": np.abs(xc).max() / rms,
        "kurt": stats.kurtosis(xc),
        "skew": stats.skew(xc),
        "centroid": (f * pn).sum(),
        "bandwidth": np.sqrt(((f - (f * pn).sum()) ** 2 * pn).sum()),
        "flatness": np.exp(np.log(p).mean()) / p.mean(),
        "entropy": -(pn * np.log(pn)).sum() / np.log(len(pn)),
        "rolloff85": f[np.searchsorted(np.cumsum(pn), 0.85)],
        "f0_hz": f0,
    }
    for lo, hi in (BANDS_MIC if kind == "mic" else BANDS_ACC):
        out[f"band_{lo}_{hi}"] = 10 * np.log10(pn[(f >= lo) & (f < hi)].sum() + 1e-12)
    # harmonic (order) power relative to total, and the floor between harmonics
    harm = np.zeros_like(f, dtype=bool)
    for o in (ORDERS_MIC if kind == "mic" else ORDERS_ACC):
        fo = o * f0
        if fo >= f[-1]:
            out[f"ord_{o:g}"] = np.nan
            continue
        s = np.abs(f - fo) <= max(0.02 * fo, 2 * (f[1] - f[0]))
        harm |= s
        out[f"ord_{o:g}"] = 10 * np.log10(pn[s].sum() + 1e-12)
    floor = np.median(p[(~harm) & (f > 20)])
    out["floor_rel"] = 10 * np.log10(floor / p.max())
    out["harm_frac"] = 10 * np.log10(pn[harm].sum() + 1e-12)
    return out


def segment_features(mic: np.ndarray, acc: np.ndarray, prefix: str) -> dict:
    """All channels of one condition: mic + accel x, y, z."""
    f0 = shaft_hz(mic)
    feats = {}
    for name, x, fs, kind in [("mic", mic, rd.MIC_FS, "mic"),
                              ("ax", acc[:, 0], rd.ACC_FS, "acc"),
                              ("ay", acc[:, 1], rd.ACC_FS, "acc"),
                              ("az", acc[:, 2], rd.ACC_FS, "acc")]:
        for k, v in handcrafted(x, fs, f0, kind).items():
            if k == "f0_hz" and name != "mic":
                continue
            feats[f"{prefix}_{name}_{k}"] = v
    return feats


def order_spectrum(x: np.ndarray, fs: float, f0: float) -> np.ndarray:
    """Log10 PSD (normalized to unit total power) on the order grid (mic: 0.25 to 15x, accel: 0.25 to 7x)."""
    grid = ORDER_GRID_MIC if fs > 3000 else ORDER_GRID_ACC
    f, p = _psd(x, fs, 4096 if fs > 3000 else 2048)
    pn = p / (p.sum() + 1e-12)
    o = f / f0
    v = np.interp(grid, o, np.log10(pn + 1e-12), right=np.nan)
    return v


def gain_invariant(cols):
    return [c for c in cols if not c.endswith("_abs")]
