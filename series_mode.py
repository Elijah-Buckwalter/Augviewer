import csv
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
import augment_series
from viewer import Viewer

TIME_NAMES = {"t", "time", "timestamp", "date", "datetime", "index", ""}
COLORS = ["#000000", "#c0392b", "#1f618d", "#1e8449", "#7d3c98"]

def number(s):
    try:
        return float(s)
    except ValueError:
        return np.nan

@lru_cache(maxsize=256)
def load(path):
    """One series per file: .npy, or .csv with one row per time step."""
    if path.suffix.lower() == ".npy":
        x = np.load(path).astype(float)
        x = x[:, None] if x.ndim == 1 else x
    else:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = [r for r in csv.reader(f) if r]
        header = rows.pop(0) if rows and all(np.isnan(number(v)) for v in rows[0]) else None
        x = np.array([[number(v) for v in r] for r in rows])
        keep = [i for i in range(x.shape[1]) if not np.isnan(x[:, i]).all()
                and not (header and header[i].strip().lower() in TIME_NAMES)]
        x = x[:, keep]
        x = x[~np.isnan(x).any(axis=1)]
    if x.ndim != 2 or len(x) < 2 or x.shape[1] < 1:
        raise ValueError("no numeric series found")
    return x

class SeriesViewer(Viewer):
    TITLE, MIN_CELL = "Time series", 320
    AUGS, EXTENSIONS = augment_series.AUGS, {".csv", ".npy"}
    load = staticmethod(load)

    def augment(self, x, args):
        return augment_series.apply(x, *args)

    def picture(self, original, result, width):
        """Original in grey behind the augmented series, on a shared value axis."""
        height = int(width * 0.6)
        img = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(img)
        draw.rectangle((0, 0, width - 1, height - 1), outline="#bbbbbb")
        lo = min(original.min(), result.min())
        span = (max(original.max(), result.max()) - lo) or 1
        for data, color in ((original, "#aaaaaa"), (result, None)):
            px = np.linspace(2, width - 3, len(data))
            for c, col in enumerate(data.T):
                py = height - 3 - (col - lo) / span * (height - 6)
                draw.line(list(zip(px, py)), fill=color or COLORS[c % len(COLORS)])
        return img
