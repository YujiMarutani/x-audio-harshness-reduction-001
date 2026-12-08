#!/usr/bin/env python3
"""Harshness reduction test (2026-12-08).

Detects narrow spectral peaks standing out in the 1.5-10 kHz "harsh" band
against a smoothed long-term spectrum, then applies gentle static cuts
at those frequencies in the FFT domain. Deterministic, measurement-first:
the script reports what it found and what it cut; whether it sounds better
is for human ears to judge.

Usage: python3 harshness-reduce-v01.py INPUT.wav OUTPUT.wav
Stdlib + numpy + scipy only.
"""
import json
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch
from scipy.ndimage import median_filter

BAND_LO, BAND_HI = 1500.0, 10000.0   # harsh band (Hz)
PEAK_THRESHOLD_DB = 2.5              # peak must exceed smoothed trend by this
MAX_CUT_DB = 4.0                     # per-peak cut cap
MAX_TOTAL_CUT_DB = 6.0               # combined cut cap at any frequency
SIGMA_OCT = 0.18                     # dip width (octaves, gaussian sigma)


def band_energies(freqs, psd):
    bands = [(1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (12000, 16000)]
    out = {}
    for lo, hi in bands:
        m = (freqs >= lo) & (freqs < hi)
        out[f"{lo//1000}-{hi//1000}k"] = float(10 * np.log10(np.trapz(psd[m], freqs[m]) + 1e-20))
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    sr, data = wavfile.read(src)
    if data.dtype == np.int16:
        x = data.astype(np.float64) / 32768.0
        out_dtype, scale = np.int16, 32767.0
    elif data.dtype == np.int32:
        x = data.astype(np.float64) / 2147483648.0
        out_dtype, scale = np.int32, 2147483647.0
    else:
        x = data.astype(np.float64)
        out_dtype, scale = np.float32, 1.0
    if x.ndim == 1:
        x = x[:, None]
    n, ch = x.shape
    mono = x.mean(axis=1)

    # Long-term average spectrum (Welch) on the mono mix
    freqs, psd = welch(mono, fs=sr, nperseg=8192)
    spec_db = 10 * np.log10(psd + 1e-20)

    # Smoothed trend in log-frequency: wide median filter over bins
    trend = median_filter(spec_db, size=151, mode="nearest")
    excess = spec_db - trend

    # Find peaks in the harsh band
    in_band = (freqs >= BAND_LO) & (freqs <= BAND_HI)
    peaks = []
    idx = np.where(in_band)[0]
    for i in idx:
        if excess[i] >= PEAK_THRESHOLD_DB and excess[i] >= excess[i - 1] and excess[i] >= excess[i + 1]:
            # merge peaks within 1/12 octave: keep the stronger
            if peaks and freqs[i] < peaks[-1][0] * 2 ** (1 / 12):
                if excess[i] > peaks[-1][1]:
                    peaks[-1] = (float(freqs[i]), float(excess[i]))
            else:
                peaks.append((float(freqs[i]), float(excess[i])))
    peaks.sort(key=lambda p: -p[1])
    peaks = peaks[:8]

    # Build the gain curve (dB) on the rFFT grid and apply per channel
    nfft = 1 << int(np.ceil(np.log2(n)))
    grid = np.fft.rfftfreq(nfft, d=1.0 / sr)
    gain_db = np.zeros_like(grid)
    applied = []
    for f0, e in peaks:
        cut = min(e, MAX_CUT_DB)
        with np.errstate(divide="ignore"):
            oct_dist = np.abs(np.log2(np.where(grid > 0, grid, 1.0) / f0))
        gain_db -= cut * np.exp(-0.5 * (oct_dist / SIGMA_OCT) ** 2)
        applied.append({"freq_hz": round(f0, 1), "excess_db": round(e, 2), "cut_db": round(cut, 2)})
    gain_db = np.maximum(gain_db, -MAX_TOTAL_CUT_DB)
    gain_lin = 10 ** (gain_db / 20.0)

    y = np.empty_like(x)
    for c in range(ch):
        spec = np.fft.rfft(x[:, c], n=nfft)
        y[:, c] = np.fft.irfft(spec * gain_lin, n=nfft)[:n]

    peak_out = np.max(np.abs(y))
    norm = 1.0
    if peak_out > 0.99:
        norm = 0.99 / peak_out
        y *= norm

    wavfile.write(dst, sr, (y * scale).astype(out_dtype))

    _, psd_after = welch(y.mean(axis=1), fs=sr, nperseg=8192)
    report = {
        "input": src,
        "output": dst,
        "sample_rate": sr,
        "channels": int(ch),
        "duration_sec": round(n / sr, 2),
        "detected_peaks": applied,
        "band_energy_db_before": band_energies(freqs, psd),
        "band_energy_db_after": band_energies(freqs, psd_after),
        "rms_db_before": round(float(20 * np.log10(np.sqrt(np.mean(mono ** 2)) + 1e-20)), 2),
        "rms_db_after": round(float(20 * np.log10(np.sqrt(np.mean(y.mean(axis=1) ** 2)) + 1e-20)), 2),
        "peak_before": round(float(np.max(np.abs(x))), 4),
        "peak_after": round(float(np.max(np.abs(y))), 4),
        "normalization_applied": round(float(norm), 4),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
