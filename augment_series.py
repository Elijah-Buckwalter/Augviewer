"""Time series augmentations. Data is a float array shaped (time, channels)."""
import numpy as np

AUGS = [
    ("invert", "Invert values", None, None, None, ""),
    ("reverse", "Reverse time", None, None, None, ""),
    ("slice", "Window slice", 20, 95, 70, "%"),
    ("warp", "Time warp", 5, 90, 40, "%"),
    ("shift", "Time shift", -50, 50, 10, "%"),
    ("scale", "Scale", 10, 300, 150, "%"),
    ("offset", "Offset (std)", -200, 200, 50, "%"),
    ("smooth", "Smoothing", 2, 50, 5, "pt"),
    ("jitter", "Jitter (std)", 1, 100, 10, "%"),
    ("mask", "Time mask", 5, 60, 15, "%"),
]

def apply(x, ops, seed=42, pos=(0.5, 0.5)):
    x, n = x.copy(), len(x)
    t, std, rng = np.linspace(0, 1, n), x.std(0), np.random.default_rng(seed)
    resample = lambda at: np.stack([np.interp(at, t, col) for col in x.T], axis=1)
    if "invert" in ops:
        x = 2 * x.mean(0) - x
    if "reverse" in ops:
        x = x[::-1].copy()
    if "slice" in ops:  # keep a window and stretch it back to full length
        w = ops["slice"] / 100
        x = resample(pos[0] * (1 - w) + t * w)
    if "warp" in ops:  # smooth, monotonic distortion of the time axis
        x = resample(t + ops["warp"] / 100 * np.sin(2 * np.pi * t) / (2 * np.pi))
    if "shift" in ops:  # circular
        x = np.roll(x, int(n * ops["shift"] / 100), axis=0)
    x = x * ops.get("scale", 100) / 100 + std * ops.get("offset", 0) / 100
    if "smooth" in ops:
        w = min(int(round(ops["smooth"])), n)
        padded = np.pad(x, ((w // 2, w - 1 - w // 2), (0, 0)), mode="edge")
        x = np.stack([np.convolve(c, np.ones(w) / w, "valid") for c in padded.T], axis=1)
    if "jitter" in ops:
        x = x + rng.normal(0, 1, x.shape) * std * ops["jitter"] / 100
    if "mask" in ops:  # masked span is set to zero
        w = int(n * ops["mask"] / 100)
        start = int(pos[1] * (n - w))
        x[start:start + w] = 0
    return x
