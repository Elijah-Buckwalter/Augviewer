"""Audio augmentations. Data is (mono float samples, sample rate)."""
import numpy as np
from scipy import signal

AUGS = [
    ("reverse", "Reverse", None, None, None, ""),
    ("speed", "Speed", 50, 200, 125, "%"),
    ("stretch", "Time stretch", 50, 200, 125, "%"),
    ("pitch", "Pitch shift", -12, 12, 4, "st"),
    ("shift", "Time shift", -50, 50, 10, "%"),
    ("gain", "Gain", -30, 30, 6, "dB"),
    ("lowpass", "Low-pass", 200, 8000, 2000, "Hz"),
    ("highpass", "High-pass", 50, 4000, 500, "Hz"),
    ("noise", "Noise (SNR)", 0, 40, 15, "dB"),
    ("tmask", "Time mask", 5, 60, 15, "%"),
    ("fmask", "Frequency mask", 5, 60, 15, "%"),
]

def stretch(x, rate):
    """Phase vocoder: change duration, keep pitch. rate > 1 is faster."""
    _, _, s = signal.stft(x, nperseg=1024, noverlap=768)
    s = np.pad(s, ((0, 0), (0, 2)))
    steps = np.arange(0, s.shape[1] - 2, rate)
    i, frac = steps.astype(int), steps % 1
    mag = (1 - frac) * np.abs(s[:, i]) + frac * np.abs(s[:, i + 1])
    expected = 2 * np.pi * 256 * np.arange(s.shape[0])[:, None] / 1024
    delta = np.angle(s[:, i + 1]) - np.angle(s[:, i]) - expected
    delta -= 2 * np.pi * np.round(delta / (2 * np.pi))
    phase = np.angle(s[:, :1]) + np.cumsum(expected + delta, axis=1) - (expected + delta)
    y = signal.istft(mag * np.exp(1j * phase), nperseg=1024, noverlap=768)[1]
    return signal.resample(y, int(len(x) / rate)) if len(y) == 0 else y[:int(len(x) / rate)]

def apply(data, ops, seed=42, pos=(0.5, 0.5)):
    x, sr = data
    x = x[::-1].copy() if "reverse" in ops else x.copy()
    if "speed" in ops:
        x = signal.resample(x, int(len(x) * 100 / ops["speed"]))
    if "stretch" in ops:
        x = stretch(x, ops["stretch"] / 100)
    if "pitch" in ops and round(ops["pitch"]):
        factor, n = 2 ** (ops["pitch"] / 12), len(x)
        x = signal.resample(stretch(x, 1 / factor), n)
    n = len(x)
    if "shift" in ops:
        x = np.roll(x, int(n * ops["shift"] / 100))
    x = x * 10 ** (ops.get("gain", 0) / 20)
    for key in ("lowpass", "highpass"):
        if key in ops:
            cutoff = min(ops[key], 0.45 * sr)
            x = signal.sosfiltfilt(signal.butter(6, cutoff, key, fs=sr, output="sos"), x)
    if "noise" in ops:
        rms = np.sqrt(np.mean(x ** 2))
        x = x + np.random.default_rng(seed).normal(0, rms * 10 ** (-ops["noise"] / 20), n)
    if "tmask" in ops:
        w = int(n * ops["tmask"] / 100)
        start = int(pos[0] * (n - w))
        x[start:start + w] = 0
    if "fmask" in ops:
        f = np.fft.rfft(x)
        w = int(len(f) * ops["fmask"] / 100)
        start = int(pos[1] * (len(f) - w))
        f[start:start + w] = 0
        x = np.fft.irfft(f, n)
    return np.clip(x, -1, 1), sr
