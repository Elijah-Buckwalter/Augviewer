"""Augmentation definitions and how they are applied. No UI code here."""
import numpy as np
from PIL import Image, ImageFilter

SIZE = 224
# key, label, min, max, default, unit (min None = on/off only). Listed in application order.
AUGS = [
    ("hflip", "Horizontal flip", None, None, None, ""),
    ("vflip", "Vertical flip", None, None, None, ""),
    ("rot", "Rotation", -180, 180, 15, "°"),
    ("zoom", "Zoom", 50, 200, 120, "%"),
    ("bright", "Brightness", -80, 80, 30, ""),
    ("contrast", "Contrast", 20, 200, 140, "%"),
    ("sat", "Saturation", 0, 200, 160, "%"),
    ("blur", "Blur", 1, 8, 2, "px"),
    ("noise", "Noise", 5, 80, 25, ""),
    ("drop", "Channel dropout", None, None, None, ""),
    ("cut", "Cutout", 10, 60, 30, "%"),
]

# augmentations that can be limited to specific color channels
CHANNEL_KEYS = {"bright", "contrast", "blur", "noise", "drop", "cut"}

def apply(img, ops, noise_seed=42, cut_pos=(0.5, 0.5), channels=None):
    """img: RGB image of SIZE x SIZE. ops: {key: strength} for the augmentations to apply.
    channels: {key: (r, g, b) booleans}; a missing key means all three."""
    def mask(key):
        return np.array((channels or {}).get(key, (True, True, True)), dtype=bool)
    if "hflip" in ops:
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if "vflip" in ops:
        img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if "rot" in ops:  # positive = clockwise, corners filled black
        img = img.rotate(-ops["rot"], resample=Image.Resampling.BILINEAR)
    if "zoom" in ops:
        s, c = 100 / ops["zoom"], SIZE / 2
        img = img.transform(img.size, Image.Transform.AFFINE, (s, 0, c - s * c, 0, s, c - s * c),
                            resample=Image.Resampling.BILINEAR)
    a = np.asarray(img, dtype=np.float32)
    a = np.where(mask("bright"), a + ops.get("bright", 0), a)
    a = np.where(mask("contrast"), (a - 128) * ops.get("contrast", 100) / 100 + 128, a)
    if "sat" in ops:
        gray = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
        a = gray + (a - gray) * ops["sat"] / 100
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    if "blur" in ops:
        blurred = np.asarray(img.filter(ImageFilter.BoxBlur(round(ops["blur"]))))
        img = Image.fromarray(np.where(mask("blur"), blurred, np.asarray(img)))
    a = np.array(img, dtype=np.float32)
    if "noise" in ops:
        rng = np.random.default_rng(noise_seed)
        a += rng.normal(0, ops["noise"], (SIZE, SIZE, 1)) * mask("noise")
    a = a.clip(0, 255).astype(np.uint8)
    if "drop" in ops:
        a[..., mask("drop")] = 0
    if "cut" in ops:
        e = int(SIZE * ops["cut"] / 100)
        x, y = (int(p * (SIZE - e)) for p in cut_pos)
        a[y:y + e, x:x + e, mask("cut")] = 0
    return Image.fromarray(a)
