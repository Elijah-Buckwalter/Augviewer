"""Reads a dataset laid out as <root>/<class name>/<images>."""
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageOps
from augment_image import SIZE

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif", ".tif", ".tiff"}

def scan(root, extensions=EXTENSIONS):
    root = Path(root).expanduser()
    if not root.is_dir():
        raise ValueError(f"Not a folder: {root}")
    classes = {}
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        files = sorted(f for f in folder.rglob("*") if f.suffix.lower() in extensions)
        if files:
            classes[folder.name] = files
    if not classes:
        raise ValueError(f"No class folders containing supported files in: {root}")
    return classes

@lru_cache(maxsize=256)
def load(path):
    """Center-crop to a square and resize to SIZE."""
    with Image.open(path) as im:
        return ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (SIZE, SIZE))
